'use strict';
const two=n=>String(n).padStart(2,'0');
function clockLabel(frame,precise=false) {
  const seconds=Math.floor(frame/24);
  return two(Math.floor(seconds/60))+':'+two(seconds%60)+(precise?'.'+two(Math.floor(frame%24/24*100)):'');
}
function pressed(id,yes) {$(id).setAttribute('aria-pressed',String(!!yes))}
function icon(id,name){$(id).querySelector('use').setAttribute('href','#i-'+name)}
const RATE=[1,.5,.25,1.5], QUALITY=['自动','高清','流畅'];
const HELP=['字幕关闭','中文字幕','中英字幕'];
class Player {
  constructor(d,stream,edit) {
    this.d=d;this.stream=stream;this.edit=edit;
    this.cues=edit.cues;this.length=edit.frames;
    this.outside=new Outside(d);this.room=null;
    this.nav=new Navigation(d);
    this.sound=new Sound(stream,t=>this.tip(t));
    this.frame=-1;this.index=-1;this.time=0;
    this.ready=new Set([8]);this.pending=false;
    this.playing=true;this.rate=1;this.repeat=false;
    this.scrub=false;this.dirty=true;this.quiet=false;this.hud=true;
    this.quality=0;this.subs=2;this.narrow=false;
    this.compare=false;
    this.running=false;this.metrics=false;
    this.samples=[];this.lastUpdate=0;this.lastDraw=0;
    this.drawn=0;this.skips=0;this.recovered=0;
    this.test=new URLSearchParams(location.search).has('lab');
    this.showcase=new Showcase(this);
    this.inset=new SyncWindow(this);
    this.rails();
    this.events();
  }
  rails(){
    $('duration').textContent=clockLabel(this.length);
    $('seekbar').setAttribute('aria-valuemax',this.length-1);
    $('rails').replaceChildren();
    this.segments=this.cues.map(c=>{
      const b=document.createElement('span');
      const fill=document.createElement('i');
      b.style.flex=String(c.end-c.start);
      b.append(fill);$('rails').append(b);
      return {b,fill};
    });
    for(let i=0;i<6;i++){
      const btn=document.createElement('button');
      btn.onclick=()=>this.mark(i);
      $('presets').append(btn);
    }
  }
  setReady(shots) {
    for(const k of shots)this.ready.add(k);
    this.cues.forEach((c,i)=>this.segments[i].b.classList.toggle('ready',this.ready.has(c.shot)));
    if(this.pending&&this.ready.has(this.find(this.time).shot)){
      this.pending=false;
      this.hideTip();
      this.setTime(this.time);
      this.refresh();
      this.reset();
    }
  }
  find(value){
    for(const c of this.cues)if(value<c.at+c.end-c.start)return c;
    return this.cues.at(-1);
  }
  get state(){return this.nav.state}
  get cue(){return this.state.cue}
  get rig(){return this.nav.air?this.outside:this.room}
  async open(){
    this.setReady([8]);
    this.setTime(0,true);
    this.fit();this.render();
    await this.d.flushFrame();
    this.d.check('初次绘制');
    this.running=true;
    document.body.classList.remove('starting');
    // Begin the clock after first paint, never while shipping the first draw.
    this.reveal(5400);this.refresh();this.reset();
    this.started=false;
    this.stream.stats.first=performance.now();
    requestAnimationFrame(t=>this.update(t));
  }
  fit(){
    const area=$('picture').getBoundingClientRect();
    const width=Math.round(area.width*devicePixelRatio);
    const ratio=this.nav.free?area.height/Math.max(area.width,1):692/1920;
    const max=this.quality===1?1920:this.quality===2?960:this.d.lite?1120:1920;
    const cap=this.narrow&&this.quality===0?Math.min(max,this.d.lite?780:1248):max;
    const budget=this.quality===1?3370000:this.quality===2?610000:this.d.lite?870000:2230000;
    const w=Math.max(416,Math.min(cap,Math.floor(Math.sqrt(budget/ratio)/8)*8,Math.round(width/8)*8));
    const h=Math.max(160,Math.round(w*ratio));
    if(w!==this.d.w||h!==this.d.h){this.d.fit(w,h);this.dirty=true}
  }
  comparison(on){
    // The source track is independent of camera navigation and playback.
    this.compare=on??(!this.hud||!this.compare);
    if(this.showcase.active)this.showcase.userCompare=this.compare;
    if(!this.hud&&this.compare)this.toggleUI();
    this.dirty=true;this.reveal();this.refresh();
    if(this.pending&&this.compare&&this.state){
      this.render(true);
    }
  }
  render(hold=false){
    const {d,nav}=this;
    if(!this.state||this.pending&&!hold)return;
    d.begin();
    this.rig.paint(this.state,nav.pose,nav.film);
    d.end();
    if(this.inset.visible)this.inset.capture();
    this.dirty=false;this.drawn++;
    if(this.test)d.check('绘制 '+this.frame);
    if(this.metrics&&performance.now()-this.lastUpdate>250){
      this.lastUpdate=performance.now();
      $('metrics').textContent=[
        d.w+' × '+d.h+'   '+(d.frameMs!=null?d.frameMs.toFixed(1)+' ms GPU':'WebGL 2'),
        '帧 '+(this.frame+1)+' / '+this.length+'   '+(d.faces/1e4).toFixed(1)+' 万三角形',
        '机位 '+nav.pose.e.map(n=>n.toFixed(1)).join('  ')+(nav.air?' m':' cm')].join('\n');
    }
    if(this.quality===0&&d.frameMs>0&&!this.test){
      this.samples.push(d.frameMs);
      if(this.samples.length>21)this.samples.shift();
      if(this.samples.length===21){
        const a=this.samples.slice().sort((a,b)=>a-b)[15];
        if(a>26&&!this.narrow||a<8&&this.narrow){
          this.narrow=!this.narrow;this.samples=[];this.fit();
        }
      }
    }
  }
  // On a slow first visit show an interactive shot immediately, but let
  // autoplay wait briefly if the estimated transfer would split the scene.
  // Space or a tap can always start now. Moving the camera takes precedence.
  prime(){
    const late=new Set(['act2','act3','livery','score']);
    this.requirement=Object.entries(this.stream.files).reduce((n,[k,s])=>n+(late.has(k)?0:s.size),0);
    this.headroom=this.cues.find(c=>c.shot===39).at/24;
    if(!this.needsBuffer())return;
    this.preroll=true;this.playing=false;this.refresh();
    this.primeText=this.coarse?'预载中 · 点画面立即播放':'预载中 · 按空格立即播放';
    this.tip(this.primeText,0);
  }
  needsBuffer(){
    const bytes=this.stream.loaded,{start,first}=this.stream.stats;
    const now=performance.now();
    if(this.ready.has(39)||now-first>=9400)return false;
    const remaining=Math.max(0,this.requirement-bytes);
    const seconds=remaining/Math.max(1,bytes)*(now-start)/1000;
    return seconds+.72>this.headroom;
  }
  endBuffer(){
    if(!this.preroll)return;
    this.preroll=false;
    this.stream.stats.prefetchMs=Math.round(performance.now()-this.stream.stats.first);
    if($('toast').textContent===this.primeText)this.hideTip();
  }
  tick(t){
    if(!this.running)return;
    if(this.preroll){
      if(this.playing||this.time||this.pending||this.scrub||this.nav.free)this.endBuffer();
      else if(!document.hidden&&!$('manual').open&&!this.needsBuffer()){
        this.endBuffer();this.pause(true);
      }
    }
    if(!this.started){this.started=true;this.lastTick=t;this.sound.sync(this)}
    const elapsed=Math.max(0,t-this.lastTick)/1000;
    // Never skip over the opening on the way out of a cold browser launch.
    const opening=this.time<1&&this.frame===0&&!this.showcase.active;
    const raw=opening?Math.min(elapsed,1/24):elapsed;
    this.lastTick=t;
    if(!this.pending&&!this.scrub&&!document.hidden){
      if(this.showcase.active)this.showcase.tick(raw);
      else if(this.playing){
        let value=this.time+Math.min(raw,1)*this.rate*24;
        const end=this.repeat?this.cue.at+this.cue.end-this.cue.start:this.length;
        if(value>=end){
          const start=this.repeat?this.cue.at:0;
          value=start+(value-start)%(end-start);
          if(!this.repeat)this.nav.follow();
          this.setTime(value);
          this.refresh();this.sound.sync(this);
        } else {
          // The first expanded camera can spend one extra film period allocating
          // render targets. Show that missing pair on this refresh and catch up on
          // the next one. Keep the sound clock running and never build a backlog.
          const due=Math.floor(value+1e-7);
          const recover=due===this.frame+2&&this.frame>=0&&this.ready.has(this.find(this.frame+1).shot);
          const display=recover?this.frame+1:due;
          if(recover)this.recovered++;
          if(display>this.frame+1&&this.frame>=0)this.skips+=display-this.frame-1;
          this.setTime(value,false,display);
          if(this.sound.drift(this.time,this.rate)>2.3)this.sound.sync(this);
        }
      }
      if((this.nav.stick!==eastZero||this.nav.rise)&&this.showcase.active)this.showcase.stop(true);
      if(this.nav.walk(Math.min(raw,.06)))this.dirty=true;
    }
    if(this.dirty)this.render();
    if(this.hud&&!this.quiet&&this.playing&&!this.scrub&&!this.pending&&t>this.dismiss&&
        (!this.hover||this.showcase.active)&&!$('manual').open&&(!this.nav.free||!this.coarse||this.showcase.active)){
      this.quiet=true;document.body.classList.add('quiet');
    }
  }
  update(t){
    if(!this.running)return;
    try {this.tick(t)} catch(e){this.running=false;this.sound.stop();showError(e);return}
    requestAnimationFrame(t=>this.update(t));
  }
  setTime(value,force=false,present=Math.floor(value+1e-7)){
    const frame=clamp(present,0,this.length-1);
    const c=this.find(frame);
    if(!this.ready.has(c.shot)){
      if(!this.pending)this.sound.stop();
      this.pending=true;this.time=value;
      this.tip('正在载入「'+c.title+'」',0);this.reveal();
      this.timeUI(frame);
      return;
    }
    if(this.pending){this.pending=false;this.hideTip();this.reset()}
    this.time=value;
    if(this.frame===frame&&!force)return;
    const before=this.index,oldRig=this.nav.state?this.nav.rig:-1;
    this.index=this.cues.indexOf(c);this.frame=frame;
    this.nav.load((c.shot<39?this.outside:this.room).at(c,frame));
    if(before!==this.index||oldRig!==this.nav.rig)this.refresh();
    this.timeUI(frame);this.subtitle();this.dirty=true;
  }
  reset(){this.lastTick=performance.now();this.sound.sync(this)}
  seek(n) {
    this.showcase.stop(false);
    this.setTime(clamp(Math.round(n),0,this.length-1),true);
    this.reveal();this.reset();
  }
  next(step){
    const i=(this.index+this.cues.length+step)%this.cues.length;
    this.seek(this.cues[i].at);
  }
  pause(playing=!this.playing){
    this.endBuffer();
    if(this.playing===playing)return;
    this.playing=playing;
    if(!this.pending)this.time=this.frame;
    if(!playing&&this.narrow){this.narrow=false;this.samples=[];this.fit()}
    this.refresh();this.reveal();this.reset();
  }
  toggle(free=!this.nav.free,notify=true){
    if(this.showcase.active){this.showcase.stop(free);return}
    this.showcase.cancel();
    if(this.nav.free===free||this.pending)return;
    if(free)this.nav.match();else this.nav.follow();
    this.refresh();this.reveal();this.dirty=true;
    if(notify)this.tip(free?(this.nav.air?'已接管 · 随舱飞行':'已接管 · 舱内漫游'):'已回到电影机位',1350);
  }
  mark(i){
    this.showcase.stop(true);
    if(this.pending)return;
    this.nav.preset(i);
    this.dirty=true;this.reveal();this.refresh();
  }
  anchor(){
    if(!this.nav.air||this.pending)return;
    this.toggle(true,false);
    this.nav.anchored=!this.nav.anchored;
    this.nav.pick=-1;this.refresh();
    this.tip(this.nav.anchored?'随舱飞行 · 保持相对位置':'定点漫游 · 看电梯离开');
  }
  async volume(){
    this.sound.chosen=true;
    const init=performance.now(),first=!this.sound.ctx;
    const call=this.sound.enable();
    // Opening a Windows audio endpoint can synchronously block the first
    // gesture. The first few images belong to the film, not device setup.
    if(first&&this.playing){
      const elapsed=performance.now()-init;
      if(elapsed>8)this.lastTick+=elapsed;
    }
    this.refresh();await call;
    if(this.showcase.active&&this.sound.on&&!this.sound.score){
      try{
        this.sound.score=await this.sound.ctx.decodeAudioData(this.stream.score.slice(0));
      }catch(_){this.sound.on=false;this.tip('当前设备无法解码配乐')}
    }
    this.sound.sync(this);this.refresh();
  }
  speed(){
    this.rate=RATE[(RATE.indexOf(this.rate)+1)%RATE.length];
    this.reset();this.refresh();this.tip('播放速度 '+this.rate+'×');
  }
  sharpness(){
    this.quality=(1+this.quality)%QUALITY.length;
    this.samples=[];this.narrow=false;this.fit();this.refresh();
    this.tip(QUALITY[this.quality]+'画质 · '+this.d.w+' × '+this.d.h);
  }
  loop(){
    this.showcase.stop(false);
    this.repeat=!this.repeat;
    this.refresh();this.tip(this.repeat?'当前镜头循环':'整段循环');
  }
  changeSub(){
    this.subs=(1+this.subs)%3;
    this.refresh();this.tip(HELP[this.subs]);
  }
  stats(){
    this.metrics=!this.metrics;
    $('metrics').hidden=!this.metrics;this.dirty=true;this.lastUpdate=0;
  }
  capture(){
    if(this.pending)return;
    this.render();
    this.d.canvas.toBlob(blob=>{
      if(!blob)return;
      const el=document.createElement('a');
      el.download='astra6.3-'+this.state.n+'-'+(this.nav.free?'漫游':'电影')+'.png';
      el.href=URL.createObjectURL(blob);
      el.click();setTimeout(()=>URL.revokeObjectURL(el.href),12000);
    },'image/png');
  }
  tip(text,ms=2100){
    clearTimeout(this.endTip);
    $('toast').textContent=text;$('toast').hidden=false;
    if(ms)this.endTip=setTimeout(()=>this.hideTip(),ms);
  }
  hideTip(){clearTimeout(this.endTip);$('toast').hidden=true}
  reveal(ms=3100){
    this.dismiss=performance.now()+ms;
    this.quiet=false;
    document.body.classList.remove('quiet');
  }
  toggleUI(){
    this.hud=!this.hud;
    document.body.classList.toggle('no-ui',!this.hud);
    this.reveal();this.hideTip();this.dirty=true;this.refresh();
  }
  subtitle(){
    const n=this.state.n;
    const found=this.subs&&this.edit.words.find(w=>w[0]<=n&&n<w[1]);
    if(found!==this.shown||this.lastSub!==this.subs){
      this.shown=found;this.lastSub=this.subs;
      $('zh').textContent=found?found[2]:'';
      $('en').textContent=found&&this.subs===2?found[3]:'';
    }
    $('countdown').hidden=!(this.subs&&!this.nav.free&&n>=this.edit.card[0]&&n<this.edit.card[1]);
  }
  timeUI(frame){
    const t=frame/(this.length-1);
    $('elapsed').textContent=clockLabel(frame);
    $('pin').style.left=(100*t)+'%';
    $('seekbar').setAttribute('aria-valuenow',frame);
    const c=this.find(frame);
    $('seekbar').setAttribute('aria-valuetext',c.title+' '+clockLabel(frame,true));
    for(let i=0;i<this.cues.length;i++){
      const cue=this.cues[i];
      const amount=clamp((frame-cue.at)/(cue.end-cue.start-1),0,1);
      if(amount!==this.segments[i].amount) {
        this.segments[i].fill.style.transform='scaleX('+amount+')';
        this.segments[i].amount=amount;
      }
    }
  }
  refresh(){
    if(!this.state)return;
    const n=this.nav;
    const changed=document.body.classList.contains('free')!==n.free;
    document.body.classList.toggle('free',n.free);
    this.inset.show(this.hud&&this.compare);
    if(changed)this.fit();
    pressed('film',!n.free);pressed('free',n.free);
    pressed('volume',this.sound.on);pressed('loop',this.repeat);pressed('loopAlt',this.repeat);
    pressed('anchor',n.anchored);
    icon('play',this.playing?'pause':'play');icon('volume',this.sound.on?'speaker':'muted');
    $('play').setAttribute('aria-label',this.playing?'暂停':'播放');
    $('volume').title=(this.sound.on?'关闭':'打开')+'声音  M';
    $('shotNo').textContent=two(this.index+1)+' / '+two(this.cues.length);
    $('shotName').textContent=this.cue.title;
    $('sub').textContent=['字幕关','中文','中英'][this.subs];
    $('quality').textContent=QUALITY[this.quality];
    $('speed').textContent=this.rate+'×';
    $('hintText').textContent=n.free?'WASD 移动 · 右拖环绕 · Tab 返回':'接管镜头';
    $('jump').querySelector('span').textContent=n.free?'返回电影':n.air?'飞到舱侧':'走进舱内';
    icon('jump',n.free?'film':'free');
    $('anchor').hidden=!n.air;
    $('anchor').textContent=n.anchored?'随舱飞行':'定点漫游';
    $('anchor').title=n.anchored?'切换到定点漫游  G':'切换到随舱飞行  G';
    [...$('presets').children].forEach((button,i)=>{
      button.innerHTML='<em>'+(i+1)+'</em>'+markNames[n.rig][i];
      button.setAttribute('aria-pressed',String(n.pick===i));
    });
    if(this.showcase.active){
      $('shotNo').textContent='实机演示';
      $('shotName').textContent=routeLabels[this.showcase.last]||'电影机位';
      $('jump').querySelector('span').textContent='接管镜头';
      icon('jump','free');
      $('hintText').textContent='拖动或按 Tab 接管镜头';
    }
    this.subtitle();
  }
  help() {
    if($('manual').open){$('manual').close();return}
    this.showcase.cancel();
    this.wasPlaying=this.playing;this.pause(false);this.nav.release();
    $('manual').showModal();
  }
  async expand(){
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else if(document.documentElement.requestFullscreen)await document.documentElement.requestFullscreen();
      else if(document.documentElement.webkitRequestFullscreen)document.documentElement.webkitRequestFullscreen();
      else this.toggleUI();
    }catch(_){this.tip('浏览器暂时无法全屏')}
  }
  key(e){
    if(!this.running||e.altKey||e.metaKey)return;
    if($('manual').open){
      if(['F1','Slash'].includes(e.code)){this.help();e.preventDefault()}
      return;
    }
    const code=e.code,n=this.nav;
    if(e.ctrlKey)return;
    if(['KeyW','KeyA','KeyS','KeyD','KeyE','KeyQ','ShiftLeft','ShiftRight','KeyZ'].includes(code)){
      if(code.startsWith('Key')&&code!=='KeyZ'){
        if(this.pending)return;
        this.toggle(true,false);
        if(!e.repeat)this.reveal();
      }
      n.held.add(code);e.preventDefault();return;
    }
    if(/^(Digit|Numpad)[1-6]$/.test(code)){
      this.mark(+code.at(-1)-1);e.preventDefault();return;
    }
    if(e.shiftKey&&code==='Tab')return;
    const commands={
      KeyT:()=>this.showcase.run(),
      Tab:()=>this.showcase.active?this.showcase.stop(true):this.toggle(),Space:()=>this.pause(),KeyG:()=>this.anchor(),KeyV:()=>this.comparison(),
      KeyM:()=>this.volume(),KeyB:()=>this.changeSub(),KeyP:()=>this.capture(),
      KeyF:()=>this.expand(),KeyC:()=>{if(!this.pending){this.showcase.stop(true);n.look();this.dirty=true;this.refresh()}},
      KeyH:()=>this.toggleUI(),KeyL:()=>this.loop(),KeyI:()=>this.stats(),
      ArrowLeft:()=>{this.pause(false);this.seek(this.frame-1)},
      ArrowRight:()=>{this.pause(false);this.seek(this.frame+1)},
      ArrowUp:()=>this.next(-1),ArrowDown:()=>this.next(1),
      Home:()=>this.seek(0),End:()=>this.seek(this.length-1),
      Escape:()=>{if(!this.hud)this.toggleUI();else if(this.showcase.active||this.showcase.waiting)this.showcase.stop(false);else if(n.free)this.toggle(false)},
      F1:()=>this.help(),Slash:()=>this.help()
    };
    if(!commands[code])return;
    e.preventDefault();
    if(!e.repeat||code.startsWith('Arrow')){
      this.reveal();commands[code]();
    }
  }
  events(){
    const n=this.nav;
    this.coarse=matchMedia('(pointer: coarse)').matches;
    if(this.coarse)$('handover').querySelector('span').textContent='点此接管';
    const hooks={showcase:()=>this.showcase.run(),handover:()=>this.showcase.stop(true),monitor:()=>this.comparison(),film:()=>this.toggle(false),free:()=>this.toggle(true),
      play:()=>this.pause(),next:()=>this.next(1),volume:()=>this.volume(),
      sub:()=>this.changeSub(),loop:()=>this.loop(),expand:()=>this.expand(),
      loopAlt:()=>this.loop(),snapAlt:()=>{this.help();this.capture()},statsAlt:()=>{this.help();this.stats()},
      photo:()=>this.capture(),speed:()=>this.speed(),quality:()=>this.sharpness(),
      help:()=>this.help(),close:()=>this.help(),jump:()=>this.showcase.active?this.showcase.stop(true):n.free?this.toggle(false):this.mark(n.air?1:0),
      anchor:()=>this.anchor(),look:()=>{this.showcase.stop(true);n.look();this.dirty=true;this.refresh()}};
    for(const [id,fn] of Object.entries(hooks))$(id).onclick=()=>{
      if(!this.running)return;
      this.reveal();fn();
    };
    $('manual').addEventListener('close',()=>{this.pause(!!this.wasPlaying);this.reveal()});
    $('manual').addEventListener('click',e=>{if(e.target===$('manual'))this.help()});
    document.addEventListener('fullscreenchange',()=>icon('expand',document.fullscreenElement?'exit':'full'));
    document.addEventListener('keydown',e=>this.key(e));
    document.addEventListener('keyup',e=>n.held.delete(e.code));
    window.addEventListener('blur',()=>n.release());
    window.addEventListener('resize',()=>{if(this.running)this.fit()});
    if(window.ResizeObserver){
      this.resizeWatch=new ResizeObserver(()=>{if(this.running)this.fit()});
      this.resizeWatch.observe($('picture'));
    }
    document.addEventListener('visibilitychange',()=>{
      if(!this.running)return;
      n.release();this.reset();
      if(!document.hidden)this.dirty=true;
    });
    document.addEventListener('pointermove',e=>{if(e.pointerType!=='touch')this.reveal()});
    document.addEventListener('pointerdown',e=>{
      if(!e.target.closest('canvas,button,#manual,#seekbar,#touch')&&this.running){
        if(!this.hud)this.toggleUI();else this.reveal();
      }
    });
    for(const el of document.querySelectorAll('.chrome button,#seekbar')){
      el.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'){this.hover=true;this.reveal()}});
      el.addEventListener('pointerleave',()=>{this.hover=false});
    }
    const bar=$('seekbar'),probe=$('probe');
    const probeAt=e=>{
      const area=bar.getBoundingClientRect();
      const tour=this.showcase.active;
      const x=clamp(e.clientX-area.left,0,area.width),j=Math.round(x/area.width*(tour?959:this.length-1));
      probe.hidden=false;probe.textContent=clockLabel(j,true)+' · '+(tour?'实机演示':this.find(j).title);
      const a=probe.offsetWidth*.5;
      probe.style.left=clamp(x,a,area.width-a)+'px';
      return j;
    };
    bar.onpointerdown=e=>{
      if(!this.running)return;
      bar.setPointerCapture(e.pointerId);
      this.scrub=true;this.sound.stop();
      const v=probeAt(e);
      if(this.showcase.active)this.showcase.at(v/24,true);else this.setTime(v);
      this.reveal();
    };
    bar.onpointermove=e=>{
      const v=probeAt(e);
      if(this.scrub){if(this.showcase.active)this.showcase.at(v/24,true);else this.setTime(v);this.reveal()}
    };
    bar.onpointerleave=()=>{if(!this.scrub)probe.hidden=true};
    bar.onlostpointercapture=()=>{this.scrub=false;probe.hidden=true;this.reset()};
    const c=this.d.canvas,pointers=new Map();
    c.oncontextmenu=e=>e.preventDefault();
    c.onpointerdown=e=>{
      if(!this.running||this.pending)return;
      c.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,total:0,orbit:e.button===2,was:this.quiet});
    };
    c.onpointermove=e=>{
      const mark=pointers.get(e.pointerId);
      if(!mark||this.pending)return;
      const dx=e.clientX-mark.x,dy=e.clientY-mark.y;
      const pair=[...pointers.values()].find(p=>p!==mark);
      mark.total+=Math.hypot(dx,dy);
      const before=pair?Math.hypot(mark.x-pair.x,mark.y-pair.y):0;
      mark.x=e.clientX;mark.y=e.clientY;
      if(mark.total<3)return;
      this.showcase.stop(true);
      const update=!n.free||n.pick>=0;
      if(pair){
        const after=Math.hypot(mark.x-pair.x,mark.y-pair.y);
        pair.total=100;
        if(before>10&&after>10)n.zoom(Math.log(after/before)*6,false);
      }
      const gain=clamp(1460/c.clientWidth,.67,2.4)*(pair?.5:1);
      n.turn(dx*gain,dy*gain,mark.orbit||!!pair);
      this.dirty=true;
      if(update)this.refresh();
      this.reveal();
    };
    c.onlostpointercapture=e=>{
      const m=pointers.get(e.pointerId);pointers.delete(e.pointerId);
      if(!m||m.total>=3||e.type==='pointercancel')return;
      if(!this.hud)this.toggleUI();
      else if(e.pointerType==='touch'){
        if(m.was)this.reveal();
        else{document.body.classList.add('quiet');this.quiet=true}
      } else if(!m.orbit)this.pause();
    };
    c.addEventListener('wheel',e=>{
      e.preventDefault();
      if(!this.running||this.pending)return;
      this.showcase.stop(true);
      const change=!n.free||n.pick>=0;
      n.zoom(clamp(-e.deltaY*(e.deltaMode?1/3:.01),-4,4),e.ctrlKey);
      if(change)this.refresh();
      this.dirty=true;this.reveal();
    },{passive:false});
    const pad=$('stick'),knob=pad.firstElementChild;
    const slide=e=>{
      const b=pad.getBoundingClientRect();
      const u=(e.clientX-b.left-b.width/2)/29,v=(e.clientY-b.top-b.height/2)/29;
      const r=Math.max(1,Math.hypot(u,v));
      n.stick=[u/r,-v/r];knob.style.transform='translate('+(u/r*24)+'px,'+(v/r*24)+'px)';
      this.reveal();
    };
    pad.onpointerdown=e=>{pad.setPointerCapture(e.pointerId);slide(e)};
    pad.onpointermove=e=>{if(pad.hasPointerCapture(e.pointerId))slide(e)};
    pad.onlostpointercapture=()=>{n.stick=eastZero;knob.style.transform=''};
    for(const key of ['rise','sink']){
      $(key).onpointerdown=e=>{$(key).setPointerCapture(e.pointerId);n.rise=key==='rise'?1:-1;this.reveal()};
      $(key).onlostpointercapture=()=>{n.rise=0};
    }
  }
}

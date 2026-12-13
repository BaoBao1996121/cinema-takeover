'use strict';
// Playback in the promotional edit follows a second clock. Film time, visible
// actors and interactive movement always refer to one and the same Cue.
const routeLabels={rail:'电影机位',hold:'暂停这一刻',orbit:'环绕 07 号舱',dive:'随舱飞行',
  drop:'定点看它飞过',wide:'进入舱内',talk:'舱内对话',yard:'穿过港区',launch:'02 号舱升空',
  blast:'尾焰',endFlight:'冲向云层',tail:'环绕舱顶'};
class Showcase {
  constructor(app){
    this.app=app;
    this.enabled=!!app.edit.files.score;
    this.active=this.ready=this.waiting=false;
    this.time=0;this.ticket=0;this.route=null;
    $('showcase').hidden=$('tourGuide').hidden=!this.enabled;
    this.prepared=new Promise(r=>{this.resolve=r});
  }
  available(){
    this.ready=true;
    this.resolve();
  }
  button(){
    const b=$('showcase'),busy=this.active||this.waiting;
    b.title=busy?'停止演示  T':'跟随宣传片运镜，随时接手  T';
    b.setAttribute('aria-pressed',String(busy));
    b.querySelector('span').textContent=this.active?'退出演示':this.waiting?'取消等待':'原声预告';
    b.setAttribute('aria-label',b.querySelector('span').textContent);
    icon('showcase',busy?'close':'play');
  }
  async run(){
    if(!this.enabled)return;
    const m=this.app,s=m.sound;
    if(this.active){this.stop(false);return}
    if(this.waiting){this.cancel();return}
    const ticket=++this.ticket;
    this.waiting=true;this.button();m.reveal();
    const wantSound=!s.chosen||s.on;
    if(wantSound&&!s.ctx){
      try{s.ctx=new AudioContext({latencyHint:'interactive'})}catch(_){}
    }
    const activated=wantSound&&s.ctx?s.ctx.resume().catch(()=>null):Promise.resolve();
    if(!this.ready)m.tip('正在准备演示，载入后自动出发',0);
    const reel=m.inset.reel;
    await Promise.all([this.prepared,primeEntry(reel,reel.frames.find(f=>f?.n===27968))]);
    if(this.ticket!==ticket)return;
    await activated;
    if(this.ticket!==ticket)return;
    if(wantSound&&s.ctx){
      try{
        const take=async (key,id)=>{
          if(!s[id])s[id]=await s.ctx.decodeAudioData(m.stream[key].slice(0));
        };
        await Promise.all([take('score','score'),take('audio','buffer')]);
      }catch(_){}
    }
    if(this.ticket!==ticket||!m.running)return;
    this.route??=buildRoute(m);
    this.waiting=false;
    this.before={rate:m.rate,compare:m.compare,repeat:m.repeat,sound:s.on,chosen:s.chosen};
    if(wantSound)s.on=!!(s.score&&s.buffer);
    m.nav.release();m.pending=false;m.scrub=false;
    m.rate=1;m.playing=true;m.repeat=false;
    this.active=true;this.last='';this.time=0;this.lastFrame=-1;
    this.userCompare=m.compare?true:null;
    document.body.classList.add('directed');
    this.button();m.hideTip();
    $('duration').textContent='00:40';
    $('seekbar').setAttribute('aria-valuemax',960);
    $('handover').hidden=false;
    this.at(0,true);m.reveal(1950);m.reset();
  }
  cancel(){
    if(!this.waiting)return;
    this.ticket++;this.waiting=false;this.button();this.app.hideTip();
  }
  at(t,force=false){
    if(!this.active)return;
    const m=this.app,n=m.nav;
    this.time=clamp(t,0,39.9999);
    const tick=Math.floor(this.time*48);
    if(!force&&tick===this.lastFrame)return;
    this.lastFrame=tick;
    const {s,cam,film,section}=this.route(tick/48);
    const frame=s.cue.at+s.j;
    const oldFrame=m.frame,old=m.index;
    const change=this.last!==section||film===n.free;
    const compare=this.userCompare??true;
    const swap=compare!==m.compare;
    m.compare=compare;m.time=frame;m.frame=frame;m.index=m.cues.indexOf(s.cue);
    n.state=s;n.air=s.k<39;n.free=!film;
    if(!film){
      n.cam={...cam,e:Array.from(cam.e),off:cam.off||eastZero};
      n.target=n.air?zero:s.pivot;
      n.moved=true;n.pick=-1;n.anchored=section!=='drop'&&section!=='yard';
      n.initialF=0;n.maxF=0;
    }else n.pick=-1;
    this.last=section;
    if(force||change||old!==m.index||swap){m.refresh()}
    if(!film&&n.cam.off[1])n.cam.off=[n.cam.off[0],n.cam.off[1]*(692/1920)/m.d.ratio];
    if(!film||oldFrame!==frame||change||force||swap)m.dirty=true;
    if(oldFrame!==frame)m.subtitle();
    $('elapsed').textContent=clockLabel(Math.floor(this.time*24));
    const pct=(this.time/40*100)+'%';
    $('pin').style.left=pct;
    $('guidedLine').firstElementChild.style.width=pct;
    $('seekbar').setAttribute('aria-valuenow',Math.floor(this.time*24));
    $('seekbar').setAttribute('aria-valuetext',routeLabels[section]+' '+clockLabel(Math.floor(this.time*24),true));
  }
  tick(delta){
    const m=this.app,a=m.sound;
    if(!m.playing)return;
    const t=a.on&&a.source&&a.ctx?.state==='running'?
      a.pos/24+(a.ctx.currentTime-a.anchor)*m.rate:this.time+delta*m.rate;
    if(t>=40){
      this.at(39.99,true);m.playing=false;
      this.stop(true,true);return;
    }
    this.at(t);
  }
  stop(take=false,finished=false) {
    this.cancel();
    if(!this.active)return;
    const m=this.app,n=m.nav,s=m.sound,b=this.before;
    const hold=(this.time>=4&&this.time<10)||this.time>=36;
    this.active=false;
    this.button();document.body.classList.remove('directed');
    $('handover').hidden=true;
    m.rate=b.rate;m.repeat=b.repeat;
    m.compare=this.userCompare??true;
    // A deliberate take-over continues with the synchronous film sound.
    // Leaving the preview with T or Escape restores the earlier preference.
    if(!take&&!s.chosen&&!b.chosen)s.on=b.sound;
    m.time=m.frame;
    if(take){
      if(!n.free)n.match();
      if(hold)m.playing=false;
    }else n.follow();
    $('duration').textContent=clockLabel(m.length);
    $('seekbar').setAttribute('aria-valuemax',m.length-1);
    m.dirty=true;
    m.refresh();m.timeUI(m.frame);m.reset();m.reveal();
    if(finished)m.tip(m.coarse?'镜头交给你了 · 双指环绕，点播放继续':'镜头交给你了 · 右键拖动环绕，Tab 返回电影',3400);
    else if(take){
      const play=m.coarse?'点播放让时间继续':'空格让时间继续';
      const back=m.coarse?'点电影机位返回':'Tab 返回电影';
      m.tip('已接管 · '+(hold?play:back),1490);
    }
  }
}

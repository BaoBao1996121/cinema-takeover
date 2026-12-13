'use strict';
// The panel lives beside #picture, so its position is independent of the film
// gate, the expanded free camera, and the pixels used by the main renderer.
class SyncWindow {
  constructor(app){
    this.app=app;
    this.root=$('monitorPanel');
    this.image=$('refImage');
    this.bar=$('refBar');
    this.body=$('reference');
    this.contacts=new Map();
    this.reel=new OriginalReel(this);
    this.status=$('refStatus');
    this.key='astra63.monitor.rect.1';
    try{
      const v=JSON.parse(localStorage.getItem(this.key));
      if(v&&[v.x,v.y,v.w].every(n=>Number.isFinite(n)&&n>=0&&n<=1)&&v.w>0)this.saved=v;
    }catch(_){}
    this.events();
  }
  get visible(){return !this.root.hidden}
  layout(){
    if(!this.visible)return;
    const style=getComputedStyle(this.root),read=k=>parseFloat(style.getPropertyValue(k))||0;
    const W=$('app').clientWidth,H=$('app').clientHeight;
    const top=read('--safeTop')+8,left=read('--safeLeft')+8;
    const right=W-8-read('--safeRight'),bottom=H-8-read('--safeBottom');
    const head=this.bar.offsetHeight;
    const max=Math.max(1,Math.min(right-left,(bottom-top-head)*1920/692));
    const min=Math.min(max,this.app.coarse?178:206);
    this.limits={top,left,right,bottom,head,max,min,W,H};
    const saved=this.saved;
    const vertical=W/H<=.8,compact=H<=500;
    let w=clamp(vertical?W*.485:compact?W*.268:Math.min(472,Math.max(265,W*.27)),min,max);
    let x=W-Math.max(.037*W,compact&&this.app.coarse?82:16)-w;
    let y=H-Math.max(compact?102:134,H*.167)-head-w*692/1920;
    if(vertical){
      x=(W-w)/2;
      y=Math.min(H*.77,H-128)-head-w*692/1920;
    }
    if(saved){
      w=clamp(saved.w*W,min,max);
      x=left+saved.x*(right-left-w);
      y=top+saved.y*(bottom-top-head-w*692/1920);
    }
    this.place(x,y,w);
  }
  place(x,y,w){
    const a=this.limits;
    w=clamp(w,a.min,a.max);
    const h=a.head+w*692/1920;
    x=clamp(x,a.left,Math.max(a.left,a.right-w));
    y=clamp(y,a.top,Math.max(a.top,a.bottom-h));
    this.box={x,y,w,h};
    this.root.style.width=w+'px';
    this.root.style.transform='translate3d('+x+'px,'+y+'px,0)';
    $('refLess').disabled=w<=a.min+.25;
    $('refMore').disabled=w>=a.max-.25;
  }
  remember(){
    const a=this.limits,{x,y,w,h}=this.box;
    const ratio=(p,q,defaultValue)=>q>.1?clamp(p/q,0,1):defaultValue;
    this.saved={x:ratio(x-a.left,a.right-a.left-w,this.saved?.x??1),
      y:ratio(y-a.top,a.bottom-a.top-h,this.saved?.y??1),w:w/a.W};
    try{localStorage.setItem(this.key,JSON.stringify(this.saved))}catch(_){}
  }
  reset(){
    this.abort();
    this.saved=null;
    try{localStorage.removeItem(this.key)}catch(_){}
    this.layout();
  }
  scale(factor,px,py){
    const b=this.box,a=this.limits;
    const w=clamp(b.w*factor,a.min,a.max),s=w/b.w;
    const cx=px??b.x+b.w*.5,cy=py??b.y+a.head+(b.h-a.head)*.5;
    this.place(cx+(b.x-cx)*s,cy-a.head+(b.y+a.head-cy)*s,w);
    this.remember();
  }
  show(on){
    pressed('monitor',on);
    $('monitor').title=(on?'关闭':'打开')+'原片对比  V';
    const free=this.app.nav.free;
    this.body.title=free?'拖动移动 · 滚轮缩放 · 单击返回电影':'拖动移动 · 滚轮缩放';
    this.body.setAttribute('aria-label',free?'电影原片，单击返回电影机位':'电影原片');
    if(on===this.visible)return;
    this.root.hidden=!on;
    document.body.classList.toggle('comparing',on);
    if(on){
      this.layout();
      this.frame=-1;
      this.sample=null;
    }else{this.abort();this.reel.hide()}
  }
  abort(){
    for(const k of this.contacts.keys()){
      if(this.root.hasPointerCapture(k))this.root.releasePointerCapture(k);
    }
    this.contacts.clear();
    this.motion=null;
    delete this.root.dataset.motion;
  }
  pair(){
    const [a,b]=this.contacts.values();
    return {cx:(a.x+b.x)/2,cy:(a.y+b.y)/2,len:Math.max(1,Math.hypot(b.x-a.x,b.y-a.y))};
  }
  start(e){
    if(e.button!==0||e.target.closest('#refTools')||this.contacts.size>=2)return;
    e.stopPropagation();e.preventDefault();
    this.root.setPointerCapture(e.pointerId);
    this.contacts.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(this.contacts.size===2){
      this.motion={mode:'pinch',...this.pair(),from:this.box,changed:true};
      this.root.dataset.motion='scale';
      return;
    }
    const mode=e.target.closest('#refGrip')?'scale':e.target.closest('#refLeft')?'left':'move';
    this.motion={mode,px:e.clientX,py:e.clientY,from:this.box,
      threshold:e.pointerType==='touch'?6:3,tap:!!e.target.closest('#reference'),changed:false};
  }
  move(e){
    const p=this.contacts.get(e.pointerId),op=this.motion;
    if(!p||!op)return;
    e.preventDefault();e.stopPropagation();
    p.x=e.clientX;p.y=e.clientY;
    const b=op.from,a=this.limits;
    if(op.mode==='pinch'){
      const {cx,cy,len}=this.pair();
      const w=clamp(b.w*len/op.len,a.min,a.max);
      this.place(cx+(b.x-op.cx)*w/b.w,cy-a.head+(b.y+a.head-op.cy)*w/b.w,w);
      return;
    }
    const dx=p.x-op.px,dy=p.y-op.py;
    if(!op.changed&&Math.hypot(dx,dy)<op.threshold)return;
    op.changed=true;
    this.root.dataset.motion=op.mode;
    if(op.mode==='move')this.place(b.x+dx,b.y+dy,b.w);
    else{
      const left=op.mode==='left';
      // Project the drag onto the actual diagonal, keeping the opposite corner fixed.
      const ratio=692/1920;
      const along=((left?-dx:dx)+dy*ratio)/(1+ratio*ratio);
      const w=clamp(b.w+along,a.min,a.max);
      this.place(left?b.x+b.w-w:b.x,b.y,w);
    }
  }
  end(e){
    if(!this.contacts.has(e.pointerId))return;
    e.stopPropagation();
    const op=this.motion;
    this.contacts.delete(e.pointerId);
    if(this.contacts.size){
      const [p]=this.contacts.values();
      this.motion={mode:'move',px:p.x,py:p.y,from:this.box,changed:true};
      this.root.dataset.motion='move';
      return;
    }
    this.motion=null;
    delete this.root.dataset.motion;
    if(op?.changed)this.remember();
    else if(op?.tap&&e.type==='pointerup'&&Math.hypot(e.clientX-op.px,e.clientY-op.py)<op.threshold)this.returnToFilm();
  }
  returnToFilm(){
    if(this.failed){this.reel.retry();return}
    if(this.app.nav.free)this.app.toggle(false);
    this.app.reveal();
  }
  events(){
    const p=this.root;
    p.onpointerdown=e=>this.start(e);
    p.onpointermove=e=>this.move(e);
    p.onpointerup=p.onpointercancel=p.onlostpointercapture=e=>this.end(e);
    p.oncontextmenu=e=>e.preventDefault();
    p.addEventListener('wheel',e=>{
      e.stopPropagation();e.preventDefault();
      if(this.motion||!e.deltaY)return;
      const dy=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?260:1);
      this.scale(Math.exp(-clamp(dy*.0018,-.38,.38)),e.clientX,e.clientY);
    },{passive:false});
    p.ondblclick=e=>{
      if(!e.target.closest('button')&&e.clientY<this.box.y+this.limits.head)this.reset();
    };
    // Pointer taps dispatch in end(). The click path is for keyboard/AT activation.
    this.body.onclick=e=>{if(e.detail===0)this.returnToFilm()};
    // Pointer interaction with the tools must not steal Space/arrow shortcuts.
    $('refTools').addEventListener('click',e=>{if(e.detail>0)e.target.closest('button')?.blur()});
    $('refClose').onclick=()=>this.app.comparison(false);
    $('refReset').onclick=()=>this.reset();
    $('refLess').onclick=()=>this.scale(1/1.22);
    $('refMore').onclick=()=>this.scale(1.22);
    p.onkeydown=e=>{
      if(e.ctrlKey||e.altKey||e.metaKey)return;
      const k=e.key;
      if(k==='+'||k==='='||k==='-')this.scale(k==='-'?1/1.22:1.22);
      else if(k==='0')this.reset();
      else if(k===' '||k==='Enter'){e.stopPropagation();return}
      else if(k.startsWith('Arrow')){
        const d=e.shiftKey?48:10,{x,y,w}=this.box;
        this.place(x+d*((k==='ArrowRight')-(k==='ArrowLeft')),y+d*((k==='ArrowDown')-(k==='ArrowUp')),w);
        this.remember();
      }else return;
      e.stopPropagation();e.preventDefault();
    };
    window.addEventListener('resize',()=>{this.abort();this.layout()});
    window.addEventListener('blur',()=>this.abort());
  }
  waiting(){
    this.failed=false;
    this.frame=-1;this.sample=null;
    this.image.style.visibility='hidden';
    this.status.textContent='正在同步原片';
    this.status.hidden=false;
    $('refTime').textContent='…';
  }
  problem(){
    this.waiting();this.failed=true;
    this.status.textContent='原片暂时不可用 · 点此重试';
  }
  present(s,video){
    if(!this.visible||this.reel.wanted!==s||this.app.frame!==s.f||this.app.state.n!==s.n)return;
    const c=this.image;
    if(c.width!==s.clip.width||c.height!==s.clip.height){
      c.width=s.clip.width;c.height=s.clip.height;
    }
    this.ctx??=c.getContext('2d',{alpha:false});
    this.ctx.drawImage(video,0,0,c.width,c.height);
    this.sample=s;this.frame=s.f;this.reel.stats.displayed++;
    this.image.style.visibility='visible';
    this.status.hidden=true;
    this.failed=false;
    $('refTime').textContent=clockLabel(s.f,true);
    $('refBar').title='原片 '+clockLabel(s.n,true)+' · 第 '+s.n+' 帧 · 双击复位';
  }
  capture(){this.reel.show(this.app.frame)}
}

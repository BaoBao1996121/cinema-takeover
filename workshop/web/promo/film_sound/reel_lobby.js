// The opening is a local UI on the real player. It never starts an MP4.
// Seek to the required group before restarting the show, even if the old
// frame has already been evicted by the rolling cache. A native fallback
// or delayed decode must not prevent the main player from opening.
async function primeEntry(reel,frame){
  if(reel.native||!frame)return;
  const g=reel.group(frame);
  if(g.cache.has(frame.f))return;
  let timer;
  try{
    await Promise.race([g.decoded,new Promise(done=>{timer=setTimeout(done,180)})]);
  }finally{clearTimeout(timer)}
}
function openReel(app) {
  const card=$('premiere'), go=$('reelPlay'), wander=$('reelRoam');
  const title=go.querySelector('span');
  // Decode just the two entry points while the cover is visible.
  const reel=app.inset.reel;
  if(!reel.native){
    for(const s of [reel.frames.find(f=>f?.n===27968),reel.frames[99]]){
      if(s)reel.group(s);
    }
  }
  let entering=false;
  title.textContent='播放原声预告';
  go.disabled=wander.disabled=false;
  function hide(){
    $('app').inert=false;
    card.hidden=true;
    document.removeEventListener('keydown',keys,true);
    app.reveal(2300);
  }
  async function start(free){
    if(entering||!app.running)return;
    entering=true;
    go.disabled=wander.disabled=true;
    title.textContent='正在进入';
    try {
      if(free){
        const sound=app.volume();
        await Promise.all([app.showcase.prepared,primeEntry(reel,reel.frames[99])]);
        app.setTime(99,true);
        app.mark(1);
        app.comparison(true);
        await sound;
        app.pause(true);
        app.tip(app.coarse?'双指环绕 · 点电影机位返回':'右键拖动环绕 · Tab 返回电影机位',2700);
      } else {
        await app.showcase.run();
      }
      app.render(true);
      hide();
      if(!app.sound.on)app.tip(app.coarse?'轻点声音按钮开启声音':'按 M 开启声音',3300);
    } catch(error) {
      hide();showError(error);
    }
  }
  function keys(e){
    if(card.hidden||e.altKey||e.ctrlKey||e.metaKey)return;
    e.stopImmediatePropagation();
    if(e.code==='Tab')return;
    if(e.code==='KeyT'||((e.code==='Space'||e.code==='Enter')&&!card.contains(document.activeElement))){
      e.preventDefault();
      if(!e.repeat)start(false);
    }
  }
  document.addEventListener('keydown',keys,true);
  go.onclick=()=>start(false);
  wander.onclick=()=>start(true);
}
// Measured at the same source frames as the 40 second mix. Keep the supplied
// 35.25 s film audio untouched. Re-schedule on seek, resume and rate change.
function reelGain(param,now,frame,rate,promo){
  const ramp=.009;
  param.setValueAtTime(0,now);
  if(promo){param.linearRampToValueAtTime(1,now+ramp);return}
  const curve=/*REEL_GAIN*/;
  const power=d=>Math.pow(10,d/20);
  const entry=frame+24*rate*ramp;
  let i=0;
  while(i+1<curve.length&&curve[i+1][0]<=entry)i++;
  const [x,d]=curve[i],a=power(d);
  const [x1,d1]=curve[i+1]||[x+1,d];
  const v=a+(power(d1)-a)*Math.min(1,Math.max(0,(entry-x)/(x1-x)));
  param.linearRampToValueAtTime(v,now+ramp);
  for(let j=i+1;j<curve.length;j++){
    const [at,db]=curve[j];
    param.linearRampToValueAtTime(power(db),now+(at-frame)/24/rate);
  }
}

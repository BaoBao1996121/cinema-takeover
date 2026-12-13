'use strict';
const edition=/*DATA*/null;
const compressedCode=/*GPU*/null;
let theatre;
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
  const curve=[[0, 2.2], [96, 2.45], [114, 3.48], [132, 3.15], [138, 2.4], [199, 2.65], [222, 4.35], [244, 4.41], [253, 1.45], [304, 2.42], [309, 4.01], [379, 4.58], [382, 1.72], [498, 1.95], [502, 1.86], [504, 8.46], [627, 8.41], [631, 10.42], [653, 10.86], [774, 10.93], [778, 9.59], [805, 9.7], [845, 9.7]];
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

async function main() {
  try {
    if(!window.DecompressionStream)throw Error('请使用支持 gzip 解码的新版浏览器');
    if(!isSecureContext)throw Error('请从 HTTPS 站点或单文件 HTML 打开');
    const shaderTask=inflateText(compressedCode);
    const d=new Device($('world'));
    d.lite=matchMedia('(pointer:coarse)').matches||(navigator.deviceMemory||8)<5;
    d.canvas.addEventListener('webglcontextlost',e=>{
      e.preventDefault();
      if(theatre){theatre.running=false;theatre.sound.stop()}
      showError(Error('图形设备暂时不可用。请关闭其他占用显存的程序后重试'));
    });
    const stream=new Stream(d,edition);
    const app=theatre=new Player(d,stream,edition);
    const site=!localCopy&&location.protocol!=='file:';
    const sw=site&&'serviceWorker' in navigator?navigator.serviceWorker.register('./sw.js',{updateViaCache:'none'})
      .then(()=>navigator.serviceWorker.ready).catch(()=>null):null;
    const first=stream.get('ascent');
    first.catch(()=>{});
    const code=await shaderTask;
    const compile=d.compile(code.orbit);
    const walking=stream.get('walk');
    walking.catch(()=>{});
    d.random();
    stream.onprogress=u=>{
      if(!app.running)return;
      $('connect').hidden=false;
      $('connect').textContent=(localCopy?'准备场景':'加载场景')+'  '+Math.min(99,Math.floor(u*100))+'%';
    };
    let loaded=false;
    const info=setInterval(()=>{
      if(loaded)stream.meter(.54+.405*(1-Math.exp(-performance.now()/2150)),'预热光照与喷流');
    },80);
    const portCode=d.compile(code.port);portCode.catch(()=>{});
    const streamNext=(async()=>{
      await first;
      loaded=true;
      await Promise.all([stream.get('clouds'),stream.get('audio')]);
      app.setReady([10,12,14]);
      const port=Promise.all([stream.get('port'),stream.get('harbour'),portCode]);
      await port;
      app.outside.quay=new Quay(d);app.outside.mist=new Smoke(d);
      app.setReady([15,28]);
    })();
    streamNext.catch(()=>{});
    try{await Promise.all([first,walking,compile])}finally{clearInterval(info)}
    stream.meter(.99,'点亮场景');
    const actors=edition.frames>502?d.compile(code.room):null;
    actors?.catch(()=>{});
    app.playing=false;await app.open();openReel(app);
    if(app.test)window.lab=app;
    // Only change network priority for a genuinely slow, cold first visit.
    // The same bundles and checksums are used for both paths.
    const phased=!!actors&&stream.stats.online>0&&stream.stats.ready.ascent>1250;
    stream.stats.phased=phased;
    if(phased)app.prime();
    const room=!actors?Promise.resolve():phased?
      streamNext.then(()=>startRoom(app,stream,actors,true)):startRoom(app,stream,actors);
    const livery=(phased?room:streamNext).then(()=>stream.files.livery?stream.get('livery'):null);
    const music=edition.files.score?livery.then(()=>stream.get('score')):Promise.resolve();
    await Promise.all([streamNext,livery,room,music]);
    app.showcase.available();
    if(!app.playing)app.dirty=true;
    await stream.finish();
    const registration=sw?await Promise.race([sw,pauseTask(4500)]):null;
    const ok=registration&&await stream.cache&&!stream.stats.noStorage;
    // The interactive scene never waits for film media. On demand the current
    // shot goes first. Once the scene is ready the rest can fill the offline cache.
    stream.stats.complete=performance.now();
    const reel=app.inset.reel;
    const mb=((stream.total+reel.size)/1e6).toFixed(1);
    if(!localCopy)$('connect').textContent='准备原片对比';
    const complete=await reel.prime();
    if(ok&&complete)await stream.prune().catch(()=>{});
    $('receipt').textContent=edition.version+'  /  '+(d.lite?'轻量纹理 · ':'')+mb+' MB  /  '+
      (localCopy?'内置素材':ok&&complete?'缓存就绪':'在线放映');
    $('connect').textContent=!complete?'部分原片未就绪':localCopy?'全部就绪':ok?'离线可用':'全部就绪';
    setTimeout(()=>{$('connect').hidden=true},2100);
    stream.reelStats.complete=performance.now();
  } catch(err) {if(theatre){theatre.running=false;theatre.sound.stop()}showError(err)}
}
main();

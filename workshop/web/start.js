'use strict';
const edition=/*DATA*/null;
const compressedCode=/*GPU*/null;
let theatre;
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
    await app.open();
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

'use strict';
const $=id=>document.getElementById(id);
const localCopy=!!$('asset-ascent');
const cacheRoot='astra63-data-v3-'+new URL('.',location.href).pathname;
function decode64(input) {
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(input).buffer;
  const bytes=atob(input),out=new Uint8Array(bytes.length);
  for(let i=0;i<out.length;i++)out[i]=bytes.charCodeAt(i);
  return out.buffer;
}
async function inflateText(value){
  const s=new Blob([decode64(value)]).stream().pipeThrough(new DecompressionStream('gzip'));
  return JSON.parse(await new Response(s).text());
}
function showError(error) {
  $('premiere').hidden=true;$('app').inert=false;
  console.error(error);
  const m=String(error?.message||error);
  $('errMessage').textContent=m+(/WebGL|显卡|图形|浮点/.test(m)?'。请使用开启硬件加速的新版浏览器。':'');
  $('failure').hidden=false;
  $('retry').onclick=()=>location.reload();
}
class Stream {
  constructor(device,manifest) {
    this.device=device;
    this.originals=manifest.originals;
    this.reelStats={verified:0,online:0,local:0,cached:0};
    this.files=Object.fromEntries(Object.entries(manifest.files)
      .map(([key,spec])=>[key,{...spec,lite:device.lite,maxTex:device.maxTex,strip:!device.lite&&key!=='ascent'}]));
    if(device.lite){
      // The initial maps are the final maps on memory constrained devices.
      delete this.files.livery;
      $('asset-livery')?.remove();
    }
    this.total=Object.values(this.files).reduce((n,f)=>n+f.size,0);
    this.stats={online:0,local:0,cached:0,verified:0,ready:{},start:performance.now()};
    this.progress={};
    this.tasks=new Map();
    this.cache=localCopy||!window.caches?Promise.resolve(null):caches.open(cacheRoot).catch(()=>null);
    this.unpack=new Unpacker();
    this.done=new Set();
    this.cacheWrites=[];
  }
  notify(key,n) {
    if(this.originals[key])return;
    this.progress[key]=n;
    const spec=this.files[key];
    if(key==='ascent'&&!this.done.has(key)){
      const amount=.07+.42*n/spec.size;
      this.meter(amount,'载入 07 号舱');
    }
    if(this.onprogress)this.onprogress(this.loaded/this.total);
  }
  get loaded(){return Object.values(this.progress).reduce((v,b)=>v+b,0)}
  meter(t,text){
    const value=Math.min(100,Math.floor(t*100));
    $('meter').style.width=value+'%';
    $('percent').textContent=value+'%';
    $('step').textContent=text;
  }
  async request(url,key,spec,attempt) {
    const controller=new AbortController();
    let clock;
    const reset=()=>{
      clearTimeout(clock);
      clock=setTimeout(()=>controller.abort(),16000+6000*attempt);
    };
    reset();
    try{
      const response=await fetch(url,{signal:controller.signal,credentials:'same-origin',cache:attempt?'reload':'default'});
      if(!response.ok)throw Error('下载失败 HTTP '+response.status);
      if(!response.body)return await response.arrayBuffer();
      const reader=response.body.getReader(),dest=new Uint8Array(spec.size);
      let i=0;
      while(true){
        const {done,value}=await reader.read();
        if(done)break;
        reset();
        if(i+value.length>dest.length)throw Error('文件大小与版本不符');
        dest.set(value,i);i+=value.length;
        this.notify(key,i);
      }
      if(i!==dest.length)throw Error('素材未传输完整');
      return dest.buffer;
    } finally{clearTimeout(clock)}
  }
  async read(key) {
    const film=this.originals[key],spec=film||this.files[key];
    const stats=film?this.reelStats:this.stats;
    const decode=async bytes=>{
      if(!film)return this.unpack.decode(bytes,spec);
      if(bytes.byteLength!==spec.size)throw Error('原片文件不完整');
      const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
      if(Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('')!==spec.hash)throw Error('原片校验失败');
      stats.verified++;
      return bytes;
    };
    if(!spec)throw Error('缺少素材索引 '+key);
    const url=new URL('assets/'+spec.file,location.href).href;
    const cache=await this.cache;
    let lastError;
    const embedded=$('asset-'+key);
    if(embedded){
      const raw=decode64(embedded.textContent);
      embedded.remove();
      stats.local+=raw.byteLength;
      this.notify(key,raw.byteLength);
      return decode(raw);
    }
    if(location.protocol==='file:')throw Error('这是网站入口。离线体验请打开随包提供的单文件 HTML');
    if(cache){
      try{
        const hit=await cache.match(url);
        if(hit){
          const value=await decode(await hit.arrayBuffer());
          stats.cached+=spec.size;
          this.notify(key,spec.size);
          return value;
        }
      } catch(_) {await cache.delete(url).catch(()=>{})}
    }
    for(let attempt=0;attempt<3;attempt++){
      try{
        const bytes=await this.request(url,key,spec,attempt);
        // Cache only verified bytes. Response takes its own byte copy
        // before the original ArrayBuffer is transferred to the worker.
        const saved=cache?new Response(bytes,{headers:{'Content-Type':'application/octet-stream'}}):null;
        const decoded=await decode(bytes);
        stats.online+=spec.size;
        if(saved)this.cacheWrites.push(cache.put(url,saved).catch(()=>{this.stats.noStorage=true}));
        return decoded;
      }catch(e){
        lastError=e;
        this.notify(key,0);
        if(attempt<2)await pauseTask(350+650*attempt);
      }
    }
    throw Error('载入 '+(film?'电影原片':spec.label)+' 失败，检查网络后重试。'+(lastError?.message||''));
  }
  get(key){
    if(!this.tasks.has(key)){
      const work=this.read(key).then(async items=>{
        this.stats.verified++;
        if(key==='audio'||key==='score')this[key]=items.sound.buffer;
        else await this.device.upload(items,key!=='ascent');
        this.done.add(key);
        this.stats.ready[key]=Math.round(performance.now()-this.stats.start);
      });
      this.tasks.set(key,work);
      work.catch(()=>this.tasks.delete(key));
    }
    return this.tasks.get(key);
  }
  async finish(){
    await Promise.all(this.cacheWrites);
    this.unpack.close();
  }
  async prune(){
    const storage=await this.cache;
    if(storage&&!this.stats.noStorage){
      // This deployment gets a private, path-scoped cache. Prune stale
      // records only after a complete, verified replacement has landed.
      const keys=await storage.keys().catch(()=>[]);
      const keep=new Set(Object.values({...this.files,...this.originals}).map(s=>new URL('assets/'+s.file,location.href).href));
      if([...keep].every(url=>keys.some(k=>k.url===url))){
        for(const key of keys)if(!keep.has(key.url)&&!this.device.lite)await storage.delete(key).catch(()=>{});
      }
    }
  }
}
class Sound {
  constructor(stream,problem){
    this.source=null;this.on=false;this.stream=stream;this.problem=problem;
  }
  stop(){
    if(this.source){
      const source=this.source,gain=this.level,when=this.ctx.currentTime;
      this.source=null;this.level=null;
      if(gain&&this.ctx.state==='running'){
        // Short de-click ramp at manual cuts, mute and hand-off.
        const previous=gain.gain.value;gain.gain.cancelScheduledValues(when);
        gain.gain.setValueAtTime(previous,when);
        gain.gain.linearRampToValueAtTime(0,when+.012);
        source.onended=()=>{source.disconnect();gain.disconnect()};
        try{source.stop(when+.015)}catch(_){source.onended()}
      }else{
        try{source.stop()}catch(_){}
        source.disconnect();if(gain)gain.disconnect();
      }
    }
  }
  async enable(){
    if(this.on){this.on=false;this.stop();return}
    this.on=true;
    try{
      this.ctx??=new AudioContext({latencyHint:'interactive'});
      await this.ctx.resume();
      if(!this.buffer){
        await this.stream.get('audio');
        this.buffer=await this.ctx.decodeAudioData(this.stream.audio.slice(0));
      }
    }catch(e){
      this.on=false;
      this.problem('声音暂时无法播放');
    }
  }
  sync(app) {
    this.stop();
    const follow=app.showcase.active;
    const buffer=follow?this.score:this.buffer;
    if(!this.on||!buffer||!app.playing||app.pending||app.scrub||document.hidden)return;
    const source=this.ctx.createBufferSource();
    source.buffer=buffer;
    source.playbackRate.value=app.rate;
    const gain=this.level=this.ctx.createGain(),start=this.ctx.currentTime;
    reelGain(gain.gain,start,app.time,app.rate,follow);
    source.connect(gain);gain.connect(this.ctx.destination);
    this.source=source;
    const position=follow?app.showcase.time:app.time/24;
    source.start(0,Math.min(position,buffer.duration-.001));
    this.anchor=this.ctx.currentTime;
    this.pos=position*24;
  }
  drift(t,rate){
    return this.source?Math.abs(t-this.pos-(this.ctx.currentTime-this.anchor)*rate*24):0;
  }
}

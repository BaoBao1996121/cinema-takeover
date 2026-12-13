'use strict';
// Silent excerpts from the supplied movie, keyed by the source-frame numbers
// used in the camera solve. There is no second playback clock or second GL view.
class OriginalReel {
  constructor(panel){
    this.panel=panel;
    this.app=panel.app;
    this.stream=this.app.stream;
    this.clips=Object.entries(this.app.edit.originals).map(([key,s])=>({key,...s}));
    this.size=this.clips.reduce((n,c)=>n+c.size,0);
    this.frames=[];
    this.groups=new Map();
    this.limit=this.app.d.lite?3:4;
    this.horizon=this.app.d.lite?15:31;
    this.native=!window.VideoDecoder||!window.EncodedVideoChunk;
    this.stats={displayed:0,decoded:0,misses:0,fallbacks:0};
    for(const clip of this.clips){
      let key;
      for(const [j,[offset,size]] of clip.samples.entries()){
        const f=clip.at+j;
        if(size>0)key=f;
        this.frames[f]={clip,j,f,n:clip.start+j,key,offset,size};
      }
    }
  }
  load(clip){
    if(!clip.task){
      clip.task=this.stream.read(clip.key).then(data=>clip.data=data).catch(error=>{
        clip.task=null;
        throw error;
      });
    }
    return clip.task;
  }
  async prime(){
    // Requests made by the open window need not wait for this background pass.
    const pending=this.clips.slice();
    const next=async()=>{
      while(pending.length){
        const requested=this.wanted?.clip;
        if(requested&&!requested.data&&requested.task)await requested.task.catch(()=>{});
        const clip=pending.shift();
        if(!clip)break;
        try{await this.load(clip)}catch(_){}
        if(localCopy)await pauseTask(0);
      }
    };
    await Promise.all([next(),next()]);
    await Promise.all(this.stream.cacheWrites);
    return this.clips.every(c=>c.data)&&!this.stream.stats.noStorage;
  }
  dispose(g){
    g.dead=true;
    if(g.decoder&&g.decoder.state!=='closed')g.decoder.close();
    for(const frame of g.cache.values())frame.close();
    g.cache.clear();
    this.groups.delete(g.key);
  }
  clear(){
    for(const g of this.groups.values())this.dispose(g);
    if(this.video){
      this.video.onseeked=this.video.onloadedmetadata=this.video.onerror=null;
      this.video.removeAttribute('src');this.video.load();
      URL.revokeObjectURL(this.url);
      this.video=this.url=this.nativeClip=null;
    }
  }
  hide(){
    this.wanted=null;
    clearTimeout(this.expire);
    this.expire=setTimeout(()=>this.clear(),1700);
  }
  error(clip){
    if(this.wanted?.clip===clip)this.panel.problem();
  }
  // A closed group never publishes a frame, even if a slow download finishes
  // after the user has scrubbed in the other direction or closed the panel.
  async decode(g){
    const first=this.frames[g.key],clip=first.clip;
    let bytes;
    try{bytes=await this.load(clip)}
    catch(_){
      if(!g.dead){this.dispose(g);this.error(clip)}
      return;
    }
    if(g.dead)return;
    let dec;
    try{
      dec=g.decoder=new VideoDecoder({
        output:frame=>{
          const n=Math.round(frame.timestamp*24/1e6);
          const s=this.frames[clip.at+n-clip.start];
          if(g.dead||!s||s.key!==g.key||s.n!==n){frame.close();return}
          g.cache.set(s.f,frame);
          this.stats.decoded++;
          if(s===this.wanted){
            this.panel.present(s,frame);
            this.prepare(s);
          }
        },
        error:()=>{}
      });
      // Keep the short lookahead in system memory, without pinning a pool of
      // hardware decode surfaces on the GPU drawing the interactive scene.
      dec.configure({codec:'vp09.00.40.08',codedWidth:clip.width,codedHeight:clip.height,
        optimizeForLatency:true,hardwareAcceleration:'prefer-software',
        colorSpace:{primaries:'bt709',transfer:'bt709',matrix:'bt709',fullRange:false}});
      let count=0;
      for(let i=g.key;this.frames[i]?.key===g.key;i++){
        const s=this.frames[i];
        dec.decode(new EncodedVideoChunk({type:s.size>0?'key':'delta',
          timestamp:Math.round(s.n*1e6/24),duration:41667,
          data:new Uint8Array(bytes,s.offset,Math.abs(s.size))}));
        count++;
      }
      await dec.flush();
      if(g.cache.size!==count)throw Error('原片帧未完整解码');
    }catch(_){
      if(!g.dead&&!this.native){
        this.native=true;this.stats.fallbacks++;
        this.clear();
        if(this.wanted)this.nativeFrame(this.wanted);
      }
    }finally{
      if(dec&&dec.state!=='closed')dec.close();
      g.decoder=null;
    }
  }
  group(s){
    let g=this.groups.get(s.key);
    if(g)this.groups.delete(s.key);
    else{
      g={key:s.key,cache:new Map()};
      this.decode(g);
    }
    this.groups.set(s.key,g);
    if(this.groups.size>this.limit){
      const oldest=[...this.groups.values()].find(x=>x.key!==this.wanted?.key&&x!==g);
      if(oldest)this.dispose(oldest);
    }
    return g;
  }
  next(s,step){
    const m=this.app;
    if(m.showcase.active){
      const t=m.showcase.time+step/24;
      if(t>=36)return s;
      const {s:v}=m.showcase.route(t,true);
      return this.frames[v.cue.at+v.j];
    }
    const low=m.repeat?s.clip.at:0;
    const len=m.repeat?s.clip.samples.length:this.frames.length;
    return this.frames[low+(s.f-low+step)%len];
  }
  prepare(s){
    // Maintain a bounded rolling lead through shot changes, including short
    // tail groups. On a cold seek let the requested frame take priority.
    const planned=new Set([s.key]);
    for(let step=1;step<=this.horizon&&planned.size<this.limit;){
      const next=this.next(s,step);
      if(!planned.has(next.key)){
        planned.add(next.key);
        this.group(next);
      }
      // The main cut is sequential. Skip to the next actual key packet.
      // In the trailer the edit can also jump backwards or hold a frame.
      if(this.app.showcase.active)step=step===1?7:step+8;
      else{
        step++;
        while(step<=this.horizon&&this.next(s,step).key===next.key)step++;
      }
    }
    if(!localCopy&&s.clip.data){
      for(const step of [28,62]){
        const clip=this.next(s,step).clip;
        if(!clip.task)this.load(clip).catch(()=>{});
      }
    }
  }
  show(f){
    clearTimeout(this.expire);
    const s=this.frames[f];
    if(!s||s.n!==this.app.state.n){this.wanted=null;this.panel.problem();return}
    if(s===this.wanted)return;
    this.wanted=s;
    if(this.native){
      this.panel.waiting();
      this.nativeFrame(s);
      return;
    }
    const g=this.group(s);
    const cached=g.cache.get(f);
    if(cached)this.panel.present(s,cached);
    else{this.stats.misses++;this.panel.waiting()}
    if(cached)this.prepare(s);
    else if(s.clip.data&&g.cache.size)this.prepare(s);
  }
  retry(){
    this.wanted=null;
    this.clear();
    this.show(this.app.frame);
  }
  // Native WebM is a fallback for browsers without WebCodecs. Keep it muted,
  // seek to the interior of the exact frame and ignore all superseded seeks.
  async nativeFrame(s){
    const c=s.clip;
    let buf;
    try{buf=await this.load(c)}
    catch(_){this.error(c);return}
    if(this.wanted!==s)return;
    if(this.nativeClip!==c){
      this.clear();
      const v=this.video=document.createElement('video');
      v.muted=true;v.preload='auto';v.playsInline=true;
      this.nativeClip=c;
      this.url=URL.createObjectURL(new Blob([buf],{type:'video/webm'}));
      v.onerror=()=>this.error(c);
      v.onloadedmetadata=()=>this.seekNative();
      v.onseeked=()=>{
        if(v!==this.video||!this.wanted||v.seeking)return;
        const s=this.wanted;
        if(s.clip!==c)return;
        if(Math.floor(v.currentTime*24)!==s.j){this.seekNative();return}
        this.panel.present(s,v);
      };
      v.src=this.url;
    }else this.seekNative();
  }
  seekNative(){
    const s=this.wanted,v=this.video;
    if(s&&s.clip===this.nativeClip&&v?.readyState>=1)v.currentTime=(s.j+.38)/24;
  }
}

'use strict';
const raf = () => new Promise(done=>requestAnimationFrame(done));
const pauseTask = ms => new Promise(done=>setTimeout(done,ms));
const clamp = (v,a,b) => Math.max(a,Math.min(b,v));
const lerp = (a,b,t) => a+(b-a)*t;
const smooth = (a,b,v) => {const t=clamp((v-a)/(b-a),0,1);return t*t*(3-2*t)};
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const size = a => Math.hypot(a[0],a[1],a[2]);
const times = (a,t) => [a[0]*t,a[1]*t,a[2]*t];
const plus = (a,b,t=1) => [a[0]+t*b[0],a[1]+t*b[1],a[2]+t*b[2]];
const minus = (a,b) => [a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit = v => times(v,1/(size(v)||1));
const identity = new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
const zero = [0,0,0], axisZ=[0,0,1], axisY=[0,1,0], east=[1,0];
function mul(a,b) {
  const m=new Float32Array(16);
  for (let i=0;i<16;i+=4) for (let j=0;j<4;j++)
    m[i+j]=a[j]*b[i]+a[4+j]*b[i+1]+a[8+j]*b[i+2]+a[12+j]*b[i+3];
  return m;
}
function point(m,v,t=1) {
  const x=v[0],y=v[1],z=v[2];
  return [m[0]*x+m[4]*y+m[8]*z+m[12]*t,
    m[1]*x+m[5]*y+m[9]*z+m[13]*t,
    m[2]*x+m[6]*y+m[10]*z+m[14]*t];
}
function inverseDir(m,v) {
  return [m[0]*v[0]+m[1]*v[1]+m[2]*v[2],
          m[4]*v[0]+m[5]*v[1]+m[6]*v[2],
          m[8]*v[0]+m[9]*v[1]+m[10]*v[2]];
}
function matrix(x,y,z,w,p) {
  return new Float32Array([
    x[0],y[0],z[0],w[0], x[1],y[1],z[1],w[1], x[2],y[2],z[2],w[2],
    -dot(x,p),-dot(y,p),-dot(z,p),-dot(w,p)]);
}
function lens(cam,ratio,near=.083,far=13000,offset=eastZero) {
  const {e,d,r,u,f}=cam, w=500/f;
  const x=plus(times(r,1/w),d,offset[0]),y=plus(times(u,1/(w*ratio)),d,offset[1]);
  const vp=matrix(x,y,times(d,(far+near)/(far-near)),d,e);
  vp[14]-=2*far*near/(far-near);
  return vp;
}
function sunMatrix(sun,origin,sx,sy,sz,up=axisZ) {
  const r=unit(cross(sun,up)),t=cross(r,sun);
  const m=matrix(times(r,1/sx),times(t,1/sy),times(sun,-1/sz),zero,origin);
  m[15]=1;
  return m;
}
const eastZero=[0,0];
function frustum(m) {
  const f=new Float32Array(24);
  for(let j=0;j<6;j++)for(let i=0;i<4;i++)
    f[j*4+i]=m[i*4+3]+m[i*4+(j>>1)]*((j&1)?-1:1);
  return f;
}
function inBox(f,p,h) {
  for(let i=0;i<24;i+=4){
    if(f[i]*p[0]+f[i+1]*p[1]+f[i+2]*p[2]+f[i+3]+
      Math.abs(f[i])*h[0]+Math.abs(f[i+1])*h[1]+Math.abs(f[i+2])*h[2]<0)return false;
  }
  return true;
}
function camera(a,start=0) {
  return {e:a.slice(start,start+3),d:a.slice(start+3,start+6),r:a.slice(start+6,start+9),
          u:a.slice(start+9,start+12),f:a[start+12]};
}
function frameAt(entry,j) {
  const {data,meta:{shape}}=entry;
  return data.subarray(j*shape[1],(j+1)*shape[1]);
}
class Program {
  constructor(device,name,[vs,fs]){
    const g=this.g=device.g;
    this.device=device;
    this.name=name;
    this.start=performance.now();
    const p=this.id=g.createProgram();
    this.parts=[vs,fs].map((code,i)=>{
      const part=g.createShader(i?g.FRAGMENT_SHADER:g.VERTEX_SHADER);
      g.shaderSource(part,code);g.compileShader(part);g.attachShader(p,part);
      return part;
    });
    g.linkProgram(p);
  }
  async ready() {
    const {g,id:p,device:d}=this;
    if (d.parallel) {
      while(!g.getProgramParameter(p,d.parallel.COMPLETION_STATUS_KHR)) {
        if(g.isContextLost())throw Error('图形设备已断开');
        await pauseTask(12);
      }
    }
    if(g.isContextLost())throw Error('图形设备已断开');
    if(!g.getProgramParameter(p,g.LINK_STATUS)){
      const reason=this.parts.map(sh=>g.getShaderInfoLog(sh)).join('\n')+g.getProgramInfoLog(p);
      throw Error(this.name+' 无法编译 '+reason.slice(0,440));
    }
    for(const s of this.parts){g.detachShader(p,s);g.deleteShader(s)}
    this.parts=null;
    const locations=this.locations=Object.create(null);
    g.useProgram(p);
    d.current=this;
    const count=g.getProgramParameter(p,g.ACTIVE_UNIFORMS);
    let unit=0;
    for(let i=0;i<count;i++){
      const info=g.getActiveUniform(p,i), loc=g.getUniformLocation(p,info.name);
      const key=info.name.replace(/\[0\]$/,'');
      const record=locations[key]={loc,type:info.type,count:info.size};
      if([g.SAMPLER_2D,g.SAMPLER_3D,g.SAMPLER_2D_ARRAY,g.UNSIGNED_INT_SAMPLER_2D].includes(info.type)){
        record.tex=unit;
        g.uniform1i(loc,unit++);
      }
      if(key==='maxSteps')g.uniform1i(loc,256);
    }
    d.stats.compiles[this.name]=Math.round(performance.now()-this.start);
    d.p[this.name]=this;
    return this;
  }
  use(values) {
    const {g,locations:m,device:d}=this;
    if(d.current!==this){d.current=this;g.useProgram(this.id)}
    for (const k in values){
      const u=m[k];if(!u)continue;
      const v=values[k],l=u.loc;
      if(v==null) throw Error(this.name+' 缺少 '+k);
      switch(u.type){
        case 5126:if(u.count>1)g.uniform1fv(l,v);else g.uniform1f(l,v);break;
        case 35664:g.uniform2fv(l,v);break;
        case 35665:g.uniform3fv(l,v);break;
        case 35666:g.uniform4fv(l,v);break;
        case 35676:g.uniformMatrix4fv(l,false,v);break;
        case 5124:case 35670:g.uniform1i(l,v);break;
        default:d.bind(u.tex,v);
      }
    }
    return this;
  }
  draw(target,values) {
    this.device.target(target);
    this.use(values);
    this.g.bindVertexArray(null);
    this.g.drawArrays(this.g.TRIANGLES,0,3);
  }
}
class Geometry {
  constructor(d,entry) {
    const g=this.g=d.g, {meta,vertices,indices}=entry;
    this.device=d;
    this.count=indices.length;
    this.vertCount=meta.v;
    this.type=indices.BYTES_PER_ELEMENT===2?g.UNSIGNED_SHORT:g.UNSIGNED_INT;
    this.axes={qLo:meta.lo,qSize:meta.span,qWhite:meta.white,qBias:meta.bias||0};
    this.half=times(meta.span,.5);
    this.center=plus(meta.lo,this.half);
    this.vao=g.createVertexArray();
    g.bindVertexArray(this.vao);
    this.vbo=d.buffer(g.ARRAY_BUFFER,vertices);
    this.ebo=d.buffer(g.ELEMENT_ARRAY_BUFFER,indices);
    const attr=(j,n,type,norm,off)=>{
      g.enableVertexAttribArray(j);g.vertexAttribPointer(j,n,type,norm,20,off);
    };
    attr(0,4,g.UNSIGNED_SHORT,true,0);
    attr(1,4,g.BYTE,true,8);
    attr(2,4,g.UNSIGNED_BYTE,true,12);
    attr(3,1,g.UNSIGNED_SHORT,true,6);
    attr(4,2,meta.half?g.HALF_FLOAT:g.UNSIGNED_SHORT,!meta.half,16);
    g.bindVertexArray(null);
    this.bytes=vertices.byteLength+indices.byteLength;
    d.stats.meshBytes+=this.bytes;
    d.stats.triangles+=this.count/3;
  }
  draw(p,instances=1) {
    p.use(this.axes);
    this.g.bindVertexArray(this.vao);
    if(instances===1)this.g.drawElements(4,this.count,this.type,0);
    else this.g.drawElementsInstanced(4,this.count,this.type,0,instances);
    this.device.calls++;
    this.device.faces+=instances*this.count/3;
  }
  dispose(){
    const g=this.g;
    g.deleteBuffer(this.vbo);g.deleteBuffer(this.ebo);
    g.deleteVertexArray(this.vao);
    this.device.stats.meshBytes-=this.bytes;
    this.device.stats.triangles-=this.count/3;
  }
}

class Device {
  constructor(canvas) {
    this.canvas=canvas;
    const g=this.g=canvas.getContext('webgl2',{alpha:false,antialias:false,
      premultipliedAlpha:false,depth:false,stencil:false,preserveDrawingBuffer:false,
      powerPreference:'high-performance',desynchronized:false});
    if(!g)throw Error('当前浏览器的 WebGL 2 未启用');
    if(!g.getExtension('EXT_color_buffer_float')&&!g.getExtension('EXT_color_buffer_half_float'))
      throw Error('这台设备不支持半浮点光照缓冲');
    this.precise=!!(g.getExtension('EXT_color_buffer_float')&&g.getExtension('OES_texture_float_linear'));
    this.parallel=g.getExtension('KHR_parallel_shader_compile');
    this.timer=g.getExtension('EXT_disjoint_timer_query_webgl2');
    this.anisotropic=g.getExtension('EXT_texture_filter_anisotropic');
    this.maxAniso=this.anisotropic?g.getParameter(this.anisotropic.MAX_TEXTURE_MAX_ANISOTROPY_EXT):1;
    this.maxTex=g.getParameter(g.MAX_TEXTURE_SIZE);
    this.p={};this.a={};this.current=null;
    this.r={};this.units=[];
    this.stats={compiles:{},triangles:0,meshBytes:0,imageBytes:0};
    this.calls=this.faces=0;
    this.waiting=[];
    this.frameMs=null;
    g.pixelStorei(g.UNPACK_ALIGNMENT,1);
    g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL,g.NONE);
    g.clearColor(0,0,0,0);
    g.blendFunc(g.ONE,g.ONE);
    g.disable(g.DITHER);
  }
  async compile(dict) {
    const list=Object.entries(dict).map(([name,src])=>new Program(this,name,src));
    await Promise.all(list.map(p=>p.ready()));
  }
  begin(){
    this.calls=this.faces=0;
    const {g,timer,waiting}=this;
    if(!timer||waiting.length>=10 && !g.getQueryParameter(waiting[0],g.QUERY_RESULT_AVAILABLE))return;
    const bad=g.getParameter(timer.GPU_DISJOINT_EXT);
    while(waiting.length&&(bad||g.getQueryParameter(waiting[0],g.QUERY_RESULT_AVAILABLE))){
      const q=waiting.shift();
      if(!bad)this.frameMs=g.getQueryParameter(q,g.QUERY_RESULT)/1e6;
      g.deleteQuery(q);
    }
    this.query=g.createQuery();
    g.beginQuery(timer.TIME_ELAPSED_EXT,this.query);
  }
  end(){
    if(this.query){
      this.g.endQuery(this.timer.TIME_ELAPSED_EXT);
      this.waiting.push(this.query);
      this.query=null;
    }
  }
  buffer(kind,data,hint=this.g.STATIC_DRAW) {
    const g=this.g,b=g.createBuffer();
    g.bindBuffer(kind,b);
    g.bufferData(kind,data,hint);
    return b;
  }
  bind(slot,tex) {
    if (this.units[slot]===tex)return;
    const g=this.g;
    if(!tex?.id)throw Error('纹理未就绪');
    g.activeTexture(g.TEXTURE0+slot);
    g.bindTexture(tex.type,tex.id);
    this.units[slot]=tex;
  }
  tex(w,h,options={}) {
    const g=this.g;
    const {data=null,bitmap=null,z=0,wrap=false,nearest=false,mip=false,
      aniso=1,format=g.RGBA8}=options;
    const type=z?g.TEXTURE_3D:g.TEXTURE_2D;
    const tex={id:g.createTexture(),w,h,z,type};
    this.bind(0,tex);
    const levels=mip?1+Math.floor(Math.log2(Math.max(w,h,z))):1;
    if(z)g.texStorage3D(type,levels,format,w,h,z);
    else g.texStorage2D(type,levels,format,w,h);
    const fil=nearest?g.NEAREST:g.LINEAR;
    g.texParameteri(type,g.TEXTURE_MIN_FILTER,mip?g.LINEAR_MIPMAP_LINEAR:fil);
    g.texParameteri(type,g.TEXTURE_MAG_FILTER,fil);
    for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T,g.TEXTURE_WRAP_R])
      g.texParameteri(type,k,wrap?g.REPEAT:g.CLAMP_TO_EDGE);
    if(this.anisotropic&&aniso>1)
      g.texParameterf(type,this.anisotropic.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(this.maxAniso,aniso));
    const layout=format===g.R8?g.RED:g.RGBA;
    if(bitmap)g.texSubImage2D(type,0,0,0,g.RGBA,g.UNSIGNED_BYTE,bitmap);
    if(data){
      if(z)g.texSubImage3D(type,0,0,0,0,w,h,z,layout,g.UNSIGNED_BYTE,data);
      else g.texSubImage2D(type,0,0,0,w,h,layout,g.UNSIGNED_BYTE,data);
    }
    if(mip&&!options.deferred)g.generateMipmap(type);
    this.units[0]=null;g.bindTexture(type,null);
    tex.dispose=()=>g.deleteTexture(tex.id);
    return tex;
  }
  fbo(w,h,depth=false,format=this.g.RGBA16F) {
    const g=this.g,fb=g.createFramebuffer(),target={w,h,fb};
    this.target(target);
    if(format){
      target.col=this.tex(w,h,{format});
      g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,target.col.id,0);
    } else {
      g.drawBuffers([g.NONE]);
      g.readBuffer(g.NONE);
    }
    if(depth){
      target.depth=this.tex(w,h,{format:g.DEPTH_COMPONENT24,nearest:true});
      g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,target.depth.id,0);
    }
    if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)
      throw Error('无法创建 '+w+' × '+h+' 渲染缓冲');
    target.dispose=()=>{
      if(target.col)target.col.dispose();
      if(target.depth)target.depth.dispose();
      g.deleteFramebuffer(fb);
    };
    return target;
  }
  target(fb,mask=0) {
    const g=this.g;
    if(!fb&&this.redirect)fb=this.redirect;
    g.bindFramebuffer(g.FRAMEBUFFER,fb?fb.fb:null);
    g.viewport(0,0,fb?fb.w:this.w,fb?fb.h:this.h);
    if(mask)g.clear(mask);
  }
  fit(w,h) {
    if(this.w===w&&this.h===h)return;
    this.w=this.canvas.width=w;
    this.h=this.canvas.height=h;
    this.ratio=h/w;this.pixel=[1/w,1/h];
    for(const b of Object.values(this.r))b.dispose();
    this.r=this.buffers(w,h);
    this.target(null);
  }
  buffers(w,h){
    const r={};
    r.geo=this.fbo(w,h,true,this.precise?this.g.RGBA32F:this.g.RGBA16F);
    r.lit=this.fbo(w,h);
    r.frame=this.fbo(w,h);
    r.sky=this.fbo((w*.75)|0,(h*.75)|0);
    r.half=this.fbo(w>>3,h>>3);
    r.blur=this.fbo(w>>3,h>>3);
    for(const i of [3,9,27])r['glow'+i]=this.fbo(Math.floor(w/i),Math.floor(h/i));
    return r;
  }
  async flushFrame(){
    const {g}=this;
    const finished=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);
    g.flush();
    for(let n=0;n<200&&!g.isContextLost();n++){
      if(g.clientWaitSync(finished,0,0)!==g.TIMEOUT_EXPIRED)break;
      await pauseTask(5);
    }
    if(finished)g.deleteSync(finished);
  }
  warmup(rig,state){
    // Force the driver to build the shader variants before the first cabin cut.
    const {g,r,w,h,ratio,pixel}=this;
    if(!this.warm){
      const w=this.lite?368:560,h=Math.round(w*692/1920);
      this.warm={w,h,r:this.buffers(w,h),image:this.fbo(w,h,false,g.RGBA8)};
    }
    const t=this.warm;
    try{
      this.r=t.r;this.w=t.w;this.h=t.h;
      this.ratio=t.h/t.w;this.pixel=[1/t.w,1/t.h];
      this.redirect=t.image;
      rig.paint(state,state.cam,true);
    }finally{
      this.r=r;this.w=w;this.h=h;this.ratio=ratio;this.pixel=pixel;
      this.redirect=null;this.target(null);
    }
  }
  random(){
    // The native seed has no bearing on poses. Create the two stationary
    // noise fields locally to avoid transferring 3 MiB of incompressible data.
    const g=this.g;
    let seed=0x1953a722;
    const noise=n=>{
      const u=new Uint32Array(n>>2);
      for(let i=0;i<u.length;i++){
        seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;
        u[i]=seed;
      }
      return new Uint8Array(u.buffer);
    };
    this.a.grain=this.tex(1024,1024,{format:g.R8,data:noise(1024**2),wrap:true});
    this.a.vol=this.tex(128,128,{format:g.R8,data:noise(128**3),z:128,wrap:true});
    this.a.black=this.tex(2,2);
  }
  install(id,item) {
    const g=this.g, m=item.meta;
    let result=item;
    if(m?.kind==='mesh')result=new Geometry(this,item);
    if(m?.kind==='image'){
      result=item.uploaded||this.tex(m.width,m.height,{bitmap:item.bitmap,mip:m.mip!==false,wrap:m.wrap,
        aniso:m.aniso,nearest:m.nearest});
      if(item.bitmap)item.bitmap.close();
      result.bytes=m.width*m.height*4*(m.mip===false?1:4/3);
      this.stats.imageBytes+=result.bytes;
      if(id.endsWith('HD')){
        const name=id.slice(0,-2),prior=this.a[name];
        if(prior?.dispose){
          this.stats.imageBytes-=prior.bytes||0;
          prior.dispose();this.a[name]=result;
        }
      }
    }
    if(m?.plain) {
      const [h,w,ch]=m.shape;
      result=this.tex(w,h,{data:item.data,nearest:m.nearest,mip:m.mip,format:ch===4?g.RGBA8:g.R8});
    }
    if(m?.volume) {
      const [z,h,w,ch=1]=m.shape;
      result=this.tex(w,h,{data:item.data,z,mip:m.mip,format:ch===1?g.R8:g.RGBA8,
        wrap:m.wrap,nearest:m.nearest});
    }
    this.a[id]=result;
  }
  async imagePage(item){
    const {g}=this,m=item.meta;
    const storage=this.tex(m.width,m.height,{deferred:true,mip:m.mip!==false,
      wrap:m.wrap,aniso:m.aniso,nearest:m.nearest});
    let y=0;
    for(const part of item.parts){
      // Rendering or a separate upload can bind a different slot at any await.
      g.activeTexture(g.TEXTURE0);
      this.bind(0,storage);
      g.texSubImage2D(g.TEXTURE_2D,0,0,y,g.RGBA,g.UNSIGNED_BYTE,part);
      y+=part.height;part.close();
      if(y<m.height)await raf();
    }
    if(m.mip!==false)g.generateMipmap(g.TEXTURE_2D);
    this.units[0]=null;g.bindTexture(g.TEXTURE_2D,null);
    item.uploaded=storage;
  }
  async upload(entries,yieldToUI=true){
    let t=performance.now();
    for(const [key,val] of Object.entries(entries)){
      if(val.parts)await this.imagePage(val);
      this.install(key,val);
      delete entries[key];
      if(yieldToUI&&(val.meta?.width*val.meta?.height>=2300000||performance.now()-t>3.2)) {
        await raf();
        t=performance.now();
      }
    }
    // getError is a synchronizing read. Wait without blocking animation
    // until this upload has retired, especially on 4k mip generation.
    if(yieldToUI)await this.flushFrame();
    this.check('素材');
  }
  check(label){
    const n=this.g.getError();
    if(n)throw Error(label+' · WebGL 0x'+n.toString(16));
  }
}

'use strict';
// This function is also the worker body, including for the file:// build.
function makeDecoder() {
  'use strict';
  const utf8 = new TextDecoder();
  const types = {u1:Uint8Array,i1:Int8Array,u2:Uint16Array,i2:Int16Array,u4:Uint32Array,f4:Float32Array};
  function geometry(bytes, rec, send) {
    const {v,n} = rec, bits = v < 65536 ? 2 : 4;
    if (bytes.length !== v * 18 + n * bits) throw Error('模型数据长度不符');
    const vertices = new ArrayBuffer(v*20);
    const raw = new Uint8Array(vertices), words = new Uint16Array(vertices);
    // Reassemble little endian streams, modulo the attribute width.
    // Position, material, normal, tint and UV share one GPU buffer.
    let at=0;
    for (const [offset, count, size] of [[0,3,2],[6,1,2],[8,3,1],[12,3,1],[16,2,2]]) {
      for (let lane=0;lane<count;lane++,at+=v*size) {
        let d=0;
        if (size===1) {
          for (let j=0,k=offset+lane;j<v;j++,k+=20) raw[k]=(d+=bytes[at+j]);
        } else {
          for (let j=0,k=offset/2+lane;j<v;j++,k+=10)
            words[k]=(d+=bytes[at+j] | bytes[at+v+j]<<8);
        }
      }
    }
    const indices=bits===2?new Uint16Array(n):new Uint32Array(n);
    let id=0;
    if (bits===2) {
      for(let i=0;i<n;i++) indices[i]=(id+=bytes[at+i] | bytes[at+n+i]<<8);
    } else {
      for(let i=0;i<n;i++) indices[i]=(id+=bytes[at+i] | bytes[at+n+i]<<8 |
        bytes[at+2*n+i]<<16 | bytes[at+3*n+i]<<24);
    }
    send.push(vertices,indices.buffer);
    return {meta:rec,vertices,indices};
  }
  function array(bytes,meta,send) {
    const T=types[meta.type],data=new T(bytes.length/T.BYTES_PER_ELEMENT);
    if (!meta.delta) new Uint8Array(data.buffer).set(bytes);
    else {
      const n=meta.shape[0],raw=new Uint8Array(data.buffer),stride=bytes.length/n;
      for (let i=0;i<stride;i++) {
        for (let j=0,k=i;j<n;j++,k+=stride) raw[k]=bytes[i*n+j];
      }
      for (let i=data.length/n;i<data.length;i++) data[i]+=data[i-data.length/n];
    }
    send.push(data.buffer);
    return {meta,data};
  }
  async function decode(packed, spec) {
    if (packed.byteLength!==spec.size) throw Error('文件下载不完整');
    if (!globalThis.crypto?.subtle) throw Error('请通过 HTTPS 或本地 HTML 体验');
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',packed));
    const hex=Array.from(digest,i=>i.toString(16).padStart(2,'0')).join('');
    if(hex!==spec.hash)throw Error('素材校验失败');
    const source=new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'));
    const raw=await new Response(source).arrayBuffer();
    const h=new DataView(raw),length=h.getUint32(4,true);
    if (h.getUint32(0,false)!==0x52483033 || raw.byteLength!==spec.raw)throw Error('素材版本不匹配');
    const index=JSON.parse(utf8.decode(new Uint8Array(raw,8,length)));
    const start=(8+length+3)&~3;
    const result={},send=[];
    await Promise.all(Object.entries(index).map(async ([name,rec])=>{
      const bytes=new Uint8Array(raw,start+rec.offset,rec.bytes);
      switch(rec.kind) {
        case 'mesh': result[name]=geometry(bytes,rec,send);break;
        case 'array':result[name]=array(bytes,rec,send);break;
        case 'image': {
          const options={premultiplyAlpha:'none',colorSpaceConversion:'none'};
          const extent=Math.max(rec.width,rec.height);
          const limit=spec.lite?(/^uv\d+_/.test(name)?1920:1696):extent;
          const scale=Math.min(1,limit/extent,spec.maxTex/extent);
          // Lighting pages are addressed in their original pixel space.
          // Other surfaces use normalized UVs. Decode low-memory levels
          // off-thread so the unscaled image never reaches the GPU.
          if(scale<1&&!name.startsWith('lamp')){
            options.resizeWidth=Math.round(rec.width*scale);
            options.resizeHeight=Math.round(rec.height*scale);
            options.resizeQuality='high';
          }
          const bitmap=await createImageBitmap(new Blob([bytes],{type:'image/webp'}),options);
          rec.width=bitmap.width;rec.height=bitmap.height;
          const stripe=spec.strip&&bitmap.width*bitmap.height>3090000;
          if(stripe){
            // Large WebP pages can cost >60 ms in one DOM->GL copy on D3D.
            // Crop identical, unpremultiplied pixels off the main thread.
            const w=bitmap.width, h=bitmap.height;
            const step=Math.max(64,Math.floor(1440000/w/4)*4);
            const parts=[];
            try{
              for(let y=0;y<h;y+=step){
                parts.push(await createImageBitmap(bitmap,0,y,w,Math.min(step,h-y),
                  {colorSpaceConversion:'none',premultiplyAlpha:'none'}));
              }
              result[name]={meta:rec,parts};send.push(...parts);
              bitmap.close();
            }catch(_){
              for(const part of parts)part.close();
              result[name]={meta:rec,bitmap};send.push(bitmap);
            }
          }else{
            result[name]={meta:rec,bitmap};send.push(bitmap);
          }
          break;
        }
        case 'json':result[name]=JSON.parse(utf8.decode(bytes));break;
        case 'sound': {
          const buffer=bytes.slice().buffer;
          send.push(buffer);
          result[name]={meta:rec,buffer};
          break;
        }
        default:throw Error('未知素材类型');
      }
    }));
    return {result,send};
  }
  return decode;
}

function runDecoder() {
  const decode=makeDecoder();
  self.onmessage=async ({data:{token,packed,spec}})=>{
    try {
      const {result,send}=await decode(packed,spec);
      self.postMessage({token,result},send);
    } catch(err) {
      self.postMessage({token,error:String(err.message||err)});
    }
  };
}

class Unpacker {
  constructor() {
    const code=makeDecoder.toString()+'\n('+runDecoder.toString()+')();';
    const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
    this.jobs=new Map();
    this.token=0;
    try {
      this.w=new Worker(url);
      this.w.onmessage=({data:{token,result,error}})=>{
        const job=this.jobs.get(token);
        if(!job)return;
        this.jobs.delete(token);
        if(error)job.reject(Error(error));
        else job.resolve(result);
      };
      this.w.onerror=e=>{
        this.w.terminate();this.w=null;
        for (const job of this.jobs.values()) job.reject(Error(e.message||'解码线程不可用'));
        this.jobs.clear();
      };
    } catch(e){this.w=null}
    URL.revokeObjectURL(url);
  }
  async decode(packed,spec) {
    if(!this.w) return (await makeDecoder()(packed,spec)).result;
    const token=++this.token;
    return new Promise((resolve,reject)=>{
      this.jobs.set(token,{resolve,reject});
      this.w.postMessage({token,packed,spec},[packed]);
    });
  }
  close(){if(this.w)this.w.terminate();this.w=null}
}

'use strict';
function halfTable() {
  const out=new Float32Array(65536);
  for(let i=0;i<65536;i++){
    const e=(i>>10)&31,f=i&1023;
    out[i]=(i&32768?-1:1)*(e===0?f*2**-24:(1+f/1024)*2**(e-15));
  }
  return out;
}
// Rebin moving emitters in world space. Empty groups cost just one texel
// lookup. The density/light fields are independent of the viewing ray and
// are reused even if the user turns the camera while paused.
class Smoke {
  constructor(d){
    this.d=d;
    this.last=-1;
    this.half=halfTable();
  }
  initialize(){
    const d=this.d,g=d.g;
    const n=d.lite||d.maxTex<2912?1:2;
    this.dims=[112*n,80*n,52*n];
    const [x,y,z]=this.dims,w=x*13,h=y*z/13;
    this.size=.64/n;
    this.bins=Array.from({length:(x/8)*(y/8)*(z/4)},()=>[]);
    this.map=new Uint32Array(1024*512);
    this.groupTex=d.tex(1024,512,{format:g.R32UI,nearest:true});
    this.jetData=new Float32Array(256*8);
    this.jetTex=d.tex(512,1,{format:g.RGBA32F,nearest:true});
    this.cloud=d.fbo(w,h,false,g.R8);
    this.light=d.fbo(w,h,false,g.RGBA8);
  }
  index(k,j) {
    const d=this.d,g=d.g,src=d.a['jets'+k].data,table=d.a['counts'+k];
    const begin=table[j]*8,count=table[j+1]-table[j];
    const [X,Y,Z]=this.dims,xn=X/8,yn=Y/8,zn=Z/4;
    const dx=this.size*8,dz=this.size*4;
    const b=this.bins,L=this.half,A=this.jetData;
    for (const arr of b)arr.length=0;
    const halo=1.761,margin=Math.sqrt(2.104);
    for(let i=0;i<count;i++){
      const start=begin+i*8;
      for(let j=0;j<8;j++)A[i*8+j]=L[src[start+j]];
      const o=i*8,x=A[o]+35.84,y=A[o+1]+28.8,z=A[o+2]+3.2;
      const a=A[o+4],c=A[o+5],e=A[o+6];
      const rx=a*margin+halo,ry=c*margin+halo,rz=e*margin+halo;
      const sx=Math.max(0,Math.floor((x-rx)/dx)),tx=Math.min(xn,Math.floor((x+rx)/dx)+1);
      const sy=Math.max(0,Math.floor((y-ry)/dx)),ty=Math.min(yn,Math.floor((y+ry)/dx)+1);
      const sz=Math.max(0,Math.floor((z-rz)/dz)),tz=Math.min(zn,Math.floor((z+rz)/dz)+1);
      A[o+4]=1/a; A[o+5]=1/c; A[o+6]=1/e;
      for(let iz=sz;iz<tz;iz++) {
        const w=Math.max(0,Math.abs((iz+.5)*dz-z)-dz*.5-halo)/e;
        for(let iy=sy;iy<ty;iy++){
          const v=Math.max(0,Math.abs((iy+.5)*dx-y)-dx*.5-halo)/c;
          const row=(iz*yn+iy)*xn,rest=2.104-v*v-w*w;
          if(rest<0)continue;
          for(let ix=sx;ix<tx;ix++){
            const u=Math.max(0,Math.abs((ix+.5)*dx-x)-dx*.5-halo)/a;
            if(u*u<rest)b[row+ix].push(i);
          }
        }
      }
    }
    const ids=this.map;
    let pos=b.length;
    for(let i=0;i<b.length;i++){
      const group=b[i];
      ids[i]=(pos<<9)|group.length;
      for (let j=0;j<group.length;j++) ids[pos++]=group[j];
    }
    if(pos>ids.length)throw Error('蒸汽网格容量不足');
    d.bind(0,this.groupTex);
    g.texSubImage2D(g.TEXTURE_2D,0,0,0,1024,Math.ceil(pos/1024),g.RED_INTEGER,g.UNSIGNED_INT,ids);
    d.bind(0,this.jetTex);
    g.texSubImage2D(g.TEXTURE_2D,0,0,0,512,1,g.RGBA,g.FLOAT,A);
  }
  prepare(state,cam,settings){
    const {k,j,n,alt}=state;
    if(k!==15&&k!==28)return null;
    const p=minus([0,-3.2,13.44-alt],cam.e);
    if(dot(cam.d,p)+dot([35.84,25.6,16.64],cam.d.map(Math.abs))<=0||dot(p,p)>1440**2)return null;
    if(!this.cloud)this.initialize();
    const {d}=this;
    if(n!==this.last){
      this.index(k,j);
      const u={...settings,cell:this.size,grid:this.dims};
      d.p.density.draw(this.cloud,{...u,jets:this.jetTex,groups:this.groupTex,rolls:d.a.rolls});
      d.p.scatter.draw(this.light,{...u,rawCloud:this.cloud.col});
      this.last=n;
    }
    return {cell:this.size,grid:this.dims,plumes:this.light.col,harbourAir:1};
  }
}

'use strict';
// Port and street actors are world-fixed. Bone poses for all instances
// share one half-float texture; scrubbing needs no previous-frame state.
class Quay {
  constructor(d) {
    this.d=d;
    this.staticKey=0;this.dynamicKey='';
    this.fixed=null;this.on=false;
    this.bins=['rustica','pier','dock','platform','tower','service','arch','horizon'];
    this.packet=null;this.pose=0;
  }
  prepare(state,cam,settings,car) {
    const d=this.d,{g,p,a}=d,{k,n,alt,sun,VP}=Object.assign({},state,settings);
    const shift=this.shift=[0,0,state.row[19]];
    const cameraW=plus(cam.e,axisZ,alt);
    const f=frustum(lens({...cam,e:cameraW},d.ratio));
    const mode=[8,10,15].includes(k)?15:28;
    const layers=this.bins.concat(mode===15?'busy':'clear').map(id=>a[id]).filter(Boolean);
    this.visible=layers.filter(b=>inBox(f,b.center,b.half));
    this.shoe=inBox(f,plus(a.sled.center,shift),a.sled.half);
    this.on=this.visible.length>0||this.shoe;
    if(!this.on)return;
    this.people=size(cameraW)<320;
    if(!this.fixed) {
      const w=d.lite?1536:Math.min(4096,d.maxTex),j=d.lite?1024:2048;
      this.fixed=d.fbo(w,w,true,0);this.dynamic=d.fbo(j,j,true,0);
    }
    if(this.staticKey!==k) {
      this.stationSpace=sunMatrix(sun,[0,-11,8],74,68,238);
      this.roadSpace=sunMatrix(sun,[0,-18,0],41,42,129);
      d.target(this.fixed,g.DEPTH_BUFFER_BIT);
      p.dockdepth.use({VP:this.stationSpace,offsetZ:0,shift:zero,turn:east});
      for(const b of layers)b.draw(p.dockdepth);
      this.staticKey=k;
    }
    if(this.people&&a.run15) {
      const pose=k===15?n:28;
      if(pose!==this.pose) {
        const src=a['run'+(k===15?15:28)], len=src.meta.shape[1];
        if(!this.packet) {
          const rows=Math.ceil(Math.max(a.run15.meta.shape[1],a.run28.meta.shape[1])/256);
          this.packet=d.tex(256,rows,{nearest:true,format:g.RGBA16F});
          this.data=new Uint16Array(rows*256*4);
        }
        this.groups=a['gang'+(k===15?15:28)];
        const pos=k===15?state.j*len*4:0;
        this.data.set(src.data.subarray(pos,pos+len*4));
        d.bind(0,this.packet);
        g.texSubImage2D(g.TEXTURE_2D,0,0,0,256,Math.ceil(len/256),g.RGBA,g.HALF_FLOAT,this.data);
        this.pose=pose;
      }
    } else this.people=false;
    const dyn=k+'_'+(this.people||alt<113?n:0)+(this.people?'a':'b');
    if(this.dynamicKey!==dyn) {
      d.target(this.dynamic,g.DEPTH_BUFFER_BIT);
      if(alt<113){
        p.depth.use({VP:this.roadSpace,shift:[0,0,alt],turn:east});
        car.draw(p.depth);
      }
      const basic={VP:this.roadSpace,offsetZ:0,shift,turn:east};
      p.dockdepth.use(basic);a.sled.draw(p.dockdepth);
      if(this.people)this.dispatch(p.motordepth,basic);
      this.dynamicKey=dyn;
    }
  }
  dispatch(prog,base) {
    prog.use({...base,packets:this.packet,shift:zero});
    for(const [key,count,base,stride] of this.groups) {
      prog.use({firstPacket:base,words:stride});
      this.d.a['road_'+key].draw(prog,count);
    }
  }
  draw(settings) {
    if(!this.on)return;
    const {p,a}=this.d;
    const base={...settings,permanent:this.fixed.depth,traffic:this.dynamic.depth,
      signage:a.labels,stationSpace:this.stationSpace,roadSpace:this.roadSpace,
      turn:east,shift:zero,offsetZ:settings.altitude};
    p.land.use(base);
    for(const b of this.visible)b.draw(p.land);
    if(this.shoe){p.land.use({shift:this.shift});a.sled.draw(p.land)}
    if(this.people)this.dispatch(p.motor,base);
  }
}

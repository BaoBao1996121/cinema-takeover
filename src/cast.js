'use strict';
class FacialMotion {
  constructor(d,i,mesh) {
    const {g,a}=d;
    this.g=g;this.mesh=mesh;
    this.data=new Float32Array(mesh.vertCount*6);
    [this.stops,this.channels]=a['signals'+i];
    this.ids=a['address'+i].data;
    this.shapes=a['delta'+i].data;
    g.bindVertexArray(mesh.vao);
    this.vbo=d.buffer(g.ARRAY_BUFFER,this.data.byteLength,g.DYNAMIC_DRAW);
    for(let j=0;j<2;j++) {
      g.enableVertexAttribArray(5+j);
      g.vertexAttribPointer(5+j,3,g.FLOAT,false,24,12*j);
    }
    g.bindVertexArray(null);
    this.before=null;
  }
  apply(weights) {
    if(this.before&&this.channels.every(k=>weights[k]===this.before[k]))return;
    this.before=weights;
    const {g,shapes:t,stops,channels,ids,data:b}=this;
    b.fill(0);
    for(let k=0;k<channels.length;k++){
      const w=weights[channels[k]]/8704;
      if(!w)continue;
      for(let j=stops[k],end=stops[k+1];j<end;j++){
        const i=ids[j]*6,o=j*6;
        b[i]+=w*t[o];b[i+1]+=w*t[o+1];b[i+2]+=w*t[o+2];
        b[i+3]+=w*t[o+3];b[i+4]+=w*t[o+4];b[i+5]+=w*t[o+5];
      }
    }
    g.bindBuffer(g.ARRAY_BUFFER,this.vbo);
    g.bufferSubData(g.ARRAY_BUFFER,0,b);
  }
}
function attachArm(d,item,raw,keys){
  const g=d.g;
  const data=raw.data;
  if(data.length!==keys.length*item.vertCount*6)throw Error('手臂动作与网格不匹配');
  for(let i=0;i<data.length;i+=6){
    data[i]*=4;data[i+1]*=4;data[i+2]*=4;
    data[i+3]*=8;data[i+4]*=8;data[i+5]*=8;
  }
  const vbo=d.buffer(g.ARRAY_BUFFER,data),step=item.vertCount*12;
  let last=0;
  item.pose=value=>{
    let j=1;
    while(j<keys.length-1&&keys[j]<value)j++;
    if(j!==last) {
      g.bindVertexArray(item.vao);
      g.bindBuffer(g.ARRAY_BUFFER,vbo);
      for(let m=0;m<4;m++){
        g.enableVertexAttribArray(m+5);
        g.vertexAttribPointer(m+5,3,g.SHORT,true,12,(j-1+(m>>1))*step+6*(m%2));
      }
      g.bindVertexArray(null);
      last=j;
    }
    return (value-keys[j-1])/(keys[j]-keys[j-1]);
  };
}
class Actor {
  constructor(d,i){
    this.d=d;this.i=i;
    const {a}=d;
    this.head=a['head'+i];
    this.face=a['expression'+i];
    this.hair=a['hair'+i];
    this.specs=a['specs'+i];
    this.rig=new FacialMotion(d,i,this.face);
    this.lastKey=null;
    this.staticMaps={seatNo:i,withSpecs:this.specs?1:0,portrait:a['portrait'+i],costume:a['costume'+i],
      contactField:a['contact'+i],observation:a['observation'+i],eyeHome:a['pupil'+i],
      skinOn:1,hasContact:1,apertureOn:1,grain:a.grain,diagnostic:0,measureMaterial:0};
    this.pages=a['pages'+i];
    this.lights={};
    const lamp=a['lampSheet'+i];
    if(lamp){
      this.staticMaps.lightSheet=lamp.size;
      this.staticMaps.lightingBook=a['lamp'+i];
      lamp.entries.forEach(([k,n],j)=>(this.lights[k]??=[]).push([n,j%8*384,Math.floor(j/8)*208]));
    }
    this.attachGestures();
    this.previous=null;
    this.shadow=null;
  }
  attachGestures() {
    const {d,i}=this,{a}=d;
    for(const piece of ['hands','sleeves']){
      const key=piece+(i===2?'_point':'_raise')+i;
      if(!a[key]||!a['deform'+key])continue;
      attachArm(d,a[key],a['deform'+key],a['armKeys'+i]);
      delete a['deform'+key];
    }
  }
  illuminate(state,light){
    const {a}=this.d;
    const u=this.lights[state.k],v=this.lights[light.other];
    const w=u?1-light.mix:0,t=v?light.mix:0;
    if(!(w+t))return {lightingStrength:0,lightingBook:a.black,lightSheet:[1,1]};
    const near=t?v.at(light.end):[0,0,0];
    let rect=[near[1],near[2],near[1],near[2]],phase=0;
    if(w>0){
      let j=0;
      while(j<u.length-1&&u[j+1][0]<=state.n)j++;
      const l=u[j],r=u[Math.min(j+1,u.length-1)];
      phase=clamp((state.n-l[0])/Math.max(1,r[0]-l[0]),0,1);
      rect=[l[1],l[2],r[1],r[2]];
    }
    return {lightingStrength:w+t,lightingPhase:phase,lightingRect:rect,lightLink:[near[1],near[2],t/(w+t)]};
  }
  place(s,cam,vp,light) {
    const d=this.d,i=this.i,{a,g,p}=d,t=s.tracks[i-1];
    const root=t.subarray(0,16),inv=t.subarray(16,32),model=t.subarray(32,48),
          chair=t.subarray(48,64),scale=t[64],morph=t.subarray(71,92);
    const VP=mul(vp,root),F=frustum(VP);
    this.active=inBox(F,[0,-60,17],[46,83,71]);
    if(!this.active)return;
    this.close=inBox(F,[0,-2,-4],[18,26,21]);
    const sun=times(point(inv,light.sun,0),scale);
    const eye=point(inv,cam.e),toView=minus(eye,model.subarray(12,15));
    const look=unit(inverseDir(model,toView)),axis=times(point(inv,cam.d,0),scale*scale);
    const u=clamp((.992-dot(look,t.subarray(65,68)))/.427,0,1);
    let support=u**1.21*(1.38-.38*u);
    if(i===4)support=Math.max(support,.828*smooth(0,92,198-size(toView)));
    const LS=sunMatrix(sun,[1,-13,-2],54,54,144,axisY);
    const pg0=this.pages[t[94]],pg1=this.pages[t[95]];
    if(!pg0||!pg1)throw Error('表情时间码缺失 · '+i+'/'+s.n);
    if(!this.shadow){
      const w=d.lite?768:1536;
      this.shadow=d.fbo(w,w,true,0);
    }
    const earL=point(model,[-8.024,.243,-4.502]),earR=point(model,[7.911,.597,-4.268]);
    const local={seatNo:i,jaw:morph[4],earL,earR,bodyMotion:t.subarray(68,71)};
    this.base={...local,...this.staticMaps,VP,LS,eye,sun,sightAxis:axis,
      tile0:a[pg0[0]],tile1:a[pg1[0]],open0:a[pg0[0]],open1:a[pg1[0]],
      uvSkin0:pg0[1],uvSkin1:pg1[1],uvOpen0:pg0[2],uvOpen1:pg1[2],skinMip:pg0[3],
      tilePhase:t[96],lipSpan:t.subarray(97,99),gaze:t.subarray(99,101),fillLight:t.subarray(101,104),
      lid:morph.subarray(0,2),offAxis:support,headView:look,takeNo:s.k,daylight:light.day,
      lamp:light.lamp,cutBlend:light.cutBlend,shadowMap:this.shadow.depth,
      ...this.illuminate(s,light)};
    const arm=['','_held','_point','_raise'][t[92]];
    const pressed=[Math.max(0,-model[8]),Math.max(0,model[8])];
    const part=[a.chair,a['tunic'+i],a['trousers'+i],a['sleeves'+arm+i],a['hands'+arm+i],a['roses'+i]];
    this.models=part.map((obj,j)=>{
      if(!obj)return null;
      const margin=obj.pose?[38,51,57]:[5,5,5];
      return {obj,show:inBox(F,obj.center,plus(obj.half,margin)),
        uniforms:{model:j?identity:chair,cloth:j?pressed:[-1,0],yoke:j===1?1:0,
          bodyPart:j,handPhase:obj.pose?obj.pose(t[93]):0,facial:0}};
    });
    this.headValues={model,cloth:eastZero,bodyPart:0,yoke:0,handPhase:0};
    if(this.previous!==s.n||light.mix!==this.blend){
      this.rig.apply(morph);
      d.target(this.shadow,g.DEPTH_BUFFER_BIT);
      p.castdepth.use({...local,VP:LS});
      this.draw(p.castdepth);
      this.previous=s.n;this.blend=light.mix;
    }
  }
  draw(depth=null){
    if(!this.active)return;
    const {p}=this.d;
    if(depth||this.close) {
      const face=depth||p.face;
      if(!depth)face.use(this.base);
      face.use({...this.headValues,facial:1});
      this.face.draw(face);
      face.use({facial:0});this.head.draw(face);
      if(this.specs)this.specs.draw(face);
      const hair=depth||p.hair;
      if(!depth)hair.use({...this.base,...this.headValues,facial:0});
      this.hair.draw(hair);
    }
    const suit=depth||p.suit;
    if(!depth)suit.use(this.base);
    for(const part of this.models){
      if(!part||(!depth&&!part.show))continue;
      suit.use(part.uniforms);
      part.obj.draw(suit);
    }
  }
}

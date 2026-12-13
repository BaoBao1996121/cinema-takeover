'use strict';
// Local metre space centred on the moving car. The rig and dock translate
// relative to it. Camera vectors are free to leave the surveyed trajectory.
class Outside {
  constructor(d) {
    this.d=d;
    this.key=0;
    this.shadow=null;
    this.quay=null;
    this.mist=null;
  }
  at(cue,t) {
    const {a}=this.d, j=t-cue.at;
    const row=frameAt(a['rail'+cue.shot],j);
    return {cue,j,n:cue.start+j,k:cue.shot,row,cam:camera(row),offset:eastZero,
            alt:row[13],track:row.subarray(20,23)};
  }
  paint(state,cam,film) {
    const d=this.d,{g,a,p,r,w,h,ratio,pixel}=d;
    const {j,k,n,row:v}=state;
    const axes=a['sky'+k],sun=axes.sun,altitude=v[13];
    const VP=lens(cam,ratio), eye=cam.e;
    const x=500/cam.f, y=x*ratio;
    const peers=v[23];
    const settings={...axes,VP,eye,forward:cam.d,rdx:times(cam.r,x),rdy:times(cam.u,y),
      altitude,clock:(n-27960)/24,stage:k,sourceFrame:n,vol:a.vol,grain:a.grain,pixel,
      maquette:0,fire:v[14],boost:v[15],trail:v[16],friction:v[17],glare:v[18],
      hasFriends:peers,companionA:v.subarray(24,27),companionB:v.subarray(29,32),
      marine:a.marineHD||a.marine,inlet:a.inletHD||a.inlet};
    const car=k<15?a.car7:a.car2;
    const base={turn:east,shift:zero};
    g.enable(g.DEPTH_TEST);
    if(this.key!==k){
      if(!this.shadow){
        const edge=d.lite?1280:Math.min(3072,d.maxTex);
        this.shadow=d.fbo(edge,edge,true,0);
      }
      this.key=k;
      this.ls=sunMatrix(sun,zero,27,27,34);
      d.target(this.shadow,g.DEPTH_BUFFER_BIT);
      p.depth.use({...base,VP:this.ls});
      car.draw(p.depth);
      a.guide.draw(p.depth);
    }
    if(this.quay)this.quay.prepare(state,cam,settings,car);
    d.target(r.geo,g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
    p.lift.use({...settings,...base,book:a.bookHD||a.book,ceramic:a.ceramic,LS:this.ls,
                shadowMap:this.shadow.depth,remote:0});
    car.draw(p.lift);
    a.guide.draw(p.lift);
    a['bundle'+k].draw(p.lift);
    for(let i=0;i<peers;i++){
      const b=24+i*5,shift=v.subarray(b,b+3),turn=v.subarray(b+3,b+5);
      p.lift.use({shift,turn,remote:1});
      a.convoy.draw(p.lift);
      if(dot(minus(shift,eye),cam.d)>-29)(i===0&&a.car2?a.car2:a.car7).draw(p.lift);
    }
    if(dot(minus(state.track,eye),cam.d)>-195){
      p.mill.use({...settings,shift:state.track,turn:east});
      a.crown.draw(p.mill);
      if(k===8)a.collector.draw(p.mill);
    }
    if(this.quay)this.quay.draw(settings);
    g.disable(g.DEPTH_TEST);
    p.firmament.draw(r.sky,{...settings,survey:a['survey'+k]||a.survey10||a.survey8});
    const stage={...settings,sky:r.sky.col,hull:r.geo.col};
    const companions=k===14&&n>28347;
    if(companions)p.glide.draw(r.frame,stage);
    p.aerial.draw(r.lit,{...stage,passage:companions?r.frame.col:a.black});
    const steam=this.mist?.prepare(state,cam,settings);
    let baseLight=r.lit,target=r.frame;
    if(steam||k===14||altitude+eye[2]>=640) {
      p.fog.draw(r.frame,{...stage,engine:r.lit.col,harbourAir:0,plumes:a.black,rolls:a.rolls||a.vol,cell:.32,grid:[224,160,104],...steam});
      baseLight=r.frame;target=r.lit;
    }
    if(settings.friction>.001){
      d.target(baseLight);
      p.cinder.use({...settings,geometry:r.geo.col});
      g.bindVertexArray(null);g.enable(g.BLEND);
      g.drawArrays(g.TRIANGLES,0,492*4*6);
      g.disable(g.BLEND);
    }
    let image=baseLight.col;
    if(film){
      p.exposure.draw(target,{...settings,dh:v.subarray(67,69),before:lens(camera(v,41),ratio),
        after:lens(camera(v,54),ratio),aperture:w/1920,phase:0,image});
      image=target.col;
    }
    const post=p.optical,b=r.blur,l=r.half;
    post.draw(l,{...settings,action:1,image,blur:a.black,pixel:[1.53/w,1.53/h]});
    post.draw(b,{action:2,image:l.col,pixel:[1.24/l.w,0]});
    post.draw(l,{action:2,image:b.col,pixel:[0,1.24/b.h]});
    post.draw(null,{action:3,image,blur:l.col,pixel,flareAxis:[-dot(cam.r,sun),-dot(cam.u,sun)],
                    lightCurve:v.subarray(34,38),lightOffset:v.subarray(38,41)});
  }
}

'use strict';
const stops={39:2.28,42:3.537,43:1.621,44:1.17,45:1.471,46:1.067};
class Room {
  constructor(d){
    this.d=d;
    this.cast=[1,2,3,4].map(i=>new Actor(d,i));
    this.book=d.a.sequence;
  }
  at(cue,t){
    const k=cue.shot,j=t-cue.at,n=cue.start+j,{a}=this.d;
    const v=frameAt(a['scene'+k],j);
    const tracks=[1,2,3,4].map(i=>frameAt(a['stage'+k+'_'+i],j));
    const heads=tracks.map(q=>point(q.subarray(0,16),point(q.subarray(32,48),[0,2.7,-4.5])));
    const offset=v.slice(13,15);
    const cam=camera(v);cam.off=offset;
    return {cue,j,k,n,cam,offset,pivot:v.slice(15,18),focus:v.slice(18,21),row:v,tracks,heads,alt:0};
  }
  lighting(s,eye) {
    const {k,n}=s,{suns,eyes,links,lights}=this.book;
    let sun=suns[k],mix=0,other=k,end=0;
    let values=Array.from(s.row.subarray(21));
    for(const [center,j,b] of links[k]||[]){
      const gap=Math.abs(n-center);
      if(gap>=7.5)continue;
      const u=smooth(0,158,size(minus(eye,eyes[k])));
      if(u<1e-7)break;
      const v=smooth(0,158,size(minus(eye,eyes[j])));
      mix=(1-smooth(0,7.5,gap))*u/(u+v);
      other=j;end=b;
      values=values.map((x,i)=>lerp(x,lights[j].at(b)[i],mix));
      sun=unit(plus(sun,minus(suns[j],sun),mix));
      break;
    }
    const [day,beam,sky,edge,bounce,glare]=values;
    return {sun,other,mix,end,day,beam,sky,lamp:[beam,edge,bounce,glare],cutBlend:[other,mix]};
  }
  walls(s,vp,cam,light){
    const {a,p}=this.d;
    p.cabin.use({VP:vp,eye:cam.e,opticalAxis:cam.d,diagnostic:0,daylight:light.day,beam:light.beam,
      secs:(s.n-29791)/24,skyLamp:light.sky,windSide:s.k,cutBlend:light.cutBlend,
      fabric:a.upholstery,grain:a.grain,retraction:0,setCells:a.setCells||a.vol,
      setLight:a.setLight||a.vol,setGrid:a.gridOrigin||[0,0,0,1],setPower:a.setLight?1:0});
    const F=frustum(vp),lateral=smooth(202,256,-cam.e[0]),axial=smooth(165,239,cam.e[2]);
    for(const label of a.walls) {
      if(label==='vestibule'&&axial<=0&&lateral<=0)continue;
      const obj=a['hall_'+label];
      const phase=label==='forward'?axial:label==='port'?lateral:0;
      if(phase>=.999999)continue;
      const shift=234*phase;
      if(inBox(F,plus(obj.center,axisY,shift),obj.half)){
        p.cabin.use({retraction:shift});obj.draw(p.cabin);
      }
    }
  }
  paint(s,cam,film) {
    const d=this.d,{g,p,r,a,pixel}=d;
    const light=this.lighting(s,cam.e);
    const near=clamp((size(minus(cam.e,[0,-21,3]))-295)*.219,.31,8.18);
    const vp=lens(cam,d.ratio,near,3230,cam.off||s.offset);
    g.enable(g.DEPTH_TEST);
    for(const actor of this.cast)actor.place(s,cam,vp,light);
    d.target(r.geo,g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
    for(const actor of this.cast)actor.draw();
    this.walls(s,vp,cam,light);
    g.disable(g.DEPTH_TEST);
    const focal=cam.f*d.w*.001;
    p.ambience.draw(r.frame,{actor:r.geo.col,grain:a.grain,amount:1,subsurface:1,focal,pixel});
    let previous=r.frame;
    for(const scale of [3,9,27]){
      const target=r['glow'+scale];
      p.gather.draw(target,{tex:previous.col,stepSize:[1.226/previous.w,1.226/previous.h],gate:scale===3?1:0});
      previous=target;
    }
    const focus=film?Math.max(2,dot(cam.d,minus(s.focus,cam.e))):-1;
    const aperture=film?lerp(stops[s.k],stops[light.other],light.mix):.385;
    p.glass.draw(null,{tex:r.frame.col,geom:r.geo.col,grain:a.grain,pixel,
      glow0:r.glow3.col,glow1:r.glow9.col,glow2:r.glow27.col,focus,focal,lamp:light.lamp,
      takeNo:s.k,cutBlend:light.cutBlend,aperture,diagnostic:0});
  }
}
async function startRoom(app,stream,ready,phased=false){
  const fetchKeys=async keys=>{
    const batch=keys.filter(key=>!!stream.files[key]);
    for(let i=0;i<batch.length;i+=2)await Promise.all(batch.slice(i,i+2).map(k=>stream.get(k)));
  };
  const d=app.d;
  const needed=['performance','cabin','cast1','skin1','cast2','skin2','cast3','skin3','act3','cast4','skin4','lamps','act2','lightgrid','dress1','dress2','dress3','dress4'];
  if(phased){
    // Shot 39 has both hands at rest. Its 129 frames give us time to
    // decode the gesture tracks without spending that time in a loading screen.
    const later=['act2','act3'];
    await Promise.all([ready,fetchKeys(needed.filter(k=>!later.includes(k)))]);
    for(const i of [2,3]){
      const track=d.a['stage39_'+i];
      const n=app.cues.find(c=>c.shot===39);
      for(let j=0;j<n.end-n.start;j++){
        if(frameAt(track,j)[92]!==0)throw Error('舱内首镜需要手势素材，请更新素材版本');
      }
    }
    app.room=new Room(d);
    if(app.nav.air&&!app.pending){
      await raf();
      d.warmup(app.room,app.room.at(app.find(502),502));
      await d.flushFrame();
    }
    app.setReady([39]);
    await fetchKeys(later);
    for(const actor of app.room.cast)actor.attachGestures();
  }else{
    await Promise.all([ready,fetchKeys(needed)]);
    app.room=new Room(d);
  }
  // Force creation of driver-side material variants before the cabin cut.
  // Prewarm on a scratch target. It is never used as the reference video.
  for(const index of phased?[779,762]:[502,779,762]){
    if(!app.nav.air||app.pending)break;
    const cue=app.find(index);
    await raf();
    d.warmup(app.room,app.room.at(cue,index));
    await d.flushFrame();
  }
  app.setReady([39,42,43,44,45,46]);
}

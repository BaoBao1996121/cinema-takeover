// Direction on the WebGL stage. All cues are evaluated in the actual player.
(()=>{
const app=theatre,nav=app.nav,d=app.d;
app.pause(false);app.running=false;nav.release();
const t2=Math.PI/180;
function aim(eye,target,f,up=axisZ,roll=0) {
  const d=unit(minus(target,eye));
  const right=unit(cross(d,up));
  const r=rotate(right,d,roll*t2);
  const u=cross(r,d);
  return {e:eye,d,r,u,f,off:eastZero};
}
function blend(a,b,t){
  const d=unit(plus(a.d,minus(b.d,a.d),t));
  const u=unit(cross(plus(a.r,minus(b.r,a.r),t),d));
  return {e:plus(a.e,minus(b.e,a.e),t),d,r:cross(d,u),u,f:lerp(a.f,b.f,t),
    off:[lerp(a.off?.[0]||0,b.off?.[0]||0,t),lerp(a.off?.[1]||0,b.off?.[1]||0,t)]};
}
function curve(points,t){
  const n=points.length;
  if(t<=points[0][0])return points[0].slice(1);
  if(t>=points[n-1][0])return points[n-1].slice(1);
  let i=0;
  while(i<n-2&&points[i+1][0]<t)i++;
  const a=points[Math.max(0,i-1)],b=points[i],c=points[i+1],d=points[Math.min(n-1,i+2)];
  const span=c[0]-b[0],u=(t-b[0])/span,m=u*u*(3-2*u);
  return b.map((v,j)=>lerp(v,c[j],m)+span*u*(1-u)*((1-u)*(c[j]-a[j])/(c[0]-a[0])-u*(d[j]-v)/(d[0]-b[0]))).slice(1);
}
const filmAt=(n)=>{
  const c=app.cues.find(c=>c.start<=n&&n<c.end);
  if(!c)throw Error('No source '+n);
  return (n<29791?app.outside:app.room).at(c,c.at+n-c.start);
};
const freeze=filmAt(28093);
const root=freeze.cam;
const bearing=Math.atan2(-root.e[0],-root.e[1])/t2;
const angle=Math.asin(-root.e[2]/size(root.e))/t2;
const route=[
 [5.85,bearing,angle,size(root.e),root.f,0,0,0,0],
 [6.25,bearing-4,angle-2,67,655,0,0,0,0],
 [7,-54,8,55,565,1,1,0,-4],
 [7.95,-104,-13,54,609,1,1,0,-8],
 [8.92,-156,-29,60,677,1,0,-1,-4],
 [9.96,-202,-36,73,715,0,0,-1,2],
 [10.64,-231,-27,57,644,0,0,0,5],
 [11.55,-245,-6,43,625,-2,0,.5,5],
 [12.25,-273,4,32,590,-2,-1,0,3],
 [12.94,-307,13,40,525,-6,-2,.5,-7],
 [13.94,-378,38,72,566,0,0,-3,-4],
 [14.5,-391,33,88,640,0,0,-4,0]
];
const orbitAt=t=>{
  const [a,b,v,f,x,y,z,r]=curve(route,t);
  const m=markCam(0,a,b,v,f,[x,y,z]);
  const c=aim(m.e,[x,y,z],f,axisZ,r);
  return blend(root,c,smooth(5.9,6.63,t));
};
const cabin=[
 [19.85,-164,57,540,3,1,0,4590,.5],
 [20.4,-149,43,436,3,1,0,3610,0],
 [21,-102,14,232,1,-1,1,1570,-2],
 [21.86,-53,0,116,-2,-5,3,806,-2],
 [22.54,-16,-4,94,6,-5,0,701,0],
 [23.35,19,7,114,20,-11,2,566,2],
 [24.25,45,11,133,52,-11,0,640,1],
 [25.1,64,8,112,91,-7,7,840,-1],
 [25.75,83,3,102,102,-6,10,735,0],
 [26.4,109,1,109,109,-6,10,713,0],
 [27.0,131,1,134,95,-7,10,660,0]
];
const overview=[
 [16,-118,18,157,0,-20,0,495,-1],
 [17,-59,14,158,1,-15,3,512,-.7],
 [18,2,8,157,2,-11,1,588,0],
 [19,42,10,143,1,-9,0,800,1]
];
const port=[
 [28,-27,-48,4,-6,-16,1,491,-3],
 [28.7,-16,-41,2.6,-2,-19,1.5,531,-2],
 [29.45,-4,-40,1.3,0,-20,1.5,480,0],
 [30.1,8,-44,2,0,-8,1,593,1]
];
function spline(points,t,up=axisY){
  const [x,y,z,X,Y,Z,f,r]=curve(points,t);
  return aim([x,y,z],[X,Y,Z],f,up,r);
}
function story(t,small=false) {
  const step=x=>Math.floor(x*24+.00001);
  let s,cam,gate=0,section;
  if(t<4) {
    s=filmAt(t<2?27968+step(t):28045+step(t-2));
    section='rail';
  }else if(t<14){
    const frame=99+Math.max(0,step(t-10));
    const cue=app.find(frame);
    s=app.outside.at(cue,frame);
    section=t<5.9?'hold':t<10?'orbit':'dive';
    gate=smooth(5.93,6.67,t);
    if(t>5.9)cam=orbitAt(t);
  }else if(t<16){
    s=filmAt(28301+step(t-14)); section='drop';
    const u=t-14;
    const x=lerp(-37,18,u*.5);
    const f24=u*24;
    const z=2678-lerp(s.alt,filmAt(s.n+1).alt,f24-Math.floor(f24+1e-5));
    const target=[0,0,-2];
    cam=aim([x,-57,z],target,lerp(1080,663,smooth(.1,1.2,u)),axisZ,-5+u*4);
    gate=1-smooth(1.45,1.99,u);
  }else if(t<19){
    s=filmAt(29806+step(t-16));section='wide';
    if(!small){
      cam=spline(overview,t);
      gate=0;
    }
  }else if(t<28){
    s=filmAt(Math.min(30209,29995+step(t-19)));section='talk';
    if(t>=19.92&&t<26.98&&!small){
      cam=blend(s.cam,spline(cabin,t),smooth(19.92,20.67,t));
      gate=smooth(19.98,20.68,t);
    }
  }else if(t<30){
    s=filmAt(28384+step(t-28));section='yard';
    cam=spline(port,t,axisZ);gate=smooth(28,28.44,t);
  }else if(t<33){
    s=filmAt(29091+step(t-30));section='launch';
    const q=t-30;
    const a=lerp(13,37,smooth(.14,2.5,q)),b=lerp(2,42,smooth(.4,2.7,q));
    const v=lerp(62,73,smooth(1.2,2.9,q));
    const m=markCam(0,a,b,v,707,zero);
    cam=aim([m.e[0],m.e[1],Math.max(m.e[2],3.1-s.alt)],[0,0,0],lerp(807,687,q/3),axisZ,4*Math.sin(q*1.6));gate=1;
  }else if(t<34){
    s=filmAt(28207+step(t-33));section='blast';
  }else if(t<36){
    s=filmAt(28333+step(t-34));section='endFlight';
  }else{s=filmAt(28380);section='tail'}
  if(small){gate=0;cam=null}
  return {s,cam:cam||s.cam,film:!cam,gate,section};
}
async function render({t,width=960,small=false,height,raw=false,upright=false,overrun=false}){
  const result=story(t,small||(!overrun&&t>=26.5&&t<27.0));
  const {s,cam,film,gate,section}=result;
  const requested=height||Math.round(width*(small?692/1920:upright?16/9:9/16)/2)*2;
  d.fit(width,requested);
  const u=cam.off||s.offset;
  const lens={...cam,off:[u[0],u[1]*(692/1920)/d.ratio]};
  if(upright&&!small){
    // Vertical framing: expose real additional sky and deck, leave space for the live inset.
    const zoom=t<2?1.74:t<14?curve([[2,1.23],[5.92,1.18],[7.4,1.24],[9.9,1.38],[11.38,1.17],[12.7,1.03],[13.99,1.72]],t)[0]:
      t<16?1.24:t<19?1.46:t<26.5?curve([[19,1.76],[19.865,1.76],[20.84,1.445],[21.8,1.56],[22.7,1.43],[23.9,1.261],[24.95,1.48],[25.55,1.59],[26.55,1.44]],t)[0]:t<28?1.66:t<30?1.29:t<33?1.33:t<34?1.16:2.15;
    lens.f=zoom*cam.f;
    lens.off=[u[0]*zoom,lens.off[1]*zoom+(s.k>=39?.14:0)];
  }
  const rig=s.k<39?app.outside:app.room;
  rig.paint(s,lens,film);
  d.check('镜头 '+t);
  nav.state=s;
  nav.air=s.k<39;
  const info={tag:section,t,source:s.n,k:s.k,frame:s.cue.at+s.j,free:!film,gate,
    blocked:!film&&nav.hit(cam.e),position:Array.from(cam.e)};
  if(raw)return info;
  const jpg=await new Promise(done=>d.canvas.toBlob(done,'image/jpeg',width<1280?.93:.986));
  return {info,jpg};
}
window.direct={story,render,filmAt};
})()

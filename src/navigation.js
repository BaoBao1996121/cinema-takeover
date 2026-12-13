'use strict';
const outerMarks=[[-24,-8,66,678],[69,-26,76,720],[144,9,87,774],[39,76,81,648],[-158,-27,91,830],[12,-69,122,774]];
const portMarks=[[24,-7,61,654],[40,-36,61,630],[-7,-6,33,670,0,-25,-.96],[-64,-6,14,589,-5,-21,-.1],[-14,-61,114,680,0,-21,0],[-17,-12,68,705]];
const roomMarks=[[7,12,211,421,-34,-29,0],[-20,12,111,170,1,-8,14],[21,11,146,185,99,-9,11],[-13,7,106,161,-76,-4,9],[-23,7,113,165,-180,-4,9],[157,26,136,255,-16,-13,11]];
const markNames=[
  ['全景','舱侧','舱后','俯视','远望','正下方'],
  ['全景','舱侧','站台','地勤','高处','上空'],
  ['整排','乘员一','乘员二','乘员三','乘员四','椅背后']
];
function rotate(v,axis,a) {
  return plus(plus(times(v,Math.cos(a)),cross(axis,v),Math.sin(a)),axis,dot(axis,v)*(1-Math.cos(a)));
}
function markCam(rig,az,el,len,f,target) {
  const x=az*Math.PI/180, y=el*Math.PI/180, c=Math.cos(y);
  const d=rig===2?[-Math.sin(x)*c,-Math.sin(y),-Math.cos(x)*c]:
                     [-Math.sin(x)*c, Math.cos(x)*c, Math.sin(y)];
  const r=unit(cross(d,rig===2?axisY:axisZ));
  return {d,r,u:cross(r,d),f:rig===2?1000*len/f:f,e:plus(target,d,-len),off:eastZero};
}
class Navigation {
  constructor(device){
    this.d=device;
    this.free=false;
    this.pick=-1;
    this.held=new Set();
    this.stick=eastZero;
    this.rise=0;
    this.orbit=false;
    this.age=0;
    this.anchored=true;
  }
  get rig(){return this.air?(this.state.k===15||this.state.k===28&&this.state.alt<36?1:0):2}
  get film(){return !this.free||(!this.moved&&this.state.n===this.original)}
  get pose(){
    if(!this.free)return this.state.cam;
    if(this.moved||!this.cam.off?.[1])return this.cam;
    // An offset copied from a widescreen lens is measured in gate heights.
    // Adding real image area above and below must not shift its optical axis.
    return {...this.cam,off:[this.cam.off[0],this.cam.off[1]*(692/1920)/this.d.ratio]};
  }
  get up(){return this.air?axisZ:axisY}
  load(state) {
    const old=this.state, switched=old&&((old.k<39)!==(state.k<39)||(old.k<15)!==(state.k<15));
    this.state=state;this.air=state.k<39;
    if(!this.free)return;
    if(switched){this.match();this.preset(0);return}
    if(this.air&&!this.anchored)this.cam.e[2]+=old.alt-state.alt;
    this.cam.e=this.nearest(this.bound(this.cam.e));
  }
  release(){
    this.held.clear();this.stick=eastZero;this.rise=0;this.age=0;
  }
  follow(){this.release();this.free=false;this.pick=-1;this.anchored=true;this.orbit=false}
  match(){
    const s=this.state,c=s.cam;
    this.cam={e:Array.from(c.e),d:Array.from(c.d),r:Array.from(c.r),u:Array.from(c.u),f:c.f,off:s.offset};
    this.target=this.air?zero:s.pivot;
    this.maxF=Math.max(0,(c.f-840)/Math.max(1,size(minus(c.e,this.target))-177));
    this.free=true;this.anchored=true;this.age=0;this.moved=false;this.pick=-1;
    this.axis=this.centre();this.original=s.n;this.initialF=c.f;
  }
  preset(j) {
    if(!this.free)this.match();
    const kind=this.rig;
    const [az,el,len,f,...aim]=[outerMarks,portMarks,roomMarks][kind][j];
    this.target=aim.length?aim:[0,0,0];
    this.anchored=!(kind===1&&(j===2||j===3));
    if(!this.anchored)this.target[2]-=this.state.alt;
    this.cam=markCam(kind,az,el,len,f,this.target);
    this.cam.e=this.nearest(this.bound(this.cam.e));
    this.pick=j;this.moved=true;this.maxF=0;this.initialF=0;
  }
  centre(){
    const {d,r,u,f,off}=this.pose;
    return unit(plus(plus(d,r,-off[0]*500/f),u,-off[1]*500*this.d.ratio/f));
  }
  orient(v,roll=false) {
    const c=this.cam;
    c.d=unit(v);
    if(!roll&&Math.abs(dot(c.d,this.up))<.999999)c.r=unit(cross(c.d,this.up));
    c.u=unit(cross(c.r,c.d));c.r=unit(cross(c.d,c.u));c.off=eastZero;
  }
  control(){
    if(!this.free)this.match();
    if(!this.moved||this.cam.off?.[0]||this.cam.off?.[1])this.orient(this.centre(),true);
    this.moved=true;this.pick=-1;
  }
  look(){this.control();this.orient(minus(this.target,this.cam.e))}
  bound(v){
    const h=this.state.alt;
    return this.air?[clamp(v[0],-880,880),clamp(v[1],-965,965),clamp(v[2],-1.748-h,6000-h)]:
      [clamp(v[0],-345,202),clamp(v[1],-93,80),clamp(v[2],-177,1202)];
  }
  touch(id,x,y,z){
    const item=this.d.a['hit_'+id];
    if(!item)return false;
    const a=item.meta.spec;
    const i=Math.round((x-a[0])/a[3]),j=Math.round((y-a[1])/a[3]),k=Math.round((z-a[2])/a[3]);
    if(i<0||j<0||k<0||i>=a[4]||j>=a[5]||k>=a[6])return false;
    const idx=(i*a[5]+j)*a[6]+k;
    return !!((item.data[idx>>3]>>(7-(idx&7)))&1);
  }
  hit([x,y,z]){
    const s=this.state;
    if(!this.air){
      if((x< -252&&z>237)||this.touch('room',x,y,z))return true;
      for(const h of s.heads)if(((x-h[0])/15.6)**2+((y-h[1])/19.6)**2+((z-h[2])/18.7)**2<1)return true;
      return false;
    }
    if(this.touch('lift',x,y,z))return true;
    const top=z+s.alt;
    if(top<283){
      if(top>=87&&this.touch('tower',x,y,top))return true;
      if(top<98&&(this.touch('port',x,y,top)||this.touch([8,10,15].includes(s.k)?'busy':'clear',x,y,top)))return true;
      if(top<82+s.row[19]&&this.touch('sled',x,y,top-s.row[19]))return true;
      if(top<1.86&&this.road(x,y,top))return true;
    }
    const a=s.track;
    const dz=z-a[2];
    if(dz>-16&&dz<46&&(this.touch('ring',x-a[0],y-a[1],dz)||
      (s.k===8&&this.touch('brake',x-a[0],y-a[1],dz))))return true;
    for(let i=0;i<s.row[23];i++){
      const t=24+i*5;
      if(this.touch('lift',x-s.row[t],y-s.row[t+1],z-s.row[t+2]))return true;
    }
    return false;
  }
  road(x,y,z) {
    const {a}=this.d;
    if(!a.route||Math.abs(x)>87||y< -88||y> -7)return false;
    const n=this.state.k===15?this.state.j:0,busy=[8,10,15].includes(this.state.k);
    const data=a.route.data,info=a.vehicle.data;
    let o=n*a.route.meta.shape[1]*2;
    for(let i=0;i<info.length;i+=8){
      const dx=x-data[o++],dy=y-data[o++];
      if((!busy&&!info[i+7])||z>=info[i+6])continue;
      if(Math.abs(dx*info[i]+dy*info[i+1])<info[i+4]&&Math.abs(dx*info[i+2]+dy*info[i+3])<info[i+5])return true;
    }
    return false;
  }
  nearest(v){
    if(!this.hit(v))return v;
    for(const radius of [.223,.446,.797,1.26,1.91,3.06,4.71,7.14,11,16,22,28,37]){
      for(let i=0;i<72;i++){
        const z=1-(i+.5)/36,r=Math.sqrt(1-z*z),t=i*2.399963;
        const q=this.bound(plus(v,[r*Math.cos(t),r*Math.sin(t),z],this.air?radius:radius*11));
        if(!this.hit(q))return q;
      }
    }
    return v;
  }
  trace(p,q) {
    const dist=size(minus(q,p));
    if(dist<1e-6)return q;
    const steps=Math.ceil(dist/(this.air?.198:2.37)),delta=times(minus(q,p),1/steps);
    for(let i=1;i<=steps;i++)if(this.hit(plus(p,delta,i)))return plus(p,delta,Math.max(0,i-1.01));
    return q;
  }
  move(delta,slide=true) {
    const c=this.cam,q=this.bound(plus(c.e,delta));
    c.e=this.trace(c.e,q);
    if(slide&&c.e!==q){
      for(const i of [0,1,2].sort((a,b)=>Math.abs(q[b]-c.e[b])-Math.abs(q[a]-c.e[a]))){
        const part=c.e.slice();part[i]=q[i];c.e=this.trace(c.e,part);
      }
    }
    if(!this.air&&this.maxF>0)c.f=Math.min(c.f,840+this.maxF*Math.max(0,size(minus(c.e,this.target))-177));
  }
  turn(dx,dy,orbiting){
    if(!dx&&!dy)return;
    this.control();
    const {d,e,r,f}=this.cam;
    const h=this.up,gain=orbiting?.00479:-.00384*Math.min(1.56,733/f);
    const y=Math.asin(clamp(dot(d,h),-1,1)),axis=Math.abs(dot(d,h))<.99997?unit(cross(d,h)):r;
    let aim=rotate(rotate(d,axis,clamp(dy*gain,-1.562-y,1.562-y)),h,dx*gain);
    if(orbiting){
      const diff=minus(this.target,e),dist=size(diff);
      let w=Math.max(2,dot(diff,d));
      if(w<.324*dist)w=Math.max(3,.76*dist);
      const pivot=plus(e,d,w);
      this.move(times(minus(d,aim),w),false);
      aim=unit(minus(pivot,this.cam.e));
    }
    this.orient(aim);
    if(this.initialF>879) {
      const relative=Math.acos(clamp(dot(this.axis,this.cam.d),-1,1))*this.initialF*.001;
      this.cam.f=Math.min(this.cam.f,879+(this.initialF-879)*(1-smooth(.205,1.13,relative)));
    }
  }
  zoom(n,adjust) {
    this.control();
    const c=this.cam;
    if(adjust){c.f=clamp(c.f*1.154**n,295,12300);this.initialF=0;this.maxF=0;return}
    const dist=size(minus(this.target,c.e));
    const delta=this.air?clamp(.106*dist,1.49,78):clamp(.088*dist,4,c.e[2]<215?10.8:85);
    this.move(times(c.d,n*delta));
  }
  walk(dt) {
    if(!this.free)return false;
    const down=key=>Number(this.held.has(key)),c=this.cam;
    const f=down('KeyW')-down('KeyS')+this.stick[1],x=down('KeyD')-down('KeyA')+this.stick[0],
          y=down('KeyE')-down('KeyQ')+this.rise;
    const move=plus(plus(times(this.centre(),f),c.r,x),this.up,y);
    if(size(move)<.001){this.age=0;return false}
    this.control();this.age+=dt;
    const fast=down('ShiftLeft')||down('ShiftRight');
    const slow=down('KeyZ');
    let rate;
    if(this.air){
      const h=this.state.alt+c.e[2];
      if(!fast&&h<8&&Math.abs(c.e[1])<96&&Math.abs(c.e[0])<85)rate=h<2.8?6.61:15.36;
      else{
        rate=clamp(1.43*(size(c.e)-20),8,1430);
        rate=fast?clamp(rate*3.21,92,2110):Math.min(1564,rate*(1+.77*smooth(.29,1.94,this.age)));
      }
      if(slow)rate=Math.min(4.21,rate*.142);
    }else rate=(137+2.327*Math.max(0,c.e[2]-235))*(fast?2.67:1)*(slow?.188:1);
    this.move(times(move,rate*dt/Math.max(1,size(move))));
    return true;
  }
}

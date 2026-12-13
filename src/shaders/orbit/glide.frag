#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
uniform int maxSteps;
in vec2 tc;
out vec4 light;
uniform vec3 forward,rdx,rdy,eye;
uniform sampler2D hull,sky,grain;
uniform sampler3D vol;
uniform float clock,fire;
uniform vec2 pixel;
uniform float stage,boost,trail,friction,glare,sourceFrame,hasFriends;
uniform vec3 sun,companionA,companionB;
const vec2 portCentre=vec2(17.369,12.27);
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float fetchN(vec3 p){return texture(vol,p/128.).r;}
vec2 rangeCone(vec3 p,vec3 ray,float depth,float start,float end,float radius,float slope){
float w=abs(ray.z)<1.e-7?1.e-7:ray.z;
vec2 t=(-vec2(start,end)-p.z)/w;
float lo=max(0.,min(t.x,t.y)),hi=min(depth,max(t.x,t.y));
if(lo>=hi)return vec2(1.,0.);
float k=-ray.z*slope;
float h=radius-p.z*slope;
float a=dot(ray.xy,ray.xy)-k*k;
float b=dot(ray.xy,p.xy)-h*k;
float c=dot(p.xy,p.xy)-h*h;
float disc=b*b-a*c;
if(disc<0.)return vec2(1.,0.);
if(abs(a)<.0000004){
if(abs(b)<.0000001)return c>=0.?vec2(1.,0.):vec2(lo,hi);
if(b<0.)lo=max(lo,-.5*c/b);else hi=min(hi,-.5*c/b);
}else{
float q=sqrt(max(.0,disc));
if(a>0.){
lo=max(lo,(-b-q)/a);
hi=min(hi,(-b+q)/a);
}else if(k>0.)lo=max(lo,(-b-q)/a);
else hi=min(hi,(-b+q)/a);
}
return vec2(lo,hi);
}
float coreDistance(vec3 p,vec3 ray,float depth,float low,float height){
float t=clamp(-dot(p.xy,ray.xy)/max(.000001,dot(ray.xy,ray.xy)),0.,depth);
if(abs(ray.z)>.00001){
float h=clamp(-p.z-t*ray.z,low,height);
t=clamp((-h-p.z)/ray.z,0.,depth);
}
vec3 v=p+ray*t;
v.z+=clamp(-v.z,low,height);
return length(v);
}
vec3 twinGlow(vec3 v,vec3 ray,float firstHit,float salt,float dither,inout float distortion){
float extent=mix(2.036,8.986,boost);
if(stage==8.)extent=5.84;
if(stage==10.)extent=4.208;
if(stage==28.)extent=mix(5.65,24.328-9.814*smoothstep(29135.,29155.,sourceFrame),boost);
float len=mix(extent*.462,extent,fire);
vec2 q=rangeCone(v,ray,firstHit,.0,len*1.24,2.281,.149);
float foot=coreDistance(v,ray,firstHit,.0,1.46);
float running=coreDistance(v,ray,firstHit,.41,len*.74);
vec3 orange=vec3(1.,.411,.194);
float mist=exp(-.166*foot*foot)*.361+exp(-.0322*foot*foot)*.115;
float wrap=boost*(.214*exp(-.038*running*running)+.087*exp(-.016*running*running));
vec3 light=orange*(mist+wrap)*.811;
if(q.x>=q.y)return light;
float delta=(q.y-q.x)/12.;
vec3 X=v+ray*(q.x+delta*dither);
vec3 emit=vec3(.0);
float tau=.0;
float strand=.0;
float dark=.0;
for(int j=0;j<min(maxSteps,12);j++){
float h=-X.z;
vec3 p=vec3(X.xy*2.746,h*1.033-clock*36.+salt);
float n=.69*fetchN(p)+.31*fetchN(p*2.13+16.12);
float h0=h/len;
float noise=(n-.5)*(1.+.011*h);
float eddy=fetchN(vec3(X.xy*.865,h*.62-clock*17.+salt));
float stream=fetchN(vec3(X.xy*5.02,h*.246-clock*6.83));
float fine=fetchN(vec3(X.xy*8.13,h*3.21-clock*43.272+salt));
float swirl=(fetchN(p.yzx*.34)-.5)*smoothstep(.4,2.1,h);
float fragment=(eddy-.5)*.76+(stream-.5)*.46+(fine-.5)*.216;
float x=abs(X.x+swirl*.527)-1.03;
vec2 offset=vec2(x,X.y);
float width=.649+.557*noise+.069*boost*h+.083*cos(h*5.4+noise*3.)+.245*fragment;
h0*=.973-.348*fragment;
float rr=dot(offset,offset)/sq(max(.12,width));
float reduction=smoothstep(.319,.946,h0+.38*noise);
float jet=exp(-rr*1.652)*(1.-reduction)*(.764+.341*eddy+.647*fragment);
float halo=exp(-rr*.483)*(1.-smoothstep(.074,1.13,h0+.24*noise));
float join=smoothstep(.3,4.2,h)*smoothstep(.02,.19,h0)*boost;
float body=1.-smoothstep(.64,1.15,h0+.241*noise);
float radius=1.16+.073*h;
float edge=exp(-dot(X.xy,X.xy)/(radius*radius));
float shear=.5+1.6*noise;
float merge=join*edge*body*(.381+shear*.452+.622*fragment);
float pockets=1.-.537*smoothstep(.445,.799,stream*.501+eddy*.499);
if(stage==28.){
vec2 strandOffset=vec2(abs(X.x+swirl*.124)-1.05,X.y-.054*noise);
float beamRadius=.514+.00534*h+.201*noise+.168*fragment;
float beam=dot(strandOffset,strandOffset)/sq(max(.24,beamRadius));
float attenuation=1.-smoothstep(.197,1.038,h0+.13*fragment);
float rapid=smoothstep(.0,.77,boost);
jet=mix(jet,exp(-beam*1.09)*attenuation*(.88+.31*stream+.25*noise),rapid);
halo=mix(halo,exp(-beam*.418)*(1.-smoothstep(.17,1.116,h0+.17*noise)),rapid);
merge*=mix(.394,.034,rapid);
}
if(stage==12.){
float spiral=fetchN(vec3(X.xy*1.641,p.z*.316+11.4));
vec2 warp=X.xy+vec2(.47*(eddy-.49),.34*noise)+.161*(fine-.5);
vec3 vcoord=vec3(warp*8.916+11.192,h*.338-clock*7.16+salt);
float line=fetchN(vcoord)*.634+fetchN(vcoord*2.18)*.316+.146*noise;
float crackle=smoothstep(.525,.81,line);
float hEdge=max(.0,1.-abs(length(warp)-1.33)*1.149);
float strata=clamp(1.+2.164*(spiral-.495)+1.647*fragment,.047,1.903);
float pressure=.31+.69*smoothstep(.021,.478,h0);
float rad=atan(warp.y,warp.x);
float cone=cos(13.*rad+spiral*.91)*.087;
float streak=smoothstep(.33,.8,.562*fetchN(vec3(warp*.78,p.z*.318))+.586*stream);
float breakup=(.361+1.843*crackle)*(.293+1.427*streak)*strata;
jet*=pockets*(.614+.435*breakup);
merge*=.259+.815*pockets*breakup;
jet*=.984+.13*crackle;
float inc=delta*exp(-tau*.966)*(1.-smoothstep(.68,1.16,h0));
strand+=inc*max(.0,hEdge+cone)*crackle*pressure*(1.076+.672*strata)*boost;
jet+=.518*exp(-rr*.811)*(1.-reduction)*(1.-boost);
dark+=inc*(.535+.465*spiral)*smoothstep(.51,.837,eddy)*pressure;
}
float strength=1.33*jet+.133*halo+merge*1.17;
vec3 violet=mix(vec3(.961,.599,.613),vec3(1.,.752,.546),max(boost,max(float(stage==8.),float(stage==12.))));
vec3 hot=mix(vec3(1.203,.984,.813),violet,smoothstep(.061,.838,h0));
hot=mix(hot,vec3(1.033,.736,.481),join*smoothstep(.31,1.,h0));
emit+=delta*(hot*(jet*1.468+.762*merge)+orange*(.119*halo+.095*merge))*exp(-tau*.544);
tau+=delta*strength;
X+=ray*delta;
}
distortion+=min(1.,tau*.317);
if(stage==28.){
float bloom=boost*exp(-.00507*sq(running))*(1.-smoothstep(221.,590.,length(v)));
vec3 veil=vec3(1.219,.519,.354);
light=light*vec3(.319,.297,.294)+veil*bloom*.063;
emit*=vec3(.813,.864,.842)*(1.07-.55*smoothstep(29132.,29154.,sourceFrame));
}
if(stage==12.){
light*=vec3(.812,.657,.621);
emit*=vec3(.864,.804,.789)*(.618+.593*smoothstep(.008,1.143,tau))*(1.-.458*sat(dark));
emit+=vec3(.525,.483,.431)*strand;
}
return light+emit*(1.+.076*boost);
}
vec4 steamVolume(vec3 v,vec3 ray,float firstHit,float salt,float dither,
out float proximity,inout float distortion){
proximity=firstHit;
float extent=mix(117.,stage==14.?2390.:704.,trail);
float slope=mix(.136,.043,trail);
float width=mix(1.32,1.038,trail);
float begin=mix(1.45,6.77,boost);
vec2 interval=rangeCone(v,ray,firstHit,.0,extent,width*2.16,slope*1.91);
if(interval.y<=interval.x)return vec4(0.);
float ceiling=mix(12.1,6.876,trail);
vec2 limit=rangeCone(v,ray,firstHit,.0,extent,ceiling*1.86,0.);
interval=vec2(max(limit.x,interval.x),min(limit.y,interval.y));
if(interval.y<=interval.x)return vec4(0.);
bool sooty=stage==28.;
float delta=(interval.y-interval.x)*(1./15.);
vec3 p=v+ray*(interval.x+delta*dither);
vec3 fog=vec3(.0);
float tau=.0;
float optical=.0;
float sumTau=.0;
float sumS=.0;
float heat=.0;
float baseTime=clock*(stage==8.?16.:27.);
float sunStrength=.662+.309*sat(dot(ray,sun));
float seed=salt*1.769;
for(int i=0;i<min(maxSteps,15);i++){
float height=max(0.,-p.z);
float radius=width+min(ceiling,1./(1./(height*slope+.0001)+mix(.134,.227,float(stage==14.))*trail));
if(stage==14. && salt<24.)radius*=.978;
if(stage==14. && mod(salt,32.92)>16.)radius*=.965;
if(stage==28.)radius*=.887;
if(stage==12.){
float distant=smoothstep(28222.,28251.,sourceFrame);
radius*=mix(1.184,1.156,distant);
}
vec3 X=vec3(p.xy,-p.z);
vec3 J=vec3(p.xy*.179,(height*.097-baseTime*.187)+seed);
float bend=min(1.,height*.031);
X.xy+=vec2(fetchN(J.zxy),fetchN(J.yzx))*(radius*.409*bend)-.203*radius*bend;
vec2 section=X.xy/radius;
float f=length(section);
if(stage==14.){
float farField=smoothstep(28327.,28363.,sourceFrame);
f=mix(f,length(p.xy)/radius,.74*farField);
}
float d=1.037+min(3.8,height*.021);
if(stage==12.)d*=.807;
if(stage==14.)d+=.0061*height;
vec3 z=vec3(X.xy/d,(log(1.+height*.029)*22.-baseTime)*.604+salt);
if(stage==12.){
z.z=(log(1.+height*.039)*26.-clock*14.49)*1.15+salt;
vec3 b=vec3(z.xy*.9,z.z*.712);
float a=fetchN(b.zxy+.41)-.49;
float c=fetchN(b.yzx+.77)-.49;
section+=vec2(a,c)*.32;
f=length(section);
z.xy+=vec2(c,-a)*.226;
}
float mist=fetchN(z*.87);
float turb=.371*mist+.314*fetchN(z*1.924+8.2)+.194*fetchN(z*3.986+18.6)
+.083*fetchN(z*8.43)+.038*fetchN(z*17.613);
float cotton=sat((1.128-f)*1.79+(turb-.5)*4.78);
float envelope=(1.-smoothstep(.601,1.762,f))*(1.-smoothstep(.516*extent,extent,height));
float foundation=smoothstep(.1,begin+2.,height-1.91*boost+3.333*(turb-.5));
if(sooty)foundation*=smoothstep(5.,23.,height+3.32*mist);
if(stage==14.){
float farField=smoothstep(28327.,28357.,sourceFrame);
cotton=mix(cotton,sat((1.083-f)*2.1+(turb-.5)*2.176),.775*farField);
}
float blanket=foundation*envelope*cotton;
float warm=exp(-height*.207);
float hot=boost*warm;
heat+=exp(-f*f)*delta/radius*warm;
float smoke=blanket*exp(-height*mix(.0084,.00058,trail));
sumTau+=smoke*delta/radius;
if(smoke>.003){
float density=smoke*mix(.297,3.443,smoothstep(.01,.78,trail))*mix(.547,1.46,turb);
if(stage==8.)density*=.371;
if(stage==12.)density*=1.286;
if(stage==14.)density*=1.41;
if(sooty)density*=.752;
float occ=fetchN(z*.87+sun*.287)-mist;
float lum=sat(.526+dot(section,sun.xy)*.452+1.971*(turb-.514)-1.141*occ);
vec3 cloud=mix(vec3(.38,.442,.45),vec3(.993,.994,.961),lum);
cloud*=.963+.043*sunStrength;
if(stage==12.){
float limb=smoothstep(.0,1.05,-section.x*.67+section.y*.52);
float shade=.831+.22*lum-.162*limb+.16*(mist-.5);
cloud=clamp((cloud-.7)*1.393+.7,.12,1.)*shade;
cloud*=1.-smoothstep(28213.,28235.,sourceFrame)*vec3(.146,.122,.097);
}
if(stage==14.){
float smoothWake=smoothstep(28327.,28364.,sourceFrame);
float transition=smoothstep(1.684,46.3,height);
float falloff=smoothstep(72.,553.,height);
float edge=smoothstep(.457,1.336,f);
vec3 soft=mix(vec3(.897,.905,.896),vec3(.796,.831,.832),falloff);
soft+=.126*(turb-.51)+.054*(mist-.498)-.084*edge;
cloud=mix(cloud,soft,smoothWake*.863);
density*=1.-smoothWake*(.38*falloff+.46*edge+.18*(1.-transition));
}
if(sooty){
float rise=smoothstep(29135.,29157.,sourceFrame);
vec3 grey=vec3(.566,.632,.663)+.201*(turb-.5)+.099*(mist-.5);
cloud=mix(cloud,vec3(.718,.763,.761),.493);
cloud=mix(cloud,grey,.837*rise*smoothstep(8.,83.,height));
}
vec3 color=mix(cloud,vec3(1.07,.721,.42),sat(hot*1.153));
if(stage==12.){
float lift=smoothstep(28212.,28228.,sourceFrame);
vec3 coolColumn=clamp(mix(cloud,vec3(.794,.803,.788),.321),.214,.859);
color=mix(color,coolColumn,lift*.937);
}
float dtau=delta*density/radius;
float opacity=1.-exp(-dtau);
float trans=exp(-tau);
optical+=opacity*trans;
fog+=color*(trans*opacity);
sumS+=(interval.x+(float(i)+dither)*delta)*trans*opacity;
tau+=dtau;
if(tau>4.7)break;
}
p+=ray*delta;
}
if(optical>.004)proximity=sumS/optical;
distortion+=min(1.,heat*.41)+.15*sat(sumTau);
return vec4(fog,optical);
}
vec3 companion(vec3 ray,vec3 q,float depth,float blur){
vec3 rel=q-eye;
float t=dot(rel,ray);
if(t<.1 || t>depth+31.)return vec3(0.);
float d=length(rel-t*ray);
if(d>75.)return vec3(.0);
vec3 glow=vec3(.0);
for(int i=0;i<min(maxSteps,4);i++){
vec2 offset=vec2((i&1)==0?-1.:1.,i<2?-1.:1.)*portCentre;
vec3 F=rel+vec3(offset,-6.72);
vec3 D=F-ray*clamp(dot(ray,F),.0,depth);
float r=dot(D,D);
glow+=vec3(1.,.56,.328)*(.381*exp(-r*.046)+1.072*exp(-r*.231));
}
return glow;
}
vec4 otherTrails(vec3 ray,vec3 centre,float stop,float dither){
vec3 source=eye-centre;
vec4 accum=vec4(.0);
if(source.z>784. && ray.z>.04)return accum;
vec2 segment=rangeCone(source,ray,stop,5.,1456.,43.6,.0);
if(segment.x>=segment.y)return accum;
for(int i=0;i<min(maxSteps,4);i++){
vec3 rel=source-vec3(vec2((i&1)==0?-1.:1.,i<2?-1.:1.)*portCentre,-5.);
vec2 along=rangeCone(rel,ray,stop,4.,1450.,3.13,.033);
if(along.x>=along.y)continue;
vec2 end=rangeCone(rel,ray,stop,4.,1450.,9.25,.0);
float a=max(end.x,along.x),b=min(end.y,along.y);
if(a>=b)continue;
float step=(b-a)/9.;
float tau=.0,lit=.0;
vec3 p=rel+ray*(a+step*dither);
for(int j=0;j<min(maxSteps,9);j++){
float h=max(.0,-p.z);
float w=1.32+.037*h/(1.+.0068*h);
vec3 z=vec3(p.xy/w,(log(1.+h*.027)*17.-clock*7.)+float(i*14));
float n=.64*fetchN(z)+.36*fetchN(z*3.176);
float mantle=sat((1.33-length(p.xy)/w)*1.49+(n-.5)*1.5);
float opacity=mantle*step/w*(1.-smoothstep(433.,1450.,h));
tau+=opacity;
lit+=opacity*sat(.523+dot(p.xy/w,sun.xy)*.36+.54*(n-.5));
p+=ray*step;
}
if(tau>.004){
float opacity=.429*(1.-exp(-tau*.642));
vec3 color=mix(vec3(.64,.697,.711),vec3(1.,.993,.955),lit/tau);
accum+=vec4(color,1.)*opacity*(1.-accum.a);
}
}
return accum;
}
void main(){
vec3 ray=normalize(forward+rdx*(2.*tc.x-1.)+rdy*(2.*tc.y-1.));
vec4 hit=texelFetch(hull,ivec2(gl_FragCoord.xy),0);
float depth=hit.w<=.0?15200.:hit.w;
vec4 alt=texture(sky,tc);
alt.w=texelFetch(sky,min(textureSize(sky,0)-1,ivec2(tc*vec2(textureSize(sky,0)))),0).w;
bool visible=hit.w>.0 && (alt.w<=.0 || hit.w<alt.w);
vec3 scene=visible?hit.rgb:alt.rgb;
if(!visible)depth=alt.w>.0?alt.w:15200.;
float noise=textureLod(grain,gl_FragCoord.xy/1024.,.0).r;
vec4 A=otherTrails(ray,companionA,depth,noise);
vec4 B=otherTrails(ray,companionB,depth,noise);
float power=smoothstep(28348.,28377.,sourceFrame);
A*=power;B*=power;
light=A*(1.-B.a)+B;
}

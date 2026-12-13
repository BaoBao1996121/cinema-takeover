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
uniform sampler2D engine;
uniform float stage,boost,trail,friction,glare,sourceFrame,hasFriends;
uniform vec3 sun,companionA,companionB;
const vec2 portCentre=vec2(17.369,12.27);
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float fetchN(vec3 p){return texture(vol,p/128.).r;}
uniform sampler2D marine;
uniform float altitude;
vec4 marineCloud(vec3 ray,float stop){
vec3 eyeW=eye+vec3(.0,.0,altitude);
if(stage!=14. && eyeW.z<640.)return vec4(0.);
float rz=abs(ray.z)<.0001?.0001:ray.z;
vec2 ab=(vec2(847.,1095.)-eyeW.z)/rz;
float lo=max(.0,min(ab.x,ab.y));
float hi=min(min(6925.,stop),max(ab.x,ab.y));
if(lo>=hi)return vec4(0.);
float t=(971.-eyeW.z)/rz;
vec3 wind=vec3(-3.31,2.04,.0)*((sourceFrame-28297.)/24.);
vec3 p=eyeW-wind;
float distance=hi-lo;
float stride=distance/13.;
float phase=texture(grain,gl_FragCoord.xy/1024.).r;
vec3 x=p+ray*(lo+stride*(.357+.326*phase));
float total=.0;
vec3 scatter=vec3(.0);
float opacity=.0;
for(int i=0;i<min(maxSteps,13);i++){
vec3 q=x*vec3(.0123,.0123,.01175);
float roll=fetchN(q+27.);
float cotton=fetchN(q*2.236+roll*.749);
float yarn=fetchN(q*4.762);
float body=.455*roll+.238*cotton+.174*yarn+.089*fetchN(q*9.823+17.)+.044*fetchN(q*24.143);
float z=(x.z-971.)/103.;
vec2 key=x.xy+(cotton-.5)*vec2(9.,6.)+vec2(yarn,roll)*7.-3.5;
key+=clamp((x.xy-vec2(0.,-55.))*((971.-x.z)/(x.z-2663.)),vec2(-63.),vec2(63.))*.841;
vec3 area=textureLod(marine,clamp(.5+key/3360.,.0,1.),.4).rgb;
float conf=area.b*area.g;
float column=mix(.243+(.5-fetchN(q*.314))*.61,area.r,area.b);
float central=exp(-dot(x.xy-vec2(-64.,25.),x.xy-vec2(-64.,25.))*.000031);
column+=.19*central+.024*conf;
float wobble=(roll-.5)*.33+(yarn-.5)*.144;
float weight=sat(1.-1.098*sq(z+wobble));
float holes=1.0-.638*conf;
float base=sat(column+(body-.5)*2.691*holes-.008);
float thick=-log(max(.028,1.-base));
float haze=weight*thick;
if(haze>.002){
float sunward=fetchN(q+27.+sun*.433);
float shadow=cotton-fetchN(q*2.236+roll*.749+sun*.514);
float key=sat(.646+.247*z+.976*(roll-sunward)+.56*shadow+.086*(body-.469));
float cover=1.+.271*roll;
float attenuation=1.-exp(-haze*cover*stride/158.);
float delta=attenuation*(1.-opacity);
vec3 mist=mix(vec3(.544,.604,.627),vec3(1.003,.992,.948),key);
mist+=vec3(.044,.039,.032)*column;
scatter+=mist*delta;
opacity+=delta;
if(opacity>.987)break;
}
x+=ray*stride;
}
float fade=stage==14.?1.:.72*smoothstep(660.,1585.,eyeW.z);
return vec4(scatter,opacity)*fade;
}
uniform vec3 grid;
vec4 sampleSheet(sampler2D sheet,vec3 uv){
vec3 p=clamp(uv*grid-.5,vec3(.0),grid-1.);
float z=floor(p.z);
vec2 a=vec2(mod(z,13.),floor(z/13.));
float q=min(z+1.,grid.z-1.);
vec2 b=vec2(mod(q,13.),floor(q/13.));
vec2 f=(p.xy+.5)/grid.xy;
vec2 size=vec2(13.,grid.z/13.);
vec4 nearSample=textureLod(sheet,(a+f)/size,.0);
vec4 farSample=textureLod(sheet,(b+f)/size,.0);
return mix(nearSample,farSample,p.z-z);
}
ivec3 cellID(){
ivec2 t=ivec2(gl_FragCoord.xy),dim=ivec2(grid.xy);
ivec2 page=t/dim;
return ivec3(t-page*dim,page.y*13+page.x);
}
uniform sampler3D rolls;
uniform sampler2D plumes;
uniform float harbourAir,cell;
vec4 portCloud(vec3 ray,float limit,inout float motion){
if(harbourAir<.5)return vec4(.0);
vec3 p=eye+vec3(.0,.0,altitude);
vec3 safe=mix(vec3(.00001),ray,greaterThan(abs(ray),vec3(.00001)));
vec3 low=vec3(-35.84,-28.8,-3.2);
vec3 high=vec3(35.84,22.4,30.08);
vec3 p0=(low-p)/safe,p1=(high-p)/safe;
vec3 l=min(p0,p1),h=max(p0,p1);
float entry=max(.0,max(l.x,max(l.y,l.z)));
float exitAt=min(limit,min(h.x,min(h.y,h.z)));
if(entry>=exitAt)return vec4(.0);
bool launch=stage==28.;
float t=(sourceFrame-(launch?29069.:28381.))/24.;
float thrust=launch?smoothstep(29097.,29119.,sourceFrame):.0;
float elapsed=t*(launch?1.64:1.18);
vec3 drift=vec3(.19,-.31,1.148)*elapsed+vec3(.0,-1.96,4.47)*thrust;
vec3 inverseSize=1./(high-low);
float random=textureLod(grain,gl_FragCoord.xy/1024.,.0).r;
float stepS=.293;
float d=entry+stepS*random;
float sum=.0,proximity=.0;
vec3 scatter=vec3(.0);
float fwd=dot(ray,sun);
float rim=pow(max(.0,fwd),5.);
for(int i=0;i<min(maxSteps,173);i++){
if(d>=exitAt)break;
vec3 sampleP=p+ray*d;
vec3 uv=(sampleP-low)*inverseSize;
vec4 bulk=sampleSheet(plumes,uv);
float delta=mix(.249,.691,1.-smoothstep(.0,.091,bulk.r));
if(bulk.r>.004){
vec3 q=(sampleP-drift)*vec3(3.331,3.127,3.663);
q*=launch?.636:.991;
float rind=.0;
float puffLight=.0;
if(launch){
vec3 bend=vec3(fetchN(q*.341),fetchN(q*.341+42.69),fetchN(q*.341+63.133))-.5;
vec3 uv2=uv+inverseSize*bend*.966;
vec4 secondary=sampleSheet(plumes,uv2);
bulk=mix(bulk,secondary,.761);
q+=bend*1.681;
vec3 w=q*.06244;
float surface=textureLod(rolls,w,.0).r;
float fine=textureLod(rolls,w.yzx*2.66+vec3(.4,.8,.03),.0).r;
float sunny=textureLod(rolls,w+sun*.018,.0).r;
rind=.815*surface+.311*fine-.702;
puffLight=surface-sunny;
}
float a=fetchN(q);
float b=fetchN(q.yzx*2.162+45.729);
float c=fetchN(q.zxy*4.391-11.4);
float e=fetchN(q*9.12+17.273);
float veining=.453*a+.317*b+.156*c+.074*e-.501;
float mixin=clamp(veining*1.742+.58,.16,1.);
float density=max(.0,bulk.r+(veining*(launch?.916:1.109)-.018)*min(1.,5.866*bulk.r));
density=max(.0,density+rind*.887*clamp(3.748*bulk.r,.0,1.));
float thin=exp(-density*delta*(launch?2.81:.748));
float transmission=1.-sum;
float dt=(1.-thin)*transmission;
float k=sat(bulk.g+.183*veining+.413*puffLight);
k=mix(.414,k,smoothstep(.0,.081,bulk.r));
float up=smoothstep(-2.164,8.078,sampleP.z);
float indirect=bulk.b*.67+.19*up+.14*mixin;
float illumination=(.192+.381*indirect+.442*sqrt(k))*(.862+.148*up);
vec3 cool=mix(vec3(.731,.839,.898),vec3(.927,.961,.993),indirect);
vec3 milk=mix(cool,vec3(1.102,1.081,1.058),sqrt(k));
vec3 lit=milk*illumination+vec3(.021,.032,.039)+rim*vec3(.293,.264,.194);
if(!launch){
lit*=.791+.116*up;
lit+=vec3(.052,.044,.033)*(1.-up);
lit+=vec3(.139,.138,.137);
float behind=smoothstep(3.,8.,sampleP.y)*(1.-smoothstep(11.,17.,abs(sampleP.x)));
lit*=vec3(.997,1.,1.017)-.22*behind;
}else{
float nearBank=1.-smoothstep(-15.,-4.,sampleP.y);
float high=smoothstep(-2.12,6.312,sampleP.z-thrust*4.32);
lit*=mix(.902,.89,nearBank);
lit+=vec3(.158,.165,.174)*puffLight;
float slab=1.-smoothstep(-1.52,4.39,sampleP.z-.811*thrust);
vec3 shadow=vec3(.163,.112,.078)*slab;
lit-=nearBank*(shadow+.026)*(1.-.48*k);
lit+=nearBank*(.049*(k-.51)+.11*veining);
lit*=1.-.128*smoothstep(29097.,29117.,sourceFrame)*nearBank;
lit+=vec3(.031,.035,.026)+.079*(1.-nearBank);
float angle=dot(sampleP.xy*.094,vec2(.783,.37))-.11*t;
float glint=.052+.037*cos(3.22*angle)+.091*max(.0,1.2*veining);
lit+=vec3(.717,.814,.758)*nearBank*glint;
lit*=1.-.083*nearBank*(1.-high);
lit+=.046*nearBank*smoothstep(.0,1.,k);
float hot=bulk.w*(.794+.21*veining);
lit=mix(lit,lit*vec3(1.032,.966,.894)+vec3(.434,.156,.087),hot);
lit+=glare*vec3(.084,.049,.052)*smoothstep(.0,6.7,up*10.);
float radial=dot(abs(sampleP.xy)-portCentre,abs(sampleP.xy)-portCentre);
float heat=exp(-.0127*radial)*glare;
lit=mix(lit,vec3(.995,.779,.684),heat*.392);
vec3 mouth=vec3(abs(sampleP.xy)-portCentre,max(.0,sampleP.z-altitude+5.));
float ember=exp(-.021*dot(mouth,mouth))*smoothstep(29100.,29117.,sourceFrame);
lit+=vec3(.352,.133,.089)*ember;
float vent=smoothstep(29096.,29106.,sourceFrame)*(1.-smoothstep(29113.,29124.,sourceFrame));
float forwardBank=smoothstep(17.,22.,-sampleP.y);
float region=smoothstep(.37,.622,fetchN(sampleP*.291-drift*.247));
lit*=1.-(.084+.153*region)*forwardBank*vent;
lit+=vec3(.07,.076,.085)*forwardBank*vent*(1.-high);
lit+=.155*vent*forwardBank*puffLight;
}
scatter+=lit*dt;
sum+=dt;
proximity+=dt*d;
if(sum>.992)break;
}
d+=delta;
}
if(sum>.12)motion=proximity/sum;
return vec4(scatter,sum);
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
vec4 base=texelFetch(engine,ivec2(gl_FragCoord.xy),0);
scene=base.rgb;
float motion=base.a;
vec4 seaMist=marineCloud(ray,depth);
scene=seaMist.rgb+scene*(1.-seaMist.a);
vec4 groundMist=portCloud(ray,depth,motion);
scene=groundMist.rgb+(1.-groundMist.a)*scene;
light=vec4(scene,motion);
}

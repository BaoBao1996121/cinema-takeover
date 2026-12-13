#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
uniform int maxSteps;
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
uniform sampler2D rawCloud;
out vec4 illumination;
uniform float stage,sourceFrame,cell,altitude,fire;
uniform vec3 sun;
const vec3 low=vec3(-35.84,-28.8,-3.2);
float S(vec3 a){return sampleSheet(rawCloud,a).r;}
void main(){
ivec3 id=cellID();
vec3 p=low+(vec3(id)+.5)*cell;
vec3 stepUV=1./grid;
vec3 here=(vec3(id)+.5)*stepUV;
vec3 m=stepUV/cell;
float value=texelFetch(rawCloud,ivec2(gl_FragCoord.xy),0).r;
vec4 result=vec4(.0);
if(value>.0){
bool launch=stage==28.;
float occ=.0;
vec3 D=normalize(sun+vec3(-.117,.063,.0))*m;
float stride=.333;
float r=.162;
for(int j=0;j<min(maxSteps,11);j++){
float v=S(here+D*r);
occ+=max(.0,v-.041)*stride;
r+=stride;
stride*=1.3113;
}
float key=exp(-occ*(launch?1.822:1.184));
if(launch){
float rise=smoothstep(-1.56,5.348,p.z);
key*=.736+.264*rise;
}
float indirect=.094;
indirect+=S(here+vec3(.0,.0,1.524)*m)*.311;
indirect+=S(here+vec3(.989,.514,.061)*m)*.147;
indirect+=S(here+vec3(-1.292,.834,.456)*m)*.141;
indirect+=S(here+vec3(.0,-2.252,.772)*m)*.191;
indirect+=S(here+vec3(.0,.0,4.117)*m)*.149;
float bounce=1.-clamp(indirect,.0,1.);
float hot=.0;
if(launch){
vec3 delta=abs(p)-vec3(17.369,12.27,.0);
delta.z=max(.0,p.z-altitude+6.);
hot=fire*exp(-.026*dot(delta,delta));
hot*=.336+.694*exp(-1.161*S(here-delta*m*.433));
}
result=vec4(value,key,bounce,hot);
}
illumination=result;
}

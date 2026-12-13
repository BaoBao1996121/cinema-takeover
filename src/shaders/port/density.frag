#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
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
uniform sampler3D vol,rolls;
uniform sampler2D jets;
uniform highp usampler2D groups;
uniform float stage,sourceFrame,cell;
out vec4 outputField;
uint readCell(int at){return texelFetch(groups,ivec2(at%1024,at/1024),0).r;}
float rolling(vec3 p){return textureLod(rolls,p,.0).r;}
float N(vec3 p){return textureLod(vol,p/128.,0.).r;}
const vec3 low=vec3(-35.84,-28.8,-3.2);
void main(){
ivec3 id=cellID();
ivec3 bin=id/ivec3(8,8,4);
ivec2 pitch=ivec2(grid.xy)/8;
int index=(bin.z*pitch.y+bin.y)*pitch.x+bin.x;
uint h=readCell(index);
uint count=h&511u;
int base=int(h>>9u);
vec3 p=low+(vec3(id)+.5)*cell;
float field=.0;
if(count>0u && p.z> -2.73){
bool large=stage==28.;
float t=(sourceFrame-(large?29069.:28381.))/24.;
float force=large?smoothstep(29097.,29119.,sourceFrame):.0;
float elapsed=t*(large?1.64:1.18);
vec3 drift=vec3(.19,-.31,1.148)*elapsed;
drift+=vec3(.0,-1.96,4.47)*force;
vec3 w=(p-drift)*.462;
vec3 q=w*.591;
vec3 warp=vec3(N(q+vec3(3.21,1.77,6.16)),N(q+111.77),N(q+43.073))-.5;
vec3 spin=vec3(N(w*1.84+16.3),N(w*1.84-19.47),N(w*1.84+7.01))-.5;
vec3 curl=vec3(warp.z,-warp.x,warp.y)*(large?1.266:1.293)+spin*(large?.776:.668);
vec3 sampleAt=p+curl*(large?1.14:.881);
float extra=.0;
for(uint i=0u;i<count;i++){
int j=int(readCell(base+int(i)));
vec4 a=texelFetch(jets,ivec2(j*2,0),0);
vec4 b=texelFetch(jets,ivec2(j*2+1,0),0);
vec3 X=(sampleAt-a.xyz)*b.xyz;
float d=dot(X,X);
if(d>1.871)continue;
float c=clamp(large?1.631-1.716*d:1.121-.831*d,.0,1.);
float weight=c*c*(2.904-1.904*c)*a.w;
extra+=weight;
field=max(field,weight);
}
if(field>.0){
vec3 l=(p-drift+warp+spin*.32)*.967;
float u=.0;
u+=.464*N(l);
u+=.277*N(l.yzx*2.417+6.25);
u+=.158*N(l.zxy*4.12-73.231);
u+=.101*N(l*8.34);
float t0=clamp((field*.919+(large?.068:.171)*extra)*(large?.803:.769),.0,1.29);
float fluffy=t0+(u-.488)*(large?1.079:1.493)*min(1.,5.243*t0);
if(large){
vec3 base=(p-drift*.78+warp*.877)*.336;
float scallop=N(base);
float chisel=N(base*2.622+4.737);
float wrinkle=mix(scallop,chisel,.48);
fluffy+=.861*min(.821,3.151*t0)*(wrinkle-.487);
float wall=rolling(base*.156+warp*.013);
fluffy+=1.133*min(1.,4.49*t0)*(wall-.584);
fluffy*=.858+.294*smoothstep(.147,.931,wall);
}
field=clamp(fluffy*.814,.0,1.);
float fade=smoothstep(-2.265,-1.507,p.z);
float border=min(min(35.84-abs(p.x),25.6-abs(p.y+3.2)),30.08-p.z);
field*=fade*smoothstep(.29,3.286,border);
}
}
outputField=vec4(field);
}

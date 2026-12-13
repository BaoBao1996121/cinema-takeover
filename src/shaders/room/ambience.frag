#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
uniform int maxSteps;
in vec2 tc;out vec4 color;
uniform sampler2D actor,grain;
uniform float amount,focal,subsurface;
uniform vec2 pixel;
void main(){
vec4 face=texelFetch(actor,ivec2(gl_FragCoord.xy),0);
bool skin=face.w<.0;
face.w=abs(face.w);
vec3 C=face.rgb;
if(face.w<.01){
float radial=1.-smoothstep(.0,.922,length((tc-vec2(.385,.629))*vec2(1.18,.92)));
C=mix(vec3(.028,.047,.059),vec3(.174,.227,.254),radial);
float farL=exp(-14.*dot(tc-vec2(.115,.66),tc-vec2(.115,.66)));
C+=vec3(.091,.117,.136)*farL;
}else{
float d=face.w;
float occ=0.;
vec2 v=vec2(.789,.614);
for(int k=0;k<min(maxSteps,16);k++){
v=mat2(-.7374,.6755,-.6755,-.7374)*v;
float r=(float(k)+1.)*1.33;
vec2 p=v*pixel*r;
float a=texture(actor,tc+p).a;
float b=texture(actor,tc-p).a;
vec2 diff=vec2(d)-abs(vec2(a,b));
float m=.14+.079*r;
vec2 s=smoothstep(.021,m*.42,abs(diff))*(1.-smoothstep(1.72*m,5.76*m,abs(diff)))*sign(diff);
occ+=max(.0,s.x+s.y);
}
if(skin && subsurface>.0){
float radius=clamp(.244*focal/d,.662,11.53);
vec2 t=vec2(.6331,.7740);
vec3 sum=C*vec3(.93,1.17,1.46),den=vec3(.93,1.17,1.46);
for(int i=0;i<min(maxSteps,14);i++){
float r=(float(i)+.6)/14.;
t=mat2(-.7374,.6755,-.6755,-.7374)*t;
float rho=.108+1.554*r*r;
vec4 tap=texture(actor,tc+t*pixel*(radius*rho));
float zGap=abs(d+tap.w);
vec3 diff=tap.rgb-C;
float valid=(1.-smoothstep(.042+.102*rho,.151+.587*rho,zGap));
valid*=1.-smoothstep(.0075,.110,dot(diff,diff));
vec3 weight=valid*exp(-vec3(.774,2.152,3.712)*rho*rho);
sum+=weight*tap.rgb;
den+=weight;
}
C=mix(C,sum/den,subsurface*vec3(.784,.607,.49));
}
C*=1.-min(occ*(skin?.0092:.014),skin?.158:.245);
C+=.007*(texture(grain,gl_FragCoord.xy/1024.).r-.5);
}
color=vec4(C*amount,1.);
}

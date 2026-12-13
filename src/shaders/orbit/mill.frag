#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
in vec3 point,local,normal,tint;
flat in int role;
in vec2 uv;
uniform sampler2D grain;
uniform vec3 eye,sun;
uniform float stage,clock,maquette;
out vec4 hit;
float noise(vec2 p){return texture(grain,p/1024.).r;}
void main(){
vec3 V=eye-point;
float range=length(V);V/=range;
vec3 N=normalize(normal);
if(dot(N,V)<0.)N=-N;
float lambert=max(0.,dot(N,sun));
float fresnel=pow(1.-max(.0,dot(N,V)),2.);
vec3 R=reflect(-V,N);
vec3 H=normalize(V+sun);
float highlight=pow(max(.0,dot(N,H)),26.);
vec3 ambient=vec3(.326,.403,.474)+N.z*vec3(.134,.142,.14);
vec3 l=ambient+sqrt(lambert)*vec3(.502,.462,.394);
vec3 c=tint*l+vec3(.148,.164,.179)*(.43*fresnel+highlight);
vec2 p=abs(N.z)>.6?local.xy:vec2(local.x+local.y,local.z);
c+=.062*(noise(p*8.)-.53)+.109*(noise(p*1.808)-.45);
if(role==23 || role==34)c+=tint*.811;
if(role==34)c*=.86+.31*sin(6.3*clock+local.x);
if(maquette>.5)c=vec3(.752,.761,.773)*(.41+.43*lambert+.22*N.z);
vec3 atmo=stage==14.?vec3(.549,.686,.719):vec3(.562,.683,.731);
c=mix(c,atmo,1.-exp(-.000224*range));
if(stage==8.)c*=.851;
hit=vec4(c,range);
}

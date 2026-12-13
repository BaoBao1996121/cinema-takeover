#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
uniform sampler2D packets;
vec4 packet(int i){return texelFetch(packets, ivec2(i%256,i/256),0);}
uniform float firstPacket,words;
void move(inout vec3 local,inout vec3 axis,inout vec3 color,inout int kind){
int bone=kind/100;
kind-=bone*100;
int base=int(firstPacket+.5)+gl_InstanceID*int(words+.5);
int id=base+2+bone*3;
vec4 r0=packet(id),r1=packet(id+1),r2=packet(id+2);
vec4 pos=vec4(local,1.);
local=vec3(dot(r0,pos),dot(r1,pos),dot(r2,pos));
axis=normalize(vec3(dot(r0.xyz,axis),dot(r1.xyz,axis),dot(r2.xyz,axis)));
if(kind==40 || kind==50)color*=packet(base).rgb;
if(kind==41 || kind==51)color*=packet(base+1).rgb;
}
layout(location=0) in vec3 qPos;
layout(location=1) in vec3 N;
layout(location=2) in vec3 qRgb;
layout(location=3) in float tag;
layout(location=4) in vec2 coords;
uniform mat4 VP;
uniform float offsetZ;
uniform vec3 shift;
uniform vec2 turn;
out vec3 point,world,normal,tint,object;
out vec2 uv;
flat out int role;
uniform vec3 qLo,qSize;
uniform float qWhite,qBias;
void main(){
vec3 position=qPos*qSize+qLo;
vec3 rgb=qRgb*qWhite+qBias;

mat2 R=mat2(turn,vec2(-turn.y,turn.x));
vec3 local=position;
object=position;
vec3 axis=N;
vec3 color=rgb;
role=int(tag*65535.+.5);
uv=coords;
move(local,axis,color,role);
if(role==39){
float w=clamp((local.z+4.282)/82.496,.0,1.);
local.z-=w*shift.z;
axis.z*=82.496/max(14.,82.496-shift.z);
}
world=vec3(R*local.xy,local.z)+shift;
normal=vec3(R*axis.xy,axis.z);
point=world-vec3(.0,.0,offsetZ);
tint=color;
gl_Position=VP*vec4(point,1.);
}

#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
layout(location=0) in vec3 qPos;
layout(location=1) in vec3 n;
layout(location=2) in vec3 qRgb;
layout(location=3) in float kind;
layout(location=4) in vec2 coords;
uniform mat4 VP;
uniform vec3 shift;
uniform vec2 turn;
out vec3 point,local,normal,tint;
flat out int role;
out vec2 uv;
uniform vec3 qLo,qSize;
uniform float qWhite,qBias;
void main(){
vec3 position=qPos*qSize+qLo;
vec3 rgb=qRgb*qWhite+qBias;

mat2 R=mat2(turn,vec2(-turn.y,turn.x));
local=position;
point=vec3(R*position.xy,position.z)+shift;
normal=vec3(R*n.xy,n.z);
tint=rgb;
uv=coords;
role=int(kind*65535.+.5);
gl_Position=VP*vec4(point,1.);
}

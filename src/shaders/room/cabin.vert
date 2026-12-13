#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
layout(location=0) in vec3 qPos;
layout(location=1) in vec3 n;
layout(location=2) in vec3 qRgb;
layout(location=3) in float material;
layout(location=4) in vec2 coord;
uniform mat4 VP;
uniform float retraction;
out vec3 point,normal,diffuse;
flat out int role;
out vec2 uv;
uniform vec3 qLo,qSize;
uniform float qWhite,qBias;
void main(){
vec3 p=qPos*qSize+qLo;
vec3 rgb=qRgb*qWhite+qBias;

role=int(material*65535.+.5);
point=p+vec3(.0,retraction,.0);normal=n;diffuse=rgb;
uv=coord;
gl_Position=VP*vec4(point,1.);
}

#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
out vec2 tc;
void main(){tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
gl_Position=vec4(2.*tc-1.,0.,1.);}

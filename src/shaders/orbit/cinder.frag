#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
in vec3 world,col;
in vec2 uv;
out vec4 color;
uniform sampler2D geometry;
uniform vec3 eye;
void main(){
float d=texelFetch(geometry,ivec2(gl_FragCoord.xy),0).w;
float range=length(eye-world);
if(d>.0 && d<range)discard;
float falloff=smoothstep(.0,.41,uv.y)*(1.-smoothstep(.87,1.,uv.y));
color=vec4(col*(1.-uv.x*uv.x)*falloff,0.);
}

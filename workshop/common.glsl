uniform vec3 eye,rdx,rdy,forward,sun;
uniform vec2 resolution,jit;
uniform float time,alt,scene,flash,occ,veil;
uniform mat4 VP,LS;
uniform sampler2D grainmap,atlas;
uniform sampler3D vol;
const float PI=3.1415926536;
vec3 ice=vec3(.53,.73,1.);
vec3 amber=vec3(1.,.56,.24);
vec3 solar=vec3(1.,.76,.48);
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float lum(vec3 rgb){return dot(rgb,vec3(.2126,.7152,.0722));}
float hsh(vec2 p){
    vec3 p3=fract(p.xyx*.1031);
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float n2(vec2 p){return textureLod(grainmap,p/1024.,0.).r;}
float n3(vec3 p){return textureLod(vol,p/128.,0.).r;}
float fb(vec2 p){
    mat2 r=mat2(1.72,1.06,-1.06,1.72);
    float x=.5*n2(p);p=r*p;x+=.25*n2(p);p=r*p;x+=.13*n2(p);
    p=r*p;x+=.07*n2(p);p=r*p;x+=.035*n2(p);return x+.015*n2(r*p);
}
vec3 ray(vec2 uv){vec2 p=uv*2.-1.+2.*jit/resolution;return normalize(forward+rdx*p.x+rdy*p.y);}

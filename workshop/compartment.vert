layout(location=0) in vec3 p;
layout(location=1) in vec3 n;
layout(location=2) in vec3 rgb;
layout(location=3) in float material;
layout(location=4) in vec2 coord;
uniform mat4 VP;
uniform float retraction;
out vec3 point,normal,diffuse;
flat out int role;
out vec2 uv;
void main(){
    role=int(material+.5);
    point=p+vec3(.0,retraction,.0);normal=n;diffuse=rgb;
    uv=coord;
    gl_Position=VP*vec4(point,1.);
}

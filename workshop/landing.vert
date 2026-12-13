layout(location=0) in vec3 position;
layout(location=1) in vec3 N;
layout(location=2) in vec3 rgb;
layout(location=3) in float tag;
layout(location=4) in vec2 coords;
uniform mat4 VP;
uniform float offsetZ;
uniform vec3 shift;
uniform vec2 turn;
out vec3 point,world,normal,tint,object;
out vec2 uv;
flat out int role;
void main(){
    mat2 R=mat2(turn,vec2(-turn.y,turn.x));
    vec3 local=position;
    object=position;
    vec3 axis=N;
    vec3 color=rgb;
    role=int(tag+.5);
    uv=coords;
    /* movement */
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

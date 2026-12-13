layout(location=0) in vec3 position;
layout(location=1) in vec3 n;
layout(location=2) in vec3 rgb;
layout(location=3) in float kind;
layout(location=4) in vec2 coords;
uniform mat4 VP;
uniform vec3 shift;
uniform vec2 turn;
out vec3 point,local,normal,tint;
flat out int role;
out vec2 uv;
void main(){
    mat2 R=mat2(turn,vec2(-turn.y,turn.x));
    local=position;
    point=vec3(R*position.xy,position.z)+shift;
    normal=vec3(R*n.xy,n.z);
    tint=rgb;
    uv=coords;
    role=int(kind+.5);
    gl_Position=VP*vec4(point,1.);
}

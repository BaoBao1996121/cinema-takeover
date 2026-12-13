layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aNorm;
layout(location=2) in vec3 aColor;
layout(location=3) in float aMat;
layout(location=4) in vec2 aUV;
out vec3 pos,loc,norm,color;
flat out float mat;
out vec2 uv;
uniform vec3 shift;
uniform mat4 VP;
uniform vec2 spin;
void main(){
    mat2 rot=mat2(spin.x,spin.y,-spin.y,spin.x);pos=vec3(rot*aPos.xy,aPos.z)+shift;loc=aPos;norm=vec3(rot*aNorm.xy,aNorm.z);color=aColor;uv=aUV;mat=aMat;
    gl_Position=VP*vec4(pos,1);
}

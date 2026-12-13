layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aNorm;
layout(location=2) in vec3 aColor;
layout(location=3) in float aMat;
layout(location=4) in vec2 aUV;
// Static meshes leave attribute 5 disabled. A one-based joint index is
// supplied only by characters. Rows map part space into character space.
layout(location=5) in float joint;
uniform vec4 bones[36];
uniform vec4 faceMotion; // blink, open jaw, forward jaw, detail
uniform vec4 gloveMotion;
uniform float bodyScale;
out vec3 pos,loc,norm,color;
flat out float mat;
out vec2 uv;
uniform vec3 shift,swingX,swingY,swingZ;
uniform mat4 VP;
uniform vec2 spin;
uniform float age;
void main(){
    mat2 rot=mat2(spin.x,spin.y,-spin.y,spin.x);
    vec3 v=aPos, normal=aNorm;
    // bodyScale is zero for ordinary geometry, negative for a rigid
    // rotate-in-place transform and positive for jointed characters.
    if(bodyScale<0.){
        mat3 R=transpose(mat3(bones[0].xyz,bones[1].xyz,bones[2].xyz));
        v=R*v;
        normal=R*normal;
    }else if(bodyScale>0. && joint>0.5){
        int id=int(joint)-1;
        if(faceMotion.w>0.5 && id==1){
            vec2 dz=vec2((abs(v.x)-.034)/.023,(v.z+.001)/.008);
            float lid=exp(-dot(dz,dz))*clamp((v.y-.078)*36.,0.,1.);
            v.z-=lid*(v.z+.0012)*.87*faceMotion.x;
            float jaw=clamp((-v.z-.058)*22.,0.,1.)*clamp((v.y-.01)*19.,0.,1.);
            v.yz+=vec2(faceMotion.z,-faceMotion.y)*jaw;
        } else if(faceMotion.w>0.5 && (id==3 || id==8)){
            float u=-v.z, flex=max(0.,u-.326);
            float bend=(id==3 ? gloveMotion.x : gloveMotion.y);
            v.y+=flex*(.07+.76*bend+gloveMotion.z)+.012*bend*sin(u*76.)*max(0.,1.-u*4.);
            v.z+=flex*(.03+.51*bend);
        }
        int b=id*3;
        mat3 R=transpose(mat3(bones[b].xyz,bones[b+1].xyz,bones[b+2].xyz));
        v=(R*v)*bodyScale+vec3(bones[b].w,bones[b+1].w,bones[b+2].w);
        normal=R*normal;
    }
    color=aColor;
    if(bodyScale<0. && aMat!=3.)color*=1.+1.87*bones[0].w*max(0.,-normal.z);
    if(aMat==8.||aMat==9.){
        float t=max(0.,age-aUV.x);
        float a=t*aUV.y;
        v.xy=mat2(cos(a),sin(a),-sin(a),cos(a))*v.xy;
        v+=aColor*(log(1.+t*.67)*1.49+.069);
        v.z-=t*t*3.31;
        float ember=fract(sin(aUV.x*36.73+aUV.y*12.7)*2398.34);
        color=aMat==8.?mix(vec3(.037,.027,.025),vec3(8.7,2.73,.58),pow(ember,3.2)*exp(-t*(1.36+ember))):vec3(.16,.18,.2);
        if(t<=0.||t>10.)v=vec3(0.);
    }
    pos=vec3(rot*v.xy,v.z)+shift;loc=v;norm=vec3(rot*normal.xy,normal.z);uv=aUV;mat=aMat;
    if(dot(swingX,swingX)>.5){
        mat3 basis=transpose(mat3(swingX,swingY,swingZ));
        pos=basis*v+shift;
        norm=basis*normal;
    }
    gl_Position=VP*vec4(pos,1);
}

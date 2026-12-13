// Each vehicle and pedestrian has an independent set of 3x4 poses.
// Two vec4 entries carry dye and cargo / trouser colour.
layout(std430,binding=4) readonly buffer Poses { vec4 motion[]; };
uniform float firstPacket,words;
void move(inout vec3 local,inout vec3 axis,inout vec3 color,inout int kind){
    int bone=kind/100;
    kind-=bone*100;
    int base=int(firstPacket+.5)+gl_InstanceID*int(words+.5);
    int id=base+2+bone*3;
    vec4 r0=motion[id],r1=motion[id+1],r2=motion[id+2];
    vec4 pos=vec4(local,1.);
    local=vec3(dot(r0,pos),dot(r1,pos),dot(r2,pos));
    axis=normalize(vec3(dot(r0.xyz,axis),dot(r1.xyz,axis),dot(r2.xyz,axis)));
    if(kind==40 || kind==50)color*=motion[base].rgb;
    if(kind==41 || kind==51)color*=motion[base+1].rgb;
}

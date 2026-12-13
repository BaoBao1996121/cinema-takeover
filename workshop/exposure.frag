// Finite shutter in the surveyed lens. The screen velocity of a cable
// differs from the velocity of the cabin in the same shot. The relative
// drift is reconstructed from world metres, without a previous-frame cache.
in vec2 tc;
out vec4 color;
uniform vec3 eye,rdx,rdy,forward;
uniform vec2 pixel,dh;
uniform mat4 before,after;
uniform sampler2D image,grain;
uniform float stage,sourceFrame,aperture,phase;
vec2 gate(mat4 lens,vec3 point){
    vec4 h=lens*vec4(point,1.);
    return h.xy/max(.43,h.w);
}
vec2 streak(vec3 p,vec2 shift){
    vec2 a=gate(before,p+vec3(.0,.0,shift.x));
    vec2 b=gate(after,p+vec3(.0,.0,shift.y));
    return (b-a)*.5;
}
vec3 lineOfSight(vec2 t){return normalize(forward+rdx*(t.x*2.-1.)+rdy*(t.y*2.-1.));}
vec2 velocity(vec2 p,float depth){
    vec3 pos=eye+abs(depth)*lineOfSight(p);
    vec2 move=streak(pos,depth<.0?vec2(.0):dh);
    return move;
}
float radial(vec2 p,float frame){
    return texture(grain,(p+floor(frame)*vec2(32.,1.))/1024.).r;
}
void main(){
    vec4 hit=texelFetch(image,ivec2(gl_FragCoord.xy),0);
    vec2 flow=velocity(tc,hit.w);
    // A high-speed pan may sweep across several hundred gate pixels.
    // Integrate most of it, but keep a small sharp lobe on the lift.
    float streakLength=length(flow/pixel);
    float limit=mix(71.,278.,float(stage==14.));
    if(hit.w<.0)limit=min(limit,128.);
    float softness=.0;
    if(hit.w>.0){
        float range=hit.w;
        if(stage==12.)softness=mix(1.92,3.77,smoothstep(110.,770.,range));
        if(stage==8.)softness=.51+smoothstep(27976.,27996.,sourceFrame)*2.21;
        if(stage==14.){
            softness=mix(1.018,.47,smoothstep(28326.,28358.,sourceFrame));
            softness+=3.31*smoothstep(28307.,28317.,sourceFrame)*(1.-smoothstep(28324.,28336.,sourceFrame));
        }
        if(stage==10.)softness=.76;
        if(stage==28.)softness=.67+.59*smoothstep(29101.,29133.,sourceFrame)
                                -.972*smoothstep(29149.,29168.,sourceFrame);
    }
    if(stage==14. && hit.w<.0)softness=1.85*smoothstep(28311.,28318.,sourceFrame)*(1.-smoothstep(28321.,28326.,sourceFrame));
    softness*=aperture;
    flow*=min(1.,limit/max(.00001,streakLength));
    float len=min(streakLength,limit);
    int count=int(clamp(1.2*len+3.33*softness+1.,1.,29.));
    if(count<3){color=vec4(hit.rgb,1.);return;}
    vec3 sum=vec3(.0);
    float denom=.0;
    float jitter=(radial(gl_FragCoord.xy,sourceFrame)-.5)*.77;
    float theta=(phase+radial(gl_FragCoord.yx-vec2(63.,13.),sourceFrame)*.99)*6.283185;
    vec2 offset=vec2(cos(theta),sin(theta));
    float rs=1./float(count);
    for(int i=0;i<count;i++){
        float q=clamp((float(i)+.5+jitter)*rs,.0,1.);
        float p=q-.5;
        vec2 xy=tc+p*flow+offset*pixel*(softness*sqrt(q));
        vec4 a=textureLod(image,xy,.0);
        bool body=hit.w<.0;
        float w=1.042-.257*abs(p);
        // Guard fast foreground edges while keeping a measurable trail.
        if(body && a.w>.0)w*=.38;
        if(!body && a.w<.0)w*=.09;
        if(abs(abs(a.w)-abs(hit.w))>.34*abs(hit.w))w*=.752;
        sum+=a.rgb*w;
        denom+=w;
        offset=mat2(-.737369,.67549,-.67549,-.737369)*offset;
    }
    vec3 value=sum/max(.01,denom);
    value=mix(value,hit.rgb,(hit.w<.0?.079:.016)*smoothstep(11.,41.,len));
    color=vec4(value,1.);
}

// One group per streak. Compute its 3D path once. Tails are still resolved
// per ray in pyro.glsl, including depth tests and the original falloff.
layout(local_size_x=32) in;
uniform vec4 fx0,fx1,fx2,fx3;
// Project the convex hull of both endpoints. Fallback to full coverage
// for a segment straddling the eye plane.
void stamp(vec3 p,vec3 q,float extent,int source,int j){
    int lane=int(gl_LocalInvocationID.x);
    vec2 units=vec2(1./length(rdx),1./length(rdy));
    vec3 x=vec3(dot(p,rdx)*units.x*units.x,dot(p,rdy)*units.y*units.y,dot(p,forward));
    vec3 y=vec3(dot(q,rdx)*units.x*units.x,dot(q,rdy)*units.y*units.y,dot(q,forward));
    if(max(x.z,y.z)< -extent)return;
    ivec2 size=(ivec2(resolution)+15)/16;
    ivec2 lo=ivec2(0),hi=size-1;
    if(min(x.z,y.z)>extent+.001){
        vec2 a0=x.xy-extent*units,a1=x.xy+extent*units;
        vec2 b0=y.xy-extent*units,b1=y.xy+extent*units;
        vec2 mn=min(min(a0/(x.z-extent),a0/(x.z+extent)),min(b0/(y.z-extent),b0/(y.z+extent)));
        vec2 mx=max(max(a1/(x.z-extent),a1/(x.z+extent)),max(b1/(y.z-extent),b1/(y.z+extent)));
        lo=max(lo,ivec2(floor(((mn*.5+.5)*resolution-jit-2.)/16.)));
        hi=min(hi,ivec2(floor(((mx*.5+.5)*resolution-jit+2.)/16.)));
    }
    ivec2 span=hi-lo+1;
    if(min(span.x,span.y)<=0)return;
    for(int k=lane;k<span.x*span.y;k+=32){
        int bin=tileAddress(lo+ivec2(k%span.x,k/span.x),source);
        atomicOr(streakMask[bin][j>>5],1u<<uint(j&31));
    }
}

void smoke(int j){
    if(j>=20)return;
    float a=time-1677.708333;
    bool orbit=a>.02&&a<4.1;
    bool falling=time>2008.0&&time<2014.;
    if(!orbit&&!falling)return;
    vec3 center=(orbit?vec3(99.4,-62.8,12.):vec3(60.,-200.,78.))-eye;
    float k=float(j);
    float pace=hsh(vec2(k,72.1));
    float w=hsh(vec2(k,4.11));
    float spread=hsh(vec2(k,49.1));
    float sway=hsh(vec2(k,22.61));
    vec3 head,axis;
    float radius,span,factor,flame;
    if(orbit){
        float life=a-.087*w;
        if(life<=0.)return;
        float angle=k*2.399963+.91*w;
        vec2 dir=vec2(cos(angle),sin(angle));
        vec3 n=vec3(.80,.60,0.)*dir.x+vec3(.12,-.16,.98)*dir.y;
        n=normalize(n+vec3(.588,-.779,-.217)*(.21+spread*.76));
        float reach=(42.+57.*pace)*log(1.+1.46*life)+4.+(7.+12.*sway)*smoothstep(.012,.139,life)*exp(-1.49*life);
        float fall=1.92*life*life;
        head=center+n*reach-vec3(0.,0.,fall);
        axis=normalize(-n+vec3(0.,0.,fall*2./reach));
        radius=.21+.91*w*w;
        span=min(reach*.78,41.+33.*spread);
        factor=smoothstep(.027,.21,life)*(1.-smoothstep(1.38,3.32,life));
        flame=.55+.61*smoothstep(.35,.81,sway);
    }else{
        // World-space fits to ten falling fragments in the supplied
        // cockpit shot, originating at 33:30. Approximate depth is
        // individual, preserving parallax as the aircraft descends.
        if(j>=10)return;
        float elapsed=time-2010.;
        vec3 pos,v;
        switch(j){
        case 0: pos=vec3(   36.53, -263.58,   89.50); v=vec3(   -8.48,  -16.20,  -59.68); radius=1.08; break;
        case 1: pos=vec3(   65.58, -233.23,   99.03); v=vec3(  -10.77,  -10.96,  -44.62); radius=1.63; break;
        case 2: pos=vec3(   50.14, -203.04,   94.55); v=vec3(    4.92,   -1.46,  -30.18); radius=0.78; break;
        case 3: pos=vec3(  106.14, -199.98,   92.77); v=vec3(  -14.49,   -2.51,  -35.48); radius=1.47; break;
        case 4: pos=vec3(   37.61, -210.64,   56.59); v=vec3(   -0.10,  -10.10,  -64.37); radius=0.66; break;
        case 5: pos=vec3(  121.79, -139.05,  101.58); v=vec3(  -27.00,  -55.38,  -49.09); radius=1.55; break;
        case 6: pos=vec3(   59.41, -246.54,  113.02); v=vec3(   -7.11,  -10.80,  -48.90); radius=0.60; break;
        case 7: pos=vec3(   21.00, -168.45,  115.86); v=vec3(   -8.40,  -37.69,  -51.17); radius=0.70; break;
        case 8: pos=vec3(  -18.06, -127.60,   96.91); v=vec3(   16.40,  -18.14,  -43.20); radius=0.90; break;
        case 9: pos=vec3(   51.14, -104.16,   47.02); v=vec3(   22.36,   18.50,  -23.97); radius=1.21; break;
        default: pos=vec3(0.); v=vec3(0.); radius=1.; break;
        }
        head=(pos-eye)+v*elapsed-vec3(0.,0.,3.8*elapsed*elapsed);
        axis=normalize(vec3(0.,0.,7.6*elapsed)-v);
        span=51.+39.*pace;
        factor=smoothstep(2008.01,2008.7,time)*(1.-smoothstep(2012.38,2014.,time));
        flame=.75+.47*pace;
    }
    if(factor<=0.)return;
    if(gl_LocalInvocationID.x==0u){
        plumes[j*3]=vec4(head,radius);
        plumes[j*3+1]=vec4(axis,span);
        plumes[j*3+2]=vec4(factor,flame,sway,0.);
    }
    // The broad phase is at most sqrt(4.25) times the widest radius.
    // Include negative ray depths when the camera lies inside the volume.
    float nearest=length(head+axis*clamp(-dot(head,axis),0.,span));
    float margin=(nearest<16.*radius?16.:7.25)*radius+.02;
    stamp(head,head+axis*span,margin,4,j);
}

void main(){
    int source=int(gl_WorkGroupID.y);
    int j=int(gl_WorkGroupID.x);
    if(source==4){smoke(j);return;}
    vec4 e=source==0?fx0:source==1?fx1:source==2?fx2:fx3;
    float a=e.w;
    if(a<=0.||a>3.6)return;
    vec3 delta=e.xyz-eye;
    vec2 seed=e.xy;
    bool venting=time>1677.&&time<1682.;
    float burst=1.-exp(-a*(venting?3.07:1.64));
    vec2 id=vec2(j,13.)+seed;
    float z=hsh(id+61.)*2.-1.;
    float ang=hsh(id-17.)*6.283185;
    vec3 axis=vec3(vec2(cos(ang),sin(ang))*sqrt(max(.0,1.-z*z)),z);
    float rate=hsh(id-31.);
    float reach=(26.+52.*rate)*burst;
    float randomLen=hsh(id+129.);
    float tail=reach*(.075+.19*randomLen);
    if(venting){
        float lag=.084*hsh(id+80.)*hsh(id-46.);
        float adv=max(0.,a-lag);
        if(adv<.002)return;
        reach=(26.+52.*rate)*(1.-exp(-adv*(2.23+.84*rate)));
        tail=reach*(.036+.402*randomLen*randomLen)*(1.-.682*smoothstep(.37,1.54,a));
    }
    vec3 p=delta+axis*reach-vec3(0.,0.,2.8*a*a);
    int lane=int(gl_LocalInvocationID.x);
    if(lane==0){
        paths[source*35+j].tip=vec4(p,rate);
        paths[source*35+j].axis=vec4(axis,tail);
    }

    // Enclose both endpoints in boxes and project their convex hull. Guard
    // the near-plane crossing using a full viewport. The maximum nonzero
    // support in the fragment pass is sqrt(32) widths at the farthest tip.
    vec3 q=p-axis*tail;
    float extent=.025+5.9*(.033+.088*rate+.00048*max(length(p),length(q)));
    stamp(p,q,extent,source,j);
}

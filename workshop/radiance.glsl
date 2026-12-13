// Primary firelight is shadowed with the six views in radiance.py.
uniform sampler2D emberDepth;
uniform vec4 emitter;
float penumbra(vec3 offset,float roughness){
    vec3 mag=abs(offset);
    int axis=mag.x>mag.y?(mag.x>mag.z?0:2):(mag.y>mag.z?1:2);
    float z=mag[axis];
    if(z<.48 || z>346.)return 1.;
    vec2 tile=vec2(float(axis),offset[axis]<0.?1.:0.);
    vec2 p=vec2(offset[(axis+1)%3],offset[(axis+2)%3])*(.5/z)+.5;
    float radius=1.01+roughness*1.49;
    float sum=0.;
    vec2 u=vec2(.4795,.1931);
    for(int i=0;i<10;i++){
        vec2 st=(tile+clamp(p+u*radius/512.,vec2(.001),vec2(.999)))/vec2(3.,2.);
        float h=texture(emberDepth,st).r;
        float opaque=.36*350./max(.0001,350.-h*(350.-.36));
        float delta=opaque-z;
        sum+=smoothstep(-.20-.003*z,.038,delta);
        u=mat2(-.828,.755,-.755,-.828)*u;
    }
    return sum*.1;
}

vec3 plumeBounce(vec3 base,vec3 N,vec3 V,float speck){
    if(time>1677.15&&time<1691.&&interior<.5&&pos.y<-22.&&pos.x>49.){
        float r=length((loc-vec3(-3.3,-16.67,.25))*vec3(.78,1.5,1.16));
        if(r<7.9){
            vec3 skin=loc*1.8+vec3(13.7,7.31,2.1);
            float deposit=n3(skin*.41)*.69+n3(skin*1.2)*.21+n3(skin*3.8)*.10;
            float edge=1.-smoothstep(1.9,5.7,r+(deposit-.47)*5.7);
            base*=1.-.93*edge*smoothstep(1677.15,1677.42,time);
        }
    }
    if(emitter.w<.0001||mat==3.||mat==8.||mat==10.)return base;
    vec3 dir=emitter.xyz-pos;
    float d2=dot(dir,dir);
    if(d2>110000.)return base;
    float invD=inversesqrt(max(.001,d2));
    vec3 L=dir*invD;
    float wrap=clamp(9.5*invD,.085,.53);
    float ndl=dot(L,N);
    float inc=sat((ndl+wrap)/(1.+wrap));
    float facing=sat(dot(N,V));
    float tangent=pow(1.-facing,3.);
    float rough=.42+.28*speck;
    float vis=penumbra(-dir+N*(.071+.12*(1.-abs(ndl))),rough);
    // Light leaking through dark smoke is scattered, so it falls off more
    // gradually than the occluded direct component.
    vec3 halfV=normalize(V+L);
    float ndh=sat(dot(halfV,N));
    float alpha=max(.12,rough*rough+.13*wrap);
    float lobe=sq(alpha)/max(.001,sq(1.+sq(ndh)*(sq(alpha)-1.)));
    float Fres=.054+.946*pow(1.-sat(dot(V,halfV)),5.);
    float flutter=.66+.53*n3(vec3(pos*.11+time*vec3(4.2,7.41,-6.17)));
    float flow=n3(.21*pos-L*4.+time*vec3(-2.1,1.8,-3.9));
    float attenuation=emitter.w*flutter/(1.+d2*.00112);
    vec3 tint=mix(vec3(1.,.213,.047),vec3(1.,.622,.281),sat(.7*flow+.17*attenuation));
    float coat=mat==7.?.47:1.;
    vec3 paint=clamp(pow(max(color,vec3(.001)),vec3(.69)),.02,1.);
    vec3 response=(.063+.64*paint)*inc*(.16+.84*vis)+
        (Fres*lobe*.67+.29*tangent)*(.11+.89*vis)*smoothstep(-.31,.33,ndl);
    float back=sat(-ndl);
    response+=vec3(.072*tangent+.012)*(1.-.68*back)+paint*.054;
    // The near side of the numbered bogie lies in the plume's silhouette.
    float nine=smoothstep(1677.53,1677.68,time)*(1.-smoothstep(1677.89,1678.32,time));
    float hull=nine*(1.-smoothstep(22.,35.,length(pos-vec3(89.2,-51.5,19.))));
    float blocked=1.-inc*vis;
    base*=mix(1.,.19,hull*blocked*(1.-.42*tangent));
    if(time>1677.708 && time<1682.4 && length(pos-vec3(89.2,-51.5,19.))<103. && interior<.5){
        float burn=smoothstep(1677.715,1678.21,time);
        vec3 p=loc+vec3(.13,-.17,.22);
        float charred=n3(p*.73)*.53+.28*n3(p*2.38)+.19*n3(p*7.21);
        float deposit=smoothstep(.353,.669,charred+(.54-n3(p*.24))*.54);
        float blister=smoothstep(.55,.83,.6*charred+.4*n3(4.*p));
        float age=time-1677.708;
        base*=1.-.85*burn*deposit;
        float lip=smoothstep(.37,.88,facing)*smoothstep(.63,.8,deposit)*(1.-smoothstep(.81,.89,deposit));
        base+=vec3(1.,.172,.034)*(.42*blister+.063*lip)*burn*exp(-age*.76);
        float grazing=pow(sat(1.-facing),1.9);
        vec3 refl=reflect(-V,N);
        float face=dot(refl,L);
        float bounce=smoothstep(-.6,.5,face)*(.21+.79*flow)*(.22+.78*vis);
        base+=vec3(1.,.301,.052)*(.38+1.4*grazing)*bounce*burn*exp(-age*.93);
    }
    return base+tint*response*attenuation*coat*1.33*(1.-.68*hull*blocked);
}

// Occlusion from neighboring first-surface depths; weights use the size of a pixel at z.
float contact(vec2 uv,float z) {
    if(z>1350.) return 1.;
    float stepZ=max(.002,z/resolution.y);
    float sum=0.;
    vec2 dir=vec2(.813,.582);
    vec2 px=1./resolution;
    float rad=min(26.,max(7.,.21/stepZ));
    for(int i=0;i<7;i++){
        float span=1.7+pow((float(i)+1.)/7.,1.57)*rad;
        vec2 off=dir*px*span;
        float a=texture(craft,uv+off).a;
        float b=texture(craft,uv-off).a;
        float w=stepZ*(span+.5);
        float d1=max(0.,(z-a)/w),d2=max(0.,(z-b)/w);
        float bias=abs(max(0.,d1-d2))*.08;
        float curvature=sat((2.*z-a-b)/w*.62);
        if(a>0. && b>0.)sum+=curvature*max(sat(d1-.21)/(1.+.08*d1*d1),sat(d2-.21)/(1.+.08*d2*d2));
        dir=mat2(-.737,.675,-.675,-.737)*dir;
    }
    return exp(-.218*sum);
}
vec3 airlight(vec3 d,float depth,vec3 rgb){
    float a=1.-smoothstep(17.,82.,alt+.001*eye.z);
    float height=alt+.001*eye.z;
    float mu=sat(dot(d,sun));
    float city=1.-smoothstep(.6,4.,height);
    float mist=1.-exp(-(.000145+city*.000073)*depth);
    vec3 fog=mix(vec3(.166,.261,.286),vec3(.385,.483,.527),.61+.39*d.z);
    fog+=vec3(1.,.89,.68)*pow(mu,12.)*.64;
    float md=exp(-depth*.0022);
    return mix(rgb,fog,mist*a)+vec3(.86,.79,.65)*a*pow(mu,40.)*(1.-md)*.12;
}
// Exhaust condensation during ignition. The plumes are world space volumes, not screen sprites.
vec3 vent(vec3 col,vec3 d,float lim,float sec,vec3 source,float radius,float energy){
    vec3 rel=eye-source;
    vec3 scale=vec3(1.,1.,1.48)/radius;
    vec3 o=rel*scale,v=d*scale;
    float b=dot(o,v)/dot(v,v);
    vec3 ctr=o-v*b;
    float k=1.58-dot(ctr,ctr);
    if(k<0.)return col;
    float h=sqrt(k/dot(v,v));
    float start=max(0.,-b-h);
    float end=min(lim,h-b);
    if(start>=end)return col;
    float dx=(end-start)/22.;
    vec3 q=o+v*(start+dx*hsh(gl_FragCoord.xy+jit));
    float through=1.;
    vec3 L=vec3(0.);
    for(int i=0;i<22;i++,q+=v*dx){
        vec3 p=q*3.2+vec3(-sec*.31,12.,-sec*.39);
        float n=.56*n3(p)+.26*n3(p*2.26)+.136*n3(p*5.2)+.069*n3(p*12.6);
        float den=smoothstep(.03,.51,n*1.3+.29-length(q));
        float s=1.-exp(-dx*den*energy*8./radius);
        float sunlit=sat(.41+dot(q,sun)*.47+n*.32);
        L+=s*through*(vec3(.39,.49,.55)*(.36+.54*sunlit)+vec3(1.,.87,.67)*pow(sunlit,4.)*.66+vec3(1.3,.39,.058)*exp(-dot(q,q)*7.));
        through*=1.-s;
        if(through<.003)break;
    }
    return L+col*through;
}

uniform sampler3D plumes,rolls;
uniform float harbourAir,cell;
vec4 portCloud(vec3 ray,float limit,inout float motion){
    if(harbourAir<.5)return vec4(.0);
    vec3 p=eye+vec3(.0,.0,altitude);
    vec3 safe=mix(vec3(.00001),ray,greaterThan(abs(ray),vec3(.00001)));
    vec3 low=vec3(-35.84,-28.8,-3.2);
    vec3 high=vec3(35.84,22.4,30.08);
    vec3 p0=(low-p)/safe,p1=(high-p)/safe;
    vec3 l=min(p0,p1),h=max(p0,p1);
    float entry=max(.0,max(l.x,max(l.y,l.z)));
    float exitAt=min(limit,min(h.x,min(h.y,h.z)));
    if(entry>=exitAt)return vec4(.0);
    bool launch=stage==28.;
    float t=(sourceFrame-(launch?29069.:28381.))/24.;
    float thrust=launch?smoothstep(29097.,29119.,sourceFrame):.0;
    float elapsed=t*(launch?1.64:1.18);
    vec3 drift=vec3(.19,-.31,1.148)*elapsed+vec3(.0,-1.96,4.47)*thrust;
    vec3 inverseSize=1./(high-low);
    float random=textureLod(grain,gl_FragCoord.xy/1024.,.0).r;
    float stepS=.293;
    float d=entry+stepS*random;
    float sum=.0,proximity=.0;
    vec3 scatter=vec3(.0);
    float fwd=dot(ray,sun);
    float rim=pow(max(.0,fwd),5.);
    for(int i=0;i<173;i++){
        if(d>=exitAt)break;
        vec3 sampleP=p+ray*d;
        vec3 uv=(sampleP-low)*inverseSize;
        vec4 bulk=textureLod(plumes,uv,.0);
        float delta=mix(.249,.691,1.-smoothstep(.0,.091,bulk.r));
        if(bulk.r>.004){
            vec3 q=(sampleP-drift)*vec3(3.331,3.127,3.663);
            // Advect sub-cell noise with the same rising air as the bulk.
            q*=launch?.636:.991;
            float rind=.0;
            float puffLight=.0;
            if(launch){
                // The silvery edge breaks up into little swirls. Do this
                // below the lattice spacing, without another dense grid.
                vec3 bend=vec3(fetchN(q*.341),fetchN(q*.341+42.69),fetchN(q*.341+63.133))-.5;
                vec3 uv2=uv+inverseSize*bend*.966;
                vec4 secondary=textureLod(plumes,uv2,.0);
                bulk=mix(bulk,secondary,.761);
                q+=bend*1.681;
                vec3 w=q*.06244;
                float surface=textureLod(rolls,w,.0).r;
                float fine=textureLod(rolls,w.yzx*2.66+vec3(.4,.8,.03),.0).r;
                float sunny=textureLod(rolls,w+sun*.018,.0).r;
                rind=.815*surface+.311*fine-.702;
                puffLight=surface-sunny;
            }
            float a=fetchN(q);
            float b=fetchN(q.yzx*2.162+45.729);
            float c=fetchN(q.zxy*4.391-11.4);
            float e=fetchN(q*9.12+17.273);
            float veining=.453*a+.317*b+.156*c+.074*e-.501;
            float mixin=clamp(veining*1.742+.58,.16,1.);
            float density=max(.0,bulk.r+(veining*(launch?.916:1.109)-.018)*min(1.,5.866*bulk.r));
            density=max(.0,density+rind*.887*clamp(3.748*bulk.r,.0,1.));
            float thin=exp(-density*delta*(launch?2.81:.748));
            float transmission=1.-sum;
            float dt=(1.-thin)*transmission;
            // Keep very transparent cells bright by recovering the key on
            // the partially occupied edge of the trilinear footprint.
            float k=sat(bulk.g+.183*veining+.413*puffLight);
            k=mix(.414,k,smoothstep(.0,.081,bulk.r));
            float up=smoothstep(-2.164,8.078,sampleP.z);
            float indirect=bulk.b*.67+.19*up+.14*mixin;
            float illumination=(.192+.381*indirect+.442*sqrt(k))*(.862+.148*up);
            vec3 cool=mix(vec3(.731,.839,.898),vec3(.927,.961,.993),indirect);
            vec3 milk=mix(cool,vec3(1.102,1.081,1.058),sqrt(k));
            vec3 lit=milk*illumination+vec3(.021,.032,.039)+rim*vec3(.293,.264,.194);
            if(!launch){
                lit*=.791+.116*up;
                lit+=vec3(.052,.044,.033)*(1.-up);
                lit+=vec3(.139,.138,.137);
                float behind=smoothstep(3.,8.,sampleP.y)*(1.-smoothstep(11.,17.,abs(sampleP.x)));
                lit*=vec3(.997,1.,1.017)-.22*behind;
            }else{
                // Cool lower layer near the front dock, direct sunlight in the
                // openings near the far columns and lapping over the rolls.
                float nearBank=1.-smoothstep(-15.,-4.,sampleP.y);
                float high=smoothstep(-2.12,6.312,sampleP.z-thrust*4.32);
                lit*=mix(.902,.89,nearBank);
                lit+=vec3(.158,.165,.174)*puffLight;
                float slab=1.-smoothstep(-1.52,4.39,sampleP.z-.811*thrust);
                vec3 shadow=vec3(.163,.112,.078)*slab;
                lit-=nearBank*(shadow+.026)*(1.-.48*k);
                // Light blocked by the upper lobe of each roll.
                lit+=nearBank*(.049*(k-.51)+.11*veining);
                lit*=1.-.128*smoothstep(29097.,29117.,sourceFrame)*nearBank;
                lit+=vec3(.031,.035,.026)+.079*(1.-nearBank);
                float angle=dot(sampleP.xy*.094,vec2(.783,.37))-.11*t;
                float glint=.052+.037*cos(3.22*angle)+.091*max(.0,1.2*veining);
                lit+=vec3(.717,.814,.758)*nearBank*glint;
                lit*=1.-.083*nearBank*(1.-high);
                lit+=.046*nearBank*smoothstep(.0,1.,k);
                float hot=bulk.w*(.794+.21*veining);
                lit=mix(lit,lit*vec3(1.032,.966,.894)+vec3(.434,.156,.087),hot);
                lit+=glare*vec3(.084,.049,.052)*smoothstep(.0,6.7,up*10.);
                float radial=dot(abs(sampleP.xy)-portCentre,abs(sampleP.xy)-portCentre);
                float heat=exp(-.0127*radial)*glare;
                lit=mix(lit,vec3(.995,.779,.684),heat*.392);
                vec3 mouth=vec3(abs(sampleP.xy)-portCentre,max(.0,sampleP.z-altitude+5.));
                float ember=exp(-.021*dot(mouth,mouth))*smoothstep(29100.,29117.,sourceFrame);
                lit+=vec3(.352,.133,.089)*ember;
                float vent=smoothstep(29096.,29106.,sourceFrame)*(1.-smoothstep(29113.,29124.,sourceFrame));
                float forwardBank=smoothstep(17.,22.,-sampleP.y);
                float region=smoothstep(.37,.622,fetchN(sampleP*.291-drift*.247));
                lit*=1.-(.084+.153*region)*forwardBank*vent;
                lit+=vec3(.07,.076,.085)*forwardBank*vent*(1.-high);
                lit+=.155*vent*forwardBank*puffLight;
            }
            scatter+=lit*dt;
            sum+=dt;
            proximity+=dt*d;
            if(sum>.992)break;
        }
        d+=delta;
    }
    if(sum>.12)motion=proximity/sum;
    return vec4(scatter,sum);
}

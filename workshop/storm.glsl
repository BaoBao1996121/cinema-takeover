// Tower-relative weather, smoke and burning insulation. All lengths in metres.
uniform float stationZ;
float sootFbm(vec3 v){
    mat3 turn=mat3(.00,.80,.60,-.80,.36,-.48,-.60,-.48,.64);
    float b=n3(v)*.525;
    v=turn*v*2.03+17.;b+=n3(v)*.264;
    v=turn*v*2.05-3.;b+=n3(v)*.136;
    return b+n3(turn*v*2.31)*.075;
}
vec3 stormLayer(vec3 base,vec3 d,float depth){
    if(time<=2027.7||time>2045.)return base;
    float age=time-2033.7;
    vec3 o=eye-vec3(0.,0.,stationZ);
    float fwd=-dot(o,d);
    float distance2=dot(o,o)-fwd*fwd;
    if(distance2>231361.)return base;
    float span=sqrt(max(.0,231361.-distance2));
    float from=max(0.,fwd-span);
    float to=min(depth,fwd+span);
    if(abs(d.z)>.0001){
        vec2 z=(vec2(-245.,266.)-o.z)/d.z;
        from=max(from,min(z.x,z.y));
        to=min(to,max(z.x,z.y));
    }
    if(to<=from)return base;
    float onset=smoothstep(-6.,-1.15,age);
    float rupture=smoothstep(-.8,2.65,age);
    float lift=smoothstep(1.7,3.3,age);
    float choke=smoothstep(3.92,5.52,age);
    float clear=smoothstep(6.08,7.85,age);
    float sunbreak=smoothstep(-.37,.57,age);
    float fireAge=smoothstep(-2.12,-.37,age)*(1.-smoothstep(6.7,10.,age));
    // Fresh smoke lies below the station. The open shaft clears on the reverse shot.
    float apron=smoothstep(-2.1,-.66,age)*(1.-smoothstep(3.15,4.43,age));
    float count=floor(clamp(28.+17.*skyQuality+12.*apron,32.,74.)+.5);
    float jitter=fract(52.982*fract(dot(gl_FragCoord.xy+jit,vec2(.06711056,.00583715))));
    if(apron>0.)jitter=mix(jitter,hsh(gl_FragCoord.xy+jit),apron);
    vec3 light=vec3(0.);
    float trans=1.;
    vec3 drift=vec3(2.67,-1.33,6.83)*age;
    // Spend the greatest share of samples on smoke close to the camera.
    float concentrate=.83*(1.-smoothstep(55.,224.,length(o)));
    for(int i=0;i<74;i++){
        if(float(i)>=count||trans<.006)break;
        float u=(float(i)+.22+.56*jitter)/count;
        float t=mix(from,to,u*mix(1.,u,concentrate));
        float stride=(to-from)/count*mix(1.,2.*u,concentrate);
        vec3 p=o+t*d;
        float r=length(p.xy);
        float envelope=(1.-smoothstep(385.,461.,length(p)))*smoothstep(-243.,-192.,p.z)*(1.-smoothstep(213.,260.,p.z));
        float bank=length(vec2(r-190.,(p.z-59.)*.99));
        float belt=length(vec2(r-93.-rupture*16.,(p.z+31.+rupture*33.)*.85));
        if(bank>201.&&belt>154.&&r>105.)continue;
        vec3 q=p-drift;
        vec3 fold=vec3(n3(q*.016+27.),n3(q*.014-21.),n3(q*.02))-.5;
        vec3 v=(q+fold*26.)*.038;
        float coarse=sootFbm(v);
        float granule=n3(v*6.7+fold*2.);
        float mass=.55*coarse+.37*fold.z+.185+.08*granule;
        float wall=1.-smoothstep(76.,157.,bank-(mass-.5)*194.);
        // Ragged windward edge, washed white by daylight on one side.
        float hole=smoothstep(80.-.57*p.z,142.-.39*p.z,r);
        wall*=hole;
        wall*=.36+.64*smoothstep(.33,.64,coarse);
        // Cumulus towers meet the expanding veil of debris from the east.
        vec3 cell=vec3(p.x-182.,p.y+11.,p.z+62.);
        float bankFace=length(cell*vec3(1.14,.71,1.));
        float billowFront=(1.-smoothstep(37.,82.,bankFace-126.*(mass-.5)));
        wall=max(wall,billowFront*hole);
        float bankShadow=1.-smoothstep(104.,216.,length(vec3(p.x+5.,p.y,p.z+81.)));
        float cold=bankShadow*(1.-sunbreak)*smoothstep(.27,.61,mass);
        float wallSoot=smoothstep(.27,.71,.34*granule+.66*mass);
        float crownFall=1.-smoothstep(65.,145.,length(vec3(p.xy,p.z-92.)));
        float rear=crownFall*wallSoot*(1.-lift)*.73;

        float tower=1.-smoothstep(54.,117.,length(vec3(p.x+139.,p.y+31.,p.z+7.)*.78));
        float soot=smoothstep(.049,.36,(48.-belt)*.009+mass-.5);
        soot=max(soot,tower*smoothstep(.26,.65,mass)*.77);
        soot=(soot+rear*.91+cold*.49)*smoothstep(-2.5,-.58,age);
        float plume=0.,hotspot=0.,facing=0.;
        if(apron>.001){
            // Corner of a broken bank. Keep large, distinct cumulus heads
            // and eat into their lower edge with rolling ash.
            vec3 P=vec3(.79*p.x-.613*p.y,.613*p.x+.79*p.y,p.z);
            vec3 T=P+fold*31.+vec3(-4.,2.,-4.)*age;
            float tuft=min(length((T-vec3(166.,-21.,-73.))*vec3(1.,.75,1.19)),
                           length((T-vec3(183.,61.,-45.))*vec3(.92,1.,.82)));
            float skin=tuft-97.*(mass-.5)-28.*(granule-.5);
            facing=(1.-smoothstep(37.,76.,skin))*apron;
            float skyHole=smoothstep(156.,198.,T.x-105.*(mass-.5));
            wall=max(wall,facing*smoothstep(.17,.5,mass))*(1.-.89*skyHole*apron);
            facing*=1.-skyHole;
            float lee=length((T-vec3(-125.,-41.,-68.))*vec3(1.,1.34,1.14));
            float cloudHead=apron*(1.-smoothstep(31.,69.,lee-153.*(mass-.5)));
            wall=max(wall,cloudHead);
            facing+=.18*cloudHead;
            // Detached smoke heads over separate broken bays, advection in
            // tower coordinates. Scattering remains continuous across cuts.
            vec3 stack=P+fold*15.+vec3(3.,-2.,4.)*age;
            float radius=length(stack.xy);
            float sootHead=length(vec2(radius-87.,(stack.z+57.)*1.36));
            float hub=length(vec2(radius-31.,(stack.z+35.)*.78));
            float clump=n3(stack*.032+7.);
            float splits=smoothstep(.34,.7,.44*clump+.35*coarse+.21*granule);
            float canopy=1.-smoothstep(17.,44.,sootHead-49.*(mass-.5));
            float spout=1.-smoothstep(3.,17.,hub-21.*(mass-.5));
            plume=apron*(canopy*(.08+1.52*splits)+1.75*spout*splits);
            plume+=apron*(1.-smoothstep(3.,24.,abs(stack.z+38.)))*(1.-smoothstep(10.,45.,r))*.36;
            vec3 veil=P+19.*fold;
            float wisp=length((veil-vec3(-14.,22.,-41.))*vec3(.56,.73,1.3));
            plume+=apron*(1.-smoothstep(7.,27.,wisp-41.*(mass-.5)))*(.66+.53*clump);
            vec3 flame=P+fold*6.5;
            float head=length((flame-vec3(72.,.2,-58.))*vec3(.94,1.36,.83));
            float flank=length((flame-vec3(-69.,-17.,-49.))*vec3(1.,1.41,.94));
            float aft=length((flame-vec3(39.,66.,-56.))*vec3(1.21,.91,1.));
            float core=min(head,min(flank*1.11,aft*1.24));
            float source=1.-smoothstep(3.,18.,core-46.*(coarse-.5)-11.*fold.y-12.*(granule-.5));
            source*=.38+.67*smoothstep(.25,.67,.6*granule+.4*clump);
            hotspot=source*apron*(.19+.81*smoothstep(-.6,.96,age));
            plume+=apron*.93*(1.-smoothstep(13.,30.,core-47.*(mass-.5)));
            soot+=plume*1.84;
        }
        float trail=0.;
        float flashes=0.;
        float jets=0.;
        if(lift>0. && r<124.){
            // Rising plumes lick around the open centre and fold into it
            // once the deck has started to come apart.
            vec3 steam=p-vec3(-2.1,1.57,12.4)*age;
            float curl=sootFbm(steam*.118+fold*1.5);
            float crown=length(vec2(r-30.-p.z*.218,(p.z-6.)*.37));
            float scallop=crown+(curl-.5)*37.+(coarse-.5)*26.;
            float tunnel=1.-smoothstep(8.,31.,r);
            float close=1.-smoothstep(99.,121.,r);
            float over=1.-smoothstep(51.,122.,abs(p.z-16.));
            float column=(1.-smoothstep(3.,25.,scallop))*(1.-.82*tunnel);
            float billow=smoothstep(.31,.74,.59*curl+.41*coarse)*choke;
            trail=lift*close*over*max(column,billow*(1.-.64*clear));
            trail*=1.-.59*smoothstep(8.,36.,-p.z);
            trail*=.52+.69*smoothstep(.32,.54,curl);
            float ragged=smoothstep(.23,.68,.59*curl+.41*granule);
            trail+=.82*choke*(1.-.61*clear)*ragged*smoothstep(-1.,33.,p.z)*close*over;
            jets=(1.-smoothstep(3.,14.,abs(r-23.+2.*choke)))*(1.-smoothstep(4.,16.,abs(p.z+13.-21.*choke)));
            jets*=lift;
            jets+=.49*lift*(1.-smoothstep(8.,21.,abs(r-32.)))*(1.-smoothstep(7.,26.,abs(p.z+4.)));
            vec3 pocket=p-vec3(0.,0.,10.4*age);
            float nearFire=choke>0.?sootFbm(pocket*.29+fold):0.;
            flashes=smoothstep(.651,.795,nearFire)*choke*close*(1.-smoothstep(18.,61.,abs(p.z-27.)));
            flashes*=smoothstep(6.,18.,r);
            trail*=smoothstep(.0,6.,t)*(.76+.24*choke);
            trail*=1.-(1.-choke)*.71*tunnel;
        }
        if(wall+soot+trail+jets+flashes<.001)continue;
        float rim=coarse-sootFbm(v+sun*.67+fold*.12);
        float side=smoothstep(-161.,158.,p.x);
        float direct=sat(.13+.64*side+rim*2.01-.34*wall+.21*fold.x);
        vec3 cloudy=vec3(.023,.047,.061)+vec3(.91,.94,.95)*direct*direct;
        cloudy+=vec3(.32,.34,.37)*billowFront*sat(.62+2.87*rim-.21*wall);
        cloudy+=vec3(.143,.181,.201)*side*(1.-wall);
        cloudy*=.69+.31*sunbreak;
        float silver=sat(.42+2.11*rim+.6*(granule-.5)+.48*(1.-facing));
        cloudy+=facing*(vec3(.075,.057,.031)+vec3(1.08,1.13,1.17)*silver*silver);
        cloudy*=1.-.62*sat(plume);
        float grit=.68*granule+.32*n3(q*.79+fold);
        float cover=clamp(.136+1.39*rim+.14*side-.18*trail+.32*(grit-.5),0.,1.);
        vec3 ash=vec3(.003,.0063,.0068)+vec3(.071,.112,.141)*cover;
        ash*=.72+.39*grit+.25*clear;
        ash*=1.-.59*lift;
        float iron=length(vec2(r-90.,p.z+44.));
        float lip=1.-smoothstep(17.,42.,iron);
        float burn=(1.-smoothstep(14.,43.,belt))*max(.0,soot-plume*1.84)*(.4+.6*sunbreak)+jets+lip*.36;
        float beltFlare=lip*(.23+.77*rupture)*(1.-.71*lift);
        float pocketGlow=smoothstep(.48,.79,n3(q*.058+fold))*beltFlare;

        vec3 aged=q*vec3(.24,.24,.32)+vec3(2.,6.,age*1.72);
        float ember=n3(q*.094+17.+fold*.88)*.32+.43*n3(aged+fold)+.25*grit;
        float vein=1.-smoothstep(.0,.085,abs(.58*granule+.42*n3(q*.57+fold)-.47));
        float heat=sat((ember-.546)*3.67+.20*vein+.19*rim+.058*lift+.024*rupture);
        float flame=pow(heat,3.)*burn*fireAge;
        float hot=flame*heat*heat*heat;
        ash+=vec3(.092,.007,.001)*burn*sat(.12+rim);
        ash+=vec3(1.95,.12,.012)*flame+vec3(1.98,.67,.138)*hot*hot;
        ash+=jets*vec3(14.4,5.35,1.15)*hot;
        ash+=(beltFlare+4.6*pocketGlow)*vec3(7.4,1.65,.27)*pow(heat,6.)*fireAge;
        ash+=vec3(6.48,1.9,.47)*flashes*flashes*sat(.06+grit-.5*fold.z);
        if(apron>.001){
            float flare=smoothstep(.28,.78,ember+.24*(granule-.5)+.09*vein);
            ash*=1.-apron*.47;
            ash+=vec3(.022,.023,.021)*plume*sat(.31+rim*2.4+grit*.23);
            ash+=hotspot*(vec3(.142,.023,.007)+vec3(3.45,.51,.058)*flare*flare
                +vec3(13.1,5.25,1.41)*pow(flare,9.));
        }
        float water=(.017*wall+.009*facing)*smoothstep(0.,24.,t);
        float dark=(.016*soot+.044*trail+.021*jets+.013*flashes+.003*beltFlare)*(.55+.82*grit);
        float rho=water+dark;
        float opacity=1.-exp(-onset*envelope*rho*stride);
        vec3 scattering=(cloudy*water+ash*dark)/max(.0001,rho);
        light+=trans*opacity*scattering;
        trans*=1.-opacity;
    }
    // Surface-level pockets of burning insulation revealed through the smoke.
    vec3 hit=o+depth*d;
    float radius=length(hit.xy);
    if(radius<166.&&abs(hit.z)<139.){
        float scorch=sootFbm(hit*.17+vec3(.0,0.,age*.74));
        float glint=n3(hit*.92+age*.39)*.62+.38*n3(hit*2.71);
        float burning=smoothstep(.598,.83,.39*scorch+.61*glint);
        float bays=smoothstep(16.-lift*8.,42.-lift*25.,radius);
        float core=smoothstep(.0,.62,scorch-.21);
        float shaft=lift*(1.-smoothstep(18.,42.,radius));
        float raking=smoothstep(.47,.64,scorch)*shaft;
        float island=smoothstep(.35,.72,.7*n3(hit*.048+14.)+.30*scorch);
        float charred=mix(1.,.07+1.13*island*island,apron);
        base*=1.-apron*(.13+.33*(1.-island))*smoothstep(8.,45.,radius);
        base+=charred*bays*fireAge*(vec3(.32,.019,.002)*burning+vec3(6.7,2.15,.44)*burning*burning*core);
        base+=raking*bays*vec3(.33,.083,.024)*glint;
    }
    return base*trans+light;
}

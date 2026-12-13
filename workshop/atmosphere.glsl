// All distances in this file are in kilometres. The tangent plane is centred on
// the tower. Only the near cumulus layer needs full volumetric integration.
uniform float skyQuality;
const float atRadius=6371.0;
const vec3 atSun=vec3(1.,.845,.674);
float atSurface(vec3 ro,vec3 d,float z){
    float b=dot(ro,d);
    float c=(length(ro)-(atRadius+z))*(length(ro)+atRadius+z);
    float det=b*b-c;
    if(det<0. || b>0.)return -1.;
    return c/(-b+sqrt(det)+1.e-7);
}
vec3 atStars(vec3 d){
    vec2 p=d.xy/(.95+abs(d.z))*342.;
    vec3 c=vec3(.00009,.00021,.00044);
    for(int j=0;j<2;j++){
        vec2 id=floor(p);
        vec2 delta=fract(p)-.17-.66*vec2(hsh(id+71.),hsh(id+13.));
        c+=mix(ice,atSun,hsh(id+27.))*smoothstep(.981,1.,hsh(id))*
            exp(-dot(delta,delta)*97.)*.31;
        p=p*1.721+104.;
    }
    return c;
}
// Weather map, advected across the sea with two rotating fronts. At grazing
// incidence this distant layer becomes indistinguishable from the blue limb.
float atWeather(vec2 p){
    vec2 q=p-vec2(126.,-113.);
    float r=length(q);
    float a=3.85*exp(-r*.013);
    q=mat2(cos(a),sin(a),-sin(a),cos(a))*q;
    q+=11.*(vec2(fb(q*.029+3.),fb(q*.021-16.))-.5);
    float front=fb(q*vec2(.012,.032));
    float broken=fb(q*vec2(.104,.145));
    float fine=fb(p*.63);
    float mass=.43*front+.32*broken+.25*fine;
    mass+=.098*exp(-r*.013)-.25*exp(-r*.18);
    return smoothstep(.471,.628,mass);
}
vec3 atSea(vec3 p,vec3 d,float h,float sec){
    vec3 n=normalize(p);
    vec2 q=p.xy;
    float broad=fb(q*vec2(.006,.009)+27.);
    float coast=.69*broad+.24*fb(q*.047+8.)+.07*fb(q*.482);
    coast-=.26*exp(-length(q)*.089);
    float shore=smoothstep(.563,.603,coast);
    float land=smoothstep(.601,.604,coast);
    vec3 water=mix(vec3(.004,.032,.064),vec3(.017,.171,.182),shore);
    float glint=sat(dot(reflect(d,n),sun));
    float wind=n2(q*vec2(9.,46.)+sec*.32);
    float wind2=n2(q*vec2(74.,129.)-sec*.64);
    float gloss=pow(glint,135.)*(.41+wind*wind2*1.3)+pow(glint,1134.)*1.5;
    water+=atSun*gloss+vec3(.012,.022,.021)*wind;
    float upland=fb(q*.23);
    vec3 terrain=mix(vec3(.014,.044,.036),vec3(.142,.134,.089),upland);
    terrain+=vec3(.37,.292,.175)*exp(-abs(coast-.603)*313.);
    return mix(water,terrain,land);
}
// A clear channel around the elevator keeps the nearby view readable. The
// weather still intersects the flight path beyond that narrow gap.
float atCumulus(vec3 p,float detail){
    float z=(p.z-1.4)*.184;
    vec3 a=p*vec3(.31,.31,.39);
    float m=n3(a)*.56+n3(a*2.19+9.)*.31+n3(a*4.8-17.)*.13;
    float shape=m-.422-.36*sq(z-.31)-.29*(1.-smoothstep(.01,.17,z));
    if(detail>.5){
        float t=n3(a*10.6+1.)+.53*n3(a*23.8-3.)+.24*n3(a*52.);
        shape+=.11*(t-.915);
    }
    return sat(shape*6.)*smoothstep(.015,.091,z)*(1.-smoothstep(.83,1.,z));
}
vec3 atMarch(vec3 origin,vec3 d,vec3 bg,float sec,float mu){
    float dz=abs(d.z)<1.e-5 ? 1.e-5 : d.z;
    // Stretch the layer vertically at the high cloud shelf, leaving the lift throat open.
    float shelf=smoothstep(6.7,10.5,origin.z)*(1.-smoothstep(17.,29.,origin.z));
    float cap=1.+.76*shelf;
    origin.z/=cap;
    float a=(1.40-origin.z)/dz;
    float b=(6.84-origin.z)/dz;
    float beg=max(0.,min(a,b));
    float end=min(112.,max(a,b));
    if(end<=beg)return bg;
    float q=skyQuality>0.?clamp(skyQuality,.3,2.):1.;
    float dt=clamp((end-beg)/(39.*q),.019,.51/q);
    float rand=fract(52.982*fract(dot(gl_FragCoord.xy+jit,vec2(.06711056,.00583715))));
    float t=beg+rand*dt;
    float trans=1.;
    vec3 accum=vec3(0.);
    vec3 wind=vec3(.016*sec-24.,.069*sec*.1+11.,.0);
    float phase=.75+.24*pow(mu,5.)+1.44*pow(mu,32.);
    vec3 haze=mix(vec3(.16,.306,.431),vec3(.62,.728,.77),1.-abs(d.z));
    haze+=atSun*.42*pow(mu,9.);
    for(int i=0;i<88;i++){
        if(t>=end||trans<.007)break;
        vec3 p=origin+d*t;
        float stepD=min(dt*(1.+.019*(t-beg)),end-t);
        float gap=smoothstep(mix(.9,.29,shelf),mix(2.5,1.0,shelf),length(p.xy));
        p+=wind;
        float den=atCumulus(p,1.)*gap;
        if(shelf>.01){
            float billow=atCumulus(p*vec3(1.4,1.4,1.03)+vec3(2.,.0,-.72),1.);
            den=max(den,billow*shelf*gap*.78);
        }
        if(den>.003){
            float shade=.57*atCumulus(p+sun*.18,0.)+
                        .83*atCumulus(p+sun*.48,0.)+
                        .98*atCumulus(p+sun*1.19,0.)+
                       1.13*atCumulus(p+sun*2.37,0.);
            float vis=exp(-2.32*shade);
            float top=smoothstep(2.1,6.47,p.z);
            vec3 indirect=vec3(.128,.214,.297)*(.48+1.21*top)*(1.-.27*den);
            vec3 direct=atSun*(.08+phase*vis)*(.77+.33*top);
            vec3 scattering=indirect+direct;
            scattering*=.78+.23*sat(dot(sun,d)+.6)+.085*n3(p*23.);
            scattering+=vec3(.13,.12,.102)*smoothstep(.33,.81,top)*vis;
            float path=t*min(1.,7.8/max(origin.z,.1));
            float fog=1.-exp(-.038*path);
            scattering=mix(scattering,haze,fog*.91);
            float alpha=1.-exp(-den*stepD*6.35);
            accum+=trans*alpha*scattering;
            trans*=1.-alpha;
        }
        t+=stepD;
    }
    return accum+trans*bg;
}
// Evaluate weather in planet-fixed kilometres. Each octave fades before its
// wavelength falls below the projected pixel width, especially at the limb.
float orbBand(vec2 p,float span){
    return (n2(p)-.5)*(1.-smoothstep(.29,1.38,span));
}
float orbCell(vec2 p,float span){
    mat2 roll=mat2(1.73,1.09,-1.09,1.73);
    float s=.56*orbBand(p,span);p=roll*p;
    s+=.25*orbBand(p,span*2.04);p=roll*p;
    s+=.12*orbBand(p,span*4.18);p=roll*p;
    return s+.07*orbBand(p,span*8.52);
}
vec2 orbFront(vec2 p){
    vec2 q=p-vec2(126.,-113.);
    float r=length(q);
    float a=3.78*exp(-r*.010);
    q=mat2(cos(a),sin(a),-sin(a),cos(a))*q;
    vec2 warp=vec2(orbCell(q*.021,0.),orbCell(q*.018+41.,0.));
    return q+warp*13.;
}
// Coherent storm cells across distinct heights. The lower sheet is broken
// stratocumulus, the denser shelf above it casts a displaced shadow.
float orbBank(vec2 q,vec2 centre,float px){
    float front=orbCell(q*vec2(.008,.019),px*.019);
    float cells=orbCell(q*vec2(.057,.09),px*.09);
    float erosion=orbCell(centre*.39,px*.39);
    float dust=orbCell(centre*1.12,px*1.12);
    float r=length(q);
    float swirl=.097*exp(-r*.010)-.402*exp(-r*.112);
    return .505*front+.33*cells+.231*erosion+.135*dust+swirl;
}
vec3 orbPlanet(vec3 ro,vec3 d,float t,float sec){
    vec3 pt=ro+t*d;
    vec3 normal=normalize(pt);
    float cosine=sat(-dot(d,normal));
    float daylight=sat(dot(normal,sun));
    vec2 ground=pt.xy;
    float px=t*1.52*length(rdx)/(resolution.x*max(.25,sqrt(cosine)));
    float coast=.68*orbCell(ground*vec2(.006,.009)+27.,px*.009)+
                .24*orbCell(ground*.047+8.,px*.047)+
                .08*orbCell(ground*.34,px*.34)-.26*exp(-length(ground)*.089);
    float land=smoothstep(.065,.070+.008*sat(px),coast);
    float shelf=smoothstep(.005,.078,coast);
    float rivers=orbCell(ground*.11,px*.11);
    vec3 sea=mix(vec3(.0015,.012,.021),vec3(.006,.041,.052),shelf);
    float glint=sat(dot(reflect(d,normal),sun));
    sea+=atSun*(.23*pow(glint,75.)+1.0*pow(glint,448.));
    vec3 terrain=mix(vec3(.002,.017,.013),vec3(.067,.068,.04),sat(.27+1.47*rivers+coast*.85));
    terrain+=vec3(.085,.078,.044)*exp(-abs(coast-.066)*346.);
    vec3 col=mix(sea,terrain,land);
    vec2 wind=sec*vec2(.014,.0045);
    vec2 low=ro.xy+d.xy*atSurface(ro,d,2.1)+wind;
    vec2 mid=ro.xy+d.xy*atSurface(ro,d,5.3)+wind;
    vec2 high=ro.xy+d.xy*atSurface(ro,d,10.8)+wind*1.37;
    vec2 q=orbFront(mid);
    vec2 s=sun.xy/max(daylight,.11);
    float field=orbBank(q,mid,px);
    float atSunward=orbBank(q+s*.71,mid+s*.71,px);
    float shadow=orbBank(orbFront(ground+wind+s*5.3),ground+wind+s*5.3,px);
    float density=smoothstep(-.008,.136,field);
    float topShade=sat(.46+(field-atSunward)*3.71+field*1.96);
    // A deeper, cooler body on oblique lines of sight gives a shelf a
    // visible windward face and a separate shadow at the water surface.
    vec2 stepRay=d.xy*(1.43/max(.24,cosine));
    float body=orbBank(q+stepRay,mid+stepRay,px);
    float shoulder=smoothstep(.006,.144,body);
    float fractured=orbCell(low*.66,px*.66)+.48*orbCell(low*2.35,px*2.35);
    float broken=smoothstep(.012,.251,.25*orbCell(low*.015,px*.015)
                          +.54*orbCell(low*.128,px*.128)+.35*fractured);
    float shade=smoothstep(.014,.161,shadow);
    col*=1.-shade*.85;
    float clear=smoothstep(.219,.81,cosine);
    vec3 lowLight=mix(vec3(.073,.096,.12),vec3(.43,.47,.46),
                  sat(.45+fractured*1.24-.58*shade));
    col=mix(col,lowLight,broken*.82);
    vec3 fill=mix(vec3(.034,.066,.082),vec3(.264,.289,.285),sat(.26+body+fractured*.49));
    col=mix(col,fill,shoulder*.89);
    vec3 cloud=mix(vec3(.063,.11,.128),vec3(.89,.91,.85),topShade*topShade);
    cloud+=vec3(.18,.17,.13)*orbBand(mid*3.09,px*3.09)*topShade;
    col=mix(col,cloud,density);
    // Feathered cirrus filaments advect faster than the cumulus underneath.
    vec2 v=high+31.*orbCell(high*.018,px*.018);
    float silk=orbCell(v*vec2(.044,.184),px*.184)+.41*orbCell(v*vec2(.067,.43),px*.43);
    float veil=smoothstep(.067,.39,silk*.46+orbCell(high*.009,px*.009));
    col=mix(col,vec3(.54,.592,.584),veil*.44);
    col*=.63+.68*daylight;
    // Atmospheric extinction suppresses distant texture flicker without
    // erasing the cloud relief in a straight-down view.
    float optical=1./max(.019,cosine);
    float visibility=exp(-.142*optical);
    vec3 haze=mix(vec3(.041,.141,.184),vec3(.208,.39,.425),exp(-cosine*7.1));
    haze+=atSun*.052*pow(sat(dot(d,sun)),17.);
    float cloudGap=sat(1.-max(density,shoulder));
    vec3 scattered=haze*(1.-visibility)*(1.-.36*shade*cloudGap*clear);
    return col*visibility+scattered;
}
vec3 orbSpace(vec3 d,float gap,float limb,float mu){
    // Two scale heights keep the grazing haze distinct from the thin rim.
    float angle=max(0.,limb);
    float upper=exp(-.025*gap-angle*7.3);
    float lower=exp(-.141*gap-angle*13.1);
    vec3 sky=vec3(.0022,.00276,.00284)+atStars(d)*(1.-upper)*.68;
    sky+=vec3(.0001,.142,.181)*upper+vec3(.199,.252,.268)*lower;
    sky+=atSun*.052*pow(mu,17.)*upper;
    return sky;
}

// Convective towers separated by breaks in a lower bank. Do not stretch the
// weather with the observer's height: the same clouds are visible from beneath.
float atTradeCloud(vec3 p, bool fine){
    float low=sq((p.z-4.8)*.32);
    float high=sq((p.z-10.55)*.345);
    float envelope=min(low,high+.20);
    vec3 w=p*vec3(.395,.395,.344);
    float field=.51*n3(w)+.238*n3(w*2.13+17.)+.135*n3(w*4.49-2.);
    // Wind-driven cumulus gathers in the updraft to the north of the lift.
    vec3 d=(p-vec3(3.58,14.78,4.65))*vec3(.57,.67,.83);
    float rising=max(0.,1.-.44*dot(d,d));
    float shape=field-.526-.194*envelope+.211*rising*rising;
    // A long, irregular break in the leeward bank exposes the coastal shelf.
    float bay=smoothstep(6.,13.,p.x)*(1.-smoothstep(22.,37.,p.x));
    float lee=abs(p.y-(.49*p.x+8.1));
    shape-=.09*bay*(1.-smoothstep(.75,5.,lee));
    vec3 smallCell=(p-vec3(4.79,15.2,3.36))*vec3(.91,.69,1.23);
    float secondary=max(0.,1.-.51*dot(smallCell,smallCell));
    shape+=.19*sq(secondary);
    // The later flight looks inland through a gap above the trees.
    shape-=smoothstep(1998.,2006.,time)*mix(.086,.049,smoothstep(7.,11.,p.z));
    if(fine && shape>-.157){
        vec3 u=w*9.35;
        float breakup=.105*n3(u)+.064*n3(u*2.13+4.)+.039*n3(u*4.5)+.024*n3(u*9.4)-.118;
        shape+=breakup*(1.+.95*max(rising,secondary));
    }
    return smoothstep(-.027,.104,shape);
}
// Harbour, blocks and water share a single ground plane. Pixel footprint hides
// small features that could otherwise scintillate when the camera turns.
vec3 atHarbour(vec2 p,vec3 d,float t,float sec,vec3 wind){
    vec2 q=mat2(.821,-.571,.571,.821)*p;
    // Curving sandbar to the east. Deep channels remain between islets.
    float shelf=exp(-sq((q.x-22.)*.065)-sq((q.y-3.)*.142));
    float shore=-q.x*.019*(1.-1.12*shelf)+.43*(fb(q*.153+15.)-.5)+.33*(fb(q*.431)-.5)+.058*(fb(q*3.2)-.5);
    float r=length(p);
    float px=t*length(rdx)*1.8/resolution.x;
    float land=smoothstep(-.003,.004+px*.032,shore)*smoothstep(1.1,1.2,r);
    float depth=smoothstep(-.079,.0,shore);
    vec3 water=mix(vec3(.006,.044,.055),vec3(.009,.082,.087),depth);
    float glint=sat(dot(reflect(d,vec3(0.,0.,1.)),sun));
    float spark=n2(p*vec2(34.,78.)+sec*.21);
    water+=atSun*(.068+spark*.62)*pow(glint,143.);
    float foam=exp(-abs(shore)*292.);
    float shoal=fb(q*vec2(.49,.21));
    water+=vec3(.007,.072,.064)*depth*shoal*shoal+.008*spark;
    water+=vec3(.154,.175,.169)*foam*(.15+.84*spark);
    water+=atSun*.21*pow(spark,16.)*sat(1.-t*.023);
    // Local street grids rotate at the urban fringe. Broader access roads
    // curve around the shoreline and feed a causeway across the port.
    vec2 sector=floor(q*.57);
    float theta=(hsh(sector)-.5)*.9;
    vec2 street=mat2(cos(theta),sin(theta),-sin(theta),cos(theta))*q;
    vec2 block=street*vec2(4.4,6.7);
    vec2 lane=abs(fract(block)-.5);
    float road=smoothstep(.452,.496,max(lane.x,lane.y));
    // Finite differences along the light vector give ridges a sunward face.
    float district=fb(q*.76+4.);
    vec2 uphill=mat2(.821,-.571,.571,.821)*sun.xy;
    float relief=fb(q*.76+4.+uphill*.13);
    float face=sat(.51+4.46*(district-relief));
    float grove=fb(q*2.3);
    float slope=smoothstep(.029,.145,abs(district-relief));
    float valley=1.-smoothstep(.17,.36,abs(district-.45));
    float city=smoothstep(.33,.644,district+.119*exp(-.115*r))*exp(-2.15*max(0.,shore))*(1.-.92*slope)*valley;
    float roof=hsh(floor(block*4.));
    float fade=1.-smoothstep(.035,.116,px);
    float arch=q.y-.085*q.x-.94*sin(q.x*.81);
    float highway=min(abs(arch),abs(length(q+vec2(4.,.6))-3.4));
    float roadWidth=.028+px*.2;
    float avenue=min(1.,exp(-highway/roadWidth)*.036/roadWidth);
    float built=mix(.098,.014+.105*roof*roof+.028*road+.087*n2(street*31.)+.013*hsh(floor(block))+.019*grove,fade);
    float canopy=.21+.69*grove+.61*face;
    vec3 forest=mix(vec3(.009,.022,.014),vec3(.052,.064,.036),face*face)*canopy;
    float crest=smoothstep(.51,.76,district)*smoothstep(.29,.86,grove);
    forest=mix(forest,vec3(.095,.089,.075)*canopy,crest);
    vec3 terrain=mix(forest,vec3(1.07,1.,.89)*built,city);
    terrain+=atSun*(.076*exp(-abs(shore)*363.)+.117*avenue);
    vec3 base=mix(water,terrain,land);
    float yaw=r<.0001?0.:atan(p.y,p.x);
    float hub=1.-smoothstep(.56,.59+px*.36,r);
    float ramp=1.-smoothstep(.049,.065+px*.31,abs(r-1.01));
    float dock=1.-smoothstep(.021,.045+px*.33,abs(r-1.18));
    float spoke=1.-smoothstep(.071,.103+px,abs(sin(yaw*4.)));
    float route=smoothstep(-.9,-.45,-q.x)*smoothstep(-8.,-6.,q.x)*avenue;
    float pier=max(max(hub,ramp),max(route,smoothstep(.02,.34,cos(yaw*9.))*dock));
    pier=max(pier,spoke*(1.-smoothstep(1.18,1.21,r)));
    float stripe=1.-smoothstep(.018,.028+px*.22,abs(r-1.04));
    vec3 concrete=vec3(.118,.122,.112)*(.42+roof)+.19*stripe;
    base=mix(base,concrete,pier);

    vec3 sunStep=vec3(sun.xy/sun.z,1.);
    vec3 a=vec3(p,0.)+wind;
    float shadow=.76*atTradeCloud(a+sunStep*4.7,false)+.89*atTradeCloud(a+sunStep*10.55,false)
                 +.51*atTradeCloud(a+sunStep*3.8,false)+.64*atTradeCloud(a+sunStep*11.4,false);
    return base*(1.-.64*sat(shadow));
}
vec3 atTrade(vec3 o, vec3 d, float sec, float mu, float limb, float t){
    vec3 wind=vec3((sec-1600.)*vec2(.012,.0069)+vec2(5.,13.),0.);
    vec3 haze=vec3(.352,.506,.499)+atSun*.16*pow(mu,7.);
    vec3 zenith=vec3(.061,.177,.237)+vec3(.054,.067,.066)*sat(1.-o.z*.05);
    vec3 bg=mix(zenith,haze,exp(-max(0.,limb)*5.));
    float radius=length(d-sun);
    bg+=atSun*(15.*(1.-smoothstep(.0063,.0084,radius))+1.57*exp(-radius*41.)+.32*pow(mu,18.));
    if(t>0.){
        vec3 sea=atHarbour(o.xy+d.xy*t,d,t,sec,wind);
        bg=mix(sea,haze,1.-exp(-mix(.0087,.0046,smoothstep(1998.,2006.,sec))*t-.000024*t*t));
    }
    float dz=abs(d.z)<1.e-5?1.e-5:d.z;
    float a=(1.35-o.z)/dz, b=(14.3-o.z)/dz;
    float beg=max(0.,min(a,b)),end=min(108.,max(a,b));
    if(end<=beg)return bg;
    float q=clamp(skyQuality,.45,1.54);
    float dt=clamp((end-beg)/(49.*q),.039,.401/q);
    float phase=.81+.32*pow(mu,4.)+1.15*pow(mu,24.);
    float rand=fract(52.982*fract(dot(gl_FragCoord.xy+jit,vec2(.06711056,.00583715))));
    float s=beg,trans=1.;
    vec3 sum=vec3(0.);
    for(int i=0;i<112;i++){
        if(s>=end||trans<.009)break;
        float stepD=min(dt*(1.+.036*(s-beg)),end-s);
        float dist=s+(.16+.68*rand)*stepD;
        vec3 pos=o+d*dist;
        float gap=smoothstep(.59,1.71,length(pos.xy));
        vec3 p=pos+wind;
        // Split long intervals before integrating extinction. Sample shading
        // once at the optical centre, biased to the denser half.
        float side=min(.24*stepD,.19);
        float denA=atTradeCloud(p-side*d,true);
        float denB=atTradeCloud(p+side*d,true);
        float den=.5*(denA+denB)*gap;
        p+=d*side*((denB-denA)/(denA+denB+.001));
        if(den>.001){
            float shade=.36*atTradeCloud(p+sun*.106,false)+
                        .58*atTradeCloud(p+sun*.29,false)+
                        .87*atTradeCloud(p+sun*.83,false)+
                       .75*atTradeCloud(p+sun*1.64,false);
            float vis=exp(-3.31*shade);
            float top=smoothstep(-1.7,1.8,p.z-mix(4.8,10.55,smoothstep(7.24,8.1,p.z)));
            vec3 fill=vec3(.064,.114,.133)*(.67+top*.98)*(1.-.26*den);
            vec3 direct=vec3(.84,.808,.708)*phase*(.068+1.06*vis)*(.67+.43*top);
            vec3 sc=fill+direct;
            sc+=vec3(.38,.348,.297)*vis*pow(mu,11.)*sq(1.-den);
            sc=mix(sc,haze,1.-exp(-.014*dist-.000165*dist*dist));
            float alpha=1.-exp(-den*stepD*3.7);
            sum+=trans*alpha*sc;
            trans*=1.-alpha;
        }
        s+=stepD;
    }
    return sum+trans*bg;
}


vec3 atmosphere(vec3 rayDir,vec3 cameraXYZ,float altitudeKm,float seconds){
    vec3 d=normalize(rayDir);
    vec3 origin=cameraXYZ*.001+vec3(0.,0.,altitudeKm);
    origin.z=max(.05,origin.z);
    vec3 ro=origin+vec3(0.,0.,atRadius);
    vec3 up=normalize(ro);
    float h=length(ro)-atRadius;
    float cosV=dot(up,d);
    float mu=sat(dot(d,sun));
    float t=atSurface(ro,d,0.);
    float limb=cosV+sqrt(max(0.,h*(2.*atRadius+h)))/(atRadius+h);
    float trade=smoothstep(1492.,1520.,seconds)*(1.-smoothstep(1657.,1667.,seconds));
    trade=max(trade,smoothstep(2006.,2008.46,seconds)*(1.-smoothstep(2010.04,2010.68,seconds)));
    trade*=smoothstep(.72,2.8,h)*(1.-smoothstep(23.,39.,h));
    vec3 humid=vec3(0.);
    if(trade>.0){
        humid=atTrade(origin,d,seconds,mu,limb,t);
        if(trade>=1.)return humid;
    }
    float air=exp(-max(0.,h-2.)*.079);
    float horizon=exp(-max(0.,limb)*5.6);
    vec3 sky=mix(vec3(.055,.231,.364),vec3(.638,.748,.759),horizon);
    sky+=atSun*(.106*pow(mu,5.)+.38*pow(mu,26.));
    vec3 col;
    float orbit=smoothstep(28.,64.,h);
    if(t>0. && orbit>=1.) {
        col=orbPlanet(ro,d,t,seconds);
    }else if(t>0.){
        vec3 pt=ro+t*d;
        float incline=sat(-dot(normalize(pt),d));
        col=atSea(pt,d,h,seconds);
        float frequency=smoothstep(12.,45.,h)+smoothstep(39.,94.,t);
        if(frequency>0.){
            float tc=atSurface(ro,d,3.7);
            vec2 plane=ro.xy+d.xy*max(0.,tc)+seconds*vec2(.016,.0069);
            float mass=atWeather(plane);
            float shade=atWeather(plane+sun.xy*6.);
            float exposure=clamp(.79+.4*(mass-shade)+.31*(fb(plane*1.5)-.5),.3,1.);
            col*=1.-shade*.5;
            col=mix(col,vec3(.90,.94,.973)*exposure,mass*sat(frequency));
        }
        float haze=1.-exp(-.15/max(incline,.023));
        vec3 airlight=mix(vec3(.107,.303,.617),vec3(.51,.682,.752),air);
        col=mix(col,airlight,haze*.90);
        col+=vec3(.26,.49,.73)*exp(-incline*21.);
        col+=atSun*pow(mu,23.)*haze*.25;
        if(orbit>0.)col=mix(col,orbPlanet(ro,d,t,seconds),orbit);
    }else{
        float gap=cosV<0.?max(0.,length(cross(ro,d))-atRadius):h;
        if(orbit>=1.)col=orbSpace(d,gap,limb,mu);
        else{
            col=sky*air;
            if(h>9.)col+=atStars(d)*smoothstep(9.,48.,h);
            float edge=exp(-max(0.,limb)*7.);
            col+=(1.-air)*(vec3(.082,.357,.82)*exp(-.042*gap)+
                vec3(.27,.43,.43)*exp(-.157*gap))*edge;
            if(orbit>0.)col=mix(col,orbSpace(d,gap,limb,mu),orbit);
        }
        float radius=length(d-sun);
        col+=atSun*(13.*(1.-smoothstep(.0063,.0084,radius))+
             1.74*exp(-radius*47.)+.12*exp(-radius*6.3));
    }
    float nearClouds=1.-smoothstep(17.,42.,h);
    if(nearClouds>.001)col=mix(col,atMarch(origin,d,col,seconds,mu),nearClouds);
    float lift=smoothstep(1166.,1168.1,seconds)*(1.-smoothstep(1171.,1173.,seconds))*(1.-smoothstep(1.5,3.,h));
    if(lift>0.&&d.z>.10){
        vec2 puff=origin.xy+d.xy*((3.65-origin.z)/d.z)+vec2(.16,-.14);
        float cloud=smoothstep(.49,.68,fb(puff*1.95)+.12*(fb(puff*13.)-.5));
        float sunlit=sat(.53+3.1*(fb(puff*1.95)-fb(puff*1.95+sun.xy*.21)));
        col=mix(col,vec3(.58,.657,.67)*(.63+sunlit*.81),cloud*lift*.87*smoothstep(.1,.36,d.z));
    }
    return mix(max(col,vec3(0.)),humid,trade);
}

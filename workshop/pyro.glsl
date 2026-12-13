// Each event is reconstructed from its age and local world coordinates.
// Radius and advection also drive the camera's refraction pass.
float pyRadius(float a){
    return 2.+23.*(1.-exp(-a*2.7))+a*3.;
}
vec3 pyDrift(float a){
    return vec3(2.*a,.3*a,2.9*a+.22*a*a);
}

// The central coupling separates at 33:56.68 in the descending shot.
// Its brief flare clears before the camera crosses to the opposite side.
bool pyCoupling(vec2 pos){
    return abs(pos.x-1.)<.03 && abs(pos.y+3.)<.03;
}
bool pyRim(vec2 pos){
    return abs(pos.x+29.)<.03 && abs(pos.y-37.)<.03;
}

// A rolled outer mixing sheet, incandescent cracks around cooler billows and
// a second, slower plume. Integrate excess radiance up to the first surface.
vec4 cloudball(vec4 source,vec3 d,float depth){
    float a=source.w;
    if(a<0.||a>=11.)return vec4(0.);
    bool smallEvent=abs(source.x-85.901)<.03 && abs(source.y+69.4)<.03;
    bool car=abs(source.y+57.)<22.&&time>1677.&&time<1688.;
    bool satellite=abs(source.x-100.201)<.03 && abs(source.y+63.5)<.03;
    bool atPort=source.y< -422. && abs(source.x)<18.;
    bool flyby=abs(source.x-75.36)<.2 && abs(source.y+203.2)<.2;
    float R=pyRadius(a)*(atPort?.25:1.);
    if(smallEvent)R=2.07+1.98*smoothstep(.0,.34,a)+1.8*smoothstep(.32,.98,a);
    if(satellite) R*=.78;
    if(flyby)R*=.39;
    if(pyCoupling(source.xy))R*=.51;
    if(pyRim(source.xy))R*=.82;
    float age=smoothstep(.14,2.25,a);
    vec3 drift=pyDrift(a);
    if(car)drift=vec3(1.,-1.2,-.7)*a;
    if(smallEvent)drift+=vec3(-.59,-1.23,4.1)*smoothstep(.29,1.37,a);
    if(flyby)drift=vec3(7.1,1.2,1.1)*a;
    vec3 o=(eye-source.xyz-drift)/R;
    float mid=-dot(o,d);
    vec3 closest=o+d*mid;
    float chord=2.94-dot(closest,closest);
    if(chord<=0.)return vec4(0.);
    float halfD=sqrt(chord);
    float first=max(.0,mid-halfD);
    float last=min(depth/R,mid+halfD);
    if(last<=first)return vec4(0.);
    float steps=floor(mix(car?56.:39.,69.,sat(skyQuality-1.)*1.52)+.5);
    float gap=(last-first)/steps;
    float rand=hsh(gl_FragCoord.xy+jit);
    float t=first+gap*(.5+(car?.35:.66)*(rand-.5));
    float transmit=1.;
    vec3 light=vec3(0.);
    float fade=smallEvent?1.-smoothstep(.81,1.54,a):smoothstep(0.,2.8,11.-a);
    if(flyby)fade*=.27*(1.-smoothstep(.15,1.71,a));
    float kick=exp(-a*13.0)*(car?.32:1.);
    float cooling=car?.18*age+.057*a:.51*age+.11*a;
    if(car&&source.z< -9.)cooling+=.1;
    if(flyby)cooling+=.1+.16*smoothstep(.06,.93,a);
    if(atPort)cooling+=.05+.055*age;
    float fire=exp(-a*.28);
    vec3 seed=source.xyz*vec3(.31,.29,.0)+vec3(33.,51.,57.);
    vec3 wind=vec3(-.13,.06,car?.25:.72)*a;
    mat3 turn=mat3(.00,.80,.60,-.80,.36,-.48,-.60,-.48,.64);
    float spread=car?.89:.86;
    for(int j=0;j<69;j++,t+=gap){
        if(t>last||transmit<.003)break;
        vec3 p=o+d*t;
        vec3 lobe=p;
        lobe.z*=mix(1.09,.79,age);
        lobe.y*=.95;
        lobe.x+=.14*lobe.z;
        float r=length(lobe);
        vec3 n=lobe/max(r,.01);
        // Low frequency Kelvin rolls keep their phase as the pressure front
        // grows. The detached tips continue to move through the slower soot.
        vec3 v=lobe*2.64+seed-wind*.72;
        vec3 curl=vec3(n3(v+11.),n3(v-37.),n3(v+59.))-.5;
        v+=curl*.93;
        float puff=n3(v);
        vec3 u=turn*v*2.13-wind*.66;
        float roll=n3(u);
        u=turn*(u+curl*.5)*2.14-wind*.48;
        float eddy=n3(u);
        float shape=spread-r+(puff-.5)*1.13+(roll-.5)*.51+(eddy-.5)*.31;
        float streak=n3(n*4.44+seed*.71-wind*.13);
        shape+=.59*smoothstep(.67,.975,streak)*smoothstep(.46,.97,r);
        if(shape<-.185)continue;
        u=turn*u*2.13+lobe*8.;
        float grains=n3(u);
        float fine=n3(u*2.19+11.);
        float micro=n3(u*4.1-8.);
        float detail=(grains-.5)*.177+(fine-.5)*.094+(micro-.5)*.067;
        shape+=detail;
        float density=smoothstep(-.031,.162,shape)*fade;
        if(density<.001)continue;
        // Restrict the high energy edge to the folds where hot and cold
        // material mix. A cool, optically thick foreground hides inner light.
        float soot=n3(v+curl*.81+4.3);
        float ribbon=.26*roll+.33*eddy+.28*grains+.13*fine;
        float edge=1.-smoothstep(.009,.081,abs(ribbon+.13*(soot-.5)+.052*(micro-.5)-.495));
        float flux=.389+1.15*(soot-.5)+.55*(roll-.5)+.62*(eddy-.5)+1.85*detail
                    +.49*edge-.04*p.z+.10*min(.81,shape)-cooling;
        float heat=smoothstep(.28,1.03,flux);
        float selfShade=puff-n3(v+sun*.38);
        float direct=sat(.26+dot(n,sun)*.36+1.54*selfShade-.39*shape);
        vec3 smoke=mix(vec3(.005,.006,.008),vec3(.126,.151,.169),direct*direct);
        smoke+=(car?vec3(.175,.053,.025):vec3(.154,.037,.012))*fire*sat(flux+.1);
        if(atPort)smoke+=vec3(.028,.027,.022)+vec3(.28,.256,.195)*direct*direct;
        vec3 hot=vec3(1.42,.167,.026)*heat*heat+
                 vec3(3.82,1.65,.665)*pow(heat,6.)+
                 vec3(6.,3.8,1.86)*pow(heat,17.)*sat((flux-.88)*2.);
        vec3 rgb=smoke+hot*fire+vec3(13.,6.,2.4)*kick;
        if(car&&!smallEvent){
            float plumeGain=smoothstep(.062,.30,a)*(1.-smoothstep(1.12,1.75,a));
            float fork=sin(5.*eddy+5.*roll-3.4*soot+4.*grains+.9*micro-3.9*a);
            float crack=smoothstep(.39,.882,flux+.14*fork+.092*grains-.14*shape);
            float updraft=1.-smoothstep(.249,.437,a);
            float flashes=smoothstep(.55,.91,crack+.18*fork+.13*updraft)*sat(1.6*soot+.14*updraft);
            vec3 body=smoke*.41 + vec3(.63,.075,.008)*crack + vec3(1.8,.44,.092)*crack*crack;
            body+=vec3(4.3,2.31,1.42)*pow(flashes,3.6);
            body+=vec3(4.9,3.4,1.6)*pow(flashes,14.)*sat(2.4*(fine-.55));
            rgb=mix(rgb,body*fire*(.86+.73*updraft),plumeGain*.79);
        }
        if(smallEvent)rgb=(smoke+hot*fire+vec3(.15,.05,.007)*kick)*vec3(.40,.235,.113)*(.74+.86*smoothstep(.073,.19,a));
        if(smallEvent){
            float remain=1.-smoothstep(.36,.71,a);
            float crack=smoothstep(.52,.83,ribbon+.2*detail+.107*eddy);
            vec3 ash=smoke*.31+vec3(.017,.011,.008)+
                vec3(1.73,.281,.043)*crack*crack*(1.-smoothstep(.79,1.23,a));
            rgb=mix(ash,rgb,remain);
        }
        if(flyby)rgb=smoke+vec3(.105,.146,.16)+hot*fire*.27+vec3(.94,.31,.12)*kick;
        float opacity=1.-exp(-density*gap*(17.+4.*age+6.*heat));
        light+=transmit*opacity*rgb;
        transmit*=1.-opacity;
    }
    if(car&&!smallEvent){
        light*=vec3(.99,.82,.69)*(1.+.47*(1.-smoothstep(.21,1.33,a))-.18*smoothstep(1.02,1.46,a));
        if(source.z< -9.)light*=.37;
    }
    return vec4(light,1.-transmit);
}

// Perspective-correct glowing tails. Their ends and their depth are evaluated
// in 3D, so a cable can occlude just part of a streak in a paused frame.
vec3 pySparks(vec3 delta,float a,vec3 d,float depth,vec2 seed,int source){
    bool venting=time>1677.&&time<1682.;
    float burst=1.-exp(-a*(venting?3.07:1.64));
    if(a>3.6||length(cross(delta,d))>89.*burst+6.)return vec3(0.);
    float spark=0.;
    uvec2 mask=streakMask[tileAddress(ivec2(gl_FragCoord.xy)/16,source)];
    while((mask.x|mask.y)!=0u){
        int word=mask.x==0u?1:0;
        int j=word*32+findLSB(mask[word]);
        mask[word]&=mask[word]-1u;
        Streak path=paths[source*35+j];
        vec3 p=path.tip.xyz,axis=path.axis.xyz;
        float rate=path.tip.w,tail=path.axis.w;
        float b=dot(axis,d);
        float t=clamp(dot(p,axis-d*b)/max(.001,1.-b*b),0.,tail);
        vec3 at=p-t*axis;
        float k=dot(at,d);
        if(k<0.||k>depth)continue;
        float width=.033+.088*rate+.00048*k;
        if(venting)width*=.51+.51*smoothstep(.021,.176,a)*(1.-smoothstep(.53,1.45,a));
        vec3 diff=(at-k*d)/width;
        float len=dot(diff,diff);
        if(len<32.){
            float breakup=n2(vec2(3.9*t+13.*rate,j+12.));
            float ember=.23+1.08*smoothstep(.33,.78,breakup);
            if(venting){
                // An unobstructed streak has a continuous cooling gradient.
                float front=t/max(.01,tail);
                float arc=n3(at*.44+seed.x*.031+vec3(0.,0.,.87*a));
                ember=(.43+.92*arc)*mix(.44,1.71,rate*rate)*(1.-.6*front);
                ember*=smoothstep(.02,.4,k);
            }
            spark+=(exp(-len)+.11*exp(-len*.13))*(1.-t/max(.01,tail))*ember;
        }
    }
    return vec3(8.,3.4,.84)*spark*exp(-a*1.19)*smoothstep(0.,.083,a);
}
vec3 lightball(vec3 c,vec4 e,vec3 d,float depth,int source){
    if(e.w<=.0||e.w>=11.)return c;
    bool afterburn=abs(e.x-121.201)<.05 && abs(e.y+74.5)<.05;
    float amplitude=afterburn?smoothstep(.0,.22,e.w):1.;
    if(pyCoupling(e.xy))amplitude=1.-smoothstep(.29,1.17,e.w);
    if(pyRim(e.xy))amplitude=1.-smoothstep(1.1,2.65,e.w);
    if(amplitude<.001)return c;
    vec4 b=cloudball(e,d,depth)*amplitude;
    vec3 relative=e.xyz-eye;
    float r=length(cross(relative,d));
    float z=dot(relative,d);
    bool passing=abs(e.x-75.36)<.2 && abs(e.y+203.2)<.2;
    if(z>0.&&z<depth){
        bool wallHit=abs(e.x-85.901)<.03 && abs(e.y+69.4)<.03;
        // Integrate a short, finite path of luminous haze. A hard z cutoff
        // draws sharp shapes on close objects and when looking away from a flash.
        float haze=smoothstep(0.,5.,z)*smoothstep(.0,6.6,depth-z);
        if(e.y<-422.&&abs(e.x)<18.)haze*=.28*smoothstep(.34,.94,z/max(length(relative),.01))*exp(-.072*r);
        if(afterburn)haze*=.22*smoothstep(.42,.92,z/max(length(relative),.01))*exp(-.07*r);
        c+=haze*amplitude*vec3(2.53,.84,.26)*exp(-r*(wallHit?.71:.058)-4.25*e.w)*(wallHit?.06:(passing?.18:(time>1677.&&time<1682. ? .29 : 1.)));
    }
    c=c*(1.-b.a)+b.rgb;
    float rimLife=abs(e.x-85.901)<.03 ? 1.-smoothstep(.33,.63,e.w):1.;
    if(!passing&&rimLife>0.)c+=amplitude*rimLife*pySparks(relative,e.w,d,depth,e.xy,source)*(1.-.71*b.a);
    return c;
}

// Burning strips leave curved, expanding filaments of soot. Find the
// closest point on the path to this view ray, then sample a short cross-
// section of turbulent smoke. All distances and sample coordinates are in
// metres. The first opaque surface clips the trail even in an orbit shot.
vec3 pyTrails(vec3 bg,vec3 d,float depth){
    float a=time-1677.708333;
    bool orbit=a>.02&&a<4.1;
    bool falling=time>2008.0&&time<2014.;
    if(!orbit&&!falling)return bg;
    vec3 center=(orbit?vec3(99.4,-62.8,12.):vec3(60.,-200.,78.))-eye;
    float forwardZ=dot(center,d);
    float extent=orbit?188.:383.;
    if(forwardZ+extent<0.||forwardZ-extent>depth||length(center-forwardZ*d)>extent)return bg;
    vec3 light=vec3(0.);
    float total=0.;

    float coverage=0.;
    uint plumeMask=streakMask[tileAddress(ivec2(gl_FragCoord.xy)/16,4)].x;
    while(plumeMask!=0u){
        int j=findLSB(plumeMask);
        plumeMask&=plumeMask-1u;
        float k=float(j);
        vec4 tipInfo=plumes[j*3],tangent=plumes[j*3+1],curve=plumes[j*3+2];
        vec3 head=tipInfo.xyz,axis=tangent.xyz;
        float radius=tipInfo.w,span=tangent.w;
        float factor=curve.x,flame=curve.y,sway=curve.z;
        float b=dot(axis,d);
        float s=clamp(dot(head,d*b-axis)/max(.00001,1.-b*b),0.,span);
        vec3 at=head+axis*s;
        float along=dot(at,d);
        float dist=s/span;
        float width=radius*(.65+2.8*sqrt(dist));
        vec3 delta=d*along-at;
        float r2=dot(delta,delta);
        if(r2>width*width*4.25||along< -width*4.||along>depth+width*4.)continue;
        // The broad phase clips most rays before evaluating smoke density.
        // Traverse the taper in 3D and modulate buoyant vortices independent of
        // the fragment motion. At grazing angles extend the sample interval.
        float radial=max(.05,1.-b*b);
        float stepLength=width*.58*inversesqrt(radial);
        float rayZ=max(.0,along-stepLength*2.5);
        float through=1.;
        vec3 plume=vec3(.0);
        for(int i=0;i<6;i++,rayZ+=stepLength){
            if(rayZ>depth||through<.024)break;
            vec3 path=d*rayZ-head;
            float t=clamp(dot(path,axis),.0,span);
            float f=t/span;
            float radiusT=radius*(.55+2.8*sqrt(f));
            vec3 V=(path-axis*t)/radiusT;
            // Wake parcels left behind by the tip twist and disperse.
            vec3 wind=vec3(1.,-.44,.67);
            vec3 bend=wind-axis*dot(wind,axis);
            V+=bend*f*(sin(k*4.2+f*8.+time*.76)+.35*sin(k+f*16.-time*1.17));
            vec3 q=(eye+d*rayZ)*.86+vec3(k*49.,11.,-1.13*time);
            vec3 curl=vec3(n3(q*.38),n3(q*.41+51.),n3(q*.39-23.))-.5;
            V+=curl*(.7+.68*f);
            float r=length(V);
            if(r>1.51)continue;
            q+=curl*1.7;
            float macro=n3(q*.83);
            float noise=.52*macro+.31*n3(q*2.38+macro*.78)+.17*n3(q*6.9);
            float shape=.8+1.27*(noise-.5)-r;
            float attenuation=1.-smoothstep(.42,1.,f);
            if(orbit)attenuation*=1.-.8*smoothstep(.23,.94,f);
            float opacity=smoothstep(-.19,.4,shape)*attenuation;
            if(opacity<.001)continue;
            float selfShade=macro-n3(q*.83+sun*.66);
            float direct=sat(.3+1.13*selfShade+.37*r-.37*shape+.3*dot(V,sun));
            vec3 ash=mix(vec3(.003,.005,.008),vec3(.28,.355,.44),direct*direct*direct);
            float tip=exp(-t*(orbit?.108:.19)/radius);
            float glow=tip*flame*(.18+noise*1.8);
            // Small incandescent flecks peel away from selected bright tips.
            // Stretch their noise along the tangent to retain the streak shape.
            float coal=n3((V*7.+axis*t*1.2)+41.*k+time*3.);
            float fleck=smoothstep(.68,.83,coal)*smoothstep(.28,.68,noise);
            float fringe=exp(-t*(orbit?.035:.11)/radius)*(.18+.91*sway);
            glow+=fleck*fringe*1.85;
            vec3 fire=vec3(2.9,.45,.065)*glow*glow+vec3(3.3,1.37,.46)*pow(glow,4.);
            if(orbit){
                float band=.22+.82*smoothstep(.19,.68,noise+.24*(coal-.5));
                float warmth=band*exp(-f*1.98)*exp(-max(.0,a-.42)*2.4);
                fire+=vec3(4.7,1.65,.49)*pow(warmth,2.45)*smoothstep(.21,.83,flame);
                ash+=vec3(.19,.209,.216)*direct*(.47+.66*macro);
            }
            vec3 c=ash+fire;
            if(orbit)c+=vec3(.22,.064,.021)*sat(1.-a*.46)*f*f;
            float extinction=1.-exp(-opacity*stepLength*1.84/radiusT);
            plume+=c*through*extinction;
            through*=1.-extinction;
        }
        // A continuous weight prevents popping where two hot trails cross.
        float cover=(1.-through)*factor;
        float weight=1./(.032+sq(along*.017));
        total+=cover*weight;
        light+=plume*factor*weight;
        coverage=1.-(1.-coverage)*(1.-cover*.91);
    }
    return mix(bg,light/max(.00001,total),coverage);
}

// An independent pair of venting plumes on the broken pressure deck.
// The upper and lower fronts overtake the vessel at different times. Scaled
// local coordinates keep the shape fixed when the camera leaves the cut.
vec3 pyVenting(vec3 base,vec3 rayD,float depth,float frame){
    if(frame< -2.52||frame>11.)return base;
    float u=max(0.,frame+2.47);
    float phase=max(0.,frame+1.66);
    float grow=1.-exp(-phase*.362);
    float clear=1.-smoothstep(3.7,11.,frame);
    float crown=smoothstep(-2.49,-1.7,frame)*(1.-smoothstep(2.5,8.,frame));
    float onset=smoothstep(-1.65,-.94,frame)*clear;
    vec3 center=vec3(93.4,-55.5,16.8);
    vec3 ro=eye-center;
    float front=-dot(ro,rayD);
    float chord=51.*51.-dot(ro+rayD*front,ro+rayD*front);
    if(chord<=0.)return base;
    float t0=max(0.,front-sqrt(chord)),t1=min(depth,front+sqrt(chord));
    if(t1<=t0)return base;
    vec3 x=vec3(.80,.60,.0);
    vec3 y=vec3(-.60,.80,.0);
    mat3 basis=transpose(mat3(x,y,vec3(0.,0.,1.)));
    vec3 o=basis*ro, d=basis*rayD;
    vec3 scale=vec3(7.+22.*grow,4.+10.*grow,5.+15.*grow);
    vec3 cen=vec3(1.-.23*phase,-1.-4.9*grow,-5.1-11.*grow);
    vec3 arch=vec3(7.4+.86*u,4.+.51*u,2.7+.53*u);
    vec3 vent=vec3(-1.,.2,8.2+.43*u);
    vec3 heat=vec3(0.);
    float tr=1.;
    float stepSize=(t1-t0)/floor(53.+25.*sat(skyQuality-1.));
    float hash=hsh(gl_FragCoord.xy+jit);
    float t=t0+stepSize*(.18+.64*hash);
    for(int j=0;j<78;j++,t+=stepSize){
        if(t>t1||tr<.005)break;
        vec3 pt=o+d*t;
        bool top=pt.z>4.;
        float fade=top?crown:onset;
        if(fade<.001)continue;
        vec3 l=top?(pt-vent)/arch:(pt-cen)/scale;
        float r2=dot(l,l);
        if(r2>2.61)continue;
        // A connected three-lobed front, large peripheral curls and dark
        // eddy cores. Fine detail travels along the contact sheet.
        float side=smoothstep(.19,.64,abs(l.x));
        vec3 v=vec3(l.x-(.50+.086*smoothstep(.01,1.3,frame))*side*sign(l.x),l.y,l.z+.11*side);
        float split=1.-smoothstep(-1.5,5.2,frame);
        float lean=l.x+.17*l.z;
        v.z+=split*(.19*lean+.12*sin(5.8*l.x+1.7*l.y+.19*u));
        v.x+=split*(.14*l.z+.076*sin(7.1*l.y+.42*l.z+u*.25));
        float edge=length(v*vec3(1.62-.14*lean,1.,.97+.17*lean)+vec3(.0,.10,-.05));
        float seam=smoothstep(.11,.53,abs(l.x));
        edge+=.14*(1.-seam)*smoothstep(.19,.49,abs(l.z));
        vec3 s=l*vec3(4.9,2.95,2.8)+vec3(13.,77.,41.);
        s.z+=(top?-.097:.073)*u;
        vec3 warp=vec3(n3(s),n3(s-19.),n3(s+31.))-.5;
        s+=warp*1.22;
        edge+=split*(.64*warp.x+.31*warp.y);
        if(!top){
            float merge=1.-smoothstep(.0,2.6,frame);
            edge-=merge*.47*exp(-sq(l.x*2.81)-sq((l.z+.13)*2.5));
            edge+=merge*.21*l.x;
        }
        vec3 swirl=cross(normalize(v+vec3(1.e-4)),vec3(.17,.61,.66));
        s+=swirl*min(.56,u*.073);
        float low=n3(s);
        vec3 b=s*2.17+.79*warp;
        float mid=n3(b);
        float high=n3(b*2.5-l*3.7+swirl);
        float q=.73-edge*.69-.18*sqrt(r2)+.92*(low-.5)+.45*(mid-.5)+.23*(high-.5);
        if(q<-.18)continue;
        float grain=n3(b*5.02+warp*2.1);
        float fines=n3(b*9.12+vec3(2.,.0,.07*u));
        float mixField=.37*mid+.34*high+.19*grain+.10*fines;
        q+=.13*(grain-.5)+.081*(fines-.5);
        float density=smoothstep(-.1,.17,q);
        float cusp=exp(-sq((mixField-.49)*14.));
        float rim=exp(-sq((edge-.83+.25*(mid-.5))*4.1));
        float hot=sat(.046+.29*cusp+.81*(mixField-.43)+.38*rim+.39*(.47-low)+.165*max(0.,1.-u*.193));
        float fold=smoothstep(.53,.8,low*.71+.29*mid);
        float power=smoothstep(.13,.84,hot)*(1.-.68*fold);
        power*=.97-.23*split*(.45+.55*sin(u*.41+4.0*l.z+2.23*l.x+warp.y*3.2));
        vec3 light=vec3(.154,.035,.006)+vec3(1.64,.44,.129)*power+
                  vec3(4.33,2.5,1.12)*pow(power,3.1)+vec3(4.45,3.2,1.5)*pow(power,12.);
        if(top)light*=vec3(.53,.22,.066);
        else light*=vec3(1.48,1.21,1.19)*(1.34-.46*smoothstep(.7,2.8,frame));
        float extinction=1.-exp(-stepSize*density*(top?.55:.455));
        heat+=tr*extinction*light*fade;
        tr*=1.-extinction*fade;
    }
    return base*tr+heat;
}


// Light scattered in the taking lens from two separate sources on the carriage.
// The flare follows the projected point, attenuated behind opaque geometry.
vec3 transient(vec3 c, vec3 d, float depth){
    float frame=(time-1677.)*24.-17.;
    // The rising flare in the deep field traverses the space between two rails.
    if(frame>-9.&&frame<0.){
        vec3 core=vec3(46.22,-99.43,10.54+9.5*(frame+5.));
        vec3 v=core-eye;
        float z=dot(d,v);
        float age=smoothstep(-9.,-5.7,frame)*(1.-smoothstep(-4.65,-.21,frame));
        if(z>0.&&z<depth+.35){
            vec3 a=d-normalize(v);
            float dy=dot(a,normalize(rdy));
            float radius=length(a);
            float line=abs(d.x*v.y-d.y*v.x);
            float tail=exp(-abs(line)*3.-.063*abs(z*d.z-v.z));
            float glare=exp(-radius*21.)*.28+.37*exp(-abs(dy)*369.-radius*4.7);
            c+=age*vec3(1.,.39,.115)*(glare+6.*exp(-radius*480.)+.82*tail);
        }
    }
    c=pyVenting(c,d,depth,frame);
    c=pyTrails(c,d,depth);
    if(frame< -15.45||frame>82.)return c;
    bool wall=frame< -5.;
    vec3 at=vec3(89.201,-51.5,19.)+(wall?vec3(-3.3,-17.9,.25):vec3(6.,-9.,-4.7));
    vec3 rel=at-eye;
    float L=length(rel);
    float axis=dot(d,rel);
    if(axis<.0||L>430.)return c;
    // Stop down near the luminous plume as the film stock reaches the shoulder.
    float response=smoothstep(3.6,6.2,frame)*(1.-smoothstep(52.,65.,frame));
    float proximity=1.-smoothstep(62.,103.,L);
    c*=mix(vec3(1.),vec3(.79,.66,.58),response*proximity);
    if(wall)c*=mix(vec3(1.),vec3(.74,.57,.36),smoothstep(-10.,-7.0,frame)*proximity);
    vec3 rayN=rel/max(L,.01);
    float radius=length(rayN-d);
    float v=dot(d-rayN,normalize(rdy));
    float screenMask=.073+.927*smoothstep(.82,1.03,depth/max(1.,axis));
    // Light scattered from the fast lower vent into the crossing stays.
    if(!wall){
        float bloom=smoothstep(-2.1,-.63,frame)*(1.-smoothstep(.18,3.9,frame));
        float height=dot(d-rayN,normalize(rdy));
        float veil=exp(-radius*4.9)*(.58+.42*exp(-abs(height)*25.));
        c+=vec3(1.01,.384,.112)*bloom*veil*smoothstep(.38,.87,depth/max(1.,axis));
        // Light escapes from the lower bay between the two optical hot spots.
        // It diffracts across foreground cables only during the brief peak.
        vec3 inner=normalize(rel+vec3(2.,-3.71,-9.4));
        float angleToVent=length(inner-d);
        float upper=dot(d-inner,normalize(rdy));
        float spike=exp(-sq((frame-.05)*.96))*(1.-smoothstep(107.,165.,L));
        float flare=exp(-sq(angleToVent*5.91))+.15*exp(-abs(upper)*79.-angleToVent*4.);
        float lower=1.-smoothstep(.041,.166,upper);
        c+=vec3(3.18,1.39,.49)*flare*spike*lower*smoothstep(.25,.82,depth/max(1.,axis));
    }
    float power=wall?smoothstep(-15.42,-15.,frame)*(1.-smoothstep(-11.,-7.,frame)):
        (smoothstep(-1.42,.05,frame)*exp(-.175*max(0.,frame))+.06*exp(-sq((frame-43.)*.12)));
    float glare=exp(-radius*6.5)+.083*exp(-abs(v)*119.-radius*1.6);
    float glint=exp(-radius*14.3);
    float exposure=power*screenMask/(1.+.000036*L*L);
    exposure*=wall?.124:mix(.76,.24,smoothstep(2.93,5.45,frame));
    c+=vec3(1.36,.369,.071)*exposure*(.357*glare+1.02*glint);
    if(!wall && frame<5.){
        vec3 focusDir=normalize(rel+vec3(4.,-5.,-4.9));
        float r2=length(d-focusDir);
        float spark=exp(-r2*r2*246.)+.14*exp(-abs(dot(d-focusDir,normalize(rdy)))*231.-r2*5.);
        c+=vec3(2.74,1.12,.39)*spark*exposure*exp(-max(.0,frame)*.66);
    }
    return c;
}

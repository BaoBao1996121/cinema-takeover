// Integrate the spreading vapour column in car space. All distances
// are local metres and all tests are against the first opaque surface.
uniform float stage,boost,trail,friction,glare,sourceFrame,hasFriends;
uniform vec3 sun,companionA,companionB;
const vec2 portCentre=vec2(17.369,12.27);
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float fetchN(vec3 p){return texture(vol,p/128.).r;}
vec2 rangeCone(vec3 p,vec3 ray,float depth,float start,float end,float radius,float slope){
    float w=abs(ray.z)<1.e-7?1.e-7:ray.z;
    vec2 t=(-vec2(start,end)-p.z)/w;
    float lo=max(0.,min(t.x,t.y)),hi=min(depth,max(t.x,t.y));
    if(lo>=hi)return vec2(1.,0.);
    float k=-ray.z*slope;
    float h=radius-p.z*slope;
    float a=dot(ray.xy,ray.xy)-k*k;
    float b=dot(ray.xy,p.xy)-h*k;
    float c=dot(p.xy,p.xy)-h*h;
    float disc=b*b-a*c;
    if(disc<0.)return vec2(1.,0.);
    if(abs(a)<.0000004){
        if(abs(b)<.0000001)return c>=0.?vec2(1.,0.):vec2(lo,hi);
        if(b<0.)lo=max(lo,-.5*c/b);else hi=min(hi,-.5*c/b);
    }else{
        float q=sqrt(max(.0,disc));
        if(a>0.){
            lo=max(lo,(-b-q)/a);
            hi=min(hi,(-b+q)/a);
        }else if(k>0.)lo=max(lo,(-b-q)/a);
        else hi=min(hi,(-b+q)/a);
    }
    return vec2(lo,hi);
}
float coreDistance(vec3 p,vec3 ray,float depth,float low,float height){
    float t=clamp(-dot(p.xy,ray.xy)/max(.000001,dot(ray.xy,ray.xy)),0.,depth);
    if(abs(ray.z)>.00001){
        float h=clamp(-p.z-t*ray.z,low,height);
        t=clamp((-h-p.z)/ray.z,0.,depth);
    }
    vec3 v=p+ray*t;
    v.z+=clamp(-v.z,low,height);
    return length(v);
}
vec3 twinGlow(vec3 v,vec3 ray,float firstHit,float salt,float dither,inout float distortion){
    float extent=mix(2.036,8.986,boost);
    if(stage==8.)extent=5.84;
    if(stage==10.)extent=4.208;
    if(stage==28.)extent=mix(5.65,24.328-9.814*smoothstep(29135.,29155.,sourceFrame),boost);
    float len=mix(extent*.462,extent,fire);
    vec2 q=rangeCone(v,ray,firstHit,.0,len*1.24,2.281,.149);
    float foot=coreDistance(v,ray,firstHit,.0,1.46);
    float running=coreDistance(v,ray,firstHit,.41,len*.74);
    vec3 orange=vec3(1.,.411,.194);
    float mist=exp(-.166*foot*foot)*.361+exp(-.0322*foot*foot)*.115;
    float wrap=boost*(.214*exp(-.038*running*running)+.087*exp(-.016*running*running));
    vec3 light=orange*(mist+wrap)*.811;
    if(q.x>=q.y)return light;
    float delta=(q.y-q.x)/12.;
    vec3 X=v+ray*(q.x+delta*dither);
    vec3 emit=vec3(.0);
    float tau=.0;
    float strand=.0;
    float dark=.0;
    for(int j=0;j<12;j++){
        float h=-X.z;
        vec3 p=vec3(X.xy*2.746,h*1.033-clock*36.+salt);
        float n=.69*fetchN(p)+.31*fetchN(p*2.13+16.12);
        float h0=h/len;
        float noise=(n-.5)*(1.+.011*h);
        float eddy=fetchN(vec3(X.xy*.865,h*.62-clock*17.+salt));
        float stream=fetchN(vec3(X.xy*5.02,h*.246-clock*6.83));
        float fine=fetchN(vec3(X.xy*8.13,h*3.21-clock*43.272+salt));
        float swirl=(fetchN(p.yzx*.34)-.5)*smoothstep(.4,2.1,h);
        float fragment=(eddy-.5)*.76+(stream-.5)*.46+(fine-.5)*.216;
        float x=abs(X.x+swirl*.527)-1.03;
        vec2 offset=vec2(x,X.y);
        float width=.649+.557*noise+.069*boost*h+.083*cos(h*5.4+noise*3.)+.245*fragment;
        h0*=.973-.348*fragment;
        float rr=dot(offset,offset)/sq(max(.12,width));
        float reduction=smoothstep(.319,.946,h0+.38*noise);
        float jet=exp(-rr*1.652)*(1.-reduction)*(.764+.341*eddy+.647*fragment);
        float halo=exp(-rr*.483)*(1.-smoothstep(.074,1.13,h0+.24*noise));
        float join=smoothstep(.3,4.2,h)*smoothstep(.02,.19,h0)*boost;
        float body=1.-smoothstep(.64,1.15,h0+.241*noise);
        float radius=1.16+.073*h;
        float edge=exp(-dot(X.xy,X.xy)/(radius*radius));
        float shear=.5+1.6*noise;
        float merge=join*edge*body*(.381+shear*.452+.622*fragment);
        float pockets=1.-.537*smoothstep(.445,.799,stream*.501+eddy*.499);
        if(stage==28.){
            // The two very narrow incandescent columns only join well
            // downstream of the ceramic mouths. At full power they
            // are visible even through the second layer of steam.
            vec2 strandOffset=vec2(abs(X.x+swirl*.124)-1.05,X.y-.054*noise);
            float beamRadius=.514+.00534*h+.201*noise+.168*fragment;
            float beam=dot(strandOffset,strandOffset)/sq(max(.24,beamRadius));
            float attenuation=1.-smoothstep(.197,1.038,h0+.13*fragment);
            float rapid=smoothstep(.0,.77,boost);
            jet=mix(jet,exp(-beam*1.09)*attenuation*(.88+.31*stream+.25*noise),rapid);
            halo=mix(halo,exp(-beam*.418)*(1.-smoothstep(.17,1.116,h0+.17*noise)),rapid);
            merge*=mix(.394,.034,rapid);
        }
        if(stage==12.){
            float spiral=fetchN(vec3(X.xy*1.641,p.z*.316+11.4));
            vec2 warp=X.xy+vec2(.47*(eddy-.49),.34*noise)+.161*(fine-.5);
            vec3 vcoord=vec3(warp*8.916+11.192,h*.338-clock*7.16+salt);
            float line=fetchN(vcoord)*.634+fetchN(vcoord*2.18)*.316+.146*noise;
            float crackle=smoothstep(.525,.81,line);
            float hEdge=max(.0,1.-abs(length(warp)-1.33)*1.149);
            float strata=clamp(1.+2.164*(spiral-.495)+1.647*fragment,.047,1.903);
            float pressure=.31+.69*smoothstep(.021,.478,h0);
            float rad=atan(warp.y,warp.x);
            float cone=cos(13.*rad+spiral*.91)*.087;
            float streak=smoothstep(.33,.8,.562*fetchN(vec3(warp*.78,p.z*.318))+.586*stream);
            float breakup=(.361+1.843*crackle)*(.293+1.427*streak)*strata;
            jet*=pockets*(.614+.435*breakup);
            merge*=.259+.815*pockets*breakup;
            jet*=.984+.13*crackle;
            float inc=delta*exp(-tau*.966)*(1.-smoothstep(.68,1.16,h0));
            strand+=inc*max(.0,hEdge+cone)*crackle*pressure*(1.076+.672*strata)*boost;
            jet+=.518*exp(-rr*.811)*(1.-reduction)*(1.-boost);
            dark+=inc*(.535+.465*spiral)*smoothstep(.51,.837,eddy)*pressure;
        }
        float strength=1.33*jet+.133*halo+merge*1.17;
        vec3 violet=mix(vec3(.961,.599,.613),vec3(1.,.752,.546),max(boost,max(float(stage==8.),float(stage==12.))));
        vec3 hot=mix(vec3(1.203,.984,.813),violet,smoothstep(.061,.838,h0));
        hot=mix(hot,vec3(1.033,.736,.481),join*smoothstep(.31,1.,h0));
        emit+=delta*(hot*(jet*1.468+.762*merge)+orange*(.119*halo+.095*merge))*exp(-tau*.544);
        tau+=delta*strength;
        X+=ray*delta;
    }
    distortion+=min(1.,tau*.317);
    if(stage==28.){
        float bloom=boost*exp(-.00507*sq(running))*(1.-smoothstep(221.,590.,length(v)));
        vec3 veil=vec3(1.219,.519,.354);
        light=light*vec3(.319,.297,.294)+veil*bloom*.063;
        emit*=vec3(.813,.864,.842)*(1.07-.55*smoothstep(29132.,29154.,sourceFrame));
    }
    if(stage==12.){
        light*=vec3(.812,.657,.621);
        emit*=vec3(.864,.804,.789)*(.618+.593*smoothstep(.008,1.143,tau))*(1.-.458*sat(dark));
        emit+=vec3(.525,.483,.431)*strand;
    }
    return light+emit*(1.+.076*boost);
}
vec4 steamVolume(vec3 v,vec3 ray,float firstHit,float salt,float dither,
                 out float proximity,inout float distortion){
    // Parameterise a finite frustum, then integrate the wrinkled 3D front.
    proximity=firstHit;
    float extent=mix(117.,stage==14.?2390.:704.,trail);
    float slope=mix(.136,.043,trail);
    float width=mix(1.32,1.038,trail);
    float begin=mix(1.45,6.77,boost);
    vec2 interval=rangeCone(v,ray,firstHit,.0,extent,width*2.16,slope*1.91);
    if(interval.y<=interval.x)return vec4(0.);
    float ceiling=mix(12.1,6.876,trail);
    vec2 limit=rangeCone(v,ray,firstHit,.0,extent,ceiling*1.86,0.);
    interval=vec2(max(limit.x,interval.x),min(limit.y,interval.y));
    if(interval.y<=interval.x)return vec4(0.);
    bool sooty=stage==28.;
    float delta=(interval.y-interval.x)*(1./15.);
    vec3 p=v+ray*(interval.x+delta*dither);
    vec3 fog=vec3(.0);
    float tau=.0;
    float optical=.0;
    float sumTau=.0;
    float sumS=.0;
    float heat=.0;
    float baseTime=clock*(stage==8.?16.:27.);
    float sunStrength=.662+.309*sat(dot(ray,sun));
    float seed=salt*1.769;
    for(int i=0;i<15;i++){
        float height=max(0.,-p.z);
        float radius=width+min(ceiling,1./(1./(height*slope+.0001)+mix(.134,.227,float(stage==14.))*trail));
        if(stage==14. && salt<24.)radius*=.978;
        if(stage==14. && mod(salt,32.92)>16.)radius*=.965;
        if(stage==28.)radius*=.887;
        if(stage==12.){
            float distant=smoothstep(28222.,28251.,sourceFrame);
            radius*=mix(1.184,1.156,distant);
        }
        vec3 X=vec3(p.xy,-p.z);
        vec3 J=vec3(p.xy*.179,(height*.097-baseTime*.187)+seed);
        float bend=min(1.,height*.031);
        X.xy+=vec2(fetchN(J.zxy),fetchN(J.yzx))*(radius*.409*bend)-.203*radius*bend;
        vec2 section=X.xy/radius;
        float f=length(section);
        if(stage==14.){
            float farField=smoothstep(28327.,28363.,sourceFrame);
            f=mix(f,length(p.xy)/radius,.74*farField);
        }
        float d=1.037+min(3.8,height*.021);
        if(stage==12.)d*=.807;
        if(stage==14.)d+=.0061*height;
        vec3 z=vec3(X.xy/d,(log(1.+height*.029)*22.-baseTime)*.604+salt);
        if(stage==12.){
            // Resolve folds across and along the column, then shade
            // against the light direction. The velocity falls as it widens.
            z.z=(log(1.+height*.039)*26.-clock*14.49)*1.15+salt;
            vec3 b=vec3(z.xy*.9,z.z*.712);
            float a=fetchN(b.zxy+.41)-.49;
            float c=fetchN(b.yzx+.77)-.49;
            section+=vec2(a,c)*.32;
            f=length(section);
            z.xy+=vec2(c,-a)*.226;
        }
        float mist=fetchN(z*.87);
        float turb=.371*mist+.314*fetchN(z*1.924+8.2)+.194*fetchN(z*3.986+18.6)
                  +.083*fetchN(z*8.43)+.038*fetchN(z*17.613);
        float cotton=sat((1.128-f)*1.79+(turb-.5)*4.78);
        float envelope=(1.-smoothstep(.601,1.762,f))*(1.-smoothstep(.516*extent,extent,height));
        float foundation=smoothstep(.1,begin+2.,height-1.91*boost+3.333*(turb-.5));
        if(sooty)foundation*=smoothstep(5.,23.,height+3.32*mist);
        if(stage==14.){
            // The distant exhaust is coherent at this angular size.
            float farField=smoothstep(28327.,28357.,sourceFrame);
            cotton=mix(cotton,sat((1.083-f)*2.1+(turb-.5)*2.176),.775*farField);
        }
        float blanket=foundation*envelope*cotton;
        float warm=exp(-height*.207);
        float hot=boost*warm;
        heat+=exp(-f*f)*delta/radius*warm;
        float smoke=blanket*exp(-height*mix(.0084,.00058,trail));
        sumTau+=smoke*delta/radius;
        if(smoke>.003){
            float density=smoke*mix(.297,3.443,smoothstep(.01,.78,trail))*mix(.547,1.46,turb);
            if(stage==8.)density*=.371;
            if(stage==12.)density*=1.286;
            if(stage==14.)density*=1.41;
            if(sooty)density*=.752;
            float occ=fetchN(z*.87+sun*.287)-mist;
            float lum=sat(.526+dot(section,sun.xy)*.452+1.971*(turb-.514)-1.141*occ);
            vec3 cloud=mix(vec3(.38,.442,.45),vec3(.993,.994,.961),lum);
            cloud*=.963+.043*sunStrength;
            if(stage==12.){
                float limb=smoothstep(.0,1.05,-section.x*.67+section.y*.52);
                float shade=.831+.22*lum-.162*limb+.16*(mist-.5);
                cloud=clamp((cloud-.7)*1.393+.7,.12,1.)*shade;
                cloud*=1.-smoothstep(28213.,28235.,sourceFrame)*vec3(.146,.122,.097);
            }
            if(stage==14.){
                float smoothWake=smoothstep(28327.,28364.,sourceFrame);
                float transition=smoothstep(1.684,46.3,height);
                float falloff=smoothstep(72.,553.,height);
                float edge=smoothstep(.457,1.336,f);
                vec3 soft=mix(vec3(.897,.905,.896),vec3(.796,.831,.832),falloff);
                soft+=.126*(turb-.51)+.054*(mist-.498)-.084*edge;
                cloud=mix(cloud,soft,smoothWake*.863);
                density*=1.-smoothWake*(.38*falloff+.46*edge+.18*(1.-transition));
            }
            if(sooty){
                // A blue-grey core remains visible when the column crosses
                // the light sky. Keep the low sun on the outer turbulent edge.
                float rise=smoothstep(29135.,29157.,sourceFrame);
                vec3 grey=vec3(.566,.632,.663)+.201*(turb-.5)+.099*(mist-.5);
                cloud=mix(cloud,vec3(.718,.763,.761),.493);
                cloud=mix(cloud,grey,.837*rise*smoothstep(8.,83.,height));
            }
            vec3 color=mix(cloud,vec3(1.07,.721,.42),sat(hot*1.153));
            if(stage==12.){
                float lift=smoothstep(28212.,28228.,sourceFrame);
                vec3 coolColumn=clamp(mix(cloud,vec3(.794,.803,.788),.321),.214,.859);
                color=mix(color,coolColumn,lift*.937);
            }
            float dtau=delta*density/radius;
            float opacity=1.-exp(-dtau);
            float trans=exp(-tau);
            optical+=opacity*trans;
            fog+=color*(trans*opacity);
            sumS+=(interval.x+(float(i)+dither)*delta)*trans*opacity;
            tau+=dtau;
            if(tau>4.7)break;
        }
        p+=ray*delta;
    }
    if(optical>.004)proximity=sumS/optical;
    distortion+=min(1.,heat*.41)+.15*sat(sumTau);
    return vec4(fog,optical);
}
vec3 companion(vec3 ray,vec3 q,float depth,float blur){
    vec3 rel=q-eye;
    float t=dot(rel,ray);
    if(t<.1 || t>depth+31.)return vec3(0.);
    float d=length(rel-t*ray);
    if(d>75.)return vec3(.0);
    vec3 glow=vec3(.0);
    for(int i=0;i<4;i++){
        vec2 offset=vec2((i&1)==0?-1.:1.,i<2?-1.:1.)*portCentre;
        vec3 F=rel+vec3(offset,-6.72);
        vec3 D=F-ray*clamp(dot(ray,F),.0,depth);
        float r=dot(D,D);
        glow+=vec3(1.,.56,.328)*(.381*exp(-r*.046)+1.072*exp(-r*.231));
    }
    return glow;
}
vec4 otherTrails(vec3 ray,vec3 centre,float stop,float dither){
    vec3 source=eye-centre;
    vec4 accum=vec4(.0);
    if(source.z>784. && ray.z>.04)return accum;
    vec2 segment=rangeCone(source,ray,stop,5.,1456.,43.6,.0);
    if(segment.x>=segment.y)return accum;
    for(int i=0;i<4;i++){
        vec3 rel=source-vec3(vec2((i&1)==0?-1.:1.,i<2?-1.:1.)*portCentre,-5.);
        vec2 along=rangeCone(rel,ray,stop,4.,1450.,3.13,.033);
        if(along.x>=along.y)continue;
        vec2 end=rangeCone(rel,ray,stop,4.,1450.,9.25,.0);
        float a=max(end.x,along.x),b=min(end.y,along.y);
        if(a>=b)continue;
        float step=(b-a)/9.;
        float tau=.0,lit=.0;
        vec3 p=rel+ray*(a+step*dither);
        for(int j=0;j<9;j++){
            float h=max(.0,-p.z);
            float w=1.32+.037*h/(1.+.0068*h);
            vec3 z=vec3(p.xy/w,(log(1.+h*.027)*17.-clock*7.)+float(i*14));
            float n=.64*fetchN(z)+.36*fetchN(z*3.176);
            float mantle=sat((1.33-length(p.xy)/w)*1.49+(n-.5)*1.5);
            float opacity=mantle*step/w*(1.-smoothstep(433.,1450.,h));
            tau+=opacity;
            lit+=opacity*sat(.523+dot(p.xy/w,sun.xy)*.36+.54*(n-.5));
            p+=ray*step;
        }
        if(tau>.004){
            float opacity=.429*(1.-exp(-tau*.642));
            vec3 color=mix(vec3(.64,.697,.711),vec3(1.,.993,.955),lit/tau);
            accum+=vec4(color,1.)*opacity*(1.-accum.a);
        }
    }
    return accum;
}
vec3 scatterWake(vec3 ray,float depth,vec3 surface,vec2 uv,inout float motion){

    if(fire<=.001)return surface;
    float noise=texture(grain,gl_FragCoord.xy/1024.).r;
    float distortion=0.;
    vec3 warm=vec3(.0);
    vec4 fog=vec4(.0);
    float nearest=depth;
    for(int k=0;k<4;k++){
        vec2 signXY=vec2(k<2?-1.:1.,(k&1)==0?-1.:1.);
        vec3 port=vec3(portCentre*signXY,-5.013);
        vec3 p=eye-port;
        float front=dot(-p,ray);
        if(front>=-36. && front<depth+37.){
            vec3 radiance=twinGlow(p,ray,depth,11.3*float(k),noise,distortion);
            if(stage==28.){
                float frontmost=dot(ray.xy,port.xy);
                // A rear column seen through a nearer plume carries less light.
                float access=mix(1.,.386,smoothstep(-2.,10.,frontmost));
                radiance*=mix(1.,access,smoothstep(.0,1.,boost));
                warm=max(warm,radiance)+.231*min(warm,radiance);
            }else warm+=radiance;
        }
        float proximity;
        vec4 local=steamVolume(p,ray,depth,3.37+16.46*float(k),noise,proximity,distortion);
        if(proximity<nearest){
            fog=local+fog*(1.-local.a);
            if(local.a>.04)nearest=proximity;
        }else fog+=local*(1.-fog.a);
    }
    if(hasFriends>.5)warm+=companion(ray,companionA,depth,noise);
    if(hasFriends>1.5)warm+=companion(ray,companionB,depth,noise);
    vec3 outc=surface;
    if(distortion>.024){
        vec2 phase=vec2(.0,clock*.464);
        vec2 p=uv*vec2(53.,24.)+phase;
        vec2 warble=vec2(fetchN(vec3(p,clock*4.33)),fetchN(vec3(p*1.351,clock*4.17)))-.5;
        warble+=.49*(vec2(fetchN(vec3(p*3.18,clock*11.)),fetchN(vec3(p*3.89,clock*7.36)))-.5);
        vec2 scale=stage==12.?vec2(10.4,4.82):vec2(6.87,2.94);
        vec2 sampleUV=uv+pixel*warble*scale*fire*min(1.6,distortion*2.);
        outc=mix(surface,backdrop(sampleUV),sat(distortion*3.)*.823);
    }
    if(fog.a>.12 && nearest<depth-.021)motion=-nearest;
    if(stage==14.){
        vec4 A=otherTrails(ray,companionA,depth,noise);
        vec4 B=otherTrails(ray,companionB,depth,noise);
        float power=smoothstep(28348.,28377.,sourceFrame);
        A*=power;B*=power;
        outc=(outc*(1.-A.a)+A.rgb)*(1.-B.a)+B.rgb;
        if(ray.z<-.0){
            float top=smoothstep(.0,.68,-ray.z);
            warm*=1.-.68*top;
            fog*=1.-.694*top;
        }
    }
    outc=outc*(1.-fog.a*fire)+fog.rgb*fire;
    if(friction>.01)for(int id=0;id<4;id++){
        vec2 sign2=vec2(id<2?-1.:1.,(id&1)==0?-1.:1.);
        vec3 vent=vec3(vec2(13.83,10.085)*sign2,7.831);
        vec3 q=eye-vent;
        float proximity=coreDistance(-q,-ray,depth,.12,16.66);
        float r=coreDistance(-q,-ray,depth,.11,6.04);
        vec3 sparks=vec3(1.,.521,.287)*friction*(.147*exp(-.461*sq(proximity))+.098*exp(-.072*sq(r)));
        if(stage==8.)sparks*=vec3(1.27,1.387,1.56);
        warm+=sparks;
    }
    vec3 charge=warm*fire*(1.035+.136*boost)*vec3(1.,1.066,1.183);
    if(stage==14.)charge*=vec3(1.,1.09,1.09);
    if(stage==8.)charge*=vec3(.829,.873,.907);
    if(stage==10.)charge+=vec3(.197,.144,.096)*sat(1.281*charge.x);
    if(stage==10.)charge*=vec3(.751,.809,.881);
    float weight=.809*smoothstep(.196,1.337,charge.r);
    vec3 feedback=vec3(1.221,1.178,1.107)*(1.-exp(-charge*vec3(1.108,1.011,.993)));
    if(stage==28.){
        float power=1.-smoothstep(29136.,29165.,sourceFrame);
        feedback=vec3(1.094,1.062,.99)*(1.-exp(-charge*vec3(1.298,1.262,1.521)));
        weight*=.869;
        float backlit=1.-power;
        feedback*=.907+.093*power;
        feedback+=vec3(.026,.001,.005)*backlit*smoothstep(.033,.747,charge.x);
        // Roll off the optically thin scatter, retaining the two cores.
        float cool=smoothstep(.0,1.697,charge.r);
        feedback=mix(feedback*vec3(.712,.674,.594),feedback,cool);
        weight=mix(weight*.81,weight,cool);
    }
    if(stage==12.){
        float heat=smoothstep(28175.,28194.,sourceFrame);
        float distant=smoothstep(28221.,28250.,sourceFrame);
        float limb=1.-smoothstep(.035,1.376,charge.r);
        feedback*=mix(vec3(.997,.991,.97),vec3(.788,.643,.536),limb*(.591+.273*distant));
        feedback*=1.-.262*distant;
        weight*=.876+.081*heat;
        feedback*=mix(vec3(1.),vec3(.964,.974,.949),heat);
        float amber=smoothstep(.7,2.3,charge.x);
        feedback+=vec3(.047,.021,.013)*amber;
    }
    outc=outc*(1.-weight)+feedback;
    if(stage==8.){
        // Fine water swept upwards in the wake of braking. Sample the
        // narrow layer close to the observer, stopping before solids.
        float fade=smoothstep(27982.,28002.,sourceFrame)*smoothstep(-.14,.414,ray.z);
        if(fade>.01){
            float ambient=0.;
            float elevation=0.;
            float stepS=min(31.,depth)*.125;
            vec3 p=(eye+ray*stepS*noise)*vec3(.287,.287,.038);
            for(int i=0;i<8;i++){
                vec3 id=p-vec3(-clock*.167,.0,clock*3.84);
                float band=fetchN(id);
                float detail=fetchN(id*2.69)+fetchN(id*6.33)*.51+fetchN(id*14.321)*.24;
                float a=smoothstep(.697,1.285,.91*band+.358*detail);
                ambient+=a*stepS;
                elevation+=max(.0,detail-.955)*stepS;
                p+=ray*stepS*vec3(.287,.287,.038);
            }
            float alpha=1.-exp(-fade*(.031*ambient+.014*elevation+.013));
            float autumn=smoothstep(.402,.604,fetchN(vec3(ray.xy*7.,clock*1.72)))*.38+
                smoothstep(.411,.729,fetchN(vec3(ray.xy*22.,clock*2.93)))*.29;
            alpha*=.41+autumn*2.584;
            float haze=smoothstep(27990.,28006.,sourceFrame);
            vec3 w=(eye+ray*min(28.,depth)*.755)*vec3(.41,.376,.039)+vec3(.0,clock*.147,-clock*4.192);
            float mist=.603*fetchN(w)+.311*fetchN(2.97*w)+.086*fetchN(w*8.21);
            float splash=smoothstep(.53,.843,mist)*haze*smoothstep(5.,24.,depth);
            // Ribbons of condensate close to the lens stretch in Z,
            // following the descending platform. The front surface clips
            // them when the viewer approaches the name plates.
            vec3 u=(eye+ray*min(depth*.63,28.))*vec3(.547,.364,.017);
            u.z-=clock*2.51;
            float shear=.486*fetchN(u)+.327*fetchN(u*2.53+5.28)+.187*fetchN(u*5.13-2.34);
            float ribbon=smoothstep(.455,.712,shear)*smoothstep(9.,38.,depth);
            float wisps=smoothstep(.43,.748,mist)*smoothstep(27991.,28004.,sourceFrame);
            alpha=min(.641,.77*alpha+.048*haze+.411*splash+.093*wisps+.309*fade*ribbon);
            outc=mix(outc,vec3(.631,.712,.731),alpha);
            float warmFog=exp(-.00036*dot(eye,eye))*smoothstep(6.,28.,depth);
            float sparkLight=exp(-.038*sq(coreDistance(eye-vec3(-17.369,-12.27,-5.),ray,depth,.42,7.1)));
            outc+=vec3(.104,.032,.018)*(warmFog+sparkLight);
        }
    }
    if(stage==14.){
        float overflight=smoothstep(28318.,28323.,sourceFrame)*(1.-smoothstep(28325.,28337.,sourceFrame));
        if(overflight>.0){
            vec3 layer=(eye+ray*min(depth,24.))*vec3(.153,.174,.021);
            float stream=fetchN(layer+vec3(0.,0.,clock*8.164));
            float ripples=fetchN(layer*2.73+vec3(0.,0.,clock*8.157));
            float trail=smoothstep(.31,.73,.486*stream+.514*ripples);
            outc=mix(outc,vec3(.521,.654,.687),overflight*(.158+.222*trail));
        }
        float swing=smoothstep(28307.,28318.,sourceFrame)*(1.-smoothstep(28321.,28338.,sourceFrame));
        float dash=smoothstep(28313.,28318.7,sourceFrame)*(1.-smoothstep(28319.3,28323.,sourceFrame));
        if(swing>.0){
            vec3 p=eye+ray*min(56.,depth)*.614;
            float a=fetchN(p*vec3(.284,.284,.049)+vec3(0.,0.,clock*4.62));
            float b=fetchN(p*vec3(.826,.826,.113)+vec3(0.,0.,clock*7.4));
            float veil=sat(.23+.612*a+.286*b);
            float breakaway=1.-smoothstep(28319.,28324.,sourceFrame);
            float amount=veil*(.112*swing+.158*dash)*smoothstep(2.,38.,depth)*breakaway;
            outc=mix(outc,vec3(.941,.921,.87),amount);
        }
    }
    if(stage==28. && glare>.001){
        // Veiling glare scales with the on-axis light and its visibility,
        // rather than a flash over the whole screen on camera changes.
        vec3 v=eye+ray*clamp(-dot(eye+vec3(.0,.0,12.),ray),.0,depth);
        float r=dot(v.xy,v.xy)+sq((v.z+12.)*.823);
        float surround=exp(-r*.00169)*(.96-.287*smoothstep(115.,319.,length(eye)));
        float hit=surround*glare*smoothstep(3.,42.,depth)*1.193;
        float leave=smoothstep(29115.,29126.,sourceFrame)*(1.-smoothstep(29139.,29151.,sourceFrame));
        float farDeck=smoothstep(eye.y*-1.+18.,eye.y*-1.+40.,depth);
        if(depth<1210.)hit*=1.-.841*leave*farDeck;
        if(leave>.0){
            vec3 arm=vec3(abs(v.xy)-portCentre,max(0.,v.z+5.));
            float spill=exp(-.0107*dot(arm,arm))*leave;
            outc+=vec3(.102,.065,.038)*spill;
        }
        float rise=smoothstep(29132.,29145.,sourceFrame);
        float rimLight=exp(-r*.001143)*rise*glare*smoothstep(9.,59.,depth);
        outc+=vec3(.139,.041,.042)*rimLight;
        // Compact halation around the four mouths even at long range.
        if(rise>.0 && r<2611.){
            float t=clamp(-dot(eye+vec3(0.,0.,7.),ray),.0,depth);
            vec3 q=eye+t*ray;
            vec3 h=vec3(abs(q.xy)-portCentre,q.z+7.);
            float exposure=exp(-.0267*dot(h,h))*rise*.671;
            outc+=vec3(.268,.113,.087)*exposure;
        }
        float ventLight=smoothstep(29092.,29108.,sourceFrame)*(1.-smoothstep(29118.,29140.,sourceFrame));
        float skirt=exp(-.0027*(dot(v.xy,v.xy)+sq(v.z+11.772)));
        outc+=skirt*ventLight*vec3(.102,.018,.023)*smoothstep(13.,44.,depth);
        float dust=.89+.21*fetchN((v+eye)*.034+clock*.792);
        vec3 scatter=vec3(.708,.264,.221)*(hit*dust);
        float gray=dot(outc,vec3(.216,.715,.069));
        outc+=scatter*(.478-.312*gray);
        outc=mix(outc,vec3(.493,.34,.327)+.38*outc,hit*.146);
    }
    return outc;
}

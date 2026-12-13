// Passenger light transport in seat space. Transmission between windows
// advances on the edit clock. No effect here depends on film screen UVs.
// lamp is direct light, rim, bounce and veiling glare in that order.
uniform float takeNo;
float sat(float a){return clamp(a,.0,1.);}
float band(float a,float b,float c){return 1.-smoothstep(b,c,abs(a));}
uniform vec2 cutBlend;
vec3 lampFor(float take,vec3 c,vec3 N,vec3 V,float lit,float chip,float observed){
    if(diagnostic>.5)return c;
    bool wide=take==39.;
    bool bridge=take==43.||take==45.;
    bool reverse=take==44.||take==46.;
    bool head=role<30 || role>=51;
    bool hair=role==23||role==24;
    bool eyes=role==51||role==52;
    bool skin=role==20||role==25||role==21||role==26||role==27;
    bool gear=role==22;
    bool fingers=role==41;
    bool poly=role==32||role==33||role==37||role==40;
    bool bar=bodyPart<.5&&!head;
    bool paper=bodyPart==5.&&role!=39;
    bool suit=!head&&!bar&&!fingers&&bodyPart!=5.;
    float nv=sat(dot(N,V));
    float feather=pow(1.-nv,2.68);
    float tip=pow(1.-nv,4.1);
    float floorLevel=smoothstep(-87.,-16.,point.y);
    float top=smoothstep(-1.,11.,point.y);
    vec3 L=normalize(sun);
    float primary=sat(dot(L,N));
    vec3 other=normalize(vec3(.624,.226,-.752));
    float secondary=sat(dot(N,other));
    float upper=sat(N.y+.063);
    float polish=pow(sat(dot(N,normalize(V+L))),54.);
    float rough=pow(sat(dot(N,normalize(V+L))),13.);
    float litSoft=.167+.833*lit;
    float vis=litSoft*(primary+.142*rough);
    float shine=litSoft*polish;
    float fromSide=smoothstep(2.4,17.,-point.x);
    float lightBank=lamp.x;
    float sweep=lamp.y;
    float bounce=lamp.z;
    float glow=lamp.w;
    float meter=1.;
    float sidelamp=.0;
    float back=.0;
    float soft=.0;
    vec3 tint=vec3(.931,.971,1.);
    if(wide){
        meter=(bar?.787:(suit?1.104:.995));
        if(seatNo==3.)meter*=head?1.108:1.043;
        // The moving band traverses the outside of the shoulder and
        // illuminates the ear before reaching the front of the collar.
        float arc=point.x+.107*point.y+.073*point.z;
        float block=1.-smoothstep(-18.84,6.41,arc-(16.46*lightBank-8.521));
        sidelamp=(.06+.864*lightBank)*(.362+.638*block);
        if(head||bar)sidelamp=.148+1.466*lightBank*(.291+.709*block);
        if(head&&seatNo==3.)sidelamp+=.472;
        back=(.116+.191*lightBank+.169*daylight)*(.216+.784*upper);
        soft=.107*bounce;
    }else if(bridge){
        float plane=.021*point.z-.016*point.y;
        float threshold=smoothstep(-.723,.224,-point.x*.062+.17*plane+.224*lightBank-.381);
        float curtain=mix(.044,.995,threshold);
        if(seatNo==1.){
            meter=(head?.614:.643)+.198*lightBank;
            if(role==39)meter=.713;
            sidelamp=.039+lightBank*(head?1.207:.63);
            back=.007+.044*daylight+.037*lightBank;
            soft=daylight*.046;
        }else{
            meter=(bar?.671:(suit?.814:.932))+.047*lightBank;
            if(fingers)meter=.728+.206*lightBank;
            float arm=bodyPart==3.?smoothstep(16.,28.,point.z):.0;
            sidelamp=.017+.055*daylight+lightBank*(1.337*curtain+.053*arm);
            if(bodyPart==3.)sidelamp*=.361-.226*arm;
            if(fingers)sidelamp*=.44;
            if(head)sidelamp*=.739;
            back=.021+.041*daylight;
            soft=.082*bounce;
        }
    }else if(reverse){
        meter=bar?.828:.946;
        if(seatNo==2.)meter=(head?.863:.741)+.068*bounce;
        if(seatNo==3.)meter=(head?.987:1.097);
        if(seatNo==4.)meter=head?1.261:1.127;
        if(seatNo==1.)meter=(suit?.954:1.051);
        float edgeSeat=seatNo==2.?.365:1.;
        sidelamp=(.122+.825*lightBank)*edgeSeat;
        back=(.126+.364*sweep)*edgeSeat;
        soft=.05+.16*bounce;
        tint=vec3(1.,.944,.861);
    }else{
        meter=bar?.767:(suit?.926:1.);
        sidelamp=.136+.21*lightBank;
        back=.121+.053*daylight;
        soft=.016+.06*bounce;
    }
    // Direct light reflects off a narrow section of the headrest and
    // handle. Its width is determined by the incidence on the fabric.
    if(role==38){
        float shell=abs(local.x);
        float lens=smoothstep(34.7,36.122,shell);
        float front=smoothstep(.14,.837,abs(V.x));
        return c*(.046+.187*lens+.704*front*lens+.076*lightBank);
    }
    if(bar){
        vec3 p=point;
        float surround=1.-.348*band(p.x,.91,24.)*band(p.y-2.,.24,18.1);
        float foot=1.-smoothstep(-.0,9.81,-p.z-8.);
        if(role==36 && p.z< -12.)c*=surround;
        float coatShade=smoothstep(16.,22.,abs(p.x))*smoothstep(-62.,-49.,p.y)*band(p.z-3.71,2.17,17.);
        c*=1.-.186*coatShade;
        if(poly)c*=mix(.587,.814,smoothstep(22.36,31.,abs(p.x)));
        if(role==36&&p.z< -12.)c*=1.213;
    }
    if(suit||paper){
        vec3 p=point;
        // Contact shadows at the bar, cuffs and the chin. Short-range
        // occlusion and wrinkle contrast remain locked to each garment.
        float throat=length(vec2(p.x*.079,(p.z-.42)*.067));
        float jaw=band(throat,.13,1.078)*smoothstep(-24.182,-5.21,p.y);
        float broad=band(p.y+26.13,.0,4.24)*band(p.z-17.26,.0,10.)*band(p.x,13.1,23.);
        float shoulder=band(abs(p.x)-23.04,.47,4.04);
        shoulder*=band(p.y+8.03+max(.0,p.z-.73)*1.037,.0,5.912);
        float between=bodyPart==1.?band(abs(p.x)-19.13,.0,4.62)*band(p.y+26.,9.,25.):.0;
        c*=1.-.236*jaw-.241*broad-.27*shoulder-.152*between;
        c*=.832+.168*floorLevel+.072*smoothstep(42.,53.,-p.y);
        if(bodyPart==1. && seatNo!=2.){
            float shoulderRise=smoothstep(-26.61,-11.7,p.y);
            float grade=band(p.x,6.71,23.6);

            float shade=seatNo==3.?.131:.186;
            float dark=1.-(shade+.061*float(reverse))*(.481+.519*shoulderRise)*grade;
            c=c*dark;
        }
        if(role==39)c*=vec3(.922,.786,.779);
        if(paper){
            c=mix(c,vec3(dot(c,vec3(.323,.517,.16))),.28);
            c*=1.22;
        }
        if(seatNo==2. && bodyPart==2.)c*=vec3(1.062,.827,.814);
        if(role==33&&bodyPart==1.)c*=.774;
        if(seatNo==1. && bodyPart==1. && uv.x>2.5){
            float loft=.51+.49*smoothstep(-12.,-.81,local.y);
            c=c*mix(vec3(.98,1.,1.019),vec3(1.063,1.041,1.032),loft);
            c+=vec3(.019,.018,.016)*loft;
        }
        if(role==34&&bodyPart==3.)c*=.736;
        if(bodyPart==2. && seatNo!=2.)c+=vec3(.061,.046,.025)*(.32+.68*upper);
    }
    if(head && !gear && !hair && !skin && !eyes)return c*(.291+.709*meter);
    float hot=vis*sidelamp;
    float sky=secondary*back;
    float fringe=feather*(.343+.657*upper);
    float shaft=lit*(.689*primary+.311*rough);
    float glint=.215*polish+.785*shine;
    if(hair){
        float side=pow(sat(.214+.786*abs(N.x)),2.);
        float rootOcclusion=.442+.558*smoothstep(1.42,10.314,local.y);
        float spark=max(.0,chip+.511);
        float strands=.754+.491*spark;
        if(seatNo==2.)c*=vec3(.763,.763,.78);
        if(seatNo==3.)c*=vec3(.819,.857,.876);
        if(seatNo==4.)c*=vec3(1.,1.027,1.097);

        float farSky=pow(sat(dot(N,normalize(vec3(.29,.716,-.639)))),2.43);
        vec3 direct=vec3(.89,.944,1.084)*(.121*hot+.109*glint*sidelamp+.038*rough);
        // Swept light on fine flyaways at the top and at the nape.
        vec3 rim=tint*(back*(farSky*.463+.72*fringe+.352*tip)+sidelamp*(.492*shine+.32*fringe*shaft));
        if(bridge&&seatNo==1.)direct+=vec3(.57,.712,.834)*.239*lightBank*shaft;
        if(reverse && seatNo==2.)rim*=.27;
        if(reverse){
            float skyFire=pow(sat(dot(N,normalize(vec3(-.683,.611,-.426)))),2.);
            float glowRim=pow(1.-nv,1.462)*top;
            rim+=vec3(1.,.937,.88)*(.08+.44*lightBank)*(skyFire+glowRim*.671)*(.123+.877*lit);
            if(seatNo==2.)rim*=.234;
        }
        if(wide){
            float W=sat(-N.x*.631+N.y*.51);
            rim+=vec3(.914,.793,.769)*W*feather*(.294+lightBank*.891)*(.289+.711*lit);
        }
        if(seatNo==2.){
            float undercut=smoothstep(6.327,9.361,local.y);
            float top=smoothstep(10.368,15.82,local.y);
            direct*=bridge?.326:(wide?.17:.284);
            rim*=wide?.123:(bridge?.331:.339);
            float ru=clamp(-uv.x,.0,1.);
            float root=1.-smoothstep(.083,.911,ru);
            vec3 hairTint=vec3(.014,.018,.026)*(bridge?.897:.47);
            c+=hairTint*undercut*root;
            float taper=pow(sat(abs(local.x)/8.62),3.);
            float border=smoothstep(3.581,8.46,local.y)*band(local.y-7.76,.26,3.97);
            float sideFlash=taper*border*max(.0,-N.x);
            c+=vec3(.321,.35,.381)*sideFlash*lightBank*(wide?1.:.291);
            c*=1.-.091*top;
            vec3 grey=vec3(dot(c,vec3(.24,.647,.113)));
            c=mix(c,grey,.119*top);
            if(wide){
                float grazing=pow(sat(-.083-N.x*.884+N.y*.238),4.6);
                direct+=vec3(.588,.627,.712)*(.045+.351*lightBank)*grazing*(1.-.884*top);
                c*=1.04-.144*top;
            }
        }
        if(seatNo==3.){
            float tipLength=smoothstep(9.24,17.887,local.y);
            float lobe=smoothstep(.32,.97,tipLength+max(.0,local.z-2.82)*.137);
            float comb=.35+.65*sat(dot(N,normalize(vec3(-.46,.763,-.483))));
            float exposure=lightBank;
            vec3 radial=(local-vec3(.0,4.42,-5.39))/vec3(8.925,11.45,11.4);
            float outside=smoothstep(1.013,1.206,length(radial));
            float fibreLight=sat(dot(normalize(radial),vec3(.12,.717,.396)));
            vec3 shade=c*vec3(.543,.555,.597)+vec3(.017,.016,.019);
            float exposed=smoothstep(5.,15.41,local.y+local.z*.067);
            float brush=(.091+.909*outside)*smoothstep(7.8,14.04,local.y);
            vec3 nrow=normalize(radial);
            float beamEdge=dot(nrow,normalize(vec3(-.22,.841,.214)));
            if(reverse)beamEdge=dot(nrow,normalize(vec3(-.648,.917,-.051)));
            float pass=smoothstep(.195,.897,beamEdge);
            brush*=mix(.062,1.45,pass);
            if(wide)brush*=.838;
            else if(reverse)brush=(.639*brush+1.296*outside*smoothstep(11.8,16.769,local.y))*smoothstep(.012,.98,comb+.326);
            shade+=vec3(.058,.061,.057)*max(.0,1.386*comb-.416)*smoothstep(2.2,9.18,local.y);
            vec3 sideLight=wide?vec3(.028,.032,.057):vec3(.033,.033,.037);
            float occlusion=smoothstep(.628,1.,.62+.361*comb+.078*spark);
            float halo=(.116+pow(exposure,1.415))*(.34+.66*sat(lobe+.38))*brush;
            shade+=sideLight*fibreLight*(.4+outside)*comb;
            shade+=vec3(.037,.047,.058)*sat(-N.x*.8+.1*local.y-1.32)*outside;
            direct*=.196;
            rim*=.115+.12*exposed;
            vec3 q=vec3(.888,.814,.847)*halo*(.837+.36*exposure)*comb;
            c=shade+q*(.63+.37*occlusion)*(.718+.391*spark);
            float wrap=smoothstep(.29,.975,dot(N,V));
            c*=vec3(.784,.754,.723)+vec3(.119)*(1.-wrap);
            rim*=.712;
            direct*=.676;
        }
        if(seatNo==4.){
            // Keep the side part and the clipper fade in range when a
            // window glint and a warm backlight strike the same locks.
            c*=vec3(.848,.863,.864);
            direct*=.347;
            rim*=.258;
            float silver=reverse?smoothstep(.61,1.,lightBank)*smoothstep(8.7,13.42,local.y):.0;
            float brush=smoothstep(.062,.91,-N.z+.465*N.x+.11*N.y);
            rim+=vec3(.212,.219,.235)*silver*brush;
            strands=.638+.227*spark;
        }
        if(diffuse.b<-.2){
            vec2 tx=diffuse.rg;
            vec3 T=normalize(mat3(model)*vec3(tx.x,-sqrt(max(.0,1.-dot(tx,tx))),tx.y));
            float fibre=clamp(-diffuse.b-1.,.15,1.83);
            vec3 sideKey=normalize(vec3(-.768,.586,-.123));
            vec3 window=normalize(vec3(-.438,.566,-.77));
            if(bridge)window=normalize(vec3(-.71,.277,.574));
            vec3 radial=normalize(mat3(model)*((local-vec3(.0,5.03,-5.39))/vec3(93.,125.,131.)));
            float shineA=dot(T,normalize(sideKey+V));
            float shineB=dot(T,normalize(window+V));
            float rA=pow(sat(1.-shineA*shineA),9.87);
            float rB=pow(sat(1.-shineB*shineB),16.1);
            float wing=smoothstep(-.53,1.,dot(radial,window));
            vec3 orient=normalize((local-vec3(.0,5.03,-5.39))/vec3(93.,125.,131.));
            float clump=pow(sat(.141+.859*dot(N,radial)),3.56);
            float side=smoothstep(-.11,1.,dot(radial,sideKey));
            float crown=smoothstep(8.271,16.811,local.y);
            float topLight=crown*sat(.5+.5*radial.y);
            float limb=pow(1.-sat(dot(radial,V)),2.37);
            float luma=(.81+.348*spark)*mix(fibre,fibre*fibre,.314);
            vec3 edgeTint=vec3(1.,.918,.892);
            direct=vec3(.835,.862,.962)*.022*(rA+rB)*side;
            rim=vec3(.0);
            if(reverse){
                vec3 warm=vec3(.956,.852,.694);
                float skirt=smoothstep(-.25,1.22,(.279+dot(radial,window))*.789);
                float falloff=mix(.668,1.073,smoothstep(-.22,.7,orient.x));
                float distanceToEdge=smoothstep(.243,.924,1.-sat(dot(V,radial)));
                float bounce=skirt*(.058+.241*lightBank)*(.216+.564*crown+.241*rB);
                bounce+=.091*(.113+.887*rB)*topLight;
                float honey=smoothstep(.02,.954,.56*orient.x+.71*orient.y+.175*orient.z);
                bounce+=.055*honey*clump*smoothstep(8.741,13.75,local.y);
                float ripple=.619+.381*smoothstep(-.368,.656,dot(orient,vec3(.184,.226,.82)));
                bounce*=ripple;
                bounce+=.113*distanceToEdge*lightBank*wing;
                bounce*=falloff;
                rim=warm*bounce;
                float glare=smoothstep(.094,.586,limb)*.167+.833*limb;
                rim+=edgeTint*(.072+1.56*lightBank)*glare*topLight*wing;
                float silver=smoothstep(.229,.782,wing*limb+.16*topLight)*(.57+.43*clump);
                rim+=vec3(.72,.79,.91)*silver*lightBank*.436;
                rim+=vec3(.021,.029,.032)*smoothstep(.36,.983,orient.y+.49*orient.z)*(.636+.23*clump);
                rim+=vec3(.077,.08,.112)*sat(-orient.x)*pow(sat(orient.z),.817)*distanceToEdge;
                rim+=vec3(.917,.957,1.023)*(.061+.16*lightBank)*limb*crown*rA;
                rim+=vec3(.063,.071,.082)*rA*topLight*clump;
                direct+=vec3(.05,.062,.079)*rB*wing*topLight;
            }else if(wide){
                float peak=pow(sat(dot(radial,window)),2.);
                rim=edgeTint*(.076+1.741*lightBank)*(.332+.401*rB+.621*limb)*peak;
                rim+=vec3(.111,.107,.094)*topLight*(.573+.582*rB);
                rim+=vec3(.917,.95,1.)*pow(sat(dot(radial,normalize(vec3(-.07,.964,.44)))),4.)*(.258*lightBank+.035)*rB;
                rim+=vec3(.664,.71,.77)*side*limb*lightBank*.723;
                direct+=vec3(.918,.89,.871)*(.17+.691*lightBank)*rA*side*.217;
            }else if(bridge){
                rim=vec3(.752,.857,1.)*(.032+.379*lightBank)*side*(.293+.62*rB+.46*limb)*(.41+.754*clump);
            }else{
                rim=vec3(.114,.103,.082)*topLight*(.172+.516*rB);
                direct*=.741;
            }
            c=c*vec3(.874,.889,.924)+vec3(.014,.013,.019);
            strands=luma*(.592+.456*clump);
        }
        c=c*meter+(direct+rim)*rootOcclusion*strands;
        if(seatNo==4.){
            float high=max(.0,dot(c,vec3(.305,.589,.106))-.287);
            c*=1./(1.+high*.671);
        }
        if(diffuse.b<-.2){
            float bangs=smoothstep(-1.83,2.88,local.z)*(1.-smoothstep(7.69,12.79,local.y));
            float temple=smoothstep(5.1,8.33,abs(local.x))*(1.-smoothstep(6.74,11.32,local.y));
            c*=1.-bangs*.289-temple*.115;
            float part=smoothstep(.38,1.48,abs(local.x+1.96))*smoothstep(10.31,15.72,local.y);
            c+=vec3(.012,.011,.009)*part*strands;
        }
    }else if(skin || eyes){
        if(seatNo==1. && (role==20 || role==25)){
            // Diffuse brow occlusion extends under the tapered fringe.
            float brow=local.y+.046*local.x*local.x;
            float cap=smoothstep(4.35,8.171,brow)*smoothstep(-1.31,2.183,local.z);
            c=c*(1.-.346*cap*(1.-observed*.361));
        }
        float support=eyes?.176:(.269+.731*(1.-observed));
        float outer=smoothstep(1.9,7.1,abs(local.x))+.32*smoothstep(4.6,9.,local.y);
        float side=(.328+.672*sat(outer));
        if(wide && seatNo==3.)support=max(support,.748);
        if(bridge && seatNo==1.)support=max(support,.788);
        vec3 bounceCol=vec3(.911,.962,1.)*(.113*hot+.071*glint*sidelamp+.034*sky);
        vec3 rim=tint*(back*.324*pow(1.-nv,1.75)+.334*fringe*hot);
        vec3 skinSSS=vec3(1.,.428,.224)*(.053*feather+.161*float(role==26||role==27))*shaft*sidelamp;
        c=c*meter+(bounceCol+skinSSS+rim)*support*side;
        if(eyes){
            float sclera=smoothstep(.067,.249,c.g);
            float reflection=1.-smoothstep(.34,.587,c.g);
            c*=1.-sclera*reflection*(seatNo==1.?.137:.087);
            c+=vec3(.039,.051,.071)*glint;
        }
        if(reverse && seatNo==2. && !eyes){
            // Soft wrap from the bright side hatch even when the actor
            // faces away. Keep red reflections on the side of the neck
            // subdued to avoid reading the clothing as part of the skin.
            float edge=smoothstep(-.24,.84,N.z-.43*N.x);
            float pinna=float(role==26||role==27);
            float gray=dot(c,vec3(.32,.55,.13));
            c=mix(c,gray*vec3(1.19,.96,.843),.419);
            c+=vec3(.049,.055,.058)*edge*(.81+.19*lightBank);
            c+=vec3(.043,.018,.012)*pinna;
            if(role==21)c*=mix(.541,.965,smoothstep(-8.7,-4.18,local.y));
        }
        if(reverse && seatNo==3.){
            vec3 cool=vec3(.896,.973,1.037)*(1.064+.147*lightBank);
            c=c*cool+vec3(.018,.031,.05)*lightBank;
            float facing=sat(N.y*.224-N.x*.414+N.z*.798);
            c+=vec3(.041,.051,.069)*facing*(.24+.76*pow(1.-nv,1.368));
        }
        if(!eyes && wide){
            float W=sat(-N.x*.84+N.y*.112);
            float incidence=pow(W,2.664)*sat(1.19-nv);
            float cutLight=smoothstep(-7.46,-1.36,local.y);
            float slash=incidence*lightBank*(.121+.714*cutLight)*litSoft;
            if(seatNo==3.){
                float profile=sat(-headView.z+.861);
                vec3 dull=vec3(.76,.799,.846);
                c*=dull*(1.-.197*profile);
                float skirt=smoothstep(.397,.812,-N.x);
                float silhouette=pow(1.-nv,1.097);
                float fore=smoothstep(-.8,3.04,local.z);
                float strip=mix(.059,.827,smoothstep(.231,.811,lightBank));
                float core=smoothstep(.798,.968,-N.x+.113*N.y);
                float lip=smoothstep(-4.279,-2.915,local.y);
                c*=1.-.258*core*profile;
                vec3 rim3=vec3(.891,.937,1.034)*pow(silhouette,2.543)*skirt*strip*1.314;
                rim3+=vec3(.762,.818,.906)*lightBank*core*(.038+.482*lip)*litSoft*profile;
                c+=rim3*(.82+.165*fore);
                c+=vec3(.076,.097,.108)*sat(-N.x*.912)*(.211+.926*silhouette);
                slash*=.16;
            }
            c+=vec3(1.,.852,.732)*slash;
        }
    }else{
        float cloth=bar?.436:(poly?.573:.713);
        float effect=fingers?.677:(gear?.512:(role==39?.416:cloth));
        vec3 bounceCol=vec3(.912,.951,1.)*(.077*hot+soft*(.481+.519*upper));
        vec3 stripe=tint*(back*(.186*upper+.363*secondary+.185*fringe));
        vec3 reflection=(poly||gear?vec3(.892,.943,1.):tint)*((.152+.475*float(poly))*glint+rough*.101)*(.176+sidelamp+back);
        vec3 add=(c*vec3(.762,.775,.821)*hot+bounceCol+stripe+reflection)*effect;
        if(bar){
            float edge=pow(sat(dot(N,normalize(vec3(.0,.894,-.448)))),3.);
            add+=tint*(.113*edge+.126*tip)*(.281+.73*sweep);
            if(local.z< -11.&&role==36)add*=.566;
            if(bridge&&take==45.)add+=tint*(.137*lightBank*fromSide*litSoft);
        }
        if(gear)add*=.55;
        if(gear && reverse && seatNo==2.)add*=.56;
        if(suit && role==33)add*=.399;
        if(bodyPart==3. && bridge && seatNo==2.)add*=.715;
        if(bar){
            float sidePad=band(point.y-3.,5.,15.)*smoothstep(13.54,19.47,abs(point.x))*band(point.z+20.4,3.47,8.7);
            float upperPad=smoothstep(12.73,14.271,point.y)*band(point.z+20.,4.41,8.);
            add+=tint*max(sidePad*.144,upperPad*.291)*litSoft*(.213+primary*.73)*(.691+sweep);
            if(role==36 && local.z< -12. && local.y> -6.3){
                // Micro-cord weave curves around the upholstered bolster.
                // Filter by the local footprint at the filmed distance.
                vec2 rib=vec2(local.x+abs(local.z+14.4)*sign(local.x)*.865,local.y)*vec2(4.193,8.713);
                vec2 visible=1.-smoothstep(vec2(.15),vec2(.728),fwidth(rib));
                float grainRib=dot(sin(6.283185*rib),vec2(.217,.064)*visible);
                float roll=smoothstep(.27,.976,abs(N.x));
                float mat=.772+.176*roll+.116*upper;
                add*=mat;
                c*=1.139+.079*roll;
                c+=vec3(.019,.021,.019)*(.81+.19*upper)*(.51+.49*roll);
                c*=1.+grainRib+.089*chip;
                add*=1.+grainRib;
            }
            if(reverse && seatNo==1.){
                float lightSeam=smoothstep(12.41,14.39,point.y)*band(point.z+20.,4.89,9.6);
                float folded=band(point.z+24.67,1.12,3.642)*smoothstep(4.,19.,point.x)*smoothstep(-8.,3.,point.y);
                add+=vec3(.196,.223,.237)*folded*(.348+.437*upper+.294*feather);
                add+=vec3(.817,.853,.87)*lightSeam*(.377+.612*sweep)*(.287+.713*feather);
            }
        }
        if(role==39){
            float basePetal=smoothstep(-25.337,-14.57,local.y);
            add+=vec3(.186,.037,.025)*primary*upper*back;
            c*=vec3(.896,.78,.756)*(.642+.421*basePetal);
        }
        if(seatNo==2. && bodyPart==1. && role==31){
            c*=vec3(.853,.772,.739);
            add*=.511;
        }
        if(seatNo==1.&&paper){
            float daylightPaper=smoothstep(-38.,-18.,point.y);
            add*=.376;
            c=mix(c,vec3(.293,.311,.302),.241*daylightPaper);
        }
        if(role==41)add*=.528;
        c=c*meter+add;
    }
    return max(vec3(.0),c);
}
vec3 cabinLamp(vec3 c,vec3 N,vec3 V,float lit,float chip,float observed){
    vec3 a=lampFor(takeNo,c,N,V,lit,chip,observed);
    if(cutBlend.y<=.0001)return a;
    return mix(a,lampFor(cutBlend.x,c,N,V,lit,chip,observed),cutBlend.y);
}

in vec3 point,local,normal,tint;
flat in int role;
in vec2 uv;
uniform sampler2D book,shadowMap,grain,ceramic;
uniform mat4 LS;
uniform vec3 eye,sun;
uniform float fire,clock,altitude,maquette,stage,remote,boost,friction;
out vec4 hit;

float sampleSun(vec3 p,vec3 n){
    vec3 q=(LS*vec4(p+.010*n+.016*sun,1.)).xyz*.5+.5;
    if(any(greaterThan(abs(q-.5),vec3(.499))))return 1.;
    float dt=1./textureSize(shadowMap,0).x;
    vec2 f=fract(q.xy/dt-.5);
    vec4 z=textureGather(shadowMap,q.xy,0);
    vec4 lit=step(vec4(q.z-.000025),z);
    return mix(mix(lit.w,lit.z,f.x),mix(lit.x,lit.y,f.x),f.y);
}
float random1(vec2 p){return texture(grain,p/1024.).r;}
float luma(vec3 v){return dot(v,vec3(.24,.67,.09));}
float seam(vec2 x){
    vec2 fw=max(vec2(.0001),fwidth(x));
    vec2 l=abs(fract(x+.5)-.5);
    vec2 s=1.-smoothstep(vec2(0),fw+.006,l);
    return dot(s,clamp(.013/fw,0.,1.));
}
void main(){
    vec3 offset=eye-point;
    float range=length(offset);
    vec3 V=offset/range,N=normalize(normal);
    if(dot(V,N)<0.)N=-N;
    vec3 R=reflect(-V,N),H=normalize(V+sun);
    float nv=abs(dot(N,V));
    if(role==10){
        float band=uv.y*24.+(local.z+altitude)*.071;
        float q=sin(6.283185*band)*clamp(.9-fwidth(band),0.,1.);
        float rib=sin(6.283185*uv.y*11.)*.023;
        float edge=pow(1.-nv,2.1);
        vec3 reflected=vec3(.72,.77,.78)*(.045+.41*edge+.226*pow(max(.0,dot(N,normalize(vec3(H.xy,0.)))),24.));
        vec3 pole=tint*(.52+.49*max(0.,dot(N,sun)))+reflected+.021*q+rib;
        pole+=vec3(.085,.043,.03)*pow(max(.0,dot(N,sun)),12.);
        if(stage>.5){
            float skyward=smoothstep(.13,.78,N.z);
            vec3 finish=tint*(.364+.402*max(0.,dot(N,sun)))+
                vec3(.532,.667,.721)*(.063+.175*edge)+.015*q+.46*rib;
            finish+=vec3(.382,.326,.286)*pow(max(.0,dot(N,sun)),34.);
            float oc=.5+.5*cos((local.z+altitude)*7.266);
            float banded=1.-smoothstep(.0,.048,fract((local.z+altitude)*.043));
            float shell=clamp((uv.x-.074)*2.3,.0,1.);
            finish*=.938+shell*(.085*oc-.096*banded);
            pole=finish;
            if(stage==8.){
                pole*=vec3(.742,.804,.87);
                vec2 delta=abs(point.xy)-vec2(13.83,10.085);
                float glow=exp(-.48*dot(delta,delta))*smoothstep(5.4,7.79,point.z)*(1.-smoothstep(10.,41.,point.z));
                pole+=glow*vec3(.77,.461,.361)*friction;
            }
            if(stage==10.){
                pole+=vec3(.017,.028,.046);
                float distant=smoothstep(25.,75.,local.x)*.756+smoothstep(154.,271.,local.y)*.811;
                pole=mix(pole,vec3(.649,.718,.742),min(.817,distant));
            }
            if(stage==14.)pole+=vec3(.016,.026,.031);
            if(stage>=15. && uv.x<.36){
                float thin=1.-smoothstep(.074,.369,uv.x);
                float level=mix(.36+.285*thin,.154+.208*thin,smoothstep(115.,226.,altitude));
                pole=mix(pole,vec3(.702,.798,.815),level);
                if(stage==28.){
                    float twist=smoothstep(48.,129.,abs(local.x));
                    float line=sin(local.z*3.71+uv.y*187.3);
                    pole*=mix(vec3(.876,.924,.948),vec3(.755,.84,.918),twist);
                    pole+=.029*twist*line;
                }
            }
            if(stage==28.){
                float overhead=smoothstep(121.,265.,altitude);
                float grey=smoothstep(11.,36.,abs(local.x))*(1.-smoothstep(41.,67.,abs(local.x)));
                float rear=smoothstep(19.,31.,local.y);
                pole=mix(pole,vec3(.693,.803,.816),.319*grey*overhead+.079*rear);
            }
            if(stage==14. && local.x < -80. && local.y<51.)pole+=vec3(.151,.155,.151);
        }
        hit=vec4(mix(pole,vec3(.57,.685,.72),1.-exp(-.00047*range)),range);
        return;
    }
    float direct=dot(N,sun);
    float lit=remote>.5?1.:sampleSun(point,N);
    float cosine=lit*max(0.,direct);
    float shine=pow(max(.0,dot(N,H)),52.)*lit;
    float edge=pow(1.-nv,3.);
    if(maquette>.5){
        vec3 diffuse=vec3(.748,.773,.784)*(.535+.173*N.z+.581*sqrt(cosine));
        diffuse+=vec3(.136,.142,.154)*shine+vec3(.114,.125,.129)*edge;
        hit=vec4(diffuse,range);
        return;
    }
    vec3 base=tint;
    vec3 w=abs(N);
    vec2 panel=(w.z>w.x && w.z>w.y)?local.xy:(w.x>w.y?local.yz:local.xz);
    vec2 c=panel*vec2(1.9,2.5)+.38;
    float visibility=1.-smoothstep(.15,1.,length(fwidth(panel)));
    float mottling=(random1(c*1.2)-.5)*.046+(random1(c*12.)-.5)*.075+(random1(c*38.)-.5)*.07;
    mottling+=(random1(vec2(c.x*28.,c.y*.76))-.45)*.044;
    float etched=seam(c)+.49*seam(vec2(c.x+c.y*.001,c.y)*2.7);
    float haze=1.-exp(-.00038*range);
    vec3 sky=vec3(.60,.713,.745);
    vec3 env=mix(vec3(.86,.86,.815),vec3(.5,.64,.706),smoothstep(-.08,.56,R.z));
    float dirt=visibility*(mottling-.097*etched);
    vec3 albedo=texture(book,uv,-.26).rgb;
    bool mapped=role>=1 && role<=4;
    if(mapped)base=albedo;
    float y=luma(base);
    float metal=clamp(1.15-1.29*y,.06,.82);
    vec3 ambient=vec3(.474,.533,.558)+.124*N.z;
    vec3 directColor=vec3(.579,.546,.485);
    vec3 color=base*(ambient+directColor*sqrt(cosine));
    color+=env*(.024+.119*edge)*metal+.179*shine;
    if(mapped){
        // Diffuse photographs contain baked bounce and weathering. Preserve
        // it in sun, attenuate in self-shadow, add a new view-dependent lobe.
        float cover=1.-smoothstep(-.55,.30,direct)*(.47+.53*lit);
        vec3 gain=vec3(1.016,1.011,1.005)-vec3(.39,.35,.32)*cover;
        if(role==1)color=base*gain*vec3(.965,.964,.966)+.036*shine+.012*edge;
        if(role==1 && abs(local.x)>12. && abs(local.x)<15.35 && local.z<1.62)
            color*=vec3(.854,.859,.844);
        if(role==2){
            color=base*vec3(.81,.96,1.03)+.011*edge;
            if(local.z< -6.916){
                float lum=luma(base);
                float numeral=stage>=15.?smoothstep(.349,.561,lum):smoothstep(.171,.316,lum);
                color=mix(vec3(.082,.097,.102),vec3(.294,.309,.304),numeral);
                color+=clamp(lum-.22,-.075,.073)*.147;
            }
        }
        if(role==3)color=base*(.83+.29*cosine)+.076*shine;
        if(role==4)color=base*mix(ambient+cosine*directColor,vec3(.997),.41);
        dirt*=.46;
    }else if(role==5)color+=vec3(.61,.056,.024)*(.79+.17*cos(6.*clock));
    else if(role==6)color+=vec3(.84,.61,.31);
    else if(role==7)color=vec3(.152,.153,.143)+env*(.092+.29*edge)+.398*shine;
    else if(role==8)color+=vec3(.94,.77,.6)*fire;
    if(role==0 && y<.286)color=color*.84+vec3(.016,.024,.029);
    if(role==0 && local.z< -3.09 && abs(local.x)<12.5 && y>.245 && abs(local.y)<11.4){
        color*=.75+.25*lit;
    }
    if(role==0 && y>.47)color*=.973;
    if(local.z< -3.245 && abs(local.x)<12.08 && (role==0||role==2||role==3)){
        vec2 uv2=vec2(local.x,local.y*1.141+local.z*.553);
        float tile=seam(uv2*2.32);
        float moire=random1(uv2*28.3);
        float chips=random1(floor(uv2*3.1)*.923);
        color+=visibility*(.028*(chips-.42)+.031*(moire-.5)-.018*tile+.009*etched);
        color+=vec3(.005,.011,.01);
        color=mix(color,color*vec3(.88,.985,1.03),.42);
    }
    if(local.z>2.55 && local.z<7.53 && abs(local.x)>12. && abs(local.x)<15.49 && role==0){
        float casting=sin(local.z*107.+20.*mottling);
        float q=pow(max(0.,dot(N,H)),16.);
        color+=.024*casting+.151*q;
        color*=.87;
    }
    // Mineral variation recovered from the four unlettered swatches.
    // Position is in lift metres. Neither time nor camera affects the
    // texture coordinates of the ceramic blocks.
    bool flank=abs(local.x)<11.99 && abs(local.y)<13.625;
    bool chine=local.y< -9.15 && local.z< -3.315 && local.z> -6.914;
    bool belly=local.z< -6.891 && local.z> -7.095 && role!=2;
    vec2 faceUV=vec2((local.x+7.81)/15.62,(-local.z-3.318)/3.63);
    vec2 lowerUV=vec2((local.x+10.7)/14.31,(local.y+11.36)/9.031);
    vec2 bevelUV=vec2((abs(local.x)-7.1+local.y+12.)*.371,(-local.z-3.13)*.264);
    vec4 tileA=texture(ceramic,faceUV,-.52)-.5;
    vec4 tileB=texture(ceramic,lowerUV,-.32)-.5;
    vec4 tileC=texture(ceramic,bevelUV,-.43)-.5;
    if(flank && (chine||belly) && (role==2||role==0) && (role==2||y<.39)){
        float center=1.-smoothstep(7.44,8.18,abs(local.x));
        float variation=chine?mix(tileC.g,.652*tileA.r+.56*tileA.a,center):tileB.b;
        float access=1.-smoothstep(5.516,5.693,abs(local.x)+.026*tileA.r);
        float shutter=access*smoothstep(4.742,4.904,-local.z);
        float slot=smoothstep(4.64,4.696,-local.z)*(1.-smoothstep(4.755,4.809,-local.z));
        variation=mix(variation,tileB.b*.698,shutter);
        float grid=chine?seam(faceUV*vec2(25.,6.)):seam(lowerUV*vec2(21.,13.));
        float edgeLight=1.-smoothstep(.0,.073,abs(local.z+6.847));
        float mineral=visibility*(variation*(chine?.126:.072)-grid*.009+.005*etched+.011*mottling);
        vec3 surf=(chine?vec3(.089,.103,.108):vec3(.068,.079,.083))+mineral;
        surf+=vec3(.063,.058,.046)*visibility*edgeLight*(.4+.61*tileA.r);
        surf*=1.-.387*shutter;
        surf+=.043*access*slot*(.483+tileB.b);
        surf+=.024*edge+.17*shine+.082*sqrt(cosine);
        float overlap=chine?1.:.87;
        color=mix(color,surf,(stage==12.?.896:.616)*overlap);
        dirt*=.416;
    }
    if(stage==8.){
        float west=smoothstep(.11,.93,-N.x);
        float rimKey=smoothstep(.12,.97,direct)*lit;
        float sideKey=west*rimKey;
        color*=mix(vec3(.466,.483,.502),vec3(1.42,1.376,1.237),sideKey);
        color+=vec3(.323,.291,.257)*pow(sideKey,2.)+.022;
        if(local.z< -3.5)color+=vec3(.026,.017,.015);
        float glint=pow(max(.0,dot(N,H)),12.)*lit;
        color+=vec3(1.,.9,.81)*glint*.669;
        color+=vec3(.35,.338,.304)*smoothstep(12.13,18.06,-local.x)*max(.0,-N.x);
        if(y>.47 && N.y<-.75)color*=.853;
    }
    if(stage==10.){
        float key=smoothstep(-.3,.97,N.z);
        if(local.z< -3.42 || y<.366){
            color=color*vec3(1.083,.983,1.018)+vec3(.019,.008,.02)*(1.-key);
        }
        if(N.y<-.42 && y>.54)color*=vec3(.987,.982,.975);
        if(local.z< -3.981 && abs(local.x)<11.921){
            float worn=smoothstep(.0,.41,tileB.b+.269);
            color=mix(color,color*vec3(.835,.88,.907)+vec3(.0,.009,.011)*worn,.631);
        }
        if(local.z> -2.8 && local.z<3.31 && abs(local.x)<11.43){
            color+=vec3(.058,.063,.064)*smoothstep(.086,.472,y)*(1.-smoothstep(.463,.941,y));
        }
    }
    if(stage==12.){
        float indirect=(1.-smoothstep(-11.8,5.4,local.y));
        color*=vec3(.961,.972,.972)*(.535+.465*indirect);
        color+=.023*indirect;
        if(N.z<-.4 && local.z< -5.3)color*=1.099;
        if(abs(local.x)<5.1 && abs(local.y)>10.189 && abs(local.y)<10.612 && local.z< -8.068){
            float specular=smoothstep(-.121,.843,dot(N,normalize(vec3(.125,-.775,.537))));
            float endWeight=smoothstep(.114,.671,abs(N.y))*(.38+.62*indirect);
            float face=1.-smoothstep(4.613,4.919,abs(local.x));
            float bars=1.-smoothstep(.06,.124,abs(fract(local.x/2.357)-.957));
            float outline=smoothstep(.112,.31,abs(local.z+8.813));
            float reflectance=smoothstep(.16,.682,y)*endWeight*face*(.061+.912*max(bars,outline));
            color=color*.801+vec3(.87,.92,.911)*reflectance*(.476+1.051*specular);
        }
        if(role==6)color+=vec3(.846,.811,.726)*1.391;
        if(role==0 && abs(local.x)<11.936 && abs(local.x)>7.431 && local.z> -2.95 && local.z<2.145){
            float wall=1.-smoothstep(-12.,-9.,local.y);
            color+=wall*vec3(.065,.068,.064)*smoothstep(.24,.66,y);
        }
        if(local.z< -7.59 && N.z<-.77)color+=.036*tileB.b;
        if(role==0 && local.z< -3.07 && local.z> -3.36 && y>.39)color*=.671;
        if(local.z< -6.905 && role==2)color*=.861;
        if(y>.423 && local.z> -4.54)color*=vec3(1.017,1.011,.994);
        if(abs(local.x)>12.89 && local.z< -4.43){
            color+=vec3(.193,.147,.099)*boost*max(0.,-N.z);
        }
    }
    if(stage==14.){
        color*=.894;
        if(local.z< -2.61){
            float cold=1.-smoothstep(-8.,-1.37,local.z);
            color=color*vec3(1.023,1.,1.017)+cold*vec3(.039,.021,.023);
            if(local.z< -6.227 && abs(local.x)<11.3){
                color+=vec3(.136,.147,.127)*smoothstep(.231,.64,y);
            }
        }
        color+=.057;
        color+=.043*max(0.,N.z)*smoothstep(.43,.63,y);
        if(local.z>4.6){
            float shade=.944+.064*lit-.013*etched;
            float cover=smoothstep(.0,.719,N.z);
            float grainy=random1(vec2(local.x*14.78,local.y*4.713))-.49;
            color*=mix(1.,shade,cover);
            color+=visibility*(.062*grainy+.039*mottling);
            if(abs(local.x)>12.36 && y<.45)color*=1.19;
        }
    }
    if(stage==15. || stage==28.){
        color*=vec3(.947,.974,.984);
        color+=.012+.071*max(0.,N.z)*smoothstep(.32,.72,y);
        vec2 texel=panel*vec2(8.71,6.053);
        float fleck=random1(texel)-.5;
        float scuff=random1(texel*vec2(.348,.052))-.5;
        // Broad tower shadows animate over the same UV as the lift moves.
        float east=stage==28.?1.:-1.;
        float x=local.x*east;
        float dark=smoothstep(1.,6.1,-x-.62*local.z+.312*local.y+.336*altitude);
        float lip=1.-smoothstep(-1.67,1.69,local.z);
        float deck=1.-smoothstep(3.561,15.,altitude);
        color*=mix(vec3(1.),vec3(.692,.785,.843),deck*(.663*dark+.157*lip));
        color+=vec3(.033,.041,.042)*(1.-dark)*N.z;
        if(N.z>.27 && local.z>3.){
            float plate=step(abs(local.x),6.621)*smoothstep(-13.47,-8.73,local.y);
            float glancing=1.-smoothstep(.06,.563,nv);
            if(stage==28.){
                color+=(.161+.122*glancing)*plate*vec3(1.04,.958,.842)*(.924+.162*fleck+.205*scuff);
            }
        }
        if(stage==28.){
            if(N.z>.27 && local.z>3.)color+=vec3(.033,.018,.004);
            float directFace=1.-smoothstep(-11.73,-5.106,local.y);
            color+=vec3(.042,.019,.006)*smoothstep(.34,.74,y)*directFace*deck;
            float front=max(.0,-N.y)*smoothstep(-7.,-2.346,local.z);
            float hood=(1.-smoothstep(1.654,3.419,local.z))*smoothstep(-4.18,-1.672,local.z);
            float battens=max(.0,-N.y)*smoothstep(.51,.744,y);
            color*=vec3(1.)-deck*vec3(.249,.191,.147)*front*hood;
            color*=1.-deck*.071*battens;
            float shadeHood=smoothstep(-1.341,1.553,-local.x-.443*local.z-4.711)*deck;
            color*=mix(vec3(1.),vec3(.868,.906,.921),shadeHood);
            if(local.z< -7.87 && role==4)color*=.763;
            float shade=smoothstep(3.98,10.58,altitude);
            float visor=smoothstep(.5,.89,-N.y)*(1.-smoothstep(1.78,2.07,local.z));
            color*=1.-.181*visor*shade;
            float penumbra=1.-smoothstep(-4.36,-1.61,local.y);
            float cabinShade=smoothstep(15.61,16.354,abs(local.x))*(1.-smoothstep(19.38,19.76,abs(local.x)));
            if(local.z<.316 && local.z> -3.67 && abs(local.y)>13.44){
                color=mix(color,color*.781+vec3(.161,.142,.134),penumbra*cabinShade*.658);
            }
            if(role==6)color*=.404;
            float apronShade=smoothstep(.36,.953,-N.y)*(1.-smoothstep(1.95,3.19,local.z));
            if(local.z> -1.7 && local.z<1.86 && role==1){
                color*=mix(vec3(1.),vec3(.89,.911,.942),apronShade*(1.-deck));
            }
            if(N.z>.392 && local.z>3.686 && local.y< -10.9 && abs(local.x)<5.63){
                color=mix(color,base*.897+vec3(.01,.027,.038),.66);
            }
            color*=1.-.103*shade*smoothstep(11.972,14.983,abs(local.x))*(1.-smoothstep(.54,.88,N.z));
            if(local.z>3. && abs(local.x)<5.54 && N.z>.36){
                float flecks=visibility*(random1(local.xy*vec2(1.32,6.316))-.5);
                color*=.947+.089*flecks;
            }
        }
        color+=visibility*(.034*fleck+.023*scuff-.016*etched);
        if(stage==15.){
            float facia=1.-smoothstep(-13.,-7.,local.y);
            float cover=1.-smoothstep(1.34,4.295,local.z);
            color*=vec3(1.005,.984,.944);
            color+=vec3(.073,.061,.053)*facia*smoothstep(.053,.74,y);
            color*=1.-facia*cover*.083;
            float shadow=smoothstep(7.4,13.916,abs(local.x));
            color*=1.-shadow*.104;
            color*=mix(vec3(1.),vec3(.815,.861,.887),max(.0,-N.y)*smoothstep(.5,.75,y));
            color+=.037*visibility*random1(panel*.921);
            if(local.y< -10.971 && abs(local.x)<5.6 && local.z>4.02)color*=vec3(.53,.58,.622);
            if(abs(local.x)>8.51 && local.z<2.6)color+=vec3(.03,.033,.035);
        }
        if(local.z< -3.31)color*=1.11;
        if(stage==28.){
            float under=1.-smoothstep(-6.4,-1.18,local.z);
            color+=under*vec3(.091,.057,.04)*boost;
            float underLip=smoothstep(-9.406,-9.017,local.z)*(1.-smoothstep(-8.036,-7.9,local.z));
            if(role==4)color=mix(color,vec3(.226,.209,.19)+.24*color,underLip*.66);
            color+=under*(.021+.096*color)*(.7+.3*max(.0,-N.z));
        }
    }
    // Brushed edges and heat discolouration around the exposed guide rings.
    if(role==0 && abs(local.x)>11.2 && abs(local.x)<18.2 && local.z>3.3){
        float vertical=smoothstep(.36,.831,1.-abs(N.z));
        color+=vec3(.112,.108,.097)*vertical*pow(max(.0,dot(N,H)),34.)+.081*tileC.b*visibility;
    }
    if(stage==10. && role==6 && abs(local.x)<7.1)color*=.424;
    if(stage==8. && local.z> -4.6 && local.z<3.64){
        color+=vec3(.071,.079,.082)*max(.0,-N.y);
    }
    if(remote>.5){
        color=color*.78+.041;
        if(N.z<-.29)color*=.802;
    }
    color*=1.+dirt;
    vec3 j=abs(local)-vec3(17.36,12.27,4.99);
    j.x=max(0.,abs(j.x)-.91);
    j.z=local.z+5.67;
    vec3 warm=vec3(1.,.394,.186)*fire/(1.+dot(j,j)*.62);
    color+=warm*(.106+.569*max(0.,-N.z))*(1.-.38*y);
    hit=vec4(mix(max(vec3(.013,.019,.023),color),sky,haze),range);
}

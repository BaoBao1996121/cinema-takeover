in vec3 point,normal,diffuse;
flat in int role;
in vec2 uv;
uniform sampler2D fabric,grain;
uniform sampler3D setCells,setLight;
uniform vec4 setGrid;
uniform float setPower,daylight;
vec3 localLight(vec3 C){
    vec3 p=(point-setGrid.xyz)*setGrid.w;
    ivec3 block=ivec3(floor(p*.125));
    ivec3 shape=textureSize(setCells,0);
    if(any(lessThan(block,ivec3(0))) || any(greaterThanEqual(block,shape)))return C;
    vec4 entry=texelFetch(setCells,block,0);
    if(entry.a<.5)return C;
    // Integer brick positions with one receiver-cell guard at each end.
    vec3 t=floor(entry.xyz*255.+.5)*10.+p-vec3(block)*8.+1.5;
    vec4 flux=(textureLod(setLight,t/vec3(textureSize(setLight,0)),0.)-128./255.)/vec4(1.48,1.48,8.,8.);
    float delta=mix(flux.x,flux.y,smoothstep(.105,.787,daylight));
    vec3 colorBias=vec3(flux.z,-.442*flux.z-.214*flux.w,flux.w);
    vec3 add=delta+colorBias;
    return C+max(-C*.627,add)*setPower*.774;
}
uniform float secs,diagnostic,windSide,beam,skyLamp;
uniform vec3 eye,opticalAxis;
uniform vec2 cutBlend;
out vec4 shade;
float field(vec3 p,float k){
    vec2 t=vec2(p.z*.66+p.x,p.y+p.x*.301-p.z*.49);
    return texture(grain,t*k/1024.).x;
}
float noise(vec2 st){
    vec2 w=floor(st),v=fract(st);
    v=v*v*(3.-2.*v);
    vec2 ac=(w+.5)/1024.;
    vec4 r=textureGather(grain,ac,0);
    return mix(mix(r.w,r.z,v.x),mix(r.x,r.y,v.x),v.y);
}
float strip(float x,float a,float b){return 1.-smoothstep(a,b,abs(x));}
vec3 glint(vec3 ray){
    float top=strip(ray.z+.012, .04,.39)*smoothstep(.714,.93,ray.y);
    float horizontal=strip(ray.y-.244,.01,.19);
    float screen=.65*smoothstep(.65,.967,-ray.x)*strip(ray.y,.0,.483);
    horizontal*=smoothstep(.39,.864,max(-ray.z,ray.x));
    return vec3(.893,.962,1.)*(top+horizontal)+vec3(.29,.475,.573)*screen;
}
vec3 windowFor(vec3 p,vec3 d,float side){
    // The sky, guide beams and inner pane use three different depths.
    // Time is on the film clock. A new viewing direction changes the
    // projected separation between the pane and the beams.
    float ns=secs*24.+29791.;
    float horizon=d.y+.089;
    float raySky=noise(d.xz*4.138+vec2(horizon*13.782,secs*.192));
    float breakup=noise(d.xy*16.707+vec2(.0,secs*1.565));
    float spread=noise(d.xy*53.717+vec2(.0,secs*3.81));
    float high=smoothstep(-.16,.296,horizon+.036*raySky);
    vec3 clouds=mix(vec3(.791,.809,.838),vec3(.434,.592,.786),high);
    clouds+=.085*raySky+.037*breakup+.014*spread;
    float rear=1.-smoothstep(-194.,-174.,p.z);
    float v=max(.165,abs(rear>.5?d.z:d.x));
    vec3 b=p+18.7*d/v;
    vec3 next=p+48.1*d/v;
    float cx=rear>.5?b.x+238.:b.z;
    float sx=rear>.5?next.x+278.:next.z;
    float shift=ns-30080.614;
    // Position marks on the two photographed runs. Motion is continuous
    // between the marks. The hidden stretch is a reconstruction.
    float q1=mod(shift+25.74,51.78)-25.74;
    float q2=mod(ns-30167.773+9.882,20.07)-9.882;
    if(ns>30154. && ns<30177.)q2=ns-30167.773;
    if(ns>30197.)q2=ns-30187.846;
    float phase=side>45.5?q2:q1;
    float railY=b.y-22.35+phase*14.77+cx*.016;
    float mid=strip(railY,22.,33.17);
    float bottom=strip(railY+18.115,2.1,5.77);
    float seam=strip(railY+7.331,1.371,4.663);
    float louvre=strip(railY-33.344,3.312,8.457)+strip(railY-49.23,4.931,10.767);
    float foot=noise(vec2(cx*.022,railY*.289));
    vec3 beamColor=vec3(.236,.294,.336)+vec3(.067,.079,.069)*foot;
    beamColor+=smoothstep(-8.,19.,railY)*.071-.047*seam-.09*bottom;
    float band=strip(railY-25.77,.78,4.37);
    beamColor+=vec3(.283,.237,.188)*band;
    float gate=strip(mod(sx+17.,115.)-57.5,2.71,5.11);
    float rail=strip(mod(sx+29.,115.)-57.5,.571,1.946);
    vec3 col=clouds;
    col+=.065*strip(horizon,.043,.119)*raySky;
    col*=1.-(.09*gate+.046*rail)*(1.-.85*rear);
    if(rear>.5 && (side==44.||side==46.)){
        vec3 sunny=clouds*vec3(.846,.814,.761)+vec3(.232,.188,.134);
        sunny+=vec3(.109,.103,.091)*(1.-smoothstep(-13.,23.,b.y));
        float shade=strip(railY-52.124,2.142,8.167);
        col=mix(sunny,beamColor,mid);
        col=mix(col,beamColor*.892,.531*louvre+.101*shade);
        col+=vec3(.178,.13,.071)*strip(railY-26.,2.61,6.12);
    }else{
        float t=p.y+129.5*secs+.132*cx+d.y*125.;
        float passing=strip(mod(t+11.,267.)-133.,23.,32.641);
        float launch=strip(mod(t-27.,267.)-133.,2.862,5.848);
        col=mix(col,beamColor,.762*passing+.182*launch);
        col*=.76+.23*skyLamp;
    }
    float rim=max(abs(uv.x-.5),abs(uv.y-.5))*2.;
    float frame=1.-.42*smoothstep(.877,1.,rim);
    float tint=.5+.5*noise(vec2(uv.x*681.61,uv.y*4.32));
    return max(vec3(.018),col*frame*(.966+.039*tint));
}
vec3 windowColor(vec3 p,vec3 d){
    vec3 a=windowFor(p,d,windSide);
    if(cutBlend.y>.0001)a=mix(a,windowFor(p,d,cutBlend.x),cutBlend.y);
    return a;
}
void main(){
    vec3 V=normalize(eye-point);
    vec3 N=normalize(normal);
    if(dot(V,N)<0.)N=-N;
    float z=max(.05,dot(point-eye,opticalAxis));
    if(role==68){
        float corners=length(max(abs(uv*2.-1.)-vec2(.915,.867),.0)*vec2(1.,.647));
        if(corners>.083)discard;
    }
    vec3 key=normalize(vec3(-.641,.562,.544));
    vec3 w=normalize(vec3(-.589,.356,-.721));
    float cosine=max(dot(N,key),.0);
    float raised=max(.0,dot(vec3(-.068,.783,-.513),N));
    float nv=max(.0,dot(V,N));
    float border=pow(1.-nv,3.);
    float speck=field(point,4.662)-.5;
    float variation=field(point,.273)-.5;
    float wave=field(point,.079);
    float metal=role==60 ||role==64 ||role==71?1.:.0;
    float textile=role==63||role==69||role==70?1.:.0;
    float spec=pow(max(.0,dot(N,normalize(V+key))),24.);
    float hard=pow(max(.0,dot(N,normalize(V+w))),94.);
    float span=pow(max(.0,dot(N,normalize(V+vec3(.761,.517,-.387)))),33.);
    float nearSun=clamp(.679+.321*wave+.047*variation,.0,1.)*(.173+.827*smoothstep(-98.,8.,point.y));

    float low=smoothstep(-114.,-78.,point.y);
    float front=1.-smoothstep(62.,184.,point.z);
    vec3 incident=vec3(.327,.36,.403)+vec3(.249,.263,.261)*cosine+vec3(.229,.221,.207)*raised;
    float portal=smoothstep(149.,233.,-point.x)*smoothstep(-90.,35.,point.y);
    float sd=smoothstep(154.,222.,point.x);
    incident+=portal*vec3(.174,.191,.214)+sd*vec3(.116,.119,.131);
    incident*=.749+.222*low+.088*smoothstep(-8.,63.,point.y);
    float overhead=strip((point.x+point.z*.773)-124.,42.,131.)*smoothstep(-104.,31.,point.y);
    float hood=1.-smoothstep(2.,14.,-point.y);
    float flash=daylight*(.628+.235*wave)*(.091+.918*hood)+beam*(.155+.191*overhead);
    incident+=vec3(.561,.573,.597)*flash*(.32+.68*max(max(.0,dot(N,w)),sd));
    incident+=vec3(.067,.119,.154)*nearSun*raised;
    vec3 reflection=glint(reflect(-V,N));
    vec3 base=diffuse;
    if(role==66||role==67)base=texture(fabric,uv,-.281).rgb*diffuse;
    float chamber=(.852+.043*front+.068*wave+.047*variation);
    vec3 C=base*incident*chamber;
    if(role==66){
        C=base*min(vec3(1.43),vec3(.37)+incident*.786)*chamber;
        C+=.021*spec+.01*speck;
    }else if(role==67){
        float scan=sin(uv.y*319.379)*.011;
        float line=strip(fract(uv.y+secs*.173)-.5,.003,.057);
        C=base*vec3(.953,1.04,1.06)+vec3(.0,.015,.02)*(line+speck);
        C+=scan+.039*reflection+.036*border;
    }else if(role==65 || role==72){
        float phase=sin(secs*9.141+floor(point.x)*71.718+floor(point.z)*9.817);
        float pulse=role==65?.912+phase*.148:1.;
        if(role==65 && diffuse.r>diffuse.b*1.4)pulse*=.831+.344*smoothstep(-.39,.56,phase);
        C=diffuse*pulse*(role==72?1.11:1.414);
        if(role==72 && point.x>211.){
            C*=.665+daylight*.63;
            // Louvres shade the lamp at the far end of the suit rack.
            C*=mix(.42,1.,smoothstep(-121.,-92.,point.z));
        }
        if(role==65)C+=.054*border;
    }else if(role==68){
        C=windowColor(point,-V)+.031*reflection+.067*border+.026*speck;
    }else if(role==71){
        C*=.581;
        C+=reflection*.214+vec3(.175,.24,.268)*border;
        C+=vec3(.707,.782,.809)*(.334*hard+.224*spec+.171*span);
        C+=.0067*variation+.008*speck;
    }else{
        float star=hard*(.029+.291*metal)+spec*(.042+.148*metal)+span*(.014+.097*metal);
        vec3 sharp=(reflection*(.035+.134*metal)+vec3(.831,.904,.972)*star)*(.565+.561*nearSun);
        if(role==62 || role==69)sharp*=.172;
        C+=sharp;
        C+=vec3(.423,.529,.591)*(.074+.119*metal)*border*(.295+.705*nearSun);
        C+=.009*variation+.009*speck;
        if(role==64)C+=reflection*.112+hard*.201;
        if(textile>.5){
            vec2 cloth=(point.xy+point.z*vec2(.551,.891))*(role==69?4.869:2.95);
            vec2 fade=1.-smoothstep(vec2(.183),vec2(.662),abs(fwidth(cloth)));
            float stitch=dot(sin(cloth*6.28318),fade);
            C*=.981+.044*stitch+.105*speck;
        }
        if(role==73){
            vec2 q=point.xz;
            vec2 p=vec2(q.x+q.y,q.y-q.x)*.672;
            float rib=1.-smoothstep(.152,.226,length((fract(p)-.5)*vec2(1.,2.31)));
            C*=.841+.033*variation+.077*rib;
            C+=.046*reflection*wave;
        }
        if(role==60 || role==61){
            float edge=length(fwidth(N));
            float scuff=smoothstep(.131,.622,edge)*smoothstep(.015,.44,speck+.176*variation);
            C+=scuff*vec3(.129,.119,.098);
        }
    }
    if(role!=68&&role!=65&&role!=72){
        float aisleShade=strip(point.z+117.,11.,44.);
        float rearShadow=1.-.331*aisleShade*(1.-smoothstep(1.,16.,point.y));
        float lower=1.-.251*smoothstep(1.1,25.27,-point.y);
        float warmth=smoothstep(134.,218.,point.x)*(.247+.753*daylight);
        float tint=1.-.071*warmth;
        C*=vec3(1.011,1.,tint)*(.836+.193*hood*daylight)*rearShadow*lower;
        if(role==67)C*=1.236;
        if(role==60 || role==64){
            float grit=noise(point.xz*.791+point.y*.197);
            C*=.93+.175*grit;
        }
    }
    // Cool diffuse spill from the aft pressure window on framing,
    // reveal and the forward side of the equipment rack.
    if(role!=68 && role!=67 && role!=72 && role!=65){
        float jamb=smoothstep(166.,209.,-point.z)*smoothstep(118.,197.,-point.x);
        float port=smoothstep(232.,279.,-point.x)*smoothstep(87.,172.,-point.z);
        float bleed=max(jamb,port)*smoothstep(-37.,21.,point.y)*(.579+.421*skyLamp);
        C+=vec3(.216,.223,.231)*bleed*(.676+.61*nv);
        float aisle=1.-smoothstep(-2.,58.,abs(point.y+11.));
        if(point.z>252.)C+=vec3(.029,.041,.05)*aisle;
    }
    if(setPower>.001 && role!=65 && role!=67 && role!=68 && role!=72)C=localLight(C);
    if(diagnostic>.5)C=vec3(.442,.499,.511)*(.484+.407*cosine+.327*raised)+.048*spec;
    shade=vec4(max(vec3(.0),C),z);
}

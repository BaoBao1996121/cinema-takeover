in vec3 point,world,normal,tint,object;
in vec2 uv;
flat in int role;
uniform vec3 eye,sun;
uniform float maquette,clock,stage,sourceFrame,altitude,glare,boost;
uniform sampler2D grain,permanent,traffic,signage;
uniform mat4 stationSpace,roadSpace;
out vec4 hit;
float sat(float x){return clamp(x,.0,1.);}
float lum(vec3 x){return dot(x,vec3(.216,.715,.069));}
float grit(vec2 xy){return textureLod(grain,xy/1024.,.0).r;}
float spatter(vec2 q){
    return .364*grit(q)+.276*grit(q*2.1)+.184*grit(q*4.27)+.117*grit(q*8.79)+.059*grit(q*16.4);
}
float joint(vec2 p,float thickness){
    vec2 x=abs(fract(p+.5)-.5);
    vec2 w=max(fwidth(p),.00001);
    vec2 nearLine=1.-smoothstep(vec2(.0),w+thickness,x);
    return dot(nearLine,clamp(thickness*2./w,.0,1.));
}
float shadow(sampler2D m,mat4 basis,vec3 n,float precisionM){
    vec3 q=(basis*vec4(world+n*(precisionM*.71)+sun*(precisionM*.621),1.)).xyz*.5+.5;
    float radius=max(max(abs(q.x-.5),abs(q.y-.5)),abs(q.z-.5));
    if(radius>.5)return 1.;
    float fade=1.-smoothstep(.466,.496,radius);
    float texel=1./textureSize(m,0).x;
    vec2 f=fract(q.xy/texel-.5);
    vec4 s=textureGather(m,q.xy,0);
    vec4 v=step(vec4(q.z-.000032),s);
    float b=mix(mix(v.w,v.z,f.x),mix(v.x,v.y,f.x),f.y);
    if(b>.0001&&b<.9999){
        vec4 ring=textureGather(m,q.xy+vec2(.54,-.47)*texel,0);
        b=mix(b,.25*dot(step(vec4(q.z-.000042),ring),vec4(1.)),.34);
    }
    return mix(1.,b,fade);
}
float grill(vec2 p){
    vec2 h=fwidth(p);
    vec2 keep=1.-smoothstep(vec2(.0),.103+h,abs(fract(p+.5)-.5));
    keep*=clamp(.189/max(h,.0001),0.,1.);
    return sat(keep.x+keep.y);
}
vec3 pavement(vec3 albedo,vec2 xy){
    vec2 v=xy*.109;
    vec2 tire=xy*vec2(2.731,.0781);
    float tireWear=spatter(tire);
    float mark=spatter(xy*.587);
    float mask=spatter(v);
    float lines=joint(xy*vec2(.494,.333),.0049);
    float slab=grit(floor(xy*vec2(.494,.333))+.5);
    float rough=grit(xy*48.71);
    float pits=smoothstep(.714,.847,mark);
    float tires=.19*(tireWear-.5)+.246*(mark-.5);
    float shade=.858+tires*1.306+.29*(mask-.5)+.106*slab+.137*rough+.094*pits;
    vec3 deck=albedo*shade-.075*lines;
    if(stage==15.){
        float streaks=spatter(xy*vec2(5.77,.68));
        float grit=spatter(xy*vec2(3.831,4.223));
        float wear=smoothstep(.42,.59,spatter(xy*vec2(.859,.416)));
        deck+=vec3(.131,.119,.102)*((.273+wear)*(.67*(grit-.48)+.94*(streaks-.488))+.19);
        float track=1.-smoothstep(.12,.498,abs(fract(xy.x*.414)-.43));
        deck*=1.-.146*track*wear;
    }
    if(abs(xy.x-1.79)<6.1){
        float marks=abs(fract((xy.x+.71)*.487)-.5);
        float mark=1.-smoothstep(.038,.173,abs(marks-.242));
        deck*=1.-.184*mark*sat(.864+.83*(mask-.461)+.72*(tireWear-.471));
    }
    if(stage==28.){
        // Recessed guide channels and wheel streaks on the cleared slipway.
        float x=abs(xy.x);
        float side=1.-smoothstep(4.,5.942,x);
        float rail=1.-smoothstep(.038,.086,abs(x-2.74));
        float black=1.-smoothstep(.071,.214,abs(x-2.861));
        float scratch=1.-smoothstep(.143,.457,abs(x-2.889));
        float trace=grit(vec2(x*27.947,xy.y*.676));
        deck*=1.-.24*scratch*trace-.27*black;
        deck+=.116*rail;
        deck+=vec3(.11,.082,.058)*side;
    }
    return deck;
}
void main(){
    vec3 P=eye-point;
    float distance=length(P);
    vec3 V=P/max(.001,distance);
    vec3 n=normalize(normal);
    n=dot(n,V)<.0?-n:n;
    vec3 reflectV=reflect(-V,n);
    float nv=sat(dot(n,V));
    float edge=pow(1.-nv,3.7);
    vec3 H=normalize(sun+V);
    float key=max(.0,dot(n,sun));
    float vis=shadow(permanent,stationSpace,n,.048)*shadow(traffic,roadSpace,n,.026);
    float facing=sat(dot(n,H));
    bool moving=role>=40;
    bool street=role==24||role==29;
    vec3 surface=moving?object:world;
    vec3 w=abs(n);
    vec2 plane=(w.z>w.x && w.z>w.y)?surface.xy:(w.x>w.y?surface.yz:surface.xz);
    vec2 d=fwidth(plane);
    float near=1.-smoothstep(.084,.627,max(d.x,d.y));
    float scale=max(.00004,length(d));
    float fog=1.-exp(-.000347*distance);
    if(stage==15.)fog=1.-exp(-max(.0,distance-13.)*.00241);
    if(stage==28.)fog=1.-exp(-.00132*distance);
    float low=max(.0,-2.056-world.z);
    float recess=exp(-low*.364);
    float wrapping=sat(.56+.44*max(-.71,n.z));
    float base=clamp(.486+.153*n.z+.068*wrapping,.356,.717);
    float warm=stage==15.?.532:.628;
    float ambient=stage==15.?.946:1.;
    vec3 bounce=vec3(.774,.883,.962)*base*ambient;
    if(stage==15.)bounce*=vec3(.921,.956,.996);
    vec3 direct=vec3(1.06,1.018,.888)*warm*sqrt(key);
    vec3 sky=mix(vec3(.769,.817,.806),vec3(.429,.592,.699),smoothstep(-.283,.773,reflectV.z));
    float gloss=.084,spark=54.,graininess=.068,metal=.02;
    vec3 color=tint;
    if(role==21||role==42){
        gloss=.151;spark=108.;metal=.54;graininess=.091;
    }else if(role==22||role==43){
        gloss=.346;spark=155.;metal=.471;graininess=.022;
    }else if(role==24){
        gloss=.038;spark=36.;graininess=.032;
        color=pavement(tint,world.xy);
    }else if(role==25){
        float coverage=grill(uv);
        float threshold=grit(gl_FragCoord.xy+.5);
        if(coverage<.346 && threshold>.148)discard;
        color=mix(vec3(.46,.484,.47),tint,coverage);
        gloss=.077;
    }else if(role==26||role==40){
        gloss=.113;spark=86.;graininess=.035;
    }else if(role==27){
        float width=plane.x*9.82;
        float rim=smoothstep(.115,.222,fract(width))*(1.-smoothstep(.619,.788,fract(width)));
        color*=.84+.136*rim+.16*n.z;
        gloss=.12;spark=82.;
    }else if(role==28||role==44){
        gloss=.027;spark=23.;graininess=.05;
    }else if(role==29){
        float wear=grit(plane*17.)*.416+.584*spatter(plane*4.5);
        color*=.83+.21*wear;
        if(wear<.189)discard;
        gloss=.05;
    }else if(role==31||role==45){
        color=texture(signage,uv,-.34).rgb;
        gloss=.071;spark=63.;graininess=.026;
    }else if(role==35){
        vec2 track=vec2(plane.x*5.7,plane.y*2.62);
        float rib=joint(track,.064);
        color*=1.-.178*rib;
    }else if(role==36){
        float hole=smoothstep(.181,.227,length(fract(plane*8.47)-.5));
        color*=.513+.465*hole;
    }else if(role==38){
        color*=.467;
        gloss=.023;graininess=.011;
    }else if(role>=50){
        gloss=.046;spark=26.;graininess=.021;
    }
    if(maquette>.5){
        vec3 gray=vec3(.78,.785,.773)*(base+.126+.473*sqrt(key)*vis)*recess;
        hit=vec4(gray,distance);
        return;
    }
    float exposed=pow(facing,spark)*vis;
    vec3 patina=vec3(.0);
    if(near>.01 && !street && !moving){
        float wash=spatter(plane*1.438);
        float scuffs=grit(plane*12.961);
        float rust=sat(.53+1.64*(spatter(plane*vec2(7.141,.43))-.46));
        float drip=spatter(plane*vec2(12.94,.863));
        float paint=joint(plane*vec2(.961,1.211),.0058);
        float bolt=joint(plane*vec2(4.33,.9),.0077);
        float pepper=.122*(wash-.53)+.072*(drip-.54)+.086*(scuffs-.5);
        patina=vec3(pepper-.048*paint-.028*bolt)+vec3(.099,.023,-.041)*(.493-rust)*wash;
        patina*=.536+.427*lum(color);
        vec2 dist=abs(uv-.5);
        vec2 screen=fwidth(uv);
        vec2 outline=smoothstep(.5-1.24*screen,.501+screen,dist);
        float rolled=max(outline.x,outline.y);
        if(role!=25 && role!=31 && role!=35)patina+=.049*rolled;
    }
    float roughness=(grit(plane*29.513)-.513)*graininess;
    color=max(vec3(.012),color+near*(patina+roughness));
    vec3 result=color*(bounce+direct*vis);
    float nickel=.028+.15*metal;
    result+=nickel*sky*(.61+edge)*(.213+.787*vis);
    result+=vec3(1.,.963,.893)*gloss*exposed;
    if(role==22||role==43){
        float stripe=reflectV.z*.6+reflectV.x*.23;
        float light=smoothstep(-.235,.08,stripe)*(.673+.327*edge);
        float frame=.74+.26*sat(1.81*cos(4.28*reflectV.x+3.64*reflectV.y));
        result=mix(result,sky*frame,.036+.414*light+.238*edge);
    }
    if(role==23 || role==46)result+=tint*1.13;
    if(role==34)result+=tint*(.573+.47*sin(13.16*clock+world.x));
    float seam=smoothstep(-.013,.106,world.z+2.05);
    if(!street && w.z<.76)result*=.821+.179*seam;
    if(stage==15.){
        // Sky entering the side of the space between the buttresses and
        // guard tower. The forecourt itself stays in the gantry shadow.
        float outer=smoothstep(15.,29.,world.x);
        float canopy=smoothstep(18.,34.,world.y)*.71;
        float a=max(outer,canopy);
        vec3 fill=vec3(.877,.907,.933)*(.29+.064*n.z+.152*max(.0,-n.y));
        result+=a*fill*(.468+.53*color)*(.71-.51*vis);
        if(street || role==20 || role==27 || role==26){
            float road=smoothstep(-42.,-26.,world.y)*(1.-smoothstep(-21.,-14.7,world.y));
            float spot=smoothstep(.47,.887,spatter(world.xy*.127+14.2));
            result=mix(result,result+.124*color*road,1.-vis);
            result+=.095*spot*vec3(1.094,1.01,.838);
        }
        if(world.x>22. && world.x<32. && world.y< -23. && world.y> -30. && world.z> -2.){
            result+=color*.124;
        }
        if(street){
            float cloud=smoothstep(.274,.526,spatter(world.xy*.073+vec2(7.554,27.846)));
            float shadow=1.-smoothstep(.13,1.22,world.x+world.y+33.);
            result*=1.-.173*cloud-.046*shadow;
            float haze=smoothstep(-41.83,-25.01,world.y);
            result*=1.-.312*(1.-haze);
            float path=1.-smoothstep(3.,8.,abs(world.x+6.16));
            float shadeBeam=1.-smoothstep(.159,1.308,abs(world.x+world.y*.204+1.13));
            result+=vec3(.056,.049,.041)*haze;
            result*=1.-.33*path*shadeBeam;
            float dapple=spatter(world.xy*vec2(.485,.263));
            result+=.296*(dapple-.465);
        }
        if(world.x< -10. && world.y< -18.8 && world.y> -30. && world.z< -1.8){
            float sunspot=smoothstep(-30.,-25.43,world.y)*(1.-smoothstep(-15.,-9.6,world.x));
            result+=vec3(.128,.118,.105)*sunspot;
        }
        if(world.z> -1.9 && world.x>24. && world.x<44.){
            float litSide=1.-smoothstep(-27.,-25.,world.y);
            float metalRise=smoothstep(1.87,4.917,world.z);
            float gray=dot(result,vec3(.29,.61,.1));
            float stairwell=smoothstep(27.41,32.017,world.x)*(1.-smoothstep(42.84,49.4,world.x));
            float window=smoothstep(-.214,.461,-n.y)*.5+.5;
            float face=litSide*metalRise*window;
            result*=1.-.413*metalRise*stairwell*(1.-litSide);
            result+=(color*vec3(.198,.167,.149)+vec3(.042,.026,.021))*face*max(.0,gray*1.273);
            if(world.z>3.819 && world.z<5.652 && world.y< -26.06 && world.x<30.13 && role==22)result*=.318;
            if(world.z<3.851 && world.y< -25.85 && world.x<30.21 && role==27)result+=vec3(.193,.174,.148);
        }
        if(world.z>7. && world.y>34.){
            result=mix(result,vec3(.53,.63,.67),.203);
        }
    }
    if(stage==28. && (abs(world.x)>24. || world.y>30.)){
        float range=smoothstep(20.,93.,distance);
        result=mix(result,vec3(.591,.541,.525),.135*range);
    }
    if(stage==28. && world.y>26.){
        result=mix(result,vec3(.112,.202,.251),.336);
    }
    if(stage==28. && !street){
        // Shadow cast by the rear shaft on the decoupling plate. The
        // closest surface is in the shoe's local frame, anchored to its slide.
        float well=1.-smoothstep(12.87,24.,abs(world.x));
        float north=smoothstep(25.,39.,world.y);
        float carriage=1.-smoothstep(6.96,9.761,abs(world.y));
        float baffle=1.-smoothstep(-8.,-6.73,object.z);
        result*=1.-.265*well*carriage*baffle;
        result*=1.-.266*well*north;
        if(world.z>5. && abs(world.x)>27. && world.y<10.){
            float edge=smoothstep(.665,.99,abs(n.x));
            result+=vec3(.069,.068,.063)*(.368+.632*edge);
        }
    }
    if(stage==28. && street){
        float x=abs(world.x);
        float penumbra=spatter(world.xy*.431);
        float roll=1.-smoothstep(3.1,9.,x);
        float run=spatter(world.xy*vec2(2.717,.481));
        float shadow=smoothstep(.536,.643,penumbra)*.241+smoothstep(.516,.636,run)*.133;
        float castShadow=1.-smoothstep(.063,.281,abs(fract((world.y+.65*world.x)*.184)-.5));
        result*=.96-.648*shadow-.169*castShadow;
        result+=vec3(.061,.048,.032)*roll;
        result+=vec3(.142,.081,.053)*smoothstep(12.,22.,x);
        float gantry=spatter(world.xy*vec2(.219,.766));
        float line=abs(fract((world.y+world.x*.673)*.232)-.5);
        float beam=1.-smoothstep(.018,.106,line);
        line=abs(fract((world.y-world.x*.673)*.232)-.5);
        beam+=1.-smoothstep(.018,.106,line);
        result*=1.-.231*beam*roll*smoothstep(.314,.564,gantry);
    }
    if(stage==15.){
        float spot=smoothstep(.126,.823,spatter(world.xy*.572+3.61));
        float sunbar=smoothstep(.073,.42,n.z)*(.293+.707*vis);
        float roads=1.-smoothstep(-1.71,1.16,world.z);
        result*=vec3(1.013,1.001,1.018);
        result+=vec3(.148,.127,.096)*spot*(.381+.619*sunbar)*roads;
        if(world.x>20. && world.y> -4. && world.z>6.1)result+=vec3(.119,.102,.074)*smoothstep(.17,.76,lum(color));
        fog*=.681;
        result+=vec3(.034,.032,.026)*smoothstep(.17,.64,lum(color))*(1.-smoothstep(.682,.93,lum(result)));
        if(world.x>21. && world.z<1.)result*=.929;
        if(world.x>27. && world.y< -24. && world.z>4.14){
            float abscissa=smoothstep(29.17,33.627,world.x);
            result*=1.-.163*abscissa;
        }
    }
    if(stage==28. && world.z>116. && abs(world.x)>41.){
        float overhead=smoothstep(103.,158.,world.z);
        result*=1.-.326*overhead;
        fog*=.701;
    }
    result*=recess;
    float rim=boost*exp(-.037*abs(point.z+5.))*.086;
    result+=vec3(1.,.429,.232)*rim;
    vec3 fogColor=stage==28.?vec3(.736,.823,.836):vec3(.611,.721,.772);
    hit=vec4(mix(result,fogColor,fog),distance);
}

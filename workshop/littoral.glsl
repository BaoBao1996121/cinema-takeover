uniform sampler2D inlet,marine;
const float water=-9.4;
const float scale=5184.;
const float coastTexel=1./2560.;
const float columnZ=971.;
vec3 land(vec2 xy,float level){
    vec2 q=xy/scale;
    float stretch=max(abs(q.x),abs(q.y));
    vec2 coord=1.-abs(mod(q+.5,2.)-1.);
    vec3 packedMap=textureLod(inlet,coord,level).rgb;
    // Lower the reclaimed waterfront in the repeated, distant hills.
    if(stretch>.5 && length(coord-.5)<.069){
        packedMap.r*=.67+.33*smoothstep(.039,.069,length(coord-.5));
    }
    return vec3((packedMap.r*255.-55.)*.5,packedMap.gb);
}
float topography(vec2 xy,float level){return max(.0,land(xy,level).x);}
vec3 marineDeck(vec2 xy){
    return textureLod(marine,clamp(.5+xy/3360.,.0,1.),.17).rgb;
}
float shadeLand(vec2 v){
    vec2 p=v+sun.xy*columnZ/max(.21,sun.z);
    vec3 seed=marineDeck(p);
    float field=fbm(vec3(p*.00413,26.72));
    float cloud=mix(smoothstep(.402,.562,field),seed.r,seed.b*.768);
    if(stage!=14.)cloud*=.42;
    return mix(1.074,.781,cloud);
}
float waterEdge(vec3 o,vec3 ray,float exact){
    // Boundary search for the first intersection of the view ray with
    // the terrain. The near plane lies above the highest surveyed ridge.
    float left=max(.0,(o.z-water-101.)/(-ray.z));
    float right=exact;
    float a=left;
    float t=left;
    float f=max(.0,o.z+left*ray.z-water);
    if(f<=.0)return .0;
    for(int j=0;j<14;j++){
        float r=topography(o.xy+t*ray.xy,.34);
        float dh=o.z+ray.z*t-water-r;
        if(dh<.02){
            right=t;left=a;
            if(r<.05)return exact;
            break;
        }
        a=t;t=min(exact,t+clamp(dh/(.454-ray.z),2.3,96.));
        if(j==13)left=a;
    }
    for(int i=0;i<6;i++){
        t=(left+right)*.5;
        float h=topography(o.xy+ray.xy*t,.0);
        if(o.z+t*ray.z-water<h)right=t;else left=t;
    }
    return (left+right)*.5;
}
vec3 forest(vec3 p,vec3 ray,vec3 fields,float t){
    float pitch=2.025;
    vec2 X=vec2(pitch,.0);
    float a=topography(p.xy-X,.0),b=topography(p.xy+X,.0);
    float c=topography(p.xy-X.yx,.0),d=topography(p.xy+X.yx,.0);
    vec3 n=normalize(vec3(a-b,c-d,pitch*2.));
    float s=max(dot(sun,n),.0);
    float slope=1.-n.z;
    float duff=fields.b;
    float trees=fields.g;
    float pebble=noiseAt(p*.537);

    float key=sat(.096+1.44*s);
    float face=sat((duff-.38)*2.271+.381*slope);
    vec3 soil=mix(vec3(.151,.169,.131),vec3(.449,.42,.331),face);
    vec3 leaves=mix(vec3(.03,.122,.098),vec3(.176,.238,.161),duff);
    vec3 color=mix(soil,leaves,smoothstep(.052,.39,trees));
    float soilDot=(1.-smoothstep(.125,.25,trees))*smoothstep(.41,.858,duff);
    color+=vec3(.135,.103,.068)*soilDot;
    color*=.56+.54*key+.096*pebble;
    float beach=1.-smoothstep(.782,3.73,fields.r);
    color=mix(color,vec3(.665,.611,.472)*(.838+.286*pebble),beach);
    color+=.067*(pebble-.489);
    color+=.027*(noiseAt(p*5.74)-.478);
    float harbour=length(p.xy-vec2(0.,26.));
    if(harbour<206.){
        float width=.182+length(fwidth(p.xy))*.095;
        float rim=1.-smoothstep(width,width+.873,abs(harbour-176.));
        vec2 tiling=fract(p.xy/8.25);
        float joint=clamp(1.-min(tiling.x,tiling.y)*35.,.0,1.);
        float slab=texture(grain,(floor(p.xy/8.25)+.5)/1024.).r;
        vec3 stone=vec3(.287,.302,.308)+.071*slab+.046*pebble-.039*joint+.296*rim;
        color=mix(color,stone,1.-smoothstep(182.,203.,harbour));
    }
    return color;
}
vec3 tide(vec3 p,vec3 ray,vec3 fields,float range){
    float depth=-fields.r;
    vec3 v=vec3(p.xy,clock*1.109);
    float waves=noiseAt(v*.318)+.413*noiseAt(v*1.617);
    vec2 choppy=vec2(noiseAt(v*.135),noiseAt(v.yzx*.258))-.5;
    vec3 N=normalize(vec3(choppy*.313,1.));
    float glare=pow(max(.0,dot(reflect(ray,N),sun)),87.);
    float fresnel=pow(1.-sat(dot(-ray,N)),4.);
    float foam=1.-smoothstep(.064,1.712,depth+.598*(waves-.486));
    float delta=noiseAt(p*.00647);
    float shallow=1.-smoothstep(.37,20.46,depth);
    vec3 ocean=mix(vec3(.073,.15,.209),vec3(.171,.279,.316),shallow);
    ocean+=vec3(.014,.031,.041)*delta;
    ocean+=.069*(waves-.693);
    ocean+=vec3(.68,.681,.679)*glare;
    ocean+=.631*fresnel*vec3(.462,.59,.67);
    return mix(ocean,vec3(.676,.688,.664),foam*sat(.691+.52*waves));
}
vec3 coast(vec3 origin,vec3 ray,vec3 sky,out float nearRange){
    nearRange=.0;
    if(ray.z>-.0003 || origin.z<water)return sky;
    float t=(origin.z-water)/-ray.z;
    if(t>37160.)return sky;
    float horizon=1.-smoothstep(.0,.069,-ray.z);
    float trans=exp(-.000141*t)*(1.-horizon);
    float distanceMix=smoothstep(.0,.41,trans);
    if(stage==10.||stage==12.)trans*=smoothstep(.05,.313,-ray.z);
    distanceMix*=smoothstep(.002,.145,trans);
    if(trans<.002)return sky;
    float first=waterEdge(origin,ray,t);
    vec3 p=origin+ray*first;
    float lod=clamp(log2(.000287*first),.0,3.42);
    vec3 chart=land(p.xy,lod);
    vec3 colour;
    if(chart.r>.121)colour=forest(p,ray,chart,first);
    else colour=tide(p,ray,chart,first);
    colour*=shadeLand(p.xy);
    vec3 farAir=mix(vec3(.594,.709,.753),sky,smoothstep(3800.,8756.,t));
    if(trans>.122)nearRange=first;
    if(all(lessThan(abs(p.xy),vec2(32.,18.))))nearRange=.0;
    return mix(sky,mix(farAir,colour,trans),distanceMix);
}

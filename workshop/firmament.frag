// Survey data represents optical depth and light at a high cloud bank.
// Directions outside the surveyed area are shaded from the same wind field.
in vec2 tc;
out vec4 result;
uniform vec3 forward,rdx,rdy,eye,sun;
uniform float altitude,clock,stage,sourceFrame;
uniform vec3 cloudEast,cloudNorth,cloudPivot,skyBase,skyTint;
uniform vec4 cloudRig;
uniform sampler2D survey,grain;
uniform sampler3D vol;
const float PI=3.141592653589793;
float sat(float v){return clamp(v,0.,1.);}
float noiseAt(vec3 p){return texture(vol,p/128.).r;}
float fbm(vec3 p){
    float x=noiseAt(p)*.446;
    x+=noiseAt(p*2.076+vec3(21.,1.,9.))*.252;
    x+=noiseAt(p*4.26+5.933)*.14;
    x+=noiseAt(p*8.94+17.3)*.083;
    x+=noiseAt(p*18.315-3.2)*.048;
    x+=noiseAt(p*37.37+8.751)*.031;
    return x;
}
vec3 airLight(vec3 ray){
    float h=sat(dot(ray,sun));
    float coeff=stage==8.?1.41:stage==12.?1.79:stage==14.?1.04:1.06;
    float origin=stage==8.?.27:stage==12.?.22:stage==14.?.2:.18;
    float x=dot(ray,cloudEast);
    float y=dot(ray,cloudNorth);
    float t=pow(sat((origin-x)*coeff),1.44);
    vec3 blue=skyBase+skyTint*t;
    float wrap=1.-smoothstep(-.8,-.03,y);
    vec3 anti=skyBase+skyTint*.25;
    blue=mix(blue,anti,wrap*.57);
    blue+=vec3(.117,.107,.091)*pow(h,10.)+vec3(.57,.531,.361)*pow(h,84.);
    blue+=vec3(4.7,4.1,3.09)*pow(h,13173.);
    float haze=exp(-sqrt(.00053+ray.z*ray.z)*(stage==28.?4.12:7.91));
    if(stage==28.){
        // Haze through the blue overhead opening, clear of the dock.
        blue+=vec3(.047,.056,.061)*smoothstep(.58,.95,ray.z);
    }
    if(stage==8.)blue-=vec3(.021,.009,.01);
    if(stage==10.||stage==12.)haze*=.29;
    if(stage==14.)blue-=vec3(.019,.016,.018);
    return mix(blue,vec3(.828,.868,.872),haze*.574);
}
vec2 domain(vec3 p){
    float x=dot(p,cloudEast),y=dot(p,cloudNorth);
    float u=.5+.5*x/(cloudRig.z*max(.001,length(vec2(y,p.z))));
    float v=(cloudRig.y-atan(p.z,y))/(cloudRig.y-cloudRig.x);
    return vec2(u,v);
}
vec3 lookUp(vec3 p){
    vec2 q=domain(p);
    // No wrapping from the pole to the other side of the chart.
    return textureLod(survey,clamp(q,0.,1.),.08).rgb;
}
vec3 summer(vec3 p,vec3 ray,vec3 sky,float dist){
    vec3 x=p*(stage==12.?.00337:.00298);
    float shift=noiseAt(x*.853);
    float boost=dot(ray,sun);
    vec3 chart=lookUp(p);
    if(stage>14.5)chart=vec3(0.);
    float valid=chart.b;
    float low=.51;
    if(stage==8.)low=.525;
    if(stage==10.)low=.512;
    if(stage==12.)low=.539;
    if(stage==14.)low=.503;
    if(stage==15.)low=.474;
    if(stage==28.)low=.533;
    float sig=dot(ray,cloudEast);
    if(stage==15.)low+=.19*smoothstep(-.51,.16,sig)*smoothstep(.34,.96,ray.z);
    if(stage==28.)low+=mix(-.267,.214,smoothstep(-.422,-.245,sig))*smoothstep(.32,.83,ray.z);
    if(stage==12.)low+=.043*smoothstep(.041,.283,sig)*(1.-smoothstep(.92,.96,ray.z));
    vec3 P=x+vec3(.21,.34,.12)*shift;
    P.z=P.z*.66+12.793;
    float fluffy=fbm(P)+.123*(noiseAt(x*.416)-.5);
    float outside=smoothstep(low-.028,low+.089,fluffy);
    float mask=smoothstep(.0,.987,valid)*smoothstep(160.,900.,dist);
    float field=chart.r;
    float measured=smoothstep(.698,.965,valid);
    float ripple=fluffy-.506;
    float tone=clamp((1.-measured)*9.16*min(.104,field)*min(1.,(1.-field)*3.78),.0,1.);
    field=sat(field+tone*1.171*ripple);
    field=smoothstep(.043,.968,field)*.681+.319*field;
    float body=mix(outside,field,mask);
    if(stage==8.){
        float overhead=1.-smoothstep(27996.,28009.,sourceFrame);
        // Main bank to the west. Above the car the centre of the
        // field opens into nearly clear blue sky between the cables.
        float clear=(1.-smoothstep(.084,.238,abs(sig)))*smoothstep(.64,.99,ray.z);
        body*=(.441+.551*overhead)*(1.-.533*clear);
    }
    if(stage==10.)body*=mix(.922,.817,smoothstep(28060.,28082.,sourceFrame));
    if(body<.004)return sky;
    float turbulence=0.;
    float detail=0.;
    float light=0.;
    vec3 z=p*.00925;
    float depth=max(1.2,min(2.3,.5*cloudRig.w/1000.));
    for(int i=0;i<5;i++){
        float d=(float(i)-2.)*.393;
        vec3 pt=z+depth*d*ray;
        float cotton=noiseAt(pt);
        float r=.47*cotton+.247*noiseAt(pt*2.297)+.148*noiseAt(pt*5.16+2.42)
            +.088*noiseAt(pt*10.554+17.2)+.047*noiseAt(pt*21.24-7.552);
        float slab=sat(1.-d*d+(r-.5)*2.71);
        float wrap=.614+(cotton-noiseAt(pt+sun*.451))*1.56;
        turbulence+=.2*(r-.5);
        light+=wrap*slab;
        detail+=slab;
    }
    float n=fbm(P+sun*.171);
    float brightness=.641+2.21*(fluffy-n)+.631*(.565-fluffy);
    brightness=mix(brightness,light/max(.01,detail),.31);
    float erosion=(turbulence*1.343+(noiseAt(z*6.612)-.5)*.06)*(1.-.723*mask);
    body=sat(body+erosion*min(1.,body*4.1));
    vec3 tint=mix(vec3(.549,.614,.643),vec3(1.006,1.,.963),sat(brightness));
    float amplitude=(116.+139.*chart.g)/255.;
    vec3 recorded=vec3(amplitude)+mix(vec3(-.041,.011,.032),vec3(.019,.009,-.013),smoothstep(.63,.855,amplitude));
    recorded+=clamp(.368*(brightness-.594)+.348*turbulence,-.28,.28)*(.224+.151*body);
    recorded*=.954;
    if(stage==14.)recorded*=vec3(.995,.991,.98);
    tint=mix(tint,recorded,mask);
    if(stage==8.||stage==10.||stage==14.){
        float restoration=stage==10.?mix(.178,.067,smoothstep(28060.,28078.,sourceFrame)):stage==8.?.103:.071;
        tint+=restoration*(tint-.478)+.124*turbulence;
        tint=mix(tint,vec3(dot(tint,vec3(.258,.641,.101))),.149);
        float cloudPatch=noiseAt(z*14.916);
        float fleck=noiseAt(z*37.123);
        float r=(cloudPatch-.5)*.53+(fleck-.5)*.38+.39*(noiseAt(z*4.881)-.5);
        float curl=.63*noiseAt(z*6.97)+.37*noiseAt(z*11.97+4.88);
        body=sat(body+(.241*r+.128*(curl-.49))*smoothstep(.064,.357,body));
        tint+=.106*r+.064*(curl-.5);
    }
    float edge=pow(1.-body,2.);
    float bloom=pow(sat(boost),6.);
    tint+=vec3(.076,.067,.049)*bloom*(.358+edge);
    tint+=.036*edge;
    if(stage==28.)tint=mix(tint,vec3(.976,.989,.989),.684*smoothstep(.47,.943,ray.z));
    return mix(sky,tint,body);
}
vec3 upperDeck(vec3 org,vec3 ray,vec3 colour){
    vec3 v=org-cloudPivot-vec3(-1.013,.433,.0)*(clock-.5);
    float b=dot(v,ray);
    float c=dot(v,v)-cloudRig.w*cloudRig.w;
    float det=b*b-c;
    if(det<=.0)return colour;
    float s=sqrt(det);
    float t=c<0.?-b+s:-b-s;
    if(t<.1)return colour;
    vec3 p=v+t*ray;
    float aboveSea=smoothstep(351.,1287.,p.z+cloudPivot.z);
    float fade=smoothstep(.0,102.,t)*aboveSea;
    if(fade<.001 && stage!=10. && stage!=12.)return colour;
    vec3 bank=summer(p,ray,colour,t);
    float horizon=smoothstep(-.04,.271,ray.z);
    if(stage==14.)horizon=smoothstep(-.47,.356,ray.z);
    if(stage>=15.)horizon=smoothstep(-.086,.056,ray.z);
    if(stage==10.||stage==12.){
        horizon=smoothstep(-.167,.056,ray.z);
        fade=1.;
    }
    return mix(colour,bank,fade*horizon);
}
/* littoral */
void main(){
    vec3 origin=eye+vec3(.0,.0,altitude);
    vec3 ray=normalize(forward+rdx*(2.*tc.x-1.)+rdy*(2.*tc.y-1.));
    vec3 sky=airLight(ray);
    vec3 c=upperDeck(origin,ray,sky);
    float ground=.0;
    if(ray.z<.05)c=coast(origin,ray,c,ground);
    result=vec4(c,ground);
}

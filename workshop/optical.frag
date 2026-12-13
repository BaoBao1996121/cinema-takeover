in vec2 tc;
out vec4 color;
uniform sampler2D image,blur,grain;
uniform vec2 pixel;
uniform float clock,weight,action,stage,sourceFrame;
uniform vec2 flareAxis;
uniform vec4 lightCurve;
uniform vec3 lightOffset;
float aperture(vec2 p,float radius){
    float a=atan(p.y,p.x)+.17;
    float s=1.04719755;
    float d=cos(floor(.5+a/s)*s-a)*length(p)/radius;
    return 1.-smoothstep(.815,1.093,d);
}
vec3 coatLens(vec3 base,vec3 bloom){
    vec2 scale=vec2(1.,pixel.x/pixel.y);
    vec2 axis=flareAxis;
    vec2 xy=(tc-.5)*scale;
    vec3 rgb=base;
    if(stage==10.){
        float grade=1.-smoothstep(28077.,28125.,sourceFrame);
        vec2 a=axis*vec2(.354,.148);
        vec2 P=xy-a;
        float q=aperture(P,.0315)*.101+aperture(P-.123*a,.047)*.041;
        float soft=exp(-dot(P,P)*387.)*.043;
        float bounce=aperture(xy+.713*a,.021)*.024;
        float glare=aperture(xy-a*.867,.109)*.023+aperture(xy-a*.382,.192)*.014;
        rgb+=grade*vec3(.969,.566,.293)*(q+soft+bounce+glare);
        rgb+=bloom*vec3(.305,.211,.166);
        rgb+=vec3(.015,.008,.007);
        rgb-=(vec3(.034,.022,.012)*smoothstep(.51,1.036,dot(rgb,vec3(.272,.634,.094))))*(1.-.839*grade);
        rgb=mix(rgb,.571*rgb+.61*vec3(.437,.336,.417),grade*.064);
    }
    if(stage==8.){
        float grade=1.-smoothstep(27988.,28014.,sourceFrame);
        vec2 a=axis.yx*vec2(.078,.056);
        float reflection=aperture(xy-a,.024)*.108+aperture(xy-1.5*a,.023)*.058;
        rgb+=grade*vec3(1.,.541,.318)*reflection;
        rgb+=vec3(.394,.27,.215)*bloom;
        float late=smoothstep(27990.,28002.,sourceFrame);
        rgb+=vec3(.017,-.012,-.021)*late;
        float flareOn=smoothstep(27987.,28002.,sourceFrame);
        vec3 rain=vec3(1.,.581,.375)*flareOn;
        float ghostA=aperture(xy-a*.231+vec2(.138,.044),.019);
        float ghostB=aperture(xy+a*.749-vec2(.161,-.036),.033);
        rgb+=rain*(.034*ghostA+.051*ghostB);
        float brake=smoothstep(27999.,28014.,sourceFrame);
        rgb=(rgb-.554)*(1.+.072*brake)+.554;
    }
    if(stage==12.){
        float glare=smoothstep(28175.,28196.,sourceFrame)*(1.-smoothstep(28223.,28256.,sourceFrame));
        rgb+=bloom*vec3(.318,.181,.131);
        rgb+=vec3(.013,-.007,-.016)*glare;
        float range=smoothstep(28219.,28231.,sourceFrame)*(1.-smoothstep(28232.,28257.,sourceFrame));
        rgb-=range*vec3(.057,.044,.031)*smoothstep(.67,.96,dot(rgb,vec3(.272,.634,.094)));
    }
    if(stage==14.){
        float haze=smoothstep(28311.,28317.,sourceFrame)*(1.-smoothstep(28324.,28334.,sourceFrame));
        rgb+=bloom*vec3(.388,.289,.189)*haze;
        rgb=rgb*vec3(.992,1.,.986)+vec3(.011,.005,.001);
        float ghost=smoothstep(28323.,28328.,sourceFrame)*(1.-smoothstep(28336.,28351.,sourceFrame));
        rgb+=ghost*vec3(.031,.067,.112)*aperture(xy-vec2(.102,-.053),.014);
    }
    if(stage==15.){
        rgb=rgb*vec3(.928,.917,.872)+vec3(.033,.026,.021);
        rgb+=bloom*vec3(.292,.194,.136);
        rgb=mix(rgb,vec3(dot(rgb,vec3(.251,.656,.093))),.106);
        rgb=rgb*vec3(.993,1.014,1.04)+vec3(.001,.0,.004);
        float sun=aperture(xy-axis*.079,.177);
        rgb+=.014*sun*vec3(.98,.83,.6);
        rgb=mix(rgb,vec3(.537,.553,.557),.033*smoothstep(.381,.953,dot(rgb,vec3(.252,.642,.106))));
        rgb*=vec3(1.053,1.046,1.043);
        rgb+=vec3(.019,.014,.011)*smoothstep(28381.,28438.,sourceFrame);
    }
    if(stage==28.){
        float bright=smoothstep(29109.,29128.,sourceFrame);
        float flare=bright*(1.-smoothstep(29137.,29184.,sourceFrame));
        vec2 a=axis*vec2(.202,.138);
        vec2 h=xy+a;
        float halo=aperture(h*.9,.160)*.144+aperture(h*.88,.098)*.243;
        rgb=rgb*vec3(.953,.927,.898)+vec3(.023,.023,.014);
        rgb+=flare*vec3(.102,.069,.023)*halo;
        rgb+=bloom*vec3(.277,.207,.231);
        rgb+=vec3(.026,.028,.032)*bright;
        rgb=mix(rgb,vec3(dot(rgb,vec3(.241,.667,.092))),.108);
        rgb*=vec3(1.,1.013,1.022);
        float fog=smoothstep(29089.,29105.,sourceFrame)*(1.-smoothstep(29121.,29134.,sourceFrame));
        rgb=mix(rgb,vec3(.596,.603,.598)+vec3(.081,-.008,-.042)*bright,.184*fog);
        rgb+=.013*(1.-smoothstep(29104.,29112.,sourceFrame));
        rgb-=vec3(.021,.012,.009)*smoothstep(29127.,29135.,sourceFrame)*(1.-smoothstep(29135.,29141.,sourceFrame));
        rgb+=vec3(.023,.018,.016)*smoothstep(29109.,29121.,sourceFrame)*(1.-smoothstep(29134.,29140.,sourceFrame));
        float overhead=smoothstep(29149.,29164.,sourceFrame);
        float turn=smoothstep(29136.,29148.,sourceFrame)*(1.-smoothstep(29149.,29161.,sourceFrame));
        rgb-=vec3(.069,.062,.064)*turn;
        rgb+=overhead*vec3(.033,.032,.034)*(1.-smoothstep(29167.,29186.,sourceFrame));
        rgb=mix(rgb,vec3(.712,.796,.814),.084*overhead);
        rgb+=vec3(.024,.014,.008)*(1.-smoothstep(29093.,29116.,sourceFrame));
    }
    return rgb;
}
vec3 sampleLight(vec2 p){return texture(image,p).rgb;}
vec3 rollOff(vec3 a){
    vec3 x=max(vec3(0.),a-.829);
    return min(a,vec3(.829))+.171*(1.-exp(-x*5.968));
}
void main(){
    vec3 c=sampleLight(tc);
    if(action<.5){
        color=vec4(c*weight,1.);
        return;
    }
    if(action<1.5){
        vec3 a=vec3(0.);
        for(int i=-2;i<3;i++)for(int j=-2;j<3;j++){
            vec3 s=sampleLight(tc+vec2(i,j)*pixel);
            a+=max(s-.79,0.)+.28*max(s-.58,0.);
        }
        color=vec4(a/25.,1.);
        return;
    }
    if(action<2.5){
        vec3 a=.227027*c;
        a+=.316216*(sampleLight(tc-pixel*1.384615)+sampleLight(tc+pixel*1.384615));
        a+=.070270*(sampleLight(tc-pixel*3.230769)+sampleLight(tc+pixel*3.230769));
        color=vec4(a,1.);
        return;
    }
    vec2 ndc=tc*2.-1.;
    vec2 shift=ndc*(.281+.57*dot(ndc,ndc))*pixel;
    vec2 x=vec2(pixel.x,0.),y=vec2(0.,pixel.y);
    vec3 around=.25*(sampleLight(tc+x)+sampleLight(tc-x)+sampleLight(tc+y)+sampleLight(tc-y));
    c.r=mix(c.r,sampleLight(tc+shift).r,.72);
    c.b=mix(c.b,sampleLight(tc-shift).b,.72);
    c=mix(c,around,.165);
    if(stage==15.){
        vec2 h=vec2(2.31,2.23)*pixel;
        vec3 low=sampleLight(tc+h)+sampleLight(tc-h)+sampleLight(tc+vec2(h.x,-h.y))+sampleLight(tc+vec2(-h.x,h.y));
        c+=.293*(c-around)+.364*(c-.25*low);
    }
    // Long lenses soften high-contrast joints during the rapid underpass.
    if(stage==8.||stage==10.||stage==12.){
        float amount=stage==12.?.397:(stage==8.?.364:.206);
        float widening=stage==8.?smoothstep(27988.,28008.,sourceFrame):.0;
        vec2 h=vec2(1.411,1.328)*pixel*(1.+1.11*widening);
        vec3 low=sampleLight(tc+h)+sampleLight(tc-h)+sampleLight(tc+vec2(h.x,-h.y))+sampleLight(tc+vec2(-h.x,h.y));
        c=mix(c,low*.25,amount);
    }
    vec3 bloom=texture(blur,tc).rgb;
    if(stage>.0)c=coatLens(c,bloom);
    vec3 rgb=rollOff(c+bloom*.162);
    rgb*=1.018-.045*dot(ndc,ndc);
    if(stage>.0){
        // Four points between black and white, plus a single colour bias.
        // This follows time only. It cannot reproduce an object or a frame.
        float l=dot(rgb,vec3(.251,.657,.092));
        vec4 t=max(vec4(.0),1.-abs(vec4(l*5.)-vec4(1.,2.,3.,4.)));
        float satWeight=smoothstep(.0,.156,l)*(1.-smoothstep(.813,1.02,l));
        rgb+=dot(t,lightCurve)+satWeight*lightOffset;
    }
    vec2 xy=gl_FragCoord.xy/1024.+vec2(17.,31.)*(floor(clock*24.)/117.);
    rgb+=(texture(grain,xy).r-.5)*.014;
    color=vec4(rgb,1.);
}

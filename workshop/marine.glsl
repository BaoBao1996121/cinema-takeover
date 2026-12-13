// Turbulent sea cloud, with optical column measurements on the 971 m level.
// All intersection distances are cut off at the physical surface.
uniform sampler2D marine;
uniform float altitude;
vec4 marineCloud(vec3 ray,float stop){
    vec3 eyeW=eye+vec3(.0,.0,altitude);
    if(stage!=14. && eyeW.z<640.)return vec4(0.);
    float rz=abs(ray.z)<.0001?.0001:ray.z;
    vec2 ab=(vec2(847.,1095.)-eyeW.z)/rz;
    float lo=max(.0,min(ab.x,ab.y));
    float hi=min(min(6925.,stop),max(ab.x,ab.y));
    if(lo>=hi)return vec4(0.);
    float t=(971.-eyeW.z)/rz;
    vec3 wind=vec3(-3.31,2.04,.0)*((sourceFrame-28297.)/24.);
    vec3 p=eyeW-wind;
    float distance=hi-lo;
    float stride=distance/13.;
    float phase=texture(grain,gl_FragCoord.xy/1024.).r;
    vec3 x=p+ray*(lo+stride*(.357+.326*phase));
    float total=.0;
    vec3 scatter=vec3(.0);
    float opacity=.0;
    for(int i=0;i<13;i++){
        vec3 q=x*vec3(.0123,.0123,.01175);
        float roll=fetchN(q+27.);
        float cotton=fetchN(q*2.236+roll*.749);
        float yarn=fetchN(q*4.762);
        float body=.455*roll+.238*cotton+.174*yarn+.089*fetchN(q*9.823+17.)+.044*fetchN(q*24.143);
        float z=(x.z-971.)/103.;
        vec2 key=x.xy+(cotton-.5)*vec2(9.,6.)+vec2(yarn,roll)*7.-3.5;
        key+=clamp((x.xy-vec2(0.,-55.))*((971.-x.z)/(x.z-2663.)),vec2(-63.),vec2(63.))*.841;
        vec3 area=textureLod(marine,clamp(.5+key/3360.,.0,1.),.4).rgb;
        float conf=area.b*area.g;
        float column=mix(.243+(.5-fetchN(q*.314))*.61,area.r,area.b);
        float central=exp(-dot(x.xy-vec2(-64.,25.),x.xy-vec2(-64.,25.))*.000031);
        column+=.19*central+.024*conf;
        float wobble=(roll-.5)*.33+(yarn-.5)*.144;
        float weight=sat(1.-1.098*sq(z+wobble));
        float holes=1.0-.638*conf;
        float base=sat(column+(body-.5)*2.691*holes-.008);
        float thick=-log(max(.028,1.-base));
        float haze=weight*thick;
        if(haze>.002){
            float sunward=fetchN(q+27.+sun*.433);
            float shadow=cotton-fetchN(q*2.236+roll*.749+sun*.514);
            float key=sat(.646+.247*z+.976*(roll-sunward)+.56*shadow+.086*(body-.469));
            float cover=1.+.271*roll;
            float attenuation=1.-exp(-haze*cover*stride/158.);
            float delta=attenuation*(1.-opacity);
            vec3 mist=mix(vec3(.544,.604,.627),vec3(1.003,.992,.948),key);
            mist+=vec3(.044,.039,.032)*column;
            scatter+=mist*delta;
            opacity+=delta;
            if(opacity>.987)break;
        }
        x+=ray*stride;
    }
    float fade=stage==14.?1.:.72*smoothstep(660.,1585.,eyeW.z);
    return vec4(scatter,opacity)*fade;
}

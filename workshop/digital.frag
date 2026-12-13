in vec2 tc;
out vec4 result;
uniform sampler2D sceneDepth;
uniform vec2 filmPlane;
uniform sampler2D img,smallA,smallB,smallC,smallD;
uniform float mode,brightness,fade;
uniform vec2 axis,sunUV;
vec3 grade(vec3 c){
    c=max(c,vec3(0.));
    return (c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);
}
// Signed circle of confusion. A foreground boundary must never inherit
// background bokeh. Leave physical multi-sampled aperture control untouched.
float coc(vec2 uv){
    float z=texture(sceneDepth,uv).a;
    float axial=z*inversesqrt(1.+dot((uv-.5)*vec2(1.48,.83),(uv-.5)*vec2(1.48,.83)));
    float amount=(1.-filmPlane.x/(z>.001?max(.04,axial):3.e4));
    return clamp(amount*filmPlane.y,-4.8,3.6);
}
vec3 aperture(vec3 base,vec2 uv,vec2 px,float heat){
    if(filmPlane.x<.01)return base;
    float c=coc(uv);
    float radius=abs(c)*smoothstep(.18,.99,abs(c));
    radius*=1.-.73*max(heat,smoothstep(.45,1.65,lum(base)));
    if(radius<.27)return base;
    float norm=1.3;
    vec3 sum=base*norm;
    vec2 axis=vec2(.82,.15);
    vec2 delta=vec2(.000534,.000868)*radius;
    for(int j=0;j<14;++j){
        vec2 st=uv+axis*delta*sqrt((float(j)+.65)/14.);
        float localC=coc(st);
        float weight=1.-smoothstep(.28,1.7,abs(c-localC));
        vec3 light=texture(img,st).rgb;
        weight*=1.+.32*smoothstep(.31,2.,lum(light));
        sum+=weight*light;norm+=weight;
        axis=mat2(-.73737,.67549,-.67549,-.73737)*axis;
    }
    return sum/norm;
}
void main(){
    if(mode==0.){
        vec3 v=texture(img,tc).rgb;
        result=vec4(v,texture(img,tc).a)*brightness;
    }else if(mode==1.){
        vec2 d=.54/vec2(textureSize(img,0));
        vec3 v=.25*(texture(img,tc-d).rgb+texture(img,tc+d).rgb+
          texture(img,tc+vec2(d.x,-d.y)).rgb+texture(img,tc+vec2(-d.x,d.y)).rgb);
        if(brightness>0.)v*=smoothstep(.18,.93,lum(v));
        result=vec4(v,1.);
    }else if(mode==2.){
        vec2 d=axis/vec2(textureSize(img,0));
        vec3 s=texture(img,tc).rgb*.227027;
        s+=(texture(img,tc+d*1.384615).rgb+texture(img,tc-d*1.384615).rgb)*.316216;
        s+=(texture(img,tc+d*3.230769).rgb+texture(img,tc-d*3.230769).rgb)*.070270;
        result=vec4(s,1.);
    }else{
        vec2 p=tc-.5;
        float hot=texture(img,tc).a;
        vec2 uv=tc;
        if(hot>.01){
            vec2 st=tc*vec2(121.,42.)+vec2(1.9,-9.7)*time;
            vec2 dx=vec2(sin(st.x+1.7*cos(st.y)),cos(st.y*.57+.79*sin(st.x*.48)));
            dx+=.42*vec2(cos(st.y*3.7+st.x+time*3.),sin(st.x*2.6+st.y*1.4));
            uv+=hot*dx*vec2(.00091,.00115);
        }
        vec2 ca=p*dot(p,p)*.00135;
        vec2 texel=1./vec2(textureSize(img,0));
        vec3 c=texture(img,uv).rgb;
        vec3 near=(texture(img,uv+texel).rgb+texture(img,uv-texel).rgb+texture(img,uv+texel*vec2(-1,1)).rgb+texture(img,uv+texel*vec2(1,-1)).rgb)*.25;
        c.r=texture(img,uv+ca).r;c.b=texture(img,uv-ca).b;
        c=aperture(mix(c,near,.049),uv,texel,hot);
        vec3 bloom=texture(smallA,uv).rgb*.076+texture(smallB,uv).rgb*.083+texture(smallC,uv).rgb*.067;
        vec3 streak=texture(smallD,uv).rgb*vec3(.039,.029,.022);
        // Wide-angle veiling glare. Tint the thin streaks separately from the lens halo.
        float glint=smoothstep(.04,.85,lum(bloom));
        // Scatter is narrower near a bright source. The iris shoulder keeps
        // red halation visible beside white flame without whitening all shadows.
        float adj=smoothstep(.08,1.65,lum(c));
        vec3 halo=texture(smallA,uv).rgb*.036;
        c+=bloom*(.87-.30*glint)+streak*vec3(1.13,1.1,1.08);
        c+=halo*vec3(.78,.23,.054)*(1.-adj);
        vec2 ghostUV=.5-p*.84;
        vec3 ghost=max(texture(smallD,ghostUV).rgb-vec3(.12),vec3(0.));
        c+=min(vec3(.033),ghost*.021)*vec3(.52,.77,.93)*smoothstep(.09,.3,length(p));
        c*=brightness*(1.076-.72*dot(p,p));
        // Soft veiling light and a slightly warmer stock below the cloud line.
        float takeoff=smoothstep(1165.,1168.1,time)*(1.-smoothstep(1171.,1174.,time));
        float ground=smoothstep(1284.,1291.,time)*(1.-smoothstep(1306.,1312.,time));
        float deck=smoothstep(2008.45,2009.9,time)*(1.-smoothstep(2011.6,2012.6,time));
        c*=mix(vec3(1.),vec3(1.26,1.15,.99),.71*takeoff+.65*ground);
        c+=vec3(.032,.032,.025)*takeoff;
        c+=vec3(.012,.014,.008)*ground;
        c*=mix(vec3(1.),vec3(.86,.95,.96),.86*deck);
        c=max(c,vec3(.0));
        // Film shoulder plus cool shadows and a neutral middle grey.
        float l=lum(c);
        c=mix(vec3(l),c,.918);
        c*=mix(vec3(.82,1.0,1.07),vec3(1.056,1.002,.937),smoothstep(.025,.468,l));
        c=pow(c,vec3(1.091));
        c=(c*(1.88*c+.272))/(c*(1.772*c+.772)+.197);
        c=pow(clamp(c,0.,1.),vec3(1./2.22));
        c=c*vec3(.99,.997,.988)+vec3(.004,.009,.012);
        float grit=hsh(gl_FragCoord.xy+floor(time*24.+.5)*13.1)-.5;
        c+=grit*(.009+.023*sqrt(max(0.,lum(c)*(1.-lum(c)))));
        result=vec4(c*fade,1);
    }
}

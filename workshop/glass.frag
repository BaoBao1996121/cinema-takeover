// Thin lens approximation with a centre sample and depth-aware foreground.
in vec2 tc;out vec4 color;
uniform sampler2D tex,grain,geom,glow0,glow1,glow2;
uniform vec4 lamp;
uniform float takeNo;
uniform vec2 pixel;
uniform float focus,focal,aperture,diagnostic;
float depth(vec2 xy){
    float a=abs(texture(geom,xy).a);
    return a>.0?a:1750.;
}
float opticalPower;
float maxDefocus;
float seekFocus(){
    // Five-point cross on the optical centre. Reject both extremes so
    // hitting a single strand, visor or gap does not throw focus far away.
    vec2 mid=vec2(.5);
    vec2 x=vec2(.013,.0),y=vec2(.0,.031);
    vec3 v=vec3(depth(mid),depth(mid+x),depth(mid-x));
    vec2 a=vec2(depth(mid+y),depth(mid-y));
    vec3 q=1./max(v,vec3(4.5));
    vec2 w=1./max(a,vec2(4.5));
    float low=min(min(q.x,q.y),min(q.z,min(w.x,w.y)));
    float high=max(max(q.x,q.y),max(q.z,max(w.x,w.y)));
    return (q.x+q.y+q.z+w.x+w.y-low-high)/3.;
}
float circle(float z){
    return clamp((opticalPower-1./max(z,.6))*focal*aperture,-maxDefocus,maxDefocus);
}
uniform vec2 cutBlend;
float blackLevel(float k){return (k==43. || k==45.)?.012:.009;}
vec4 lensGrade(float k){
    if(k==39.)return vec4(1.031,.999,.986,.264);
    if(k==42.)return vec4(1.012,1.026,.991,.267);
    if(k==44.||k==46.)return vec4(1.053,1.004,.952,.279*(k==46.?.797:1.));
    return vec4(1.009,.991,1.006,.186*(k==45.?.796:1.));
}
void main(){
    vec3 C=texture(tex,tc).rgb;
    if(diagnostic>.5){color=vec4(C,1.);return;}
    opticalPower=focus<.0?seekFocus():1./focus;
    maxDefocus=focus<.0?min(5.1,.0029/pixel.x):16.;
    float z=depth(tc);
    float r=circle(z);
    float natural=clamp(.065*focal/max(z,4.),.698,1.881);
    float radius=sqrt(natural*natural+r*r);
    vec3 sum=C*.745;
    float total=.745;
    vec2 v=vec2(.7636,.6457);
    int limit=radius>3.3?32:12;
    float phi=.537*(texture(grain,gl_FragCoord.xy/1024.).r-.5);
    v=mat2(cos(phi),sin(phi),-sin(phi),cos(phi))*v;
    for(int i=0;i<limit;i++){
        v=mat2(-.7373689,.6754903,-.6754903,-.7373689)*v;
        float norm=(float(i)+.644)/float(limit);
        float reach=radius*sqrt(norm);
        vec2 xy=tc+v*pixel*reach;
        float a=depth(xy);
        float b=circle(a);
        float w=1.-.593*norm;
        if(r>.15 && b<r)w*=1.-smoothstep(.0,.697+r*.59,r-b)*smoothstep(.053,.68,abs(a-z));
        if(r<-.15 && b>r)w*=1.-.414*smoothstep(.0,.689-r*.46,b-r);
        vec3 x=texture(tex,xy).rgb;
        float highlight=dot(x,vec3(.314,.552,.134));
        w*=1.+smoothstep(.43,.981,highlight)*smoothstep(1.7,4.2,radius)*.912;
        sum+=x*w;total+=w;
    }
    vec3 low=sum/total;
    low=mix(low,C,.13*(1.-smoothstep(.56,2.,radius)));
    vec3 fine=texture(glow0,tc).rgb;
    vec3 bloom=texture(glow1,tc).rgb;
    vec3 veil=texture(glow2,tc).rgb;
    vec3 disperse=.259*fine+.383*bloom+.358*veil;
    float y=dot(low,vec3(.289,.594,.117));
    float crisp=1.-smoothstep(1.07,3.916,radius);
    vec3 micro=low-(texture(tex,tc+pixel*vec2(1.41,1.41)).rgb+texture(tex,tc-pixel*vec2(1.41,1.41)).rgb+
           texture(tex,tc+pixel*vec2(-1.41,1.41)).rgb+texture(tex,tc-pixel*vec2(-1.41,1.41)).rgb)*.25;
    low+=crisp*clamp(micro,-.072,.072)*.238;
    // Optical coating and positive film shoulder. Transfer each triplet
    // at constant hue to avoid clipping the red petals and the lamps.
    vec4 grade=mix(lensGrade(takeNo),lensGrade(cutBlend.x),cutBlend.y);
    float skin=texture(geom,tc).w<.0?1.:.0;
    float gain=grade.w*(1.-skin*.692);
    vec3 balance=grade.xyz;
    float black=mix(blackLevel(takeNo),blackLevel(cutBlend.x),cutBlend.y);
    float dark=smoothstep(.014,.092,y)*(1.-smoothstep(.069,.179,y));
    float mid=smoothstep(.038,.281,y);
    float exposure=1.+gain*(.721+.296*mid)*smoothstep(.039,.128,y);
    low=low*exposure*balance-black*dark;
    float dim=smoothstep(.06,.182,y);
    vec2 lens=(tc-.5)*vec2(1.,.556);
    float edge=dot(lens,lens);
    low*=1.044-.248*edge;
    low+=disperse*vec3(.897,.963,1.09)*(.072+.237*lamp.w);
    low+=vec3(.427,.556,.694)*lamp.w*(.194-.117*dim);
    float peak=max(low.r,max(low.g,low.b));
    float excess=max(.0,peak-.773);
    low*=(1.-(excess-.227*(1.-exp(-4.404*excess)))/max(.235,peak));
    low=mix(low,vec3(dot(low,vec3(.288,.581,.131))),.036);
    float noise=texture(grain,(gl_FragCoord.xy+vec2(172.,-19.))/1024.).r-.5;
    low+=noise*(.008+.012*sqrt(max(.0,dot(low,vec3(.28,.54,.18)))));
    color=vec4(low,1.);
}

in vec2 tc;
out vec4 result;
uniform sampler2D img,smallA,smallB,smallC,smallD;
uniform float mode,brightness,fade;
uniform vec2 axis,sunUV;
vec3 grade(vec3 c){
    c=max(c,vec3(0.));
    return (c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);
}
void main(){
    if(mode==0.){
        vec3 v=texture(img,tc).rgb;
        result=vec4(v*brightness,1.);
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
        vec2 uv=tc;
        vec2 ca=p*dot(p,p)*.0021;
        vec3 c=texture(img,uv).rgb;
        c.r=texture(img,uv+ca).r;c.b=texture(img,uv-ca).b;
        vec3 bloom=texture(smallA,uv).rgb*.078+texture(smallB,uv).rgb*.064+texture(smallC,uv).rgb*.039;
        vec3 streak=texture(smallD,uv).rgb*vec3(.028,.017,.012);
        c+=bloom+streak;
        c*=brightness*(1.04-.43*dot(p,p));
        c=mix(c,vec3(.68)+.32*(1.-exp(-max(c-.68,vec3(0.))/.32)),step(vec3(.68),c));
        c=pow(clamp(c,0.,1.),vec3(1./2.2));
        c+=(hsh(gl_FragCoord.xy+time*97.11)-.5)*.014;
        if(abs(p.y)>.431)c=vec3(0.);
        result=vec4(c*fade,1);
    }
}

in vec2 tc;
out vec4 result;
uniform sampler2D craft;
uniform vec4 car0,car1,car2,car3,car4,car5;
uniform vec4 fx0,fx1,fx2,fx3;
uniform float fuel;
vec3 engines(vec4 origin,vec3 d,float dist){
    vec3 o=eye-origin.xyz;
    if(origin.w<=.0)return vec3(0.);
    if(dot(o,d)>60.&&d.z>.0)return vec3(0.);
    // All eight exhaust axes lie within 23 m of the carriage. The maximum
    // support of jet() is another 6 x 3.4 m. Reject the entire group only
    // when this finite eye-to-surface segment misses the enclosing cylinder.
    float t=clamp(-dot(o.xy,d.xy)/max(1.e-12,dot(d.xy,d.xy)),0.,dist+2.);
    vec2 xy=o.xy+d.xy*t;
    if(dot(xy,xy)>45.*45.)return vec3(0.);
    float z=o.z+d.z*(dist+2.);
    if(min(z,o.z)>-3.6||max(z,o.z)<-1105.)return vec3(0.);
    vec3 acc=vec3(0.);
    for(int j=0;j<8;j++){
        vec3 rel=o-vec3(((j&1)==0?-1.:1.)*((j&2)==0?15.86:18.03),(j&4)==0?-14.:14.,-4.79);
        acc+=jet(rel,d,dist,float(j)*39.);
    }
    return acc*origin.w;
}
// A short path estimate through a hot volume. Only rays crossing the source
// before the first opaque surface carry heat distortion into the camera pass.
float pyRadius(float a);
float heatField(vec4 source,vec3 d,float depth){
    float a=source.w;
    if(a<=.0||a>3.8)return 0.;
    vec3 rel=source.xyz-eye+vec3(.6*a,0.,3.1*a);
    float along=dot(d,rel);
    float width=pyRadius(a)*1.18;
    if(source.y< -422. && abs(source.x)<18.)width*=.36;
    if(abs(source.x-85.901)<.03)width*=.21;
    if(along<0.||along>depth+width)return 0.;
    float b=length(d*along-rel)/width;
    return exp(-sq((b-.91)*2.1)-a*.68)*smoothstep(-width,.18*width,depth-along);
}
void main(){
    vec3 d=ray(tc);
    vec4 hit=texture(craft,tc);
    float depth=hit.a<=0.?15000.:hit.a;
    vec3 rgb=hit.a>0.?hit.rgb:atmosphere(d,eye,alt,time);
    if(hit.a>0.)rgb=airlight(d,depth,rgb*contact(tc,depth));
    else if(alt+.001*eye.z<1.1)rgb=mix(rgb,vec3(.406,.504,.542),.35*exp(-abs(d.z)*5.));
    float climb=smoothstep(1166.,1168.,time)*(1.-smoothstep(1171.,1174.,time));
    if(climb>0.){
        float top=clamp(d.z,0.,1.);
        float back=1.-exp(-depth*.0052);
        if(hit.a<=0.)rgb=mix(rgb,vec3(.16,.348,.445),top*climb*.39);
        else rgb+=vec3(.045,.062,.066)*back*climb;
    }
    float heat=0.;
    if(onDeck>.5 && dot(deckO,deckO)<.87 && depth>7.){
        float fog=1.-exp(-max(0.,depth-7.)*.012);
        vec3 cloudTint=mix(vec3(.10,.154,.193),vec3(.27,.32,.37),.29+.67*sat(d.z+.52));
        rgb=mix(min(rgb,vec3(.51,.64,.68)),cloudTint,.64*fog);
    }
    if(fuel>.0){
        vec3 thrust=(1.-smoothstep(2029.5,2032.4,time))*fuel*(engines(car0,d,depth)+engines(car1,d,depth)+engines(car2,d,depth)+engines(car3,d,depth)+engines(car4,d,depth)+engines(car5,d,depth));
        rgb+=thrust;
        heat=.52*sat(11.*lum(thrust));
    }
    rgb=lightball(rgb,fx0,d,depth,0);rgb=lightball(rgb,fx1,d,depth,1);rgb=lightball(rgb,fx2,d,depth,2);rgb=lightball(rgb,fx3,d,depth,3);
    if(time>1164.&&time<1175.){
        float dt=time-1164.;
        float en=smoothstep(0.,1.8,dt)*(1.-smoothstep(6.,11.,dt));
        vec3 base=vec3(0.,-103.,-alt*1000.+48.+dt*3.);
        for(int i=0;i<4;i++){
            vec2 axis=vec2(i%2==0?-1.:1.,i>=2?1.:-1.);
            vec3 p=base+vec3(axis*vec2(21.+dt*5.,14.+dt*5.),float(i)*4.);
            rgb=vent(rgb,d,depth,dt,p,13.+dt*6.,en);
        }
    }
    rgb=stormLayer(rgb,d,depth);
    // Mist shafts from the breaking cloud cover and the sky glow on approach.
    float height=alt+.001*eye.z;
    if(height<3. && depth>31.){
        float horizon=1.-smoothstep(.19,.94,abs(d.z));
        float fog=1.-exp(-min(depth,4400.)*.0008);
        float silver=pow(sat(dot(sun,d)),3.);
        vec3 h=eye*.001+d*.6;
        float streak=n3((h-sun*dot(sun,h))*vec3(9.,11.,12.)+time*.008);
        float shaft=smoothstep(.28,.69,streak)*silver;
        rgb+=vec3(.16,.135,.106)*fog*(.24*horizon+.76*shaft)*(1.-smoothstep(.45,3.,height));
    }
    heat+=heatField(fx0,d,depth)+heatField(fx1,d,depth)+heatField(fx2,d,depth)+heatField(fx3,d,depth);
    result=vec4(deckLight(transient(rgb,d,depth),d,depth),sat(heat));
}

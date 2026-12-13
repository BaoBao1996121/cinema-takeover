in vec2 tc;
out vec4 result;
uniform sampler2D craft;
uniform vec3 fire;
uniform vec4 A,B,C;
vec3 sky(vec3 d){
    vec3 p=d/(.6+.4*abs(d.z));
    vec2 st=vec2(atan(p.x,p.y),acos(clamp(d.z,-1.,1.)));
    vec2 g=vec2(cos(st.x),sin(st.x))*(st.y+.001)*322.;
    vec2 cell=floor(g);
    vec2 sub=fract(g)-.5;
    float z=hsh(cell+64.12);
    float rad=length(sub+(vec2(hsh(cell),hsh(cell+17.))-.5)*.48);
    float light=pow(z,55.)*exp(-rad*rad*131.)*.16;
    float veil=smoothstep(6.,7.4,time)*(1.-smoothstep(9.6,11.,time));
    float dust=.00005+.00048*pow(n3(d*7.)+.2,3.);
    vec3 base=vec3(.00003,.000154,.00042)+vec3(.54,.9,1.)*dust;
    base+=vec3(.54,.89,1.)*light;
    base+=vec3(.004,.015,.016)*veil*exp(-3.*distance(tc,vec2(.91,.8)))*(.4+n3(d*7.));
    base+=vec3(.06,.073,.084)*veil*exp(-12.*length(tc-vec2(.96,1.)));
    return base;
}
// Integrate a turbulent expanding exhaust volume at the ray's closest approach to its axis.
// All eight throats are evaluated individually, with first-surface occlusion.
vec3 jet(vec3 o,vec3 d,float depth,float k){
    float dl=max(.0002,dot(d.xy,d.xy));
    float t=-dot(o.xy,d.xy)/dl;
    vec3 p=o+d*t;
    float z=-p.z;
    float w=min(3.4,.49+max(z,0.)*.023);
    float r2=dot(p.xy,p.xy)/(w*w);
    if(z>6. && z<750. && t>0. && r2<12.){
        float v=n3(vec3(p.xy*.37,z*.076-time*6.));
        r2*=.48+1.15*v;
    }
    if(t<0.||t>depth+2.||z< -1.1||r2>36.||z>1100.)return vec3(0);
    float f=smoothstep(-.15,.19,z)*smoothstep(-.45,1.5,depth-t);
    float fall=exp(-max(z-3.2,0.)*.51);
    float haze=exp(-r2*.14);
    float crest=n3(vec3(p.xy*1.56,z*.83-time*29.+k));
    float flow=n3(vec3(p.xy*.78,z*.21-time*15.+k));
    float grain=n3(vec3(p.xy*3.,z*.4-time*27.-k));
    float plume=.28+.6*flow+.37*crest+.13*grain;
    float r=sqrt(r2);
    float g=smoothstep(1.55,3.9,z);
    float hot=exp(-r2*1.42)*(.91+.17*sin(r*17.)+.31*crest);
    float ribbon=exp(-sq((r-.68)*5.7));
    float a=(hot*2.+ribbon*1.46)*(1.-g)+g*pow(plume,3.)*exp(-r2*1.81);
    vec3 firelight=(vec3(1.62,.72,.31)*a+vec3(.19,.068,.026)*haze)*fall;
    float steam=exp(-r2*1.14)*smoothstep(2.,7.5,z)*plume;
    float tail=exp(-.0042*z)*(.57+.56*smoothstep(4.,7.,time));
    vec3 smoke=vec3(.264,.303,.301)*steam*tail;
    float core=exp(-r2*1.08)*exp(-max(z-1.2,0.)*.223);
    float diamonds=.69+.31*cos(7.*z-.68*pow(max(0.,z),1.12)+.27*flow);
    float shear=smoothstep(.09,.52,r)*exp(-r2*.59)*exp(-.13*max(.0,z));
    float rolloff=1.-smoothstep(12.,47.,alt+.001*eye.z);
    smoke*=mix(.25,1.,rolloff)*(.48+.75*plume);
    vec3 flare=vec3(1.73,.47,.135)*(core*(diamonds+.91*plume)+.15*shear);
    float launching=smoothstep(1164.,1166.,time)*(1.-smoothstep(1172.,1180.,time));
    vec3 ignition=vec3(4.6,1.46,.32)*exp(-r2*.36-max(z-2.,0.)*.39);
    // Fast expansion and condensation close to sea level.
    vec3 lowJet=ignition+.43*smoke*exp(-.057*max(z-7.,0.))+flare*1.7+firelight;
    return mix(firelight*1.37+smoke+flare,lowJet,launching)*f;
}
vec3 burn(vec3 o,vec3 rayDir,float depth){
    vec3 c=vec3(0.);
    for(int i=0;i<8;i++){
        float x=((i&1)==0?-1.:1.)*((i&2)==0?15.86:18.03);
        float y=(i&4)==0?-14.:14.;
        c+=jet(o-vec3(x,y,-4.79),rayDir,depth,float(i)*37.);
    }
    return c;
}
float vapor(vec3 o,vec3 d,float depth){
    float t=-o.y/d.y;
    if(t<=0.||t>depth+2.)return 0.;
    vec3 p=o+t*d;
    float z=3.54-p.z;
    if(z< -2.||z>24.)return 0.;
    float w=.19+.051*max(0.,z);
    float a=n3(vec3(p.x*1.8,p.y,z*.92-time*5.));
    float r=abs(p.x+.28*a-.14)/w;
    return exp(-sq(r)*.52-abs(z)*.14)*(.38+.65*a)*smoothstep(-1.68,.35,z);
}
vec3 flashball(vec2 p){
    vec2 v=p;
    float phase=time*3.;
    float rho=length(v);
    vec3 a=vec3(.22,.064,.034)*exp(-rho*1.3)+vec3(.043,.009,.004)*exp(-rho*.34);
    if(rho>2.45)return a;
    vec3 q=vec3(v*3.,phase);
    float r=n3(q)+.5*n3(2.5*q)+.26*n3(5.6*q)+.145*n3(10.9*q);
    float l=max(0.,(r-.51)*1.7-rho*.6);
    a+=vec3(2.1,.67,.25)*l*l+vec3(1.2,.92,.83)*pow(l,5.);
    float sparks=hsh(vec2(floor(atan(p.y,p.x)*137.),4.));
    return a+vec3(1.,.36,.12)*pow(sparks,15.)*exp(-sq(rho-.6)*5.);
}
void main(){
    if(abs(tc.y-.5)>.433){result=vec4(0.,0.,0.,1.);return;}
    vec4 hit=texture(craft,tc);
    vec3 d=ray(tc);
    float depth=hit.a>0.?hit.a:16000.;
    vec3 c=hit.a>0.?hit.rgb:sky(d);
    if(time<12.63)c+=burn(eye,d,depth);
    if(A.w>.5)c+=burn(eye-A.xyz,d,depth);
    if(B.w>.5)c+=burn(eye-B.xyz,d,depth);
    if(C.w>.5)c+=burn(eye-C.xyz,d,depth);
    if(time<6.6){
        float mist=0.;
        for(int j=0;j<2;j++){
            float s=j==0?1.:-1.;
            mist+=vapor(eye-vec3(s*9.38,-16.73,0.),d,depth)*.132;
            mist+=vapor(eye-vec3(s*4.31,-17.51,.35),d,depth)*.083;
            mist+=vapor(eye-vec3(s*18.98,-17.21,-.1),d,depth)*.125;
        }
        c+=vec3(.62,.73,.74)*mist;
        c+=vec3(.016,.006,.002)*exp(-sq((time-2.31)*1.7))*(.13+sq(1.-tc.y));
    }
    if(fire.z>0.){
        vec2 p=(vec2(tc.x,1.-tc.y)*vec2(1000.,418.75)-fire.xy)/fire.z;
        c+=flashball(p);
    }
    result=vec4(c,1.);
}

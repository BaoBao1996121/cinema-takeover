in vec3 pos,loc,norm,color;
flat in float mat;
in vec2 uv;
out vec4 result;
uniform vec4 fx0,fx1,fx2,fx3;
uniform sampler2D livery;
uniform float interior;
uniform sampler2D depthMap;
float shade(vec3 normal){
    vec3 p=(LS*vec4(pos+normal*.11,1.)).xyz*.5+.5;
    if(any(greaterThan(abs(p-.5),vec3(.498))))return 1.;
    float s=0.;
    float b=.000105+.00021*(1.-sat(dot(sun,normal)));
    for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
        s+=step(p.z-b,texture(depthMap,p.xy+vec2(i,j)/4096.).r);
    return s/9.;
}
vec3 eventGlow(vec4 f){
    float a=f.w;
    vec3 delta=f.xyz-pos;
    if(a<=0.||a>6.)return vec3(0.);
    bool smallFlash=abs(f.x-85.901)<.03 && abs(f.y+69.4)<.03;
    return (smallFlash?.18:(f.y< -422. && abs(f.x)<18.?.45:1.))*vec3(1.66,.63,.205)*exp(-a*1.48)*(.1+sat(dot(normalize(delta),norm)))*(1.1+.27*n3(pos*.3+time*17.))/(1.+dot(delta,delta)*(f.y< -422. && abs(f.x)<18.?.0051:.00091));
}
vec3 warmReflection(vec4 f, vec3 n,vec3 v,float grain){
    if(f.w<.001||f.w>5.)return vec3(0.);
    vec3 to=f.xyz-pos;
    float dist2=dot(to,to);
    if(dist2>87500.)return vec3(0.);
    float atten=exp(-f.w*.98)/(1.+dist2*.00113);
    vec3 L=to*inversesqrt(dist2+.001);
    float broad=sat(dot(n,L));
    float angle=sat(dot(reflect(-v,n),L));
    float fres=pow(1.-sat(dot(v,n)),4.);
    float lobe=pow(angle,12.+19.*grain);
    float filament=pow(angle,112.)*(.65+.75*grain);
    return vec3(1.,.382,.114)*atten*(.73+.27*grain)*(.038*broad+(.21+fres)*(lobe*.60+filament*1.23));
}
void main(){
    vec3 v=eye-pos;
    float depth=length(v);
    v/=depth;
    vec3 n=normalize(norm);
    if(dot(n,v)<0.)n=-n;
    float lit=sat(dot(n,sun));
    float fres=1.-sat(dot(n,v));
    float rough=n3(loc*3.1);
    vec3 c;
    if(mat==4.||mat==6.){
        vec3 base=(mat==6.?texture(livery,uv).rgb:texture(atlas,uv).rgb)*color;
        c=pow(base,vec3(2.2))*(1.+.075*fres);
        c+=vec3(.006,.008,.01)*sq(fres);
        if(mat==6.&&uv.y>.686){
            vec2 steel=loc.xz;
            float streaks=fb(steel*vec2(4.6,.18));
            float dust=fb(steel*4.55+vec2(6.1,2.3));
            float variation=.89+.14*(streaks-.5)+.3*(dust-.5)+.13*(rough-.5);
            float edges=smoothstep(4.17,5.71,abs(steel.x-.12));
            float seam=(1.-smoothstep(.005,.032,abs(fract(steel.x*.562)-.5)));
            c*=variation*mix(.755,.185,edges)*(1.-.38*seam);
            c*=.76+.24*smoothstep(-3.2,-1.55,steel.y);
            float frameShade=1.-smoothstep(-.33,.39,steel.y+.21*steel.x-1.02);
            float occlusion=1.-smoothstep(-2.95,-1.48,steel.x);
            c*=1.-.68*frameShade*occlusion;
        }
    }else if(mat==2.){
        vec3 w=normalize(vec3(v.xy,0.));
        float a=dot(n,w),b=dot(n.xy,vec2(-w.y,w.x));
        float rim=exp(-sq((b-.56)*4.8))*.25+exp(-sq((b+.78)*4.1))*.23;
        float m=exp(-sq((b+.3)*5.2))*.021;
        float width=max(.001,fwidth(b));
        c=(.005+mix(rim*.57+m,.061,smoothstep(.3,1.42,width)))*vec3(.69,.93,1.)*color;
    }else if(mat==7.){
        vec3 rd=reflect(-v,n);
        c=color+mix(vec3(.08,.103,.106),vec3(.24,.41,.53),sat(rd.z*.8+.31))*(.11+.81*pow(fres,2.4))+vec3(.32,.22,.11)*pow(sat(dot(rd,sun)),12.)+vec3(3.,2.64,2.)*pow(sat(dot(rd,sun)),430.);
    }else if(mat==10.){
        vec2 p=pos.xy;
        float t=time*.85;
        float dist=length(eye-pos);
        vec2 uv=p*vec2(.63,1.73);
        float w=fb(uv*.27-vec2(t*.71,t*.17));
        float rip=n2(uv+vec2(-t,t*.33));
        float f=fb(p*.012);
        vec3 N=normalize(vec3((w-.5)*.38,((rip*.42+.58*w)-.5)*.48,1.));
        vec3 H=normalize(sun+v);
        float glitter=pow(sat(dot(H,N)),520.)*2.83;
        float ref=sat(.06+.92*pow(1.-max(v.z,0.),4.));
        c=mix(mix(vec3(.002,.019,.028),vec3(.018,.145,.141),f*w*1.65),vec3(.29,.423,.482),ref);
        c+=vec3(1.,.85,.64)*glitter+vec3(.07)*smoothstep(.77,.93,w);
        c+=vec3(.014,.025,.033)*rip;
        float crosswind=fb(p*vec2(.071,.364)+vec2(.031,.08)*time);
        c*=.67+.6*crosswind;
        c+=vec3(.21,.27,.28)*pow(sat((crosswind-.36)*1.93),4.)*.49;
        c*=.65+.35*shade(vec3(0.,0.,1.));
    }else if(mat==3.||mat==8.)c=color;
    else{
        float nearHull=1.-smoothstep(22.,35.,length(loc.xy));
        float ao=.2+.8*smoothstep(2.,10.,length(loc.xy));
        float under=step(loc.z,-3.)*nearHull;
        float spec=pow(sat(dot(reflect(-v,n),sun)),46.);
        vec3 reflected=reflect(-v,n);
        vec2 st=abs(n.z)>.7?loc.xy:(abs(n.x)>.7?loc.yz:loc.xz);
        float patina=fb(st*vec2(.66,2.));
        float oxide=fb(st*vec2(7.,.35)+18.);
        float grime=smoothstep(.26,.61,patina*.6+oxide*.4);
        float reflectivity=.7+(.3*grime);
        float key=.067+lit*.92+pow(fres,2.)*.042;
        c=(vec3(.8,.92,.98)*key*color+vec3(.84,.91,1.)*spec*.51)*(.8+rough*.36);
        c*=mix(1.,.44,nearHull*step(0.,loc.x));
        c*=mix(1.,.22,under);
        if(mat==5.)c*=.65;
        if(mat!=5. && loc.z<-5. && abs(loc.x)<10.3)c*=.6;
        c+=vec3(.014,.017,.019)*sq(fres);
        if(mat==5.)c=(c+.035*color)*1.44;
        else if(abs(loc.x)>9. && abs(loc.x)<15.6 && abs(loc.y)>9.)c*=.28;
        if(loc.z< -6. && mat==0.)c+=.085*color;
        if(mat==0.)c*=.75+.27*n3(loc*18.);
        if(interior<.5){
            float env=.4+.6*sat(reflected.z*.67+.5);
            c*=reflectivity*(.87+.16*oxide);
            c+=vec3(.12,.17,.185)*env*(.035+.46*pow(fres,3.5));
            c+=vec3(.2,.13,.08)*max(0.,.25-grime)*.16;
        }
    }
    if(mat!=3.&&mat!=8.&&mat!=2.&&mat!=10.){
        if(interior<.5){
            float vis=shade(n);
            c*=mix(vec3(.32,.41,.47),vec3(1.),vis);
        }
        c+=(eventGlow(fx0)+eventGlow(fx1)+eventGlow(fx2)+eventGlow(fx3))*(.074+c*.68);
        if(interior>.5){
            float key=sat(dot(n,normalize(vec3(-.25,.27,.9))));
            float lambert=sat(dot(n,normalize(vec3(.27,.69,.25))));
            vec2 cell=sin(loc.xy*vec2(1.89,1.7));
            c=c*.61+color*vec3(.46,.59,.62)*(.095+key*.63+lambert*.52)*(.81+.19*cell.x*cell.y);
        }else{
            c+=color*vec3(.034,.058,.072)*(.18+.62*sat(n.z)+.28*sat(n.y));
            c+=vec3(.18,.23,.24)*pow(fres,4.)*smoothstep(.11,.99,lit);
        }
    }
    if(mat!=3. && mat!=8. && mat!=10. && interior<.5){
        c+=warmReflection(fx0,n,v,rough)+warmReflection(fx1,n,v,rough)
          +warmReflection(fx2,n,v,rough)+warmReflection(fx3,n,v,rough);
    }
    // Warm bounce from the exhaust onto the lower bays, cold fill from the open sky.
    if(time>1165. && time<1180. && interior<.5 && abs(pos.y+103.)<20. && abs(pos.x)<21. && abs(pos.z)<7.){
        float up=smoothstep(1165.,1167.8,time)*(1.-smoothstep(1174.,1180.,time));
        float light=sat(dot(n,normalize(vec3(-.21,-.98,.25))));
        float foot=length(vec3(abs(pos.x)-16.68,abs(pos.y+103.)-14.,pos.z+5.08));
        c+=up*(vec3(.73,.622,.51)*light*(.24+.6*sat(color.g))+
                 vec3(.59,.187,.07)*exp(-.39*foot)*(.78+.45*n3(loc*.4+time*17.)));
    }
    result=vec4(c,depth);
}

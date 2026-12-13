in vec3 pos,loc,norm,color;
flat in float mat;
in vec2 uv;
out vec4 result;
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
    if(mat==4.){
        vec3 base=texture(atlas,uv).rgb*color;
        c=pow(base,vec3(2.2))*(1.+.075*fres);
        c+=vec3(.006,.008,.01)*sq(fres);
    }else if(mat==2.){
        vec3 w=normalize(vec3(v.xy,0.));
        float a=dot(n,w),b=dot(n.xy,vec2(-w.y,w.x));
        float rim=exp(-sq((b-.56)*4.8))*.25+exp(-sq((b+.78)*4.1))*.23;
        float m=exp(-sq((b+.3)*5.2))*.021;
        float width=max(.001,fwidth(b));
        c=(.005+mix(rim*.57+m,.061,smoothstep(.3,1.42,width)))*vec3(.69,.93,1.)*color;
    }else if(mat==3.)c=color;
    else{
        float nearHull=1.-smoothstep(22.,35.,length(loc.xy));
        float ao=.2+.8*smoothstep(2.,10.,length(loc.xy));
        float under=step(loc.z,-3.)*nearHull;
        float spec=pow(sat(dot(reflect(-v,n),sun)),46.);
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
    }
    result=vec4(c,depth);
}

in vec2 tc;
out vec4 light;
uniform vec3 forward,rdx,rdy,eye;
uniform sampler2D hull,sky,grain;
uniform sampler3D vol;
uniform float clock,fire;
uniform vec2 pixel;
vec3 backdrop(vec2 uv){
    vec3 bg=texture(sky,uv).rgb;
    vec2 st=uv/pixel-.5;
    ivec2 p=ivec2(floor(st));
    vec2 f=fract(st);
    vec3 c=vec3(0.);
    for(int i=0;i<4;i++){
        ivec2 offset=ivec2(i&1,i>>1);
        vec4 a=texelFetch(hull,clamp(p+offset,ivec2(0),textureSize(hull,0)-1),0);
        vec2 w=mix(1.-f,f,vec2(offset));
        c+=(a.w<=0.?bg:a.rgb)*w.x*w.y;
    }
    return c;
}
float n3(vec3 p){return texture(vol,p/128.).r;}
void main(){
    vec3 ray=normalize(forward+rdx*(2.*tc.x-1.)+rdy*(2.*tc.y-1.));
    vec4 hit=texelFetch(hull,ivec2(gl_FragCoord.xy),0);
    float depth=hit.w<=.0?15200.:hit.w;
    vec3 lit=vec3(0.);
    float scatter=0.,shimmer=0.;
    float xy2=dot(ray.xy,ray.xy);
    if(fire>.002)for(int k=0;k<4;k++){
        vec2 sg=vec2(k>=2?1.:-1.,(k&1)==1?1.:-1.);
        vec3 port=vec3(sg*vec2(17.369,12.27),-5.01);
        vec3 R=port-eye;
        float d=dot(R.xy,ray.xy)/max(.000001,xy2);
        float entry=R.z/(abs(ray.z)<.000001?.000001:ray.z);
        float lo=ray.z<0.?max(0.,entry):0.;
        float hi=ray.z>0.?min(depth,entry):depth;
        float axis=clamp(d,lo,max(lo,hi));
        vec3 Q=ray*axis-R;
        float f=length(Q.xy),h=max(0.,-Q.z);
        if(hi>lo && f<min(26.,3.6+.148*h) && h<245.){
            vec3 X=vec3(Q.xy,Q.z*.194+clock*21.);
            float g=n3(X*.87+float(k)*6.7);
            float n=.71*g+.22*n3(X*2.54)+.07*n3(X*6.7);
            float plumeR=1.66+h*.079;
            float z=exp(-h*.009);
            float alpha=smoothstep(.13,6.,h)*(1.-smoothstep(141.,245.,h))*z;
            float gas=alpha*exp(-1.31*pow(f/plumeR,2.))*(.196+.504*n);
            gas*=smoothstep(0.,1.08,hi-lo);
            scatter+=gas;
            shimmer+=.69*alpha*exp(-1.116*pow(f/plumeR,2.));
            lit+=vec3(.403,.126,.067)*exp(-h*.154)*exp(-f*f*.147)*(.314+.619*n);
        }
        if(dot(R,ray)<-5.)continue;
        float toAxial=dot(R,ray);
        if(toAxial<depth+2.3){
            vec3 bulb=R-vec3(0,0,.69);
            vec3 q=ray*clamp(dot(bulb,ray),0.,depth)-bulb;
            float rim=exp(-dot(q,q)*.176)*smoothstep(-2.1,.31,depth-toAxial);
            lit+=vec3(.202,.073,.036)*rim;
        }
        if(hi<lo || f>7. || toAxial< -6. || toAxial>depth+5.)continue;
        for(int m=0;m<2;m++){
            vec3 J=R+vec3(m==0?-1.03:1.03,.0,.0);
            float origin=dot(J-vec3(0.,0.,1.41),ray);
            float v0=max(origin-2.74,lo);
            float v1=min(origin+2.74,hi);
            if(v0>=v1)continue;
            float inc=(v1-v0)/8.;
            float tau=0.;
            vec3 hot=vec3(0.);
            for(int i=0;i<8;i++){
                vec3 q=ray*(v0+(float(i)+.5)*inc)-J;
                float h=-q.z;
                float n=n3(vec3(q.xy*3.,q.z*1.76+clock*45.+float(k)*12.));
                float z=max(0.,h/(.825+.34*n));
                float cone=max(.11,.543+.177*n-.085*z);
                float r=dot(q.xy,q.xy)/(cone*cone);
                float strength=inc*exp(-r*1.441)*(1.-smoothstep(.667,3.1,z));
                vec3 core=mix(vec3(1.325,.932,.625),vec3(.754,.451,.717),smoothstep(.26,1.76,z));
                hot+=core*strength*1.58*exp(-tau*.55);
                tau+=strength;
            }
            lit+=hot;
        }
    }
    vec3 scene=hit.w<=.0?texture(sky,tc).rgb:hit.rgb;
    // Contact darkening from neighbouring geometry, scaled to scene depth.
    if(depth<140.){
        float reach=clamp(746./max(depth,4.),3.,52.);
        float slant=.0;
        vec2 radial=vec2(.899,.43589);
        for(int k=1;k<14;k++){
            float r=reach*(float(k)*.077);
            float a=texture(hull,tc+pixel*radial*r).w;
            float b=texture(hull,tc-pixel*radial*r).w;
            float h=depth-a,j=depth-b;
            float m=(.039+r*.0031*depth);
            float ka=smoothstep(.003,.66*m,abs(h))*(1.-smoothstep(m,4.*m,abs(h)))*sign(h);
            float kb=smoothstep(.003,.66*m,abs(j))*(1.-smoothstep(m,4.*m,abs(j)))*sign(j);
            slant+=max(.0,ka+kb);
            radial=mat2(-.7374,.6755,-.6755,-.7374)*radial;
        }
        scene*=1.-min(.323,slant*.023);
    }
    if(shimmer>.003){
        vec2 n=vec2(n3(vec3(tc*vec2(66.,34.),clock*1.8)),n3(vec3(tc*vec2(149.,87.),clock*4.6)))-.5;
        scene=backdrop(tc+pixel*n*vec2(7.,2.)*fire*shimmer);
    }
    scene=mix(scene,vec3(.904,.878,.843),clamp(fire*scatter,.0,.744));
    scene+=fire*lit*.848;
    light=vec4(scene,1.);
}

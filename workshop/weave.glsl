uniform mat4 baseMap[6],chairMap[6],headMap[6];
uniform vec4 gRect[6],gPlace[6],gPosture[6],gBlend[6];
uniform sampler2D clothBook,clothMask;
uniform float sampleCount,daylight;
uniform vec3 anchorL[6],anchorR[6];
uniform vec4 lamp;
vec3 warpUniform(vec3 v,float part,vec4 pose,int obs){
    if(part==1. && role>=30 && role<=40){
        float left=1.-smoothstep(-7.1,1.,v.x);
        float right=smoothstep(-1.,7.1,v.x);
        float lift=max(.0,-pose.x);
        float press=5.49*left*lift*lift+3.56*right*pow(max(.0,pose.x),2.);
        float top=smoothstep(-19.74,-1.1,v.y);
        if(seatNo==2.){
            press=press*.824+left*(1.893+2.967*lift)*smoothstep(-10.3,-1.83,v.z);
            if(role==30 && v.y< -41.)v.y-=.538*smoothstep(40.,53.,-v.y);
        }
        float outer=smoothstep(4.91,9.01,abs(v.x))*(1.-smoothstep(18.77,23.,abs(v.x)));
        float torus=smoothstep(-19.06,-7.44,v.z)*(1.-smoothstep(2.42,9.71,v.z));
        float force=outer*torus*smoothstep(-17.98,.88,v.y);
        float shield=smoothstep(-8.37,2.774,v.z);
        v.y-=(.63+press)*top;
        if(seatNo==1.){
            float turn=max(.0,pose.x);
            float fold=force*right;
            v.y+=shield*press*top*.748;
            v.y-=fold*(1.061+2.669*turn)*(1.-.672*shield);
            v.z-=fold*(.218+.151*turn);
            // The floating end of the zip rolls towards the chest
            // as the jaw comes forward. The edge stays clear of the lips.
            float curled=smoothstep(.531,.876,turn);
            float opening=smoothstep(-14.79,-7.21,v.y)*smoothstep(-.62,4.18,v.z);
            v.y-=opening*(3.519-2.324*curled*right+left*1.133);
            v.x+=opening*(right*(.736+1.431*curled)-.672*left);
            v.z+=.462*opening;
            if(uv.x>1.5 && uv.x<2.5){
                float unzip=curled*smoothstep(-17.1,-10.2,v.y)*smoothstep(-3.71,3.247,v.z);
                v.x+=2.094*unzip*right;
                v.z-=3.162*unzip;
                v.y+=unzip*(-1.423+2.621*smoothstep(3.937,7.814,v.x));
            }
            if(uv.x>2.5){
                float support=smoothstep(-10.23,-2.4,v.y)*smoothstep(5.37,11.137,v.x);
                v.y+=support*curled*2.197;
                v.z-=.813*support;
            }
        }else if(seatNo==2.){
            float fold=force*left;
            v.y-=fold*(1.137+4.634*lift)+right*force*(1.871+1.221*max(.0,pose.x));
            v.z+=fold*(.178+.716*lift);
            float pin=left*force*smoothstep(.365,.811,lift);
            v.y-=pin*2.286;
            v.x-=pin*.717;
            v.z-=pin*.784;
            // The resilient roll deforms under the lower ear and
            // headset. Keep the same response in the material lookup.
            vec3 pinA=length(v.xz-anchorL[obs].xz)<length(v.xz-anchorR[obs].xz)?anchorL[obs]:anchorR[obs];
            vec2 radial=(v.xz-pinA.xz)*vec2(1.,.872);
            float rr=dot(radial,radial);
            float contact=(1.-smoothstep(6.93,43.51,rr))*smoothstep(-16.,-4.,v.y);
            float indent=max(.0,v.y-pinA.y+3.842-.076*rr)*contact;
            v.y-=indent*.868;
            v.xz+=radial*indent*.041;
        }
    }else if(part==3. || part==4.){
        if(seatNo==2.){
            if(part==3.){
                float sx=1.-smoothstep(1.8,7.2,abs(abs(v.x)-23.18));
                float cap=-11.43-1.014*max(0.,v.z-1.17);
                float press=max(0.,v.y-cap)*(1.-smoothstep(14.,23.2,v.z));
                v.y-=press*sx*.852;
            }
            float w=part==4.?1.:smoothstep(18.,44.,v.z);
            float hand=1.-smoothstep(-4.5,3.6,v.x);
            v.y+=hand*w*pose.w;
            v.x+=hand*w*.981*pose.w;
            v.y+=pose.y*smoothstep(7.,20.,v.z);
        }else if(seatNo==1.){
            float w=part==4.?1.:smoothstep(2.1,20.1,v.z);
            float hand=smoothstep(5.89,6.871,v.x);
            v.y+=w*(hand*pose.y*2.932+(1.-hand)*pose.z*.676);
            v.x+=hand*w*pose.y*1.088;
            v.y+=hand*pose.y*smoothstep(20.,37.,v.z)*4.23;
            v.x+=hand*pose.y*smoothstep(29.,34.,v.z)*(v.x-14.)*.327;
        }
    }else if(part==5.)v.y+=pose.z*(.676+.324*smoothstep(-35.,-15.,v.y));
    if(seatNo==3. && role>=30 && role<=40){
        float neck=smoothstep(-29.4,-6.,v.y);
        if(part==1.)v.y-=(.37+2.63*smoothstep(7.1,23.,abs(v.x)))*neck;
        if(part==3.)v.y-=neck*1.314;
    }
    return v;
}
vec4 clothing(vec3 V,vec3 N){
    float piece=(role==23||role==24)?6.:bodyPart;
    if(piece<.5 || (piece!=6. && (role<30 || role>41)) || sampleCount<.5)return vec4(.0);
    // Differentiate before testing individual swatches. In a varying
    // branch texture() can otherwise pick an arbitrary mip at an edge.
    vec3 dx=dFdx(bindPoint),dy=dFdy(bindPoint);
    float total=.0,purity=.0;
    vec3 sum=vec3(.0);
    bool poseMat=piece==3. || piece==4.;
    vec3 vdir=piece==6.?headView:V;
    for(int j=0;j<6;j++){
        if(float(j)>=sampleCount)break;
        vec4 weight=gBlend[j];
        if(poseMat && weight.y<.0001)continue;
        mat4 M=piece==6.?headMap[j]:(piece<.5?chairMap[j]:baseMap[j]);
        vec3 toward=-normalize(vec3(M[0].w,M[1].w,M[2].w));
        float direct=dot(toward,vdir);
        if(direct<-.536)continue;
        vec3 v=warpUniform(bindPoint,piece,gPosture[j],j);
        vec4 q=M*vec4(v,1.);
        vec2 film=q.xy*vec2(.5,-.5)/q.w+.5;
        vec2 texel=gPlace[j].xy+gPlace[j].zw*film;
        if(any(lessThan(texel,gRect[j].xy)) || any(greaterThanEqual(texel,gRect[j].zw)))continue;
        vec4 mask=floor(textureLod(clothMask,texel,.0)*255.+.5);
        if(abs(mask.z-1.-piece)>.25)continue;
        float depth=(mask.x+mask.y/256.)-128.+baseMap[j][3].w;
        float dz=abs(depth-q.w);
        if(dz>1.28)continue;
        float matchId=abs(mask.w-float(role))<.5?1.:.374;
        vec3 n=piece==6.?normalize(bindNormal):N;
        float front=abs(dot(n,toward));
        float axis=.008+.992*pow(max(0.,direct),24.);
        float grazing=(.18+.82*smoothstep(.032,.427,front));
        float weightZ=1.-smoothstep(.168,1.34,dz);
        float confidence=matchId*weightZ*grazing*(1.-smoothstep(.548,1.712,1.-direct));
        vec4 a=M*vec4(dx,0.),b=M*vec4(dy,0.);
        vec2 scale=gPlace[j].zw*vec2(.48,-.48)/q.w;
        vec2 ds=scale*(a.xy-q.xy*(a.w/q.w));
        vec2 dt=scale*(b.xy-q.xy*(b.w/q.w));
        vec4 textile=textureGrad(clothBook,texel,ds,dt);
        if(textile.a<.02)continue;
        float influence=axis*confidence*weight.x*(poseMat?weight.y:1.);
        float mass=influence*textile.a;
        float brightness=1.;
        if(weight.z>.5)brightness=.691+.309*lamp.x;
        if(weight.w==30069.)brightness=1.+.141*lamp.x;
        sum+=textile.rgb*brightness*influence;
        total+=mass;
        purity=max(purity,confidence*weight.x*textile.a*(poseMat?weight.y:1.)*(.55+.45*pow(max(.0,direct),3.)));
    }
    return vec4(sum/max(total,.0001),smoothstep(.042,.391,total)*sqrt(max(.0,purity)));
}

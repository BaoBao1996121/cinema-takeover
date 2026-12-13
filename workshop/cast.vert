layout(location=0) in vec3 p;
layout(location=1) in vec3 n;
layout(location=2) in vec3 rgb;
layout(location=3) in float material;
layout(location=4) in vec2 coord;
layout(location=5) in vec3 pos0;
layout(location=6) in vec3 norm0;
layout(location=7) in vec3 pos1;
layout(location=8) in vec3 norm1;
uniform float handPhase,bodyPart;
uniform vec3 bodyMotion,earL,earR;
uniform mat4 VP,model;
uniform float jaw,seatNo,yoke;
uniform vec2 cloth;
out vec3 point,local,normal,diffuse,bindPoint,bindNormal;
flat out int role;
out vec2 uv;
void main(){
    role=int(material+.5);
    bindPoint=p;bindNormal=n;
    uv=coord;
    local=p;
    vec3 warpNormal=n;
    if(bodyPart==3. || bodyPart==4.){
        local+=mix(pos0,pos1,handPhase)*(1./320.);
        warpNormal+=mix(norm0,norm1,handPhase)*(1./14736.);
        if(seatNo==2.){
            if(bodyPart==3.){
                // Keep the upper sleeve inside the clearance envelope of
                // the rigid shoulder bar. The cuff is outside this region.
                float sx=1.-smoothstep(1.8,7.2,abs(abs(local.x)-23.18));
                float cap=-11.43-1.014*max(0.,local.z-1.17);
                float press=max(0.,local.y-cap)*(1.-smoothstep(14.,23.2,local.z));
                local.y-=press*sx*.852;
            }
            float w=bodyPart==4.?1.:smoothstep(18.,44.,local.z);
            float hand=1.-smoothstep(-4.5,3.6,local.x);
            local.y+=hand*w*bodyMotion.z;
            local.x+=hand*w*.981*bodyMotion.z;
            local.y+=bodyMotion.x*smoothstep(7.,20.,local.z);
        }else if(seatNo==1.){
            float w=(bodyPart==4.?1.:smoothstep(2.1,20.1,local.z));
            // Separate the hands in bind pose. The lap thumb must never
            // inherit the downward stroke of the bouquet.
            float hand=smoothstep(5.89,6.871,local.x);
            local.y+=w*(hand*bodyMotion.x*2.932+(1.-hand)*bodyMotion.y*.676);
            local.x+=hand*w*bodyMotion.x*1.088;
            local.y+=hand*bodyMotion.x*smoothstep(20.,37.,local.z)*4.23;
            local.x+=hand*bodyMotion.x*smoothstep(29.,34.,local.z)*(local.x-14.)*.327;
        }
    }
    if(seatNo==1. && bodyPart==5.)local.y+=bodyMotion.y*(.676+.324*smoothstep(-35.,-15.,local.y));
    if(seatNo==2. && bodyPart==1. && material==30. && p.y< -41.){
        float pad=smoothstep(40.,53.,-p.y);
        local.y-=.538*pad;
    }
    if(role==20 || role==25 || role==21){
        float chin=smoothstep(6.775,8.58,-local.y)*smoothstep(-4.682,3.82,local.z);
        if(role==21)chin*=coord.y;
        local.y-=jaw*.514*chin;
        local.z-=jaw*.111*chin;
    }
    point=(model*vec4(local,1.)).xyz;
    normal=mat3(model)*warpNormal;
    if(role==21){
        mat3 R=mat3(model);
        float w=coord.x;
        float h=sqrt(max(.00001,1.+R[0].x+R[1].y+R[2].z))*.5;
        vec3 axis=vec3(R[1].z-R[2].y,R[2].x-R[0].z,R[0].y-R[1].x)/max(.00001,4.*h);
        vec4 Q=normalize(mix(vec4(.0,.0,.0,1.),vec4(axis,h),w));
        vec3 pivot=vec3(.0,-6.44,-4.884);
        vec3 shift=R*pivot+model[3].xyz-pivot;
        vec3 v=local-pivot;
        point=local+w*(.38+.62*smoothstep(.25,.928,w))*shift+2.*cross(Q.xyz,cross(Q.xyz,v)+Q.w*v);
        normal=n+2.*cross(Q.xyz,cross(Q.xyz,n)+Q.w*n);
    }else if(role>=30 && role<=40 && cloth.x>=0.){
        float left=1.-smoothstep(-7.1,1.,p.x);
        float right=smoothstep(-1.,7.1,p.x);
        float press=5.49*left*pow(cloth.x,2.)+3.56*right*pow(cloth.y,2.);
        if(seatNo==2.)press=press*.824+left*(1.893+2.967*cloth.x)*smoothstep(-10.3,-1.83,p.z);
        float top=smoothstep(-19.74,-1.1,p.y);
        if(seatNo>.1 && yoke<.5)top=0.;
        point.y-=(.63+press)*top;
        // Soft collar compresses beneath a turn toward that shoulder.
        // Do not move the hard seat bar or the uniform underneath.
        float outer=smoothstep(4.91,9.01,abs(p.x))*(1.-smoothstep(18.77,23.,abs(p.x)));
        float torus=smoothstep(-19.06,-7.44,p.z)*(1.-smoothstep(2.42,9.71,p.z));
        float force=outer*torus*smoothstep(-17.98,.88,p.y);
        if(seatNo==1.){
            float fold=force*right;
            // The shoulder belt compresses the roll behind the ear, but
            // the stiff zip guard in front stays upright.
            float shield=smoothstep(-8.37,2.774,p.z);
            point.y+=shield*press*top*.748;
            point.y-=fold*(1.061+2.669*cloth.y)*(1.-.672*shield);
            point.z-=fold*(.218+.151*cloth.y);
            // The floating end of the zip rolls towards the chest
            // as the jaw comes forward. The edge stays clear of the lips.
            float curled=smoothstep(.531,.876,cloth.y);
            float opening=smoothstep(-14.79,-7.21,point.y)*smoothstep(-.62,4.18,point.z);
            point.y-=opening*(3.519-2.324*curled*right+left*1.133);
            point.x+=opening*(right*(.736+1.431*curled)-.672*left);
            point.z+=.462*opening;
            if(coord.x>1.5 && coord.x<2.5){
                float unzip=curled*smoothstep(-17.1,-10.2,point.y)*smoothstep(-3.71,3.247,point.z);
                point.x+=2.094*unzip*right;
                point.z-=3.162*unzip;
                point.y+=unzip*(-1.423+2.621*smoothstep(3.937,7.814,point.x));
            }
            if(coord.x>2.5){
                float support=smoothstep(-10.23,-2.4,point.y)*smoothstep(5.37,11.137,point.x);
                point.y+=support*curled*2.197;
                point.z-=.813*support;
            }
        }else if(seatNo==2.){
            float fold=force*left;
            point.y-=fold*(1.137+4.634*cloth.x)+right*force*(1.871+1.221*cloth.y);
            point.z+=fold*(.178+.716*cloth.x);
            float pin=left*force*smoothstep(.365,.811,cloth.x);
            point.y-=pin*2.286;
            point.x-=pin*.717;
            point.z-=pin*.784;
            // The resilient roll deforms under the lower ear and
            // headset. Keep the same response in the material lookup.
            vec3 pinA=length(point.xz-earL.xz)<length(point.xz-earR.xz)?earL:earR;
            vec2 radial=(point.xz-pinA.xz)*vec2(1.,.872);
            float rr=dot(radial,radial);
            float contact=(1.-smoothstep(6.93,43.51,rr))*smoothstep(-16.,-4.,point.y);
            float indent=max(.0,point.y-pinA.y+3.842-.076*rr)*contact;
            point.y-=indent*.868;
            point.xz+=radial*indent*.041;
        }
    }
    if(seatNo==3. && role>=30 && role<=40){
        float neck=smoothstep(-29.4,-6.,point.y);
        float collar=smoothstep(7.1,23.,abs(point.x));
        if(bodyPart==1.)point.y-=(.37+2.63*collar)*neck;
        if(bodyPart==3.)point.y-=neck*1.314;
        if(bodyPart==.0)point.y-=2.271*neck*smoothstep(14.9,20.,abs(point.x))*smoothstep(-20.,-7.,point.z);
    }
    diffuse=rgb;
    gl_Position=VP*vec4(point,1.);
}

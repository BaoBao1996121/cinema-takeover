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
/* wake */
void main(){
    vec3 ray=normalize(forward+rdx*(2.*tc.x-1.)+rdy*(2.*tc.y-1.));
    vec4 hit=texelFetch(hull,ivec2(gl_FragCoord.xy),0);
    float depth=hit.w<=.0?15200.:hit.w;
    vec4 alt=texture(sky,tc);
    // Zero means no opaque terrain. Never filter that sentinel into
    // a valid foreground distance at the pit edge.
    alt.w=texelFetch(sky,min(textureSize(sky,0)-1,ivec2(tc*textureSize(sky,0))),0).w;
    bool visible=hit.w>.0 && (alt.w<=.0 || hit.w<alt.w);
    vec3 scene=visible?hit.rgb:alt.rgb;
    if(!visible)depth=alt.w>.0?alt.w:15200.;
    // Contact darkening from neighbouring geometry, scaled to scene depth.
    if(visible && depth<140.){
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
    // Signed range for camera exposure. Negative means moving with the
    // cabin, positive means fixed to the port. A distant sky rotates.
    vec3 P=eye+ray*depth;
    bool onLift=abs(P.x)<21.4 && abs(P.y)<16.44 && abs(P.z)<9.411;
    if(stage==28. && sourceFrame<=29135.21 && abs(P.y)<10.8 && abs(P.x)<26.99 &&
       P.z> -12.6 && P.z<2.724 && (P.z< -9.32 || abs(P.y)<7.75))onLift=true;
    float motion=onLift?-depth:depth;
    if(!visible && alt.w<=.0)motion=6794.;
    if(hasFriends>.5 && length(P-companionA)<27.5)motion=-depth;
    if(hasFriends>1.5 && length(P-companionB)<27.5)motion=-depth;
    scene=scatterWake(ray,depth,scene,tc,motion);
    vec4 seaMist=marineCloud(ray,depth);
    scene=seaMist.rgb+scene*(1.-seaMist.a);
    vec4 groundMist=portCloud(ray,depth,motion);
    scene=groundMist.rgb+(1.-groundMist.a)*scene;
    light=vec4(scene,motion);
}

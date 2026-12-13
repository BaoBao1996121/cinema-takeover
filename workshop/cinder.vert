// Seed individual streaks at the four running guides. Each pair of
// endpoint positions describes a section of a short parabolic path.
uniform mat4 VP;
uniform float clock,stage,friction;
uniform vec3 eye;
uniform vec2 pixel;
out vec3 world,col;
out vec2 uv;
float rand1(float x){
    vec3 a=fract(vec3(x)*vec3(.0931,.1097,.0983));
    a+=dot(a,a.yzx+19.91);
    return fract((a.x+a.y)*a.z);
}
void main(){
    int index=gl_VertexID/6;
    int id=gl_VertexID%6;
    int port=index&3;
    vec2 signXY=vec2(port<2?-1.:1.,(port&1)==0?-1.:1.);
    float seed=float(index)+.17;
    float life=mix(.121,.246,rand1(seed+13.2));
    if(stage==8.)life*=1.474;
    float t=clock/life+rand1(seed+29.);
    float u=fract(t);seed+=floor(t)*5.27;
    float angle=6.283185*rand1(seed);
    float scatter=rand1(seed+5.09);
    vec2 axis=vec2(cos(angle),sin(angle));
    vec3 origin=vec3(signXY*vec2(13.83,10.085)+axis*(.37+.598*scatter),7.39);
    float speed=mix(38.,157.,rand1(seed+3.01));
    vec3 vel=vec3(axis*(1.48+pow(scatter,2.5)*21.16),speed);
    vec3 gravity=vec3(.0,.0,-27.31);
    bool end=id==2 || id==4 || id==5;
    float across=id==0 || id>=3 && id!=4?-1.:1.;
    float head=life*u;
    float tail=max(.0,head-.022-.049*rand1(seed+13.656));
    vec3 P=origin+tail*(vel+tail*gravity);
    vec3 Q=origin+head*(vel+head*gravity);
    vec4 lo=VP*vec4(P,1.);
    vec4 hi=VP*vec4(Q,1.);
    vec2 delta=(hi.xy/max(.001,hi.w)-lo.xy/max(.001,lo.w))/pixel;
    vec2 side=vec2(-delta.y,delta.x)/max(.01,length(delta));
    vec4 clip=end?hi:lo;
    float radius=.032+.052*rand1(seed+6.459);
    float w=max(.71,radius/(pixel.x*max(clip.w,.01)));
    clip.xy+=pixel*w*clip.w*across*side;
    gl_Position=clip;
    world=end?Q:P;
    uv=vec2(across,end?1.:0.);
    float intensity=mix(.186,.617,rand1(seed+8.7))*(1.-u)*(.81+.19*sin(31.*clock+float(port)));
    float level=stage==8.?1.463:.604;
    col=vec3(1.,.584,.402)*intensity*level*friction*clamp(.886*radius/(w*pixel.x*max(clip.w,.1)),.0,1.);
    if(lo.w<.13 || hi.w<.13)gl_Position=vec4(2.);
}

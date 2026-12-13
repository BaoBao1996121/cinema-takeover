// All intersections in the observation aircraft's local frame. The glass moves with the set.
uniform sampler2D flightGlass;
uniform float onDeck;
uniform vec3 deckO, deckR, deckD, deckZ;
vec3 deckLight(vec3 c,vec3 rayDir,float lim){
    if(onDeck<.5)return c;
    vec3 d=vec3(dot(rayDir,deckR),dot(rayDir,deckD),dot(rayDir,deckZ));
    vec3 a=vec3(1./.678,1./2.09,1./.534);
    vec3 o=deckO-vec3(0.,.05,-.212);
    vec3 dir=d*a, rel=o*a;
    float dd=dot(dir,dir);
    float b=dot(dir,rel),q=dot(rel,rel)-1.;
    float det=b*b-dd*q;
    if(det>.0){
        float t=(-b+sign(-q)*sqrt(det))/dd;
        vec3 p=deckO+t*d;
        if(t>0.&&t<lim&&p.z>-.126-.194*p.y){
            vec3 n=normalize((o+t*d)*a*a);
            float fres=pow(1.-abs(dot(n,d)),4.);
            vec3 bounce=reflect(d,n);
            float reflectSun=sat(dot(deckR*bounce.x+deckD*bounce.y+deckZ*bounce.z,sun));
            vec2 xy=vec2(atan(p.x,p.z+.212),p.y);
            float grime=fb(xy*vec2(42.,61.));
            float smudge=fb(xy*vec2(17.,6.));
            float hair=smoothstep(.76,.97,n2(xy*vec2(327.,7.)));
            float dust=.022*smudge+.022*grime+.045*hair*grime;
            vec3 sky=vec3(.21,.31,.35)+vec3(.92,.87,.72)*pow(reflectSun,8.);
            if(q<0.){
                vec3 reflection=vec3(.085,.126,.118)+.72*vec3(.65,.74,.69)*pow(sat(dot(sun,rayDir)),4.);
                float arc=p.z+.015+.34*p.x*p.x;
                reflection+=vec3(.073,.116,.121)*exp(-abs(arc)*72.);
                reflection+=dust*vec3(.72,.89,1.)+vec3(.23,.19,.15)*pow(sat(.56-.58*d.x),6.);
                c=c*vec3(.33,.41,.47)*(.97-.13*smudge)+reflection*.72;
                float flare=smoothstep(.31,.91,-d.x);
                float scatter=pow(sat(dot(d,normalize(vec3(-.75,1.,.16)))),17.);
                float film=fb(2.7*xy);
                c+=vec3(.253,.228,.19)*scatter*(.55+.56*film)+vec3(.11,.135,.146)*flare;
                c+=vec3(.073,.105,.091)*pow(sat(1.-abs(arc)*9.),3.);
                float smear=fb(vec2(5.2,57.)*xy);
                c+=vec3(.063,.054,.048)*smoothstep(.18,.6,smear)*scatter;
                c+=vec3(.015,.051,.045)*smoothstep(.35,.66,grime)*smoothstep(.24,.48,smudge);
            }else{
                c=mix(c*vec3(.41,.73,.74),sky,.31+.61*fres)+vec3(2.,1.8,1.6)*pow(reflectSun,210.);
            }
        }
    }
    float div=d.y-.39*d.z;
    if(abs(div)<.001)return c;
    float range=(.785-deckO.y+.39*deckO.z)/div;
    if(range<.01||range>lim)return c;
    vec3 at=deckO+d*range;
    vec2 uv=vec2(at.x/.633+.5,(at.z+.332)/.322);
    float edge=min(min(uv.y,1.-uv.y),.50-.15*smoothstep(.26,1.,uv.y)-abs(uv.x-.5));
    if(edge>0.){
        c*=vec3(.53,.614,.59);
        c+=vec3(.039,.052,.052)*exp(-edge*200.);
        // Head motion shifts the reflected markings relative to the edges.
        vec2 optic=uv+deckO.xz*vec2(-1.03,-1.81);
        float r=.024*sin(time*1.31);
        optic=mat2(cos(r),sin(r),-sin(r),cos(r))*(optic-.5)+.5;
        vec3 markings=texture(flightGlass,optic).rgb;
        float fade=smoothstep(.32,.89,d.y)*(1.-smoothstep(.11,.54,length(deckO)));
        c+=markings*vec3(.51,.62,.23)*fade;
        c+=texture(flightGlass,optic+.002).rgb*vec3(.07,.11,.06)*fade;
    }
    return c;
}

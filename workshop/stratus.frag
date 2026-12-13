in vec2 tc;
out vec4 result;
uniform sampler3D vol;
uniform vec3 eye,rdx,rdy,forward,sun;
uniform float altitude,clock;
float noiseAt(vec3 p){return texture(vol,p/128.).r;}
float cloudField(vec3 p){
    float m=noiseAt(p)*.47;
    m+=noiseAt(p*2.07+vec3(.5,11.,13.))*.25;
    m+=noiseAt(p*4.16+13.)*.129;
    m+=noiseAt(p*8.62+12.)*.081;
    m+=noiseAt(p*17.38)*.046;
    m+=noiseAt(p*34.42+21.)*.024;
    return m;
}
vec3 clouds(vec3 ray,vec3 org,vec3 base){
    // Two cloud decks, located in metres. Broad curvature avoids the
    // paper-thin horizon of a planar sky when looking straight down.
    float z=ray.z;
    float deck=2380.,r=3400.;
    float y=deck-org.z;
    float x=-r*z;
    float t=max(90.,x+sqrt(max(.0,x*x+y*(2.*r+y))));
    vec3 look=ray*t+org;
    vec3 p=look*.001375+vec3(1.7,1.8,9.2);
    p.z*=.74;
    float v=cloudField(p);
    float forwardSun=pow(clamp(dot(ray,sun),0.,1.),4.);
    float farfade=smoothstep(-.144,.082,z)*(1.-smoothstep(1580.,3190.,org.z));
    float cloud=smoothstep(.519,.633,v)*farfade;
    if(cloud>0.){
        float side=cloudField(p+sun*.119);
        float light=clamp(.59+2.68*(v-side)+1.09*(.571-v),0.,1.);
        vec3 cotton=mix(vec3(.582,.659,.692),vec3(1.,.996,.964),light+.09*forwardSun);
        cotton+=.059*pow(1.-cloud,2.);
        base=mix(base,cotton,cloud);
    }
    return base;
}
void main(){
    vec3 ray=normalize(forward+rdx*(2.*tc.x-1.)+rdy*(2.*tc.y-1.));
    vec3 org=eye+vec3(clock*1.6,.0,altitude);
    float end=clamp(.78*ray.z+.29,0.,1.);
    float s=max(.0,dot(ray,sun));
    vec3 color=mix(vec3(.562,.669,.682),vec3(.453,.585,.651),end);
    color+=vec3(.11,.091,.065)*pow(s,5.)+.18*pow(s,18.);
    color+=vec3(.04,.04,.032)*pow(max(.0,.7-ray.x*.5),3.);
    color+=.078*exp(-abs(ray.z)*17.);
    if(ray.z>-.157)color=clouds(ray,org,color);
    if(ray.z<0.){
        float d=-max(2.,org.z)/min(-.001,ray.z);
        vec3 pos=org+d*ray;
        vec3 p=pos*vec3(.00148,.00148,.0006);
        float continent=cloudField(p+vec3(3.51,21.3,3.));
        float land=smoothstep(.511,.529,continent);
        vec3 sea=mix(vec3(.225,.382,.411),vec3(.311,.412,.417),smoothstep(.39,.55,continent));
        float scatter=pow(max(.0,dot(reflect(ray,vec3(.0,.0,1.)),sun)),49.);
        sea+=vec3(.39,.361,.318)*scatter;
        vec3 coast=mix(vec3(.201,.273,.244),vec3(.521,.541,.434),smoothstep(.477,.688,continent));
        vec3 surface=mix(sea,coast,land);
        surface+=vec3(.045,.041,.032)*(noiseAt(p*29.)-.5);
        surface+=.062*smoothstep(.432,.54,continent)*(1.-land);
        float fog=exp(-d*.00035)*smoothstep(.0,.118,-ray.z);
        color=mix(color,surface,fog);
    }
    result=vec4(color,1.);
}

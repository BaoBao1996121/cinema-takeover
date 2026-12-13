// Separable low-throughput light scatter. Keep a signed colour buffer
// through the reductions so a window can illuminate unexposed highlights.
in vec2 tc;
out vec4 col;
uniform sampler2D tex;
uniform vec2 stepSize;
uniform float gate;
void main(){
    vec3 light=vec3(0.);
    float norm=.0;
    for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){
        vec2 z=vec2(float(x),float(y));
        vec3 c=texture(tex,tc+stepSize*z).rgb;
        float k=(x==0?2.:1.)*(y==0?2.:1.);
        float peak=max(max(c.r,c.g),c.b);
        float amount=.23*smoothstep(.13,.42,peak)+.77*smoothstep(.41,.98,peak);
        light+=k*(gate>.5?c*amount:c);
        norm+=k;
    }
    col=vec4(light/norm,1.);
}

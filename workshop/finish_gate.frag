in vec2 tc;
out vec4 pixelOut;
uniform sampler2D original,projection,geometry;
uniform float weight,travel,turn,recorded,halfGate,measured,centre;
uniform vec2 pixel;
uniform vec3 sourceD,sourceX,sourceY,viewD,viewX,viewY,delta;
uniform float farLimit;
uniform sampler2D sourceTex,refMesh;
void main(){
    vec3 physical=texture(original,tc).rgb;
    vec4 coat=texelFetch(projection,ivec2(gl_FragCoord.xy),0);
    float gate=abs(tc.y-.5);
    float bounds=step(gate,halfGate);
    float black=1.-smoothstep(.62,.85,max(travel,turn));
    float coverage=weight;
    float distance=texelFetch(geometry,ivec2(gl_FragCoord.xy),0).a;
    if(measured>.5){
        // Inverse projection onto the real, independently rendered car.
        // Ignore a sample if a nearer part occluded it in the reference pose.
        vec3 ray=normalize(viewD+viewX*(tc.x-.5)+viewY*(tc.y-.5));
        bool hull=distance>.0 && distance<farLimit;
        float travelX=max(travel,turn);
        vec3 P=delta+ray*(hull?distance:2300.);
        vec3 clip=vec3(dot(P,sourceX),dot(P,sourceY),dot(P,sourceD));
        vec2 uv=.5+clip.xy/max(.01,clip.z)*vec2(1.,-1.);
        float inside=min(min(uv.x,uv.y),min(1.-uv.x,1.-uv.y));
        float alive=max(0.,min(1.,inside*91.));
        vec4 recordedPoint=texture(refMesh,vec2(uv.x,1.-uv.y));
        float behind=smoothstep(.062,.4,abs(recordedPoint.a-length(P)));
        float seen=hull?1.-behind:1.-step(.01,recordedPoint.a);
        float bg=1.-smoothstep(.0,.223,travelX);
        float exposure=hull?weight:weight*bg;
        float ok=mix(1.,alive*seen,smoothstep(0.,.111,travelX));
        vec3 c=texture(sourceTex,uv).rgb;
        float window=halfGate+(.502-halfGate)*smoothstep(.021,.623,travelX);
        vec3 rgb=mix(physical,c,ok*exposure);
        if(travelX<=.000001){
            vec2 q=(tc-.5)*vec2(1.,-.5/halfGate)+.5;
            rgb=texture(sourceTex,q).rgb;
        }
        pixelOut=vec4(rgb*step(gate,window),1.);
        return;
    }
    if(coat.a<=.001){
        coverage=0.;
        if(measured<.5 && bounds>.5 && black>.7){
            // Select the far bank of an occluding contour. The search is
            // bounded and short. Large disocclusions expose the rebuilt set.
            for(int i=1;i<=6;i++){
                float k=float(i*i);
                vec4 a=texture(projection,tc+vec2(pixel.x*k,0.));
                vec4 b=texture(projection,tc-vec2(pixel.x*k,0.));
                vec4 c=texture(projection,tc+vec2(0.,pixel.y*k));
                vec4 d=texture(projection,tc-vec2(0.,pixel.y*k));
                vec4 best=(a.a>b.a?a:b);
                best=best.a>c.a?best:c;
                best=best.a>d.a?best:d;
                if(best.a>.001){
                    coat=best;
                    coverage=weight;
                    break;
                }
            }
        }
    }
    // Leave a depth-only shot through a short, single optical dip. Do not
    // superimpose two unrelated people over one another during a wide move.
    float outWeight=smoothstep(.451,.998,weight);
    float inWeight=1.-smoothstep(.0,.594,weight);
    vec3 rgb=coat.rgb*bounds*outWeight+physical*inWeight;
    if(coverage<=.0 && weight>.865)rgb=vec3(.009,.012,.014)*bounds;
    pixelOut=vec4(rgb,1.);
}

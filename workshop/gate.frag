in vec2 uv;
in float rangeZ;
in vec3 difference;
uniform sampler2D photo;
uniform float movement;
out vec4 fragment;
void main(){
    // At a depth edge the connecting triangles may be seen nearly edge-on.
    // Reject them instead of stretching a face across the newly visible background.
    vec2 ix=dFdx(uv)*vec2(1920,692),iy=dFdy(uv)*vec2(1920,692);
    float fold=ix.y*iy.x-ix.x*iy.y;
    float corner=fwidth(rangeZ)/max(.001,rangeZ);
    if(movement>.001 && (fold<.034 || (fold<.17 && corner>.019) || corner>.194))discard;
    vec2 missing=uv-clamp(uv,0.,1.);
    vec3 c=texture(photo,uv).rgb;
    if(dot(missing,missing)>.0000001){
        // Continue the outer few centimetres of a capture with a soft,
        // dark edge. The mirrored footprint cannot cross an actor.
        vec2 q=clamp(uv,0.,1.)-sign(missing)*min(vec2(.052),abs(missing)*.619);
        float ext=smoothstep(.0,.15,length(missing));
        vec2 k=vec2(.0023,.0073)*(.35+1.7*ext);
        c=.244*texture(photo,q).rgb;
        c+=.189*(texture(photo,q+k).rgb+texture(photo,q-k).rgb);
        k.x=-k.x;
        c+=.189*(texture(photo,q+k).rgb+texture(photo,q-k).rgb);
        c*=1.-ext*.63;
    }
    fragment=vec4(c,length(difference));
}

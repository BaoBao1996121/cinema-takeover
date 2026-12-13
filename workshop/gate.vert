// Indexed grid built in the physical reference camera. gl_VertexID indexes
// the same sample in both adjacent triangles. The current VP is independent.
uniform sampler2D relief,metric,meshDepth;
uniform vec2 grid,invMap;
uniform vec3 base,dx,dy,delta;
uniform float customRelief,terrain,farLayer;
uniform mat4 VP;
out vec2 uv;
out float rangeZ;
out vec3 difference;
void main(){
    int row=int(grid.x)+1;
    vec2 ij=vec2(gl_VertexID%row,gl_VertexID/row);
    uv=ij/grid;
    if(terrain<.5)uv=(uv-.5)*vec2(1.471,1.558)+.5;
    vec3 ray=base+dx*(uv.x-.5)+dy*(.5-uv.y);
    float v=textureLod(relief,uv,0.).r;
    float z=1./max(.0001,invMap.x+invMap.y*v);
    if(customRelief>.5)z=textureLod(metric,uv,0.).x;
    float boundary=smoothstep(.448,.547,abs(uv.x-.5));
    if(customRelief>.5)z=mix(z,max(z,2.269),boundary*.745);
    if(terrain>.5){
        float r=textureLod(meshDepth,vec2(uv.x,1.-uv.y),0.).a;
        if(r>.03 && r<5000.)z=r/length(ray);
        else z=max(farLayer,z);
    }
    rangeZ=z;
    vec3 p=ray*z;
    difference=p-delta;
    gl_Position=VP*vec4(p,1.);
}

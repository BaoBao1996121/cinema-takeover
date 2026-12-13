"""Replace the two GL compute dispatches by a tiled, depth-aware volume.

Each 3D voxel occupies one distinct texel. Slice boundaries are clamped
before interpolation, so steam never leaks into a neighbouring tile.
"""

SHEET="""
uniform vec3 grid;
vec4 sampleSheet(sampler2D sheet,vec3 uv){
    vec3 p=clamp(uv*grid-.5,vec3(.0),grid-1.);
    float z=floor(p.z);
    vec2 a=vec2(mod(z,13.),floor(z/13.));
    float q=min(z+1.,grid.z-1.);
    vec2 b=vec2(mod(q,13.),floor(q/13.));
    vec2 f=(p.xy+.5)/grid.xy;
    vec2 size=vec2(13.,grid.z/13.);
    vec4 nearSample=textureLod(sheet,(a+f)/size,.0);
    vec4 farSample=textureLod(sheet,(b+f)/size,.0);
    return mix(nearSample,farSample,p.z-z);
}
ivec3 cellID(){
    ivec2 t=ivec2(gl_FragCoord.xy),dim=ivec2(grid.xy);
    ivec2 page=t/dim;
    return ivec3(t-page*dim,page.y*13+page.x);
}
"""

def projected(code):
    return SHEET+code.replace('uniform sampler3D plumes,rolls;','uniform sampler3D rolls;\nuniform sampler2D plumes;').replace(
        'textureLod(plumes,uv,.0)','sampleSheet(plumes,uv)').replace('textureLod(plumes,uv2,.0)','sampleSheet(plumes,uv2)')

def density(code):
    start=code[code.index('float rolling('):code.index('void main()')]
    body=code[code.index('    vec3 p=low'):]
    body=body.replace('vec4 a=centers[i];vec4 b=invRadius[i];','''
            int j=int(readCell(base+int(i)));
            vec4 a=texelFetch(jets,ivec2(j*2,0),0);
            vec4 b=texelFetch(jets,ivec2(j*2+1,0),0);''')
    body=body.replace('imageStore(density,id,vec4(field));','outputField=vec4(field);')
    return SHEET+"""
uniform sampler3D vol,rolls;
uniform sampler2D jets;
uniform highp usampler2D groups;
uniform float stage,sourceFrame,cell;
out vec4 outputField;
uint readCell(int at){return texelFetch(groups,ivec2(at%1024,at/1024),0).r;}
"""+start+"""
void main(){
    ivec3 id=cellID();
    ivec3 bin=id/ivec3(8,8,4);
    ivec2 pitch=ivec2(grid.xy)/8;
    int index=(bin.z*pitch.y+bin.y)*pitch.x+bin.x;
    uint h=readCell(index);
    uint count=h&511u;
    int base=int(h>>9u);
"""+body

def lighting(code):
    body=code[code.index('uniform float stage'):]
    return SHEET+"""
uniform sampler2D rawCloud;
out vec4 illumination;
"""+body.replace('textureLod(rawCloud,a,.0)','sampleSheet(rawCloud,a)').replace('ivec3(gl_GlobalInvocationID)','cellID()').replace(
        'textureSize(rawCloud,0)','grid').replace('texelFetch(rawCloud,id,0)','texelFetch(rawCloud,ivec2(gl_FragCoord.xy),0)').replace(
        'imageStore(irradiance,id,result);','illumination=result;')

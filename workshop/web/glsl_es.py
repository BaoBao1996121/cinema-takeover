"""Build the browser passes directly from the native stage shaders."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def source(path):
    return (ROOT/path).read_text(encoding='utf-8-sig')

PRE = """#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
"""
GATHER = """vec4 gather4(sampler2D tex, vec2 uv, int channel) {
    vec2 size = vec2(textureSize(tex, 0));
    vec2 at = (floor(uv*size-.5)+.5)/size;
    return vec4(textureLod(tex,at+vec2(0.,1.)/size,0.).r,
                textureLod(tex,at+vec2(1.)/size,0.).r,
                textureLod(tex,at+vec2(1.,0.)/size,0.).r,
                textureLod(tex,at,0.).r);
}
"""
def main_pass(code, mesh=False):
    includes = PRE
    code = re.sub(r'//[^\n]*', '',code)
    code = re.sub(r'/\*.*?\*/','',code, flags=re.S)
    code = '\n'.join(s.strip() for s in code.splitlines() if s.strip())
    if mesh:
        # Normalized position and color in the 20 byte vertex format.
        code = re.sub(r'(layout\(location=0\) in vec3 )(\w+);',r'\1qPos;',code)
        pos = 'position' if 'layout(location=4) in vec2 coords;' in code else 'p'
        code = code.replace('in vec3 rgb;','in vec3 qRgb;')
        # Feed normalized values to ANGLE. Unnormalized integer attributes
        # require different shader variants when first drawing the animated arms.
        attr=re.search(r'layout\(location=3\) in float (\w+);',code).group(1)
        code=code.replace('int('+attr+'+.5)','int('+attr+'*65535.+.5)')
        code=code.replace('material==30.','role==30')
        code=code.replace('mix(pos0,pos1,handPhase)','mix(pos0,pos1,handPhase)*32767.')
        code=code.replace('mix(norm0,norm1,handPhase)','mix(norm0,norm1,handPhase)*32767.')
        code = code.replace('void main(){','uniform vec3 qLo,qSize;\nuniform float qWhite,qBias;\nvoid main(){\n'
                             'vec3 '+pos+'=qPos*qSize+qLo;\nvec3 rgb=qRgb*qWhite+qBias;\n')
    if 'textureGather(' in code:
        includes+=GATHER
        code=code.replace('textureGather(','gather4(')
    code=re.sub(r'1\./textureSize\((\w+),0\).x',r'1./float(textureSize(\1,0).x)',code)
    code=re.sub(r'\*textureSize\((\w+),0\)',r'*vec2(textureSize(\1,0))',code)
    if 'scatterWake(' in code:
        # ANGLE's D3D backend must unroll loops with implicit derivatives.
        # These targets have exactly one mip level.
        code=re.sub(r'texture\((vol|sky|hull|grain),([^\(\)]+?)\)',r'textureLod(\1,\2,0.)',code)
    if 'for(int' in code:
        includes+='uniform int maxSteps;\n'
        code=re.sub(r'(for\(int \w+=\d+;\w+<)(\d+);',r'\1min(maxSteps,\2);',code)
    return includes+code+'\n'

def shaders(group):
    import ast
    constants={s.targets[0].id:ast.literal_eval(s.value) for s in ast.parse(source('portrait.py')).body if isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Name) and s.targets[0].id in ('full','ambience')}
    full,ambience=constants['full'],constants['ambience']
    def fs(file):
        return source(file+'.frag')
    def vs(file):
        return source(file+'.vert')
    pairs={}
    def emit(name, v, f, mesh=False):
        pairs[name]=[main_pass(v,mesh),main_pass(f)]
    def screen(name, code=None):
        emit(name,full,fs(name) if code is None else code)
    none='void main(){}'
    if group=='orbit':
        emit('lift',vs('lift'),fs('lift'),True)
        emit('depth',vs('lift'),none,True)
        emit('mill',vs('lift'),fs('mill'),True)
        emit('cinder',vs('cinder'),fs('cinder'))
        littoral=source('littoral.glsl').replace('vec3 packedMap=textureLod(inlet,coord,level).rgb;',
          'vec4 layers=textureLod(inlet,coord,level);vec3 packedMap=vec3(1.-layers.a,layers.gb);')
        screen('firmament',fs('firmament').replace('/* littoral */',littoral))
        # Keep independent optical integrals independent in ANGLE too.
        # Compiling the monolithic desktop shader stalls some D3D drivers.
        wake,sea,port=(source(x+'.glsl') for x in ('wake','marine','harbour_air'))
        import vapour_es
        port=vapour_es.projected(port)
        aerial=fs('aerial')
        cut=aerial.index('    vec4 seaMist=')
        tail=aerial[cut:]
        stage=aerial[:cut]+'    light=vec4(scene,motion);\n}\n'
        depth=aerial[aerial.index('void main(){'):aerial.index('    // Contact darkening')]
        front=aerial[:aerial.index('vec3 backdrop(')]
        transfer=wake[wake.index('        vec4 A=otherTrails'):wake.index('        if(ray.z<-.0)')]
        extra=transfer[:transfer.index('        outc=')]+'''
        light=A*(1.-B.a)+B;
    }
'''
        screen('glide',front+wake[:wake.index('vec3 scatterWake')]+depth+'''
        float noise=textureLod(grain,gl_FragCoord.xy/1024.,.0).r;
'''+extra)
        wake=wake.replace(transfer,'''        vec4 track=textureLod(passage,uv,0.);
        outc=outc*(1.-track.a)+track.rgb;
''')
        wake=wake[:wake.index('vec4 otherTrails')]+wake[wake.index('vec3 scatterWake'):]
        screen('aerial',stage.replace('/* wake */','uniform sampler2D passage;\n'+wake))
        screen('fog',front+'uniform sampler2D engine;\n'+wake[:wake.index('vec2 rangeCone')]+sea+port+depth+'''
        vec4 base=texelFetch(engine,ivec2(gl_FragCoord.xy),0);
        scene=base.rgb;
        float motion=base.a;
'''+tail)
        screen('exposure')
        screen('optical')
    elif group=='port':
        import vapour_es
        screen('density',vapour_es.density(source('vapour.comp')))
        screen('scatter',vapour_es.lighting(source('vapour_light.comp')))
        emit('land',vs('landing'),fs('landing'),True)
        emit('dockdepth',vs('landing'),none,True)
        # WebGL 2 has vertex texture fetch but no storage blocks.
        flow = source('dispatch.glsl')
        flow=re.sub(r'layout\(std430[^\n]+',
            'uniform sampler2D packets;\nvec4 packet(int i){return texelFetch(packets, ivec2(i%256,i/256),0);}',flow)
        flow=re.sub(r'motion\[(.+?)\]',r'packet(\1)',flow)
        flow+='\n'+vs('landing').replace('/* movement */','move(local,axis,color,role);')
        emit('motor',flow,fs('landing'),True)
        emit('motordepth',flow,none,True)
    elif group=='room':
        import cast_es
        for kind in ('face','hair','suit'):
            emit(kind,cast_es.vertex(),cast_es.material(kind,False),True)
        emit('castdepth',cast_es.vertex(),none,True)
        emit('cabin',vs('compartment'),fs('compartment'),True)
        screen('ambience',ambience)
        screen('glass')
        screen('gather')
    return pairs

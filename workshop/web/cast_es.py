"""Split the large desktop fragment program by surface family before ANGLE
sees it. This keeps non-overlapping material branches off the critical path.
"""
import re
from glsl_es import source

def vertex():
    # Two common attributes carry a weighted position / normal offset on
    # the face, or four attributes bracket the arm keys on a transition.
    return source('cast.vert').replace('in vec3 n;', 'in vec3 normalInput;').replace('uniform float handPhase,bodyPart;',
        'uniform float handPhase,bodyPart,facial;').replace(
        '    bindPoint=p;bindNormal=n;', '''    p+=pos0*facial;
    vec3 n=normalInput+norm0*facial;
    bindPoint=p;bindNormal=n;''')

ATLAS="""
uniform vec4 uvSkin0,uvSkin1;
uniform vec4 uvOpen0,uvOpen1;
uniform float skinMip;
vec4 fine(sampler2D s,vec4 rect,vec2 tc) {
    vec2 p=clamp(tc,vec2(.0039),vec2(.9961))*rect.zw+rect.xy;
    return texture(s,p,-.31);
}
vec4 lowSample(sampler2D s,vec4 rect,vec2 coord,float level){
    float mip=max(0.,level+skinMip);
    vec2 guard=vec2(.7)*exp2(ceil(mip))/vec2(textureSize(s,0))/rect.zw;
    return textureLod(s,rect.xy+rect.zw*clamp(coord,guard,1.-guard),mip);
}
"""
def material(kind,swatches=True):
    f=source('cast.frag')
    # Only the face mesh uses the full-resolution mouth and eye apertures.
    h=f.index('    if(role==20||role==25||role==21){')
    a=f.index('    }else if(role==23||role==24){',h)
    b=f.index('    }else if(role==51||role==52){',a)
    c=f.index('    }else if(role>=30){',b)
    d=f.index('    }else{\n        color*=wax;',c)
    e=f.index('    if(apertureOn>',d)
    j=f.index('    // Use the same slowly',e)
    if kind=='face':
        f=f[:a]+f[b:c]+f[d:]
        swatches=False
    elif kind=='hair':
        f=f[:h]+'    {\n'+f[f.index('\n',a)+1:b]+'    }\n'+f[j:]
    elif kind=='suit':
        f=f[:h]+'    {\n'+f[f.index('\n',c)+1:d]+'    }\n'+f[j:]
    else:raise ValueError(kind)

    f=f.replace('vec4 sampled(',ATLAS+'\nvec4 sampled(')
    for i in '01':
        f=f.replace(f'texture(tile{i},2.*uv,-.31)',f'fine(tile{i},uvSkin{i},2.*uv)')
        f=f.replace(f'textureLod(open{i},chart,0.)',f'textureLod(open{i},uvOpen{i}.xy+uvOpen{i}.zw*chart,.0)')
        f=f.replace(f'textureLod(tile{i},',f'lowSample(tile{i},uvSkin{i},')
    lamp=source('carriage.glsl')
    fixed={'head':kind!='suit','hair':kind=='hair'}
    if kind!='face':fixed.update(eyes=False,skin=False,gear=False)
    if kind!='suit':fixed.update(fingers=False,suit=False,paper=False,bar=False,poly=False)
    for name,val in fixed.items():
        lamp=re.sub('bool '+name+'=[^;]+;', 'bool '+name+'='+str(val).lower()+';',lamp)
    lamp=lamp[:lamp.index('vec3 cabinLamp(')]+'''vec3 cabinLamp(vec3 c,vec3 N,vec3 V,float lit,float chip,float observed){
        vec3 result=vec3(.0);
        for(int j=0;j<2;j++){
            if(j>0 && cutBlend.y<.0001)break;
            float w=j==0?1.-cutBlend.y:cutBlend.y;
            result+=w*lampFor(j==0?takeNo:cutBlend.x,c,N,V,lit,chip,observed);
        }
        return result;
    }'''
    weave=source('weave.glsl') if swatches else 'uniform float daylight;uniform vec4 lamp;'
    if swatches:
        piece='6.' if kind=='hair' else 'bodyPart'
        weave=weave.replace('float piece=(role==23||role==24)?6.:bodyPart;','float piece='+piece+';')
        if kind=='hair':weave=weave.replace('vec3 v=warpUniform(bindPoint,piece,gPosture[j],j);','vec3 v=bindPoint;')
    final=source('weave_color.glsl') if swatches else ''
    scatter=source('scatter.glsl').replace('1./vec2(textureSize(lightingBook,0))','1./lightSheet')
    scatter='uniform vec2 lightSheet;\n'+scatter
    f=f.replace('void main(){','\n'.join([weave,lamp,scatter])+'\nvoid main(){')
    f=f.replace('/* garment-radiance */','color=cabinLamp(color,N,V,lit,chip,observed);\n'+final+'\ncolor=corrected(color);')
    return f

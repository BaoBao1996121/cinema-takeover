"""A real mesh viewer for the independently reconstructed cast.
Coordinates in centimetres. No movie file, no source image planes.
"""
from pathlib import Path
import math,sys,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
def src(f):return (ROOT/f).read_text(encoding='utf-8-sig')
full="""out vec2 tc;
void main(){tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
gl_Position=vec4(2.*tc-1.,0.,1.);}"""
def view(eye,d,r,u,w,h):
    m=np.eye(4);m[:3,:3]=np.array([r/w,u/h,-d])
    m[:3,3]=-m[:3,:3]@eye
    near,far=.083,13000.
    proj=np.eye(4);proj[2,2]=-(far+near)/(far-near)
    proj[2,3]=-2*far*near/(far-near);proj[3,2]=-1.;proj[3,3]=0.
    return proj@m
import gpu as g
ASSETS=ROOT/'asset'/'crew01'
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def orbit(az,el=8.,distance=106.,focus=(0.,3.3,-3.88),f=1327.):
    a,b=np.radians([az,el])
    pos=np.array([math.sin(a)*math.cos(b),math.sin(b),math.cos(a)*math.cos(b)])
    right=np.array([math.cos(a),0,-math.sin(a)])
    return pos*distance+focus,-pos,right,np.cross(right,-pos),f

def raw(name,folder=ASSETS):
    with np.load(folder/(name+'.npz')) as a:
        vertices=a['vertices']
        faces=a['triangles']
        return vertices[faces].reshape(-1,12).copy()
def atlas(name,folder=ASSETS):
    im=np.array(Image.open(folder/(name+'.png')).convert('RGB'))
    t=g.Tex(im.shape[1],im.shape[0],32849,data=im,mip=True)
    g.BindTexture(g.T2,t.tex)
    g.TexParameteri(g.T2,34046,8)
    return t
ambience="""in vec2 tc;out vec4 color;
uniform sampler2D actor,grain;
uniform float amount,focal,subsurface;
uniform vec2 pixel;
void main(){
    vec4 face=texelFetch(actor,ivec2(gl_FragCoord.xy),0);
    bool skin=face.w<.0;
    face.w=abs(face.w);
    vec3 C=face.rgb;
    if(face.w<.01){
        float radial=1.-smoothstep(.0,.922,length((tc-vec2(.385,.629))*vec2(1.18,.92)));
        C=mix(vec3(.028,.047,.059),vec3(.174,.227,.254),radial);
        float farL=exp(-14.*dot(tc-vec2(.115,.66),tc-vec2(.115,.66)));
        C+=vec3(.091,.117,.136)*farL;
    }else{
        float d=face.w;
        float occ=0.;
        vec2 v=vec2(.789,.614);
        for(int k=0;k<16;k++){
            v=mat2(-.7374,.6755,-.6755,-.7374)*v;
            float r=(float(k)+1.)*1.33;
            vec2 p=v*pixel*r;
            float a=texture(actor,tc+p).a;
            float b=texture(actor,tc-p).a;
            vec2 diff=vec2(d)-abs(vec2(a,b));
            float m=.14+.079*r;
            vec2 s=smoothstep(.021,m*.42,abs(diff))*(1.-smoothstep(1.72*m,5.76*m,abs(diff)))*sign(diff);
            occ+=max(.0,s.x+s.y);
        }
        // Compact diffusion profile. The radius scales with the projected
        // width of a millimetre, not with a fixed number of display pixels.
        // Different spectral widths soften broad colour breaks without
        // destroying pores or smearing across silhouettes and the sclera.
        if(skin && subsurface>.0){
            float radius=clamp(.244*focal/d,.662,11.53);
            vec2 t=vec2(.6331,.7740);
            vec3 sum=C*vec3(.93,1.17,1.46),den=vec3(.93,1.17,1.46);
            for(int i=0;i<14;i++){
                float r=(float(i)+.6)/14.;
                t=mat2(-.7374,.6755,-.6755,-.7374)*t;
                float rho=.108+1.554*r*r;
                vec4 tap=texture(actor,tc+t*pixel*(radius*rho));
                float zGap=abs(d+tap.w);
                vec3 diff=tap.rgb-C;
                float valid=(1.-smoothstep(.042+.102*rho,.151+.587*rho,zGap));
                valid*=1.-smoothstep(.0075,.110,dot(diff,diff));
                vec3 weight=valid*exp(-vec3(.774,2.152,3.712)*rho*rho);
                sum+=weight*tap.rgb;
                den+=weight;
            }
            C=mix(C,sum/den,subsurface*vec3(.784,.607,.49));
        }
        C*=1.-min(occ*(skin?.0092:.014),skin?.158:.245);
        C+=.007*(texture(grain,gl_FragCoord.xy/1024.).r-.5);
    }
    color=vec4(C*amount,1.);
}"""
lens="""in vec2 tc;
out vec4 color;
uniform sampler2D tex,grain;
uniform vec2 pixel;
uniform float blurSize,lensOn;
void main(){
    vec3 base=texture(tex,tc).rgb;
    if(lensOn<.5){color=vec4(base,1.);return;}
    vec3 c=base*.87;
    float s=.87;
    vec2 v=vec2(.637,.7708);
    for(int j=0;j<12;j++){
        v=mat2(-.7374,.6755,-.6755,-.7374)*v;
        float radius=sqrt((float(j)+.69)/12.);
        float w=exp(-1.736*radius*radius);
        vec2 delta=radius*pixel*v*blurSize;
        vec3 a=texture(tex,tc+delta).rgb;
        c+=w*a;
        s+=w;
    }
    c/=s;
    vec3 low=mix(c,base,.109);
    float noise=texture(grain,(gl_FragCoord.xy+vec2(172.,-19.))/1024.).r-.5;
    low+=noise*(.008+.012*sqrt(max(.0,dot(low,vec3(.28,.54,.18)))));
    color=vec4(low,1.);
}"""
class Portrait:
    def __init__(self,w,h,body=False,perform=False,folder=ASSETS,detail=True):
        self.folder=Path(folder)
        self.w,self.h=w,h
        self.skin=None
        self.subsurface=1.
        self.rig=None
        mesh=raw('head',self.folder)
        if perform:
            from acting import Morph
            self.rig=Morph(self.folder)
            if detail and (self.folder/'skin.rhs').is_file():
                from skin_tiles import Tiles
                self.skin=Tiles(self.folder/'skin.rhs')
            mesh=mesh[mesh[:,9]!=20.]
        if (self.folder/'personal.npz').is_file():mesh=np.concatenate([mesh,raw('personal',self.folder)])
        self.withSpecs=float((self.folder/'personal.npz').is_file())
        self.head=g.Mesh(mesh)
        self.book=atlas('portrait',self.folder)
        self.source_view=None
        self.contacts=None
        contact=self.folder/'contact.png'
        if perform and detail and contact.is_file():
            rgba=np.array(Image.open(contact).convert('RGBA'))
            self.contacts=g.Tex(rgba.shape[1],rgba.shape[0],32856,data=rgba,mip=True)
        self.tint=None
        self.oblique=1.
        field=self.folder/'observation.png'
        if perform and detail and field.is_file():
            rgba=np.array(Image.open(field).convert('RGBA'))
            if rgba.shape[0]!=3*rgba.shape[1]:raise ValueError('expected three UV lobes')
            self.tint=g.Tex(rgba.shape[1],rgba.shape[0],32856,data=rgba,mip=True)
        self.others=[]
        self.items={}
        self.fabric=atlas('costume',self.folder) if body and (self.folder/'costume.png').is_file() else self.book
        if body:
            for id in ('tunic','sleeves','trousers','chair','roses','hands'):
                if (self.folder/(id+'.npz')).is_file():self.insert(id)

        self.shell=g.Shader(src('cast.vert'),src('cast.frag'))
        self.depth=g.Shader(src('cast.vert'),'void main(){}')
        self.geo=g.Target(w,h,True,True,fmt=34836)
        self.shadow=g.Target(2048,2048,False,True)
        self.frame=g.Target(w,h)
        self.out=g.Target(w,h,fmt=32856)
        self.finish=g.Shader(full,ambience)
        self.copy=g.Shader(full,lens)
        self.lens=bool(perform)
        self.grain=g.Tex(1024,1024,33321,data=np.random.default_rng(39).integers(0,256,(1024,1024),dtype='u1'),wrap=True)
        self.sun=unit(np.array([-.699,.533,.514]))
        self.previous=None
        self.model=np.eye(4)
        self.offset=np.zeros(2)
    def insert(self,name):
        obj=g.Mesh(raw(name,self.folder))
        self.items[name]=obj
        self.others.append((obj,np.eye(4)))
        self.previous=None
    def match(self,n):
        data=json.loads((ROOT/'evidence'/(self.folder.name+'_camera.json')).read_text())[str(n)]
        self.model=np.asarray(data['head'])
        c=data['camera']
        r,u,p=np.array(data['basis'])
        self.offset=(np.array(c[5:])-[960.,346.])*[2./1920.,-2./(1920.*self.h/self.w)]
        return p/c[3],-p,r,u,c[4]/c[3]/1.92
    def meshes(self,shader,**un):
        if self.rig:
            p=self.rig.weights
            gaze=p[2:4]
            if self.skin and self.skin.on and self.skin.available and self.skin.sight is not None:
                gaze=self.skin.sight
            shader.bind(model=self.model,cloth=(0.,0.),gaze=gaze,eyeHome=self.rig.eyes,jaw=p[4],lid=p[:2],**un)
            self.rig.draw()
        else:shader.bind(model=self.model,cloth=(0.,0.),**un)
        self.head.draw()
        left=float(max(0.,-self.model[0,2]))
        right=float(max(0.,self.model[0,2]))
        for obj,model in self.others:
            cloth=(left,right) if obj is not self.items.get('chair') else (-1.,0.)
            shader.bind(model=model,cloth=cloth,**un)
            obj.draw()
    def render(self,cam,ss=1,diagnostic=False,display=False,measure=False):
        e,d,r,q,f=cam
        x=500/f;y=x*self.h/self.w
        sun=self.sun
        key=(tuple(self.model.ravel()),tuple(sun),len(self.others),self.rig.sequence if self.rig else 0)
        if self.previous!=key:
            tangent=unit(np.cross(sun,[0.,1.,0.]))
            up=np.cross(tangent,sun)
            ls=np.eye(4)
            if self.others:
                ls[:3,:3]=[tangent/51.,up/51.,-sun/124.]
                ls[:3,3]=-ls[:3,:3]@[0.,-13.,-2.]
            else:ls[:3,:3]=[tangent/25.,up/25.,-sun/63.]
            self.LS=ls
            g.Enable(2929);self.shadow.use();g.Clear(256)
            self.meshes(self.depth,VP=ls)
            g.Disable(2929)
            self.previous=key
        self.frame.use();g.ClearColor(0,0,0,0);g.Clear(16384)
        g.BlendFunc(1,1)
        for i in range(ss):
            jit=np.array([(i+.5)/ss-.5,(i*.6180339887+.5)%1.-.5])
            vp=view(e,d,r,q,x,y)
            # Close portrait and long telephoto shots share a 32-bit depth
            # buffer. The narrow range prevents stitching and decal z-fights.
            near=max(.10,min(48.,np.linalg.norm(e)*.21-10.))
            far=np.linalg.norm(e)+295.
            vp[2]=vp[3]*((far+near)/(far-near))
            vp[2,3]-=2.*far*near/(far-near)
            vp[:2]+=np.outer(self.offset-jit*2./[self.w,self.h],vp[3])
            self.geo.use();g.Clear(16384|256);g.Enable(2929)
            layer=self.skin.bind() if self.skin else {'skinOn':0.}
            if self.contacts:
                layer.update(contactField=self.contacts,hasContact=1.)
            if self.tint and self.source_view is not None and layer['skinOn']>.5:
                look=unit((e-self.model[:3,3])@self.model[:3,:3])
                delta=float(np.dot(look,self.source_view))
                # Stable at the source camera and sub-pixel movements.
                support=np.clip((.992-delta)/.427,0.,1.)
                support=self.oblique*float(support**1.21*(1.38-.38*support))
                layer.update(observation=self.tint,offAxis=support,headView=look)
            else:
                layer.update(offAxis=0.,headView=(0.,0.,1.))
            self.meshes(self.shell,withSpecs=self.withSpecs,VP=vp,eye=e,sun=sun,LS=self.LS,shadowMap=self.shadow.depth,**layer,
                        portrait=self.book,costume=self.fabric,grain=self.grain,diagnostic=float(diagnostic),measureMaterial=float(measure))
            g.Disable(2929)
            if measure:
                # Integer material IDs on the actual visible samples, plus
                # radiance before lens filtering. Offscreen QA use only.
                rgba=np.empty((self.h,self.w,4),np.uint8)
                g.ReadPixels(0,0,self.w,self.h,g.RGBA,g.U8,g.pointer(rgba))
                err=g.GetError()
                if err:raise RuntimeError('material probe '+hex(err))
                return rgba[::-1]
            g.Enable(3042)
            self.finish.draw(self.frame,actor=self.geo.col,grain=self.grain,amount=1./ss,subsurface=self.subsurface,focal=f*self.w*.001,pixel=(1./self.w,1./self.h))
            g.Disable(3042)
        apparent=f*self.w*.001/max(2.,np.linalg.norm(e-self.model[:3,3]))
        self.copy.draw(self.out,tex=self.frame.col,grain=self.grain,pixel=(1./self.w,1./self.h),
                       blurSize=float(np.clip(apparent*.082,.807,3.942)),lensOn=float(self.lens and not diagnostic))
        err=g.GetError()
        if err:raise RuntimeError('portrait '+hex(err))
        return self.out.col if display else self.out.read()

"""Real-time draw path for the surveyed exterior. No frame cache or source
movie is needed by this module. All surfaces are evaluated in 3D.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image
import gpu as g
from portrait import full,src,ROOT,view
import gantry as G
import mast

def unit(x):return x/np.linalg.norm(x)
def resources(w,h):
    """Only for isolated asset tests. The interactive runtime shares targets."""
    from types import SimpleNamespace
    s=SimpleNamespace(w=w,h=h,display=False,shutter=0.)
    rng=np.random.default_rng(276)
    s.grain=g.Tex(1024,1024,33321,data=rng.integers(0,256,(1024,1024),dtype=np.uint8),wrap=True)
    s.noise=g.Tex(128,128,33321,data=rng.integers(0,256,(128,128,128),dtype=np.uint8),wrap=True)
    s.geo=g.Target(w,h,True,True)
    s.hdr=g.Target(w,h)
    s.frame=g.Target(w,h)
    s.shadow=g.Target(4096,4096,False,True)
    s.smear=[g.Target(w//8,h//8) for _ in range(2)]
    s.out=g.Target(w,h,fmt=32856)
    return s

class Launch:
    def __init__(self,s,legacy=True):
        self.w,self.h=s.w,s.h
        if legacy:
            self.cloud=g.Shader(full,src('stratus.frag'))
            self.light=g.Shader(full,src('ascent.frag'))
        self.hull=g.Shader(src('lift.vert'),src('lift.frag'))
        self.block=g.Shader(src('lift.vert'),'void main(){}')
        self.post=g.Shader(full,src('optical.frag'))
        if legacy:
            self.sky=g.Target(s.w//2,s.h//2)
            self.wires=g.Mesh(mast.cables())
        root=ROOT/'asset'
        self.cars={i:g.Mesh(np.load(root/('car%02d.npz'%i))['verts']) for i in (7,2)}
        self.book=g.Tex(4096,4096,32849,data=np.array(Image.open(root/'lift_book.png')),mip=True)
        self.ceramic=g.Tex(512,512,32856,data=np.array(Image.open(root/'ceramic.png')),mip=True,wrap=True)
        g.BindTexture(g.T2,self.ceramic.tex)
        g.TexParameteri(g.T2,34046,8)
        # Up to eight trilinear samples along a grazing-angle footprint.
        g.BindTexture(g.T2,self.book.tex)
        g.TexParameteri(g.T2,34046,8)
        self.lightDir=unit(np.array([-.491,-.762,.492]))
        self.shadow=g.Target(3072,3072,False,True)
        self.shadow_key=None
        self.px=(1./s.w,1./s.h)
    def visibility(self,craft):
        if self.shadow_key==craft:return
        self.shadow_key=craft
        sun=self.lightDir
        side=unit(np.cross(sun,[0.,0.,1.]))
        up=np.cross(side,sun)
        ls=np.eye(4)
        ls[:3,:3]=[side/27.,up/27.,-sun/34.]
        self.LS=ls
        self.shadow.use()
        g.Clear(256)
        self.block.bind(VP=ls,shift=(0.,0.,0.),turn=(1.,0.))
        self.cars[craft].draw()
        self.wires.draw()
    def sample(self,s,t,cam,craft,jitter):
        eye,d,r,u,f=G.relative(cam)
        w,h=self.w,self.h
        x=500/f;y=x*h/w
        vp=view(eye,d,r,u,x,y)
        jitter=np.array(jitter)
        vp[:2]-=(jitter*2./[w,h])[:,None]*vp[3]
        forward=d+r*x*(jitter[0]*2./w)+u*y*(jitter[1]*2./h)
        un=dict(eye=eye,rdx=r*x,rdy=u*y,forward=forward,sun=self.lightDir,
                altitude=G.rail_height(t),clock=t-1165.,vol=s.noise,grain=s.grain,pixel=self.px,
                maquette=float(getattr(s,'maquette',False)),
                fire=0. if getattr(s,'maquette',False) else float(np.clip((t-1165.)*2.,0.,1.)))
        g.Enable(2929)
        self.visibility(craft)
        s.geo.use()
        g.ClearColor(0,0,0,0)
        g.Clear(16384|256)
        self.hull.bind(VP=vp,LS=self.LS,book=self.book,ceramic=self.ceramic,shadowMap=self.shadow.depth,shift=(0.,0.,0.),turn=(1.,0.),**un)
        self.cars[craft].draw()
        self.wires.draw()
        g.Disable(2929)
        self.cloud.draw(self.sky,**un)
        self.light.draw(s.hdr,hull=s.geo.col,sky=self.sky.col,**un)
    def render(self,s,t,craft=7,ss=1,fps=24):
        first=getattr(s,'refine_index',None)
        if not first:
            s.frame.use();g.ClearColor(0,0,0,0);g.Clear(16384)
        g.BlendFunc(1,1)
        for j in (range(ss) if first is None else (first,)):
            u=(j+.5)/ss-.5
            q=u*getattr(s,'shutter',1.)*.36/fps
            cam=s.free
            if ss>1 and getattr(s,'trajectory',None) and G.shot(t)==G.shot(t+q):
                cam=s.trajectory(t+q)
            jit=(u,(j*.61803398875+.5)%1.-.5)
            self.sample(s,t+q,cam,craft,jit)
            g.Enable(3042)
            self.post.draw(s.frame,action=0,image=s.hdr.col,weight=1./ss)
            g.Disable(3042)
        tex=s.frame.col
        if first is not None and first+1<ss:
            self.post.draw(s.hdr,action=0,image=tex,weight=ss/(first+1))
            tex=s.hdr.col
        a,b=s.smear
        self.post.draw(a,action=1,image=tex,pixel=(1.53/self.w,1.53/self.h))
        self.post.draw(b,action=2,image=a.col,pixel=(1.24/a.x,0.))
        self.post.draw(a,action=2,image=b.col,pixel=(0.,1.24/b.y))
        self.post.draw(s.out,action=3,image=tex,clock=t-1165.,blur=a.col,grain=s.grain,pixel=self.px)
        err=g.GetError()
        if err:raise RuntimeError('Lift draw GL '+hex(err))
        return s.out.col if s.display else s.out.read()

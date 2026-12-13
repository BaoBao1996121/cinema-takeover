"""The exterior stage. The render path never opens the source film.
Cameras and locations are relative to the current lift, +Z up, in metres.
"""
import math
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import gpu as g
from portrait import ROOT,full,src,view
from liftworld import Launch,resources,unit
import airspace as A
import spans,weather

YARD=ROOT/'asset'/'pier'
def cargo(name):
    with np.load(YARD/(name+'.npz')) as pack:
        return g.Mesh(pack['verts'])
SKY_SUN={8:(-.928,.136,.301),10:(-.491,-.762,.492),12:(-.602,-.678,.419),
         14:(-.677,-.469,.636),15:(-.578,-.064,.81),28:(.444,-.309,.839)}
def common_cam(cam,w,h,jitter=(0.,0.)):
    e,d,r,u,f=cam
    x=500./f;y=x*h/w
    vp=view(e,d,r,u,x,y)
    vp[:2]-=(np.array(jitter)*2./[w,h])[:,None]*vp[3]
    forward=d+r*x*(jitter[0]*2./w)+u*y*(jitter[1]*2./h)
    return vp,dict(eye=e,rdx=r*x,rdy=u*y,forward=forward,focal=f)

class Rig(Launch):
    def __init__(self,s,calibrated=True):
        super().__init__(s,legacy=False)
        self.prints={}
        self.neutral=np.zeros(7,'f')
        if calibrated:
            with np.load(ROOT/'asset'/'weather'/'printer.npz') as f:
                for k in A.edit.by_shot:
                    a=f[str(k)]
                    if a.shape!=(A.edit.by_shot[k].length,7) or not np.isfinite(a).all():
                        raise ValueError('Malformed exterior exposure ramp')
                    self.prints[k]=a
        self.wires=g.Mesh(spans.guide())
        self.groups={k:g.Mesh(spans.bundle(k)) for k in (8,10,12,14,15,28)}
        self.crown=cargo('crown')
        self.collector=cargo('collector')
        self.guides=g.Mesh(spans.convoy())
        self.span=g.Shader(src('lift.vert'),src('mill.frag'))
        self.light=g.Shader(full,src('aerial.frag').replace('/* wake */',src('wake.glsl')+'\n'+src('marine.glsl')+'\n'+src('harbour_air.glsl')))
        self.cinder=g.Shader(src('cinder.vert'),src('cinder.frag'))
        self.current=0
        from harbour import Quay
        self.pier=Quay(s,self)
        from vents import Vents
        self.vents=Vents()
        self.cloud=g.Shader(full,src('firmament.frag').replace('/* littoral */',src('littoral.glsl')))
        self.sky=g.Target(max(4,(s.w*3)//4),max(4,(s.h*3)//4))
        self.weather=weather.load()
        self.expose=g.Shader(full,src('exposure.frag'))
        self.integrated=g.Target(s.w,s.h)
        self.axes={k:weather.optics(k) for k in weather.CHART}
    def sun_for(self,k):
        if k!=self.current:
            self.current=k
            self.shadow_key=None
            self.lightDir=unit(np.array(SKY_SUN[k]))
    def draw(self,s,k,n,cam,jit,shutter,filming):
        self.sun_for(k)
        vp,lens=common_cam(cam,s.w,s.h,jit)
        h=A.height(k,n)
        car=A.craft(k)
        heat,boost,trail,brake,bloom=A.drive(k,n)
        if getattr(s,'maquette',False):heat,boost,trail,brake,bloom=0.,0.,0.,0.,0.
        friends=A.others(k,n)
        self.ghost=(float(-np.dot(cam[2],self.lightDir)),float(-np.dot(cam[3],self.lightDir)))
        self.glowOn=not getattr(s,'maquette',False)
        un=dict(lens,sun=self.lightDir,altitude=h,clock=(n-27960.)/24.,sourceFrame=n,stage=k,
                vol=s.noise,grain=s.grain,pixel=self.px,inlet=self.weather['inlet'],marine=self.weather['marine'],maquette=float(getattr(s,'maquette',False)),
                fire=heat,boost=boost,trail=trail,friction=brake,glare=bloom,
                companionA=friends[0][:3] if friends else (0.,0.,24000.),
                companionB=friends[1][:3] if len(friends)>1 else (0.,0.,24000.),
                hasFriends=float(len(friends)))
        here=(0.,0.,0.);forward=(1.,0.)
        g.Enable(2929)
        self.visibility(car)
        if self.pier is not None:self.pier.prepass(s,k,n,h,vp,cam,un)
        s.geo.use()
        g.ClearColor(0,0,0,0)
        g.Clear(16384|256)
        hull=dict(un,VP=vp,LS=self.LS,book=self.book,ceramic=self.ceramic,shadowMap=self.shadow.depth)
        self.hull.bind(**hull,shift=here,turn=forward,remote=0.)
        self.cars[car].draw()
        self.wires.draw()
        self.groups[k].draw()
        for j,other in enumerate(friends):
            pos=other[:3];turn=A.omega(other[3])
            rel=np.subtract(pos,cam[0])
            self.hull.bind(**hull,shift=pos,turn=turn,remote=1.)
            self.guides.draw()
            if rel@cam[1]>-29.:self.cars[2 if j==0 else 7].draw()
        centre=A.halo(k,n)
        if (np.subtract(centre,cam[0])@cam[1]>-195.):
            self.span.bind(VP=vp,shift=centre,turn=forward,**un)
            self.crown.draw()
            if k==8:self.collector.draw()
        if self.pier is not None:self.pier.render(s,k,n,h,vp,cam,un)
        g.Disable(2929)
        self.cloud.draw(self.sky,survey=self.weather[k],**un,**self.axes[k])
        vapour=self.vents.run(s,k,n,h,cam,un,self.pier)
        self.light.draw(s.hdr,hull=s.geo.col,sky=self.sky.col,**un,**vapour)
        if brake>.001:
            self.cinder.bind(VP=vp,geometry=s.geo.col,**un)
            g.BlendFunc(1,1)
            g.Enable(3042)
            g.BindVertexArray(g.empty)
            g.DrawArrays(4,0,4*492*6)
            g.Disable(3042)
        if filming and shutter>.0001:
            a=A.clamp(k,n-.5*shutter);b=A.clamp(k,n+.5*shutter)
            # Keep the endpoint velocities centered when the origin is on
            # the first or last frame. Never interpolate across a cut.
            if b-a<shutter-.00001:
                if n-a<b-n:b=A.clamp(k,a+shutter)
                else:a=A.clamp(k,b-shutter)
            left,right=A.film(k,a),A.film(k,b)
            past=common_cam(left,s.w,s.h,jit)[0]
            future=common_cam(right,s.w,s.h,jit)[0]
            shifts=(h-A.height(k,a),h-A.height(k,b))
            self.expose.draw(self.integrated,image=s.hdr.col,dh=shifts,before=past,after=future,
                             aperture=s.w/1920.,phase=jit[0],**un)
            return self.integrated.col
        return s.hdr.col
    def finish(self,s,n,tex):
        a,b=s.smear
        self.post.draw(a,action=1,image=tex,pixel=(1.53/self.w,1.53/self.h))
        self.post.draw(b,action=2,image=a.col,pixel=(1.24/a.x,0.))
        self.post.draw(a,action=2,image=b.col,pixel=(0.,1.24/b.y))
        ramp=self.prints.get(self.current)
        light=self.neutral
        if self.glowOn and ramp is not None:
            x=max(.0,min(len(ramp)-1.,n-A.edit.by_shot[self.current].start))
            j=int(x)
            light=ramp[j] if j+1==len(ramp) else ramp[j]+(x-j)*(ramp[j+1]-ramp[j])
        self.post.draw(s.out,action=3,lightOffset=light[4:],lightCurve=light[:4],image=tex,clock=(n-27960.)/24.,blur=a.col,grain=s.grain,pixel=self.px,stage=self.current if self.glowOn else .0,sourceFrame=n,flareAxis=self.ghost)
        err=g.GetError()
        if err:raise RuntimeError('Exterior stage GL '+hex(err))

class Expanse:
    def __init__(self,w,h,calibrated=True):
        self.w=w;self.h=h
        self.s=resources(w,h)
        self.r=Rig(self.s,calibrated)
        self.cam=None
        self.k=0
    def at(self,k,n):
        c=A.edit.by_shot[k]
        if not c.start<=n<c.end:raise ValueError((k,n,'clock mismatch'))
        self.k=k;self.n=n
        self.cam=A.film(k,n)
        return self.cam
    def render(self,cam=None,ss=1,film=True,shutter=0.,display=False):
        s=self.s
        if cam is None:cam=self.cam
        assert self.cam is not None and 1<=ss<=128
        k=self.k;n=self.n
        if ss>1:
            s.frame.use();g.ClearColor(0,0,0,0);g.Clear(16384)
            g.BlendFunc(1,1)
        for j in range(ss):
            u=(j+.5)/ss-.5
            at=A.clamp(k,n+u*shutter) if film and ss>1 else n
            eye=cam if at==n else A.film(k,at)
            jitter=(u,((j+.5)*.61803398875+.5)%1.-.5) if ss>1 else (0.,0.)
            tex=self.r.draw(s,k,at,eye,jitter,shutter/ss,film)
            if ss>1:
                g.Enable(3042)
                self.r.post.draw(s.frame,action=0,image=tex,weight=1./ss)
                g.Disable(3042)
        self.r.finish(s,n,s.frame.col if ss>1 else tex)
        return s.out.col if display else s.out.read()

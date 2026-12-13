"""Bridge between the moving camera, physical sets and optional depth capture.
The source view forms a textured 3D mesh in world coordinates. A second
camera can move independently. The authored set is available without the cache.
"""
from pathlib import Path
import math
import numpy as np
from film import src,view,full
import gpu as g
import gantry as G
import cut
from vault import LIB,Vault,number
from liftworld import Launch

def smooth(a,b,q):
    u=min(1.,max(.0,(q-a)/(b-a)))
    return u*u*(3.-2.*u)

def zones(t):
    shot=G.shot(t)
    if shot:return 7 if shot in (8,10,12,14) else 2
    k=cut.index(t)
    if k==9:return -9
    return 0

def distance(t,car):
    i=cut.index(t)
    if car>0:return max(25.,float(G.params(t*24,G.shot(t) or 10)[3]))
    if i==9:return 3.22
    if i==11:return 2.73
    tag=cut.shots[i]['type']
    return dict(inside=2.65,bridge=3.8,port=44.,ground=22.,climb=65.,fleet=72.,station=86.,space=82.).get(tag,21.)

class Capture:
    def __init__(self,vault,width,height):
        self.vault=vault
        self.w,self.h=width,height
        if not hasattr(g,'TexSubImage2D'):g.gl('TexSubImage2D',None,g.U,g.I,g.I,g.I,g.I,g.I,g.U,g.U,g.P)
        if not hasattr(g,'DrawElements'):g.gl('DrawElements',None,g.U,g.I,g.U,g.P)
        self.mesh=g.Shader(src('gate.vert'),src('gate.frag'))
        self.finish=g.Shader(full,src('finish_gate.frag'))
        self.copy=g.Shader(full,'in vec2 tc;out vec4 color;uniform sampler2D tex;void main(){color=texelFetch(tex,ivec2(gl_FragCoord.xy),0);}')
        self.photo=g.Tex(1920,692,32849)
        self.field=g.Tex(672,242,33321)
        self.metric=g.Tex(960,346,33325)
        self.image=g.Target(width,height,True,True)
        self.measured=g.Target(1920,692,True,True)
        self.portraits=None
        f=LIB/'performance'/'relief009.r16'
        if f.is_file() and f.stat().st_size==29*960*346*2:
            self.portraits=np.memmap(f,mode='r',dtype='f2',shape=(29,346,960))
        self.frame=None
        self.key=None
        self.grid=(640,232)
        nx,ny=self.grid
        v=np.arange((nx+1)*(ny+1),dtype='u4').reshape(ny+1,nx+1)
        indices=np.stack([v[:-1,:-1],v[1:,:-1],v[1:,1:],v[:-1,:-1],v[1:,1:],v[:-1,1:]],axis=2)
        indices=np.ascontiguousarray(indices,dtype='u4')
        self.va=g.ident(g.GenVertexArrays)
        g.BindVertexArray(self.va)
        self.faces=g.ident(g.GenBuffers)
        g.BindBuffer(34963,self.faces)
        g.BufferData(34963,indices.nbytes,g.pointer(indices),35044)
        self.count=indices.size
        self.valid=False
        self.weight=0.
    def upload(self,n):
        if self.frame==n:return
        self.customRelief=self.portraits is not None and 28016<=n<28045
        bgr,depth=self.vault.get(n)
        def put(tex,fmt,ty,values):
            g.ActiveTexture(33984);g.BindTexture(g.T2,tex.tex)
            g.TexSubImage2D(g.T2,0,0,0,tex.x,tex.y,fmt,ty,g.pointer(values))
        put(self.photo,32992,g.U8,bgr)
        put(self.field,g.RED,g.U8,depth)
        if self.customRelief:put(self.metric,g.RED,5131,self.portraits[n-28016])
        self.frame=n
    def source_shape(self,s,launch,car,cam,t):
        key=(car,*(tuple(q) for q in cam[:4]),cam[4])
        if key==self.key:return
        self.key=key
        eye,d,r,u,f=G.relative(cam)
        VP=view(eye,d,r,u,500/f,500/f*692/1920)
        g.Enable(2929)
        self.measured.use();g.ClearColor(0,0,0,0);g.Clear(16384|256)
        launch.hull.bind(VP=VP,LS=launch.LS,book=launch.book,shadowMap=launch.shadow.depth,
                 shift=(0.,0.,0.),turn=(1.,0.),eye=eye,sun=launch.lightDir,grain=s.grain,
                 fire=1.,clock=t-1165.,altitude=G.rail_height(t))
        launch.cars[car].draw()
        launch.wires.draw()
        g.Disable(2929)
    def composite(self,s,origin,t,car,launch,travel,turn,weight):
        n=number(t)
        self.upload(n)
        eye,d,r,u,f=origin
        target,axis,right,up,lens=s.free
        delta=target-eye
        v=500/lens
        vp=view(delta,axis,right,up,v,v*self.h/self.w)
        if car>0:self.source_shape(s,launch,car,origin,t)
        depth=distance(t,car)
        avg=self.vault.list[n-27360][6]/255.
        scale=1./max(.12,.19+.94*avg)/depth
        inv=(.19*scale,.94*scale)
        if car>0:inv=(1./4500.,1./max(256.,depth*5.))
        self.image.use()
        g.ClearColor(0,0,0,0);g.Clear(16384|256)
        g.Enable(2929)
        self.mesh.bind(VP=vp,photo=self.photo,relief=self.field,metric=self.metric,
                  meshDepth=self.measured.col,grid=self.grid,base=d,dx=r*1000/f,
                  dy=u*1000/f*692/1920,invMap=inv,terrain=float(car>0),farLayer=max(245.,depth*4.),
                  customRelief=float(self.customRelief),delta=delta,movement=travel)
        g.BindVertexArray(self.va)
        g.DrawElements(4,self.count,5125,None)
        g.Disable(2929)
        self.copy.draw(s.hdr,tex=s.out.col)
        self.finish.draw(s.out,original=s.hdr.col,projection=self.image.col,geometry=s.geo.col,
                measured=float(car>0),weight=weight,travel=travel,turn=turn,
                sourceD=d,sourceX=r*f/1000.,sourceY=u*f*1920./692000.,
                viewD=axis,viewX=right*1000./lens,viewY=up*1000./lens*self.h/self.w,
                delta=delta,sourceTex=self.photo,refMesh=self.measured.col,farLimit=max(109.,depth*1.69),
                centre=1.-smooth(.0,.29,travel),halfGate=.5*692/1920*self.w/self.h,
                pixel=(1./self.w,1./self.h))
        self.valid=True
        self.weight=weight
        err=g.GetError()
        if err:raise RuntimeError('projection GL '+hex(err))

class Remaster:
    def __init__(self,s):
        self.sets={}
        self.capture={}
        self.mount(s)
        self.error=None
        try:self.vault=Vault()
        except (FileNotFoundError,ValueError,OSError,KeyError,ImportError) as err:
            self.vault=None
            self.error=str(err)
            print('Local photographic layer unavailable:',err,flush=True)
        self.current=None
    def mount(self,s):
        wh=s.w,s.h
        if wh not in self.sets:self.sets[wh]=Launch(s)
        return self.sets[wh]
    def close(self):
        if self.vault:self.vault.close()
    def select(self,s,c):
        k=cut.index(c.t)
        place=zones(c.t) if c.mode==10 or c.mode==2 else c.site if c.mode==0 else 0
        if c.mode==2 and c.site>0:place=c.site
        if place>0 and not 1163.<=c.t<1240.:place=0
        if c.mode==2 and place<0:place=0
        s.place=place
        s.want_capture=(c.enable_capture and not c.compare and not c.movie and c.reel is None and
                    (c.mode==10 or (c.mode==0 and c.base==10 and c.site_frame==k)))
        if place>0 and zones(c.t)!=place:s.want_capture=False
        s.capture_ok=self.vault is not None
        return (place,s.want_capture,k)
    def render(self,s,t,ss,fps,legacy):
        car=getattr(s,'place',0)
        self.current=None
        display=s.display
        s.display=True
        want=self.vault is not None and getattr(s,'want_capture',False)
        weight=0.
        if want:
            origin=cut.framing(t)
            D=distance(t,car)
            rel=np.linalg.norm(s.free[0]-origin[0])/D
            movement=max(np.linalg.norm(s.free[i]-origin[i]) for i in [1,2,3])
            zoom=abs(math.log(s.free[-1]/origin[-1]))
            travel=rel/(.196 if car>0 else .209)
            turn=max(movement/(.32 if car>0 else .227),zoom/1.16)
            weight=1.-smooth(.036 if car>0 else .583,1.,max(travel,turn))
        try:
            stage=self.mount(s) if car>0 else None
            if stage is not None:
                stage.render(s,t,car,ss,fps)
                s.presentation='%02d  /  实体三维'%car
            elif want and weight>.99999 and max(travel,turn)<.0002:
                s.geo.use();g.ClearColor(0,0,0,0);g.Clear(16384|256)
                s.out.use();g.Clear(16384)
                s.presentation='景深重建'
            else:
                legacy(t,ss,fps)
                s.presentation='实时三维'
            if weight>.0001:
                key=(s.w,s.h)
                if key not in self.capture:self.capture[key]=Capture(self.vault,*key)
                self.current=cap=self.capture[key]
                try:
                    cap.composite(s,origin,t,car,stage,travel,turn,weight)
                    if car>0:s.presentation='%02d  /  实体与投影'%car
                    elif cap.customRelief:s.presentation='乘员  /  面部深度投影'
                    else:s.presentation='影像  /  深度投影'
                except (OSError,ValueError,IndexError) as e:
                    self.current=None
                    if not self.error:print('Frame unavailable:',e,flush=True)
                    self.error=str(e)
                    if not stage:
                        legacy(t,ss,fps)
                        s.presentation='实时三维'
            s.contribution=weight if self.current else 0.
        finally:s.display=display
        return s.out.col if display else s.out.read()

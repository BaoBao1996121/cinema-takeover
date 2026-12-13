"""Stationary harbour geometry in the moving lift coordinate system."""
from pathlib import Path
import math
import numpy as np
from PIL import Image
from portrait import full,src,ROOT
import gpu as g
import airspace as A
from liftworld import unit
FOLDER=ROOT/'asset'/'pier'
UNIT=(1.,0.);ZERO=(0.,0.,0.)
def mesh(name):
    with np.load(FOLDER/(name+'.npz')) as f:
        return g.Mesh(f['verts'])

def shadow_lens(sun,focus,width,up,depth):
    right=unit(np.cross(sun,[.0,.0,1.]))
    tall=np.cross(right,sun)
    m=np.eye(4)
    m[:3,:3]=np.array([right/width,tall/up,-sun/depth])
    m[:3,3]=-m[:3,:3]@focus
    return m

def visible(m,offset,cam):
    if m.radius is None:return False
    e,d,r,u,f=cam
    x,y,z=np.add(m.centre,offset)-e
    p=(x,y,z)
    w=500./f
    length=d@p
    radius=m.radius
    if length+radius<.08:return False
    if abs(r@p)>w*max(0.,length)+radius*math.sqrt(1.+w*w):return False
    return abs(u@p)<=w*.44*max(0.,length)+radius*math.sqrt(1.+w*w*.1936)

class Dispatch:
    def __init__(self):
        from convoy import Fleet
        if not hasattr(g,'DrawArraysInstanced'):g.gl('DrawArraysInstanced',None,g.U,g.I,g.I,g.I)
        self.fleet=Fleet()
        self.meshes={name:mesh('road_'+name) for name in self.fleet.indices}
        vertex=src('dispatch.glsl')+'\n'+src('landing.vert').replace('/* movement */','move(local,axis,color,role);')
        self.block=g.Shader(vertex,'void main(){}')
        self.look=g.Shader(vertex,src('landing.frag'))
        self.addr=g.ident(g.GenBuffers)
        self.last=None
        self.memo={}
    def draw(self,prog,k,n,settings):
        # Faces are sub-pixel here; integer pose samples are sufficient
        # alongside a 24 fps shutter. Don't recompute the pose on pause.
        key=(k,round(n) if k==15 else 0)
        if key!=self.last:
            if key not in self.memo:self.memo[key]=self.fleet.matrix(*key)
            self.groups,M=self.memo[key]
            self.last=key
            g.BindBuffer(37074,self.addr)
            g.BufferData(37074,M.nbytes,g.pointer(M),35040)
        g.BindBufferBase(37074,4,self.addr)
        prog.bind(**settings,firstPacket=0.,words=0.)
        loc=prog.locs
        for key,count,base,stride in self.groups:
            m=self.meshes[key]
            g.Uniform1f(loc['firstPacket'],base)
            g.Uniform1f(loc['words'],stride)
            g.BindVertexArray(m.va)
            g.DrawArraysInstanced(4,0,m.n,count)
    def depth(self,k,n,matrix,details):
        if details:self.draw(self.block,k,n,dict(VP=matrix,offsetZ=.0,shift=ZERO,turn=UNIT))
    def show(self,k,n,settings,view,details):
        if details:self.draw(self.look,k,n,settings)

class Quay:
    def __init__(self,s,rig):
        self.rig=rig
        self.assets={}
        self.static=s.shadow
        self.dynamic=g.Target(2048,2048,False,True)
        self.block=g.Shader(src('landing.vert').replace('/* movement */',''),'void main(){}')
        self.look=g.Shader(src('landing.vert'),src('landing.frag'))
        a=np.array(Image.open(FOLDER/'labels.png').convert('RGB'))
        self.labels=g.Tex(a.shape[1],a.shape[0],32849,data=a,mip=True)
        g.BindTexture(g.T2,self.labels.tex)
        g.TexParameteri(g.T2,34046,4)
        self.staticKey=None
        self.dynamicKey=None
        self.on=False
        self.details=False
        for name in ('rustica','busy','clear','pier','arch','tower','dock','service','horizon','platform'):
            if (FOLDER/(name+'.npz')).is_file():self.assets[name]=mesh(name)
        self.sled=mesh('sled')
        self.motion=Dispatch()
    def configuration(self,k):
        return 15 if k in (8,10,15) else 28
    def layers(self,k):
        group=['rustica','pier','dock','platform','tower','service','arch','horizon',
               'busy' if self.configuration(k)==15 else 'clear']
        return [self.assets[obj] for obj in group if obj in self.assets]
    def prepass(self,s,k,n,h,vp,cam,un):
        p,d,r,u,f=cam
        e=np.add(p,[0.,0.,h])
        self.view=(e,d,r,u,f)
        self.layersNow=self.layers(k)
        # Conservatively cull by camera cone, with the horizon and towers
        # kept in a separate range. The deck participates in free views too.
        self.close=[m for m in self.layersNow if visible(m,ZERO,self.view)]
        self.shift=(.0,.0,A.shoe(k,n))
        self.coupled=visible(self.sled,self.shift,self.view)
        self.on=bool(self.close) or self.coupled
        self.details=bool(np.linalg.norm(e)<320.)
        self.k=k
        if not self.on:return
        self.solar=un['sun']
        key=(k,self.configuration(k))
        self.L0=shadow_lens(self.solar,(.0,-11.,8.),74.,68.,238.)
        self.L1=shadow_lens(self.solar,(.0,-18.,.0),41.,42.,129.)
        if key!=self.staticKey:
            self.static.use()
            g.Clear(256)
            self.block.bind(VP=self.L0,offsetZ=.0,shift=ZERO,turn=UNIT)
            for m in self.layersNow:m.draw()
            self.staticKey=key
        dkey=(k,round(n,4) if self.details or h<112. else None)
        if dkey!=self.dynamicKey:
            self.dynamic.use()
            g.Clear(256)
            if h<113.:
                self.rig.block.bind(VP=self.L1,shift=(0.,0.,h),turn=UNIT)
                self.rig.cars[A.craft(k)].draw()
            self.block.bind(VP=self.L1,offsetZ=.0,shift=self.shift,turn=UNIT)
            self.sled.draw()
            if self.motion is not None:
                self.motion.depth(k,n,self.L1,self.details)
            self.dynamicKey=dkey
    def render(self,s,k,n,h,vp,cam,un):
        if not self.on:return
        settings=dict(un,VP=vp,offsetZ=h,shift=ZERO,turn=UNIT,stationSpace=self.L0,roadSpace=self.L1,
           permanent=self.static.depth,traffic=self.dynamic.depth,signage=self.labels)
        self.look.bind(**settings)
        for m in self.close:m.draw()
        if self.coupled:
            self.look.bind(**dict(settings,shift=self.shift))
            self.sled.draw()
        if self.motion is not None:self.motion.show(k,n,settings,self.view,self.details)

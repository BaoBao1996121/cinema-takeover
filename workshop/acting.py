"""Continuous 3D facial playback. Optional per-frame skin detail is sampled only in mesh UVs."""
import math,json,ctypes as c
from pathlib import Path
import numpy as np
import gpu as g
from portrait import ASSETS,ROOT,orbit
g.gl('DrawElements',None,g.U,g.I,g.U,g.P)
g.gl('BufferSubData',None,g.U,c.c_ssize_t,c.c_ssize_t,g.P)
class Morph:
    def __init__(self,folder=ASSETS):
        with np.load(folder/'expression.npz') as src:
            self.rest=src['vertices']
            idx=np.ascontiguousarray(src['triangles'],np.uint32).ravel()
            self.delta=np.ascontiguousarray(src['deltas'],np.float32)
            self.channels=src['channels']
            self.names=src['names'].tolist()
        # Derive each iris centre from the neutral aperture of this mesh.
        # The UV chart has constant topology but different faces do not
        # have the same canthal separation or lid height.
        apertures=[self.rest[self.rest[:,9]==k,:2] for k in (51,52)]
        self.eyes=np.concatenate([p.mean(axis=0,dtype=np.float64) for p in apertures])
        if not np.isfinite(self.eyes).all():raise ValueError('Absent corneal surface')
        self.data=self.rest.copy()
        self.buf=g.Mesh(self.data)
        self.eb=g.ident(g.GenBuffers)
        self.n=len(idx)
        g.BindBuffer(34963,self.eb)
        g.BufferData(34963,idx.nbytes,g.pointer(idx),35044)
        self.reader=None
        self.prior=None
        self.sequence=0
        self.weights=np.zeros(len(self.names),'f')
    def deform(self,values):
        data=self.rest.copy()
        weights=np.zeros_like(self.weights)
        weights[:len(values)]=values
        data[:,:6]+=np.einsum('i,ijk->jk',weights[self.channels],self.delta)
        assert np.isfinite(data[:,:3]).all()
        return data
    def update(self,values):
        v=np.asarray(values,'f')
        if self.prior is not None and np.array_equal(v,self.prior):return
        self.weights[:]=0
        self.weights[:len(v)]=v
        self.prior=v.copy()
        self.sequence+=1
        self.data=self.reader(self,v) if self.reader else self.deform(v)
        g.BindBuffer(34962,self.buf.buf)
        g.BufferSubData(34962,0,self.data.nbytes,g.pointer(self.data))
    def draw(self):
        g.BindVertexArray(self.buf.va)
        g.DrawElements(4,self.n,5125,None)
def rotation(v):
    x,y,z=v
    a=math.sqrt(x*x+y*y+z*z)
    if a<1e-9:return np.eye(3)
    A=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])/a
    return np.eye(3)+math.sin(a)*A+(1.-math.cos(a))*(A@A)
def pose(q):
    m=np.eye(4)
    m[:3,:3]=rotation(q[:3]);m[:3,3]=q[3:6]
    return m
def view(c,crop=(960.,346.,1920.)):
    _,d,r,u,f=orbit(c[0],c[1],1.,(0.,0.,0.),1000.)
    t=math.radians(c[2])
    co,si=math.cos(t),math.sin(t)
    focal=c[4]/c[3]*1000./crop[2]
    return -d/c[3],d,r*co+u*si,u*co-r*si,focal
def mix(A,i,f):return A[i] if f<1.e-6 or i>=len(A)-1 else A[i]+(A[i+1]-A[i])*f
class Take:
    def __init__(self,folder=ASSETS):
        with np.load(folder/'acting.npz') as data:
            self.tracks={key:data[key] for key in data.files}
        self.info={int(k):(int(v['start']),int(v['end'])) for k,v in
                   json.loads((ROOT/'evidence'/(folder.name+'_acting.json')).read_text()).items()}
        self.clips=tuple(self.info)
        self.current=-1
    def clip(self,n):
        for k,(a,b) in self.info.items():
            if a<=n<b:return k
        raise ValueError('outside captured performance: '+str(n))
    def at(self,n):
        k=self.clip(n);a,b=self.info[k]
        i=int(n)-a;f=n-int(n)
        self.current=k;self.frame=n
        self.inputs=[mix(self.tracks[name+str(k)],i,f) for name in ('cams','head','params')]
        self.cam,head,self.values=self.inputs
        self.model=pose(head)
        return self.model,self.values
    def apply(self,p,n):
        p.model,values=self.at(n)
        p.rig.update(values)
        if p.skin:
            p.skin.set(n,self.info[self.current][1]-1)
            # Camera axis in skull space. A moving observer can reveal
            # areas the performance camera saw only at grazing incidence.
            o=view(self.cam)[0]
            p.source_view=(o-p.model[:3,3])@p.model[:3,:3]
            p.source_view/=np.linalg.norm(p.source_view)
        return self
    def matched(self,p,crop=None):
        if crop is None:crop=(960.,346.,1920.)
        c=self.cam
        p.offset=(c[5:]-crop[:2])*[2./crop[2],-2.*p.w/(crop[2]*p.h)]
        return view(c,crop)
    def face_cam(self,p,angle=-26.,el=5.,width=31.,distance=108.,focus=(0.,2.33,-3.184)):
        # Attach orbit to skull. Shift only the observer; time is independent.
        p.offset=np.zeros(2)
        e,d,r,u,f=orbit(angle,el,distance,focus,1000.*distance/width)
        M=self.model[:3,:3];t=self.model[:3,3]
        return M@e+t,M@d,M@r,M@u,f

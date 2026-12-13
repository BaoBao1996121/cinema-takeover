"""Batched geometry for the orbital structure and terminal.
The mesh format is common with the evaluated Blender assets.
+X east, +Y behind the pressure car, +Z vertical. Local metres.
"""
from pathlib import Path
import os
import numpy as np,math
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/'asset'/'pier'

def unit(v):
    p=np.asarray(v)
    return p/np.linalg.norm(p,axis=-1,keepdims=True).clip(1.e-7)
def shift(p,d):
    return np.asarray(p)+d
def tint(s):
    if isinstance(s,str):
        if s in PALETTE:s=PALETTE[s]
        return np.frombuffer(bytes.fromhex(s.lstrip('#')),np.uint8)/255.
    return np.broadcast_to(np.asarray(s,float),(3,))
def gain(s,f):return tint(s)*f
def rot(deg):
    t=math.radians(deg);c=math.cos(t);s=math.sin(t)
    return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
PALETTE={'cream':'D4D2C1','fog':'ABAFAA','shell':'CBC9BA','metal':'626D6C','brushed':'8E938C','beam':'475455',
         'black':'171E20','roof':'323D40','blue':'365F72','glass':'335460','brace':'65716F','port':'D3D2C6',
         'rubber':'252829','plank':'999D97','light':'FFE9B2','ochre':'C28D37','rust':'935B37','red':'A0442C',
         'bronze':'82634A','yellow':'E8BA5E','navy':'283943','dark':'303B3C','cyan':'78BCD1','chalk':'E9EBE4'}
class Builder:
    def __init__(self,seed=17):
        self.rng=np.random.default_rng(seed)
        self.boxes=[]
        self.pipes={}
        self.data=[]
        self.placement=np.zeros(3)
        self.basis=np.eye(3)
    def frame(self,position=(0.,0.,0.),degrees=0.,basis=None):
        self.placement=np.asarray(position)
        self.basis=rot(degrees) if basis is None else np.asarray(basis)
    def pt(self,p):return np.asarray(p)@self.basis+self.placement
    def box(self,p,size,c='fog',mat=20,axes=None):
        if axes is None:axes=self.basis
        elif np.isscalar(axes):axes=rot(axes)@self.basis
        else:axes=np.asarray(axes)@self.basis
        self.boxes.append((self.pt(p),np.asarray(size),axes,tint(c),mat))
    def girder(self,p,q,w,c='beam',h=None,mat=20,up=None):
        p=np.asarray(p);q=np.asarray(q)
        n=q-p;length=float(np.linalg.norm(n))
        if length<1.e-6:return
        n=n/length
        if up is None:
            if abs(n[2])<.96:
                v=np.array([-n[1],n[0],0.])
            else:v=np.array([n[2],0.,-n[0]])
        else:v=np.cross(up,n)
        v=v/max(1.e-7,np.linalg.norm(v))
        u=np.array([n[1]*v[2]-n[2]*v[1],n[2]*v[0]-n[0]*v[2],n[0]*v[1]-n[1]*v[0]])
        self.box(.5*(p+q),(w,h or w,length),c,mat,(v,u,n))
    def pipe(self,p,q,r,c='brushed',mat=20,n=9,r2=None,caps=True):
        self.pipes.setdefault((n,caps),[]).append((self.pt(p),self.pt(q),r,r2 if r2 is not None else r,tint(c),mat))
    def line(self,points,r,c='beam',mat=20,n=6):
        for p,q in zip(points,points[1:]):self.pipe(p,q,r,c,mat,n,caps=False)
    def polygon(self,p,c='metal',mat=20,uv=None):
        pos=self.pt(p)
        idx=[i for j in range(2,len(p)) for i in (0,j-1,j)]
        q=np.zeros((len(idx),12),'f')
        face=unit(np.cross(pos[1]-pos[0],pos[2]-pos[0]))
        q[:,:3]=pos[idx]
        q[:,3:6]=face
        q[:,6:9]=tint(c)
        q[:,9]=mat
        if uv is not None:q[:,10:]=np.asarray(uv)[idx]
        self.data.append(q)
    def extrude(self,p,travel,c,mat=20):
        p=np.array(p);q=p+travel
        self.polygon(p[::-1],c,mat);self.polygon(q,c,mat)
        for j in range(len(p)):self.polygon([p[j-1],p[j],q[j],q[j-1]],c,mat)
    def truss(self,p,q,lift,div=6,width=.12,c='beam',cross='metal',flip=0,double=False,mat=20):
        a=np.linspace(p,q,div+1)
        b=a+lift
        self.girder(a[0],a[-1],width,c,mat=mat)
        self.girder(b[0],b[-1],width,c,mat=mat)
        for j in range(div+1):
            self.girder(a[j],b[j],width*.718,c,mat=mat)
            if j==div:continue
            if double or (j+flip)%2:self.girder(a[j],b[j+1],width*.647,cross,mat=mat)
            if double or (j+flip)%2==0:self.girder(b[j],a[j+1],width*.647,cross,mat=mat)
    def guard(self,p,q,h=.402,r=.016,c='brushed',bar='ochre',step=.913,m=2):
        p=np.asarray(p);q=np.asarray(q)
        n=max(1,int(np.linalg.norm(p-q)/step+.5))
        for v in np.linspace(p,q,n+1):
            self.girder(v,v+[0.,0.,h],r*2.06,c)
        for j in range(1,m+1):
            delta=[0.,0.,h*j/m]
            self.girder(p+delta,q+delta,r*(1.76 if j<m else 2.21),bar if j==m else c)
    def _boxes(self):
        for j0 in range(0,len(self.boxes),2000):
            center,size,Q,col,role=map(np.asarray,zip(*self.boxes[j0:j0+2000]))
            if np.any(size<=.0):raise ValueError('box with zero thickness')
            count=len(center)
            # Six independent surfaces with local edge coordinates to shade the rolled edge.
            ids=np.array([[0,1],[1,1],[1,0],[0,1],[1,0],[0,0]],'f')
            data=np.empty((count,6,6,12),'f')
            data[:,:,:,6:9]=col[:,None,None,:];data[:,:,:,9]=role[:,None,None]
            data[:,:,:,10:]=ids
            for i in range(3):
                r=(i+1)%3;u=(i+2)%3
                V=Q*size[:,:,None]*.5
                for k,sign in enumerate((1.,-1.)):
                    t=data[:,i*2+k]
                    t[:,:,3:6]=Q[:,i,None,:]*sign
                    t[:,:,:3]=center[:,None,:]+sign*V[:,i,None,:]+(ids[None,:,0:1]*2.-1.)*V[:,r,None,:]+(ids[None,:,1:]*2.-1.)*V[:,u,None,:]
            self.data.append(data.reshape(-1,12))
        self.boxes=[]
    def _pipes(self):
        for (width,caps),tubes in self.pipes.items():
            for j in range(0,len(tubes),2048):
                A,B,r,s,col,role=map(np.asarray,zip(*tubes[j:j+2048]))
                N=unit(B-A)
                up=np.where((np.abs(N[:,2])<.88)[:,None],[0.,0.,1.],[0.,1.,0.])
                U=unit(np.cross(N,up));V=np.cross(N,U)
                phi=np.arange(width+1)*2.*np.pi/width
                circle=U[:,None]*np.cos(phi[None,:,None])+V[:,None]*np.sin(phi[None,:,None])
                tilt=(r-s)/np.linalg.norm(B-A,axis=1).clip(.0001)
                normal=unit(circle+N[:,None]*tilt[:,None,None])
                rings=np.zeros((len(A),2,width+1,12),'f')
                for k,(C,R) in enumerate(((A,r),(B,s))):
                    rings[:,k,:,:3]=C[:,None]+circle*R[:,None,None]
                    rings[:,k,:,3:6]=normal
                    rings[:,k,:,6:9]=col[:,None]
                    rings[:,k,:,9]=role[:,None]
                    rings[:,k,:,10]=phi/(np.pi*2.)
                    rings[:,k,:,11]=k
                face=np.stack([rings[:,0,:-1],rings[:,0,1:],rings[:,1,1:],rings[:,0,:-1],rings[:,1,1:],rings[:,1,:-1]],axis=2)
                self.data.append(face.reshape(-1,12))
                if caps:
                    for k,(C,axis) in enumerate(((A,-N),(B,N))):
                        d=np.stack([rings[:,k,:-1],rings[:,k,1:],rings[:,k,1:]],axis=2)
                        d[:,:,:,3:6]=axis[:,None,None]
                        d[:,:,2,:3]=C[:,None]
                        self.data.append(d.reshape(-1,12))
        self.pipes={}
    def mesh(self):
        self._boxes();self._pipes()
        M=np.concatenate(self.data)
        if not np.isfinite(M).all():raise ValueError('non-finite vertex')
        return M
    def save(self,key):
        PATH.mkdir(exist_ok=True,parents=True)
        mesh=self.mesh()
        np.savez_compressed(PATH/(key+'.npz'),verts=mesh)
        print(key,len(mesh)//3,'triangles',mesh[:,:3].min(0).round(1),mesh[:,:3].max(0).round(1),flush=True)

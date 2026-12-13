"""Reusable cloth lofts, rounded hardware, and the offline crew costume atlas.
All measurements are in the seated rig's Y-up centimetre space.
"""
import numpy as np,cv2,math,sys
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial.transform import Rotation
from headform import ASSETS,Actor,clamp,smooth,unit,grid,normals,TAU
from proof import image
from functools import lru_cache

def vector(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def color(c):return np.array(c)/255.
SHELL=color((135,140,131))
BORDER=color((113,120,116))
LINER=color((34,38,39))
WEB=color((43,49,51))
LEATHER=color((69,78,80))
BLACK=color((23,26,27))
METAL=color((73,82,83))
SILVER=color((158,160,147))
CHROME=color((182,181,167))
RED=color((144,41,30))
CLIP=color((45,50,52))
DARK=color((27,31,32))
STITCH=color((95,100,96))
HARD=32
SOFT=30
RIB=31
SATIN=33
TEXT=34
STENCIL=35
WOVEN=36
POLY=37
LIGHT=38
FLORA=39
GLASS=40
SKIN=41
POWER=42
patches={
# Name (origin+size in atlas, source frame, four corners in the 1920x692 gate).
'badge':((10,10,380,164),29995,[[1003,506],[1080,504],[1098,547],[1018,549]]),
'label':((410,10,466,204),29995,[[664,585],[792,565],[811,615],[682,637]]),
'blue':((891,10,253,185),29791,[[692,346],[712,335],[708,367],[684,377]]),
'red':((891,222,253,182),29791,[[683,378],[708,369],[703,398],[677,407]]),
'caution':((1162,10,298,198),30195,[[1174,333],[1226,337],[1224,365],[1173,361]]),
'handle':((1486,10,340,244),30195,[[1223,396],[1296,400],[1295,452],[1221,451]]),
'grid':((12,258,344,360),29995,[[574,508],[651,493],[677,574],[601,597]]),
'zipper':((382,258,328,258),29995,[[762,537],[803,547],[815,562],[779,570]]),
'pad':((736,440,496,340),29995,[[491,96],[601,96],[601,182],[491,182]]),
'rose':((1254,292,570,404),29791,[[854,295],[909,299],[906,336],[854,341]]),
'glove':((12,694,512,412),29791,[[816,465],[879,456],[899,493],[826,502]]),
'sleeve':((558,810,454,412),29791,[[695,438],[770,446],[769,491],[693,478]]),
'stamp':((1045,813,410,436),29791,[[274,307],[336,304],[343,372],[268,369]]),
'plug':((1497,780,384,486),29791,[[920,470],[981,466],[980,516],[917,518]])}
def bake_atlas():
    work=ASSETS/'costume.png'
    if '--quick' in sys.argv and work.is_file():return
    sheet=np.zeros((2048,2048,3),np.uint8)
    for n in sorted({v[1] for v in patches.values()}):
        pic=image(n,3840)[112:-112]
        for label,((x,y,w,h),nn,bounds) in patches.items():
            if n!=nn:continue
            M=cv2.getPerspectiveTransform(np.float32(bounds)*2,np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]]))
            patch=cv2.warpPerspective(pic,M,(w,h),flags=cv2.INTER_CUBIC)
            sheet[y-6:y+h+6,x-6:x+w+6]=np.pad(patch,((6,6),(6,6),(0,0)),mode='edge')
    cv2.imwrite(str(work),sheet[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,6])
def atlas(tag,x,y):
    (a,b,w,h),_,_=patches[tag]
    return np.stack(np.broadcast_arrays(a+1+(w-2)*x,b+1+(h-2)*y),axis=-1)/2048.
def xp(u,p=.74):
    return np.sign(u)*(np.abs(u)**p)
def lerp(a,b,t):
    return (1.-t)*a+t*b
def spl(values,q,arc=False,monotone=False):
    v=np.array(values)
    k=np.arange(len(v),dtype=float)
    if arc:k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v[:,:3],axis=0),axis=-1))]
    return (PchipInterpolator if monotone else CubicSpline)(k/k[-1],v,axis=0)(q)
def shell_normal(p):
    return unit(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
def strip_normal(line):
    return unit(np.gradient(line,axis=0))
def passing(line,right=(1.,0.,0.),drift=False):
    h=strip_normal(line)
    r=np.tile(np.array(right,float),(len(h),1))
    if drift:
        for i in range(1,len(r)):r[i]=unit(r[i-1]-np.dot(r[i-1],h[i])*h[i])
    w=unit(np.cross(h,r));u=unit(np.cross(w,h))
    return u,w
def section(curve,width,depth,right=(1.,0.,0.),power=.65,steps=29,drift=False):
    u,v=passing(curve,right,drift)
    ang=np.linspace(0.,TAU,steps)
    c=np.broadcast_to(width,len(curve))
    d=np.broadcast_to(depth,len(curve))
    return curve[:,None,:]+(c[:,None]*xp(np.cos(ang),power))[:,:,None]*u[:,None,:]+(d[:,None]*xp(np.sin(ang),power))[:,:,None]*v[:,None,:]
class Outfit(Actor):
    def box(self,key,c,size,r,col,role=HARD,rot=None,steps=6):
        # Axis-aligned base, rounded in all three dimensions. Split normals
        # from the signed distance to the inner cuboid preserve the bevel.
        rx,ry,rz=np.asarray(size)*.5
        r=max(.001,min(r,rx*.991,ry*.991,rz*.991))
        o=[]
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(steps):
                a=(i+j/(steps-1))*np.pi*.5
                o.append((sx*(rx-r),sy*(ry-r),math.cos(a),math.sin(a)))
        o=np.array(o+[o[0]])
        pts=[];norm=[]
        for sign in [-1,1]:
            angles=np.linspace(-np.pi*.5,0,steps) if sign<0 else np.linspace(0,np.pi*.5,steps)
            for b in angles:
                n=vector(o[:,2]*math.cos(b),o[:,3]*math.cos(b),math.sin(b))
                p=vector(o[:,0],o[:,1],sign*(rz-r))+n*r
                pts.append(p);norm.append(n)
        pts=np.asarray(pts);norm=np.asarray(norm)
        pts=np.concatenate([pts[:1]*[0.,0.,1.],pts,pts[-1:]*[0.,0.,1.]])
        norm=np.concatenate([norm[:1],norm,norm[-1:]])
        if rot is not None:pts=pts@rot.T;norm=norm@rot.T
        self.surface(key,pts+np.asarray(c),role,col,n=norm)
    def tube(self,key,p,r1,r2,col,role=HARD,sides=22,power=.43,axis=(1.,0.,0.),drift=False):
        surface=section(p,r1,r2,axis,power,sides,drift)
        self.surface(key,surface,role,col,wrap=True)
        return surface
    def disk(self,key,center,r,depth,col,role=HARD,normal=(0.,0.,1.),segments=28):
        n=unit(normal)
        u=unit(np.cross(np.eye(3)[np.argmin(abs(n))],n))
        v=np.cross(n,u)
        phi=np.linspace(0.,TAU,segments)
        d=np.cos(phi)[:,None]*u+np.sin(phi)[:,None]*v
        diff=min(r*.1,depth*.28)
        g=np.array([(0.,-depth/2),(r-diff,-depth/2),(r,-depth/2+diff),(r,depth/2-diff),(r-diff,depth/2),(0.,depth/2)])
        pts=g[:,None,0:1]*d+g[:,None,1:2]*n+center
        norms=np.stack([-n+0*d,unit(d*.39-n),unit(d-.16*n),unit(d+.16*n),unit(d*.39+n),n+0*d])
        self.surface(key,pts,role,col,n=norms)
    def seam(self,key,curve,r=.046,col=STITCH,role=SOFT,sides=6):
        line=np.asarray(curve)
        h=strip_normal(line)
        hint=np.eye(3)[np.argmin(abs(h[0]))]
        return self.tube(key,line,r,r,col,role,sides,1.,hint,drift=True)
    def decal(self,key,tag,corners,role=TEXT,tint=(1.,1.,1.),nu=10,nv=8,bump=0.):
        u,v=np.meshgrid(np.linspace(0.,1.,nu),np.linspace(0.,1.,nv))
        a,b,c,d=np.asarray(corners)
        xy=lerp(lerp(a,b,u[...,None]),lerp(d,c,u[...,None]),v[...,None])
        if bump:xy+=shell_normal(xy)*np.sin(u[...,None]*np.pi)*np.sin(v[...,None]*np.pi)*bump
        self.surface(key,xy,role,tint,uv=atlas(tag,u,v))
    def roll(self,key,data,col,role=SOFT,ny=49,nx=57,power=.943,jitter=.0,wrap=True):
        # Repeated y-section: y, x radius, z radius, z offset, x offset.
        t,u=np.meshgrid(np.linspace(0.,TAU,nx),np.linspace(0.,1.,ny))
        samples=spl(data,u,monotone=True)
        y,rx,rz,z0=samples[:,:,:4].transpose(2,0,1)
        x0=samples[:,:,4] if samples.shape[2]>4 else 0.
        j=jitter*(.33*np.sin(5*t+y*.81)+.46*np.sin(8*t+y*1.48)+.21*np.sin(17.*t-y*1.17))
        pp=vector(x0+xp(np.sin(t),power)*(rx+j),y,z0+xp(np.cos(t),power)*(rz+j))
        self.surface(key,pp,role,col,wrap=wrap)
        return pp
def mat3(x=0.,y=0.,z=0.):return Rotation.from_euler('xyz',[x,y,z],degrees=True).as_matrix()

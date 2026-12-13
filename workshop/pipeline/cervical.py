"""Anatomical transition from the facial outline into a continuous neck.

The last edge of the jaw is a shared ring, not two intersecting solids.
Ring coordinates also carry smooth head freedom and jaw influence. A Python
deformer mirrors the GPU for offline continuity and extreme pose checks.
"""
import numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial.transform import Rotation
from headform import RIM,V,extension,unit,clamp,smooth
SIZE=len(RIM)*4
def contour(points=V):
    ctrl=points[np.r_[RIM,RIM[0]]]
    return np.stack([np.interp(np.arange(SIZE+1)*.25,np.arange(len(ctrl)),q) for q in ctrl.T],axis=-1)
def cap(boundary):
    # The anterior arch descends from the hairline to both mandibular angles.
    # The posterior arch runs from ear to ear behind the occiput.
    arc=np.arange(-36,37)
    fore=boundary[arc%SIZE]
    a=arc*np.pi/72.
    width=np.sin(a);h=np.cos(a)
    pivot=fore[0]*(1-arc[:,None]/36.)*.5+fore[-1]*(1+arc[:,None]/36.)*.5
    def oval(y,z,w):
        p=np.stack([-7.47*width+(7.47-w)*h*width*1.94,
                    pivot[:,1]+h*(y+1.1),pivot[:,2]+h*(z+2.83)],axis=-1)
        # Ease the fixed occipital width into both fitted jaw corners.
        # Keeping a single hard step here creates a wrinkle at the ear,
        # especially on broad faces. Stay welded to the measured outline.
        bias=.5*((1.-width)*(fore[0,0]-7.47)+(1.+width)*(fore[-1,0]+7.47))
        p[:,0]+=bias*width**10
        p[0],p[-1]=fore[0],fore[-1]
        return p
    bridge=fore.copy()
    bridge[:,0]*=1.+.032*h
    bridge[:,1]+=.886*h**2
    bridge[:,2]-=.436*h
    end=oval(-1.85,-13.393,7.602)
    guide=np.stack([fore,bridge,oval(10.78,2.584,8.024),oval(13.63,-1.7,8.116),
                    oval(14.021,-6.263,8.072),oval(11.961,-11.082,8.187),
                    oval(7.23,-13.706,7.972),oval(2.328,-14.051,7.779),end])
    pp=PchipInterpolator([0.,.045,.149,.284,.419,.542,.709,.875,1.],guide,axis=0)(np.linspace(0.,1.,53))
    pp[:,0]=fore[0];pp[:,-1]=fore[-1]
    lo=boundary.copy()
    lo[arc%SIZE]=end
    lo[-1]=lo[0]
    return pp,lo
def throat(ring):
    # Edge loops are tighter around the mouth and spread out at the nape.
    j=np.linspace(-18.,18.,SIZE+1);d=np.abs(j)
    a=np.radians(PchipInterpolator([0.,2.,4.,6.,8.,9.,10.,11.,12.,14.,16.,18.],
                           [0.,17.86,36.64,56.17,72.83,80.26,94.22,115.12,136.15,152.66,167.18,180.])(d))*np.sign(j)
    sa=np.sin(a);ca=np.cos(a)
    def tube(y,w,z,r,t=0.):
        y=np.broadcast_to(y,j.shape)
        h=np.abs(a)
        # Two broad sternocleidomastoid contours taper under the ear.
        bands=.298*np.exp(-((h-(1.425-.892*t))/.246)**2)
        bands-=.129*np.exp(-((h-(1.105-.819*t))/.239)**2)
        bands+=.108*np.exp(-(h/.249)**2)*np.exp(-((y+11.61)/1.341)**2)
        return np.stack([sa*(w+bands),y,z+(r+bands)*ca],axis=-1)
    chin=smooth(10.1,4.,d)
    zyg=smooth(10.04,7.3,d)
    # The bone turns under the chin before soft tissue continues to the hyoid.
    y0=ring[:,1]
    y1=PchipInterpolator([0.,1.,2.,3.,4.,5.,6.,7.,8.,9.,10.,12.,15.,18.],
                         [-8.829,-8.754,-8.463,-8.179,-7.772,-7.105,-6.37,-5.604,-4.333,-3.79,-3.588,-3.412,-3.745,-4.16])(d)
    under=tube(y1,5.584,-4.949,5.349)
    under[:,0]=under[:,0]*(1.-chin*.393)+ring[:,0]*(chin*.331)
    jaw=ring*.76+under*.24
    jaw[:,0]*=1.+.009*zyg
    jaw[:,1]-=.201*chin+.064*zyg
    pad=.402*jaw+.598*under
    pad[:,1]+=.138*chin
    pad[:,0]+=.061*zyg*sa
    y2=y1-1.364-1.643*(1.-chin)
    base1=tube(y2,4.821,-5.151,5.017,.145)
    base2=tube(y2*.38-7.31,4.586,-5.152,4.743,.366)
    base3=tube(y2*.19-11.452,4.769,-5.212,5.172,.528)
    c4=tube(-16.144,5.666,-5.14,5.812,.824)
    c5=tube(-19.683,7.398,-5.478,7.728,1.)
    c6=tube(-25.,9.661,-6.041,9.772,1.)
    guide=np.stack([ring,jaw,pad,under,base1,base2,base3,c4,c5,c6])
    tt=np.array([0.,.06,.127,.188,.286,.411,.562,.712,.867,1.])
    tau=np.linspace(0.,1.,85)
    pp=CubicSpline(tt,guide,axis=0)(tau)
    # Curvature fairing below the joint is deliberately spatial, preserving
    # vertex correspondence with the 4x subdivided face boundary.
    for _ in range(5):
        q=pp[:,:-1]
        even=(.5*q+.25*(np.roll(q,1,axis=1)+np.roll(q,-1,axis=1)))
        pp[:,:-1]+=smooth(.0,.196,tau)[:,None,None]*(even-q)
        pp[:,-1]=pp[:,0]
    # Progressive weights preserve the orientation near the jaw, allow the
    # cervical column to bend, and pin the bottom of the neck in the torso.
    x,y,z=pp.transpose(2,0,1)
    move=1.-smooth(-3.79,-20.932,y)
    move+=smooth(.27,.0,tau)[:,None]*(1.-move)
    influence=1.-smooth(.026,.283,tau)[:,None]*np.ones_like(y)
    uv=np.stack([move,influence],axis=-1)
    base=extension(pp)
    tone=base[:1]*np.array([.803,.821,.825])
    tone=tone+np.array([.018,.009,.008])
    shade=smooth(.0,.28,tau)[:,None,None]
    color=base+(tone-base)*shade
    z1=np.exp(-((y+13.386-.263*np.cos(a*2.182))/.065)**2)
    color*=1.-.047*z1[...,None]
    return pp,uv,color
def build(actor,points=V):
    b=contour(points)
    pp,lo=cap(b)
    actor.surface('02  Head',pp,25,extension(pp).reshape(-1,3),flip=True)
    p,q,c=throat(lo)
    actor.surface('03  Neck',p,21,c.reshape(-1,3),uv=q,wrap=True,flip=True)
    return p,q
def skin(p,uv,head,mouth):
    # Equal to cast.vert for automatic pose audits and interchange export.
    R=head[:3,:3];tr=head[:3,3]
    w=uv[...,0,None]
    j=uv[...,1,None]
    local=p.copy()
    j=j*smooth(6.775,8.58,-local[...,1:2])*smooth(-4.682,3.82,local[...,2:3])
    local+=j*mouth*np.array([0.,-.514,-.111])
    pivot=np.array([.0,-6.44,-4.884])
    q=Rotation.from_matrix(R).as_quat()
    if q[3]<0:q=-q
    B=unit(w*q+(1.-w)*np.array([0.,0.,0.,1.]))
    v=local-pivot
    xyz=B[...,:3]
    rot=v+2.*np.cross(xyz,np.cross(xyz,v)+B[...,3:4]*v)
    shift=R@pivot+tr-pivot
    shift_w=w*(.38+.62*smooth(.25,.928,w))
    return pivot+rot+shift_w*shift

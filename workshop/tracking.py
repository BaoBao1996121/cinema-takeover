"""Resolve a screen hit to the moving rigid body underneath it, on demand."""
import math
import numpy as np
import world as W
import rupture

def offset(index,age):
    # The same transform is used by the renderer, for all three breaking assemblies.
    angle=(index+.5)*math.pi/6+math.pi
    radius=math.log(1.+age)*(12.+index%5*5.)
    return W.V(radius*math.cos(angle),radius*math.sin(angle),(index%4-1.5)*6.*age-3.32*age*age),age*(.07+.014*index)*(-1)**index

def rotate(z):
    c,s=math.cos(z),math.sin(z)
    return np.array(((c,-s,0),(s,c,0),(0.,0.,1.)))

def pose(kind,i,t):
    if kind=='deck':return __import__('flightdeck').pose(t)
    if kind=='cap':
        if t<=2020.:return
        p,a=__import__('fallout').head_pose(t)
        return p,rotate(a)
    if kind=='air':
        if t<=1284. or (i==14 and t>=2010.04):return
        import flight
        pos,heading,_,_,bank,pitch=flight.velocity_basis(t,i)
        if i not in (0,14):
            bank=np.linspace(-.62,.62,9)[max(0,min(8,round(4+bank*6.)))]
            pitch=.088*math.sin(bank)
        c,s=math.cos(bank),math.sin(bank)
        a,b=math.cos(pitch),math.sin(pitch)
        return pos,rotate(heading)@np.array(((a,-b*s,-b*c),(0,c,-s),(b,a*s,a*c)))
    if kind=='09':
        if t>=1691.:return
        p=W.P9
        dt=max(0.,t-rupture.TIME)
    else:
        if t<2020.:return
        p=W.V(0,0,W.ring_z(t))
        if kind=='ring':
            if t<2033.86:return
            dt=t-2033.86
        else:
            p[2]+=max(0.,2030.-t)**2*36.
            dt=max(0.,t-2034.55)**1.7*.059
    move,a=offset(i,dt)
    if kind!='09':return p+move,rotate(a)
    # Give the torn bays three-axis angular momentum about their own centre.
    # The numbered bogie has a measured centre which also drives F12.
    angle=(i+.5)*math.pi/6+math.pi
    anchor=W.V(math.cos(angle)*15.,math.sin(angle)*14.,0.)
    if i==4:anchor=W.V(15.9,-13.58,-.73)
    elapsed=dt*(1.-.18*math.exp(-dt*4.))
    tilt=(.64 if i==4 else .94*math.cos(i*5.14))*elapsed
    bank=(-.42 if i==4 else .83*math.sin(i*2.61))*elapsed
    x,y=math.cos(tilt),math.sin(tilt)
    q,r=math.cos(bank),math.sin(bank)
    R=rotate(a)@np.array(((q,r*y,r*x),(0,x,-y),(-r,q*y,q*x)))
    return p+move+(rotate(a)-R)@anchor,R

def surface(mesh,p,tol):
    # Bounded nearest triangle test. Do not snap a neighbouring cable to a car.
    if mesh.size==0:return math.inf
    candidate=np.all((p>=mesh.min(axis=1)-tol)&(p<=mesh.max(axis=1)+tol),axis=1)
    tri=mesh[candidate].astype(float)
    if not len(tri):return math.inf
    a,b,c=tri.transpose(1,0,2)
    u,v,delta=b-a,c-a,p-a
    def dot(l,r):return (l*r).sum(axis=1)
    n=np.cross(u,v);nn=dot(n,n)
    y=dot(n,np.cross(delta,v))/np.maximum(nn,1.e-17)
    z=dot(n,np.cross(u,delta))/np.maximum(nn,1.e-17)
    valid=(nn>1.e-17)&(y>=0.)&(z>=0.)&(y+z<=1.)
    best=np.min(abs(dot(n,delta)[valid])/np.sqrt(nn[valid]),initial=np.inf)
    for src,dst in ((a,b),(b,c),(c,a)):
        edge=dst-src
        h=np.clip(dot(edge,p-src)/np.maximum(dot(edge,edge),1.e-17),0.,1.)
        dist=(p-src)-edge*h[:,None]
        best=min(best,math.sqrt(np.min(dot(dist,dist))))
    return best

class Anchor:
    def __init__(self,kind,index,local):
        self.kind,self.index,self.local=kind,index,local
    def __call__(self,t):
        joint=pose(self.kind,self.index,t)
        if joint is not None:return joint[0]+joint[1]@self.local

def resolve(stage,p,t):
    tol=min(.85,.063+np.linalg.norm(stage.free[0]-p)*.003)
    result=None
    for kind,meshes in stage.anchors.items():
        for i,mesh in enumerate(meshes):
            joint=pose(kind,i,t)
            if joint is None:continue
            loc=joint[1].T@(p-joint[0])
            if np.max(np.abs(loc))>{'deck':13.,'cap':160.,'air':13.,'09':40.,'ring':410.,'hub':450.}[kind]:continue
            error=surface(mesh,loc,tol)
            if error<tol:result=Anchor(kind,i,loc);tol=error
    return result

def hook(c,stage,x,y):
    if c.gallery or c.compare or c.movie or c.help:return
    from focus import point
    p=point(stage,x,y)
    a=resolve(stage,p,c.t) if p is not None else None
    if a is None:
        c.notice('请选 09 号舱、近景编队或解体中的环架')
        return
    c.book=(c.t,c.cam,c.base,c.fov,c.mode)
    eye=c.cam[0]
    c.manual()
    c.anchor=a;c.lock=eye-p
    c.mode=18;c.grab=0;c.glide=c.focus=None
    c.tick(0.)
    name={'deck':'观察机','cap':'动力头','09':'09 号舱','air':'编队','ring':'环架','hub':'中转站'}[a.kind]
    c.notice('已跟随  '+name+'  /  %02d     ·     右拖环绕    退格返回'%(a.index+1))

"""Free lenses for both stages. World time, framing and transport are independent.

Outside: metres, +Z up, moving with the car by default. Inside: centimetres,
+Y up, +Z towards the front hatch. Pose transfer uses the full basis,
including film roll and the off-centre gate.
"""
from pathlib import Path
import math
import numpy as np
from cutlist import GATE,ROOT,EXTERIORS
import airspace as A
from gantry import camera
from portrait import orbit

FLOOR=-1.748
def norm(v):return math.sqrt(float(v@v))
def unit(v):return v/max(norm(v),1.e-8)
def rotate(x,axis,radians):
    c=math.cos(radians);s=math.sin(radians)
    return x*c+np.cross(axis,x)*s+axis*((axis@x)*(1.-c))

class Hull:
    def __init__(self,x,info):
        self.start=info[:3];self.factor=1./info[3]
        self.shape=info[4:].astype('i')
        self.data=x
        self.size=self.shape[1]*self.shape[2]
    def hit(self,p):
        v=np.rint((p-self.start)*self.factor).astype('i')
        keep=((v>=0)&(v<self.shape)).all(axis=1)
        if keep.any():
            x,y,z=v[keep].T
            i=x*self.size+y*self.shape[2]+z
            keep[keep]=((self.data[i>>3]>>(7-(i&7)))&1).astype(bool)
        return keep

class Clearance:
    """Swept point against dilated static surfaces and moving envelopes."""
    def __init__(self,fleet=None):
        with np.load(ROOT/'asset'/'clearance.npz') as f:
            self.d={k:Hull(f[k],f[k+'_info']) for k in f.files if not k.endswith('_info')}
        self.fleet=fleet
        if fleet is not None:
            bounds={}
            for label in fleet.indices:
                if label.startswith('walk'):
                    bounds[label]=((0.,0.),(.16,.171),.788)
                else:
                    with np.load(ROOT/'asset'/'pier'/('road_'+label+'.npz')) as p:
                        v=p['verts'][:,:3]
                    l=v.min(0);h=v.max(0)
                    bounds[label]=(.5*(l+h)[:2],.5*(h-l)[:2]+.132,h[2]+.155)
            items=[bounds[a[0]] for a in fleet.all]
            self.dir=fleet.R[:,:2,:2].transpose(0,2,1)/fleet.size[:,None,None]
            self.bias=np.einsum('nij,nj->ni',fleet.R[:,:2,:2],[a[0] for a in items])
            self.box=np.array([a[1] for a in items])*fleet.size[:,None]
            self.top=np.array([a[2] for a in items])*fleet.size-2.047
    def set(self,k,n,marks=None):
        self.k=k;self.n=n
        self.air=k in EXTERIORS
        if self.air:
            self.h=A.height(k,n)
            self.shoe=A.shoe(k,n)
            self.busy=k in (8,10,15)
            self.halo=A.halo(k,n)
            self.peers=A.others(k,n)
            if self.fleet:
                self.roads=self.fleet.centers(round(n) if k==15 else 28381)+self.bias
        else:
            self.h=.0;self.heads=[]
            for q in marks.values():
                v=q['root']@q['head']@np.array([.0,2.7,-4.5,1.])
                self.heads.append(v[:3])
            self.heads=np.array(self.heads)
    def collisions(self,p):
        if not self.air:
            h=self.d['room'].hit(p)
            # The side bay and forward gallery form an L. Test the inside
            # corner along the sweep so diagonal movement slides along it.
            h|=(p[:,0]<-252.)&(p[:,2]>237.)
            q=(p[:,None,:]-self.heads[None,:,:])/[15.6,19.6,18.7]
            h|=(np.einsum('pni,pni->pn',q,q)<1.).any(axis=1)
            return h
        h=self.d['lift'].hit(p)
        z=p[:,2]+self.h
        if z.min()<=283.:
            xyz=p.copy();xyz[:,2]=z
            if z.max()>=87.:h|=self.d['tower'].hit(xyz)
            if z.min()<98.:
                h|=self.d['port'].hit(xyz)
                h|=self.d['busy' if self.busy else 'clear'].hit(xyz)
            if z.min()<82.+self.shoe:
                xyz[:,2]-=self.shoe
                h|=self.d['sled'].hit(xyz)
            if self.fleet and z.min()<1.86:
                keep=(z<1.86)
                q=p[keep,None,:2]-self.roads[None,:,:]
                v=np.einsum('sni,nji->snj',q,self.dir)
                allowed=(np.abs(v)<self.box[None,:,:]).all(axis=2)&(z[keep,None]<self.top)
                if not self.busy:allowed&=self.fleet.both
                h[keep]|=allowed.any(axis=1)
        # Sweeps through high inspection bridges can start kilometres
        # from the port. Preserve the central bore of the annular truss.
        pz=p[:,2]-self.halo[2]
        if pz.max()>-16. and pz.min()<(46. if self.k==8 else 17.):
            local=p-np.asarray(self.halo)
            h|=self.d['ring'].hit(local)
            if self.k==8:h|=self.d['brake'].hit(local)
        for peer in self.peers:h|=self.d['lift'].hit(p-np.asarray(peer[:3]))
        return h
    def bound(self,p):
        if self.air:
            return np.clip(p,[-880.,-965.,FLOOR-self.h],[880.,965.,6000.-self.h])
        return np.clip(p,[-345.,-93.,-177.],[202.,80.,1202.])
    def test(self,v):return self.collisions(v.reshape(1,3))[0]
    def trace(self,p,goal):
        delta=goal-p;dist=norm(delta)
        if dist<1.e-7:return p,False
        step=.198 if self.air else 2.37
        count=max(1,math.ceil(dist/step))
        t=np.arange(1,count+1,dtype=float)*(1./count)
        hit=self.collisions(p+delta[None,:]*t[:,None])
        if not hit.any():return goal,False
        j=int(hit.argmax())
        if j==0:return p,True
        return p+delta*((j-.011)/count),True
    def move(self,p,goal,slide=True):
        goal=self.bound(goal)
        q,hit=self.trace(p,goal)
        if hit and slide:
            # Preserve the tangential component along a floor or hull.
            for j in np.argsort(np.abs(goal-q))[::-1]:
                g=q.copy();g[j]=goal[j]
                q=self.trace(q,g)[0]
        return q
    def nearest(self,p):
        if not self.test(p):return p
        # The world clock can move an obstacle onto a parked observer,
        # e.g. a car crossing the service lane or a rising brace.
        n=np.arange(72)
        z=1.-(n+.5)/36.
        s=np.sqrt(1.-z*z);t=n*2.399963
        samples=np.stack([s*np.cos(t),s*np.sin(t),z],axis=1)
        for r in [.223,.446,.797,1.26,1.91,3.06,4.71,7.14,11.,16.,22.,28.,37.]:
            q=p+samples*r*(1 if self.air else 11.)
            keep=~self.collisions(q)
            if self.air:keep&=q[:,2]+self.h>FLOOR
            else:
                keep&=(q[:,1]>=-93.)&(q[:,1]<=80.)&(q[:,2]>=-177.)&(q[:,2]<=1202.)
                keep&=(q[:,0]<=202.)&(q[:,0]>=-345.)
            if keep.any():return q[np.argmax(keep)]
        return p

class Lens:
    def __init__(self,world):
        self.world=world
        self.anchored=True
        self.moved=False
        self.pick=-1
        self.air=None
        self.flow=None
        self.age=.0
        self.gate=GATE[1]/GATE[0]
    def set_lens(self,view):
        (p,d,r,u,f),offset=view
        self.eye=p.copy();self.d=d.copy();self.r=r.copy();self.u=u.copy()
        self.f=float(f);self.off=offset.copy()
    def view(self):
        return (self.eye,self.d,self.r,self.u,self.f),self.off
    def centre(self):
        t=500./self.f
        return unit(self.d-self.r*(t*self.off[0])-self.u*(t*self.gate*self.off[1]))
    def set_origin(self,k,n,flow):
        self.k=k;self.n=n;self.flow=flow;self.air=k in EXTERIORS
        self.up=np.array([0.,0.,1.]) if self.air else np.array([0.,1.,0.])
        self.world.set(k,n,flow.marks if flow else None)
    def match(self,k,n,view,flow=None):
        self.set_origin(k,n,flow)
        self.set_lens(view)
        self.target=np.zeros(3) if self.air else self.flow.pivot.copy()
        self.zoom_scale=max(.0,(self.f-840.)/max(1.,norm(self.eye-self.target)-177.))
        self.anchored=True
        self.moved=False;self.pick=-1;self.age=.0
        self.angle_reset=False
        self.film_axis=self.centre()
        self.film_focal=self.f
    def transit(self,k,n,view,flow=None):
        if self.air!=(k in EXTERIORS) or (self.air and A.craft(self.k)!=A.craft(k)):
            self.match(k,n,view,flow)
            return True
        prior=self.world.h
        self.set_origin(k,n,flow)
        if self.air:
            if not self.anchored:self.eye[2]+=prior-self.world.h
            self.eye=self.world.bound(self.eye)
        # Restore a legal location following a seek, not a precomputed path.
        self.eye=self.world.nearest(self.eye)
        return False
    def preset(self,j):
        # 0..5. Navigating away from a preset returns to a fully free lens.
        self.pick=j;self.moved=True;self.age=.0
        self.angle_reset=True
        self.anchored=True
        self.zoom_scale=0.
        if self.air:
            if self.k==15 or (self.k==28 and self.world.h<36.):
                poses=[(24.,-7.,61.,654.),(40.,-36.,61.,630.),(-7.,-6.,33.,670.,0.,-25.,-.96),
                    (-64.,-6.,14.,589.,-5.,-21.,-.1),(-14.,-61.,114.,680.,0.,-21.,0.),(-17.,-12.,68.,705.)]
                if j in (2,3):
                    self.anchored=False
                    poses[j]=(*poses[j][:-1],poses[j][-1]-self.world.h)
            else:
                poses=[(-24.,-8.,66.,678.),(69.,-26.,76.,720.),(144.,9.,87.,774.),
                    (39.,76.,81.,648.),(-158.,-27.,91.,830.),(12.,-69.,122.,774.)]
            az,el,dist,f,*at=poses[j]
            self.target=np.array(at or [0.,0.,0.])
            cam=camera([az,el,0.,dist,960.,402.,f],self.target)
        else:
            poses=[(7.,12.,211.,421.,(-34.,-29.,0.)),(-20.,12.,111.,170.,(1.,-8.,14.)),
                 (21.,11.,146.,185.,(99.,-9.,11.)),(-13.,7.,106.,161.,(-76.,-4.,9.)),
                 (-23.,7.,113.,165.,(-180.,-4.,9.)),(157.,26.,136.,255.,(-16.,-13.,11.))]
            az,el,dist,span,target=poses[j]
            self.target=np.asarray(target)
            cam=orbit(az,el,dist,self.target,1000.*dist/span)
        self.set_lens((cam,np.zeros(2)))
        self.eye=self.world.nearest(self.world.bound(self.eye))
    def focus(self):
        # A negative value selects the median depth at the view centre.
        # The original lens and aperture are kept on a pure Tab handoff.
        return -1. if self.moved else None
    def local(self):
        if self.angle_reset:return
        self.angle_reset=True
        # Bake the optical shift into the view ray. Roll is kept. With
        # a calibrated lens this changes only on explicit navigation.
        self.d=self.centre()
        self.u=unit(np.cross(self.r,self.d))
        self.r=unit(np.cross(self.d,self.u))
        self.off=np.zeros(2)
    def direct(self,direction):
        self.d=unit(direction)
        r=np.cross(self.d,self.up)
        if r@r>1.e-6:self.r=unit(r)
        self.u=unit(np.cross(self.r,self.d))
        self.off=np.zeros(2);self.angle_reset=True
    def centre_subject(self):
        self.direct(self.target-self.eye)
        self.moved=True;self.pick=-1
    def turn(self,dx,dy,orbiting=False):
        if not (dx or dy):return
        self.local()
        old=self.d
        sign=-1. if not orbiting else 1.
        gain=.00384*min(1.56,733./self.f) if not orbiting else .00479
        yaw=sign*dx*gain
        tilt=sign*dy*gain
        ang=math.asin(float(np.clip(self.d@self.up,-1.,1.)))
        tilt=min(max(tilt,-1.562-ang),1.562-ang)
        pitch=self.r
        # Keep drag directions intuitive even when looking nearly straight up.
        if abs(self.d@self.up)<.99997:pitch=unit(np.cross(self.d,self.up))
        d=rotate(rotate(self.d,pitch,tilt),self.up,yaw)
        if orbiting:
            centre=self.target
            axis=max(2.,float((centre-self.eye)@self.d))
            if axis<.324*norm(centre-self.eye):axis=max(3.,.76*norm(centre-self.eye))
            pivot=self.eye+axis*old
            goal=pivot-axis*d
            self.translate(goal-self.eye,False,False)
            d=unit(pivot-self.eye)
        self.direct(d)
        if not self.air and not orbiting and self.zoom_scale>0. and self.f>879.:
            # Scanning well off axis with a cinema telephoto is very slow.
            # Widen progressively, unless the visitor explicitly zoomed.
            radians=math.acos(float(np.clip(self.film_axis@self.d,-1.,1.)))
            spans=radians*self.film_focal*.001
            self.f=min(self.f,879.+(self.film_focal-879.)*(1.-A.smooth(.205,1.13,spans)))
        self.moved=True;self.pick=-1
    def translate(self,delta,auto=True,slide=True):
        self.eye=self.world.move(self.eye,self.eye+delta,slide=slide)
        if not self.air and auto and self.zoom_scale>0.:
            # A long-lens film camera can begin behind the removable front
            # wall. Relax the zoom as it comes down the aisle.
            limit=840.+self.zoom_scale*max(.0,norm(self.eye-self.target)-177.)
            self.f=min(self.f,limit)
        self.moved=True;self.pick=-1
    def dolly(self,d,zoom=False):
        if not d:return
        self.local()
        if zoom:
            self.f=min(12300.,max(295.,self.f*1.154**d))
            self.zoom_scale=.0;self.moved=True;self.pick=-1
        else:
            r=norm(self.target-self.eye)
            scale=max(1.49,min(78.,.106*r)) if self.air else max(4.,min(85.,.088*r))
            if not self.air and self.eye[2]<215.:scale=min(scale,10.8)
            self.translate(self.d*scale*d)
    def keys(self,dt,held):
        f=lambda x:float(ord(x) in held)
        move=self.centre()*(f('W')-f('S'))+self.r*(f('D')-f('A'))+self.up*(f('E')-f('Q'))
        if move@move<.000001:
            self.age=.0
            return False
        shift=16 in held;slow=17 in held
        self.local()
        self.age=min(self.age+dt,2.7)
        if self.air:
            distance=norm(self.eye)
            # Exponential travel at large distances, walk speed close to
            # traffic and the hull. The lift's own velocity is already added.
            floor=self.world.h+self.eye[2]
            near_deck=(floor<8. and abs(self.eye[1])<96. and abs(self.eye[0])<85.)
            if near_deck and not shift:
                speed=6.61 if floor<2.8 else 15.36
            else:
                speed=max(8.,min(1430.,1.43*(distance-20.)))
                if shift:speed=min(2110.,max(92.,speed*3.21))
                else:speed=min(1564.,speed*(1.+.77*A.smooth(.29,1.94,self.age)))
            if slow:speed=min(4.21,speed*.142)
        else:
            speed=137.
            if self.eye[2]>235.:speed+=2.327*(self.eye[2]-235.)
            if shift:speed*=2.67
            if slow:speed*=.188
        self.translate(unit(move)*dt*speed)
        return True

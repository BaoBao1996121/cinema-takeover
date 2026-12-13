"""SEV-09 tracking camera and emissive debris. One world clock, including frozen replays."""
from math import cos,sin,log1p,pi
import numpy as np
import world as W
from world import V,P9,look,smooth

TIME=40265./24.
LAST=1687.
def tilt(e,target,f,b):
    eye,d,r,q,_=look(e,target,f)
    return eye,d,r*cos(b)+q*sin(b),q*cos(b)-r*sin(b),f
def corner(t):
    import tracking
    data=tracking.pose('09',4,min(t,1690.99))
    return data[0]+data[1]@V(16.,-14.,-1.48)
def camera(t):
    n=t*24.
    if n<40239.:
        k=(n-40148.)/60
        return tilt(P9+V(13.86+1.72*k,-27.08,-5.96),P9+V(-2.19+.27*k,-16.55,.672),1113.-46.*k,.064-.023*k)
    if n<40258.:
        k=(n-40239.)/19.
        return tilt(P9+V(1.5+k*.61,-22.35,.62-.5*k),P9+V(-3.84+.12*k,-17.53,3.04-2.72*smooth((n-40249.)/.85)),787.,-.078)
    if n<40270.:
        a=(n-40260.)/24.
        rush=smooth((n-40261.4)/8.8)
        kick=smooth((n-40262.)/3.5)-smooth((n-40265.5)/4.5)
        eye=P9+V(63.-a*10.,-78.-a*6.,-13.+a*5.-10.4*rush)
        aim=P9+V(1.9+3.88*rush,-3.5*rush,-3.11-2.72*rush+2.23*kick)
        return tilt(eye,aim,589.+319.*rush,.014-.18*kick+.27*rush)
    # Work from the serial-bearing bogie frame. Keep the separation event
    # and the pixel-pick anchor on exactly the same rigid transform.
    import tracking
    pose=tracking.pose('09',4,t)
    if pose is None:return W.camera_view(t,3)
    origin,R=pose
    u=n-40265.
    approach=smooth((u-5.)/8.)
    rim=smooth((u-18.)/20.)
    swing=smooth((u-31.)/21.)
    alpha=-.395+.674*approach+.348*rim-1.047*swing
    reach=24.5-3.5*approach+5.3*swing
    h=-14.7+7.71*approach+4.39*rim-6.847*swing
    bank=.24+.62*approach+.137*rim+.33*swing
    f=650.+88.*approach-128.*swing
    centre=origin+R@V(15.9,-13.58,-.73)
    # Follow the centre, allowing the carriage to tumble in front of the lens.
    roll=tracking.rotate(.126*max(0.,t-TIME))
    eye=centre+roll@V(reach*cos(alpha),reach*sin(alpha),h)
    _,_,right,up,_=tilt(eye,centre,f,bank)
    aim=centre+right*(3.21*approach-3.77*swing)-up*(1.67-1.49*approach-1.42*rim-2.11*swing)
    return tilt(eye,aim,f,bank)
def follow(t):
    u=t-TIME
    if u<0:return camera(TIME-.2)
    target=corner(t)
    a=-1.105+u*.91
    dist=24.+6.*np.cos(u*1.32)
    return tilt(target+V(dist*cos(a),dist*sin(a),-7.+7.*sin(u*.86)),target,650.,-.096*sin(u*.95))

def make_seeds():
    rng=np.random.default_rng(9722)
    D=rng.normal(size=(23,1,3))
    D/=np.linalg.norm(D,axis=-1,keepdims=True)
    D[0,0]=[.71,-.66,-.18];D[1,0]=[.7,-.49,-.62]
    speed=rng.uniform(31.,85.,(23,1,1))
    seq=np.linspace(.005,1.73,45)[None,:,None]
    return (D,speed,seq,rng.uniform(.0,.33,(23,1,1)),rng.uniform(-1.,1.,(23,45,3)),
            rng.uniform(.3,1.,(23,1,1)))
SEEDS=make_seeds()
def wakes(squad,t):
    age=t-TIME
    if not .022<age<5.5:return
    axis,speed,delta,offset,noise,gain=SEEDS
    since=age-offset
    life=np.maximum(0.,since-delta)
    factor=np.clip(2.7-since*.86,0.,1.)
    grid=P9+axis*(speed*np.log1p(life*1.3)+4.)
    grid[:,:,2]-=(3.1*life**2)[:,:,0]
    grid+=noise*(.025+.17*delta)
    ok=(life[...,0]>0.)
    if not ok.any():return
    width=(.22+delta*2.1)*gain
    fall=gain*np.exp(-delta*1.2)*factor
    col=np.array([.063,.067,.065])+np.array([1.7,.324,.046])*np.exp(-delta*6.7)*gain
    squad.plume(grid[ok],grid[ok],col[ok]*.27,width[...,0][ok]*2.47,fall[...,0][ok]*.18,2.)
    active=ok[:,1:]
    if active.any():
        start=grid[:,:-1][active];end=grid[:,1:][active]
        squad.plume(start,end,col[:,1:][active]*.42,width[:,1:,0][active]*1.41,fall[:,1:,0][active]*.72,0.)
    k=ok[:,0]
    squad.plume(grid[:,0][k],grid[:,0][k],(8.,2.68,.75),2.5,fall[:,0,0][k]*.89,1.)

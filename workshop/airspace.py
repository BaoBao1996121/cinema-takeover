"""Frame-accurate choreography of the six exterior shots.

Positions are measured in the Blender car's local metre convention. World
heights, inferred where the deck is not visible, are staging decisions.
The moving origin keeps the deck, guide bores, sparks and fire aligned.
"""
from functools import lru_cache
import numpy as np, math
from cutlist import Edit
import gantry as G

edit=Edit('outside')
ORIGIN=np.zeros(3)
def smooth(a,b,t):
    v=max(0.,min(1.,(t-a)/(b-a)))
    return v*v*(3.-2.*v)

class Curve:
    """Monotone cubic with continuous velocity, no playback SciPy dependency."""
    def __init__(self,nodes):
        self.x,self.y=np.array(nodes,float).T
        h=np.diff(self.x)
        s=np.diff(self.y)/h
        self.m=np.zeros_like(self.x)
        self.m[0]=s[0];self.m[-1]=s[-1]
        for j in range(1,len(s)):
            if s[j]*s[j-1]>0.:
                w1=2*h[j]+h[j-1];w2=2*h[j-1]+h[j]
                self.m[j]=(w1+w2)/(w1/s[j-1]+w2/s[j])
    def __call__(self,t):
        if t<=self.x[0]:return float(self.y[0])
        if t>=self.x[-1]:return float(self.y[-1])
        j=int(np.searchsorted(self.x,t))-1
        h=self.x[j+1]-self.x[j]
        u=(t-self.x[j])/h
        return float(self.y[j]+(self.y[j+1]-self.y[j])*u*u*(3.-2.*u)+
            h*u*(u-1.)*((u-1.)*self.m[j]+u*self.m[j+1]))

motion={
 8:Curve([(27965,1241),(27976,913),(27983,764),(27990,656),(27996,596),(28005,539),(28015,515)]),
 10:Curve([(28045,487),(28053,429),(28061,380),(28069,346),(28080,320),(28092,308),(28106,295),(28126,290)]),
 12:Curve([(28167,290),(28185,290.12),(28202,294.5),(28211,302.8),(28220,317.3),(28227,337),(28235,370),(28242,409),(28250,470),(28256,527)]),
 15:Curve([(28381,0.),(28455,0.)]),
 28:Curve([(29069,1.36),(29080,1.68),(29087,2.1),(29093,2.86),(29099,4.49),(29104,6.672),
           (29110,10.72),(29116,15.18),(29126,28.69),(29133,48.17),
           (29139,77.84),(29143,92.18),(29144,97.55),(29145,104.02),(29146,114.36),
           (29147,126.41),(29148,138.53),(29150,159.72),(29152,178.4),(29159,228.14),(29165,281.6),
           (29167,308.6),(29175,413.65),(29188,586.8)])
}
def height(k,n):
    if k==14:
        t=n-28319.
        return 2660.+26.755*(t+.106)+.106*t*t
    return motion[k](n)
# The starting carriage follows the launch until its own limit, then
# travels a little farther under braking while the car climbs away.
def shoe(k,n):
    if k!=28:return .0
    # The grilles on the underside still cover the socket on 29135.
    # Match the velocity through separation and stop just below the
    # upper sheave. Kept continuous for rolling shutter samples and seeks.
    release=29134.83
    if n<=release:return height(k,n)
    coast=1.402
    v=(height(k,release+.02)-height(k,release-.02))/.04
    t=min(1.,(n-release)/coast)
    return height(k,release)+v*coast*t*(1.-.5*t)
def film(k,n):
    return G.camera(G.params(n,k),ORIGIN)
def craft(k):return 7 if k in (8,10,12,14) else 2
def clamp(k,n):
    c=edit.by_shot[k]
    return max(float(c.start),min(float(c.end-1),float(n)))
def drive(k,n):
    """Heat, throttle, turbulent wake, guide friction, diffuse flare."""
    if k==15:return 0.,0.,0.,0.,0.
    if k==28:
        t=smooth(29098.,29121.,n)
        return (smooth(29092,29113,n),t,smooth(29107.,29147.,n),0.,
            smooth(29096.,29122.,n)*(1.-.64*smooth(29142.,29183.,n)))
    if k==12:
        return 1.,smooth(28171.,28190.,n),smooth(28183.,28225.,n),0.,.11
    if k==14:return 1.,1.,1.,0.,.044
    if k==8:return 1.,.236,.126,smooth(27972,27999,n),.029
    return 1.,.06+.094*smooth(28056.,28084.,n),.045,1.-smooth(28081.,28116.,n),.066
# Axis of each overhead ring and its stationary altitude. Different levels
# have different layouts. A distant guide is modelled past the featured one.
HALO={15:(10.,110.,5164.),28:(10.,110.,5164.),8:(0.,51.,4568.),10:(-25.,40.,1332.),12:(14.,82.,1356.),14:(10.,110.,5164.)}
def halo(k,n):
    x,y,z=HALO.get(k,HALO[10])
    return x,y,z-height(k,n)
NEXT_A=Curve([(28045.,957.),(28051.,771.),(28057.,676.),(28065.,521.),
    (28068.,481.),(28073.,404.),(28081.,339.),(28126.,265.)])
NEXT_B=Curve([(28045.,319.),(28065.,370.),(28078.,435.),(28085.,441.),
    (28089.,440.7),(28103.,437.1),(28126.,433.)])
def others(k,n):
    """Neighbouring cable cars. Inferred paths for the periphery."""
    h=height(k,n)
    if k==8:
        return [(-72.,289.,2467.+4.3*(n-27965)-h,0.)]
    if k==10:
        return [(135.6,209.,NEXT_A(n)-h,0.),(-69.,368.,NEXT_B(n)-h,0.)]
    if k==14:
        return [(47.,305.,4410.+28.83*(n-28380)-h,0.),(-141.,246.,4434.+27.044*(n-28380)-h,0.)]
    return []
def split_cam(cam):return (*cam[:4],float(cam[4]))
def omega(angle):
    t=math.radians(angle)
    return math.cos(t),math.sin(t)

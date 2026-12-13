"""One eight-shot edit shared between the live spectator and the offline renderer."""
import math
import world as W

PLAN=[(69,1168.55,7),(65,1291.5,10),(91,1676.08,10),(70,1678.25,-1),(39,1678.25,4),(43,1900.12,10),(74,48204/24,10),(202,2032.82,-2)]
FRAMES=sum(n for n,_,_ in PLAN)
DURATION=FRAMES/24.

def sample(sec,start,n,m):
 t=start+sec
 if m==-1:
  t=start;v=sec*24/n;v=v*v*(3-2*v)
  ang=-.919-1.95*v
  pose=W.look(W.P9+W.V(72*math.cos(ang),72*math.sin(ang),-14.+23.*v),W.P9,562.)
 elif m==-2:pose=W.collapse_view(t)
 elif m==7:pose=W.ascent(t)
 else:pose=W.camera_view(t,m)
 return t,pose

def view(seconds):
    # Work in frame space so a chapter boundary never slips into the prior cut.
    frame=min(FRAMES-1.e-5,max(0.,seconds*24.))
    base=0
    for k,(n,start,mode) in enumerate(PLAN):
        if frame<base+n:
            t,pose=sample((frame-base)/24.,start,n,mode)
            return t,pose,k,0. if mode==-1 else 1.
        base+=n
    raise ValueError(seconds)

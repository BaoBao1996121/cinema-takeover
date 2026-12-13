"""Vertical vanishing direction from the cable bundles.

This observes independent long lines in the plate, before fitting any
vehicle detail. A direction on the sphere is well-defined at the horizon
where the screen-space vanishing point itself lies at infinity.
"""
import numpy as np,cv2
from scipy.optimize import least_squares

def principal(angles,f):
    pitch,roll=np.radians(angles)
    return np.array([np.sin(roll)*np.cos(pitch),-np.cos(roll)*np.cos(pitch),np.sin(pitch)/(1.92*f)])
def segments(grey):
    ds=cv2.createLineSegmentDetector(0).detect(grey)[0]
    if ds is None:return None
    data=np.array(ds,float).reshape(-1,2,2)
    data-=np.array([grey.shape[1],grey.shape[0]])*.5
    data*=1920./grey.shape[1]
    v=data[:,1]-data[:,0]
    mag=np.linalg.norm(v,axis=1)
    ok=(mag>=72.)&(np.abs(data[:,:,1]).max(1)<348.)
    if ok.sum()<6:return None
    p=data[ok].mean(1)
    normal=np.stack([-v[ok,1],v[ok,0]],1)/mag[ok,None]
    return p,normal,mag[ok]

def estimate(lines,initial):
    if lines is None:return None
    p,normal,mag=lines
    f=initial[6]
    x0=np.array(initial[1:3])
    def error(x):
        P=principal(x,f)
        diff=P[:2]-P[2]*p
        den=np.linalg.norm(diff,axis=1).clip(1.e-7)
        return (normal*diff).sum(1)/den
    start=np.abs(error(x0))
    ok=start<.27
    if ok.sum()<5:return None
    w=np.sqrt(np.minimum(4.,mag/108.))
    x=x0
    for scale in (.061,.022,.008,.0028):
        res=least_squares(lambda q:np.r_[error(q)[ok]*w[ok]/scale,(q-x0)/[7.,4.]],x,
                          loss='cauchy',x_scale='jac',max_nfev=19)
        x=res.x
    err=error(x)
    good=ok&(np.abs(err)<.01)
    if (good.sum()<6 or good.sum()/ok.sum()<.37 or np.linalg.norm((x-x0)/[11.,7.])>1.):return None
    spread=np.std(p[good,0])
    if spread<65.:return None
    return x,int(good.sum()),spread

"""A sparse, opt-in rescue for a long profile that defeated the detector.

No side-face pixels or guessed blend coefficients become training data.
One guide supplies visible nose, eye, receiver and chin landmarks. Their
tracks constrain a rigid fit of the *same* head for this interval. Always
reported as inferred pose, even on the anchor frame.
"""
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from facial import ART

def path(gray,origin,lo,hi,seed):
    tracks=np.empty((hi-lo,len(seed),2),np.float32)
    tracks[origin-lo]=seed
    for step in (1,-1):
        for i in range(origin+step,hi if step>0 else lo-1,step):
            prev=tracks[i-lo-step]
            opts=dict(winSize=(23,23),maxLevel=3)
            new,ok,_=cv2.calcOpticalFlowPyrLK(gray[i-step],gray[i],prev,None,**opts)
            back,rev,_=cv2.calcOpticalFlowPyrLK(gray[i],gray[i-step],new,None,**opts)
            move=new-prev
            valid=(ok[:,0]>0)&(rev[:,0]>0)&(np.linalg.norm(back-prev,axis=1)<1.52)
            med=np.median(move[valid],axis=0) if valid.any() else np.zeros(2)
            move[(~valid)|(np.linalg.norm(move-med,axis=1)>3.8)]=med
            tracks[i-lo]=prev+move
    return gaussian_filter1d(tracks,.731,axis=0,mode='nearest')

def fit_basis(V,side):
    eye=473 if side>0 else 468
    centre=V[[386,374] if side>0 else [159,145]].mean(0)
    centre[2]+=.251
    ear=np.array([9.497*side,.375,-4.091])
    return np.vstack([V[1],centre,ear,V[152]]),eye
def build(gray,start,samples,expressions,supported,guide,marker):
    V=np.load(ART/'fit.npz')['vertices']
    lo,hi=guide['interval']
    i0,i1=lo-start,hi-start
    anchor=guide['frame']-start
    keys=['nose','eye','receiver','chin']
    if not 0<=i0<=anchor<i1<=len(gray):raise ValueError('profile anchors must be inside this take')
    side=1 if guide['nose'][0]<guide['receiver'][0] else -1
    points=np.array([guide[k] for k in keys],float)
    if points.shape!=(4,2) or np.linalg.norm(points[0]-points[2])<28:raise ValueError('invalid side-profile guide')
    traced=path(gray,anchor,i0,i1,points)
    base,iris=fit_basis(V,side)
    scale=np.linalg.norm(points[0]-points[2])/abs(base[0,2]-base[2,2])
    # When the ear occludes the far side, nose/receiver spacing alone
    # underestimates scale. A lens-scale and yaw prior can disambiguate
    # a turn away from the camera without an additional identity fit.
    scale=float(guide.get('scale',scale))
    prior=np.float64([0.,guide.get('yaw',-88.*side),0.,scale,*points.mean(0)])
    # Add the ten iris samples in 3D before projection. No frontal eye
    # template is pasted over the profile.
    loop=np.array([[0.,0.,0.],[.42,0.,-.05],[0.,.419,-.051],[-.421,0.,-.05],[0.,-.416,-.045]])
    cloud=np.vstack([V,loop+V[[159,145]].mean(0)+[0.,0.,.245],loop+V[[386,374]].mean(0)+[0.,0.,.245]])
    def view(q,pts):
        P=pts@Rotation.from_euler('xyz',q[:3],degrees=True).as_matrix().T
        return np.column_stack([P[:,:2]*[q[3],-q[3]]+q[4:6],-P[:,2]*q[3]])
    def residual(q,target):
        delta=(view(q,base)[:,:2]-target)*np.asarray([1.,.864,.964,.553])[:,None]
        return np.r_[delta.ravel(),(q[:4]-prior[:4])*[.42,.38,.49,3.4]]
    estimated=[]
    for row in traced:
        q=least_squares(residual,prior,args=(row,),loss='soft_l1',f_scale=2.86,x_scale='jac',max_nfev=18).x
        estimated.append(q)
    projected=np.asarray([view(q,cloud) for q in estimated])
    disagreement=np.linalg.norm(traced-np.asarray([view(q,base)[:,:2] for q in estimated]),axis=2)
    if np.median(disagreement)>scale*1.26:
        raise ValueError('profile pins inconsistent with fitted shape')
    # Ease into the first surviving directly tracked sample when the
    # performer turns out of profile. Blending only runs inside the guide.
    fade=min(4,(i1-i0)//3)
    direct=supported>0
    for idx in range(i0,i1):
        sample=projected[idx-i0]
        blink=float(guide.get('blink',.02))
        gape=float(guide.get('jaw',.21))
        w=np.zeros(52)
        w[[9,10]]=blink;w[25]=gape
        w[15 if side<0 else 13]=w[14 if side<0 else 16]=.185
        for cut,step in ((i1,1),(i0-1,-1)):
            dist=abs(cut-idx)
            if dist>fade or not 0<=cut<len(samples) or not direct[cut]:continue
            t=1.-dist/(fade+1.)
            t=t*t*(3.-2.*t)
            sample=sample*(1.-t)+t*samples[cut]
            w=w*(1.-t)+t*expressions[cut]
        supported[idx]=0
        marker[idx]=1
        samples[idx]=sample
        expressions[idx]=w
    print('Guided profile',lo,hi-1,'median four-pin residual',round(float(np.median(disagreement)),2),'px',flush=True)
def bridge(gray,positions,w,usable):
    """Bidirectional KLT. Compute an interval once, not once per gap frame."""
    idx=np.flatnonzero(usable)
    if not len(idx):raise ValueError('no detected or guided frames')
    for left,right in zip(np.r_[-1,idx],np.r_[idx,len(positions)]):
        if right-left<=1:continue
        u,v=max(0,left),min(len(positions),right+1)
        before=path(gray,left,u,v,positions[left,:,:2]) if left>=0 else None
        after=path(gray,right,u,v,positions[right,:,:2]) if right<len(positions) else None
        for i in range(left+1,right):
            t=(i-left)/(right-left) if before is not None and after is not None else float(before is None)
            lo=left if before is not None else right
            hi=right if after is not None else left
            p=positions[lo]*(1.-t)+positions[hi]*t
            if before is None:p[:,:2]=after[i-u]
            elif after is None:p[:,:2]=before[i-u]
            else:p[:,:2]=before[i-u]*(1.-t)+after[i-u]*t
            positions[i]=p
            w[i]=w[lo]*(1.-t)+w[hi]*t

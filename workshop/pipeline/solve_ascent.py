"""Robust per-shot survey, optical verification and playback rails.

Coordinates use the common car origin, +Z up, metres. Active image is the
central 1920 x 692 of the 1920 x 804 measurement gate. Only arrays of numbers
are shipped for cameras. Forward/backward tracking discards occlusions.
"""
from pathlib import Path
import sys,os
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
import numpy as np,json
import cv2
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator,CubicSpline
from threadpoolctl import threadpool_limits
from solve_lift import match,camera,project,ROOT
from ascent_marks import EXTRA,KEYS
import plumb
from cutlist import Edit

def shape():
    landmark=json.loads((ROOT/'lift07.json').read_text(encoding='utf-8'))['landmarks']
    return landmark|EXTRA
def tie(points,landmark):
    xyz=np.stack([match(k,landmark) for k in points])
    return xyz,np.array(list(points.values()),'f8')
def normalise(v):return v/np.linalg.norm(v,axis=-1,keepdims=True).clip(1.e-9)
def solve(k,n,x,points,landmark,frame=None):
    xyz,pix=tie(points,landmark)
    x=np.array(x,dtype='f8')
    scale=np.array([4.2,4.,2.,.11*x[3],51.,76.,8.])
    if frame is not None and k in (8,12,28):
        estimate=plumb.estimate(plumb.segments(frame),x)
        if estimate is not None:
            x[1:3]=estimate[0]
            scale[1:3]=[.54,.48]
    if k==12:
        scale[:3]=[.74,.66,.238]
        scale[3:]=[x[3]*.029,24.,49.,4.]
    if k==14:
        scale[:3]=[2.5,6.,1.8]
        scale[3:]=[x[3]*.2,43.,121.,5.]
    if k==28:
        # The near-parallel guide lines in the steam at the start of
        # the launch otherwise make a several-metre crane dip and rebound.
        # Recover the vertical trend at the clear outer edges either side.
        if n<=29116:
            initial=KEYS[28][n][0]
            x[1]=np.interp(n,[29069,29079,29090,29104,29116],[-9.73,-9.16,-8.57,-6.81,-2.26])
            x[2]=initial[2]
        scale[:3]=[.491,.76,.192]
        scale[3:]=[x[3]*.046,29.,49.,4.]
        if n<=29116:scale[1:3]=[.168,.063]
    stdev=6.4
    def cost(q):
        delta=(project(q,xyz)-pix)
        return np.r_[(q-x)/scale,(delta/stdev).ravel()]
    y=least_squares(cost,x,loss='soft_l1',f_scale=1.85,x_scale='jac',max_nfev=84)
    return y.x
def inspect(n,q,points,landmark,full=0):
    xyz,pix=tie(points,landmark)
    delta=project(q,xyz)-pix
    err=np.linalg.norm(delta,axis=1)
    if full:
        print(n,q.round(2),'med %.2f p90 %.2f'%(np.median(err),np.percentile(err,90)))
        if full>1:print(' ',{k:x.round(1).tolist() for k,x,v in zip(points,delta,err) if v>9.})
    return err

def images(a,b,w=1280):
    try:
        from vault import Vault
        reader=Vault()
        try:
            out=np.empty((b-a,round(w*804/1920.),w),'u1')
            for i,n in enumerate(range(a,b)):
                data,_=reader.bytes(n)
                im=cv2.imdecode(np.frombuffer(data,'u1',count=_),cv2.IMREAD_GRAYSCALE)
                out[i]=cv2.resize(cv2.copyMakeBorder(im,56,56,0,0,cv2.BORDER_REPLICATE),(w,out.shape[1]),interpolation=cv2.INTER_AREA)
            return out
        finally:reader.close()
    except FileNotFoundError:
        from track_lift import gray
        return gray(a,b,w)
def trace(k,keys,survey,landmark,initial,a,b,frames):
    w=frames.shape[2]
    obs=[[] for n in range(a,b)]
    s=w/1920.
    for key,q in keys.items():
        xyz,pix=tie(survey[key][1],landmark)
        start=np.float32(pix*s)
        for step in (-1,1):
            p=start.copy()
            quality=np.ones(len(p))
            valid=np.ones(len(p),bool)
            for n in range(key,min(b,key+15) if step>0 else max(a-1,key-15),step):
                if abs(n-key)>0:
                    before=frames[n-step-a];now=frames[n-a]
                    drift=project(initial[n-a],xyz)-project(initial[n-step-a],xyz)
                    init=p+np.float32(drift*s)
                    settings=dict(winSize=(27,27),maxLevel=3,criteria=(3,20,.017),flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
                    curr,flag,err=cv2.calcOpticalFlowPyrLK(before,now,p,init,**settings)
                    prev,flag2,_=cv2.calcOpticalFlowPyrLK(now,before,curr,p.copy(),**settings)
                    fb=np.linalg.norm(prev-p,axis=1)
                    pred=np.linalg.norm((curr-p)/s-drift,axis=1)
                    valid&=(flag[:,0]>0)&(flag2[:,0]>0)&(fb<1.94)&(err[:,0]<34.)&(pred<38.)
                    valid&=(curr[:,0]>=6.)&(curr[:,0]<=w-6.)&(curr[:,1]>37.*s)&(curr[:,1]<764.*s)
                    quality*=np.exp(-.02*fb.clip(0.,100.)-.00006*err[:,0].clip(0.,100.)**2)
                    p=curr
                if key==n and step==-1:continue
                if valid.sum()<2:break
                priority=quality[valid]/(1.+.061*(key-n)**2)
                obs[n-a].append((xyz[valid],p[valid]/s,np.sqrt(priority)[:,None]))
    return obs

def interpolate(k,keys,survey,landmark,a,b,optical,frames):
    ns=np.arange(a,b)
    nodes=sorted(keys)
    assert nodes[0]==a and nodes[-1]==b-1
    v=np.array([keys[t] for t in nodes])
    v[:,3]=np.log(v[:,3])
    base=PchipInterpolator(nodes,v)(ns)
    base[:,3]=np.exp(base[:,3])
    if not optical:return base,[0]*len(base)
    obs=trace(k,keys,survey,landmark,base,a,b,frames)
    def refine(i,x):
        if not obs[i]:return x
        std=np.array([1.54,1.96,1.,.032*x[3],9.,13.,3.1])
        if k==28:std[:3]=[.17,.51,.126]
        if k==12:std[:3]=[.27,.742,.14]
        if k==8:std[:3]=[.813,.573,.315]
        def fun(y):
            return np.r_[(y-x)/std,*[((project(y,X)-p)*w/5.1).ravel() for X,p,w in obs[i]]]
        return least_squares(fun,x,loss='soft_l1',f_scale=1.7,x_scale='jac',max_nfev=12).x
    adj=np.array([refine(i,x) for i,x in enumerate(base)])-base
    return base+gaussian_filter1d(adj,.92,axis=0,mode='nearest'),[sum(len(p) for x,p,q in data) for data in obs]

def bake(k,optical=True,verbose=0,write=True):
    cue=Edit('outside').by_shot[k]
    a,b=cue.start,cue.end
    data=KEYS[k]
    lm=shape()
    if k==28:
        # The near lamp bracket, roof intake and thermal grille on the
        # launch series are not the same size as the 07 series.
        lm.update(slat=[7.83,-11.16,5.263],code=[6.891,-13.62,2.719],
                  cap=[13.83,-10.085,7.51],nose=[0.,-12.858,4.194])
    frames=images(a,b,1920 if k==15 else 1280) if k!=14 and (optical or k in (8,12,15,28)) else None
    poses={n:solve(k,n,x,obs,lm,frames[n-a] if frames is not None else None) for n,(x,obs) in data.items()}
    if k==14:
        from flyby import rail
        cam=rail(data,lm,a,b)
        count=[0]*(b-a)
    elif k==15:
        from pier_survey import rail
        cam=rail(data,lm,frames,verbose>1)
        count=[0]*(b-a)
    else:cam,count=interpolate(k,poses,data,lm,a,b,optical,frames)
    assert np.isfinite(cam).all() and (cam[:,3]>0).all() and (cam[:,6]>0).all()
    errors={n:inspect(n,cam[n-a],obs,lm,verbose).tolist() for n,(x,obs) in data.items()}
    dist=np.concatenate(list(errors.values()))
    print(k,'ties',len(dist),'median/90th %.2f / %.2f px'%(np.median(dist),np.percentile(dist,90)),'optical',sum(count),flush=True)
    if write:
        report={'gate':[1920,804],'fps':24,'relative_to':'lift centre','interval':[a,b],
                'parameters':['azimuth_deg','pitch_deg','roll_deg','distance_m','object_cx','object_cy','focal_per_1000px'],
                'frames':{i:cam[i-a].round(7).tolist() for i in range(a,b)},'tracks_by_frame':count,
                'survey_error_px':errors}
        (ROOT/('cam%d.json'%k)).write_text(json.dumps(report,indent=1)+'\n',encoding='utf-8')
    return cam

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('shots',type=int,nargs='*')
    ap.add_argument('--draft',action='store_true')
    ap.add_argument('-v','--verbose',action='count',default=0)
    args=ap.parse_args()
    cv2.setNumThreads(3)
    with threadpool_limits(limits=1):
        for k in args.shots or KEYS:bake(k,not args.draft,args.verbose)

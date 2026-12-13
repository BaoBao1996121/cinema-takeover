"""Cross-check sparse 3D surveys using forward/backward optical tracks, then solve intervening poses."""
from __future__ import annotations
import os,json,sys,subprocess as sp
import numpy as np,cv2
from proof import CACHE,ff,movie,BASE
from solve_lift import marks,match,project,camera,ROOT
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d

def gray(first,end,w=1280):
    cache=CACHE/f'gray-{w}-{first}-{end}.npy'
    if cache.exists():return np.load(cache,mmap_mode='r')
    skip=first%24
    h=round(w*1608/3840)
    args=[ff.get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-ss',str(first//24),'-i',str(movie()),'-an','-sn','-vf',f'scale={w}:{h}:flags=lanczos','-fps_mode','passthrough','-frames:v',str(end-first+skip),'-pix_fmt','gray','-f','rawvideo','-']
    x=sp.run(args,stdout=sp.PIPE,creationflags=0x08000000,check=True).stdout
    a=np.frombuffer(x,dtype='u1').reshape(-1,h,w)[skip:]
    assert len(a)==end-first
    np.save(cache,a)
    return a

def fit_tracks(key,measure,landmarks,first,end):
    cv2.setNumThreads(3)
    frames=gray(first,end)
    s=frames.shape[2]/1920.
    ns=np.arange(first,end)
    keys=np.array(sorted(key))
    initial=PchipInterpolator(keys,np.stack([key[n] for n in keys]))(ns)
    obs=[[] for i in ns]
    for k in keys:
        names=tuple(measure[k])
        xyz=np.stack([match(v,landmarks) for v in names])
        anchor=np.array(list(measure[k].values()),np.float32)*s
        for step in (1,-1):
            p=anchor.copy()
            valid=np.ones(len(p),bool)
            for n in range(k,min(end,k+17) if step>0 else max(first-1,k-17),step):
                if n!=k:
                    a,b=frames[n-step-first],frames[n-first]
                    settings=dict(winSize=(25,25),maxLevel=3,criteria=(3,20,.02))
                    curr,flag,err=cv2.calcOpticalFlowPyrLK(a,b,p,None,**settings)
                    prev,flag2,_=cv2.calcOpticalFlowPyrLK(b,a,curr,None,**settings)
                    valid&=(flag[:,0]>0)&(flag2[:,0]>0)&(np.linalg.norm(prev-p,axis=1)<1.65)&(err[:,0]<29.)
                    p=curr
                if n==k and step==-1:continue
                if valid.sum()<3:break
                obs[n-first].append((xyz[valid],p[valid]/s,1./(1+.027*(k-n)**2)))
    out=[]
    for i,(current,x) in enumerate(zip(obs,initial)):
        def fun(y):
            reg=(y-x)/np.array([1.95,1.8,1.7,x[3]*.04,5.,5.,2.5])
            return np.r_[reg,*[((project(y,a)-b)*w**.5/4.7).ravel() for a,b,w in current]]
        opt=least_squares(fun,x,x_scale='jac',loss='soft_l1',f_scale=1.25,max_nfev=15)
        out.append(opt.x)
    # Keep the trajectory continuous, including roll drift, without flattening the dolly ramps.
    poses=initial+gaussian_filter1d(np.array(out)-initial,1.20,axis=0,mode='nearest')
    return {n:c for n,c in zip(ns.tolist(),poses.tolist())}

def load_survey():
    src=json.loads((ROOT/'lift07.json').read_text(encoding='utf8'))
    return {int(n):v for n,v in src['key_poses'].items()},src['landmarks']
def main():
    key,landmarks=load_survey()
    track=fit_tracks(key,marks,landmarks,28045,28127)
    e={}
    for n,c in track.items():
        if n not in marks:continue
        p=np.stack([match(k,landmarks) for k in marks[n]])
        dist=np.linalg.norm(project(c,p)-np.array(list(marks[n].values())),axis=1)
        e[n]=dist.tolist()
        print(n,'mean %.2f p90 %.2f max %.2f'%(dist.mean(),np.quantile(dist,.9),dist.max()))
    tot=np.concatenate(list(e.values()))
    print('all',len(tot),'mean',tot.mean(),'med',np.median(tot),'p90',np.quantile(tot,.9))
    print(np.round(np.stack(list(track.values()))[::8],2))
    print('2nd derivative max',np.abs(np.diff(list(track.values()),n=2,axis=0)).max(axis=0))
    data={'gate':[1920,804],'fps':24,'relative_to':'lift centre','interval':[28045,28127],'parameters':['azimuth_deg','pitch_deg','roll_deg','distance_m','object_cx','object_cy','focal_per_1000px'],'frames':track,'survey_error_px':e}
    (ROOT/'cam10.json').write_text(json.dumps(data,indent=1),'utf8')
if __name__=='__main__':main()

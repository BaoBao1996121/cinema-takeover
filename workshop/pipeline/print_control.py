"""Exterior printer lights. No geometry, image grid, crop or texture is stored.
Learn from alternating frames. Measure every other frame on the actual GPU
with the resulting lights enabled. Split indices are local to a cut.
"""
from pathlib import Path
import sys,os,json,time
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cutlist import Edit
from skyride import Expanse
from vault import Vault

KNOTS=np.arange(1,5)*.2
RANKS=np.linspace(2.,98.,33)
LUMA=np.float32([.251,.657,.092])

def measure(picture):
    # Exclude the two embedded subtitle lines from the exposure estimate.
    rgb=cv2.resize(picture,(384,138),interpolation=cv2.INTER_AREA)[:111].astype('f')/255.
    y=rgb@LUMA
    average=rgb.mean(axis=(0,1),dtype='f8')
    return np.r_[average, np.percentile(y,RANKS)]
def basis(x):
    return np.maximum(.0,1.-np.abs(x[...,None]-KNOTS)*5.)
def negative(ref,work):
    count=len(ref)
    lut=[]
    chroma=[]
    for a,b in zip(ref,work):
        delta=a[:3]-b[:3]
        chroma.append((delta-delta@LUMA).clip(-.038,.038))
        design=basis(b[3:])
        # Regularise unconstrained shadows and highlights. Punish kinks,
        # especially in the dark underside of the elevator car.
        D=np.diff(np.eye(4),n=2,axis=0)
        weights=np.linalg.solve(design.T@design+.631*np.eye(4)+1.34*D.T@D,
                                design.T@(a[3:]-b[3:]).clip(-.105,.105))
        lut.append(weights.clip(-.065,.065))
    result=np.c_[lut,chroma]
    smooth=gaussian_filter1d(result,1.08,axis=0,mode='nearest')
    # Reconstruct odd samples in parameter space. Never exchange pixels
    # with other moments or reuse data across shot boundaries.
    track=np.empty((count*2,7),dtype='f')
    track[::2]=smooth*.874
    track[1::2]=.5*(track[::2]+np.r_[track[2::2],track[-2:-1]])
    assert np.isfinite(track).all()
    assert np.diff(track[:,:4],axis=1).min()>-.14
    return track
def delta(target,frame):
    return np.abs(target-frame).reshape(-1)
def metric(A,B):
    a=delta(A[:,:3],B[:,:3])*255.
    b=delta(A[:,3:],B[:,3:])*255.
    return {'rgb_mean':round(float(a.mean()),3),'tone_curve':round(float(b.mean()),3),
            'tone_p90':round(float(np.percentile(b,90)),3)}

def build():
    start=time.perf_counter()
    w=1280;h=round(w*692/1920)
    edit=Edit('outside')
    view=Expanse(w,h,calibrated=False)
    vault=Vault()
    specs=dict(resolution=[w,h],samples=2,shutter=.46,fit='even index within each shot',
               validation='odd index within each shot, second GPU render',
               units='0-255 RGB mean and average absolute error across 33 luma percentiles, rows 0:111 of 138',
               warning='Measures photometry only, not identity, texture fidelity, or geometric correspondence.',
               shots={},frames=0,withheld=0)
    vectors={};holdout=[]
    try:
        for c in edit.rails:
            k=c.shot;ref=[];base=[]
            for n in range(c.start,c.end):
                ref.append(measure(vault.get(n)[0][:,:,::-1]))
                base.append(measure(view.render(view.at(k,n),2,True,.46)))
            a,b=np.array(ref),np.array(base)
            track=negative(a[::2],b[::2])[:c.length]
            vectors[str(k)]=track
            view.r.prints[k]=track
            test=[]
            for n in range(c.start+1,c.end,2):
                test.append(measure(view.render(view.at(k,n),2,True,.46)))
            r,s,t=a[1::2],b[1::2],np.array(test)
            before=metric(r,s);after=metric(r,t)
            holdout.append((r,s,t))
            specs['frames']+=c.length;specs['withheld']+=len(t)
            specs['shots'][str(k)]=dict(before=before,after=after,withheld=len(t),
                       peak_step=round(float(abs(np.diff(track,axis=0)).max()*255),3))
            print(k,c.length,len(t),before,'->',after,round(time.perf_counter()-start,2),flush=True)
    finally:vault.close()
    r,s,t=[np.concatenate(p) for p in zip(*holdout)]
    specs['before']=metric(r,s)
    specs['after']=metric(r,t)
    print('all',specs['before'],'->',specs['after'],flush=True)
    if specs['after']['tone_curve']>specs['before']['tone_curve'] or specs['after']['rgb_mean']>specs['before']['rgb_mean']:
        raise RuntimeError('Exposure fit deteriorated on withheld samples')
    np.savez_compressed(ROOT/'asset'/'weather'/'printer.npz',**vectors)
    (ROOT/'evidence'/'printer.json').write_text(json.dumps(specs,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    cv2.setNumThreads(2)
    build()

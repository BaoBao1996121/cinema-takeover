"""Track small held props in a single exposure-independent rig.

Only the global height of a bound bunch is fitted. The user can walk around
the same geometry. The red upper contour is observable even when subtitles,
the pointing hand and the bottom of the gate hide the grip and wrapping.
"""
from pathlib import Path
import sys,json
import cv2,numpy as np
from scipy.linalg import solve
from proof import BASE
sys.path.insert(0,str(BASE))
from blocking import StageMarks
from cutlist import Edit
from vault import Vault
from seat_contact import heightmap

# Bounds exclude adjacent orange trim and a second rider's vest.
WINDOWS={39:(705,212,1054,396),42:(578,438,1411,692),
         43:(537,381,1040,692),44:(232,310,697,628),
         45:(493,393,1024,692),46:(253,337,712,620)}

def detect(bgr,k):
    x,t,right,bottom=WINDOWS[k]
    b,g,r=cv2.split(bgr[t:bottom,x:right].astype('f'))
    red=(r>32.)&(r>1.61*np.maximum(b,g)+6.)&(r-b>22.)&(r-g>19.)
    filled=cv2.morphologyEx(red.astype('u1'),cv2.MORPH_CLOSE,np.ones((9,9),'u1'))
    n,ids,stats,_=cv2.connectedComponentsWithStats(filled)
    if n<=1:return None
    j=1+np.argmax(stats[1:,4])
    a=stats[j,4];w=stats[j,2]
    if a<1200 or w<63:return None
    y=np.where(ids==j)[0]+t
    return float(np.percentile(y,1)),float(min(1.,a/12300.)*min(1.,w/205.))

def project(st,v,w,m):
    q=st.marks[1]['root']
    p=v.copy()
    p[:,1]+=w*m
    a=(p@q[:3,:3].T+(q[:3,3]-st.pivot))@st.axes[1:3].T
    c=st.camera
    y=c[6]-a[:,0]*c[4]/(1.-a[:,1]/c[3])
    return float(np.percentile(y,1))

def solve_run(series):
    # Robust quadratic smoothing in the wrist channel. The first and second
    # derivative priors span cuts. No inference through a gap in source time.
    target,weight,prior=np.asarray([[r['target'],r['confidence'],r['prior']] for r in series]).T
    fixed=np.diag(weight)*0.
    for order,regularity in ((1,2.),(2,42.)):
        d=np.diff(np.eye(len(prior)),n=order,axis=0)
        fixed+=regularity*(d.T@d)
    out=prior.copy()
    for _ in range(3):
        cred=weight/np.maximum(1.,abs(out-target)/2.48)
        Q=fixed+np.diag(cred+.095)
        out=solve(Q,cred*target+.095*prior,assume_a='pos')
        out=out.clip(-11.24,1.07)
    return out

def track():
    cv2.setNumThreads(2)
    path=BASE/'asset'/'crew01'
    with np.load(path/'roses.npz') as mesh:verts=mesh['vertices']
    petals=verts[verts[:,9]==39,:3][::9].astype('d')
    t=((petals[:,1]+35.)/20.).clip(0,1)
    weight=.676+.324*t*t*(3.-2.*t)
    st=StageMarks(guides=False,continuous=False)
    e=Edit('inside');rows=[]
    src=Vault()
    try:
        for j in range(e.length):
            cue,n=e.sample(j);n=int(n);k=cue.shot
            st.frame(k,n)
            prior=float(st.marks[1]['motion'][1])
            y0=project(st,petals,weight,0.)
            slope=(project(st,petals,weight,-8.)-y0)/8.
            finding=detect(src.decode(n)[0],k)
            held=(j%7==4)
            y,cred=finding or (None,0.)
            target=prior if y is None else (y0-y)/slope
            if abs(prior-target)>11.:cred=0.
            if k==39:cred*=.53
            rows.append(dict(source=n,shot=k,prior=prior,top=y,origin=y0,slope=slope,
                             target=target,holdout=held,confidence=0. if held else cred))
    finally:src.close()
    clock=np.array([r['source'] for r in rows])
    ends=[0,*list(1+np.where(np.diff(clock)>1)[0]),len(clock)]
    height=np.concatenate([solve_run(rows[i:j]) for i,j in zip(ends,ends[1:])])
    # The lowest point of the compression stroke is worst for the tail.
    v=verts[:,:3].copy()
    t=((v[:,1]+35.)/20.).clip(0,1)
    v[:,1]+=height.min()*(.676+.324*t*t*(3.-2.*t))
    clearance=float(heightmap(path/'trousers.npz')(v).min())
    if clearance<-.2:raise ValueError(f'Prop near trousers {clearance:.2f} cm')
    before=[];after=[]
    for row,h in zip(rows,height):
        row['fitted']=round(float(h),5)
        if row['top'] is None:continue
        for key,lst in [('prior',before),('fitted',after)]:
            delta=row['origin']-row['slope']*row[key]-row['top']
            if row['holdout']:lst.append(abs(delta))
    stats=dict(gate=[1920,692],measured='MAE of upper red contour approximation in pixels on holdout frames. Not a likeness score.',
               frames=len(height),visible=sum(r['top'] is not None for r in rows),held=len(before),
               before_px=round(float(np.mean(before)),3),after_px=round(float(np.mean(after)),3),
               lowest_trousers_gap_cm=round(clearance,4),max_stroke_per_frame_cm=round(float(max(np.abs(np.diff(height))[np.diff(clock)==1])),4))
    if len(after)<36 or stats['after_px']>stats['before_px']:raise ValueError(stats)
    print(stats)
    np.savez_compressed(BASE/'asset'/'cabin'/'flowers.npz',clock=clock,height=np.float32(height))
    (BASE/'evidence'/'prop_motion.json').write_text(json.dumps(dict(stats=stats,frames=rows),indent=2)+'\n','utf8')

if __name__=='__main__':track()

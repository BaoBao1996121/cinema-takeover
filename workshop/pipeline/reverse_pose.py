"""Use a tracked rigid prop as a guide when a face turns out of view.

The light faceplate belongs to an earpiece. Its centroid and long axis give
three constraints even in a near-rear view. A few silhouette spans, in
pixels relative to the faceplate, disambiguate yaw. No face pixels or
expression observations are created by this pass.
"""
from pathlib import Path
import sys,json
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from blocking import StageMarks,rot,chain,matrix
from vault import Vault
from cutlist import Edit

# Shot-specific warm starts. These are coarse *search centres*, not
# replacement values for the observations, in a 1920x692 active gate.
LOCATORS={
44:[[30079,1389,242],[30108,1397,240],[30124,1411,233],[30130,1451,209],
    [30135,1498,190],[30141,1526,179]],
46:[[30167,1536,224],[30193,1536,224],[30197,1543,223],[30201,1663,218],
    [30204,1671,216],[30209,1646,219]]}
# Relative horizontal extent near the brow, nose and chin, and lowest
# vertical reach. Soft silhouette constraints (roughly one cm tolerance).
CONTOUR={
44:[[30079,-74,-74,-69,226],[30121,-77,-74,-72,225],
    [30130,-72,-83,-75,203],[30138,-63,-88,-88,205],[30141,-71,-103,-94,206]],
46:[[30167,-81,-116,-107,209],[30191,-83,-116,-108,211],
    [30197,-96,-120,-108,208],[30201,-232,-270,-246,215],
    [30204,-267,-291,-286,218],[30209,-276,-286,-279,218]]}
HINGE=np.array([0.,-6.98,-4.132])
def sample(keys,n):
    a=np.asarray(keys)
    return np.array([np.interp(n,a[:,0],a[:,j]) for j in range(1,a.shape[1])])
def device(frame,seed,radius=73):
    a,b=np.rint(seed).astype(int)
    sub=frame[b-radius:b+radius,a-radius:a+radius].astype(float)
    y,x=np.mgrid[-radius:radius,-radius:radius]
    B,G,R=sub.transpose(2,0,1)
    bg=np.minimum(B,G)
    mask=(bg>65)&(bg<183)&(G-R>2.)&(bg+.023*G>R)&(abs(B-G)<25)
    z=np.exp(-.5*((x/30)**2+(y/42)**2))
    count,labels,stats,_=cv2.connectedComponentsWithStats(mask.astype('u1'))
    best=-1.;res=None
    for j in range(1,count):
        if not 650<=stats[j,-1]<=3210:continue
        valid=labels==j
        score=z[valid].sum()/(1.+.001*abs(stats[j,-1]-2025))
        if score<best:continue
        pts=np.column_stack([x[valid]+a,y[valid]+b])
        c,angle,s=fit_axis(pts)
        if not 13.9<s[0]<30. or not 2.<s[0]/s[1]<5.2:continue
        res=np.r_[c,angle]
        best=score
    return res
def fit_axis(p):
    c=np.mean(p,axis=0)
    _,s,d=np.linalg.svd(p-c,full_matrices=False)
    v=d[0]*np.sign(-d[0,1])
    return c,np.degrees(np.arctan2(-v[0],-v[1])),s/np.sqrt(len(p))
def world(m,v):
    R=rot(v[:3])@m[:3,:3]
    shift=(m[:3,:3]-R)@HINGE+m[:3,3]+v[3:]
    return matrix(R,shift)
class PropGuide:
    def __init__(self,actor):
        self.actor=actor
        h=ROOT/'asset'/('crew%02d'%actor)/'head.npz'
        with np.load(h) as a:p=a['vertices'].astype(float)
        self.plate=p[(p[:,9]==22)&(p[:,6]>.42)&(p[:,7]>.44),:3]
        # Decimated cloud sufficient for smooth support functions.
        self.head=p[np.isin(p[:,9],[20,23,25]),:3][::7]
        assert len(self.plate)>30
    def setup(self,f):
        q=f.marks[self.actor]
        self.m=q['head']
        self.t=f.axes@q['root'][:3,:3]
        self.base=f.axes@(q['root'][:3,3]-f.pivot)
        self.d=f.camera[5:]
        self.scale=f.camera[4]*np.array([1.,-1.])
        self.dist=f.camera[3]
    def project(self,v):
        m=world(self.m,v)
        R=self.t@m[:3,:3]
        bias=self.t@m[:3,3]+self.base
        def project(p):
            u=p@R.T+bias
            return self.d+u[:,:2]*self.scale/(1.-u[:,2:3]/self.dist)
        c,ang,_=fit_axis(project(self.plate))
        screen=project(self.head)-c
        def front(y):
            return np.min(screen[:,0]+.0027*(screen[:,1]-y)**2)
        return np.r_[c,ang,front(-68.),front(24.),front(121.),screen[:,1].max()]
    def solve(self,target,prev):
        def fun(v):
            err=self.project(v)-target
            return np.r_[err/[4.,4.,1.9,17.,13.,19.,24.],
                         v/[7.,12.,7.,3.1,2.3,5.4],
                         (v-prev)/[3.1,5.4,3.1,2.3,1.61,3.39]]
        return least_squares(fun,prev,max_nfev=15,
            bounds=([-18,-27,-19,-7.5,-5.6,-8.5],[17,27,19,7.5,5.6,11.9])).x
def run():
    flow=StageMarks(guides=False)
    vault=Vault()
    guide=PropGuide(2)
    edit=Edit('inside')
    book=dict(actor=2,unit='relative rotation degrees, translation cm',shots={})
    for k in LOCATORS:
        rail=edit.by_shot[k]
        ns=np.arange(rail.start,rail.end)
        obs=[]
        for n in ns:
            value=device(vault.decode(int(n))[0],sample(LOCATORS[k],n))
            obs.append(value if value is not None else np.full(3,np.nan))
        obs=np.array(obs)
        ok=np.isfinite(obs).all(1)
        if ok.mean()<.9:raise ValueError('Insufficient accessory coverage, shot '+str(k))
        for v in obs.T:v[~ok]=np.interp(ns[~ok],ns[ok],v[ok])
        obs=gaussian_filter1d(obs,.59,axis=0,mode='nearest')
        # A forward and backward pass avoid lag when the actor turns.
        runs=[]
        for order in [range(len(ns)),range(len(ns)-1,-1,-1)]:
            prev=None;result=np.zeros((len(ns),6))
            for j in order:
                n=int(ns[j]);flow.frame(k,n);guide.setup(flow)
                target=np.r_[obs[j],sample(CONTOUR[k],n)]
                if prev is None:prev=guide.solve(target,np.zeros(6))
                result[j]=prev=guide.solve(target,prev)
            runs.append(result)
        fitted=gaussian_filter1d(np.mean(runs,axis=0),.74,axis=0,mode='nearest')
        before=[];after=[];steps=[];necks=[];rows=[]
        last=None
        for n,q,seen,v in zip(ns,obs,ok,fitted):
            flow.frame(k,int(n));guide.setup(flow)
            start=guide.project(np.zeros(6))[:3]
            end=guide.project(v)[:3]
            before.append(np.linalg.norm(start[:2]-q[:2]))
            after.append(np.linalg.norm(end[:2]-q[:2]))
            m=world(guide.m,v)
            if last is not None:
                R=m[:3,:3]@last[:3,:3].T
                steps.append(np.degrees(np.arccos(np.clip((np.trace(R)-1.)*.5,-1.,1.))))
            last=m
            necks.append(np.linalg.norm(chain(m,HINGE)-HINGE))
            rows.append(dict(n=int(n),observed=bool(seen),target=q.round(2).tolist(),
                             estimate=end.round(2).tolist(),delta=v.round(5).tolist()))
        stats=dict(detected=int(ok.sum()),frames=len(ns),median_px_before=round(float(np.median(before)),2),
                   median_px=round(float(np.median(after)),2),p95_px=round(float(np.percentile(after,95)),2),
                   max_step_deg=round(float(max(steps)),2),max_travel_cm=round(float(max(necks)),2))
        print(k,stats)
        if stats['max_step_deg']>18.2 or stats['p95_px']>21.:raise RuntimeError('Inspect guide arc')
        book['shots'][k]=dict(metrics=stats,frames=rows)
    vault.close()
    (ROOT/'evidence'/'receiver.json').write_text(json.dumps(book,indent=1)+'\n',encoding='utf8')
if __name__=='__main__':run()

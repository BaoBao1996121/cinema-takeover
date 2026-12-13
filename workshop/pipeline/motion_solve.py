"""Fit head animation separately from the frozen neutral face.

Rig space: centimetres, +Y up, nose toward +Z. Each clip carries the same
chair and a measured non-moving camera frame; optical flow on the headrest
adds camera drift independent of the performer's movement. Observations and
scores are saved separately from the geometry hold-out test.
"""
import math,sys,json,os,time
from pathlib import Path
import numpy as np,cv2
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from facial import mat,project,pose,ART,STUDIO
from headform import V,T,ASSETS,unit,smooth,clamp
from seat_survey import basis,projected
from proof import BASE
from vault import Vault
RUN=STUDIO/'acting'
from cast_profile import ACTOR,TRACKS,CASES,evidence
SETS=TRACKS
def base_camera(k):
    frame=TRACKS[k]
    if 'fixed' in frame:return np.asarray(frame['fixed'],dtype=float)
    block=json.loads(evidence('camera').read_text())
    if 'angles' in frame:return np.array(block[str(frame['anchor'])]['camera'])
    view,x,y,s=frame['seat']
    c=np.array(block[str(view)]['camera'])
    c[4]*=s;c[5:]+=[x,y]
    return c
def continuous_drift(v,a,b,mask,gray):
    # Estimate only the motion of the unmasked scenery. Small successive
    # steps survive a fast pan that moves a feature outside a single-frame
    # search window. Give equal weight to separated screen cells.
    trend=np.zeros((b-a,2))
    last=gray(v.decode(a)[0])
    for i,n in enumerate(range(a+1,b),1):
        frame=gray(v.decode(n)[0])
        old=cv2.goodFeaturesToTrack(last,272,.003,12.,mask=mask,blockSize=5)
        trend[i]=trend[i-1]
        if old is not None and len(old)>=6:
            new,live,diff=cv2.calcOpticalFlowPyrLK(last,frame,old,None,winSize=(25,25),maxLevel=3)
            back,usable,_=cv2.calcOpticalFlowPyrLK(frame,last,new,None,winSize=(25,25),maxLevel=3)
            moves=(new-old)[:,0]
            trusted=(live[:,0]>0)&(usable[:,0]>0)&(diff[:,0]<42)&(np.linalg.norm((back-old)[:,0],axis=1)<1.12)
            trusted&=np.linalg.norm(moves,axis=1)<62
            tiles=(old[:,0]//[108.,83.]).astype(int)@[1,20]
            if trusted.sum()>=6:
                medians=np.stack([np.median(moves[(tiles==t)&trusted],axis=0) for t in np.unique(tiles[trusted])])
                median=np.median(medians,axis=0)
                ok=np.linalg.norm(medians-median,axis=1)<max(1.87,.174*np.linalg.norm(median))
                if ok.sum()>=3:trend[i]+=np.median(medians[ok],axis=0)
        last=frame
    return gaussian_filter1d(trend,.612,axis=0,mode='nearest')
def drift(k,v,a,b):
    """Estimate residual framing on the fixed piece of scenery around the rider."""
    pic=v.decode(a)[0]
    h,w=pic.shape[:2]
    gray=lambda bgr:cv2.LUT(cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY),np.uint8(255*(np.arange(256)/255.)**.551))
    g0=gray(pic)
    m=np.zeros_like(g0)
    if ACTOR!='crew01':
        # Stable image features around the seat; exclude the moving face,
        # other passengers and the film's subtitle strip.
        x,y,size=CASES[a]
        x*=4;y*=4
        pad=int(1.19*size)
        outer=int(3.73*size)
        zones=[(max(0,x-outer),max(0,y-outer),min(w,x+outer),max(0,y-pad)),
               (max(0,x-outer),max(0,y-outer),max(0,x-pad),min(h-108,y+outer)),
               (min(w,x+pad),max(0,y-outer),min(w,x+outer),min(h-108,y+outer)),
               (max(0,x-outer),min(h-108,y+pad),min(w,x+outer),min(h-108,y+outer))]
    elif k==37:
        zones=[(748,342,978,529),(856,265,1036,412),(962,356,1118,481),(999,567,1150,599)]
    elif k in (39,50):
        zones=[(616,203,772,363),(998,232,1102,407),(633,404,682,632),(1036,400,1241,626),(610,57,788,171)]
    elif k==42:
        zones=[(177,364,437,657),(395,34,631,233),(1038,342,1177,405),(1144,416,1205,622),(313,167,417,346)]
    else:
        off=-43 if k==44 else 0
        zones=[(967,132+off,1191,278+off),(1067,219+off,1261,440+off),(900,391+off,1174,445+off),(1152,440+off,1316,575+off)]
    for x,y,X,Y in zones:m[y:Y,x:X]=255
    p0=cv2.goodFeaturesToTrack(g0,115,.003,9.,mask=m,blockSize=5)
    if p0 is None or len(p0)<8:return np.zeros((b-a,2))
    trend=np.zeros((b-a,2))
    for i,n in enumerate(range(a+1,b),1):
        frame=gray(v.get(n)[0])
        p1,ok,cost=cv2.calcOpticalFlowPyrLK(g0,frame,p0,None,winSize=(23,23),maxLevel=3)
        vec=(p1-p0)[:,0,:]
        good=(ok[:,0]>0)&(cost[:,0]<37.5)&(np.linalg.norm(vec,axis=1)<35.)
        if good.sum()>5:
            med=np.median(vec[good],axis=0)
            good&=np.linalg.norm(vec-med,axis=1)<2.66
            trend[i]=np.median(vec[good],axis=0) if good.any() else med
        else:trend[i]=trend[i-1]
    long_move=(np.max(np.linalg.norm(trend,axis=1))>24. or (len(trend)>1 and np.max(np.linalg.norm(np.diff(trend,axis=0),axis=1))>9.))
    if TRACKS[k].get('pan',long_move):
        candidate=continuous_drift(v,a,b,m,gray)
        if np.max(np.ptp(candidate,axis=0))>27. or TRACKS[k].get('pan'):
            print('Reframing on static cabin',k,np.ptp(candidate,axis=0).round(1),flush=True)
            return candidate
    return gaussian_filter1d(trend,.74,axis=0)
def track_camera(k,a,b,v):
    target=RUN/f'drift{k:03d}.npy'
    if target.is_file() and '--follow' not in sys.argv:rel=np.load(target)
    else:rel=drift(k,v,a,b);np.save(target,rel)
    cameras=np.repeat(base_camera(k)[None,:],b-a,axis=0)
    if 'angles' in TRACKS[k]:
        rel=rel-rel[TRACKS[k]['anchor']-a]
    cameras[:,5:]+=rel
    return cameras

# Rigid features at nose bridge, temples, cheekbones, upper forehead; the
# eyelid and lip interiors do not steer the rigid head rotation.
PINS=np.array([4,5,6,8,9,51,281,33,263,133,362,168,195,197,101,330,116,345,50,280,127,356,123,352,205,425,117,346,151,2,1,235,455,
    47,277,113,342,143,372,36,266,31,228,448,261,132,361,58,288,234,454,93,323,70,300,109,338,67,297,103,332,21,251,162,389,46,276])
NBASE=np.array([0.,-6.98,-4.132])
def rigid(c,uv,init=None):
    ori=basis(c)
    if init is None:
        est=pose(V[PINS],uv[PINS])
        R=ori.T@mat(est)
        t0=NBASE-R@NBASE
        initial=np.r_[Rotation.from_matrix(R).as_rotvec(),t0]
    else:initial=init
    p=V[PINS]
    goal=uv[PINS]
    def err(q):
        R=Rotation.from_rotvec(q[:3]).as_matrix()
        pts=p@R.T+q[3:]
        w=pts@ori.T
        proj=w[:,:2]*[1.,-1.]/(1.-w[:,2:3]*c[3])
        loss=proj-(goal-c[5:])/c[4]
        neck=(R@NBASE+q[3:]-NBASE)*np.array([.094,.141,.163])
        return np.r_[loss.ravel(),np.tile(neck,17)]
    q=least_squares(err,initial,x_scale='jac',loss='soft_l1',f_scale=.24,max_nfev=29).x
    return q
def smile_shape(pts,weights,obs):
    v=pts[:468,:2]
    def height(i,j):return np.linalg.norm(v[i]-v[j])/obs[3]
    def avg(i,j):return (weights[i]+weights[j])*.5
    def eye(j):
        i,t,b=(468,159,145) if j==0 else (473,386,374)
        d=height(t,b)
        blink=weights[10-j]
        # The opening height still detects partial squints when the classifier
        # assigns a low score to a slow blink.
        val=clamp(.41*smooth(1.054,.118,d)+.59*smooth(.067,.606,blink))
        if d<.208:val=max(.95,val)
        return val
    yaw=mat(obs)[2,0]
    see_right=smooth(-.725,.725,yaw)
    l,r=eye(0),eye(1)
    K=smooth(.226,.76,abs(yaw))
    mid=r*see_right+l*(1.-see_right)
    # Far eye relief depends mostly on the visible eye in strong profile.
    q=clamp(.23+.77*K)
    blinks=[l*(1.-q)+q*mid,r*(1.-q)+q*mid]
    gazeX=(avg(14,15)-avg(13,16))*.722
    gazeY=(avg(17,18)-avg(11,12))*.682
    # Blend the two detected iris positions with the expression engine.
    toward=mat(obs)
    gaze=[]
    for j,i in enumerate([468,473]):
        e=np.array([(-3.047,2.82,4.183),(3.164,2.913,4.114)][j])
        J=np.stack([(1.,0.,.251 if j==0 else -.285),(0.,1.,.02)])
        coords=project(obs,np.vstack([e,e+J]))
        D=(coords[1:]-coords[0]).T
        pred=np.linalg.solve(D.T@D+np.eye(2)*.017*obs[3]**2,D.T@(pts[i,:2]-coords[0]))
        gaze.append(pred)
    g0,g1=gaze
    U=g0*(1.-see_right)+g1*see_right
    conf=(1.-mid)*(1.-.72*smooth(.43,.857,abs(yaw)))
    G=np.array([gazeX,gazeY])*.87+conf*np.clip(U-[gazeX,gazeY],[-.52,-.33],[.52,.33])*.411
    G=np.clip(G,[-.749,-.481],[.735,.393])
    gape=np.median([height(13,14),height(82,87),height(312,317)])
    gap=max(0.,.42*gape+.58*height(13,14)-.074)
    jaw=max(0.,weights[25]*2.57-.012)
    mouth=clamp((.88*gap+.12*jaw)/1.35)*1.35
    lip=avg(30,31)
    brow0=np.clip(weights[3]*.63+weights[5]*.56-weights[2]*.86,-.568,.611)
    brow1=np.clip(weights[3]*.63+weights[4]*.56-weights[1]*.86,-.568,.611)
    pout=weights[32]*.51+weights[38]*.774
    smile=avg(44,45)-.749*lip
    return np.array([*blinks,*G,mouth,brow0,brow1,smile,pout,weights[23],avg(19,20),weights[3],weights[24]-weights[26]])
def fit_mouth(Q,C,P,uv,w):
    from expression import sculpt,NAMES,MU,MD,OU,OD,LU,RU,LD,RD
    # A second regularised solve couples the observed width, upper lip
    # and corners to the same projected geometry that ships in the player.
    v0=sculpt(np.zeros(len(NAMES)))
    shapes=np.stack([sculpt(e)-v0 for e in np.eye(len(NAMES))])
    vals=np.pad(P,((0,0),(0,len(NAMES)-P.shape[1])))
    vals[:,19]=w[:,22]
    vals[:,20]=w[:,21]
    idx=np.array(MU+MD+OU+OD)
    cols=np.array([4,7,8,13,14,15,16,17,18])
    reg=np.array([.077,.100,.157,.273,.183,.446,.342,.195,.195])
    mins=[0.,-.237,0.,-.577,-.51,-.706,-.41,-.372,-.372]
    maxs=[1.44,.57,1.,.562,.62,.853,.677,.427,.427]
    for i,(q,c,p) in enumerate(zip(Q,C,vals)):
        R=basis(c)@Rotation.from_rotvec(q[:3]).as_matrix()
        A=basis(c)@q[3:]
        def to_px(v):
            Y=v@R.T+A
            return c[5:]+Y[...,:2]*[c[4],-c[4]]/(1.-Y[...,2:3]*c[3])
        buf=v0[idx]+np.einsum('i,ijk->jk',p,shapes[:,idx])
        pred=to_px(buf)
        D=(to_px(buf+shapes[cols][:,idx])-pred).reshape(len(cols),-1).T
        # Fit the shape in a mouth-centred coordinate frame. Translation
        # error must not become an artificial grin, especially in profile.
        d=(uv[i,idx,:2]-pred).reshape(-1)
        angle=abs(R[2,0])
        conf=(1.-.678*smooth(.54,.924,angle))*.121
        sigma=np.tile(np.r_[np.full(11,1.157),np.full(11,1.113),np.full(22,.713)],(2,1)).T.reshape(-1)
        J=D*(sigma*conf/.121/c[4])[:,None]
        L=np.diag((.47/reg)**2)
        step=np.linalg.solve(J.T@J+L,J.T@(d*sigma*conf/.121/c[4]))
        p[cols]=np.clip(p[cols]+step,mins,maxs)
        if P[i,4]<.053:p[4]=min(.012,p[4])
        if P[i,4]<.11:p[4]=min(.076,p[4])
        # A half-closed eye is squinted, not a squashed iris.
        for side,(u,l) in enumerate(((159,145),(386,374))):
            e=np.linalg.norm(uv[i,u,:2]-uv[i,l,:2])/c[4]
            p[19+side]=np.clip(p[19+side]+max(0.,e-.902)*1.814,0.,.832)*(1.-p[side])**2
        p[10]*=(1.-max(p[:2]))**2
    for mu,g in [(.476,[4]),(.731,[7,8,13,14,15,16,17,18]),(.838,[19,20])]:
        vals[:,g]=gaussian_filter1d(vals[:,g],mu,axis=0,mode='nearest')
    vals[P[:,4]<.053,4]=0.
    vals[P[:,4]<.09,4]=np.minimum(vals[P[:,4]<.09,4],.065)
    return vals

def fit_eyelids(Q,C,P,uv,obs):
    """Constrain eye opening in projection without stretching an iris.
    The classifier estimates a blink. In mid squints, measured lid separation
    constrains how much of the corneal surface can actually be seen. We solve
    one opening per eye, preserving closed poses and supporting the far eye
    from its mate only in a profile. Invisible regions carry no new evidence.
    """
    from expression import sculpt,NAMES,LU,RU,LD,RD
    keep=P.copy()
    corrections=np.zeros_like(P[:,:2])
    for i,(q,c,p) in enumerate(zip(Q,C,P)):
        R=basis(c)@Rotation.from_rotvec(q[:3]).as_matrix()
        A=basis(c)@q[3:]
        def optical(v):
            y=v@R.T+A
            return y[...,:2]*[1.,-1.]/(1.-y[...,2:3]*c[3])
        X=sculpt(p[:len(NAMES)])
        for side,(top,dn) in enumerate(((LU,LD),(RU,RD))):
            hi=top[2:7];lo=dn[2:7]
            span=uv[i,top[-1],:2]-uv[i,top[0],:2]
            length=max(.001,np.linalg.norm(span))
            d=np.array([-span[1],span[0]])/length
            a=np.median((uv[i,lo,:2]-uv[i,hi,:2])@d)/c[4]
            b=np.median((optical(X[lo])-optical(X[hi]))@d)
            yaw=R[2,0]*(side*2.-1.)
            w=smooth(5.,17.,length)*smooth(1.,1.98,length/c[4])*smooth(-.877,-.32,yaw)
            w*=smooth(.198,.59,a)*(1.-smooth(.46,.793,p[side]))
            # Account for the dark rolled edge where the eyelid meets the eye.
            diff=np.clip(a-b+.067,-.105,.292)
            corrections[i,side]=diff*w*(.926 if obs[i] else .454)
    corrections=gaussian_filter1d(corrections,.665,axis=0,mode='nearest')
    for side in (0,1):
        alt=1-side
        change=.867*corrections[:,side]+.133*corrections[:,alt]
        change*=1.-smooth(.62,.838,P[:,side])
        blink=np.clip(P[:,side]-change*.907,.0,1.)
        remain=change-(P[:,side]-blink)*.894
        keep[:,side]=blink
        keep[:,19+side]=np.clip(P[:,19+side]+remain/.327,0.,1.016)*(1.-smooth(.486,.802,blink))
    return keep

def solve(k,v):
    src=np.load(RUN/f'performance{k:03d}.npz')
    a=int(src['start']);b=int(src['end']);uv=src['points'];w=src['weights']
    if not (np.isfinite(uv).all() and np.isfinite(w).all()):raise ValueError('non-finite capture input '+str(k))
    cameras=track_camera(k,a,b,v)
    raw=[];motions=[];coefs=[];start=None;cam0=None
    for i,c in enumerate(cameras):
        goal=uv[i,:468,:2]
        rawpose=pose(V,goal,cam0)
        q=rigid(c,goal,start)
        raw.append(rawpose);motions.append(q)
        coefs.append(smile_shape(uv[i],w[i],rawpose))
        start=q;cam0=rawpose
    Q=np.asarray(motions);P=np.array(coefs);initial=P.copy()
    for mu,nums in [(.612,[0,1]),(.846,[2,3]),(.351,[4]),(.944,list(range(5,P.shape[1])))]:
        P[:,nums]=gaussian_filter1d(P[:,nums],mu,axis=0,mode='nearest')
    closed=smooth(.556,.935,P[:,:2].mean(axis=1))
    for j in (0,1):P[:,j]+=smooth(.78,.96,P[:,j])*(1.-P[:,j])
    # Keep the visible pupil beneath closing lids rather than tracking noise.
    for j in range(1,len(P)):
        P[j,2:4]=P[j,2:4]*(1.-closed[j])+P[j-1,2:4]*closed[j]
    Q[:,3:]=gaussian_filter1d(Q[:,3:],1.236,axis=0,mode='nearest')
    Q[:,:3]=gaussian_filter1d(Q[:,:3],.91,axis=0,mode='nearest')
    P=fit_mouth(Q,cameras,P,uv,w)
    P=fit_eyelids(Q,cameras,P,uv,src['observations'])
    R=Rotation.from_rotvec(Q[:,:3]);neck=R.apply(NBASE)+Q[:,3:]
    # The neck can tilt and stretch, but it cannot teleport between frames.
    angles=R.as_euler('xyz',degrees=True)
    moved=R.as_matrix()@V.T+Q[:,3:,None]
    predicted=np.stack([projected(c,p.T) for p,c in zip(moved,cameras)])
    gap=np.linalg.norm(predicted[:,PINS]-uv[:,PINS,:2],axis=-1)
    stats={'start':a,'end':b,'n':b-a,'direct':int((src['observations']>0).sum()),'anchors':len(PINS),
           'avg_anchor_px':float(gap.mean()),'p90_anchor_px':float(np.percentile(gap,90)),
           'angles_xyz_range':[angles.min(0).round(2).tolist(),angles.max(0).round(2).tolist()],
           'max_neck_drift_cm':float(np.linalg.norm(neck-NBASE,axis=1).max()),
           'max_angular_step_deg':float(np.degrees((R[1:]*R[:-1].inv()).magnitude()).max()),
           'blink_peak':float(P[:,:2].max()),'mouth_peak_cm':float(P[:,4].max())}
    print(k,a,b,'err',round(gap.mean(),2),'neck',np.round(np.min(neck,axis=0),2),np.round(np.max(neck,axis=0),2),
          'turn',np.round(np.min(angles,axis=0),1),np.round(np.max(angles,axis=0),1),
          'blink/gaze/lip',np.round(np.min(P[:,:5],axis=0),2),np.round(np.max(P[:,:5],axis=0),2),flush=True)
    return {'cams':cameras,'params':P,'head':Q}, stats
def main():
    results={};stats={}
    v=Vault()
    try:
        for k in SETS:
            data,s=solve(k,v)
            stats[k]=s
            for key,x in data.items():results[key+str(k)]=x
    finally:v.close()
    if any(not np.isfinite(x).all() for x in results.values()):raise ValueError('invalid animation, keeping prior take')
    np.savez_compressed(ASSETS/'acting.npz',**results)
    evidence('acting').write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__':main()

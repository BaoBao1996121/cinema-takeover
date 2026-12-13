"""Catch missing jaw/neck seams, foldovers and silhouette breaks in every take."""
import json,os,sys,time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from cervical import skin
from headform import ASSETS,smooth,unit,normals
from proof import BASE
def lens(p,q,jaw,head):
    a=skin(p,q,head,jaw)
    axis=np.diff(a,axis=0)
    around=np.diff(a,axis=1)
    normal=np.cross(axis[:,:-1],around[:-1])
    area=np.linalg.norm(normal,axis=-1)
    v=normal/np.maximum(area[:,:,None],1.e-8)
    # The lower 1/4 is buried in the torso and the upper rim curves around
    # the bone. Check the entire sheet including both of those regions.
    kink=max(np.max(np.linalg.norm(np.diff(v,axis=i),axis=-1)) for i in [0,1])
    return a,axis,around,area,float(np.degrees(2.*np.arcsin(min(1.,kink*.5))))
def close_gap(rest,ref,row,mod,mouth):
    jaw=smooth(6.775,8.58,-rest[...,1])*smooth(-4.682,3.82,rest[...,2])
    target=rest+jaw[:,None]*mouth*np.array([0.,-.514,-.111])
    target=target@mod[:3,:3].T+mod[:3,3]
    return float(np.linalg.norm(target-row[ref],axis=1).max()*10.)
def main(assets=ASSETS):
    t=time.perf_counter()
    with np.load(assets/'head.npz') as f:verts=f['vertices']
    with np.load(assets/'expression.npz') as f:face=f['vertices'];deltas=f['deltas'];channels=f['channels']
    neck=verts[verts[:,9]==21]
    p=neck[:,:3].astype(float).reshape(-1,145,3)
    u=neck[:,10:12].astype(float).reshape(-1,145,2)
    assert p.shape==(85,145,3),'legacy intersecting cylinder or unexpected topology'
    # Find the same edge on the live skin and on the rear scalp using the
    # exported attributes, rather than trusting the parametric mesh builder.
    head=verts[verts[:,9]==25,:3]
    f=face[face[:,9]==20,:3]; jawline=np.arange(36,109)
    p0=p[0]
    fore=cKDTree(f).query(p0[jawline])[1]
    back=np.r_[0:36,109:145]
    rear=cKDTree(head).query(p0[back])[1]
    jrow=f[fore].astype(float)
    rear0=head[rear].astype(float)
    ext0=deltas[:,fore,:3]
    _,az,ar,area0,_=lens(p,u,0.,np.eye(4))
    axial=np.linalg.norm(az,axis=-1)
    radial=np.linalg.norm(ar,axis=-1)
    details=json.loads((BASE/'evidence'/(assets.name+'_acting.json')).read_text())
    bad=[];records=[]
    with np.load(assets/'acting.npz') as motion:
        for k,s in details.items():
            q=motion['head'+k];params=motion['params'+k]
            for i,(pose,z) in enumerate(zip(q,params)):
                head=np.eye(4)
                head[:3,:3]=Rotation.from_rotvec(pose[:3]).as_matrix()
                head[:3,3]=pose[3:]
                a,axis,around,area,kink=lens(p,u,z[4],head)
                live=jrow+np.einsum('i,ijk->jk',z[channels],ext0)
                separation=max(close_gap(live,jawline,a[0],head,z[4]),close_gap(rear0,back,a[0],head,z[4]))
                scale=np.linalg.norm(axis,axis=-1)/axial
                circumference=np.linalg.norm(around,axis=-1)/radial
                ratio=area/area0
                # These are development thresholds, not claims about real anatomy.
                result=dict(frame=s['start']+i,clip=int(k),edge_gap_mm=separation,
                            min_area_ratio=float(ratio.min()),max_stretch=float(max(scale.max(),circumference.max())),
                            sharpest_angle_deg=kink,base_movement_mm=float(np.linalg.norm(a[-1]-p[-1],axis=1).max()*10))
                records.append(result)
                if separation>.015 or kink>65. or result['min_area_ratio']<.21 or result['max_stretch']>2.8 or result['base_movement_mm']>.1:bad.append(result)
    worst={key:(min if key=='min_area_ratio' else max)(records,key=lambda d:d[key]) for key in list(records[0])[2:]}
    audit={'frames':len(records),'warnings':len(bad),'worst':{k:{'frame':v['frame'],'value':round(v[k],7)} for k,v in worst.items()},
           'limits':'Non-clinical review thresholds. Covers mesh continuity and local strain only, no general likeness claim.',
           'first_alerts':bad[:15]}
    (BASE/'evidence'/(assets.name+'_neck.json')).write_text(json.dumps(audit,indent=2)+'\n')
    print(audit['frames'],'warnings',len(bad),'worst',audit['worst'],'time',round(time.perf_counter()-t,2),flush=True)
    if bad:raise ValueError('Neck review required: '+str(bad[0]))
    return audit
if __name__=='__main__':main()

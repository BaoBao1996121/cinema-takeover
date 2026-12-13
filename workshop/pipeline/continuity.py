"""Spot lighting and motion outliers in a validated film-camera render.

Measure the original-camera clip only. This is a queue for local inspection,
not a likeness score or a view-independent accuracy claim. The free-camera
movie deliberately follows a different path and must not be compared here.
"""
from collections import defaultdict
from pathlib import Path
import sys,os,argparse,subprocess as sp,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import cv2,numpy as np
from vault import Vault
from cutlist import Edit
from blocking import StageMarks,project,chain
from screening_cut import ffmpeg
cv2.setNumThreads(2)
def marks(flow):
    cam=flow.camera
    for seat,q in flow.marks.items():
        h=q['root']@q['head']
        z=flow.axes[2]@(h[:3,3]-flow.pivot)
        if cam[3]-z<20.:continue
        r=cam[4]*q['scale']*.25/(1.-z/cam[3])
        for label,anchor,sx,sy in [
            ('face',[0.,1.27,1.64],7.,8.2),('hair',[0.,9.62,-4.03],7.07,3.38),
            ('eyes',[0.,2.43,4.01],5.28,1.86),('mouth',[0.,-3.79,4.19],3.98,2.38)]:
            x,y=project(cam,chain(h,anchor)-flow.pivot)*.25
            u,v=max(0,round(x-sx*r)),max(0,round(y-sy*r))
            b,d=min(480,round(x+sx*r)),min(173,round(y+sy*r))
            if b-u<8 or d-v<6 or (b-u)*(d-v)<sx*sy*r*r*2.04:continue
            yield f'{seat}_{label}',(u,v,b,d)
def report(clip,path):
    meta=json.loads(clip.with_suffix('.json').read_text('utf8'))
    edit=Edit('extended')
    with clip.open('rb') as f:matches=hashlib.file_digest(f,'sha256').hexdigest()==meta['sha256']
    if not matches or meta['camera']!='电影机位' or meta['frames']!=edit.length:raise ValueError('Clip mismatch')
    args=[*ffmpeg(),'-threads','4','-i',str(clip),'-an','-vf','scale=480:173:in_color_matrix=bt709:flags=area',
          '-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','-']
    proc=sp.Popen(args,stdout=sp.PIPE,creationflags=0x08000000)
    v=Vault()
    flow=StageMarks()
    groups=defaultdict(list)
    try:
        for c in edit.rails:
            prev=None
            for n in range(c.start,c.end):
                pix=proc.stdout.read(480*173*3)
                if len(pix)!=480*173*3:raise ValueError(f'Missing frame {n}')
                out=np.frombuffer(pix,np.uint8).reshape((173,480,3))
                ref=cv2.resize(v.decode(n)[0],(480,173),interpolation=cv2.INTER_AREA)
                grey=np.stack([cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY) for bgr in (ref,out)]).astype(np.float32)
                diff=np.abs(grey-prev) if prev is not None else None
                prev=grey
                boxes={'all':(0,2,480,144)}
                if c.stage=='cabin':boxes.update(marks(flow.frame(c.shot,n)))
                for part,(left,top,right,bottom) in boxes.items():
                    a=grey[:,top:bottom,left:right]
                    y=a.mean(axis=(1,2))
                    motion=diff[:,top:bottom,left:right].mean(axis=(1,2)) if diff is not None else (0.,0.)
                    row=[n,*[round(float(x),2) for x in [*y,*a.std(axis=(1,2)),np.abs(a[1]-a[0]).mean(),*motion]]]
                    groups[(c.shot,part)].append(row)
        if proc.stdout.read(1):raise ValueError('Extra frames')
    finally:
        v.close();proc.stdout.close()
        if proc.wait():raise RuntimeError('decode')
    compact=[]
    for (shot,part),rows in groups.items():
        ns,l,r,a,b,d,u,v=np.asarray(rows).T
        ids=lambda vals:[int(ns[k]) for k in vals.argsort()[::-1][:3]]
        if len(rows)<6:continue
        mean=lambda v:round(float(v.mean()),2)
        compact.append(dict(shot=shot,zone=part,frames=len(rows),ref=mean(l),live=mean(r),bias=mean(r-l),
            ref_detail=mean(a),live_detail=mean(b),absolute=mean(d),ref_move=mean(u),live_move=mean(v),
            check_position=ids(d),check_light=ids(np.abs(r-l)),check_movement=ids(np.abs(u-v))))
    summary=dict(clip=meta['sha256'],frames=edit.length,size=[480,173],
                 method='BT.709 limited video to BGR then OpenCV gray, film at 1/4 scale, temporal absolute difference at fixed window coordinates. Face windows are projected from the fitted pose and not segmented. Regions may include other objects. Outliers only.',
                 stats=compact)
    path.write_text(json.dumps(summary,indent=1)+'\n','utf8')
    for row in compact:
        if row['zone']!='all':continue
        print(row['shot'],'luma',row['ref'],row['live'],'MAE',row['absolute'],'motion',row['ref_move'],row['live_move'],row['check_movement'])
    return compact
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('clip',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    report(args.clip,args.output)

"""A repeatable multi-angle haircut gate for any calibrated performer.

Mark any clean anchor and an alternate take in a profile's groom_review
array to override the automatic selection. A contact sheet alone does not
establish likeness. Depth-tested hair extents are repeatability metrics.
"""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image,ImageDraw
import cv2
from lookdev import WHITE,PAPER,MUTED,MINT,NUM,BRONZE,text,tag
from cast_profile import ACTOR,PROFILE,LOOK,ASSETS,STUDIO,clock,evidence
from acting import Take
from portrait import Portrait
from review import reference,crop_for,verify
W=332
def anchors(t):
    valid=[int(n) for n in LOOK['views'] if any(a<=n<b for a,b in t.info.values())]
    if PROFILE.get('groom_review'):
        ns=PROFILE['groom_review']
        verify(0<len(ns)<=3 and len(set(ns))==len(ns),'choose 1–3 different groom reference frames')
        for n in ns:t.clip(n)
        return ns
    head=LOOK.get('neutral')
    if head not in valid:head=valid[0] if valid else t.info[t.clips[0]][0]
    others=[n for n in valid if t.clip(n)!=t.clip(head)]
    if not others:return [head]
    def angle(n):
        t.at(n)
        return abs(t.cam[0])
    return [head,max(others,key=lambda n:abs(angle(n)-angle(head)))]
def box(t,n):
    a,b=clock(t.clip(n))
    with np.load(STUDIO/'acting'/f'performance{t.clip(n):03d}.npz') as take:
        pts=take['points'][n-a,:,:2]
    x,y,w=crop_for(pts)
    return x,y-.119*w,1.21*w
def audit(p,cam):
    g=p.render(cam,measure=True)
    hair=np.isin(g[:,:,3],[23,24])
    y,x=np.where(hair)
    verify(len(x)>84,'expected visible groom in isolation')
    bounds=[int(a) for a in [min(x),min(y),max(x),max(y)]]
    line=[]
    for k in [.37,.45,.5,.55,.63]:
        region=hair[:W//2,int(k*W)-2:int(k*W)+3]
        hit=np.any(region,axis=1)
        line.append(int(np.max(np.where(hit)[0],initial=-1)))
    return dict(box=bounds,hair_pixels=len(x),lower_edge_in_upper_half=line,
                tone=np.median(g[hair,:3],axis=0).astype(int).tolist())
def trace_edges(t,p,visit=None):
    """Hand-marked support on the native 332 crop. No image matching.

    The only renderer input inspected here is the depth-tested material
    ID buffer. Five neighbouring columns suppress isolated flyaways. A
    missing observation stays in the denominator as a separate failure.
    """
    rows=[]
    for key,samples in PROFILE.get('groom_traces',{}).items():
        n=int(key)
        verify((n in PROFILE['train'])!=(n in PROFILE['test']),'unclassified groom trace')
        t.apply(p,n)
        crop=box(t,n);cam=t.matched(p,crop)
        g=p.render(cam,measure=True)
        hair=np.isin(g[:,:,3],[23,24])
        seen=set()
        for x,crown,edge in samples:
            verify(type(x) is int and 2<=x<W-2 and x not in seen,'invalid or duplicate hair sample column')
            seen.add(x)
            hit=np.where(hair[:int(W*.555),x-2:x+3].sum(axis=1)>=3)[0]
            for part,reference in enumerate([crown,edge]):
                if reference is None:continue
                verify(type(reference) is int and 0<=reference<int(W*.555),'bad hair sample row')
                predicted=int(hit[0 if not part else -1]) if len(hit) else None
                rows.append(dict(n=n,set='test' if n in PROFILE['test'] else 'train',x=x,
                                 edge='fringe' if part else 'crown',target=reference,y=predicted,
                                 delta=None if predicted is None else predicted-reference))
        if visit is not None:visit(n,crop,p,cam,hair)
    table={}
    for tag in ['train','test']:
        group=[v for v in rows if v['set']==tag]
        if not group:continue
        values=[abs(v['delta']) for v in group if v['delta'] is not None]
        table[tag]=dict(count=len(group),missing=len(group)-len(values),
                        mean_px=round(float(np.mean(values)),3) if values else None,
                        high_px=max(values,default=None),
                        worst_frame=max(group,key=lambda v:W if v['delta'] is None else abs(v['delta']))['n'])
    return dict(size=W,reading='median over five columns in upper 55.5 percent of isolated pose crop',summary=table,samples=rows)

def assemble(full=True):
    t=Take(ASSETS);ns=anchors(t)
    p=Portrait(W,W,False,True,ASSETS,detail=full)
    rows=[]
    frames=[]
    for i,n in enumerate(ns):
        t.apply(p,n)
        crop=box(t,n)
        source=reference(n,crop,W,full)
        angles=((0.,2.),(62.,6.),(-72.,8.),(-157.,24.)) if i%2==0 else ((-31.,10.),(88.,.0),(-107.,11.),(155.,43.))
        main=t.matched(p,crop)
        detail=[audit(p,main)]
        front=p.render(main,6)
        cameras=[]
        for az,el in angles:
            cameras.append(t.face_cam(p,az,el,36.11 if LOOK['cut']=='coils' else 32.71,focus=(0.,3.46,-4.37)))
        detail.extend(audit(p,c) for c in cameras)
        for v,a in zip(detail,[None]+list(angles)):v['angles']=a
        frames.append(dict(n=n,shot=t.current,views=detail))
        rows.append([source,front]+[p.render(c,6) for c in cameras])
    report={'role':ACTOR,'groom':LOOK['cut'],'tint':LOOK.get('hair_tint','native'),
            'size':W,'views':sum(len(f['views']) for f in frames),'frames':frames,
            'note':'Hair occupancy, colour and edge rows in a fixed square crop. For regression and visual triage only. No likeness guarantee.'}
    report['trace']=trace_edges(t,p)
    dest=evidence('groom')
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    sheet=Image.new('RGB',(6*(W+6)+56,len(ns)*(W+68)+171),PAPER)
    d=ImageDraw.Draw(sheet)
    tag(d,sheet.width,'入画    /    '+PROFILE['title']+'    ·    发型复查','片源与头部模型对照     /     '+str(report['views'])+' 个渲染机位')
    for j,images in enumerate(rows):
        y=149+j*(W+68)
        angles=[v['angles'] for v in frames[j]['views'][1:]]
        names=['片源参考    #'+str(ns[j]),'相同机位']+[(('正面' if a==0 else f'水平 {a:+g}°')+f'    仰角 {b:g}°') for a,b in angles]
        for i,(name,rgb) in enumerate(zip(names,images)):
            x=31+i*(W+6)
            text(d,x+4,y-25,name,21,BRONZE if i==0 else MINT)
            sheet.paste(Image.fromarray(rgb),(x,y))
    text(d,36,sheet.height-36,'留意额头轮廓、分缝、鬓角与后脑。每行使用同一时刻的三维模型和表情。未拍到的部分为推断，头部单独渲染。',20,MUTED,'m')
    sheet.save(dest.with_suffix('.jpg'),quality=97,subsampling=0)
    print(ACTOR,ns,'groom views',report['views'],flush=True)
if __name__=='__main__':assemble('--economy' not in sys.argv)

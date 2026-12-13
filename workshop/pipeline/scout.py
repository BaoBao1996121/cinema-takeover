"""Turn a local shot/role call sheet into reviewable actor profiles.
The operator groups takes by role and marks one search square per take.
The detector proposes samples, never assigns an identity or hair/accessories.
Nothing is installed, overwritten or sent over the network.
"""
import argparse, json, math, os, re, sys, time, subprocess, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from recipe import TRACKER, TASK_SHA, OBJ_SHA, SHA, CAPTURE_HOME, PROFILES, movie, write_info
from cast_profile import SHOTS, validate

def require(ok,why):
    if not ok:raise ValueError(why)

def parse(rec):
    who=rec['id']
    require(re.fullmatch(r'[a-z][a-z0-9_]{1,47}',who),'Invalid role id')
    require(who.strip().lower() not in ('aux','nul','prn','con') and not re.fullmatch(r'(com|lpt)[0-9]',who),'Reserved name')
    require(not (PROFILES/(who+'.json')).exists(),who+' already has a profile. Use a new ID for a draft.')
    look=rec['appearance']
    drop=look.get('collar_drop',0.)
    require(isinstance(drop,(int,float)) and -.5<=drop<=6.5,'invalid collar shift in centimetres')
    require(look['cut'] in ('crop','short-part','coils'),'Unknown groom')
    require(look.get('gear_side',1) in (-1,0,1),'Invalid earpiece side')
    require(look.get('wardrobe') in ('flight','flotation','bouquet'),'Unknown costume')
    require(look.get('eyewear') in (None,'silver'),'Unknown glasses template')
    require(not (set(look)&{'ear','views','neutral'}),'Supply styling only. Sample selection is automatic.')
    require(rec['title'] and rec['shots'],'No title or shots')
    windows=[];jobs={}
    for r in rec['shots']:
        k=r['k']
        require(type(k)==int and 0<=k<len(SHOTS) and k not in jobs,'Check shot number')
        lo,hi=SHOTS[k]['frame'],SHOTS[k]['end']
        x,y,s=(round(a/4.) for a in r['target'])
        require(8<s<=173 and s/2<=x<=480-s/2 and 0<=y<=173,'Square outside film gate for '+str(k))
        require(len(r.get('angles',[0,0,0]))==3 and all(math.isfinite(a) and abs(a)<=180 for a in r.get('angles',[])),'Bad seating angles')
        require(math.isfinite(r.get('distance',300)) and r.get('distance',300)>25,'Bad camera distance')
        windows.append([lo,hi,x,y,s])
        jobs[k]=r
    return windows,jobs

def angles(v,p):
    a=v-v.mean(axis=0)
    b=np.linalg.lstsq(a,(p-p.mean(axis=0))*[1,-1],rcond=None)[0].T
    f=np.cross(*b)
    f=f/max(np.linalg.norm(f),1e-5)
    return np.degrees(np.arctan2(-f[0],f[2])),np.degrees(np.arcsin(f[1]))

def scan(box,landmark,base):
    size=len(box);picks=[]
    # Same colour and central-crop variants as the production capture.
    for ratio,gamma in ((1.,.66),(.916,.84),(1.,1.),(.844,.58),(1.,.43),(.79,.8),(.91,.5)):
        off=round(.5*(1.-ratio)*size)
        pic=cv2.LUT(box[off:size-off,off:size-off],np.uint8((np.arange(256,dtype='f')/255.)**gamma*255+.5))
        res=landmark.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=pic))
        if not res.face_landmarks:continue
        p=np.array([[z.x,z.y] for z in res.face_landmarks[0][:468]])*(size-2*off)+off
        if np.ptp(p[:,1])<.222*size or np.linalg.norm(p[1]-size/2)>.456*size:continue
        picks.append(p)
        if len(picks)>=4:break
    if not picks:return None
    p=np.median(picks,axis=0);ext=np.ptp(p,axis=0);span=max(ext)
    centre=(p.max(axis=0)+p.min(axis=0))*.5
    if not .21*size<span<.91*size or np.linalg.norm(centre-size*.5)>.345*size:return None
    shift=float(np.median(np.linalg.norm(np.asarray(picks)-p,axis=-1))/span)
    if shift>.039:return None
    g=cv2.cvtColor(box,cv2.COLOR_RGB2GRAY)
    mask=np.zeros_like(g);cv2.fillConvexPoly(mask,cv2.convexHull(p.astype(np.int32)),1)
    focus=cv2.Laplacian(g,cv2.CV_32F)[mask>0].std()
    lum=float(np.median(g[mask>0]))
    a,e=angles(base,p)
    def gap(x,y):return float(np.linalg.norm(p[x]-p[y])/span)
    openness=min(gap(159,145),gap(386,374))
    mouth=gap(13,14)
    quality=.36*min(1,float(focus)/9.)+.2*(len(picks)/4.)+.23*min(1,span/460.)+.13*min(1.,lum/68.)+.08*(1.-min(1.,shift*61.))
    q=quality-.15*min(1.,max(0.,.032-openness)*38)-.12*min(1.,mouth*15)
    return dict(q=round(float(q),4),support=len(picks),spread=round(shift,4),yaw=round(float(a),1),
                pitch=round(float(e),1),coverage=round(float(span/size),3),sharp=round(float(focus),2),
                brightness=round(lum,2),mouth=round(mouth,3))

def choose(records,rec,windows,jobs):
    good=[p for p in records if 'q' in p]
    require(len(good)>=6,'Need six or more detected samples. Add takes or use --stride 1.')
    by={k:[r for r in good if r['shot']==k] for k in jobs}
    holes=[k for k,s in by.items() if not s]
    require(not holes,'No reliable face in take(s) '+str(holes)+'. Move window, resample or supply manual pins separately.')
    require(len(good)>=len(jobs)+2,'Add observations to allow a hold-out split')
    anchors={k:max(s,key=lambda a:a['q']) for k,s in by.items()}
    ordered=list(anchors.values())
    neutral=max(good,key=lambda r:r['q']-.0067*abs(r['yaw'])-.0033*abs(r['pitch']))
    if neutral not in ordered and len(ordered)<len(good)-2:ordered.append(neutral)
    else:neutral=max(ordered,key=lambda r:r['q']-.0067*abs(r['yaw'])-.0033*abs(r['pitch']))
    def merit(x,others):
        new=min(min(1.,abs(x['yaw']-u['yaw'])/24.+abs(x['pitch']-u['pitch'])/31.) for u in others)
        apart=min(min(1.,abs(x['frame']-u['frame'])/8.) for u in others)
        return .59*x['q']+.225*new+.185*apart
    count=min(len(good),max(18,len(ordered)*3))
    nt=max(len(ordered),min(count-2,round(.68*count)))
    while len(ordered)<nt:
        ordered.append(max((r for r in good if r not in ordered),key=lambda r:merit(r,ordered)))
    test=[]
    while len(test)<count-nt:
        test.append(max((r for r in good if r not in ordered+test),key=lambda r:merit(r,ordered+test)))
    texture=[neutral]
    while len(texture)<min(6,len(ordered)):
        texture.append(max((r for r in ordered if r not in texture),key=lambda r:merit(r,texture)))
    note=[]
    if abs(neutral['yaw'])>24:note.append('缺少清晰正脸，先补一组正面镜头再检查五官。')
    if min(r['yaw'] for r in ordered)>-22 or max(r['yaw'] for r in ordered)<22:note.append('一侧缺少斜角样本，侧面和耳朵需复核。')
    if not all(anchors[k]['support']>=2 for k in anchors):note.append('锚点只在一种曝光下检出，请复核。')
    if any('angles' not in j or 'distance' not in j for j in jobs.values()):note.append('有机位使用默认值，需对照椅背及面部校准。')
    lookup={r['frame']:r for r in good}
    nums=lambda arr:[r['frame'] for r in arr]
    for r in good:r['use']='skin' if r in texture else 'fit' if r in ordered else 'test' if r in test else 'reserve'
    tracks={}
    for k,box in zip(jobs,windows):
        j=jobs[k];review=j.get('review',[box[2]*4,box[3]*4,round(4*box[4]*.67)])
        tracks[str(k)]={'anchor':anchors[k]['frame'],'angles':j.get('angles',[0,0,0]),'distance':j.get('distance',300),'review':review}
    groom=[neutral['frame'],max((r for r in ordered if r!=neutral),key=lambda r:abs(neutral['yaw']-r['yaw'])+.2*abs(neutral['pitch']-r['pitch']))['frame']]
    profile=dict(schema=1,id=rec['id'],title=rec['title'],tier='hero',windows=windows,groom_review=groom,
                 watch=[min(test,key=lambda r:r['q'])['frame']],train=sorted(nums(ordered)),test=sorted(nums(test)),
                 appearance=dict(rec['appearance'],neutral=neutral['frame'],views=nums(texture)),tracks=tracks)
    validate(profile,profile['id'])
    return profile,note,lookup

def sheet(root,rec,profile,thumbs,lookup,note):
    from PIL import ImageDraw,ImageFont
    frames=profile['appearance']['views']+[n for n in profile['train'] if n not in profile['appearance']['views']]+profile['test']
    frames=frames[:30];cols=min(6,len(frames))
    paper='#0a1219';ink='#ecf0eb';mint='#7ddbd2';amber='#e7bc8a'
    pic=Image.new('RGB',(cols*196+52,164+((len(frames)+cols-1)//cols)*244+max(len(note),1)*27),paper)
    draw=ImageDraw.Draw(pic);w=pic.width
    def word(x,y,s,size,col=ink,align='lm',bold=False):
        font=ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size)
        draw.text((x,y),s,fill=col,font=font,anchor=align)
    word(28,41,'入画   /   '+rec['title'],29,ink,bold=True)
    word(w-30,41,'人物选片草稿     ·     需人工复核',18,mint,'rm')
    word(28,81,'核对是否为同一位乘员，检查发际线、耳机位置与遮挡。估算偏转角仅用于选取不同角度。',17,'#bbccd2')
    for i,n in enumerate(frames):
        x=30+196*(i%cols);y=111+244*(i//cols)
        pic.paste(thumbs[n],(x,y))
        r=lookup[n];fit=r['use']
        label={'skin':'外观','fit':'拟合','test':'留出'}[fit]
        if n==profile['appearance']['neutral']:label='基准候选'
        word(x,y+204,str(n),18,ink,bold=True);word(x+188,y+204,label,16,amber if fit=='test' else mint,'rm')
        word(x,y+227,'镜头 %02d       偏转 %+d°'%(r['shot'],round(r['yaw'])),14,'#a3bac5')
    for i,t in enumerate(note or ['模型只筛选了候选帧。请复核后再将草稿放入角色库。']):
        word(28,pic.height-35-(max(len(note),1)-i-1)*27,t,16,amber if note else mint)
    pic.save(root/(rec['id']+'.jpg'),quality=94,subsampling=0)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheet',type=Path)
    parser.add_argument('output',type=Path,help='new or empty directory outside the active profile folder')
    parser.add_argument('--stride',type=int,default=4,help='sampling interval in film frames')
    parser.add_argument('--limit',type=int,default=21,help='maximum samples per shot and person')
    parser.add_argument('--plan',action='store_true')
    args=parser.parse_args()
    require(args.stride>0 and 3<=args.limit<=100,'Check stride or sample limit')
    root=args.output.resolve()
    require(not root.is_relative_to(PROFILES.resolve()) and (not root.exists() or root.is_dir() and not any(root.iterdir())),'Use a new, empty, separate output directory')
    data=json.loads(args.sheet.read_text('utf-8-sig'))
    require(data['schema']==1 and data['roles'] and len(set(r['id'] for r in data['roles']))==len(data['roles']),'Invalid call sheet')
    context=[];plan={}
    for rec in data['roles']:
        w,jobs=parse(rec)
        context.append((rec,w,jobs,[],{}))
        for k,box in zip(jobs,w):
            lo,hi=box[:2];count=min(hi-lo,args.limit,max(3,math.ceil((hi-lo)/args.stride)))
            for i in range(count):
                n=lo+round((hi-lo-1)*i/max(1,count-1))
                plan.setdefault(n,[]).append((len(context)-1,k,box))
    print(len(context),'roles,',len(plan),'native source frames,',sum(map(len,plan.values())),'crops',flush=True)
    if args.plan:return 0
    start=time.monotonic()
    task=CAPTURE_HOME/'face_landmarker.task'
    for path,expected in ((task,TASK_SHA),(CAPTURE_HOME/'base.obj',OBJ_SHA),(movie(),SHA)):
        with path.open('rb') as file:
            require(hashlib.file_digest(file,'sha256').hexdigest()==expected,'Unexpected input '+str(path))
    global mp,np,cv2,Image
    import mediapipe as mp, numpy as np, cv2
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions
    from PIL import Image
    from proof import fetch,image,groups
    from facial import read_template
    v,_=read_template()
    cv2.setNumThreads(1)
    spec=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(task)),num_faces=1,
        min_face_detection_confidence=.16,min_face_presence_confidence=.25,output_face_blendshapes=True)
    with vision.FaceLandmarker.create_from_options(spec) as det:
        for seq in groups(plan):
            fetch(seq,w=3840)
            for n in seq:
                img=image(n,3840)[112:-112]
                for idx,k,(_,_,x,y,s) in plan[n]:
                    rec,w,jobs,records,thumbs=context[idx]
                    l=8*x-4*s;t=min(1384-8*s,max(0,8*y-4*s))
                    view=img[t:t+8*s,l:l+8*s]
                    info=scan(view,det,v)
                    records.append(dict(frame=n,shot=k,**(info or {'use':'miss'})))
                    if info:thumbs[n]=Image.fromarray(view).resize((188,188),Image.Resampling.LANCZOS)
    root.mkdir(parents=True,exist_ok=True)
    results=[];bad=[]
    for rec,w,jobs,records,thumbs in context:
        role=rec['id']
        item=dict(id=role,samples=len(records),observed=len(thumbs))
        try:
            profile,note,lookup=choose(records,rec,w,jobs)
            sheet(root,rec,profile,thumbs,lookup,note)
            write_info(root/'drafts'/(role+'.json'),profile)
            item.update(train=len(profile['train']),test=len(profile['test']),notes=note)
        except ValueError as exc:
            item.update(error=str(exc));bad.append(role)
        results.append(item);print(json.dumps(item,ensure_ascii=False),flush=True)
        write_info(root/(role+'.observations.json'),records)
    write_info(root/'summary.json',dict(source=SHA,roles=results,seconds=round(time.monotonic()-start,3),
        purpose='Candidate selection only. The assigned operator reviews continuity, accessories, groom and a neutral expression. No identification or similarity score.'))
    return 2 if bad else 0

if __name__=='__main__':
    if '--plan' not in sys.argv and Path(sys.executable).resolve()!=TRACKER.resolve():
        if not TRACKER.is_file():raise FileNotFoundError(TRACKER)
        env=dict(os.environ,RUHUA_TRACKER=str(TRACKER.resolve()),PYTHONPATH=os.pathsep.join((str(HERE.parent),str(HERE))),
                 PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2')
        raise SystemExit(subprocess.call([str(TRACKER),'-B',str(Path(__file__).resolve()),*sys.argv[1:]],env=env))
    raise SystemExit(main())

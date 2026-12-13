"""Pick facial observations from one coarse box per take. Local CPU, no ID service.

Run under RUHUA_TRACKER. This tool intentionally does not match a person
across shots. The slate, kept separate from the generated profile, owns the
choice of character and gives a rough lens/seat prior. The picks are scored
by detector agreement, sharpness, area and pose diversity.
"""
import os,sys,math,json,argparse,time,re
from pathlib import Path
import numpy as np
import cv2
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cast_profile import clock,validate,PROFILES,SHOTS,CAPTURE_HOME
from vault import Vault
from facial import read_template
import mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions
TEMPLATE=read_template()[0]
def lut(gamma):
    return np.uint8(255*(np.arange(256)/255.)**gamma+.5)
def orientation(p):
    base=TEMPLATE-TEMPLATE.mean(0)
    B=np.linalg.lstsq(base,(p[:468]-p[:468].mean(0))*[1,-1],rcond=None)[0].T
    view=np.cross(B[0],B[1])
    view/=max(.0001,np.linalg.norm(view))
    return np.degrees([math.atan2(view[0],view[2]),math.asin(np.clip(view[1],-1.,1.))])
def observe(detector,pic,box,k,n):
    x,y,w=box;w*=4
    top=int(max(0,min(692-w,y*4-w//2)))
    left=int(x*4-w//2)
    crop=pic[top:top+w,left:left+w]
    if crop.shape[:2]!=(w,w):raise ValueError(f'#{k} crop outside gate')
    samples=[];expression=[]
    for gamma,scale in ((.62,1.),(.846,.909),(.47,1.),(1.,.875),(.406,.816)):
        start=round(.5*(1.-scale)*w)
        sample=crop[start:w-start,start:w-start,::-1]
        if sample.shape[0]<476:sample=cv2.resize(sample,(512,512),interpolation=cv2.INTER_CUBIC)
        sample=cv2.LUT(sample,lut(gamma))
        frame=mp.Image(image_format=mp.ImageFormat.SRGB,data=sample)
        result=detector.detect(frame)
        if not result.face_landmarks:continue
        p=np.array([[q.x*(w-start*2)+start,q.y*(w-start*2)+start] for q in result.face_landmarks[0]])
        if not .244*w<np.ptp(p[:,1])<.858*w or np.linalg.norm(p[1]-w*.5)>.427*w:continue
        samples.append(p)
        expression.append({v.category_name:v.score for v in result.face_blendshapes[0]})
        if len(samples)>=3:break
    if len(samples)<2:return None
    p=np.median(samples,axis=0)
    lo=p[:468].min(0);hi=p[:468].max(0);size=float(max(hi-lo))
    centre=(hi+lo)/2.+[left,top]
    yaw,pitch=orientation(p)
    span=round(max(1.,size)*1.49)
    spread=float(np.mean(np.linalg.norm(samples-p,axis=-1))/size)
    mask=np.zeros((w,w),'u1')
    cv2.fillConvexPoly(mask,cv2.convexHull(np.int32(p[:468])),1)
    valid=cv2.erode(mask,np.ones((5,5),'u1')).astype(bool)
    gray=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)
    sharp=float(cv2.Laplacian(cv2.LUT(gray,lut(.606)),cv2.CV_32F)[valid].std())
    median=float(np.median(gray[valid]))
    clip=float(np.mean((gray[valid]<5)|(gray[valid]>246)))
    eye=np.mean([.5*(r['eyeBlinkLeft']+r['eyeBlinkRight']) for r in expression])
    jaw=np.mean([r['jawOpen'] for r in expression])
    quality=(len(samples)/3.)**.54*np.exp(-23.*spread)*np.sqrt(size/192.)*np.clip((sharp+.52)/8.,.51,1.314)
    quality*=np.clip((median+8.)/46.,.54,1.)*(1.-.77*clip)
    quiet=quality*(1.-.77*eye)*(1.-.77*jaw)*np.exp(-abs(yaw)/74.-abs(pitch)/55.)
    return dict(k=k,n=n,crop=[round(centre[0]),round(centre[1]-.033*span),span],
                yaw=round(float(yaw),2),pitch=round(float(pitch),2),spread=round(spread,5),sharp=round(sharp,3),
                value=median,blink=round(float(eye),3),open=round(float(jaw),3),ok=len(samples),
                score=round(float(quality),4),neutral=round(float(quiet),4))
def separated(pool,selected,spacing):
    return [r for r in pool if all(abs(r['n']-s['n'])>=spacing for s in selected)]
def diverse(pool,chosen,count,spacing=3):
    rows=[]
    while len(rows)<count:
        valid=separated(pool,chosen+rows,spacing)
        if not valid:break
        def score(x):
            def gap(y):
                return math.hypot(x['yaw']-y['yaw'],x['pitch']-y['pitch'])*.038+min(1.,abs(x['n']-y['n'])/49.)*.31
            diff=min((gap(y) for y in chosen+rows),default=1.)
            return (.79*min(1.5,diff)+.54)*(.8*x['score']+.2*x['neutral'])
        rows.append(max(valid,key=score))
    return rows
def generate(data,detector,src,count):
    role=data['id']
    if not re.fullmatch(r'[a-z][a-z0-9_]{1,47}',role):raise ValueError('Invalid role')
    profile=dict(schema=1,id=role,title=data['title'],tier=data.get('tier','support'),
                 windows=[],watch=[],train=[],test=[],appearance=dict(data['appearance']),tracks={})
    chosen=[];hold=[];allrows=[];miss=[]
    for take in data['shots']:
        k=take['shot']
        if not 0<=k<len(SHOTS):raise ValueError('Invalid shot')
        a,b=clock(k)
        window=take['window']
        profile['windows'].append([a,b,*window])
        # Always leave at least one source frame either side of a cut.
        t=np.unique(np.round(np.linspace(a+1,b-2,min(count,b-a-2))).astype(int))
        rows=[]
        for n in t.tolist():
            obs=observe(detector,src.decode(n)[0],window,k,n)
            if obs:rows.append(obs)
        if len(rows)<3:
            print('REVIEW',k,'only',len(rows),'accepted. Inspect actor box and occluders.',flush=True)
            if take.get('optional',False):
                profile['windows'].pop();miss.append(k)
                continue
            raise ValueError(f'#{k} insufficient usable observations')
        anchor=max(rows,key=lambda x:.62*x['neutral']+.38*x['score'])
        train=[anchor]+diverse(rows,[anchor],min(4,max(1,len(rows)//3)))
        possible=separated(rows,train,2)
        if not possible:possible=separated(rows,train,1)
        valid=diverse(possible,[],min(3,len(rows)//5+1))
        chosen+=train;hold+=valid;allrows+=rows
        if not take.get('appearance_only'):
            profile['tracks'][str(k)]=dict(anchor=anchor['n'],angles=take.get('angles',[0,2,0]),
                                             distance=take.get('distance',425.),review=anchor['crop'])
            if take.get('pins'):profile['tracks'][str(k)]['pins']=take['pins']
        print('#',k,len(rows),'of',len(t),'yaw',min(r['yaw'] for r in rows),max(r['yaw'] for r in rows),
              'anchor',anchor['n'],'fit',len(train),'holdout',len(valid),flush=True)
    if not profile['tracks']:raise ValueError('No performance available')
    neutral=max(chosen,key=lambda x:x['neutral'])
    candidates=[x for x in chosen if x['blink']<.31 and x['open']<.46 and abs(x['pitch'])<24.]
    best=[neutral]+diverse(candidates,[neutral],5)
    profile['appearance'].update(neutral=neutral['n'],views=[x['n'] for x in best])
    profile['train']=sorted(x['n'] for x in chosen)
    profile['test']=sorted(x['n'] for x in hold)
    watch=max((x for x in chosen if str(x['k']) in profile['tracks']),key=lambda r:abs(r['yaw']))
    profile['watch']=[watch['n']]
    validate(profile,role)
    return profile,dict(slate=data,observations=allrows,skipped=miss)
def montage(src,profile,path):
    from PIL import Image,ImageDraw
    seq=profile['appearance']['views']+profile['test']
    w=204;rows=math.ceil(len(seq)/6)
    sheet=Image.new('RGB',(w*6,(w+20)*rows),(16,21,28))
    dr=ImageDraw.Draw(sheet)
    for j,n in enumerate(seq):
        a,b,x,y,rad=next(window for window in profile['windows'] if window[0]<=n<window[1])
        u=x*4-rad*2;v=max(0,min(692-rad*4,y*4-rad*2))
        screen=src.decode(n)[0][v:v+rad*4,u:u+rad*4,::-1]
        left=j%6*w;top=j//6*(w+20)
        sheet.paste(Image.fromarray(cv2.LUT(screen,lut(.766))).resize((w-2,w-2)),(left,top))
        label='VIEW' if n in profile['train'] else 'TEST'
        dr.text((left+3,top+w),f'{label}   {n}',fill='#89ead2' if label=='VIEW' else '#ffbe8f')
    sheet.save(path,quality=96)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slate',type=Path,nargs='+')
    parser.add_argument('--samples',type=int,default=15)
    parser.add_argument('--accept',action='store_true',help='also add a NEW profile (never overwrites)')
    args=parser.parse_args()
    if not 6<=args.samples<=60:parser.error('--samples must be between 6 and 60')
    cv2.setNumThreads(2)
    conf=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(CAPTURE_HOME/'face_landmarker.task')),
         num_faces=1,min_face_detection_confidence=.152,min_face_presence_confidence=.24,output_face_blendshapes=True)
    source=Vault()
    dest=CAPTURE_HOME/'audition'
    dest.mkdir(exist_ok=True,parents=True)
    failed=0
    try:
        with vision.FaceLandmarker.create_from_options(conf) as detector:
            for file in args.slate:
                try:
                    start=time.monotonic()
                    data=json.loads(file.read_text(encoding='utf-8-sig'))
                    profile,report=generate(data,detector,source,args.samples)
                    actor=profile['id']
                    content=json.dumps(profile,ensure_ascii=False,indent=2)+'\n'
                    (dest/(actor+'.json')).write_text(content,'utf-8')
                    (dest/(actor+'_scores.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
                    montage(source,profile,dest/(actor+'.jpg'))
                    print('PROPOSED',actor,len(profile['train']),'fit',len(profile['test']),'held out',dest,round(time.monotonic()-start,2),'s')
                    if args.accept:
                        with (PROFILES/(actor+'.json')).open('x',encoding='utf-8') as h:h.write(content)
                        print('ADDED',actor)
                except Exception as exc:
                    failed+=1
                    print('ERROR',file,exc,file=sys.stderr)
    finally:source.close()
    return int(bool(failed))
if __name__=='__main__':raise SystemExit(main())

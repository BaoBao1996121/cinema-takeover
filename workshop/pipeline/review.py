"""Local quality control. No network, model API, or unbounded image dumps.

Separate hard failures (corrupt clocks, meshes, cross-role IDs) from human
review priorities (mismatch, weak iris evidence and oblique-camera stress).
Only a contact sheet and small JSON leave the private measurement directory.
"""
from pathlib import Path
import os,sys,json,time,math,wave,hashlib
import numpy as np,cv2
from PIL import Image,ImageDraw
from cast_profile import ACTOR,ASSETS,LOOK,TRAIN,TEST,TRACKS,PROFILE,STUDIO,ART,evidence,clock
from capture_detail import boxes
from vault import Vault
from portrait import Portrait
from acting import Take
from lookdev import PAPER,BRONZE,NUM,MINT,MUTED,WHITE,text,tag
SIZE=320
VIEW=32.
GATE=None
def verify(ok,msg):
    if not ok:raise ValueError(ACTOR+': '+msg)
def clock_and_topology(full=True):
    allowed={'expression':{20,51,52,53,54,55,56,57,58},'head':set(range(20,28)),'personal':{22,23,24}}
    report={}
    for key in ('head','expression','tunic','hands','chair','sleeves','trousers','roses','personal'):
        file=ASSETS/(key+'.npz')
        if not file.is_file() and key not in ('head','expression'):continue
        with np.load(file) as tab:
            v,f=tab['vertices'],tab['triangles']
            unique=np.unique(v[:,9])
            verify(v.shape[1]==12 and f.shape[1]==3 and np.isfinite(v).all(),'non-finite geometry '+key)
            verify(0<=f.min() and f.max()<len(v),'triangle index '+key)
            ids=set(map(int,unique))
            verify(np.all(unique==np.rint(unique)) and ids<=allowed.get(key,set(range(30,51))),'material collision in '+key+str(ids))
            verify(np.all(np.ptp(v[f,9],axis=1)==0),key+' contains mixed triangle IDs')
            if key=='expression':
                verify({20,51,52,53,54,55,56,57,58}<=ids,'missing ocular or oral surface')
                verify(len(tab['deltas'])==len(tab['channels']) and np.isfinite(tab['deltas']).all(),'invalid rig')
            report[key]={'triangles':int(len(f)),'vertices':int(len(v)),'materials':sorted(ids)}
    take=Take(ASSETS)
    verify(set(take.clips)==set(TRACKS),'inconsistent track metadata')
    frames=[];tracked=0
    for k in take.clips:
        start,end=clock(k)
        verify((start,end)==take.info[k],'track span '+str(k))
        for key in ('cams','head','params'):
            values=take.tracks[key+str(k)]
            verify(len(values)==end-start and np.isfinite(values).all(),key+str(k))
        with wave.open(str(ASSETS/f'voice{k}.wav'),'rb') as h:
            verify((h.getnframes(),h.getnchannels(),h.getsampwidth(),h.getframerate())==((end-start)*2000,2,2,48000),'sound span '+str(k))
        src=np.load(STUDIO/'acting'/f'performance{k:03d}.npz')
        observed=src['observations']
        verify(len(observed)==end-start and int(src['start'])==start,'capture span '+str(k))
        tracked+=int(np.sum(observed>0))
        frames+=list(range(start,end))
    verify(len(set(frames))==len(frames),'overlapping take data')
    if full:
        for name,topic in [('skin.rhs','skin'),('aperture.rhs','aperture')]:
            ref=json.loads(evidence(topic).read_text('utf8'))
            sign=hashlib.sha256((ASSETS/name).read_bytes()).hexdigest()
            verify(sign==ref['sha256'] and ref['frames']==len(frames),'bad digest in '+name)
        for name in ('aperture.npz','relight.npz'):
            with np.load(ASSETS/name) as p:
                verify(set(map(int,p['frame']))==set(frames) and len(p['frame'])==len(frames),'time map '+name)
                for key in p.files:verify(np.isfinite(p[key]).all(),'invalid auxiliary samples')
        refs=json.loads(evidence('observation').read_text())['observations']
        verify(set(map(int,refs))<=set(TRAIN) and not set(TRAIN)&set(TEST),'incorrect supplemental source')
    return report,frames,tracked,take

def crop_for(m):
    left=np.min(m[:468],axis=0)
    right=np.max(m[:468],axis=0)
    span=max(right-left)*1.464
    return (*((left+right)*.5+[0.,-.063*span]),span)
def reference(n,crop,dst,full=True):
    grid=np.indices((dst,dst),np.float32).transpose(1,2,0)[:,:,::-1]
    coords=(grid-(dst-1)*.5)*np.float32(crop[2]/dst)
    if not full:
        global GATE
        if GATE is None:GATE=Vault()
        frame=GATE.decode(n)[0]
        return cv2.remap(frame,np.float32(coords+crop[:2]-.5),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[:,:,::-1]
    pic=cv2.imread(str(STUDIO/'detail'/f'{n}.png'))
    if pic is None:raise FileNotFoundError(n)
    x,y,w=boxes(n)
    verify(pic.shape[:2]==(w,w),f'wrong native crop {n}')
    return cv2.remap(pic,np.float32((coords+crop[:2])*2.-[x,y]-.5),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[:,:,::-1]
def iris_probe(pixels,ids,lids):
    # IDs are actual visible surfaces after depth testing. Ignore closed lids
    # and near-zero projected areas. Low contrast is a review cue only.
    results=[]
    for j in (0,1):
        if lids[j]>.553:continue
        y,x=np.nonzero(ids==51+j)
        if len(x)<48 or np.ptp(x)<9 or np.ptp(y)<4:continue
        value=pixels[y,x,1].astype('f')
        med=float(np.median(value))
        dark=float(np.mean(value<min(59.,max(19.,med*.707))))
        spread=float(np.percentile(value,92)-np.percentile(value,5))
        relative=float(np.mean(np.maximum(0.,31.-value)))
        risk=max(.0,.19-dark)*max(.0,min(1.,(med-30.)/22.))
        if spread<11. and med>38.:risk+=.06
        results.append([round(risk,5),j,round(dark,4),round(med,2),round(spread,2)])
    return max(results,default=[0.,-1,0.,0.,0.])
def closest_angle(t,p,az):
    return t.face_cam(p,az,3.25,26.1,focus=(0.,-.428,-2.279))
def sample(p,t,n,land,full):
    t.apply(p,n)
    crop=crop_for(land)
    target=reference(n,crop,p.w,full)
    if full:
        for bank in (p.skin,p.skin.lids):
            verify(bank.available and bank.tags[0]==n,'bad texture clock '+str(n))
    film=p.render(t.matched(p,crop),measure=True)
    refmask=film[:,:,3]
    verify(np.sum(refmask==20)>900,'face missing '+str(n))
    exposure=0.;detail=0.;p90=0.;signed=0.
    if target is not None:
        valid=cv2.erode(np.uint8(refmask==20),np.ones((5,5),'u1')).astype(bool)
        # Only measured facial samples, before lens filtering or background.
        rgb=film[:,:,:3].astype('f')
        err=np.mean(np.abs(rgb-target),axis=2)
        exposure=float(np.mean(err[valid]))
        p90=float(np.percentile(err[valid],90))
        signed=float(np.mean((rgb-target)[valid]))
        brightness=float(np.mean(target[valid]))
        shaded=float(np.mean(rgb[valid]))
        delta=cv2.GaussianBlur(err,(0,0),4.1)
        detail=float(np.percentile(delta[valid],95))
    risks=[]
    for camera in (0.,VIEW,-VIEW):
        view=film if not camera else p.render(closest_angle(t,p,camera),measure=True)
        ids=view[:,:,3]
        verify(np.sum(ids==20)>885,'oblique face missing '+str(n))
        outcome=iris_probe(view[:,:,:3],ids,t.values[:2])
        risks.append([outcome[0],camera,*outcome[1:]])
    worst=max(risks)
    return dict(n=n,k=t.current,mae=round(exposure,3),p90=round(p90,3),patch=round(detail,3),
                bias=round(signed,3),reference=round(brightness,2),surface=round(shaded,2),iris=worst,checked_eyes=sum(r[2]>=0 for r in risks))

def reduce_frames(records):
    table={row['n']:row for row in records}
    chosen=[]
    def add(n,why):
        if n in table and all(abs(n-j)>3 for j,_ in chosen):chosen.append((n,why))
    for n in PROFILE.get('watch',[]):add(n,'指定复查角度')
    inferred=[r for r in records if r['method']!='direct']
    if inferred:
        row=max(inferred,key=lambda r:(r['gap'],r['patch']))
        add(row['n'],'长侧脸 · 辅助拟合' if row['method']=='guide' else '直接跟踪缺失')
    for i,r in enumerate(records):
        prior=records[max(i-1,0)]
        adjacent=prior['k']==r['k'] and prior['n']+1==r['n']
        r['change']=round(abs(r['bias']-prior['bias']),3) if adjacent else 0.
        r['ref_step']=round(r['reference']-prior['reference'],2) if adjacent else 0.
        r['surface_step']=round(r['surface']-prior['surface'],2) if adjacent else 0.
        r['light_change']=abs(r['ref_step'])>9. and r['ref_step']*r['surface_step']>0.
        r['near_occluder']=ACTOR=='crew01' and r['k']==37
        r['reason_detail']=[]
        if r['near_occluder']:r['reason_detail'].append('原机位有座椅遮挡')
        if r['light_change']:r['reason_detail'].append('片源与渲染同步明暗变化')
        if r['method']!='direct':r['reason_detail'].append('部分动作依赖推断')
        if r['iris'][0]>.076:r['reason_detail'].append('虹膜对比度偏低')
    # Mark the neighbourhood of a flash, even if this exact sample sits at
    # its peak. Do not remove it from the budget or excuse a bad render.
    for r in records:
        r['near_flash']=any(table.get(n,{}).get('light_change') and table[n]['k']==r['k'] for n in range(r['n']-3,r['n']+4))
        if r['near_flash'] and not r['light_change']:r['reason_detail'].append('邻近片源亮度变化')
    for key,reason in [('iris','眼部对比'),('patch','局部色差'),('change','帧间变化'),('mae','肤色差异')]:
        get=lambda r: max(0.,r[key][0]-.076) if key=='iris' else r[key]
        ranking=sorted(records,key=get,reverse=True)
        for row in ranking:
            if not get(row)>0:break
            if len(chosen)>=4:break
            if all(abs(j-row['n'])>5 for j,_ in chosen):
                add(row['n'],reason)
                break
    if not chosen:add(records[0]['n'],'抽样')
    return chosen[:4]
def present(rows,p,t,points,dest,full,lookup):
    w=SIZE
    board=Image.new('RGB',(4*(w+6)+50,len(rows)*(w+44)+203),PAPER)
    d=ImageDraw.Draw(board)
    tag(d,board.width,'入画    /    '+PROFILE['title'],'自动复查    ·    '+str(len(rows))+' 帧')
    for j,caption in enumerate(['片源参考','相同机位','右前方 32°','左前方 32°']):
        text(d,32+j*(w+6),122,caption,21,BRONZE if not j else MINT)
    for i,(n,why) in enumerate(rows):
        t.apply(p,n)
        crop=crop_for(points[n])
        shot=p.render(t.matched(p,crop),4)
        ref=reference(n,crop,w,full)
        im=[ref,shot]+[p.render(closest_angle(t,p,j),4) for j in (VIEW,-VIEW)]
        y=149+i*(w+44)
        for j,image in enumerate(im):board.paste(Image.fromarray(image),(28+j*(w+6),y))
        r=lookup[n]
        extra='   ·   '.join(r['reason_detail'])
        text(d,31,y+w+21,'#'+str(n)+'    /    '+why,18,NUM,'m')
        if extra:text(d,28+w+9,y+w+21,extra,17,BRONZE,'m')
    text(d,31,board.height-25,'优先复查样本，包含推断视角。它们不代表整段平均质量，也不代表一定有错。',17,MUTED,'m')
    board.save(dest,quality=97,subsampling=0)
def main():
    full='--economy' not in sys.argv
    t0=time.monotonic()
    cv2.setNumThreads(2)
    models,frames,direct,t=clock_and_topology(full)
    p=Portrait(SIZE,SIZE,False,True,ASSETS,detail=full)
    if full:
        verify(p.skin and p.skin.lids and p.contacts and p.tint,'missing high detail asset')
        verify(set(p.skin.rows)==set(frames),'UV samples not on performance clock')
    data=[];points={}
    subset={int(x) for x in sys.argv if x.isdecimal()}
    for k in t.clips:
        src=np.load(STUDIO/'acting'/f'performance{k:03d}.npz')
        raw=src['points'][:,:,:2]
        direct_rows=np.flatnonzero(src['observations']>0)
        assist=src['guide'] if 'guide' in src else np.zeros(len(raw))
        a,b=clock(k)
        for i,n in enumerate(range(a,b)):
            if subset and n not in subset:continue
            points[n]=raw[i]
            result=sample(p,t,n,raw[i],full)
            result['method']='direct' if src['observations'][i] else 'guide' if assist[i] else 'flow'
            result['gap']=int(np.min(np.abs(direct_rows-i))) if len(direct_rows) else len(raw)
            data.append(result)
        print(ACTOR,k,'probed',len(data),round(time.monotonic()-t0,2),flush=True)
    if not subset:verify(len(data)==len(frames),'incomplete render')
    elif not data:raise ValueError('no such sample in track')
    chosen=reduce_frames(data)
    report={'schema':2,'role':ACTOR,'tier':'hero' if full else 'support','total':len(data),'direct':direct,
            'views_checked':3*len(data),'graded':{m:sum(x['method']==m for x in data) for m in ('direct','guide','flow')},
            'illumination_steps':sum(bool(x['light_change']) for x in data),'worst_gap':max(x['gap'] for x in data),'mesh':models,'render_scope':'head, neck and worn equipment, pre-lens in isolation. No seat or costume. Reference occlusions can raise errors.',
            'metric':'Skin-only pre-lens absolute RGB differences in 8-bit values, using the same clock as the source. The reference also informs dynamic material, not a held-out measure.',
            'notes':'Iris contrast and temporal change only sort the human review queue. No resemblance percentage.',
            'iris_review_count':sum(r['iris'][0]>.076 for r in data),
            'review':[dict(reason=why,**next(r for r in data if r['n']==n)) for n,why in chosen]}
    for key in ['mae','p90','change','patch']:
        values=np.array([r[key] for r in data])
        report[key]={'median':round(float(np.median(values)),3),'p95':round(float(np.percentile(values,95)),3),'max':round(float(values.max()),3)}
    dest=evidence('checks') if not subset else ART/'quick-check.json'
    dense=ART/('samples.json' if not subset else 'quick-samples.json')
    dense.write_text(json.dumps(data,separators=(',',':'))+'\n')
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if not p.others:
        for name in ('tunic','sleeves','trousers','chair','roses','hands'):
            if (ASSETS/(name+'.npz')).is_file():p.insert(name)
        if (ASSETS/'costume.png').is_file():
            from portrait import atlas
            p.fabric=atlas('costume',ASSETS)
    present(chosen,p,t,points,dest.with_suffix('.jpg'),full,{x['n']:x for x in data})
    if GATE is not None:GATE.close()
    print('PASS',len(data),'frames',report['views_checked'],'views',report['iris_review_count'],'iris review','RGB',report['mae'],round(time.monotonic()-t0,2),flush=True)
if __name__=='__main__':main()

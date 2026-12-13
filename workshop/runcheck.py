"""Exercise the shipping renderer and native event handlers without stealing focus.
The device-clock probe sends silence only. No microphone or volume API is used.
"""
from pathlib import Path
import hashlib,json,time
import numpy as np
from PIL import Image
import gpu as g
from cutlist import FPS,ROOT,Edit,EXTERIORS

def stats(xs):
    a=np.asarray(xs)
    return dict(count=len(xs),mean=round(float(a.mean()),3),
                maximum=round(float(a.max()),3),over_41ms=int((a>1000./FPS).sum()),
                **{f'p{p}':round(float(np.percentile(a,p)),3) for p in (50,90,95,99)})
def test_pcm(st):
    v=st.voice
    assert len(v.wav[0])==st.edit.length*8000
    info=json.loads((ROOT/'evidence'/'mix.json').read_text('utf8'))
    assert hashlib.sha256((ROOT/'asset'/'voice0.wav').read_bytes()).hexdigest()==info['sha256']
    assert info['edit']==Edit('extended').audit()
    for a in st.edit.rails:
        assert len(v.wav[a.shot])==a.length*8000
        raw=v.wav[0][a.at*8000:a.until*8000]
        assert raw[2800:-2800]==v.wav[a.shot][2800:-2800]
    out=dict(samples=len(v.wav[0])//4,verified=True,available=v.can_play(),silent_device=False)
    if out['available']:
        v.wav[-2]=bytes(8000*13)
        try:
            start=time.perf_counter()
            assert v.play(-2,3.5)
            history=[]
            while time.perf_counter()-start<1.35:
                val=v.clock()
                if val is not None:
                    history.append(val)
                    if val>=13.-1.e-7:break
                time.sleep(.004)
            assert len(history)>2 and history[0]>=3.5 and min(np.diff(history))>=0 and history[-1]==13.
            out.update(silent_device=True,played_samples=19000,wall=round(time.perf_counter()-start,4))
        finally:v.stop();v.wav.pop(-2)
    return out
def check(st,s,ops,args,startup,opt_samples):
    out=args.shots
    if out:out.mkdir(exist_ok=True,parents=True)
    def grab(tag=None,ss=1,force=False):
        s.render(st,ss,force)
        img=s.out.read()
        assert img.std()>5 and img.max()>51,(tag,st.frame)
        if tag and out:Image.fromarray(img).save(out/(tag+'.jpg'),quality=96,subsampling=0)
        return img
    def key(k):
        ops.packet(256,k,0);ops.packet(257,k,0)
    def mouse(code,x,y,flag=0):
        l,t,a,b=ops.rect
        pos=(round(t+y*b/900.)<<16)+round(l+x*a/1600.)
        ops.packet(code,flag,pos)
    def click(x,y):
        mouse(513,x,y,1);mouse(514,x,y)
    edit=st.edit
    data={'gpu':g.GetString(0x1F01).decode(),'gl':g.GetString(0x1F02).decode(),
          'startup_s':round(startup,3),'edit':edit.audit(),'audio':test_pcm(st),
          'native_width':s.w,'native_height':s.h,'picture':[st.stages.w,st.stages.h]}
    print('audio',data['audio'],flush=True)
    assert st.frame==0 and st.playing
    first=grab('entry')
    click(73,840);assert not st.playing
    # An idle hover must never seek, move the lens or refresh the scene.
    before=st.revision
    for q in edit.rails:
        x=51.+1498.*(q.at+.51*q.length)/(edit.length-1.)
        mouse(512,x,775)
        assert st.preview()[0]==q.shot and st.frame==0 and before==st.revision
    grab('preview')
    mouse(512,794,840);assert st.preview() is None
    click(794,840);assert st.free and st.lens.pick==0
    for j in range(6):
        mouse(512,634+44*j,840)
        click(634+44*j,840)
        assert st.lens.pick==j and st.free and not st.playing and st.frame==0
    grab('viewpoints')
    click(1240,70);assert not st.free and st.frame==0
    mouse(512,761,428)
    data['hud']={'hover_cues':len(edit.rails),'mouse_views':6,'seek_on_hover':False}
    click(1469,80);assert st.help
    grab('help')
    key(27);assert not st.help and not st.quit
    key(191);assert st.help
    click(630,430);assert not st.help and not st.playing
    mouse(513,153,777,1);assert st.scrubbing
    mouse(512,1553,775,1);mouse(514,1553,775)
    assert not st.scrubbing and st.frame==edit.length-1
    key(39);assert st.frame==0
    key(37);assert st.frame==edit.length-1
    key(36);assert st.frame==0
    click(760,412);assert st.playing
    key(84);st.tick(.5);assert st.frame==6 and st.speed==.5
    key(84);key(84);assert st.speed==1.
    key(76);st.tick(edit.rails[0].length/24.);assert st.frame==6
    key(76);key(191);assert not st.playing
    key(191);assert st.playing
    key(38);assert st.k==edit.shots[-1]
    key(40);assert st.k==edit.shots[0]
    click(1240,70);assert st.free
    st.tick(.17);assert st.frame==4
    click(1240,70);assert not st.free and st.frame==4
    key(32);assert not st.playing
    key(72);assert not st.show
    if 39 in edit.shots:
        st.jump(edit.locate(29839));assert st.captions==2
        a=grab('bilingual')
        key(66);assert st.captions==0
        b=grab('clean')
        key(66);assert st.captions==1
        c=grab('chinese')
        assert ((a!=b).sum()>3000 and (c!=b).sum()>3000 and (c!=a).sum()>3000)
        key(72);click(949,840);assert st.captions==2
        key(72);assert not st.show
        assert np.array_equal(a,grab())
        key(9);assert np.array_equal(a,grab())
        key(9);key(36)
        data['captions']={'modes':3,'pixel_equal_on_detach':True}
    delta=[];roam=[];cells=0
    for cue in edit.rails:
        mid=cue.at+cue.length//2
        st.jump(mid)
        k=cue.shot
        assert st.k==k and st.source==cue.start+cue.length//2
        n=2 if out else 1
        p=grab(f'film{k}',n)
        key(9);assert st.free
        q=grab(None,n)
        err=int(np.max(np.abs(q.astype('i')-p)))
        assert err==0,(k,err)
        delta.append(err)
        if st.air:
            xyz=st.lens.eye.copy();height=st.lens.world.h
            key(71);assert not st.lens.anchored
            st.jump(mid+1)
            assert abs(st.lens.eye[2]+st.lens.world.h-xyz[2]-height)<1.e-4,(k,st.lens.eye,xyz,height)
            st.jump(mid);key(71)
        ops.packet(256,87,0)
        old=st.lens.eye.copy()
        for _ in range(5):st.tick(1./60.)
        ops.packet(257,87,0)
        assert np.linalg.norm(st.lens.eye-old)>.003
        mouse(513,641,508,1);mouse(512,785,537,1);mouse(514,785,537)
        mouse(516,813,451,2);mouse(512,840,431,2);mouse(517,840,431)
        ops.packet(522,120<<16,0)
        st.zoom(.42,True)
        assert st.free and st.lens.moved and st.frame==mid and not st.playing
        r=grab()
        diff=float(np.abs(r.astype('i')-p).mean())
        assert diff>.74,(k,diff)
        roam.append(round(diff,3))
        key(9);assert not st.free and st.frame==mid
        t=grab(None,n)
        assert np.array_equal(p,t),(k,np.abs(t.astype(int)-p).max())
        if k in (10,15,39,45,46) or not args.quick:
            key(86);q=grab(f'clay{k}',n)
            assert np.abs(q.astype('i')-p).mean()>1.
            key(86)
        for j in range(6):
            key(49+j)
            assert not st.lens.world.test(st.lens.eye),(k,j,st.lens.eye)
            if j==0 or (out and k in (10,15,45)):
                grab(f'place{k}-{j}',2 if out else 1)
            cells+=1
        key(9);assert not st.free
    print('PASS',len(delta),'film/free/film transitions, max pixel change',max(delta),'locations',cells,flush=True)
    data['switch']={'max_delta':delta,'moved_delta_mean':roam,'presets':cells}
    data['controls']='passed'
    key(36);key(72);assert not st.playing and st.hud
    st.hover=None;st.probe=None
    if s.budget.reduced is not None:
        # Exercise the slow-frame path without running other workloads.
        # This is separate from the two timed playbacks below.
        cue=next(c for c in edit.rails if c.stage=='cabin')
        st.jump(cue.at+3)
        base=grab()
        key(32);assert st.playing
        for j in range(2):s.budget.observe(st,38.)
        s.render(st,1,True);g.Finish()
        assert s.budget.used and st.stages.room.w==1920
        assert s.texture is s.budget.reduced['out'].col
        assert g.GetError()==0
        key(32);assert not st.playing
        restored=grab()
        assert not s.budget.used and s.texture is st.stages.room.out.col
        assert np.array_equal(restored,base)
        key(32)
        s.render(st,1,True)
        for j in range(36):s.budget.observe(st,17.)
        assert not s.budget.armed
        key(32);key(36)
        data['resolution_test']=dict(slow_ms=38.,reduced_width=1280,restored_width=1920,
                                     pause_pixels_equal=True,full_after_calm=True)
    key(32)
    schedule=range(0,edit.length,11) if args.quick else range(edit.length)
    batches={};cost=[];late=[];renders=0;glitches=0
    t0=time.perf_counter()
    st.last_ui=t0
    for f in schedule:
        then=time.perf_counter()
        if f:
            if args.quick:st.jump(f)
            else:st.tick(1./24.)
        assert st.frame==f and edit.locate(st.source)==f,(f,st.frame)
        ss=opt_samples(st,args.eco)
        s.render(st,ss)
        g.Finish()
        elapsed=1000*(time.perf_counter()-then)
        if elapsed>1000/FPS:late.append([int(st.source),round(elapsed,3)])
        cost.append(elapsed)
        batches.setdefault(st.k,[]).append(elapsed)
        renders+=ss
        if not st.air:
            for actor in st.stages.room.cast.values():
                if not actor.active or not actor.near_face:continue
                skin=actor.skin
                assert skin.available
                if 'surface' in actor.q:
                    n,h,u=actor.q['surface']
                    assert skin.tags[0]==n and (h==n or skin.tags[1]==h)
                    assert abs(skin.cursor-(u if h!=n else 0.))<1.e-6
                else:
                    assert int(actor.q['source'])==skin.tags[0] and skin.cursor==0.
                if skin.lids:
                    assert skin.lids.tags==skin.tags and skin.lids.cursor==skin.cursor
        if g.GetError():glitches+=1
    data['render']={'by_shot':{k:stats(v) for k,v in batches.items()},
                    'all':stats(cost),'frames':len(cost),'samples':renders,'late':late,
                    'gl_errors':glitches,'scope':'set time, prepare, live 3D, overlay, glFinish; hidden; no compositor, device playback or vsync'}
    assert not glitches
    if not args.quick:
        st.tick(1./24.);assert st.frame==0 and st.playing
    print('render',data['render']['all'],'subsamples',renders,flush=True)
    if getattr(args,'paced',False):
        data['playback']=clock_test(st,s,ops)
    if args.report:
        args.report.parent.mkdir(exist_ok=True,parents=True)
        args.report.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8')
    return data

def clock_test(st,s,ops):
    """Real pacing with a hidden native swap chain. Never play audible PCM."""
    results={}
    # Create the hidden window's swap chain before starting the audio
    # clock, as the splash screen does in the visible process.
    a=time.perf_counter()
    ops.poll()
    s.render(st,s.film_samples(st));s.present(ops.width,ops.height);g.Finish()
    print('native surface primed',int((time.perf_counter()-a)*1000),'ms',ops.width,ops.height,flush=True)
    st.suspend()
    st.hud=True;st.hover=None;st.repeat=False
    saved=st.voice.wav;st.voice.wav={k:bytes(len(d)) for k,d in saved.items()}
    try:
        for sound in (True,False):
            if sound and not st.voice.can_play():continue
            tag='silent_pcm' if sound else 'muted'
            ops.poll()
            st.jump(0)
            st.playing=True;st.sound=sound
            st.sync()
            start=prev=time.perf_counter()
            assert st.sound==sound
            st.last_ui=time.monotonic()+1.8
            last=-1;rows=[];errors=0
            base=s.budget.count;visits=s.budget.seen
            while True:
                paint=ops.poll()
                now=time.perf_counter()
                if now>start+st.edit.length/FPS+2:raise RuntimeError('playback clock timed out')
                st.tick(now-prev);prev=now
                assert st.sound==sound
                if st.frame<last:break
                if st.frame==last and not paint:
                    time.sleep(.0015)
                    continue
                s.render(st,s.film_samples(st))
                s.present(ops.width,ops.height)
                g.Finish()
                end=time.perf_counter()
                s.budget.observe(st,1000.*(end-now))
                if g.GetError():errors+=1
                rows.append((st.frame,int(st.source),(now-start)*1000,(end-now)*1000,(end-start)*1000))
                last=st.frame
            elapsed=time.perf_counter()-start
            st.suspend();st.sound=False
            coverage=set(a[0] for a in rows)
            skipped=sorted(set(range(st.edit.length))-coverage)
            x=np.array(rows)
            late=[(a[0],a[1],round(a[3],2)) for a in rows if a[3]>1000./FPS]
            output=dict(count=len(rows),unique=len(coverage),missed=skipped,gl_errors=errors,
                         late=late,render=stats(x[:,3]),elapsed=round(elapsed,4),
                         scope='native windows hidden swap, wall clock including present + glFinish, silence only')
            output.update(cabin_frames=s.budget.seen-visits,reduced_1280=s.budget.count-base)
            results[tag]=output
            print(tag,output,flush=True)
            assert not errors
    finally:
        st.suspend();st.sound=False;st.voice.wav=saved
    return results

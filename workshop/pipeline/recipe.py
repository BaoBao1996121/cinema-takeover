"""One-command, local-only actor build. Progressive, content-addressed steps.

Use Cast.cmd --plan for a read-only overview. Daily runs use cached file
hashes after size / modification time checks. --verify rehashes the products.
No agent, cloud job, web service, API key or paid inference is required.
"""
from pathlib import Path
import argparse,hashlib,sys,time,os,json,subprocess,datetime,shutil,contextlib
from dataclasses import dataclass

PIPE=Path(__file__).resolve().parent
ROOT=PIPE.parent
sys.path.insert(0,str(ROOT))
DEFAULT=ROOT/'outputs'/'bake'
if DEFAULT.is_dir():os.environ.setdefault('RUHUA_CACHE',str(DEFAULT))
from cast_profile import read,clock,CAPTURE_HOME,PROFILES
from proof import CACHE,movie
from vault import SHA,LIB

VERSION=1
STATE=CACHE/'cast-build'
EVIDENCE=ROOT/'evidence'
PRIMARY=Path(sys.executable)
TRACKER=Path(os.getenv('RUHUA_TRACKER',CAPTURE_HOME/'Scripts'/'python.exe'))
TASK_SHA='64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff'
OBJ_SHA='8bac80443397e113f41a8b565ea72c59390bc031d9defab289dba7bc0c54e618'
def digest(b):return hashlib.sha256(b).hexdigest()
def signature(d):return digest(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def write_info(file,value):
    file.parent.mkdir(parents=True,exist_ok=True)
    tmp=file.with_suffix('.writing')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(file)
def read_info(file):
    if not file.exists():return {}
    return json.loads(file.read_text('utf-8-sig'))
def now():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def pathkey(p):
    for root,prefix in ((ROOT,'repo'),(CAPTURE_HOME,'capture'),(CACHE,'cache'),(LIB,'library')):
        if p.is_relative_to(root):return prefix+'/'+p.relative_to(root).as_posix()
    return str(p)
class Files:
    def __init__(self,state,strict):
        self.known=dict(state.get('files',{}))
        self.strict=strict
        self.seen={}
    def hash(self,p,redo=False):
        p=Path(p)
        k=pathkey(p)
        if not p.is_file():return None
        s=p.stat()
        old=self.known.get(k)
        tag=[s.st_size,s.st_mtime_ns]
        if not redo and ((not self.strict and old and old[:2]==tag) or self.seen.get(k)==tag):
            return old[2]
        with p.open('rb') as h:value=hashlib.file_digest(h,'sha256').hexdigest()
        self.known[k]=tag+[value];self.seen[k]=tag
        return value
    def manifest(self,files,redo=False):
        result={}
        for p in files:
            value=self.hash(p,redo)
            if not value:return None
            result[pathkey(p)]=value
        return signature(result)
@dataclass
class Task:
    key:str
    command:list
    needs:list
    source:list
    products:list
    args:object
    on_capture:bool=False
    def line(self):return [str(TRACKER if self.on_capture else PRIMARY),'-B',str(PIPE/self.command[0])]+self.command[1:]
def tasks(actor,tier):
    profile,cases=read(actor)
    root=CAPTURE_HOME if actor=='crew01' else CAPTURE_HOME/'people'/actor
    stage=root/'stage'
    data=ROOT/'asset'/actor
    report=lambda suffix:[EVIDENCE/(actor+'_'+s) for s in suffix.split()]
    product=lambda names:[data/n for n in names.split()]
    jobs=[]
    def put(key,command,deps,modules,targets,inputs=None,detector=False,extra=()):
        cmd=command.split()
        deps=deps.split()
        src=[PIPE/cmd[0]]+[PIPE/(m+'.py') if not m.startswith('@') else ROOT/(m[1:] if '.' in m else m[1:]+'.py') for m in modules.split()]+list(extra)
        jobs.append(Task(key,cmd,deps,src,targets,inputs,detector))
    train=profile['train'];test=profile['test'];ids=train+test
    clips=list(map(int,profile['tracks']))
    intervals=[clock(k) for k in clips]
    frames=[n for a,b in intervals for n in range(a,b)]
    windows=[(k,*clock(k),cases[clock(k)[0]]) for k in clips]
    landmark=[stage/f'land{n}.npz' for n in ids]+[stage/f'crop{n}.png' for n in ids]
    native=[root/'detail'/f'{n}.png' for n in frames]+[root/'detail'/f'pts-{k:03d}.txt' for k in clips]
    capture=[root/'acting'/f'performance{k:03d}.npz' for k in clips]
    drift=[root/'acting'/f'drift{k:03d}.npy' for k in clips]
    look=profile['appearance']
    drop=look.get('collar_drop',0.)
    if not isinstance(drop,(int,float)) or not -.5<=drop<=6.5:raise ValueError('invalid collar shift in centimetres')
    likeness={k:v for k,v in look.items() if k not in ('collar_drop','rest_pose')}
    core='proof cast_profile'
    put('pick','facial.py --collect --capture-only --force --refresh-crops','','proof',landmark,
        [(n,cases[n]) for n in ids],True,[CAPTURE_HOME/'face_landmarker.task'])
    put('shape','facial.py','pick',core,[stage/'fit.npz'],[train,test],False,[CAPTURE_HOME/'base.obj'])
    put('holdout','cast_measure.py --numbers','shape','facial',report('landmarks.json'),[train,test,look['views']])
    guides={k:t['pins'] for k,t in profile['tracks'].items() if t.get('pins')}
    put('track','crew_capture.py --force','shape' if guides else '','facial profile_track @vault @monitor',capture,[windows,guides],True,[CAPTURE_HOME/'face_landmarker.task'])
    put('cameras','seat_survey.py','shape','facial',report('camera.json'),profile['tracks'])
    put('head','headform.py','shape','cervical identity facial'+{'coils':' grooms','crop':' shear','short-part':' parted'}.get(look['cut'],''),product('head.npz portrait.png')+
        ([] if actor=='crew01' else report('appearance.json')),likeness)
    put('rig','expression.py','shape','headform',product('expression.npz'))
    put('act','motion_solve.py --follow','shape cameras track','expression facial headform seat_survey @vault',
        product('acting.npz')+report('acting.json')+drift,profile['tracks'])
    put('neck','neck_audit.py','head rig act','cervical headform',report('neck.json'))
    put('sound','dialogue_sound.py','act','proof',[data/f'voice{k}.wav' for k in clips],intervals)
    if tier=='hero':
        put('crops','capture_detail.py --force','','proof',native,windows)
        put('skin','dermis.py','shape act track head crops','headform expression capture_detail motion_solve',product('skin.rhs relight.npz')+report('skin.json'),None)
        put('aperture','photometry.py','shape track act rig crops','headform expression dermis capture_detail',product('aperture.rhs aperture.npz')+report('aperture.json'))
        put('angles','observation.py','shape head','identity headform expression dermis',product('observation.png')+report('observation.json'),[look['views'],look.get('neutral'),train])
        put('contact','facial_detail.py','shape','headform expression',product('contact.png'),likeness)
    put('seat','flightseat.py','shape','craftwear headform',product('chair.npz'))
    wear=''
    if look.get('wardrobe') in ('flight','bouquet'):
        put('suit','wardrobe.py','shape','craftwear headform proof',product('costume.png tunic.npz'),[look['wardrobe'],look.get('collar_drop',0.)])
        wear=' suit'
    if look.get('wardrobe')=='bouquet':
        put('pose','seated.py','shape','craftwear headform',product('sleeves.npz trousers.npz'),look.get('wardrobe'))
        put('flowers','florist.py','shape','craftwear handshape headform seated',product('hands.npz roses.npz'))
        wear=' suit pose flowers'
    ward=look.get('wardrobe')
    if ward=='flotation':
        put('vest','lifevest.py','shape','craftwear headform seated wardrobe proof',product('tunic.npz costume.png trousers.npz'),ward)
        wear=' vest'
    if ward in ('flotation','flight'):
        tags=['','_point','_held','_grab'] if ward=='flotation' else ['','_raise']
        parts=[data/(key+tag+'.npz') for key in ('sleeves','hands') for tag in tags]
        if ward=='flight':parts+=product('trousers.npz')
        put('gesture','gestures.py','shape vest' if ward=='flotation' else 'shape','craftwear seated florist handshape headform identity seat_contact',parts+report('contact_fit.json'),[ward,look['views'],look.get('rest_pose')])
        wear+=' gesture'
        # Arm motion is independent of face capture. Re-bake it only if the
        # associated wrist / finger definitions or final mesh change.
        if actor in ('crew02','crew03') or look.get('arm_track'):
            put('reach','timedhands.py','gesture','gestures seated florist handshape craftwear headform seat_contact',product('transition.npz'),[ward,look.get('rest_pose')])
            wear+=' reach'
    if look.get('eyewear'):
        put('details','signature.py','head','craftwear headform',product('personal.npz'),likeness)
        wear+=' details'
    native=' skin aperture angles contact' if tier=='hero' else ''
    put('review','review.py'+(' --economy' if tier!='hero' else ''),'shape head rig act track cameras neck sound holdout seat'+wear+native,
        'lookdev capture_detail @acting @skin_tiles @portrait @gpu @vault @cast.frag @cast.vert',report('checks.json checks.jpg')+[stage/'samples.json'],
        [profile.get('watch',[]),profile['title'],tier])
    put('groom','groom_check.py'+(' --economy' if tier!='hero' else ''),
        'shape head rig act track'+native+(' details' if look.get('eyewear') else ''),
        'review lookdev capture_detail @acting @skin_tiles @portrait @gpu @vault @cast.frag @cast.vert',
        report('groom.json groom.jpg'),[profile.get('groom_review',[]),profile.get('groom_traces',{}),train,test,profile['title'],tier])
    return jobs


@contextlib.contextmanager
def lock(folder):
    import msvcrt
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'build.lock').open('a+b') as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('This actor is already building. Retry after that build finishes.')
        try:yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def context(actor):
    env=dict(os.environ)
    env.update(RUHUA_CAST=actor,RUHUA_FACE=str(CAPTURE_HOME),RUHUA_CACHE=str(CACHE),
               PYTHONPATH=os.pathsep.join((str(ROOT),str(PIPE))),PYTHONIOENCODING='utf-8',
               OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    return env
def environment(files,plan):
    # The film must match the same source clock as the workstation library.
    paths=[(CAPTURE_HOME/'base.obj',OBJ_SHA),(CAPTURE_HOME/'face_landmarker.task',TASK_SHA)]
    for path,expected in paths:
        if files.hash(path)!=expected:raise ValueError('Missing or wrong input: '+str(path))
    for bin in [PRIMARY,TRACKER]:
        if not bin.is_file():raise FileNotFoundError(bin)
    film=movie()
    if not film.is_file():raise FileNotFoundError(film)
    if not plan and files.hash(film)!=SHA:raise ValueError('Selected film does not match the shot and frame library')
    atlas=LIB/'gates.rhf'
    meta=LIB/'gates.json'
    size=atlas.stat()
    return {'film':SHA,'library':[files.hash(meta),size.st_size,size.st_mtime_ns],
            'processor':files.hash(PRIMARY),'detector':files.hash(TRACKER),
            'profile_parser':files.hash(PIPE/'cast_profile.py')}
def run(actor,args):
    begin=time.monotonic()
    root=STATE/actor
    current=root/'state.json'
    state=read_info(current)
    if state.get('schema')!=VERSION:state={'schema':VERSION,'steps':{}}
    files=Files(state,args.verify or args.deep)
    plan=args.plan or args.verify
    env=context(actor)
    tier=args.tier or read(actor)[0].get('tier','hero')
    if tier not in ('hero','support'):raise ValueError('Invalid tier')
    steps=tasks(actor,tier)
    flow=environment(files,args.plan)
    stamps={}
    face_patch=None
    requested=set(args.force or ())
    unknown=requested-{s.key for s in steps}
    if unknown:raise ValueError('Unknown step '+str(unknown))
    report={'role':actor,'tier':tier,'started':now(),'steps':[],'build':0,'cached':0,'status':'pending'}
    if not plan:
        (ROOT/'asset'/actor).mkdir(parents=True,exist_ok=True)
        (root/'logs').mkdir(exist_ok=True,parents=True)
        EVIDENCE.mkdir(parents=True,exist_ok=True)
    for j,task in enumerate(steps):
        key=task.key
        t0=time.monotonic()
        inputs=files.manifest(task.source)
        if not inputs:raise FileNotFoundError(next(p for p in task.source if not p.is_file()))
        deps={k:stamps[k] for k in task.needs}
        if key in ('skin','angles') and deps.get('head')!='pending':
            # The two photometric solvers read just the upper-left face
            # atlas. A haircut changes the vertex buffer or the hair texels
            # but not the face. Hash exactly the pixel region they sample.
            if face_patch is None:
                portrait=ROOT/'asset'/actor/'portrait.png'
                whole=files.hash(portrait)
                previous=state.get('photometry_reference',{})
                if previous.get('image')==whole and not (args.verify or args.deep or args.rebuild):
                    face_patch=previous.get('face')
                if not face_patch:
                    from PIL import Image
                    with Image.open(portrait) as book:
                        if book.size!=(2048,2048):raise ValueError('Unexpected albedo sheet for '+actor)
                        face_patch=digest(book.crop((0,0,1024,1024)).convert('RGB').tobytes())
                    state['photometry_reference']=dict(image=whole,face=face_patch)
            deps['head']=face_patch
        token=signature([VERSION,actor,task.command,task.args,inputs,flow,deps])
        old=state['steps'].get(key,{})
        if args.rebuild or key in requested:reason='forced'
        elif 'pending' in deps.values():reason='upstream'
        elif not old:reason='new'
        elif old['signature']!=token:reason='inputs'
        elif files.manifest(task.products)!=old['digest']:reason='missing/changed'
        else:reason=''
        prefix=f'{actor}  {j+1:02d}/{len(steps):02d}  {key:11s}'
        if not reason:
            stamps[key]=old['digest']
            report['cached']+=1
            status='cached'
            if args.verbose or args.plan:print(prefix,'cached',flush=True)
        else:
            report['build']+=1
            if plan:
                status='stale'
                print(prefix,'would run',reason,flush=True)
                stamps[key]='pending'
            else:
                log=root/'logs'/(key+'.log')
                print(prefix,'building',reason,flush=True)
                with log.open('wb') as out:
                    cmd=task.line()
                    code=subprocess.run(cmd,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
                        creationflags=0x08000000 if os.name=='nt' else 0).returncode
                if code:
                    tail=log.read_text('utf-8',errors='replace').splitlines()[-8:]
                    message=key+' failed ('+str(code)+'). See '+str(log)+'\n'+'\n'.join(tail)
                    report.update(status='failed',failure=key,ended=now())
                    write_info(root/'last-attempt.json',report)
                    raise RuntimeError(message)
                products=files.manifest(task.products,redo=True)
                if not products:raise FileNotFoundError(next(p for p in task.products if not p.is_file()))
                state['steps'][key]={'signature':token,'digest':products,'completed':now()}
                stamps[key]=products
                state['files']=files.known
                write_info(current,state)
                status='built'
                if args.verbose:print('  done',round(time.monotonic()-t0,2),'s',flush=True)
        report['steps'].append({'step':key,'status':status,'why':reason,'seconds':round(time.monotonic()-t0,3)})
    report['status']='stale' if plan and report['build'] else 'ok'
    report['seconds']=round(time.monotonic()-begin,3)
    report['ended']=now()
    if not plan:
        write_info(root/'last-attempt.json',report)
        write_info(EVIDENCE/(actor+'_recipe.json'),report)
        if report['build']:write_info(root/'last-build.json',report)
    print(actor,report['status'],'to build' if plan else 'built',report['build'],'cached',report['cached'],report['seconds'],'s',flush=True)
    return report
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roles',nargs='*',help='profile IDs. Default: all profiles in pipeline/profiles')
    parser.add_argument('--tier',choices=['hero','support'],default=None,help='support skips per-frame skin and eye photometry')
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--plan',action='store_true',help='list changes without writing')
    action.add_argument('--verify',action='store_true',help='read-only strict artifact check; return 2 if stale')
    action.add_argument('--rebuild',action='store_true',help='regenerate every step, including source detections')
    parser.add_argument('--force',nargs='+',metavar='STEP',help='regenerate named steps')
    parser.add_argument('--deep',action='store_true',help='rehash earlier files even if size and time are unchanged')
    parser.add_argument('--verbose',action='store_true')
    args=parser.parse_args()
    if args.verify and args.force:parser.error('--verify is read-only')
    roles=args.roles or sorted(p.stem for p in PROFILES.glob('*.json'))
    if not roles:parser.error('no profiles')
    totals=[];errors=[]
    for actor in dict.fromkeys(roles):
        try:
            read(actor)
            guard=contextlib.nullcontext() if args.plan or args.verify else lock(STATE/actor)
            with guard:totals.append(run(actor,args))
        except Exception as exc:
            print(actor,'ERROR',exc,file=sys.stderr,flush=True);errors.append(actor)
    if errors:return 1
    if args.verify and any(t['status']!='ok' for t in totals):return 2
    return 0
if __name__=='__main__':raise SystemExit(main())

"""Build reusable shot cameras, physical stages, material and light books.
One DAG for the local player. No network. --plan and --verify never build.
"""
from pathlib import Path
import sys,os,argparse,contextlib,shutil,tempfile,subprocess as sp,time,json
from dataclasses import dataclass
from recipe import ROOT,PIPE,CACHE,LIB,Files,read_info,write_info,signature,lock,context,now,PRIMARY,movie,SHA
from cutlist import Edit
ASSET=ROOT/'asset'
EVIDENCE=ROOT/'evidence'
BLENDER=Path(os.getenv('RUHUA_BLENDER',shutil.which('blender') or 'blender'))
STATE=CACHE/'scene-build'
VERSION=2
@dataclass
class Step:
    name:str
    args:list
    parents:list
    source:list
    product:list
    external:list
    def run(self,env):
        log=STATE/'logs'/(self.name+'.log')
        cmd=[str(PRIMARY),'-B',str(PIPE/(self.args[0]+'.py')),*self.args[1:]]
        if self.name=='cars':
            cmd=[str(BLENDER),'-b','--factory-startup','--disable-autoexec','-t','6','--python-exit-code','1','-P',str(PIPE/'assemble.py')]
        log.parent.mkdir(parents=True,exist_ok=True)
        # A failed solver or exporter should not leave a half-built set.
        with tempfile.TemporaryDirectory(prefix='checkpoint-',dir=STATE) as td:
            before=[]
            for i,p in enumerate(self.product):
                p.parent.mkdir(parents=True,exist_ok=True)
                if p.is_file():
                    copy=Path(td)/str(i);shutil.copy2(p,copy);before.append((p,copy))
            try:
                with log.open('wb') as f:
                    result=sp.run(cmd,cwd=ROOT,env=env,stdin=sp.DEVNULL,stdout=f,stderr=sp.STDOUT,creationflags=0x08000000)
                if result.returncode!=0:
                    tail=log.read_text('utf8','replace').splitlines()[-8:]
                    raise RuntimeError(self.name+' failed\n'+'\n'.join(tail)+'\n'+str(log))
                for path in self.product:
                    if not path.is_file() or path.stat().st_size<1:raise FileNotFoundError(path)
            except BaseException:
                for dest,copy in before:shutil.copy2(copy,dest)
                raise
def graph():
    steps=[]
    def stage(name,line,after,inputs,outputs,more=()):
        args=line.split()
        src=[PIPE/(args[0]+'.py')]
        for item in inputs.split():
            src.append(ROOT/item[1:] if item.startswith('@') else PIPE/(item+'.py'))
        dest=[ROOT/item[1:] if item.startswith('@') else ASSET/item for item in outputs.split()]
        steps.append(Step(name,args,after.split(),src,dest,list(more)))
    def sets(folder,names,suffix='.npz'):return ' '.join(folder+'/'+k+suffix for k in names.split())
    gates='proof @shots.json @cutlist.py'
    library=' @vault.py @monitor.py '
    cameras=' @gantry.py @airspace.py '
    actors=[]
    for i in range(1,5):
        a=ASSET/f'crew{i:02d}'
        actors.extend(a/key for key in 'head.npz acting.npz expression.npz portrait.png contact.png costume.png observation.png skin.rhs relight.npz aperture.npz aperture.rhs chair.npz tunic.npz hands.npz trousers.npz sleeves.npz'.split())
        actors.append(EVIDENCE/f'crew{i:02d}_acting.json')
        if i==1:actors.append(a/'roses.npz')
        if i==2:actors.extend(a/(kind+'_'+pose+'.npz') for pose in ('held','point') for kind in ('hands','sleeves'))
        if i==3:actors.extend([a/'hands_raise.npz',a/'sleeves_raise.npz'])
        if i in (2,3):actors.append(a/'transition.npz')
        if i==4:actors.append(a/'personal.npz')
    stage('survey','solve_lift','','proof','@evidence/lift07.json')
    stage('rail07','track_lift','survey',gates+' solve_lift','@evidence/cam10.json')
    stage('rails','solve_ascent 8 12 14 15 28','survey',
          gates+library+'solve_lift track_lift plumb flyby ascent_marks pier_survey',
          sets('@evidence','cam8 cam12 cam14 cam15 cam28','.json'))
    stage('optics','camera_check','rail07 rails',gates+cameras,'@evidence/camera_survey.json')
    stage('uv','book','','proof','lift_book.png lift_book.json')
    stage('ceramic','glaze','',gates+library,'ceramic.png')
    stage('cars','assemble','uv rail07','lift_model workshop book',
          'car07.npz car02.npz car07.json car02.json SEV-07.blend SEV-02.blend SEV-07.glb SEV-02.glb',[BLENDER])
    stage('sky','cloud_survey','rails rail07',gates+cameras+library+'@weather.py',sets('weather','high08 high10 high12 high14','.png'))
    stage('coast','coast_survey','sky',gates+cameras+library+'@weather.py',sets('weather','inlet marine','.png'))
    stage('signs','quay_labels','','yard','pier/labels.png')
    builders='yard quay_labels'
    stage('apron','apron','signs',builders+' terminal',sets('pier','rustica busy clear'))
    stage('tower','superstructure','signs',builders+' apron',sets('pier','tower dock sled'))
    stage('service','terminal','signs',builders+' apron',sets('pier','service horizon'))
    stage('arches','skyway','signs',builders+' apron','pier/arch.npz')
    stage('crown','tether','','yard',sets('pier','crown collector'))
    stage('steam','mist_profile','','yard','pier/rolls.npz')
    stage('vans','motorpool','signs',builders,
          sets('pier','road_box road_fork road_pickup road_truck road_tug road_van')+' pier/wheels.json')
    stage('people','porter','signs',builders,sets('pier','road_walk0 road_walk1 road_walk2'))
    stage('traffic','road_audit --fix','apron service tower vans people','@convoy.py '+gates,'pier/road_offsets.json')
    outside=' '.join('@'+p for p in (
        'skyride.py liftworld.py weather.py spans.py mast.py harbour.py convoy.py vents.py portrait.py gpu.py '
        'lift.vert lift.frag optical.frag mill.frag aerial.frag wake.glsl marine.glsl harbour_air.glsl '
        'landing.vert landing.frag dispatch.glsl vapour.comp vapour_light.comp cinder.vert cinder.frag '
        'firmament.frag littoral.glsl exposure.frag').split())
    stage('print','print_control','cars ceramic optics coast tower service arches crown steam traffic',
          gates+cameras+library+outside,'weather/printer.npz @evidence/printer.json')
    stage('room','compartment','','cabin_print cabin_seats fittings bulkheads proof',
          sets('cabin','cases seatgroup background aft starboard port forward decks vestibule')+' cabin/interior.png @evidence/room_meshes.json')
    stage('blocking','block_camera','',gates,'@evidence/cabin.json')
    stage('lamp','carriage_light','blocking',gates+library,'cabin/illumination.npz @evidence/illumination.json')
    stage('receiver','reverse_pose','blocking',gates+library+' @blocking.py @crosscut.py @acting.py @portrait.py',
          '@evidence/receiver.json',[p for p in actors if p.name in ('head.npz','acting.npz') or p.suffix=='.json'])
    stage('flowers','prop_motion','blocking',gates+library+' seat_contact @blocking.py @crosscut.py @acting.py @portrait.py @cast.vert',
          'cabin/flowers.npz @evidence/prop_motion.json',[p for p in actors if p.name in ('roses.npz','trousers.npz','acting.npz') or p.suffix=='.json'])
    stage('hands','lap_audit','blocking receiver flowers',gates+' seat_contact @blocking.py @crosscut.py @acting.py @cast.vert','@evidence/lap_audit.json',actors)
    player=gates+library+'@blocking.py @crosscut.py @cabin.py @weaving.py @skin_tiles.py @luminary.py @portrait.py @acting.py @gpu.py '+\
           '@cast.vert @cast.frag @carriage.glsl @weave.glsl @weave_color.glsl @scatter.glsl @glass.frag @compartment.vert @compartment.frag @gather.frag'
    stage('fabric','loom --scale 1.5','lamp hands room receiver',player+' wardrobe_pins',sets('cabin','tailor01 tailor02 tailor03 tailor04')+' @evidence/costume.json',actors)
    stage('light','radiometry --width 1536 --step 3 --ss 2','room lamp fabric blocking',player,
          sets('cabin','lighting01 lighting02 lighting03 lighting04')+' @evidence/radiometry.json',actors)
    stage('bounce','bounce_room','light',player,'cabin/bounce.npz @evidence/bounce.json',actors)
    stage('clearance','envelopes','cars tower service apron arches crown room blocking','@dolly.py','clearance.npz',
          [p for p in actors if p.name.startswith(('chair.','tunic.','trousers.','sleeves','hands','roses.'))])
    stage('stereo','mix','',gates+' dialogue_sound cast_profile','voice0.wav @evidence/mix.json')
    return steps
def build(a):
    t0=time.monotonic()
    plan=a.plan or a.verify
    steps=graph()
    known={s.name for s in steps}
    selected=set(a.only or known);force=set(a.force or [])
    if (selected|force)-known:raise ValueError('Unknown name(s) '+str((selected|force)-known))
    for s in reversed(steps):
        if s.name in selected:selected.update(s.parents)
    if force-selected:raise ValueError('--force target absent from --only selection')
    state=read_info(STATE/'state.json')
    if state.get('version')!=VERSION:state={'version':VERSION,'steps':{}}
    hashes=Files(state,a.verify or a.deep)
    film=movie()
    meta=LIB/'gates.json';table=LIB/'gates.rhf'
    if not a.plan and hashes.hash(film)!=SHA:raise ValueError('Source clock does not match the shot library')
    info=[table.stat().st_size,table.stat().st_mtime_ns,hashes.hash(meta),hashes.hash(PRIMARY)]
    env=context('crew01')
    env['SEV_MOVIE']=str(film)
    env['RUHUA_LIBRARY']=str(LIB)
    report=dict(started=now(),steps=[],built=0,cached=0,edit=Edit('extended').audit(),status='running')
    stamps={}
    for s in steps:
        if s.name not in selected:continue
        start=time.monotonic()
        deps={k:stamps[k] for k in s.parents}
        inputs=s.source+s.external
        fp=hashes.manifest(inputs)
        if fp is None:raise FileNotFoundError('Missing build input '+str(next(q for q in inputs if not q.is_file())))
        token=signature([VERSION,s.name,s.args,fp,info,deps,SHA])
        prev=state['steps'].get(s.name)
        why=''
        if a.rebuild or s.name in force:why='forced'
        elif 'pending' in deps.values():why='upstream'
        elif not prev:why='new'
        elif token!=prev['token']:why='input'
        elif hashes.manifest(s.product)!=prev['digest']:why='changed or missing'
        if why:
            report['built']+=1
            print('%-11s'%s.name,'would run' if plan else 'running',why,flush=True)
            if plan:
                status='stale';stamps[s.name]='pending'
            else:
                try:s.run(env)
                except Exception as exc:
                    report.update(failed=s.name,reason=str(exc),status='failed',ended=now())
                    write_info(STATE/'last.json',report)
                    raise
                status='built'
                digest=hashes.manifest(s.product,True)
                stamps[s.name]=digest
                state['steps'][s.name]=dict(token=token,digest=digest,completed=now())
                state['files']=hashes.known
                write_info(STATE/'state.json',state)
        else:
            report['cached']+=1
            stamps[s.name]=prev['digest'];status='cached'
        delay=round(time.monotonic()-start,3)
        if a.plan or a.verbose or status=='built':print('  ',s.name,status,delay,'s',flush=True)
        report['steps'].append(dict(step=s.name,status=status,why=why,seconds=delay))
    elapsed=round(time.monotonic()-t0,3)
    report.update(status='stale' if plan and report['built'] else 'ok',ended=now(),seconds=elapsed)
    if not plan:
        write_info(STATE/'last.json',report)
        if report['built']:write_info(STATE/'last-build.json',report)
    if a.report:write_info(a.report,report)
    print('scene',report['status'],len(stamps),'steps',report['built'],'pending' if plan else 'built',report['cached'],'cached',elapsed,'s',flush=True)
    return 2 if a.verify and report['built'] else 0
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    flag=parser.add_mutually_exclusive_group()
    flag.add_argument('--plan',action='store_true')
    flag.add_argument('--verify',action='store_true')
    flag.add_argument('--rebuild',action='store_true')
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--deep',action='store_true')
    parser.add_argument('--only',nargs='+',metavar='STEP')
    parser.add_argument('--force',nargs='+',metavar='STEP')
    parser.add_argument('--report',type=Path)
    a=parser.parse_args()
    if a.verify and a.force:parser.error('--verify is read-only')
    if (a.plan or a.verify) and a.report:parser.error('reports are written only on build')
    try:
        with (contextlib.nullcontext() if a.plan or a.verify else lock(STATE)):
            return build(a)
    except Exception as exc:
        print('Scene failed:',exc,file=sys.stderr,flush=True)
        return 1
if __name__=='__main__':raise SystemExit(main())

r"""Rebuild or verify the 35.25 s cut, launch the portable player and audit it.

Use MakeFilm.cmd --plan to inspect the scene and the four actor profiles.
MakeFilm.cmd ./player --proof ./checks creates local deliverables.
Pass --verify ./player to re-hash products, or --retest to re-run QA
on that exact package with a new --proof folder (no assets rewritten).
"""
from pathlib import Path
import time,os,sys,argparse,subprocess as sp,shutil,hashlib
from recipe import ROOT,PIPE,write_info,now,read_info,lock,CACHE
from cutlist import Edit
from release import files,verify
ROLES=['crew01','crew02','crew03','crew04']
PY=[sys.executable,'-B','-u']
NO=0x08000000
def checksum(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').digest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('player',nargs='?',type=Path)
    p.add_argument('--proof',type=Path)
    flags=p.add_mutually_exclusive_group()
    for f in ('plan','verify','rebuild','retest'):
        flags.add_argument('--'+f,action='store_true')
    args=p.parse_args()
    env=dict(os.environ,PYTHONPATH=os.pathsep.join((str(ROOT),str(PIPE))),PYTHONUTF8='1',
             PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2')
    if not args.player and not (args.plan or args.verify):p.error('Supply an output folder for the local player')
    player=args.player.resolve() if args.player else None
    dry=args.plan or args.verify
    if args.proof and dry:p.error('read-only checks do not write --proof')
    if player and not dry:
        proof=(args.proof or player.with_name(player.name+'-QA')).resolve()
        if player.is_relative_to(proof) or proof.is_relative_to(player):p.error('Review and player folders must be separate')
        for path in ([proof] if args.retest else [proof,player]):
            if path.exists() and (not path.is_dir() or any(path.iterdir())):p.error('Use an empty or new directory: '+str(path))
        if args.retest and not (player/'入画.exe').is_file():p.error('No player to retest')
    start=time.monotonic()
    status=dict(started=now(),edit=Edit('extended').audit(),steps=[],result='running')
    def log():
        if not dry:
            status['seconds']=round(time.monotonic()-start,3)
            write_info(proof/'build.json',status)
    def command(label,cmd,portable=False,raise_on_fail=True):
        t=time.monotonic()
        print('[',label,']',now(),flush=True)
        if portable:
            # Ensure playback cannot inherit the workstation paths or rely on a
            # source video, face model, RHF frame store or development Python.
            clean={k:v for k,v in env.items() if not (k.startswith(('PYTHON','RUHUA_')) or k=='SEV_MOVIE')}
            r=sp.run(cmd,cwd=player,env=clean,creationflags=NO)
            if (player/'Ruhua.log').exists():
                shutil.copy2(player/'Ruhua.log',proof/'native.log')
                print((proof/'native.log').read_text('utf-8-sig',errors='replace')[-2240:],flush=True)
        else:
            r=sp.run([*PY,PIPE/(cmd[0]+'.py'),*cmd[1:]],cwd=ROOT,env=env,creationflags=NO,
                     stdout=sp.PIPE,stderr=sp.STDOUT)
            console=r.stdout.decode('utf8','replace').replace('\r\n','\n')
            print(console.rstrip(),flush=True)
            if not dry:(proof/(label+'.log')).write_text(console,'utf8')
        status['steps'].append(dict(step=label,seconds=round(time.monotonic()-t,3),exit=r.returncode))
        log()
        if raise_on_fail and r.returncode:raise sp.CalledProcessError(r.returncode,r.args)
        return r.returncode
    def match():
        target=player/'Engine'
        version=read_info(target/'edition.json')
        if version['edit']!=status['edit']:raise ValueError('Edit mismatch')
        diff=[]
        for src in files():
            copy=target/src.relative_to(ROOT)
            if not copy.is_file() or checksum(copy)!=checksum(src):diff.append(str(src.relative_to(ROOT)))
        if diff:raise ValueError('Player and working tree differ: '+str(diff))
        status['edition']=version
    cast=['recipe',*ROLES,'--tier','hero']
    scene=['stagecraft']
    if dry:
        action='--plan' if args.plan else '--verify'
        a=command('cast',cast+[action],raise_on_fail=False)
        b=command('scene',scene+[action],raise_on_fail=False)
        if args.verify and player:
            verify(player);match()
        return a or b
    proof.mkdir(exist_ok=True,parents=True)
    try:
        with lock(CACHE/'production'):
            if not args.retest:
                extra=['--rebuild'] if args.rebuild else []
                command('cast',cast+extra)
                for actor in ROLES:shutil.copy2(ROOT/'evidence'/(actor+'_recipe.json'),proof/(actor+'.json'))
                command('scene',scene+['--report',proof/'scene.json',*extra])
            command('cast_verify',cast+['--verify'])
            command('scene_verify',scene+['--verify'])
            if not args.retest:command('package',['release',player])
            match()
            command('walk',['walkcheck',proof/'roam','--full'])
            command('occlusion',['occlusion',proof/'occlusion.json'])
            command('passage',['passage_check',proof,'--render','1152'])
            command('playback',[player/'入画.exe','--test','--paced','--report',proof/'test.json'],True)
            command('review',['triage',proof,'--walk',proof/'roam'/'walk.json','--test',proof/'test.json','--occlusion',proof/'occlusion.json','--passage',proof/'passage.json'])
            command('hashes',['release','--verify',player])
            match()
            test=read_info(proof/'test.json')
            if 'muted' not in test.get('playback',{}) or test.get('captions',{}).get('modes')!=3:
                raise ValueError('Playback or caption test absent')
            status['result']='ok'
    except BaseException as ex:
        status.update(result='failed',error=str(ex))
        raise
    finally:
        status['ended']=now()
        log()
    print('PASS',player,proof,round(time.monotonic()-start,2),'s')
    return 0
if __name__=='__main__':raise SystemExit(main())

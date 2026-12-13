"""Local-only release checks. Re-run with --full to refresh the entire GPU sweep."""
import sys,subprocess,json,csv,os,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
OUT.mkdir(exist_ok=True)
STATUS=OUT/'ruhua-status.json'
os.chdir(ROOT)
state={'goal':'Ruhua | desktop preview','passed':[],'visual_parity':'in progress - no cinematic sign-off'}
def record(name):
    state.update(current=name,updated=datetime.datetime.now().astimezone().isoformat())
    temp=STATUS.with_suffix('.tmp')
    temp.write_text(json.dumps(state,indent=2),encoding='utf8')
    temp.replace(STATUS)
    print(name,flush=True)
def step(*cmd,cwd=ROOT):
    title=' '.join(cmd)
    record(title)
    subprocess.run([sys.executable,'-u',*cmd],cwd=cwd,check=True)
    state['passed'].append(title)

def launch():
    if '--full' in sys.argv:
        step('sweep.py')
        step('coverage.py')
    for script in ['navigationcheck.py','pilotcheck.py','premierecheck.py','exposurecheck.py','deckcheck.py','tracktest.py','lenscheck.py','nativecheck.py','fieldtest.py','check.py','chapters.py']:
        step(script,*(['--source'] if script=='fieldtest.py' and '--source' in sys.argv else []))
    if Path('spatial_audio.py').exists():step('spatial_audio.py','--test')
    if '--await-scan' in sys.argv:
        import time
        record('waiting for active GPU scan')
        from sweep import fingerprint
        for _ in range(1200):
            if (json.loads(Path('scan.json').read_text()).get('scene_sha256')==fingerprint()
                    and Path('coverage.csv').stat().st_mtime>=Path('scan.json').stat().st_mtime):break
            time.sleep(1)
        else:raise TimeoutError('scan report')
    record('verify scan and coverage')
    scan=json.loads(Path('scan.json').read_text())
    rows=list(csv.DictReader(Path('coverage.csv').open(encoding='utf-8-sig')))
    assert len(rows)==scan['segments']==452 and scan['poses']==scan['rendered']==21720
    assert scan['step']==1
    from sweep import fingerprint
    assert scan.get('scene_sha256')==fingerprint(),'Scene changed. Rerun local_goal.py --full.'
    flags=scan['low_contrast']
    state.update(rendered=scan['rendered'],segments=len(rows),review_frames=flags,review_cuts=[r['shot_id'] for r in rows if r['flags']])
    if flags:
        # Rerender every shot implicated in the full sweep. Keep the original report intact.
        ids=sorted({x[0] for x in flags})
        record('rechecking flagged shots '+str(ids))
        import scan as gpu_scan
        gpu_scan.run(1,Path('recheck.json'),ids)
        check=json.loads(Path('recheck.json').read_text())
        assert not check['low_contrast'],check
        state.update(rechecked_shots=ids,rechecked_frames=check['rendered'],remaining=[])
    assert not state['review_cuts']
    step('package_release.py')
    for extra in [[],['--ascent'],['--eco'],['--tour'],['--premiere'],['--ultra']]:
        step('viewer.py','--test',*extra,cwd=OUT/'Ruhua')
    record('local release verified')
if __name__=='__main__':
    try:launch()
    except BaseException as exc:
        state['error']=repr(exc)
        record('stopped at '+state['current'])
        raise

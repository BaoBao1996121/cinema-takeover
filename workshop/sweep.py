"""Full 24 fps validation. Split the shot list over independent local GL contexts."""
import json,subprocess,sys,time,tempfile,hashlib,os
from pathlib import Path

def fingerprint():
    digest=hashlib.sha256()
    for p in sorted(Path('.').iterdir()):
        if p.suffix in ('.frag','.glsl','.vert') or p.name in ['meshbank.py','streaks.py','rig.py','visibility.py','scene.py','focus.py','photo.py','radiance.py','suits.py','crew_control.py','groundmotion.py','film.py','kit.py','craft_skin.py','gpu.py','airfall.py','wall_detail.py','materials.py','status_screen.py','cut.py','world.py','flightdeck.py','carriage.py','cargo.py','crew.py','flight.py','rupture.py','spine.py','fallout.py','hull_break.py','port.py','port_detail.py','car_hardware.py','tracking.py','baycraft.py','shots.json']:
            digest.update(p.name.encode())
            digest.update(p.read_bytes().replace(b'\r\n',b'\n'))
        elif p.name=="models.npz":
            digest.update(p.name.encode())
            digest.update(p.read_bytes())
    return digest.hexdigest()

def main():
    workers=int(os.environ.get("WITNESS_SWEEP_WORKERS","2"))
    if not 1<=workers<=4:raise ValueError("Use 1 to 4 GPU contexts.")
    if len(sys.argv)>1:
        import scan
        scan.run(1,Path(sys.argv[2]),list(range(int(sys.argv[1]),452,workers)))
        return
    start=time.perf_counter()
    sig=fingerprint()
    with tempfile.TemporaryDirectory() as folder:
        paths=[Path(folder)/(str(i)+'.json') for i in range(workers)]
        procs=[subprocess.Popen([sys.executable,'-u',__file__,str(i),str(p)]) for i,p in enumerate(paths)]
        codes=[p.wait() for p in procs]
        if any(codes):raise RuntimeError(codes)
        reports=[json.loads(p.read_text()) for p in paths]
    if sig!=fingerprint():raise RuntimeError('scene changed during scan')
    a=reports[0].copy()
    for k in ['segments','poses','rendered']:a[k]=sum(r[k] for r in reports)
    assert a['segments']==452 and a['poses']==a['rendered']==21720
    a['seconds']=round(time.perf_counter()-start,2)
    a['low_contrast']=sorted(sum([r['low_contrast'] for r in reports],[]))
    a['scene_sha256']=sig
    new=Path('scan.json.tmp')
    new.write_text(json.dumps(a,indent=2))
    new.replace('scan.json')
    print('Full check',a['rendered'],a['seconds'],'flags',a['low_contrast'][:30])
if __name__=='__main__':main()

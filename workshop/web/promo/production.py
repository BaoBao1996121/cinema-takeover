"""Reproduce the original two-camera pre-roll, score and both aspect ratios.
Work inside an explicit staging folder; the film, website and sources stay read-only.
"""
from pathlib import Path
import argparse,os,sys,shutil,json,subprocess as sp
import imageio_ffmpeg as ff
HERE=Path(__file__).resolve().parent
MODE=('prepare','music','preview','capture','landscape','portrait','flash','verify','all')
def run(a):
    work=a.work.resolve()
    if work==HERE:raise ValueError('Choose a separate staging directory')
    work.mkdir(parents=True,exist_ok=True)
    src=a.site.resolve() if a.site else work/'distribution'/'ruhua'
    jobs=a.takes.resolve() if a.takes else work/'trailer'
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',
             RUHUA_SITE=str(src),OMP_NUM_THREADS='1')
    for key in ('UPRIGHT','TAKE_ROOT','CAPTURE_WIDTH','FPS','TAKE'):
        env.pop(key,None)
    def do(name,*args,**extra):
        call=[sys.executable,'-B',str(work/(name+'.py')),*map(str,args)]
        print(name,*args,flush=True)
        sp.run(call,cwd=work,env=dict(env,**extra),check=True)
    def audio(*args):
        sp.run([ff.get_ffmpeg_exe(),'-loglevel','error','-nostdin','-y',*map(str,args)],check=True,cwd=work)
    for path in HERE.iterdir():
        if path.is_file() and path.name!='production.py' and path.suffix in ('.py','.js'):
            shutil.copyfile(path,work/path.name)
    if 'prepare' in a.steps and len(a.steps)==1:return
    def want(s):return s in a.steps or ('all' in a.steps and s!='preview')
    if want('music'):
        for label,lo,hi in [('control',29959,30146),('dispatch',28377,28487)]:
            path=work/(label+'.wav')
            if a.film:
                audio('-ss',f'{lo/24:.8f}','-i',a.film.resolve(),'-vn','-sn','-map','0:a:0',
                      '-t',f'{(hi-lo)/24:.8f}','-ar',48000,'-ac',2,'-c:a','pcm_s16le',path)
            if not path.exists():raise FileNotFoundError('Provide the local source with --film')
        for cmd in ('departure','heartbeat','master'):do(cmd)
        do('master','clean')
        audio('-i',work/'master.wav','-vn','-af','afade=t=out:st=35.76:d=0.226','-t',36,
              '-ar',48000,'-ac',2,'-c:a','libmp3lame','-b:a','192k','-write_xing',1,
              '-map_metadata',-1,work/'score.mp3')
    if (want('capture') or want('preview')) and not (src/'index.html').is_file():
        raise FileNotFoundError('Point --site to the extracted site directory containing index.html')
    if want('preview'):
        do('record','0','4','8.5','12.5','14.82','17','20.6','23','25.5','26.5','28.86','31.8','34.31',TAKE='preview')
        do('board','preview','0','36','338','4')
    if want('capture'):
        # Portrait has its own lens and storage. Wide and portrait meet at
        # exactly the same integer source frames and share the sync insert.
        do('record','take',0,1728,TAKE='negative',CAPTURE_WIDTH='2880')
        do('record','take',1272,1296,TAKE='reverse',CAPTURE_WIDTH='2880')
        do('record','take',0,1728,TAKE='flying',CAPTURE_WIDTH='1440',UPRIGHT='1',TAKE_ROOT=str(jobs))
    if want('landscape'):
        do('cut','encode')
    if want('portrait'):
        do('portrait','encode',TAKE_ROOT=str(jobs))
    if want('flash'):
        do('flash','encode',TAKE_ROOT=str(jobs))
        do('auditfilm',work/'flash.mp4')
    if want('verify'):
        for folder,expected in [(work/'trailer'/'negative',1579),(work/'trailer'/'reverse',24),(jobs/'flying',1411)]:
            rows=json.loads((folder/'frames.json').read_bytes())
            assert len(rows)==expected and all(not x['blocked'] for x in rows.values())
            assert all((folder/(k+'.jpg')).is_file() for k in rows)
        for name in ('launch','short'):do('auditfilm',work/(name+'.mp4'))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path,required=True)
    ap.add_argument('--film',type=Path,help='Original local 24 fps source, only for dialogue and PA cues')
    ap.add_argument('--site',type=Path,help='Folder containing the deployable index.html and assets')
    ap.add_argument('--takes',type=Path,help='Optional separate cache root for the portrait takes')
    ap.add_argument('steps',nargs='+',choices=MODE)
    run(ap.parse_args())

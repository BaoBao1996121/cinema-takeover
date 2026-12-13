"""Local, offline QA gallery from the shipping renderer.

Use MakeProof.cmd folder [--player path] [--proof path].
Use --verify on an existing release to decode and check the whole set.
The previewer requires the local source only for the comparison stills.
"""
import sys,os,argparse,json,subprocess as sp,hashlib
from urllib.parse import quote
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from cutlist import Edit
from recipe import now,write_info
from release import files
def table(filename):
    return json.loads(filename.read_text('utf-8').split('=',1)[1].rstrip().removesuffix(';'))
def verify(out):
    from screening_cut import inspect
    edit=Edit('extended')
    actors=table(out/'people.js')
    nums=actors['angles']
    if nums!=list(range(-63,64,3)) or len(actors['cast'])!=4:raise ValueError('Portrait sampling')
    def jpg(p,dimensions=None):
        with Image.open(p) as im:
            if dimensions and im.size!=dimensions:raise ValueError(p)
            im.load()
            if im.width<110 or im.height<110:raise ValueError('Small or corrupt tile '+str(p))
    for person in actors['cast']:
        if edit.locate(person['n'])!=person['frame']:raise ValueError('Incorrect source time')
        for key in ['ref','main']+['_'+str(i).zfill(2) for i in range(len(nums))]:
            jpg(out/'angles'/f'{person["seat"]}{key}.jpg')
    frames=table(out/'cuts.js')
    if set(entry['k'] for entry in frames)!=set(edit.shots) or len(set(entry['n'] for entry in frames))!=len(frames):
        raise ValueError('Cut coverage')
    for entry in frames:
        f=edit.locate(entry['n'])
        if (f,edit.cue(f).shot,edit.cue(f).at)!=(entry['f'],entry['k'],entry['at']):raise ValueError('Frame label')
        for tag in ('ref','main','clay','roam'):jpg(out/'stills'/(str(entry['n'])+tag+'.jpg'),(1920,692))
    for number in range(1,8):
        (p,)=out.glob(str(number).zfill(2)+'-*.jpg')
        jpg(p)
    clips=['电影机位','自由漫游']
    if '留在原位.mp4' in (out/'放映室.html').read_text('utf8'):clips.append('留在原位')
    for name in clips:
        clip=out/(name+'.mp4')
        prior=json.loads(clip.with_suffix('.json').read_text('utf8'))
        check=inspect(clip,1920,692,edit.length)
        if any(check[k]!=prior[k] for k in ('frames','audio_samples_decoded','sha256','fps')):raise ValueError(clip)
    content=(out/'放映室.html').read_text('utf8')
    if 'src="cuts.js"' not in content or 'src="people.js"' not in content:raise ValueError('Viewer')
    return dict(frames=len(frames),views=len(frames)*4,angles=len(nums)*len(actors['cast']),boards=7,clips=len(clips),
                duration=edit.length/24,pictures_per_clip=edit.length)
def link(path,out):
    return quote(os.path.relpath(path.resolve(),out).replace('\\','/'),safe='/.-_')
def publish(args,out):
    helpfile=args.player/'从这里开始.txt'
    report=args.proof/'复查.html'
    for p in (helpfile,report,args.player/'Engine'/'edition.json'):
        if not p.is_file():raise FileNotFoundError(p)
    if out.exists() and any(out.iterdir()):raise FileExistsError(out)
    for src in files():
        item=args.player/'Engine'/src.relative_to(ROOT)
        if not item.is_file() or hashlib.sha256(src.read_bytes()).digest()!=hashlib.sha256(item.read_bytes()).digest():
            raise ValueError('Player and preview sources differ: '+str(src))
    out.mkdir(exist_ok=True,parents=True)
    text=(HERE/'gallery.html').read_text('utf8')
    text=text.replace('../入画MVP/从这里开始.txt',link(helpfile,out)).replace('../入画SOP/复查/复查.html',link(report,out))
    (out/'放映室.html').write_text(text,'utf8')
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT),str(HERE)]),PYTHONUTF8='1',
             OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
    for script,tasks in [
            ('turnbook',[out]),('turnbook',[out,'--frames']),
            ('cabin_board',[out]),('sky_board',['--out',out]),('sky_board',['--out',out,'--port']),
            ('screening_cut',[out,'--samples','7']),('screening_cut',[out,'--roam','--samples','6']),
            ('screening_cut',[out,'--stay','--samples','5'])]:
        print(script,*tasks,flush=True)
        sp.run([sys.executable,'-B','-u',HERE/(script+'.py'),*tasks],env=env,cwd=ROOT,check=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--verify',action='store_true')
    p.add_argument('--player',type=Path,default=ROOT.parent/'入画MVP')
    p.add_argument('--proof',type=Path,default=ROOT.parent/'入画SOP'/'复查')
    args=p.parse_args()
    out=args.out.resolve()
    start=now()
    if not args.verify:
        publish(args,out)
        from continuity import report
        report(out/'电影机位.mp4',out/'逐镜复查.json')
    tested=verify(out)
    if not args.verify:write_info(out/'audit.json',dict(started=start,ended=now(),checked=tested))
    print('OK',tested)
if __name__=='__main__':main()

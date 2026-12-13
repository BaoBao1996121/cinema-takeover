"""Build the local standalone player in an empty directory.
Only files positively listed below are packaged. Neither the source film
nor the reconstruction cache or workstation configuration is required.
"""
from pathlib import Path
import sys,os,shutil,subprocess as sp,hashlib,argparse,json,zipfile,tempfile
from PIL import Image,ImageDraw
import numpy
import PIL
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cutlist import Edit,EXTERIORS
FILES="""Mvp.cmd ruhua.py projectionist.py runcheck.py dolly.py matte.py captions.py
portrait_view.py backstage.py clip_audio.py cutlist.py shots.json gpu.py
skyride.py liftworld.py portrait.py mast.py spans.py gantry.py airspace.py
vents.py weather.py harbour.py convoy.py cabin.py blocking.py crosscut.py acting.py skin_tiles.py weaving.py luminary.py scatter.glsl
lift.vert lift.frag optical.frag mill.frag aerial.frag wake.glsl marine.glsl harbour_air.glsl
landing.vert landing.frag dispatch.glsl vapour.comp vapour_light.comp
cinder.vert cinder.frag firmament.frag littoral.glsl exposure.frag
cast.vert cast.frag compartment.vert compartment.frag weave.glsl weave_color.glsl carriage.glsl
gather.frag glass.frag
evidence/mix.json evidence/cabin.json evidence/receiver.json
asset/ceramic.png asset/voice0.wav asset/car02.npz asset/car07.npz asset/clearance.npz asset/lift_book.png""".split()
def runtime(dst):
    assert sys.version_info[:2]==(3,13) and os.name=='nt'
    lib=Path(sys.base_prefix)
    dst.mkdir(parents=True)
    for name in ('python.exe','python313.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt'):
        shutil.copy2(lib/name,dst/name)
    entries=sorted((lib/'Lib').rglob('*.py'))
    with zipfile.ZipFile(dst/'python313.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in entries:
            rel=p.relative_to(lib/'Lib')
            if rel.parts[0] in ('idlelib','tkinter','turtledemo','turtle.py','ensurepip','site-packages','venv','test'):continue
            z.write(p,rel.as_posix())
    (dst/'DLLs').mkdir()
    for p in (lib/'DLLs').iterdir():
        if p.suffix in ('.dll','.pyd') and not p.name.startswith(('_test','_ctypes_test','_tkinter','tk86','tcl86')):
            shutil.copy2(p,dst/'DLLs'/p.name)
    (dst/'python313._pth').write_text('python313.zip\n.\nDLLs\npackages\n..\n','ascii')
    for name,package in [('numpy',numpy),('pillow',PIL)]:
        path=Path(package.__file__).resolve().parent
        a=dst/'packages'
        for p in (path,path.with_name(name+'.libs')):
            if p.is_dir():
                shutil.copytree(p,a/p.name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.pyo','tests','*.lib','*.pdb','*.pyi','*.h'))
        note=next(path.parent.glob(name+'-*.dist-info'))/'licenses'
        shutil.copytree(note,dst/'licenses'/name)
    (dst/'versions.txt').write_text(f'Python {sys.version.split()[0]} x64\nNumPy {numpy.__version__}\nPillow {PIL.__version__}\n','utf8')
def entry(folder):
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with tempfile.TemporaryDirectory(dir=folder) as build:
        ico=Path(build)/'poster.ico'
        a=Image.new('RGBA',(256,256))
        d=ImageDraw.Draw(a)
        d.rounded_rectangle((2,2,253,253),radius=52,fill='#0A1519')
        col='#99EAD6'
        d.line([(47,135),(47,47),(137,47)],fill=col,width=12,joint='curve')
        d.line([(119,208),(209,208),(209,120)],fill=col,width=12,joint='curve')
        d.polygon([(70,181),(182,72),(146,155)],fill=col)
        a.save(ico,sizes=[(n,n) for n in (16,24,32,48,64,96,128,256)])
        target=folder/'入画.exe'
        sp.run([str(csc),'/nologo','/optimize+','/target:winexe','/platform:x64','/codepage:65001','/r:System.Windows.Forms.dll',
                '/win32icon:'+str(ico),'/out:'+str(target),str(ROOT/'pipeline/PlayRuhua.cs')],check=True,creationflags=0x08000000)
def files():
    yield from (ROOT/a for a in FILES)
    for k in EXTERIORS:yield ROOT/'evidence'/f'cam{k}.json'
    for i in range(1,5):yield ROOT/'evidence'/f'crew{i:02d}_acting.json'
    for d in ('crew01','crew02','crew03','crew04','cabin','pier','weather'):
        for p in sorted((ROOT/'asset'/d).iterdir()):
            if p.suffix in ('.npz','.png','.txt','.rhs','.json'):yield p
def manifest(folder):
    def record(p):return hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(folder).as_posix()
    batch=sorted(p for p in folder.rglob('*') if p.is_file() and p.name not in ('SHA256SUMS.txt','Ruhua.log') and 'Photos' not in p.parts)
    text='\n'.join(map(record,batch))+'\n'
    (folder/'SHA256SUMS.txt').write_bytes(text.encode('utf8'))
    print('Portable files',len(batch),'MiB',round(sum(p.stat().st_size for p in batch)/1048576.,2),flush=True)
def verify(folder):
    rows=(folder/'SHA256SUMS.txt').read_text('utf8').splitlines()
    for row in rows:
        digest,name=row.split('  ',1)
        target=(folder/name).resolve()
        if not target.is_relative_to(folder.resolve()) or hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
            raise ValueError('File validation failed '+name)
    print('Validated',len(rows),'checksums',flush=True)
def package(dst,portable=True):
    dst=dst.resolve()
    if dst.exists() and any(dst.iterdir()):raise FileExistsError('Build folder is not empty: '+str(dst))
    exe=dst/'Engine'
    for p in files():
        q=exe/p.relative_to(ROOT)
        q.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(p,q)
    if portable:
        runtime(exe/'runtime')
        entry(dst)
    try:state=sp.check_output(['git','rev-parse','HEAD'],cwd=ROOT,creationflags=0x8000000).decode('ascii').strip()
    except Exception:state='local'
    text=dict(source=state,edit=Edit('extended').audit(),portable=portable)
    (exe/'edition.json').write_text(json.dumps(text,indent=2)+'\n','utf8')
    shutil.copy2(ROOT/'pipeline'/'controls.txt',dst/'从这里开始.txt')
    manifest(dst);verify(dst)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--verify',action='store_true')
    ap.add_argument('--source-only',action='store_true')
    a=ap.parse_args()
    if a.verify:verify(a.folder)
    else:package(a.folder,not a.source_only)

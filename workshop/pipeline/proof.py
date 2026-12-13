"""Deterministic extraction on the native 24 fps file clock; all media stays local."""
import os,sys,subprocess as sp,re,math
from pathlib import Path
from itertools import groupby
import imageio_ffmpeg as ff
import numpy as np

BASE=Path(__file__).resolve().parents[1]
CACHE=Path(os.getenv('RUHUA_CACHE',str(BASE/'outputs'/'bake')))
FRAMES=CACHE/'frames'
def movie():
    path=os.getenv('SEV_MOVIE')
    if path:return Path(path)
    raise FileNotFoundError("Set SEV_MOVIE to the source material before running this stage")
def groups(indices,space=99):
    seq=[]
    for n in sorted(set(indices)):
        if seq and (n-seq[-1]>space or n-seq[0]>900):
            yield seq;seq=[]
        seq.append(n)
    if seq:yield seq
def fetch(indices,w=1920,quality='png'):
    FRAMES.mkdir(exist_ok=True,parents=True)
    name=lambda n:FRAMES/f'v{w}-{n}.{quality}'
    for frames in groups(n for n in indices if not name(n).is_file()):
        sec=frames[0]//24
        sel='+'.join(f'eq(n\\,{i-24*sec})' for i in frames)
        filt=f'select={sel},showinfo'
        if w!=3840:filt+=f',scale={w}:{round(w*1608/3840)}:flags=lanczos'
        args=[ff.get_ffmpeg_exe(),'-hide_banner','-nostdin','-loglevel','info','-ss',str(sec),'-i',str(movie()),'-an','-sn','-vf',filt,'-fps_mode','passthrough','-frames:v',str(len(frames))]
        args+=['-pix_fmt','rgb24','-compression_level','2'] if quality=='png' else ['-q:v','2']
        tmp=FRAMES/f'build{os.getpid()}-%06d.{quality}'
        resp=sp.run([*args,'-y',str(tmp)],stdout=sp.PIPE,stderr=sp.PIPE,creationflags=0x08000000 if os.name=='nt' else 0)
        log=resp.stderr.decode('utf8',errors='replace')
        pts=re.findall(r'pts_time:\s*([0-9.]+)',log)
        ids=[round((sec+float(v))*24) for v in pts]
        if resp.returncode or frames!=ids:raise RuntimeError(f'PTS {ids} does not match {frames}\n{log[-1600:]}')
        for i,n in enumerate(frames,1):
            Path(str(tmp)%i).replace(name(n))
    return [name(n) for n in indices]
def image(n,w=1920):
    from PIL import Image
    return np.asarray(Image.open(fetch([n],w)[0]).convert('RGB'))
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('frames',nargs='+',type=int)
    ap.add_argument('--width',type=int,default=800)
    ap.add_argument('--lossless',action='store_true')
    args=ap.parse_args()
    print('verified',len(fetch(args.frames,args.width,'png' if args.lossless else 'jpg')))

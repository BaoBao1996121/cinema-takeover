"""Decode only the per-actor region on the native video clock (private bake cache)."""
from pathlib import Path
from proof import movie,BASE,ff,sp
from cast_profile import ART,STUDIO,CASES,evidence,TRACKS,clock
import json,cv2,numpy as np,sys,os,time,re
def boxes(n):
    x,y,w=CASES[n]
    w=8*w
    return 8*x-w//2,max(0,min(1384-w,8*y-w//2)),w
def capture(k,first,last,folder,area):
    folder.mkdir(parents=True,exist_ok=True)
    if '--force' not in sys.argv and all((folder/f'{n}.png').is_file() for n in range(first,last)):return
    x,y,w=area
    sec=first//24
    lo=first-24*sec;hi=last-1-24*sec
    filt=f'select=between(n\\,{lo}\\,{hi}),crop={w}:{w}:{x}:{y+112},showinfo'
    args=[ff.get_ffmpeg_exe(),'-hide_banner','-nostdin','-loglevel','info','-ss',str(sec),'-i',str(movie()),
          '-an','-sn','-vf',filt,'-fps_mode','passthrough','-frames:v',str(last-first),'-pix_fmt','bgr24','-f','rawvideo','-']
    report=folder/f'pts-{k:03d}.txt'
    t=time.perf_counter()
    with report.open('wb') as log:
        with sp.Popen(args,stdout=sp.PIPE,stderr=log,creationflags=0x08000000) as proc:
            for n in range(first,last):
                buf=proc.stdout.read(w*w*3)
                if len(buf)!=w*w*3:raise ValueError(f'Incomplete source {n}')
                plane=np.frombuffer(buf,np.uint8).reshape(w,w,3)
                if not cv2.imwrite(str(folder/f'{n}.png'),plane,[cv2.IMWRITE_PNG_COMPRESSION,1]):raise OSError(n)
            assert not proc.wait()
    times=[round((sec+float(v))*24) for v in re.findall(r'pts_time:\s*([0-9.]+)',report.read_text('utf8','replace'))]
    assert times==list(range(first,last)),times
    print(k,first,last,area,round(time.perf_counter()-t,1),flush=True)
if __name__=='__main__':
    for k in ([int(x) for x in sys.argv[1:] if x.isdecimal()] or TRACKS):
        a,b=clock(k)
        capture(int(k),a,b,STUDIO/'detail',boxes(a))

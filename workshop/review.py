"""Decode all frames from the actual export. Produce a small review sheet and a JSON log."""
import sys, json
from pathlib import Path
from PIL import Image
import numpy as np
import imageio_ffmpeg as ff
from cut import DURATION
def verify(path,folder):
    target=[1.5,5.5,8.,12.8,15.6,19.3,22.6,25.2,27.35,30.,32.75,34.,38.25,40.44,42.9,44.85,46.2,48.25,51.8,55.1]
    picks=[round(t*24.) for t in target]
    seq=ff.read_frames(str(path),pix_fmt='rgb24',output_params=['-vf','scale=320:180'])
    meta=next(seq);a=Image.new('RGB',(1280,900));frozen=0;black=[];last=None
    for j,frame in enumerate(seq):
        if j in picks:
            i=picks.index(j);a.paste(Image.frombytes('RGB',(320,180),frame),(i%4*320,i//4*180))
        if last==frame:frozen+=1
        if max(frame)<20 and 16<j<round(DURATION*24)-19:black.append(j)
        last=frame
    a.save(folder/'review.jpg',quality=92)
    info=dict(frames=j+1,width=meta['source_size'][0],height=meta['source_size'][1],fps=meta['fps'],audio=meta.get('audio_codec'),duration=meta['duration'],repeated=frozen,black_frames=black)
    print(info)
    assert j+1==round(DURATION*24.) and meta['fps']==24 and len(black)==0 and info['audio']
    (folder/'video.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))

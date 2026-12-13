"""Compile the local audio edit on the picture clock, without re-encoding."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from cutlist import Edit,FPS,RATE
from dialogue_sound import pcm,taper,save
def bake():
    edit=Edit('extended')
    pieces=[];rows=[];i=0
    for start,end in edit.cuts():
        chunk=taper(pcm(start,end),edge=1152)
        pieces.append(chunk)
        row=dict(start=start,end=end,offset=i,length=len(chunk),peak=int(np.abs(chunk.astype('i')).max()))
        print(row,flush=True)
        rows.append(row)
        i+=len(chunk)
    audio=np.vstack(pieces)
    assert audio.shape==(edit.length*RATE//FPS,2)
    dst=ROOT/'asset'/'voice0.wav'
    tmp=dst.with_name('mix.tmp')
    save(tmp,audio)
    with tmp.open('rb') as f: sha=hashlib.sha256(f.read()).hexdigest()
    tmp.replace(dst)
    out=dict(hz=RATE,channels=2,bits=16,samples=i,sha256=sha,cuts=rows,edit=edit.audit())
    (ROOT/'evidence'/'mix.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
    return out
if __name__=='__main__':bake()

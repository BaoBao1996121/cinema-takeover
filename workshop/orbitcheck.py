"""Bake three full turns at three instants. Web player uses only this project's renderer."""
from pathlib import Path
import math,json
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import world as W
import scene

ROOT=Path(__file__).resolve().parent.parent/'cine'/'orbit'
N=96
FRAMES=(40268,40278,40298)
def camera(i):
    a=-.919+i*math.tau/N
    return W.look(W.P9+W.V(72.*math.cos(a),72.*math.sin(a),-14.+12.*math.sin(a+.919)),W.P9+W.V(0,0,-3.1),556.)

def encode(item):
    n,i,x=item
    im=Image.fromarray(x)
    im.save(ROOT/f'{n}-{i}.webp',format='WEBP',method=4,quality=84)
    return round(float(x.std()),2),round(float(x.mean()),2)
def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    stage=scene.Stage(960,540);stage.shutter=0.;stage.quality=1.31
    jobs=[]
    with ThreadPoolExecutor(3) as pool:
        for n in FRAMES:
            for i in range(N):
                stage.free=camera(i)
                x=stage.render(n/24.,3)
                jobs.append(pool.submit(encode,(n,i,x)))
            print('complete',n,N,flush=True)
    values=np.array([q.result() for q in jobs])
    assert values[:,0].min()>9. and values[:,1].max()<246.
    sheet=Image.new('RGB',(1080,1216))
    for k,n in enumerate(FRAMES):
        for j in range(8):
            with Image.open(ROOT/f'{n}-{j*12}.webp') as im:
                sheet.paste(im.resize((270,152),Image.Resampling.LANCZOS),((j%4)*270,(k*2+j//4)*152))
    sheet.crop((0,0,1080,912)).save(ROOT/'sample.jpg',quality=94)
    from sweep import fingerprint
    rec=dict(count=N,frames=FRAMES,scene_sha256=fingerprint(),minimum_std=float(values[:,0].min()),maximum_mean=float(values[:,1].max()))
    (ROOT/'manifest.json').write_text(json.dumps(rec),encoding='utf8')
    print(rec)
if __name__=='__main__':main()

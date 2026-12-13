"""Independent camera and replay regressions. Optional --stills writes real render pairs."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
import scene
import world as W
from operator_view import Controls

def check():
    dump='--stills' in sys.argv
    out=Path(__file__).resolve().parent.parent/'cine'/'exposure'
    if dump:out.mkdir(exist_ok=True,parents=True)
    stage=scene.Stage(960,540)
    stage.quality=1.18
    stage.shutter=0.
    control=Controls()
    cases=[(40265,10,3.2),(40273,10,1.25),(40278,3,6.),(40278,17,2.1),
           (40298,4,.42),(40310,4,.39),(31038,10,1.13),(45613,10,.27),
           (45636,10,.26),(48222,10,1.1),(48852,10,10.),(48922,10,.86)]
    def frame():
        stage.free=control.view()
        return stage.render(control.t,2)
    records=[]
    strip=Image.new("RGB",(960,len(cases)*173)) if dump else None
    for i,(n,mode,shift) in enumerate(cases):
        t=n/24
        control.seek(t)
        control.setmode(mode)
        a=frame()
        control.fly(0,1,0,shift);control.tick(.21)
        assert control.mode==0 and control.paused and control.t==t
        b=frame()
        delta=abs(a.astype(float)-b).mean()
        # Jump to a different scene, return to the same pose and check all pixels.
        control.seek(1169.63);control.setmode(7);frame()
        control.seek(t);control.setmode(mode)
        c=frame()
        err=np.max(abs(a.astype(int)-c))
        assert delta>1. and err==0,(n,mode,delta,err)
        if dump:
            for j,image in enumerate([a,b]):
                cut=Image.fromarray(image).crop((0,97,960,443))
                cut.save(out/f'{n}-{mode}-{j}.png')
                strip.paste(cut.resize((480,173),Image.Resampling.LANCZOS),(j*480,i*173))
        records.append(dict(frame=n,camera=mode,travel_m=shift,parallax=round(delta,2),max_error=int(err)))
        print(records[-1],flush=True)
    if dump:
        strip.save(out/'two-views.jpg',quality=94)
        # Near-camera clipping regression in the west vehicle bay.
        t=1291.18
        def relative(x,y,z):return W.V(x,y-463.,z+11.35-1000*W.altitude(t))
        stage.free=W.look(relative(.2,-63.43,1.53),relative(2.02,-61.18,1.462),808.)
        Image.fromarray(stage.render(t,4)).save(out/'apron.png')
    return records

if __name__=='__main__':
    records=check()
    Path('exposure-replay.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')

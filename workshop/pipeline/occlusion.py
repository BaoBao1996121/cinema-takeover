"""Measure how much of a face is masked by its own costume on the final rail.
The comparison is rendered with the same actor poses and film camera twice.
It's a review signal, not a surface intersection test.
"""
import sys,time,json,argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cutlist import Edit
from cabin import Cabin
import gpu as g

def compare(stage,k,n):
    cam=stage.at(k,n)
    stage.measure=2.
    stage.skin_on=False
    dressed=stage.render(*cam)
    hide={i:c.items.pop('tunic') for i,c in stage.cast.items()}
    try:bare=stage.render(*cam)
    finally:
        for i,c in stage.cast.items():c.items['tunic']=hide[i]
    part=lambda p:np.rint(p).astype('u1')
    m=part(bare[:,:,0])
    seat=part(bare[:,:,2])
    cost=(part(dressed[:,:,1])==1)&(seat==part(dressed[:,:,2]))
    rows={}
    for name,roles in [('face',(20,)),('mouth',(53,54)),('eyes',(51,52)),('headset',(22,))]:
        ok=(m==roles[0])
        if len(roles)>1:ok|=m==roles[1]
        count=np.bincount(seat[ok],minlength=5)
        lost=np.bincount(seat[ok&cost],minlength=5)
        for i in stage.cast:
            if count[i]>=9:
                rows.setdefault(i,{})[name]=dict(pixels=int(count[i]),occluded=int(lost[i]),percent=round(float(100*lost[i]/count[i]),3))
    return rows

def run(dest,width,step=1):
    start=time.monotonic()
    stage=Cabin(width,round(width*692/1920),False,False)
    scores={};frames=[]
    for cue in Edit('inside').rails:
        shots=[]
        for n in range(cue.start,cue.end,step):
            rows=compare(stage,cue.shot,n)
            if g.GetError():raise RuntimeError('Geometry pass failed')
            for i,metrics in rows.items():
                for name,stat in metrics.items():
                    item=scores.setdefault(i,{}).setdefault(name,{'frames':0,'any':0,'samples':0,'hidden':0,'maximum':-1})
                    item['frames']+=1
                    item['samples']+=stat['pixels']
                    item['any']+=int(stat['occluded']>0)
                    item['hidden']+=stat['occluded']
                    if stat['percent']>item['maximum']:
                        item.update(maximum=stat['percent'],frame=n,shot=cue.shot,pixels=stat['pixels'],occluded=stat['occluded'])
            shots.append((n,rows))
        print(cue.shot,len(shots),flush=True)
        frames.extend(shots)
    for i,case in scores.items():print('Seat',i,[(k,q['frame'],q['maximum']) for k,q in case.items()],flush=True)
    data=dict(count=len(frames),width=width,seconds=round(time.monotonic()-start,3),summary=scores,frames=frames)
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--width',type=int,default=1056)
    parser.add_argument('--step',type=int,default=1)
    a=parser.parse_args()
    run(a.output,a.width,a.step)

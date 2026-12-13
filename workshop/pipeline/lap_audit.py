"""Contact check in each performer's local centimetres.

Rasterize the upper envelope of the actual trousers. Play the same arm
tracks, interpolation and secondary wrist motion as the vertex shader.
This test cannot see a finger crossing a neighbour's hand or a buckle.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import json
import numpy as np
from blocking import StageMarks
from cutlist import Edit

from seat_contact import heightmap

def smooth(a,b,value):
    x=((value-a)/(b-a)).clip(0.,1.)
    return x*x*(3.-2.*x)

class Check:
    def __init__(self,i):
        self.i=i
        self.base=root=ROOT/'asset'/('crew%02d'%i)
        self.distance=heightmap(root/'trousers.npz')
        self.fingers={}
        if i in (2,3):
            with np.load(root/'transition.npz') as pack:
                self.keys=pack['keys']
                self.track=pack['hands'][:,:,:3].astype('f')/320.
    def pose(self,arm,u,motion):
        if arm not in self.fingers:
            name='hands'+('_'+arm if arm else '')+'.npz'
            with np.load(self.base/name) as src:
                self.fingers[arm]=src['vertices'][:,:3].copy()
        v=self.fingers[arm].copy()
        if arm in ('point','raise'):
            j=max(1,min(len(self.keys)-1,int(np.searchsorted(self.keys,u))))
            r=(u-self.keys[j-1])/(self.keys[j]-self.keys[j-1])
            v+=self.track[j-1]*(1-r)+self.track[j]*r
        x,y,z=v.T
        if self.i==2:
            w=(1.-smooth(-4.5,3.6,x))*motion[2]
            y+=w+motion[0]*smooth(7.,20.,z)
            x+=.981*w
        if self.i==1:
            w=smooth(5.89,6.871,x)
            y+=w*motion[0]*(2.932+4.23*smooth(20.,37.,z))+(1.-w)*motion[1]*.676
            x+=w*motion[0]*1.088
            x+=w*motion[0]*smooth(29.,34.,z)*(x-14.)*.327
        return v
    def audit(self,stage,edit):
        stats={}
        frames={}
        for step in range(edit.length):
            c,n=edit.sample(step)
            arm,u,m=stage.gesture(self.i,c.shot,n)
            key=arm,u,*m
            label=arm or 'lap'
            if key not in stats:
                v=self.pose(arm,u,m)
                d=self.distance(v)
                stats[key]=(float(d.min(initial=200.)),float((d<-.25).sum()/len(v)))
            frames.setdefault(label,[]).append((*stats[key],int(n)))
        report={}
        for label,series in frames.items():
            depth,_,src=min(series)
            bad=max(x[1] for x in series)
            report[label]=dict(source=src,frames=len(series),min_cm=round(depth,3),
                               below_quarter_cm_percent=round(100*bad,3),
                               passed=depth>=-.58 and bad<=.002)
        return report

def audit():
    stage=StageMarks()
    edit=Edit('inside')
    result={i:Check(i).audit(stage,edit) for i in stage.seats}
    doc={'check':'vertical clearance between hand vertices and topmost trousers triangle in cm',
         'tolerance':'up to 5.8 mm peak & <=0.2% of vertices under cloth by >2.5 mm, per frame',
         'grid_mm':round(10./12.,3),'frames_per_performer':edit.length,'performers':result}
    print(json.dumps(result,indent=1))
    (ROOT/'evidence'/'lap_audit.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
    return all(p['passed'] for i in result.values() for p in i.values())
if __name__=='__main__':
    if not audit():raise SystemExit('Hands need review')

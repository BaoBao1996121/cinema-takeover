"""Small lighting books. The player blends between keys within one shot."""
from bisect import bisect_right
import numpy as np
import gpu as g
from cutlist import ROOT

W,H=384,208
PER_ROW=8
def place(i):return (W*(i%PER_ROW),H*(i//PER_ROW))
class Luminary:
    def __init__(self,seat):
        self.keys={}
        file=ROOT/'asset'/'cabin'/f'lighting{seat:02d}.npz'
        if not file.is_file():return
        with np.load(file) as f:
            frames=f['entries']
            x=np.ascontiguousarray(f['values'],'u1')
        if x.ndim!=3 or x.shape[1:]!=(W*PER_ROW,3) or x.shape[0]%H:raise ValueError(file.name)
        self.tex=g.Tex(x.shape[1],x.shape[0],32849,data=x)
        for j,(k,n) in enumerate(frames):
            ns,pos=self.keys.setdefault(int(k),([],[]))
            ns.append(int(n));pos.append(place(j))
    def uniforms(self,k,n,amount,join=(0,0.),end=0):
        other,blend=join
        a=1.-blend if k in self.keys else 0.
        b=blend if other in self.keys else 0.
        if not amount or a+b<.0001:return dict(lightingStrength=0.)
        rect=self.keys[other][1][end] if b else (0.,0.)
        if a:
            frames,offset=self.keys[k]
            i=max(0,bisect_right(frames,n)-1)
            j=min(i+1,len(frames)-1)
            u=min(1.,max(0.,(n-frames[i])/max(1,frames[j]-frames[i])))
            base=offset[i]+offset[j]
        else:base=rect+rect;u=0.
        return dict(lightingStrength=float(amount*(a+b)),lightingBook=self.tex,lightingPhase=u,
                    lightingRect=base,lightLink=(rect[0],rect[1],b/(a+b)))

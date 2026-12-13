"""Bind illumination to the source clock without retaining screen space maps.

Each light probe is a fixed metering window on a structure or garment where
the sun breaks through. The output is six light controls per frame. Titles,
faces and full image textures never enter the playback file.
"""
from pathlib import Path
import cv2,time,json,os
import numpy as np
from scipy.ndimage import gaussian_filter1d
from proof import BASE
import sys
sys.path.insert(0,str(BASE))
from cutlist import Edit
from vault import Vault
BARS={
    39:[(676,87,122,172),(1310,102,103,120),(1328,291,116,194),(889,44,164,62),(1410,449,78,33)],
    42:[(1448,5,186,111),(682,213,77,196),(311,430,131,122)],
    43:[(1800,88,111,238),(1588,97,106,108),(509,90,154,199),(822,346,53,103),(1033,399,133,120),(124,432,86,56)],
    44:[(1298,67,112,133),(54,98,191,104),(918,62,213,110),(574,40,171,148),(456,313,145,130),(1157,380,92,182)],
}
BARS.update({45:BARS[43],46:BARS[44]})
def control(value,lo,hi):
    return np.clip((value-lo)/(hi-lo),0.,1.)
def metering(src,k):
    y=cv2.cvtColor(src,cv2.COLOR_BGR2GRAY)
    return np.array([np.percentile(y[j:j+h,i:i+w],91) for i,j,w,h in BARS[k]],dtype='f')
def signals(k,values):
    # Window, passenger light, sky baffle, rim, lower body bounce, haze.
    M=gaussian_filter1d(np.float32(values),.815,axis=0,mode='nearest').T
    c=lambda x:np.full(M.shape[1],x)
    if k==39:
        seat=control((M[0]+M[1])*.5,113.,155.)
        sleeve=control(M[2],120.,218.)
        beam=.51*seat+.49*sleeve
        panel=control(M[3],92.,183.)
        return .036+.461*panel,beam,.511+.36*panel,.17+beam*.83,.1+.396*beam,.032+.029*panel
    if k==42:
        panel=control(M[0],75.,171.)
        light=control(M[1],68.,128.)
        return .01+.583*panel,light*.413,.26+.68*panel,.186+light*.239,.106+.122*light,.011+.027*panel
    if k in (43,45):
        panel=control(.332*M[0]+.668*M[1],87.,201.)
        if k==43:
            return panel,c(.0),.14+.806*panel,.091+.117*panel,.036+.033*panel,.023+.082*panel
        light=control(.5*M[3]+.5*M[5],103.,200.)
        return panel,light,.09+.81*panel,.254+.642*light,.23+.53*light,.036+.104*panel
    if k in (44,46):
        panel=control(M[0],107.,229.)
        hair=control(M[3],84.,145.)
        bounce=control(M[5],58.,81.)
        return c(.12),hair,.32+.672*panel,.37+.585*hair,.15+.312*bounce,.022+.178*hair
    raise ValueError(k)
def bake():
    v=Vault()
    try:
        data={}
        report={}
        for c in Edit('inside').rails:
            k=c.shot
            values=[metering(v.decode(n)[0],k) for n in range(c.start,c.end)]
            a=np.float32(signals(k,values)).T
            if a.shape!=(c.end-c.start,6) or not np.isfinite(a).all():raise ValueError(k)
            data[str(k)]=np.column_stack([np.arange(c.start,c.end),a]).astype('f')
            report[str(k)]=dict(start=c.start,end=c.end,regions=BARS[k],
                low=np.round(a.min(0),3).tolist(),high=np.round(a.max(0),3).tolist())
            print(k,len(a),np.round(a.mean(0),3),flush=True)
    finally:v.close()
    folder=BASE/'asset'/'cabin';folder.mkdir(exist_ok=True,parents=True)
    np.savez(folder/'illumination.npz',**data)
    (BASE/'evidence'/'illumination.json').write_text(json.dumps(dict(
        schema=1,channels=['window','beam','sky','rim','bounce','haze'],shots=report),indent=2)+'\n')
if __name__=='__main__':bake()

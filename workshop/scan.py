"""Validate continuous 24 fps timing and render the director camera. Writes no movie frames."""
import time,json,sys,math
from pathlib import Path
import numpy as np
from scene import Stage
import cut
def run(step=1,output=Path('scan.json'),select=()):
    points=cut.shots
    assert points[0]['frame']==27360 and points[-1]['end']==49080
    assert all(x['end']==y['frame'] for x,y in zip(points,points[1:]))
    stage=Stage(320,180);stage.shutter=0.
    flags=[];n=0;poses=0;start=time.perf_counter()
    for i,m in enumerate(points):
        if select and i not in select:continue
        first=m['frame'];stop=m['end']
        for k in range(first,stop):
            t=k/24.;poses+=1
            assert cut.index(t)==i
            e,d,r,q,f=stage.free=cut.framing(t)
            basis=np.array([d,r,q])
            assert np.isfinite(e).all() and np.isfinite(f) and f>0 and abs(basis@basis.T-np.eye(3)).max()<1.e-5,(i,k)
            if (k-first)%step and k!=stop-1:continue
            x=stage.render(t,1)
            gray=x[::5,::5,1];sigma=gray.std()
            if sigma<10. or gray.mean()<14. or gray.mean()>250.:
                flags.append([i,k,round(float(sigma),2)])
            n+=1
        if i%50==0:print('segment',i,poses,n,'flags',len(flags),'elapsed',round(time.perf_counter()-start,1),flush=True)
    result=dict(segments=len(select) or len(points),poses=poses,rendered=n,step=step,resolution='320x180',seconds=round(time.perf_counter()-start,2),low_contrast=flags)
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('ALL',poses,n,len(flags),sorted({row[0] for row in flags}),result['seconds'])
if __name__=='__main__':run(int(sys.argv[1]) if len(sys.argv)>1 else 1)

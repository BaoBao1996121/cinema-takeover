"""Frame timings of the independent character. Offline tests include draw
and UI composite, exclude display sync, image readback and movie decoding.
Each render is synchronised with glFinish for an unambiguous CPU wall time.
"""
import sys,math,time,json,os
from pathlib import Path
import numpy as np
from portrait_view import Controls,Surface,Portrait,ROOT,g
def benchmark(w=1920,frames=120):
    t0=time.perf_counter()
    h=w*9//16
    s=Portrait(w,h,True);st=Controls(s);screen=Surface(w,h)
    stats={'resolution':[w,h],'samples_per_frame':1,'movie_layers':False,'gpu':g.GetString(0x1F01).decode(),
           'triangles':sum(i.n//3 for i in [s.head]+[it[0] for it in s.others]),
           'scope':'synchronized OpenGL + UI, no swap/readback, no playback cap, static pose, moving camera'}
    screen.render(st,1);g.Finish()
    stats['load_seconds']=time.perf_counter()-t0
    runs=[]
    for index in (0,2,3):
        st.reset(index);st.choice=-1
        for _ in range(5):screen.render(st,1)
        g.Finish()
        times=[]
        for j in range(frames):
            now=time.perf_counter()
            st.az=-18.+360.*j/frames
            screen.render(st,1);g.Finish()
            times.append((time.perf_counter()-now)*1000)
        runs.append({'index':index,'samples':frames,'ms_mean':float(np.mean(times)),'ms_p95':np.percentile(times,95),'fps':float(1000/np.mean(times))})
    stats['orbit']=runs
    print(json.dumps(stats,indent=1))
    return stats
if __name__=='__main__':
    data=benchmark()
    (ROOT/'evidence'/'rider_benchmark.json').write_text(json.dumps(data,indent=2)+'\n')

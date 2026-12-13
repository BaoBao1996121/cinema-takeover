"""Geometric and temporal checks independent of the live GL drawing path."""
import sys,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from gantry import params,camera
from cutlist import Edit

def audit():
    doc={'gate':[1920,692],'unit':'px','note':'Reprojection on manually surveyed constraints. In-sample, not a likeness score.','shots':{}}
    for c in Edit('outside').rails:
        k=c.shot
        path=ROOT/'evidence'/f'cam{k}.json'
        ev=json.loads(path.read_text('utf-8-sig'))
        assert ev['interval']==[c.start,c.end] and len(ev['frames'])==c.length
        assert sorted(map(int,ev['frames']))==list(range(c.start,c.end))
        ties=np.concatenate(list(ev['survey_error_px'].values()))
        v=[]
        for j in range(c.length*2-1):
            y=params(c.start+j*.5,k)
            e,d,r,u,f=camera(y,np.zeros(3))
            assert abs(d@r)<1.e-8 and abs(r@u)<1.e-8 and abs(d@u)<1.e-8
            assert abs(np.cross(r,d)@u-1.)<1.e-8 and f>=100. and y[3]>18. and np.isfinite(y).all()
            assert abs(-e@d-y[3])<.00001
            v.append((e,d,r,u))
        v=np.array(v)
        spin=np.degrees(np.arccos((v[1:,1]*v[:-1,1]).sum(1).clip(-1.,1.)))*2.
        step=np.linalg.norm(v[1:,0]-v[:-1,0],axis=1)*2.
        assert max(spin)<(31. if k==14 else 8.)
        report={'frames':c.length,'manual_landmarks':len(ties),'median_px':round(float(np.median(ties)),3),
                'p90_px':round(float(np.quantile(ties,.9)),3),'worst_px':round(float(ties.max()),3),
                'peak_deg_frame':round(float(spin.max()),3),'peak_relative_units_frame':round(float(step.max()),3)}
        print(k,report)
        doc['shots'][k]=report
    name=ROOT/'evidence'/'camera_survey.json'
    name.write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
    return doc
if __name__=='__main__':audit()

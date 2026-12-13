"""Check motion in cabin coordinates, including the cuts the viewer can outlive.
The break after shot 39 is an intentional time jump. Only adjacent source
frames are linked. Optional renders keep the camera fixed in the cabin.
"""
from pathlib import Path
import sys,argparse,json,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cutlist import Edit
import numpy as np
from blocking import StageMarks,chain
from PIL import Image,ImageDraw,ImageFont
def delta(a,b):
    R=a['root']@a['head']
    S=b['root']@b['head']
    Q=R[:3,:3]@S[:3,:3].T/(a['scale']*b['scale'])
    eyes=[0.,2.43,1.96]
    deg=math.degrees(math.acos(np.clip((np.trace(Q)-1.)*.5,-1.,1.)))
    return dict(eye_cm=round(float(np.linalg.norm(chain(R,eyes)-chain(S,eyes))),4),
                turn_deg=round(deg,4),
                shoulder_cm=round(float(np.linalg.norm(a['root'][:3,3]-b['root'][:3,3])),4),
                expression=round(float(np.max(np.abs(a['morph']-b['morph']))),4),
                action=round(float(np.max(np.abs(a['motion']-b['motion']))),4))
def track():
    edit=Edit('inside')
    stage=StageMarks()
    changes=[];cuts=[];prev=None;faces={}
    for c in edit.rails:
        for n in range(c.start,c.end):
            stage.frame(c.shot,n)
            if prev and n==prev[0]+1:
                for i,q in stage.marks.items():
                    row=dict(n=n,seat=i,**delta(prev[1][i],q))
                    changes.append(row)
                    if n==c.start:cuts.append(row)
            prev=(n,stage.marks)
    def stats(rows):
        return {k:max((r[k],r['n'],r['seat']) for r in rows) for k in ('eye_cm','turn_deg','shoulder_cm','expression','action')}
    return dict(continuous_pairs=len(changes),joints=len(cuts),junctions=stats(cuts),all=stats(changes),cuts=cuts)
def stills(folder,data,width):
    from cabin import Cabin,orbit
    from turnbook import yawcam
    edit=Edit('inside')
    h=round(width*692/1920)
    stage=Cabin(width,h);stage.dof=.218
    duos=np.array(sorted({r['n'] for r in data['cuts']}))
    side=min(212,h)
    sheet=Image.new('RGB',(4*(side*2+10)+12,5*(side+25)+56),'#0c171e')
    pen=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('consolab.ttf',16)
    data['fixed_camera']=[]
    data['gate_width']=width
    for j,n in enumerate(duos.tolist()):
        c=edit.cue(edit.locate(n-1))
        other=edit.cue(edit.locate(n))
        stage.at(c.shot,n-1)
        olds=stage.flow.marks
        x=12+j*(side*2+10)
        pen.text((x,10),f'{n-1} / {n}     {c.shot} > {other.shot}',font=font,fill='#7bd9ce')
        for i in [1,2,3,4,0]:
            if i:cam,dist=yawcam(olds[i],0.)
            else:cam,dist=orbit(6.,10.,219.,(-26.,-15.,1.),610.),-1.
            y=39+(i-1 if i else 4)*(side+25)
            samples=[]
            for k in [0,1]:
                stage.at((c,other)[k].shot,n-1+k)
                a=stage.render(cam,np.zeros(2),ss=2,focus=dist)
                if i:a=a[:,(width-h)//2:(width-h)//2+h]
                samples.append(a)
                pic=Image.fromarray(a)
                pic.thumbnail((side,side),Image.Resampling.LANCZOS)
                sheet.paste(pic,(x+side*k,y))
            v=np.abs(np.subtract(*samples,dtype=np.float32))
            mean=round(float(v.mean()),2);peak=round(float(np.percentile(v,95)),2)
            data['fixed_camera'].append(dict(n=n,seat=i,mean=mean,p95=peak))
            pen.text((x,y+(side if i else round(side*h/width))),f"{'Seat '+str(i) if i else 'Row'}   {mean}  /  {peak}",font=font,fill='#a1b9c2')
    sheet.save(folder/'passage.jpg',quality=96,subsampling=0)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path);p.add_argument('--render',type=int,default=0)
    a=p.parse_args()
    a.dest.mkdir(exist_ok=True,parents=True)
    data=track()
    print('Offsets at edits, then all steps',data['junctions'],data['all'],flush=True)
    if a.render:
        stills(a.dest,data,a.render)
        print('Seat and row differences:',np.array([r['mean'] for r in data['fixed_camera']]).reshape(-1,5))
    (a.dest/'passage.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8')
if __name__=='__main__':main()

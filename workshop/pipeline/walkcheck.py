"""In-cabin free-lens regression. Step the actual movement and inspect the
float depth target; zero depth indicates a ray that left the set.
"""
from pathlib import Path
import os,sys,math,json,argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cabin import Cabin
from cutlist import Edit
from dolly import Lens, Clearance, norm,unit
import gpu as g

def test(dest,width,full):
    dest.mkdir(exist_ok=True,parents=True)
    h=round(width*692/1920);s=Cabin(width,h)
    guard=Clearance()
    lens=Lens(guard);lens.gate=h/width
    stats=[];waypoints=[];frames=[];returns=[]
    def exposure(tag,draw=False):
        cam,off=lens.view()
        s.dof=.218 if lens.moved else 1.
        x=s.render(cam,off,ss=1,focus=lens.focus(),display=not draw)
        s.geo.use()
        z=np.empty((h,width,4),'f')
        g.ReadPixels(0,0,width,h,g.RGBA,g.FLOAT,g.pointer(z))
        missed=(np.abs(z[...,3])<.00001)|(~np.isfinite(z).all(axis=2))
        fraction=round(float(np.mean(missed)),7)
        severe=round(float((abs(z[...,3])<1.4).mean()),7)
        stats.append(dict(label=tag,void=fraction,close=severe))
        if draw:
            im=Image.fromarray(x).resize((420,round(420*h/width)),Image.Resampling.LANCZOS)
            frames.append((tag,im))
    def directions(tag,draw=False):
        lens.moved=True
        for j,d in enumerate(((0,0,1),(1,0,0),(-1,0,0),(0,0,-1),(0,-1,.024),(0,1,-.024))):
            lens.direct(np.array(d,dtype=float))
            exposure(f'{tag} axis{j}',draw and j<4)
    for rail in Edit('inside').rails:
        k=rail.shot;n=rail.start
        film=s.at(k,n)
        lens.match(k,n,film,s.flow)
        eye=lens.eye.copy()
        directions(str(k),k in (39,43))
        lens.match(k,n,film,s.flow)
        lens.f=411.
        directions(str(k)+' wide',k in (39,43))
        lens.match(k,n,film,s.flow)
        pos=[]
        for j in range(72):
            lens.keys(1/30.,{ord('W')})
            pos.append(lens.eye.copy())
            if j in (5,17,28,43,54,71):
                exposure(f'{k} W{j}',k in (39,42,43) and j in (5,17,28,43))
        delta=float(np.max(np.linalg.norm(np.diff(np.vstack([eye,pos]),axis=0),axis=1)))
        waypoints.append(dict(shot=k,initial=eye.round(2).tolist(),final=lens.eye.round(2).tolist(),
                              travel=round(norm(eye-lens.eye),2),peak=round(delta,2),blocked=bool(guard.test(lens.eye))))
        if full:
            # Begin on the cabin side of each sliding wall. Visit the
            # far side and retrace the route using the actual W/S keys.
            if k in (39,42,43,45):
                lens.match(k,n,film,s.flow)
                axis=2 if k in (39,42) else 0
                d=np.zeros(3);d[axis]=1. if axis==2 else -1.
                a=np.array([-4.,56.,148.]) if axis==2 else np.array([-162.,56.,149.])
                lens.eye=a.copy();lens.f=588.;lens.direct(d);lens.moved=True
                assert not guard.test(a)
                for _ in range(94):lens.keys(1/30.,{ord('W')})
                endpoint=lens.eye.copy()
                exposure(f'{k} forward door')
                for _ in range(132):
                    if d@(lens.eye-a)<1.:break
                    lens.keys(1/30.,{ord('S')})
                exposure(f'{k} through hatch')
                returns.append(dict(shot=k,axis=axis,excursion=round(float(d@(endpoint-a)),2),
                                    returned=bool(d@(lens.eye-a)<1.),
                                    crossed=bool(endpoint[2]>1120. if axis==2 else endpoint[0]<-328.)))
                lens.match(k,n,film,s.flow)
            for t in (0,1,2,3,4,5):
                lens.preset(t)
                directions(f'{k} mark{t+1}')
    if full:
        for x in (-343.,-265.,-211.,-36.,195.):
            for z in (-41.,143.,211.,254.,378.,721.,1150.):
                p=guard.bound(np.array([x,51.,z]))
                if guard.test(p):continue
                lens.eye=p;lens.f=315.
                directions(f'aisle {int(p[0])}/{int(p[2])}')
    table={'frames':len(stats),'max_void':max(r['void'] for r in stats),
           'max_near':max(r['close'] for r in stats),'routes':waypoints,'returns':returns,
           'worst':sorted(stats,key=lambda r:-r['void'])[:10]}
    (dest/'walk.json').write_text(json.dumps(table,indent=2)+'\n',encoding='utf8')
    print('views',len(stats),'void',table['max_void'],'near',table['max_near'],'worst',table['worst'][:3])
    print('travel cm',[(r['shot'],r['travel'],r['blocked']) for r in waypoints])
    if full:print('return trips',returns)
    if frames:
        w,h=frames[0][1].size
        h+=27
        pic=Image.new('RGB',(4*w,math.ceil(len(frames)/4)*h),'#0b141a')
        draw=ImageDraw.Draw(pic)
        font=ImageFont.truetype('consola.ttf',16)
        for i,(name,item) in enumerate(frames):
            x=i%4*w;y=i//4*h
            pic.paste(item,(x,y))
            draw.text((x+9,y+item.height+3),name,'#91dacf',font=font)
        pic.save(dest/'walk.jpg',quality=96,subsampling=0)
    return table

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--width',type=int,default=672)
    p.add_argument('--full',action='store_true')
    args=p.parse_args()
    result=test(args.output,args.width,args.full)
    if (result['max_void']>.001 or any(r['blocked'] for r in result['routes']) or
        any(not (r['returned'] and r['crossed']) for r in result['returns'])):sys.exit(2)

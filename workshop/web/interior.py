"""Produce room geometry, sparse facial deformations and time-local UV charts.
Nothing in these bundles is a frame of the film or a flattened face plane.
"""
import io, math, json, struct
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image
from meshpack import ASSET, Bundle, wire
from reduce_models import PARTS, POSES
from cutlist import Edit
CUT=Edit('inside')
CABIN=ASSET/'cabin'

def seat(i):return ASSET/f'crew{i:02d}'
def get(cache,key):
    with np.load(cache/'reduced'/(key+'.npz')) as pack:
        return pack['v'],pack['idx'],pack['original']
def space(cache):
    s=Bundle('cabin')
    for key in PARTS:
        s.mesh('hall_'+key,*get(cache,'cabin-'+key)[:2])
    s.mesh('chair',*get(cache,'crew01-chair')[:2])
    s.picture('upholstery',CABIN/'interior.png',91,.8125,aniso=4)
    s.json('walls',PARTS)
    return s

def volume(cache):
    s=Bundle('lightgrid')
    with np.load(CABIN/'bounce.npz') as a:
        s.array('setCells',a['index'],nearest=True,volume=True)
        field=a['values']
        # The signed field is very smooth. Quantising one low bit of red
        # and green (and the lowest two of blue/alpha) compresses empty space.
        field=(np.minimum(255,field.astype(int)+1)&252).astype('u1')
        s.array('setLight',field,volume=True)
        s.json('gridOrigin',[*a['origin'],1./float(a['pitch'])])
    return s

def actor(cache,i):
    name=f'crew{i:02}'
    s=Bundle('cast'+str(i))
    v,idx,_=get(cache,name+'-head')
    hair=np.isin(v[idx[:,0],9],[23,24])
    s.mesh('head'+str(i),v,idx[~hair])
    s.mesh('hair'+str(i),v,idx[hair])
    if i==4:s.mesh('specs4',*get(cache,name+'-personal')[:2])
    if i==1:s.mesh('roses1',*get(cache,name+'-roses')[:2])
    for part in ('trousers','tunic','hands','sleeves'):
        s.mesh(part+str(i),*get(cache,name+'-'+part)[:2])
    with np.load(seat(i)/'expression.npz') as a:
        v,idx=a['vertices'],a['triangles']
        assert len(np.unique(idx))==len(v)
        s.mesh('expression'+str(i),v,idx)
        eyes=np.concatenate([v[v[:,9]==k,:2].mean(0,dtype='d') for k in (51,52)])
        s.json('pupil'+str(i),eyes)
        stops=[0]
        addresses=[];movement=[]
        for offset in a['deltas']:
            ids=np.flatnonzero(np.max(abs(offset),axis=1)>.00037)
            addresses.append(ids)
            movement.append(np.rint(offset[ids]*8704).astype('i2'))
            stops.append(stops[-1]+len(ids))
        s.array('address'+str(i),np.concatenate(addresses),'u2',delta=True)
        s.array('delta'+str(i),np.concatenate(movement),'i2',delta=True)
        s.json('signals'+str(i),[stops,a['channels']])
    root=seat(i)
    for key,quality,scale in [('portrait',94,.75),('observation',94,1.),('contact',93,.625),('costume',93,.625)]:
        s.picture(key+str(i),root/(key+'.png'),quality,scale,aniso=4)
    return s

def gesture(cache,i):
    s=Bundle('act'+str(i))
    name=f'crew{i:02}'
    with np.load(seat(i)/'transition.npz') as transition:
        s.json('armKeys'+str(i),transition['keys'])
        for suffix in POSES[i][1:]:
            for part in ('sleeves','hands'):
                key=part+suffix
                v,idx,original=get(cache,name+'-'+key)
                s.mesh(key+str(i),v,idx)
                if suffix in ('_point','_raise'):
                    # Keep attributes for a whole vertex adjacent on the GPU.
                    # Component step after quantisation: .0125 cm, .00054 rad.
                    a=transition[part][:,original].astype('f')/[4,4,4,8,8,8]
                    data=np.rint(a).astype('i2')
                    # Encode spatially, with each key laid after the previous.
                    s.array('deform'+key+str(i),data.reshape(-1,6),delta=True)
    return s

def lightbook(cache):
    s=Bundle('lamps')
    for i in range(1,5):
        with np.load(CABIN/f'lighting{i:02}.npz') as a:
            value=a['values']
            s.picture('lamp'+str(i),value,91,.625,mip=False)
            s.json('lampSheet'+str(i),dict(size=[value.shape[1],value.shape[0]],entries=a['entries']))
    return s

def flattened(m):
    return np.asarray(m).T.ravel().tolist()

def costume(cache,i):
    from weaving import ear_anchors
    s=Bundle('dress'+str(i))
    with np.load(CABIN/f'tailor{i:02}.npz') as a:
        col=a['color'];mask=a['support'];books=json.loads(str(a['meta']))
    h,w=col.shape[:2]
    s.picture('fabric'+str(i),col,91,.545,aniso=4)
    # ID and depth are numeric data, not display color. Retain nearest
    # texels. Four low depth bits correspond to a sixteenth of a cm.
    scale=.5
    dest=Image.fromarray(mask).resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    mask=np.array(dest)
    mask[:,:,1]&=240
    s.array('fabricMask'+str(i),mask,plain=True,nearest=True)
    arrays={key:[] for key in ['gRect','gPlace','gPosture','baseMap','chairMap','headMap','anchorL','anchorR']}
    observations=[]
    for row in books:
        x,y,r,b=row['rect']
        u,v,_,_=row['crop'];scale=row['scale']
        arrays['gRect'].extend([x/w,y/h,r/w,b/h])
        arrays['gPlace'].extend([(x-u)/w,(y-v)/h,1920*scale/w,692*scale/h])
        arrays['gPosture'].extend(row['posture'])
        rest=np.linalg.solve(np.asarray(row['base']),np.asarray(row['head']))
        l,r=ear_anchors(rest)
        arrays['anchorL'].extend(l);arrays['anchorR'].extend(r)
        for k in ['base','chair','head']:arrays[k+'Map'].extend(flattened(row[k]))
        observations.append([row['n'],row['pose'],row['quality']])
    s.json('weave'+str(i),dict(arrays=arrays,keys=observations))
    return s

class UV:
    def __init__(self,path):
        self.data=path.read_bytes()
        magic,self.width,count=struct.unpack_from('<8sII',self.data)
        assert magic==b'RHSKIN01'
        self.rows={}
        for j in range(count):
            n,p,length=struct.unpack_from('<IQQ',self.data,16+j*20)
            rgb,a=struct.unpack_from('<II',self.data,p)
            assert rgb+a+8==length
            self.rows[n]=(p+8,p+8+rgb,p+length)
    def read(self,n,sz):
        a,b,c=self.rows[n]
        def tile(data):
            im=Image.open(io.BytesIO(data))
            if self.width!=sz:im=im.resize((sz,sz),Image.Resampling.LANCZOS)
            return im
        rgb=tile(self.data[a:b]).convert('RGB')
        alpha=tile(self.data[b:c]).convert('L')
        rgb.putalpha(alpha.point(lambda v:round(v/8.5)*8.5))
        return rgb

def surface(q):
    if 'surface' in q:
        a,b,t=q['surface']
        return int(a),int(b),float(t)
    a=q['source']
    n=int(a)
    return n,min(n+1,q['last']) if a-n>0 else n,float(a-n)

def performance():
    from blocking import StageMarks
    from crosscut import ExposureField
    flow=StageMarks()
    with np.load(CABIN/'illumination.npz') as lights:
        light={int(k):lights[k] for k in lights.files}
    field=ExposureField(flow,light)
    ranges={};fills={}
    for i in flow.seats:
        with np.load(seat(i)/'aperture.npz') as a:
            ranges[i]={int(n):np.r_[width,sight] for n,width,sight in zip(a['frame'],a['width'],a['sight'])}
        with np.load(seat(i)/'relight.npz') as l:
            if 'frame' in l:fills[i]=dict(zip(map(int,l['frame']),l['color']/255.))
            else:fills[i]=dict(zip(ranges[i],np.concatenate([l[k] for k in l.files])/255.))
    profiles={i:{'wide':set(),'close':set()} for i in flow.seats}
    pack=Bundle('performance')
    for c in CUT.rails:
        k=c.shot
        shots=[]
        tracks={i:[] for i in flow.seats}
        for n in range(c.start,c.end):
            flow.frame(k,n)
            cam,off=flow.film()
            qs=flow.marks
            m=qs[flow.primary]
            at=m['root']@m['head']@[.0,2.621,2.732,1.]
            shots.append(np.r_[*cam,off,flow.pivot,at[:3],light[k][n-c.start,1:]])
            for i,q in qs.items():
                root=q['root']
                inv=np.eye(4)
                inv[:3,:3]=root[:3,:3].T/q['scale']**2
                inv[:3,3]=-inv[:3,:3]@root[:3,3]
                t,u,phase=surface(q)
                if t not in ranges[i]:raise ValueError((i,n,t))
                if u not in ranges[i]:u=t;phase=0.
                profiles[i]['wide' if k==39 else 'close'].update([t,u])
                face=ranges[i][t]*(1.-phase)+ranges[i][u]*phase
                tint=fills[i][t]*(1.-phase)+fills[i][u]*phase
                tracks[i].append(np.r_[root.T.ravel(),inv.T.ravel(),q['head'].T.ravel(),
                    (inv@q['chair']).T.ravel(),q['scale'],q['look'],q['motion'],q['morph'],
                    ('','held','point','raise').index(q['arm']),q['fraction'],t,u,phase,face,tint])
        pack.array('scene'+str(k),shots,'<f4')
        for i,rows in tracks.items():pack.array('stage%d_%d'%(k,i),rows,'<f4')
    pack.json('sequence',dict(suns=field.suns,eyes=field.eyes,links=field.links,
        lights={k:[a[0,1:],a[-1,1:]] for k,a in light.items()}))
    return pack,profiles

def faces(i,profile):
    # Pack every required mouth/eye observation and local skin tile.
    # Adjacent faces never share a mip footprint at their UV borders.
    head=UV(seat(i)/'skin.rhs')
    detail=UV(seat(i)/'aperture.rhs')
    cache={}
    out=Bundle('skin'+str(i))
    def tile_set(frames,res,lids,quality):
        span=res+lids
        ncol=min(4096//span, max(1,math.ceil(math.sqrt(len(frames)*res/span))))
        nrow=4032//res
        block=ncol*nrow
        for start in range(0,len(frames),block):
            index=sorted(frames)[start:start+block]
            width=min(len(index),ncol)*span
            height=math.ceil(len(index)/ncol)*res
            sheet=Image.new('RGBA',(width,height))
            name='uv%d_%d'%(i,len(out.items))
            for j,n in enumerate(index):
                x,y=(j%ncol)*span,(j//ncol)*res
                sheet.paste(head.read(n,res),(x,y))
                sheet.paste(detail.read(n,lids),(x+res,y))
                cache[n]=[name,[x/width,y/height,res/width,res/height],
                    [(x+res)/width,y/height,lids/width,lids/height],math.log2(res/head.width)]
            out.picture(name,sheet,quality)
    tile_set(profile['wide']-profile['close'],160,112,84)
    tile_set(profile['close'],320 if i in (1,2) else 192,160,91 if i in (1,2) else 86)
    out.json('pages'+str(i),cache)
    return out

def labels():
    names={'performance':'表演轨迹','cabin':'舱内空间','lamps':'灯光','lightgrid':'环境光'}
    for i in range(1,5):
        names[f'cast{i}']='乘员 '+str(i)
        names[f'skin{i}']='表情 '+str(i)
        if i in (2,3):names[f'act{i}']='手势 '+str(i)
    return names

def produce(root,selection=None):
    out=root/'build'
    def save(s):
        (out/(s.key+'.json')).write_bytes(wire(s.emit(out)))
    for k,fn in [('cabin',space),('lightgrid',volume),('lamps',lightbook)]:
        if not selection or k in selection:save(fn(root))
    if not selection or any(k.startswith(('skin','performance')) for k in selection):
        pack,profile=performance()
        save(pack)
        for i in range(1,5):
            if not selection or f'skin{i}' in selection:save(faces(i,profile[i]))
    for i in range(1,5):
        if not selection or f'cast{i}' in selection:save(actor(root,i))
        if i in (2,3) and (not selection or f'act{i}' in selection):save(gesture(root,i))
        if f'dress{i}' in labels() and (not selection or f'dress{i}' in selection):save(costume(root,i))

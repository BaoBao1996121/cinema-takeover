"""Conservative dolly clearance fields, in the same axes as the scenery.
Bake once after modelling. No 3D package or scipy dependency at run time.
"""
from pathlib import Path
import sys,time
import numpy as np
from scipy import ndimage
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
ASSET=ROOT/'asset'
def surfaces(group):
    for key,delta in group:
        with np.load(ASSET/(key+'.npz')) as f:
            if 'verts' in f:v=f['verts'][:,:3].reshape(-1,3,3)
            else:v=f['vertices'][:,:3][f['triangles'].reshape(-1,3)]
        yield v+np.asarray(delta,dtype='f')
def raster(a,p):
    """Bisect long edges. The residual triangles fit in a 1-voxel shell."""
    todo=[p]
    while todo:
        tri=todo.pop()
        if len(tri)>110000:
            m=len(tri)//2
            todo.extend([tri[m:],tri[:m]])
            continue
        d=tri-np.roll(tri,-1,axis=1)
        lengths=np.einsum('ijk,ijk->ij',d,d)
        yes=np.amax(lengths,axis=1)>1.62
        q=np.rint(tri[~yes].reshape(-1,3)).astype('i')
        if len(q):
            q=q[np.logical_and(q>=0,q<a.shape).all(axis=1)]
            a[tuple(q.T)]=1
        if yes.any():
            j=lengths[yes].argmax(axis=1)
            large=tri[yes]
            ix=np.arange(len(j))
            avg=.5*(large[ix,j]+large[ix,(j+1)%3])
            r=large.copy()
            r[ix,j]=avg
            large[ix,(j+1)%3]=avg
            todo.append(np.concatenate((r,large)))
def field(start,stop,cell,group,fill=False):
    step=np.asarray(cell,'f')
    origin=np.asarray(start,'f')
    size=np.ceil((np.array(stop)-origin)/step).astype('i')+1
    a=np.zeros(size,'u1')
    for v in surfaces(group):
        p=(v-origin)/step
        use=((p.min(axis=1)<size+1)&(p.max(axis=1)>=-1.)).all(axis=1)
        if use.any():raster(a,p[use])
    ndimage.maximum_filter(a,size=3,output=a)
    if fill:ndimage.binary_fill_holes(a,output=a)
    n=np.nonzero(a)
    lo=np.asarray([x.min() for x in n])
    hi=np.asarray([x.max()+1 for x in n])
    return origin+lo*step,step,a[tuple(slice(x,y) for x,y in zip(lo,hi))]
def build():
    import json
    out={}
    def save(tag,p,q,v,keys,fill=False):
        start=time.perf_counter()
        base,s,a=field(p,q,v,keys,fill)
        out[tag]=np.packbits(a,axis=None)
        out[tag+'_info']=np.r_[base,s,a.shape]
        print(tag,a.shape,int(a.sum()),round(time.perf_counter()-start,2),flush=True)
    def pier(names):return [('pier/'+name,0.) for name in names.split()]
    save('lift',(-23,-18,-13),(23,18,10),.219,[('car07',0.),('car02',0.)],True)
    save('ring',(-178,-178,-15),(178,178,16),.692,pier('crown'))
    save('brake',(-151,-151,-1),(151,151,44),.684,pier('collector'))
    save('sled',(-32,-12,-15),(32,12,81),.4,pier('sled'))
    save('port',(-145,-143,-4),(145,145,94),.613,pier('service horizon tower dock arch'))
    save('tower',(-83,-43,90),(83,65,270),.657,pier('tower arch'))
    for key in ('busy','clear'):save(key,(-66,-86,-3),(66,45,31),.289,pier('rustica '+key))
    # Allow the long camera to pass through the removable front and side
    # flats. Bounds are enforced separately for exploration in this area.
    cabin=[('cabin/'+a,0.) for a in ('cases','seatgroup','background','aft','starboard','decks')]
    seats=json.loads((ROOT/'evidence'/'cabin.json').read_text('utf8'))['seats']
    for j,p in seats.items():
        cabin+=[('crew01/chair',p)]
        cabin+=[('crew0'+j+'/'+name,p) for name in ['tunic','trousers','sleeves','hands']]
    cabin+=[('crew01/roses',0.),('crew02/hands_point',seats['2']),('crew02/sleeves_point',seats['2']),
            ('crew03/hands_raise',seats['3']),('crew03/sleeves_raise',seats['3'])]
    save('room',(-259,-107,-190),(210,89,243),2.64,cabin)
    np.savez_compressed(ASSET/'clearance.npz',**out)
if __name__=='__main__':build()

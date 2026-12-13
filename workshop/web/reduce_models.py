"""Build repeatable LOD meshes. Only the offline authoring step needs Node."""
from pathlib import Path
import os, sys, struct, subprocess, hashlib
import numpy as np
from meshpack import ASSET, HERE,sha

class Reducer:
    def __init__(self,cache):
        self.cache=Path(cache)
        self.cache.mkdir(parents=True,exist_ok=True)
        env=dict(os.environ)
        env['NODE_PATH']=str(self.cache.parent/'node_modules')+os.pathsep+env.get('NODE_PATH','')
        self.process=subprocess.Popen(['node',str(HERE/'reduce.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                      env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    def close(self):
        self.process.stdin.close()
        if self.process.wait():raise RuntimeError('meshoptimizer is missing or failed')
    def simplify(self,v,idx,ratio,err):
        target=max(3,int(len(idx)*ratio)*3)
        proc=self.process
        header=struct.pack('<IIIf',len(v),idx.size,target,err)
        proc.stdin.write(header)
        proc.stdin.write(np.ascontiguousarray(v,'<f4').tobytes())
        proc.stdin.write(np.ascontiguousarray(idx,'<u4').tobytes())
        proc.stdin.flush()
        data=proc.stdout.read(8)
        if len(data)!=8:raise RuntimeError('simplifier stopped')
        m,result=struct.unpack('<If',data)
        out=np.frombuffer(proc.stdout.read(m*4),'<u4').reshape(-1,3)
        return out,result
    def refine(self,f,ratio,error=0.006,tag=None):
        name=tag or f.parent.name+'-'+f.stem
        dest=self.cache/(name+'.npz')
        key=sha(f.read_bytes()+str((ratio,error)).encode()+Path(__file__).read_bytes()+(HERE/'reduce.cjs').read_bytes())
        if dest.exists():
            with np.load(dest) as file:
                if str(file['version'])==key:return
        with np.load(f) as file:
            v=file['vertices'];ids=file['triangles']
        if f.stem=='head':
            v,ids=locks(v,ids,int(f.parent.name[-1]),ratio)
        start=len(v)
        if ratio<1. and f.stem!='head':ids,achieved=self.simplify(v,ids,ratio,error)
        order,inv=np.unique(ids.ravel(),return_inverse=True)
        slim=v[order];faces=inv.reshape(-1,3).astype('<u4')
        assert np.isfinite(slim).all() and len(faces)>0 and faces.max()<len(slim)
        np.savez(dest,v=slim,idx=faces,original=order,version=key)
        print(name,start,'->',len(slim),'faces',len(faces),flush=True)

def locks(v,ids,seat,ratio):
    # Preserve the entire scalp, ears, hairline, headset and neck interface.
    # Keep complete, tapered hairs rather than randomly deleting triangles.
    v=v.copy()
    role=v[ids[:,0],9]
    scalp=ids[(role!=20)&(role!=24)]
    locks=ids[role==24]
    sheet=(locks.max(1)-locks.min(1))==3
    first=locks[sheet][::2,0].astype(int)
    assert np.array_equal(locks[sheet][1::2,2],first)
    cut=np.r_[0,np.nonzero(np.diff(first)!=2)[0]+1,len(first)]
    rng=np.random.default_rng(97+seat)
    draw=rng.random(len(cut)-1)<ratio
    strand=np.repeat(draw,np.diff(cut))
    rows=first[strand]
    last=first[cut[1:][draw]-1]+2
    s=np.r_[rows,last]
    delta=(v[s,:3]-v[s+1,:3])*(min(1.94,ratio**-.61)-1.)*.5
    v[s,:3]+=delta
    v[s+1,:3]-=delta
    selected=locks[sheet][np.repeat(strand,2)]
    return v,np.vstack((scalp,locks[~sheet],selected))

PARTS=['cases','seatgroup','background','aft','starboard','decks','vestibule','port','forward']
POSES={1:[''],2:['','_held','_point'],3:['','_raise'],4:['']}
def process(cache,targets):
    m=Reducer(cache)
    try:
        if 'cabin' in targets:
            for label in PARTS:m.refine(ASSET/'cabin'/(label+'.npz'),.48,.0032)
            m.refine(ASSET/'crew01'/'chair.npz',.46)
        for i in range(1,5):
            if str(i) not in targets:continue
            root=ASSET/f'crew{i:02}'
            def part(name,ratio,err=.006):
                m.refine(root/(name+'.npz'),ratio,err)
            part('head',(.33,.28,.28,.32)[i-1])
            if i==4:part('personal',1.)
            if i==1:part('roses',.47)
            part('trousers',.19)
            part('tunic',.28)
            for suffix in POSES[i]:
                part('sleeves'+suffix,.26)
                part('hands'+suffix,.14)
    finally:m.close()

if __name__=='__main__':
    process(Path(sys.argv[1]),sys.argv[2:] or ['1','2','3','4','cabin'])

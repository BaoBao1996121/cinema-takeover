"""Articulated arm transitions. Compact, random-access morph sequence.

All the poses come from 3D joint guides. There is one closed skin mesh
through the bend. Strips of frames along the finger and palm surfaces
transport every vertex of the smooth skin onto the new skeletal pose.
"""
from pathlib import Path
import json
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from gestures import ASSETS,LOOK,Outfit,mitten,uniform,unit,strip_normal,handshape,joints

def sections(group):
    # Orthogonal frames per ring with a local circumferential coordinate.
    pos=[];frames=[]
    for key,v,f in group.groups:
        n=len(v)
        if n not in (29*31,24*19):continue
        width=31 if n==29*31 else 19
        p=v[:,:3].reshape(-1,width,3).astype(float)[:,:-1]
        c=p.mean(axis=1)
        tangent=strip_normal(c)
        lateral=unit(p[:,0]-c)
        binormal=unit(np.cross(tangent,lateral))
        local=unit(np.cross(binormal,tangent))
        matrix=np.stack([local,binormal,tangent],axis=-1)
        pos.append(p)
        frames.append(np.broadcast_to(matrix[:,None],(*p.shape[:2],3,3)))
    return np.concatenate([v.reshape(-1,3) for v in pos]),np.concatenate([m.reshape(-1,3,3) for m in frames])

class Relay:
    def __init__(self,base,positions,side):
        a=Outfit();mitten(a,side,base)
        ref,axes=sections(a)
        dd,ix=cKDTree(ref).query(positions[:,:3],k=10,workers=2)
        taper=np.maximum(.18,dd[:,0]*.731+.136)
        weights=np.exp(np.maximum(-30.,(dd[:,0:1]**2-dd**2)/(taper[:,None]**2)))
        self.weights=(weights/weights.sum(1)[:,None]).astype('f')
        self.r=np.einsum('nki,nkij->nkj',positions[:,None,:3]-ref[ix],axes[ix]).astype('f')
        self.normal=np.einsum('nki,nkij->nkj',positions[:,None,3:6],axes[ix]).astype('f')
        self.index=ix;self.side=side
    def pose(self,p):
        group=Outfit();mitten(group,self.side,p)
        ref,axes=sections(group)
        basis=axes.astype('f')[self.index]
        raw=ref.astype('f')[self.index]+np.einsum('nki,nkji->nkj',self.r,basis)
        normal=np.einsum('nki,nkji->nkj',self.normal,basis)
        return np.column_stack([np.einsum('nk,nki->ni',self.weights,raw),
            unit(np.einsum('nk,nki->ni',self.weights,normal))])

def bake():
    from gestures import load_rest
    load_rest()
    red=LOOK['wardrobe']=='flotation'
    begin,end=('held','point') if red else ('idle','raise')
    parts=['sleeves','hands']
    asset={}
    bind={}
    for part in parts:
        path=ASSETS/(part+'_'+end+'.npz')
        with np.load(path) as f:
            keys=json.loads(str(f['keys']))
            asset[part]=f['vertices'][:,:6].copy()
            idx=f['triangles']
            if part=='hands':
                for side,label in ((-1,'R'),(1,'L')):
                    ranges=sum(([idx[a:a+k]] for name,rows in keys.items() if '   '+label+' ' in name for a,k in rows),[])
                    unique=np.unique(np.concatenate(ranges))
                    bind[side]=(unique,Relay(end,asset[part][unique],side))
    # Keys spent around release, extension, and settle. Linear interpolation
    # between adjacent samples keeps playback deterministic even on rewind.
    frames=np.array([.0,.15,.32,.46,.58,.68,.76,.83,.891,.95,1.]) if red else np.array([.0,.2,.4,.6,.8,1.])
    sample={name:[] for name in parts}
    for u in frames:
        p=(begin,end,u,float(np.sin(u*np.pi)))
        clothes=Outfit()
        skin=asset['hands'].copy()
        for side in (-1,1):
            idx,r=bind[side]
            if u<.999 and (red or side<0):skin[idx]=r.pose(p)
            uniform(clothes,side,p,red)
        stitched=np.concatenate([v[:,:6] for name,v,f in clothes.groups])
        for name,seq in [('hands',skin),('sleeves',stitched)]:
            delta=seq-asset[name] if u<.999 else np.zeros_like(seq)
            assert np.isfinite(delta).all() and np.max(np.abs(delta[:,:3]))<92.
            delta[:,:3]*=320.;delta[:,3:]*=14736.
            sample[name].append(np.rint(delta).astype(np.int16))
    out=ASSETS/'transition.npz'
    np.savez_compressed(out,keys=frames,**sample)
    print(begin,end,len(frames),out.stat().st_size)
if __name__=='__main__':bake()

"""Watertight hands from a smooth union of palm and joint cross sections.
Elastic fillets at the knuckles replace seams between adjacent finger lofts.
"""
import sys,os
import numpy as np
from scipy.ndimage import gaussian_filter
from craftwear import *
from proof import CACHE
sys.path.insert(0,str(CACHE/'bake313'))
from skimage.measure import marching_cubes

def skin(a):
    for side in ('L','R'):
        groups=[m for m in a.groups if '   '+side+' ' in m[0]]
        guides=[m[1] for m in groups if len(m[1]) in (29*31,28*31,24*19)]
        points=np.concatenate([x[:,:3] for x in guides],axis=0)
        base=points.min(axis=0)-3.3
        size=.126
        shape=np.ceil((points.max(axis=0)+3.3-base)/size).astype(int)
        g=np.full(shape,200.,dtype='f')
        def ellipsoid(c,rot,extent,k):
            ext=np.abs(rot)@extent+k+size*.54
            i0=np.maximum(0,np.floor((c-ext-base)/size).astype(int))
            i1=np.minimum(shape,np.ceil((c+ext-base)/size).astype(int)+1)
            if np.any(i1<=i0):return
            sl=tuple(slice(lo,hi) for lo,hi in zip(i0,i1))
            x,y,z=[base[j]-c[j]+size*u for j,u in enumerate(np.ogrid[sl])]
            A=np.float32(rot/np.maximum(.05,extent))
            dd=0.
            for j in range(3):dd=dd+(A[0,j]*x+A[1,j]*y+A[2,j]*z)**2
            f=(np.sqrt(dd)-1.)*min(extent)
            old=g[sl]
            h=np.maximum(0.,k-np.abs(old-f))/k
            old[:]=np.minimum(old,f)-k*.25*h*h
        for j,ref in enumerate(guides):
            palm=j==0
            m=31 if palm else 19
            seq=ref[:,:3].reshape(-1,m,3)
            c=seq[:,:-1].mean(axis=1)
            tangent=strip_normal(c)
            uu=unit(seq[:,0]-c)
            vv=unit(np.cross(tangent,uu));uu=unit(np.cross(vv,tangent))
            for i in range(0,len(seq)-(0 if palm else 2),2 if palm else 1):
                p=seq[i]-c[i]
                rot=np.stack([tangent[i],uu[i],vv[i]],axis=1)
                dims=np.max(np.abs(p@rot),axis=0)
                if palm:
                    dims[0]=1.563 if i<22 else 1.289
                    dims[1]*=.954;dims[2]*=.92
                else:
                    # Arc-length resampling leaves the last short interval
                    # inside the finger pad. Cap it with a round tip.
                    if i>=len(seq)-6:
                        r=np.maximum(.676,.754*max(np.linalg.norm(seq[8,0]-c[8]),.83))
                        dims[1:]=np.maximum(r,dims[1:])
                    dims[0]=max(.723,min(.958,dims[1]*1.114))
                    dims[1:]*=.982 if j<5 else 1.07
                ellipsoid(c[i],rot,dims,.425 if palm else .219)
        g=gaussian_filter(g,.69)
        verts,faces,_,_=marching_cubes(g,level=0.,spacing=[size]*3,gradient_direction='ascent',allow_degenerate=False)
        verts=verts+base
        x,y,z=verts.T
        vcolor=np.broadcast_to(color((83,57,47)),verts.shape).copy()
        if side=='R':
            vcolor*= (.84+.21*smooth(19.,29.,z)+.073*np.cos(.837*x+.93*y))[:,None]
            # Fine, shallow transverse lines across the folded knuckles.
            band=.12*np.exp(-(np.sin((x+1.646)*1.228+.339*y)/.206)**2)*smooth(25.,28.,z)*smooth(-5.,-.5,x)
        else:
            vcolor*= (.799+.228*smooth(21.,33.,z)+.041*np.cos(.93*x+z))[:,None]
            band=.11*np.exp(-(np.sin((z-30.7)*1.14+.23*x)/.209)**2)*smooth(29.,33.,z)
        vcolor*=(1.-band[:,None])
        a.groups=[s for s in a.groups if '   '+side+' ' not in s[0] or len(s[1])==14*10]
        a.add('60   '+side+' hand',verts,faces,SKIN,vcolor)
    print('Closed palm and digits',flush=True)

"""Subject-attached fine detail and contact maps.

All fibre paths use canonical landmark UVs, with lengths in the local brow
frame. The pore field is measured from training crops before resampling.
Red: brow coverage. Green: high-pass skin. Blue: mouth contact. Alpha: lids.
"""
from pathlib import Path
import numpy as np,cv2
from scipy.interpolate import CubicSpline
from expression import V,F,UV,LU,LD,RU,RD,MU,MD
from headform import smooth,unit,pose,sample,landmark,photo,mat,raster,normals,T
from cast_profile import LOOK,ASSETS,TRAIN,evidence
import json,time,sys,os
SIZE=1024
def brows(uv,scale=2):
    rng=np.random.default_rng(392347)
    ink=np.zeros((SIZE*scale,SIZE*scale),np.uint8)
    offset=float(LOOK.get('brow_offset',.13))
    fullness=float(LOOK.get('brow_density',1.))
    for top,low in (([107,66,105,63,70],[55,65,52,53,46]),([336,296,334,293,300],[285,295,282,283,276])):
        # Natural arch locations. Top and lower edge meet at the tail.
        k=np.array([0.,.306,.592,.824,1.])
        a=CubicSpline(k,uv[top]);b=CubicSpline(k,uv[low])
        def curve(t,h):
            hi=a(t);lo=b(t)
            mid=(hi+lo)*.5
            thickness=.635+.424*np.sin(t*np.pi)**.757
            thickness*=1.-.73*smooth(.639,1.,t)
            return mid+(hi-lo)*((h-.5)*thickness+offset)[...,None]
        n=int(367*fullness)
        root=rng.uniform(.02,.943,n)
        t=np.linspace(0.,1.,6)
        h=rng.uniform(.026,.92,n)
        length=rng.uniform(.029,.124,n)
        rise=rng.uniform(.19,.64,n)*(1.-smooth(.01,.51,root))
        start=root[:,None]+t[None,:]*length[:,None]
        start=np.clip(start,.0,1.)
        q=h[:,None]+t[None,:]*rise[:,None]
        q+=rng.normal(.0,.164,(n,1))*t
        q+=(.58-h[:,None])*.689*t[None,:]+.094*np.sin(t*np.pi)
        lines=scale*curve(start,q)
        colors=rng.uniform(92,255,n)*(.34+.66*smooth(.031,.14,root))
        for seg,color in zip(lines,colors):
            cv2.polylines(ink,[np.int32(seg*16+.5)],False,int(color),1,cv2.LINE_AA,shift=4)
    f=cv2.resize(ink,(SIZE,SIZE),interpolation=cv2.INTER_AREA)/255.
    shade=cv2.GaussianBlur(f,(0,0),2.57)
    return np.clip(.96*f+.793*shade,0.,1.)
def contacts(uv,edges):
    # Skin-side contact shading in material units remains fixed during zoom.
    mark=np.ones((SIZE,SIZE),np.uint8)
    for loop in edges:
        cv2.polylines(mark,[np.rint(uv[loop]).astype(np.int32)],False,0,1)
    d=cv2.distanceTransform(mark,cv2.DIST_L2,5)
    return .62*np.exp(-d*d/20.1)+.38*np.exp(-d*d/147.36)
def high(uv):
    ids,w=raster(uv,T,SIZE,SIZE)
    n=normals(V,T)
    # Pick the most finely sampled sharp images independent of viewing
    # direction. Only the fine residual is transferred, never the lighting.
    choice=sorted(LOOK['views'],key=lambda j:-pose(j)[3])[:4]
    result=np.zeros((SIZE,SIZE),'f')
    for k in range(0,SIZE,128):
        sl=slice(k,min(k+128,SIZE))
        tri=T[ids[sl]]
        def interp(data):return (np.float32(data)[tri]*w[sl,:,:,None]).sum(axis=2)
        pos=interp(V)
        x,y,z=pos.transpose(2,0,1)
        norm=unit(interp(n))
        best=np.full(x.shape,.0,'f')
        value=np.zeros_like(x)
        for j in choice:
            p=pose(j)
            score=np.sum(norm*mat(p)[2],axis=2)*p[3]**.333
            coord=interp(landmark(j))
            v=sample(j,coord)
            gray=np.float32(v@np.float32([.237,.623,.14]))
            diff=gray-cv2.GaussianBlur(gray,(0,0),1.953)
            diff+=.379*(gray-cv2.GaussianBlur(gray,(0,0),4.136))
            red,green,blue=v.transpose(2,0,1)
            central=1.-smooth(-1.19,-4.813,y)*smooth(.53,2.147,np.abs(x))
            supported=smooth(.0,17.,red-blue)*smooth(.271,.642,(green+5.)/(red+7.))*smooth(19.,48.,red)
            score*=np.maximum(supported,.382*central)
            mask=score>best
            value[mask]=diff[mask]
            best[mask]=score[mask]
        zone=smooth(-8.17,-6.696,y)*smooth(7.91,6.531,y)*smooth(6.79,4.927,np.abs(x))
        zone*=smooth(.62,1.839,best)*(ids[sl]>=0)
        zone*=1.-.985*smooth(-3.44,-5.51,y)*smooth(.973,2.233,np.abs(x))
        zone*=1.-.46*smooth(1.794,3.357,z)*smooth(2.,.5,np.abs(x))
        result[sl]=9.41*np.tanh(value/9.38)*zone
    return result
def bake():
    t=time.monotonic()
    uv=UV*2.*SIZE-.5
    r=brows(uv)
    g=.5+high(uv)/22.
    b=contacts(uv,[MU,MD])
    a=contacts(uv,[LU,LD,RU,RD])
    # The eye and lip contours move with the open topology.
    img=np.stack([b,g,r,a],axis=-1)
    out=np.uint8(np.clip(img*255.+.5,0,255))
    if not cv2.imwrite(str(ASSETS/'contact.png'),out,[cv2.IMWRITE_PNG_COMPRESSION,7]):raise OSError(ASSETS)
    print('contact',np.round([r.max(),g.std(),b.max(),a.max()],3),round(time.monotonic()-t,2))
if __name__=='__main__':bake()

"""Build a continuous neutral face from calibrated training frames.

Per-person inputs are a few accepted seed frame IDs. The vertex ordering is
shared, so observed skin, local support and shape coordinates can be compared
without manual polygons. Confidence is assigned in 3D before blending.
"""
import os,json
import numpy as np,cv2
from scipy.ndimage import distance_transform_edt
from headform import (V,T,uv_source,unit,normals,extension,sample,photo,mat,
                      landmark,pose,smooth,clamp,raster,LOOK,ASSETS)
from cast_profile import evidence,TRAIN
def median_colour(n):
    # Bilateral malar/cheek and upper forehead samples for exposure balance.
    v=V
    region=((np.abs(v[:,0])>1.975)&(np.abs(v[:,0])<5.611)&(v[:,1]>-3.3)&(v[:,1]<1.53)&(v[:,2]>.42))
    region|=(v[:,1]>5.43)&(np.abs(v[:,0])<3.4)&(v[:,1]<7.5)
    px=landmark(n)[region]
    pixels=sample(n,px[None])[0]
    return np.median(pixels,axis=0)
def neutral(width=1024):
    ref=list(LOOK['views'])
    anchor=LOOK.get('neutral',ref[0])
    if anchor not in ref:raise ValueError('Neutral expression outside appearance split')
    uv=uv_source()
    ids,coeff=raster(uv*width-.5,T,width,width)
    active=ids>=0
    margin=distance_transform_edt(active)
    near=distance_transform_edt(~active,return_distances=False,return_indices=True)
    ids=ids[near[0],near[1]]
    coeff=coeff[near[0],near[1]]
    nrm=normals(V,T)
    exposure={n:median_colour(n) for n in ref}
    mid=np.median(np.array(list(exposure.values())),axis=0)
    mid=mid*.635+exposure[anchor]*.365
    gain={n:np.clip(mid/np.maximum(6.,a),.67,1.743) for n,a in exposure.items()}
    rgb=np.zeros((width,width,3),'f')
    contributions=np.zeros(len(ref))
    for j in range(0,width,96):
        sl=slice(j,min(width,j+96))
        tri=T[ids[sl]]
        def lerp(a):
            return np.sum(np.float32(a)[tri]*coeff[sl,:,:,None],axis=2)
        pos=lerp(V);norm=unit(lerp(nrm))
        x,y,z=pos.transpose(2,0,1)
        cheeks=smooth(2.366,4.487,np.abs(x))
        eyes=smooth(1.28,2.87,y)*smooth(6.5,5.11,y)
        mouth=smooth(-1.48,-3.165,y)*smooth(-6.729,-5.834,y)*smooth(3.997,2.273,np.abs(x))
        keep=np.maximum.reduce([mouth,eyes*smooth(6.311,4.259,np.abs(x)),smooth(1.194,2.132,z)*smooth(2.6,1.528,np.abs(x))])
        fallback=extension(pos)*255.
        weights=[];colors=[]
        for n in ref:
            p=pose(n)
            view=unit(mat(p)[2]-pos*p[6])
            incidence=clamp(np.sum(view*norm,axis=2))
            color=sample(n,lerp(landmark(n)))
            obs=color*gain[n]
            r,g,b=obs.transpose(2,0,1)
            # Reject the visor, receiver, orange life vest, hairline and
            # zipper in skin-only regions. The eyes retain their own values.
            is_skin=smooth(-7.21,10.88,r-b)
            is_skin*=smooth(.334,.628,(g+9.)/(r+11.))
            is_skin*=smooth(18.,56.,r)
            is_skin=np.maximum(is_skin,keep*.916)
            score=incidence**3.176*is_skin
            if n==anchor:
                score*=1.862+keep*11.41
            else:score*=1.-.965*keep
            score*=smooth(2.62,.108,np.abs(obs[...,0]-mid[0])/(mid[0]+.1))
            weights.append(score)
            colors.append(obs)
        total=np.sum(weights,axis=0)
        samples=np.stack(colors,axis=0)
        wts=np.array(weights)
        # Do not replace low-support data with a sharp seam. The falloff
        # intentionally extends beyond the cast edge into mip padding.
        wts/=np.maximum(total,.000001)[None]
        blended=np.sum(samples*wts[...,None],axis=0)
        valid=smooth(.014,.342,total)*smooth(.1,48.,margin[sl])
        valid*=smooth(7.946,6.321,y)
        valid*=1.-.853*smooth(-4.64,-7.331,y)*cheeks
        valid*=1.-.706*smooth(4.505,7.537,np.abs(x))*smooth(1.76,-.33,z)
        c=fallback+(blended-fallback)*valid[...,None]
        rgb[sl]=c
        contributions+=np.sum(wts*valid[None],axis=(1,2))
    report={'views':ref,'dominant':anchor,'support':dict(zip(map(str,ref),np.round(contributions/max(contributions.sum(),1.),4).tolist())),
            'cheek_reference':mid.astype(float).round(1).tolist(),'calibrated_gain':{str(n):v.astype(float).round(3).tolist() for n,v in gain.items()}}
    evidence('appearance').write_text(json.dumps(report,indent=2)+'\n')
    return np.uint8(np.clip(rgb+.5,0,255)),uv

def hair_masks():
    # Hair follows the calibrated scalp. Dark neutral pixels in this
    # connected region may contribute detail, never bright back lights.
    masks={}
    for n in LOOK['views']:
        frame=photo(n)
        h,w=frame.shape[:2]
        mid=landmark(n)
        x0,y0=mid[10]
        unit=pose(n)[3]
        y,x=np.indices((h,w),dtype='f')
        box=((x-x0)/(10.4*unit))**2+((y-y0)/(8.903*unit))**2<1.
        lum=np.float32(frame).mean(axis=2)
        chroma=np.float32(frame[:,:,0])-frame[:,:,2]
        mask=box&(lum<67)&(chroma<14)&(chroma>-23)&(y<y0+6.25*unit)
        masks[n]=cv2.distanceTransform(mask.astype('u1'),cv2.DIST_L2,3)
    return masks

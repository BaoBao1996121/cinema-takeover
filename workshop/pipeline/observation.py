"""Recover angle-dependent skin detail from other *training* observations.

A baked triplet of appearance lobes shares one skin atlas, pose and 3D
silhouette. Blend only within the face, never the cornea or the inside of
the mouth. Scores come from incidence, distance to the requested view,
local support, colour validity and measured native definition.
"""
from pathlib import Path
import os,sys,json,time
import cv2,numpy as np
from cast_profile import ACTOR,ASSETS,TRAIN,TEST,evidence
from headform import V,T,photo,pose,sample,landmark,clamp,unit,smooth,mat,normals
from expression import F,UV,LU,RU,LD,RD,MU,MD
from dermis import remap_table,RES,blur,paint_reference,balanced
from scipy.ndimage import distance_transform_edt
from identity import median_colour

def analyse(n):
    x=pose(n)
    rgb=photo(n);coords=landmark(n)
    u,v=coords.mean(0).astype(int)
    w=max(14,int(.25*np.ptp(coords[:,1])))
    area=rgb[max(0,v-w):v+w,max(0,u-w):u+w]
    patch=cv2.cvtColor(cv2.resize(area,(152,152),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY)
    definition=np.std(cv2.Laplacian(patch,cv2.CV_32F))
    view=mat(x)[2]
    yaw=np.degrees(np.arctan2(view[0],view[2]))
    # Use sharp, evenly lit pictures to resolve pore and fine crease detail.
    quality=np.clip(definition*.13,.19,1.331)*smooth(14.,58.,patch.mean())
    quality*=.29+.71*smooth(8.,27.,x[3])
    eye=np.median([np.linalg.norm(coords[a]-coords[b])/x[3] for a,b in ((159,145),(386,374))])
    return yaw,quality,eye
def make():
    cv2.setNumThreads(3)
    t=time.monotonic()
    active,tid,fill=remap_table(UV*2.,F)
    margin=distance_transform_edt(active)
    near=distance_transform_edt(~active,return_distances=False,return_indices=True)
    world=fill(V);x,y,z=world.transpose(2,0,1)
    normal=unit(fill(normals(V,F))).astype('f')
    base=balanced(paint_reference(),world,active)
    clean=smooth(6.686,5.473,np.abs(x))*smooth(-1.369,.661,z)*smooth(7.453,6.241,y)
    clean*=smooth(-8.432,-6.152,y)*active
    # Establish the exposure in the already calibrated face. The new lobes
    # keep natural nose/eye contrast while staying on one common light scale.
    center=(np.abs(x)>.35)&(np.abs(x)<4.561)&(y<1.221)&(y>-3.12)&active
    mid=np.median(base[center],axis=0)
    brows=smooth(2.964,3.971,y)*smooth(6.313,5.56,y)*smooth(5.541,4.14,np.abs(x))
    socket=smooth(1.38,2.076,y)*smooth(4.486,3.781,y)*smooth(5.633,4.371,np.abs(x))
    nose=smooth(1.951,1.205,np.abs(x))*smooth(2.606,1.966,y)*smooth(-3.386,-2.377,y)
    mouth=smooth(3.01,2.33,np.abs(x))*smooth(-2.17,-3.564,y)*smooth(-6.126,-5.649,y)
    protected=np.maximum.reduce([brows,socket,nose,mouth])
    views=np.float32([-43.,0.,43.])
    best=np.full((3,RES,RES),-1.e9,'f')
    total=np.zeros((3,RES,RES),'f')
    rec=np.zeros((3,RES,RES,3),'f')
    counts=[];records={}
    for n in TRAIN:
        if n in TEST:raise ValueError('evaluation leak')
        yaw,quality,eye=analyse(n)
        if quality<.081:continue
        p=pose(n)
        light=mat(p)[2]-world*p[6]
        incidence=clamp(np.sum(unit(light)*normal,axis=2))
        v=sample(n,fill(landmark(n)))
        gain=np.clip(mid/np.maximum(25.,median_colour(n)),.64,1.814)
        v*=gain[None,None]
        R,G,B=blur(v,1.06).transpose(2,0,1)
        skin=smooth(1.81,16.,R-B)*smooth(.367,.633,(G+4.)/(R+6.))*smooth(12.,53.,R)
        accepted=np.maximum(skin,protected*.92)
        accepted*=smooth(.116,.667,incidence)
        accepted*=smooth(7.11,5.983,y)*smooth(-8.286,-5.881,y+1.31*smooth(3.64,2.37,np.abs(x)))
        accepted*=1.-smooth(2.,4.124,np.abs(x))*smooth(-3.231,-6.62,y)*.87
        trusted=accepted*(.15+.85*incidence)**1.862
        trusted*=1.-socket*(1.-smooth(.395,.966,eye))*.977
        trusted*=1.-mouth*smooth(.316,1.226,np.linalg.norm(landmark(n)[13]-landmark(n)[14])/p[3])*.61
        trusted*=1.-smooth(.531,.89,abs(np.sin(np.radians(yaw))))*smooth(-2.311,.371,-np.sign(yaw)*x)*.997
        gate=np.exp(-((views-yaw)/27.)**2)
        # Protect the base from the dark cast shadow at a contour. A smooth
        # preference avoids inter-frame flicker, while an exponent above 1
        # keeps high-frequency features crisp at the dominant observation.
        score=trusted[None]*np.float32(gate*quality)[:,None,None]
        exponent=2.47
        weight=np.float32(np.maximum(score,0.)**exponent)
        rec+=v[None]*weight[...,None]
        total+=weight
        best=np.maximum(best,score)
        counts.append((n,weight))
        records[n]={'yaw':round(float(yaw),2),'quality':round(float(quality),3)}
    layers=[]
    for j,yaw in enumerate(views):
        rgb=rec[j]/np.maximum(1.e-8,total[j][...,None])
        support=smooth(.0021,.065,best[j])*clean
        filt=blur(np.float32(support),2.146)
        support=np.minimum(support,filt*1.122)
        # The atlas boundary retains a neutral albedo. Eyebrow / alar
        # contrast lives in the same UVs and follows the facial rig.
        rgb=base+(rgb-base)*support[...,None]
        contrast=rgb-blur(rgb,2.41)
        rgb+=contrast*(.157*support[...,None])
        rgb=rgb[near[0],near[1]]
        rgba=np.concatenate([rgb,255.*np.clip(support[near[0],near[1]],0,1)[...,None]],axis=2)
        layers.append(np.uint8(np.clip(rgba+.5,0,255)))
        portion=[]
        for n,w in counts:
            portion.append((n,float(np.mean((w[j]/np.maximum(total[j],1.e-8))[active]))))
        top=sorted(portion,key=lambda item:-item[1])[:5]
        print('UV',int(yaw),[(n,round(p,2)) for n,p in top],flush=True)
        for n,p in portion:records[n][str(int(yaw))]=round(p,4)
        if '--inspect' in sys.argv:
            cv2.imwrite(str(Path(os.environ['RUHUA_LAB'])/(ACTOR+f'-donor{j}.jpg')),layers[-1][:,:,2::-1],[cv2.IMWRITE_JPEG_QUALITY,99])
    atlas=np.vstack(layers)
    ok=cv2.imwrite(str(ASSETS/'observation.png'),atlas[:,:,[2,1,0,3]],[cv2.IMWRITE_PNG_COMPRESSION,4])
    if not ok:raise OSError(ASSETS)
    evidence('observation').write_text(json.dumps({'schema':1,'views':views.tolist(),'observations':records,
        'notes':'Offline UV detail from training split. Support estimates are not ground-truth reconstruction accuracy.'},indent=2)+'\n')
    print('seconds',round(time.monotonic()-t,2))
if __name__=='__main__':make()

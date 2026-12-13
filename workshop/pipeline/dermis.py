"""Bake changing diffuse facial detail into compact UV tiles.

Every tile is head-fixed, fades out on occlusions and excludes the eyeballs,
teeth, costume and environment. Playback requires no video and does not use
the observer matrix to select an appearance. Toggle it off for a geometry
and fixed-texture control comparison. Face identity evaluation remains
separate from these performance observations.
"""
import os,sys,time,json,struct,hashlib
from pathlib import Path
import numpy as np,cv2
from scipy.sparse import csr_matrix
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
from expression import V,F,UV,LU,LD,RU,RD,MU,MD,OU,OD,NAMES,sculpt
from motion_solve import ASSETS,BASE,RUN,basis,smooth,STUDIO
from capture_detail import boxes
from headform import raster,normals
from cast_profile import ACTOR,LOOK
RES=608 if ACTOR in ('crew01','crew02') else 448
def remap_table(UV,tri,size=RES):
    tids,W=raster(UV*size-.5,tri,size,size)
    active=(tids>=0)
    ids=tri[tids].reshape(-1,3).astype(np.int32)
    C=csr_matrix((np.float32(W).reshape(-1),ids.reshape(-1),np.arange(0,3*size*size+1,3,dtype=np.int32)),shape=(size*size,len(UV)))
    def fill(array):
        a=C@np.float32(array)
        return a.reshape(size,size,*array.shape[1:])
    return active,tids,fill
def cosine(v,tri,c,q):
    M=Rotation.from_rotvec(q[:3]).as_matrix()
    look=(basis(c)[2]-q[3:]*c[3])@M
    tangent=look-v*c[3]
    tangent/=np.maximum(1.e-6,np.linalg.norm(tangent,axis=1,keepdims=True))
    return np.sum(normals(v,tri)*tangent,axis=1)
def blur(data,sigma):
    if sigma<4.:return cv2.GaussianBlur(np.float32(data),(0,0),sigma,borderType=cv2.BORDER_REFLECT)
    step=max(1,int(sigma/3.))
    n=RES//step
    small=cv2.resize(np.float32(data),(n,n),interpolation=cv2.INTER_AREA)
    small=cv2.GaussianBlur(small,(0,0),sigma*n/RES)
    return cv2.resize(small,(RES,RES),interpolation=cv2.INTER_CUBIC)
def paint_reference():
    # Mipmap-sized fixed UV baseline, needed only for the frequency split.
    book=cv2.imread(str(ASSETS/'portrait.png'))[:1024,:1024,::-1]
    return np.float32(cv2.resize(book,(RES,RES),interpolation=cv2.INTER_AREA))
def balanced(base,world,active):
    # Remove broad lighting from the neutral atlas. Borrow *only* the
    # low-frequency illumination estimate across paired UVs. A different
    # view of skin should never duplicate a mole or exchange eyebrows.
    x,y,z=world.transpose(2,0,1)
    low=blur(base,23.61)
    mirror=low[:,::-1]
    seen=active*active[:,::-1]
    w=smooth(1.684,5.566,z)*.284+.245
    w*=smooth(-8.44,-6.59,y)*smooth(7.785,6.723,y)
    amount=blur(np.float32(seen),3.01)*w
    out=base+np.clip((mirror-low)/np.maximum(42.,low),-.556,.874)*np.minimum(170.,base+12.)*amount[...,None]
    # Remove the grazing albedo edge near the underside of either jaw.
    jaw=smooth(-5.17,-7.33,y)*smooth(1.776,4.189,np.abs(x))*smooth(4.1,2.7,z)
    val=blur(out,10.26)
    return np.float32(out+(val-out)*jaw[...,None]*.93)

def field(base,photo,conf,support,active,face):
    # Low-frequency colour, soft shading and pores use separate confidence
    # masks. Partial observations can inform illumination beyond a boundary,
    # but never copy eyelashes or lip edges onto the opposite cheek.
    conf=np.float32(conf)
    valid=conf*support
    delta=photo-base
    neutral=(valid>.655)&(base[:,:,0]>59)&(base[:,:,0]<194)
    if np.count_nonzero(neutral)>140:
        mean=np.median(delta[neutral][::5],axis=0)
    else:mean=np.zeros(3,'f')
    mean=np.clip(mean,-41.,51.)
    co=np.clip(delta-mean,-51.,69.)
    cov=blur(valid,19.)
    lo=blur(co*valid[:,:,None],19.)/np.maximum(.019,cov[:,:,None])
    exposed=smooth(.01,.379,cov)[:,:,None]
    lo=lo*exposed+mean*(.617+.383*exposed)
    # Keep unseen skin close to its measured hue. Large luma changes are
    # valid for the broad flashes in the supplied material.
    lo=np.maximum(lo,-.464*base)
    lo=np.minimum(lo,.61*base+22.)
    mid=delta-lo
    vis=blur(conf,4.31)
    coarse=blur(mid*conf[:,:,None],3.46)/np.maximum(.027,blur(conf,3.46))[:,:,None]
    confidence=smooth(.071,.732,vis)[:,:,None]
    hard=mid-coarse
    texture=lo+.975*confidence*coarse+hard*conf[:,:,None]
    # A weak observation must not wash the lip border into a cold stripe.
    # Restrict its chromatic shift while retaining genuine light/shadow.
    chroma=texture-texture.mean(axis=-1,keepdims=True)
    texture-=chroma*((1.-confidence)*.37)
    # Limit unsupported illumination changes close to feature boundaries.
    # The underlying directional light is retained across the whole rig.
    texture=texture*(.71+.29*confidence)+mean*.29*(1.-confidence)
    # Preserve fine skin frequencies where they add genuine detail. Aggressive
    # high-boost or full-face blur both make the skin waxy in another view.
    noise=base-blur(base,1.59)
    texture+=noise*((.117+.388*(1.-conf))*support)[:,:,None]
    detail=photo-blur(photo,1.182)
    texture+=np.clip(detail,-20.,20.)*.217*conf[:,:,None]
    target=base+texture
    alpha=face*smooth(.017,.096,blur(np.float32(active),7.9))
    return np.float32(target),np.float32(alpha),mean
def face_maps(world,active):
    x,y,z=world.transpose(2,0,1)
    side=smooth(7.531,5.92,np.abs(x))
    temple=smooth(-2.913,.628,z)
    top=smooth(7.519,5.854,y)
    lower=smooth(-8.57,-6.39,y)*(.17+.83*smooth(-8.63,-5.37,y+smooth(4.31,2.18,np.abs(x))*1.226))
    border=side*temple*top*lower
    lips=smooth(3.02,2.031,np.abs(x))*smooth(-6.39,-5.078,y)*smooth(-1.911,-3.19,y)
    eye=smooth(5.64,3.619,np.abs(x))*smooth(1.41,2.425,y)*smooth(5.955,5.036,y)
    features=np.maximum(lips,eye)
    support=(1.-.883*features)*border
    return np.float32(border*active),np.float32(support*active),np.float32(features*active)
def resample_landmarks(m,cam,pose,params):
    # Lower chin and ear-side landmarks are frequently pulled up towards the
    # lips by a tight collar. Reproject from the real fitted jaw below the lip.
    from seat_survey import projected
    X=sculpt(params[:len(NAMES)])
    x,y,z=X.T
    intensity=smooth(6.775,8.58,-y)*smooth(-4.682,3.82,z)
    X+=params[4]*np.outer(intensity,[0.,-.514,-.111])
    pred=projected(cam,Rotation.from_rotvec(pose[:3]).apply(X)+pose[3:])
    chin=smooth(-4.78,-6.45,y)*smooth(6.021,3.29,np.abs(x))
    side=smooth(5.389,7.263,np.abs(x))
    alpha=np.maximum(chin*.964,side*.38)
    sx=np.abs(x)
    gazeZone=smooth(1.606,2.361,y)*smooth(5.18,3.81,y)*smooth(5.99,4.02,sx)
    mouth=smooth(-1.956,-3.56,y)*smooth(-6.164,-4.819,y)*smooth(4.617,2.132,sx)
    moving=np.maximum(gazeZone,mouth)
    anchor=smooth(-.97,3.216,z)*smooth(8.27,6.713,sx)
    alpha=np.maximum(alpha,anchor*(.868-.738*moving))
    displacement=pred-m
    ratio=np.linalg.norm(displacement,axis=1)/cam[4]
    alpha*=1.-.926*anchor*smooth(.45,1.273,ratio)
    return np.float32(m+displacement*alpha[:,None])
def observed_skin(photo,k,screen,x,y,z,active):
    # Smoothly reject the desaturated suit, headset, seat and bright trim.
    u,v=screen.transpose(2,0,1)
    R,G,B=blur(photo,2.21).transpose(2,0,1)
    warm=(R-B-.082*R)
    red=smooth(-.96,6.46,warm)
    bridge=smooth(4.68,3.63,np.abs(x))*smooth(5.64,4.78,y)*smooth(-5.61,-4.625,y)
    accepted=np.maximum(red,bridge*.874)
    if ACTOR=='crew01' and k==37:
        accepted*=smooth(1151.6,1164.7,u)
        accepted*=smooth(1155.,1177.,u)+(1.-smooth(1155.,1177.,u))*smooth(.652,2.512,y)
        accepted*=1.-smooth(.966,2.306,x)*smooth(2.943,4.238,y)*smooth(5.66,5.176,y)*.58
        accepted*=smooth(416.+(u-1138.)*.513,399.+(u-1138.)*.513,v)
    if ACTOR=='crew01' and k==44:
        accepted*=1.-smooth(804.,820.,u)*smooth(314.-(u-828.)*.636,333.-(u-828.)*.636,v)
        accepted*=1.-smooth(799.,815.,u)*smooth(353.,381.,v)
        accepted*=1.-smooth(807.,783.,u)*smooth(337.+(u-770.)*.777,365.+(u-770.)*.777,v)
    if ACTOR=='crew01' and k==46:
        accepted*=smooth(6.41,5.11,x)
    # Roll the mask back on both sides of non-skin pixels near the jaw.
    protected=smooth(-2.61,-5.93,y)*smooth(1.57,3.38,np.abs(x))
    eroded=cv2.erode(np.float32(red),np.ones((13,13),np.uint8))
    accepted*=1.-protected*(1.-blur(eroded,3.6))
    return np.float32(accepted*active)

def reliable(screen,X,cam,pose,fill,tid,x,y,z):
    # Foreshortening from the fitted surface AND the observed screen
    # triangles. Back-facing folds can otherwise reproduce the edge of the
    # mouth twice or stretch a headrest shadow over the temple.
    M=basis(cam)@Rotation.from_rotvec(pose[:3]).as_matrix()
    yaw=M[2,0]
    d=screen[F[:,1:]]-screen[F[:,0,None]]
    cross=d[:,0,1]*d[:,1,0]-d[:,1,1]*d[:,0,0]
    sides=X[F[:,1:]]-X[F[:,0,None]]
    area=np.linalg.norm(np.cross(sides[:,0],sides[:,1]),axis=1)*cam[4]**2
    ratio=cross/np.maximum(.0001,area)
    strength=smooth(.019,.397,ratio)*(1.-smooth(1.994,3.432,ratio))
    uv=blur(np.float32(strength[tid]),3.6)
    incidence=fill(cosine(X,F,cam,pose))
    weight=smooth(.046,.568,incidence)*smooth(.021,.855,uv)
    away=-np.sign(yaw)*x
    mouth=smooth(-1.832,-3.545,y)*smooth(-7.04,-5.835,y)
    outer=smooth(.126,1.891,away)
    folded=smooth(.258,.51,abs(yaw))
    weight*=1.-outer*folded*mouth*.91
    # At strong obliquity the inferred far brow and the bridge of the
    # nose share only a few pixels. Keep the calibrated neutral skin there.
    weight*=1.-smooth(.655,.946,abs(yaw))*smooth(-1.731,.464,away)
    weight*=1.-smooth(.581,.889,abs(yaw))*smooth(4.631,7.16,z)*.76
    return np.float32(weight)

def blob_encode(rgb,coverage,quality=95):
    yes,J=cv2.imencode('.jpg',np.uint8(np.clip(rgb[:,:,::-1]+.5,0.,255.)),[cv2.IMWRITE_JPEG_QUALITY,quality])
    okay,A=cv2.imencode('.jpg',np.uint8(np.clip(coverage*255.+.5,0.,255.)),[cv2.IMWRITE_JPEG_QUALITY,93])
    if not (yes and okay):raise ValueError('JPEG encoder')
    return struct.pack('<II',len(J),len(A))+J.tobytes()+A.tobytes()
def savepack(path,rows,size):
    # Index first: the renderer can seek directly to any pair of frames.
    offset=16+20*len(rows)
    tmp=path.with_suffix('.building')
    with tmp.open('wb') as out:
        out.write(struct.pack('<8sII',b'RHSKIN01',size,len(rows)))
        for n,data in rows:
            out.write(struct.pack('<IQQ',n,offset,len(data)));offset+=len(data)
        for _,data in rows:out.write(data)
    tmp.replace(path)
def run():
    samples={int(v) for v in sys.argv[1:] if v.isdecimal()} if '--probe' in sys.argv else None
    if samples is not None and not samples:raise ValueError('--probe frame_number ...')
    target=Path(os.environ['SKIN_TEST']) if samples else ASSETS
    target.mkdir(parents=True,exist_ok=True)
    t0=time.monotonic()
    cv2.setNumThreads(3)
    book=np.load(ASSETS/'acting.npz')
    info=json.loads((BASE/'evidence'/(ASSETS.name+'_acting.json')).read_text())
    active,tid,fill=remap_table(UV*2.,F)
    world=fill(V)
    x,y,z=world.transpose(2,0,1)
    static,support,features=face_maps(world,active)
    baseline=balanced(paint_reference(),world,active)
    lighting={}
    rows=[];report={}
    # Smooth dilation beyond the openings prevents the texture filter
    # from reading black at the exact boundary. The mesh has real holes.
    from scipy.ndimage import distance_transform_edt
    nearest=distance_transform_edt(~active,return_distances=False,return_indices=True)
    for key,rec in info.items():
        k=int(key)
        if samples and not any(rec["start"]<=n<rec["end"] for n in samples):continue
        src=np.load(RUN/f'performance{k:03d}.npz')
        begin=rec['start']
        c0=boxes(begin)
        raw=src['points'][:,:468,:2].astype('f')
        head=book['head'+key];cams=book['cams'+key];params=book['params'+key]
        valid=src['observations']>0
        summary=[];lights=[]
        for i,m in enumerate(raw):
            n=begin+i
            if samples and n not in samples:continue
            path=STUDIO/'detail'/f'{n}.png'
            frame=cv2.imread(str(path),cv2.IMREAD_COLOR)
            if frame is None:raise FileNotFoundError(path)
            control=resample_landmarks(m,cams[i],head[i],params[i])
            screen=fill(control)
            coords=screen*2.-np.float32(c0[:2])+.5
            photo=cv2.remap(frame,coords, None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[:,:,::-1].astype('f')
            incidence=reliable(control,sculpt(params[i,:len(NAMES)]),cams[i],head[i],fill,tid,x,y,z)
            eligible=observed_skin(photo,k,screen,x,y,z,active)
            weight=static*eligible*.99*incidence
            if not valid[i]:weight*=.49
            color,alpha,gain=field(baseline,photo,weight,support,active,static)
            lights.append(gain)
            edge=cv2.distanceTransform(np.uint8(~active),cv2.DIST_L2,5)
            color=color[nearest[0],nearest[1]]
            alpha=alpha[nearest[0],nearest[1]]*smooth(6.,2.4,edge)
            alpha=blur(alpha,1.007)
            precision=blur(np.float32(alpha>.003),2.1)
            color=color*precision[:,:,None]+77.*(1.-precision[:,:,None])
            if '--inspect' in sys.argv and n in (29705,29720,29735,29863,29995,30100,30129,30195):
                lab=Path(os.environ['RUHUA_LAB'])
                cv2.imwrite(str(lab/f'skin{n}.jpg'),np.uint8(np.clip(color[:,:,::-1],0,255)),[cv2.IMWRITE_JPEG_QUALITY,98])
            rows.append((n,blob_encode(color,alpha,97)))
            summary.append([float(weight[active].mean()),float((weight[active]>.9).mean())])
        lighting[key]=np.float32(lights) if samples else gaussian_filter1d(np.float32(lights),.614,axis=0)
        avg=np.mean(summary,axis=0)
        report[key]={'first':begin,'last_exclusive':rec['end'],'mean_weight_on_uv':round(float(avg[0]),4),
                     'mean_uv_area_above_0.9':round(float(avg[1]),4)}
        print(k,len(raw),np.round(avg,3),round(time.monotonic()-t0,2),flush=True)
    np.savez(target/'relight.npz',frame=np.asarray([n for n,_ in rows],np.int64),color=np.concatenate(list(lighting.values())))
    dst=target/'skin.rhs'
    savepack(dst,rows,RES)
    if samples:return
    payload={'schema':1,'width':RES,'frames':len(rows),'size':dst.stat().st_size,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),
             'notes':'Per-frame UV observations of visible skin. Coverage is not accuracy. Never use to evaluate held-out identity shape.',
             'tracks':report}
    (BASE/'evidence'/(ASSETS.name+'_skin.json')).write_text(json.dumps(payload,indent=2)+'\n')
    print(dst,len(rows),dst.stat().st_size,time.monotonic()-t0)
if __name__=='__main__':run()

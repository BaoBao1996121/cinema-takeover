"""Measure expression-dependent light inside the eye and mouth openings.

Charts use fitted eyelid and lip curves as their axes. They provide diffuse
colour on the curved ocular surfaces and light estimates for individual
upper/lower incisors. The physical eyelids, oral cavity and jaws still occlude
one another in 3D. No observer-dependent lookup and no background.
"""
from pathlib import Path
import os,sys,json,time,hashlib
import numpy as np,cv2
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
from dermis import savepack,blob_encode
from expression import V,F,NAMES,LU,LD,RU,RD,MU,MD,sculpt,smooth,clamp
from motion_solve import ASSETS,BASE,RUN,STUDIO,basis
from capture_detail import boxes

SIZE=160
def coord(line,t):
    return np.stack([np.interp(t,np.linspace(.0,1.,len(line)),p) for p in line.T],axis=-1)
def aperture(frame,top,low,width,height,margin=.0):
    a=np.linspace(0.,1.,width)
    b=np.linspace(margin,1.-margin,height)[:,None,None]
    points=coord(top,a)*(1.-b)+coord(low,a)*b
    return cv2.remap(frame,np.float32(points),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')
def sight(c,q,p,m):
    """Fuse the two measured iris positions into one head-relative gaze.

    A short projected canthus span or a near-closed lid has little useful
    evidence. Both eyes still have a common gaze even at extreme yaw.
    """
    M=basis(c)@Rotation.from_rotvec(q[:3]).as_matrix()
    X=sculpt(p[:len(NAMES)])
    total=.221
    d=p[2:4]*total
    for j,(U,D,id) in enumerate(((LU,LD,468),(RU,RD,473))):
        xy=m[id];line=(m[U]+m[D])*.5
        axis=line[-1]-line[0];span=max(.000001,np.linalg.norm(axis))
        side=axis/span
        u=(line-line[0])@side
        loc=(xy-line[0])@side
        ratio=loc/span
        mid=(X[U]+X[D])*.5
        # Project the detected iris into this performer's neutral lid
        # coordinates. The two eyes have independently fitted endpoints.
        neutral=(V[U,0]+V[D,0])*.5
        offset=np.interp(loc,np.maximum.accumulate(u),mid[:,0])-np.mean(neutral)
        h=(xy-line[0])@[side[1],-side[0]]/(2.*c[4])-.118
        up=np.clip(h,-.285,.37)
        weight=smooth(.965,2.275,span/(c[4]*2.))
        weight*=1.-smooth(.28,.75,p[j])
        weight*=smooth(.035,.195,ratio)*smooth(.981,.805,ratio)
        weight*=smooth(-.866,-.269,(j*2.-1.)*M[2,0])
        d+=np.array([offset,up])*weight
        total+=weight
    val=np.clip(d/total,[-.722,-.364],[.719,.362])
    val[1]=val[1]*.613+p[3]*.387
    return val

def chart(frame,c,q,p,m,obs):
    rgb=np.zeros((SIZE,SIZE,3),'f')
    alpha=np.zeros((SIZE,SIZE),'f')
    def store(x,y,patch,confidence,border=3):
        h,w=patch.shape[:2]
        patch=np.pad(patch,((border,border),(border,border),(0,0)),mode='edge')
        rgb[y-border:y+h+border,x-border:x+w+border]=patch
        alpha[y-border:y+h+border,x-border:x+w+border]=confidence
    M=basis(c)@Rotation.from_rotvec(q[:3]).as_matrix()
    X=sculpt(p[:len(NAMES)])
    yaw=M[2,0]
    confidences=[]
    for j,(U,D) in enumerate(((LU,LD),(RU,RD))):
        ref=aperture(frame,m[U],m[D],72,38,-.032)
        # Small or edge-on observations cannot explain the iris of the
        # opposite eye. Let the fitted gaze and analytic cornea take over.
        w=np.linalg.norm(m[U[-1]]-m[U[0]])
        h=np.linalg.norm(m[U[4]]-m[D[4]])
        out=(2.*j-1.)*yaw
        vis=smooth(.48,1.883,w/(2.*c[4]))
        vis*=smooth(-.875,-.498,out)*smooth(5.,17.,w)
        vis*=smooth(.416,4.617,h)*(.5+.5*min(obs,2)*.5)
        vis*=1.-.773*smooth(.702,.964,p[j])
        # A compressed or occluded observation must not appear as another
        # pupil. The shader adds only a small moving tear reflection.
        vis=clamp(vis*1.2)
        # Measured contrast and native iris diameter bound the contribution
        # that a tiny eye crop can make on a full-screen close-up.
        luma=ref[7:-7,6:-6,1]
        contrast=np.percentile(luma,86)-np.percentile(luma,12)
        vis*=.26+.74*smooth(5.2,24.,contrast)
        vis*=.31+.69*smooth(16.,32.,w)
        store(4+j*80,4,ref,vis)
        confidences.append(float(vis))
    U,D=X[MU],X[MD]
    lo,hi=min(U[:,0]),max(U[:,0])
    t=(np.linspace(lo,hi,152)-lo)/(hi-lo)
    x=t*(hi-lo)+lo
    y1=np.interp(x,U[:,0],U[:,1])
    y2=np.interp(x,D[:,0],D[:,1])
    # Mouth observations follow the curved ring of the two lips. Use
    # separate parameterisations for each edge when the jaw shifts sideways.
    a=np.stack([np.interp(x,U[:,0],r) for r in m[MU].T],axis=-1)
    b=np.stack([np.interp(x,D[:,0],r) for r in m[MD].T],axis=-1)
    ref=aperture(frame,a,b,152,64)
    h=np.quantile(np.linalg.norm(a-b,axis=1),.813)
    strength=smooth(.6,4.81,h)*(1.-smooth(.598,.910,abs(yaw))*.92)*(.5+.5*min(obs,2)*.5)
    confidences.append(float(strength))
    store(4,52,ref,strength)
    # Diffuse reflectance from a band inside each lip. Reject specular spikes
    # and preserve the natural falloff towards the corners.
    for row,roi in enumerate((ref[5:29],ref[35:59])):
        light=np.quantile(roi,.929,axis=0)
        body=np.quantile(light[37:-37],.813,axis=0)
        falloff=.68+.32*np.sin(np.linspace(.0,np.pi,len(light)))
        light=.358*gaussian_filter1d(light,9.1,axis=0)+.642*body*falloff[:,None]
        light*=np.float32([1.041,1.093,1.097])
        store(4,122+row*10,np.repeat(light[None],4,axis=0),strength)
    # This scanline stores the inverse of the fitted jaw arc, not colours.
    line=np.c_[(y1+7.)/5.,(y2+7.)/5.,np.zeros_like(t)]
    store(4,145,np.repeat(line[None],8,axis=0)*255.,1.)
    return rgb,alpha,[lo,hi],confidences

def bake():
    small={int(v) for v in sys.argv if v.isdecimal()} if '--probe' in sys.argv else set()
    target=Path(os.environ['SKIN_TEST']) if small else ASSETS
    cv2.setNumThreads(2)
    clock=time.perf_counter()
    stats={}
    rows=[];widths=[];sights=[]
    book=np.load(ASSETS/'acting.npz')
    info=json.loads((BASE/'evidence'/(ASSETS.name+'_acting.json')).read_text())
    for key,r in info.items():
        k=int(key)
        src=np.load(RUN/f'performance{k:03d}.npz')
        points=src['points'][:,:,:2]
        conf=[]
        a=int(src['start'])
        cameras,heads,params=[book[name+key] for name in ('cams','head','params')]
        gaze=np.array([sight(c,q,p,m*2.) for c,q,p,m in zip(cameras,heads,params,points)])
        gaze=gaussian_filter1d(gaze,.627,axis=0,mode='nearest')
        for i,m in enumerate(points):
            n=a+i
            if small and n not in small:continue
            c,q,p=cameras[i],heads[i],params[i]
            sights.append(gaze[i])
            frame=cv2.imread(str(STUDIO/'detail'/f'{n}.png'))
            if frame is None:raise FileNotFoundError(n)
            rgb,alpha,extent,trust=chart(frame[:,:,::-1].copy(),c,q,p,m*2.-boxes(n)[:2]+.5,int(src['observations'][i]))
            rows.append((n,blob_encode(rgb,alpha,99)))
            widths.append(extent)
            conf.append(trust)
            if '--inspect' in sys.argv and n in (29705,29735,30100,30121,29995,30195,29863,30409):
                cv2.imwrite(str(Path(os.environ['RUHUA_LAB'])/f'eyes{n}.png'),np.uint8(np.clip(rgb[:,:,::-1],0,255)))
        if not conf:continue
        stats[key]={'frames':len(conf),'mean_support_l_r_m':np.round(np.mean(conf,axis=0),4).tolist()}
        print(k,len(conf),stats[key]['mean_support_l_r_m'],round(time.perf_counter()-clock,2),flush=True)
    if small and len(rows)!=len(small):raise ValueError('frame outside performance')
    path=target/'aperture.rhs'
    savepack(path,rows,SIZE)
    np.savez(target/'aperture.npz',frame=np.array([n for n,_ in rows]),width=np.float32(widths),sight=np.float32(sights))
    if not small:
        data={'schema':1,'frames':len(rows),'file_bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'notes':'Per-frame photometry confidence on fitted eyelids and mouth. Not a likeness metric or held-out evaluation.','tracks':stats}
        (BASE/'evidence'/(ASSETS.name+'_aperture.json')).write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':bake()

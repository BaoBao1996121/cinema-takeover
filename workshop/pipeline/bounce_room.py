"""World-space fit of the stationary cabin's indirect light.

Surface points from the depth-tested set are grouped in 5 mm voxels. Only
masked, band-limited residuals enter the fit. Two illumination levels plus
a common colour cast are retained, never a camera, photograph or silhouette.
Indirection and a one-texel guard permit trilinear filtering in sparse space.
"""
import sys,time,json
import cv2,numpy as np
from scipy.ndimage import gaussian_filter
from proof import BASE
sys.path.insert(0,str(BASE))
from cabin import Cabin,camera_matrix,src
from vault import Vault
import gpu as g
PITCH=.4875
CORE=8
ORIGIN=np.array([-320.,-139.,-256.],'f')
CUTS={39:[29791,29806,29916],42:[29998,30011,30031],
      43:[30039,30046,30069,30077],44:[30085,30103,30130],
      45:[30143,30148,30157,30165],46:[30174,30189,30203]}
HELD={39:[29802,29813,29911],42:[29995,30007,30034],
      43:[30042,30052,30073],44:[30081,30112,30138],
      45:[30146,30155,30163],46:[30170,30185,30206]}
TARGET=BASE/'asset'/'cabin'/'bounce.npz'
def ramp(a,b,u):
    w=np.clip((u-a)/(b-a),0.,1.)
    return w*w*(3.-2.*w)
def camera_probes():
    # Compile this id pass here. There is no need for a diagnostic
    # readback path, original images or any projectors in the player.
    code=src('compartment.frag')
    insertion='    vec3 key=normalize('
    assert code.count(insertion)==1
    return g.Shader(src('compartment.vert'),code.replace(insertion,
                 '    shade=vec4(point,float(role));return;\n'+insertion))

def capture(scene,probe,k,n,film):
    cam,offset=scene.at(k,n)
    width,height=scene.w,scene.h
    scene.measure=0.;scene.room.strength=0.
    base=scene.render(cam,offset,ss=2)
    scene.measure=2.
    G=scene.render(cam,offset)
    scene.measure=0.
    # The rear of a moving seat must never be treated as a fixed bulkhead.
    lost=G[:,:,0]>.5
    distance=np.linalg.norm(cam[0]-[0.,-21.,3.])
    mat=camera_matrix(cam,offset,width,height,max(.31,min(8.18,(distance-295.)*.219)))
    scene.geo.use();g.Clear(16384|256);g.Enable(2929)
    original=scene.room.paint
    try:
        scene.room.paint=probe
        scene.room.show(scene,mat,cam)
    finally:
        scene.room.paint=original
        g.Disable(2929)
    rgba=np.empty((height,width,4),'f')
    g.ReadPixels(0,0,width,height,g.RGBA,g.FLOAT,g.pointer(rgba))
    p=rgba[::-1]
    scale=width/1920.
    # Trim possible overlap with people, translations, timers, subtitles
    # and bright moving windows on both sides of the aperture.
    margin=cv2.distanceTransform(np.uint8(~lost),cv2.DIST_L2,3)/scale
    padding={39:21.,42:27.,43:36.,44:37.,45:39.,46:39.}[k]
    prior=ramp(.72*padding,1.41*padding,margin)
    prior[round(572*scale):,round(390*scale):round(1542*scale)]=0.
    if k==39 and 29814<=n<=29910:prior[round(201*scale):round(535*scale),:round(915*scale)]=0.
    role=p[:,:,3]
    solid=(role>59)&(role<74)&~np.isin(role,[65,67,68,72])
    prior*=solid
    prior[:4,:]=0.;prior[-4:,:]=0.;prior[:,:4]=0.;prior[:,-4:]=0.
    ref=film.decode(n)[0][:,:,::-1]
    if width!=1920:ref=cv2.resize(ref,(width,height),interpolation=cv2.INTER_AREA)
    return cam,offset,ref,base,p,prior

def extract(scene,probe,k,n,film):
    cam,offset,ref,base,p,prior=capture(scene,probe,k,n,film)
    keep=prior>.014
    point=p[keep,:3]
    scale=scene.w/1920.
    rgb=ref.astype('f')
    diff=rgb-base.astype('f')
    # Suppress implausible skin, a saturated bloom and the motion of a
    # pointing forearm that has no correspondence on the stationary set.
    r,gg,b=rgb.transpose(2,0,1)
    reject=ramp(15.,48.,r-b)*ramp(1.07,1.41,(r+5.)/(gg+5.))
    reject=np.maximum(reject,ramp(45.,113.,np.ptp(diff,axis=2)))
    prior*=1.-.998*reject
    # Reduce the influence of glints or dark seams whose positions differ
    # by a few pixels. Blend a broader wash with the mid-frequency signal.
    weighted=np.dstack([prior,diff.clip(-101.,108.)*prior[:,:,None]])
    def level(width):
        filtered=cv2.GaussianBlur(weighted,(0,0),width*scale)[keep]
        return filtered[:,1:]/np.maximum(.075,filtered[:,:1])
    near=level(5.77)
    far=level(19.69)
    # Give greater weight to broad irradiance where the reference
    # and model disagree. A reflected light may cross many triangles,
    # but the geometry must still define the edge of every device.
    residual=near-far
    diff_lum=residual@np.float32([.267,.604,.129])
    amount=.715-.395*ramp(9.,37.,abs(diff_lum))
    d=far+amount[:,None]*residual.clip(-35.,35.)
    lum=(d@np.float32([.267,.604,.129]))
    warm=(d[:,0]-lum).clip(-11.,11.)
    cool=(d[:,2]-lum).clip(-13.,13.)
    support=prior[keep]*(1.-.53*ramp(63.,151.,abs(lum)))
    lum=lum.clip(-42.,62.)
    hot=ramp(.105,.787,scene.window)
    p0=(point-ORIGIN)/PITCH
    p0=np.int32(np.floor(p0+.5))
    if p0.min()<0 or p0.max()>=2048:raise ValueError('Room bounds changed')
    key=p0[:,0].astype('i8')+(p0[:,1].astype('i8')<<11)+(p0[:,2].astype('i8')<<22)
    ids,rev=np.unique(key,return_inverse=True)
    def collect(x):return np.bincount(rev,weights=support*x,minlength=len(ids))
    weights=collect(1.)
    values=np.stack([weights*(1.-hot),weights*hot,collect(lum*(1.-hot)),collect(lum*hot),
                     collect(warm),collect(cool)],1).astype('f')
    values*=np.minimum(1.,(14.*scale*scale)/np.maximum(.01,weights[:,None]))
    pts=weights>.045
    return ids[pts],values[pts]

def compact(ids,values):
    x,y,z=(np.int32((ids>>step)&2047) for step in (0,11,22))
    bx,by,bz=[q//CORE for q in (x,y,z)]
    shape=(int(bz.max()+2),int(by.max()+2),int(bx.max()+2))
    table=np.zeros(shape,np.int32)
    table[bz,by,bx]=1
    pages=np.column_stack(np.where(table>0))
    count=len(pages);ids=np.arange(1,count+1,dtype='i')
    table[tuple(pages.T)]=ids
    linear=table[bz,by,bx]*512+64*(z%8)+8*(y%8)+(x%8)
    bins=np.empty(((count+1)*512,6),'f')
    for j in range(6):bins[:,j]=np.bincount(linear,weights=values[:,j],minlength=len(bins))
    a=np.arange(-2,CORE+2)
    shifts=np.stack(np.meshgrid(a,a,a,indexing='ij'),3).reshape(-1,3)
    dx,dy,dz=(shifts[:,::-1]//8).T
    base=(shifts%8)@np.int32([64,8,1])
    side=int(np.ceil(count**(1./3.)))
    lut=np.zeros((*shape,4),'u1')
    channels=np.column_stack([(ids-1)%side,((ids-1)//side)%side,(ids-1)//side**2,np.full_like(ids,255)])
    lut[tuple(pages.T)]=channels.astype('u1')
    packed=np.full((side**3,10,10,10,4),128,'u1')
    for j in range(0,count,96):
        B=pages[j:j+96]
        u,v,w=B.T
        ind=table[u[:,None]+dz,v[:,None]+dy,w[:,None]+dx]*512+base
        q=bins[ind].reshape(len(B),12,12,12,6)
        f=gaussian_filter(q,sigma=(0,.704,.704,.704,0),radius=(0,1,1,1,0),mode='nearest')[:,1:-1,1:-1,1:-1]
        dark,sun,lo,hi,a0,b0=f.transpose(4,0,1,2,3)
        total=dark+sun
        mean=(lo+hi)/np.maximum(total,.15)
        decay=ramp(.06,1.17,total)
        def biased(u,v):
            q=(v+mean*.79)/(.79+u)
            return q*(.58+.42*ramp(.0,.47,u/(.03+total)))
        atlas=np.stack((biased(dark,lo),biased(sun,hi),a0/np.maximum(.18,total),b0/np.maximum(.18,total)),4)
        atlas*=decay[:,:,:,:,None]*np.float32([1.48,1.48,8.,8.])
        packed[j:j+len(B)]=np.uint8((128.+np.rint(atlas)).clip(0,255))
    atlas=packed.reshape(side,side,side,10,10,10,4).transpose(0,3,1,4,2,5,6).reshape(side*10,side*10,side*10,4)
    return dict(index=lut,values=atlas,origin=ORIGIN,pitch=np.float32(PITCH)),count

def validate(scene,probe,film):
    samples={}
    for k,clock in HELD.items():
        scores=[]
        for n in clock:
            cam,offset,ref,base,_,prior=capture(scene,probe,k,n,film)
            scene.room.strength=1.
            corrected=scene.render(cam,offset,ss=2)
            mask=prior>.92
            actual=ref[mask].astype('f')
            pair=[]
            for live in (base,corrected):
                delta=live[mask]-actual
                pair.append(round(float(np.mean(abs(delta))),3))
            scores.append([n,int(mask.sum()),*pair])
        pair=np.average(np.asarray(scores)[:,2:],axis=0,weights=np.asarray(scores)[:,1])
        samples[k]=dict(checks=scores,before=round(float(pair[0]),3),after=round(float(pair[1]),3))
        print('set',k,'MAE before and after',np.round(pair,3),flush=True)
    return samples

def bake(width=1440):
    clock=time.monotonic();cv2.setNumThreads(2)
    scene=Cabin(width,round(width*692/1920),bounce=False)
    film=Vault()
    shell=camera_probes()
    try:
        rows=[]
        for k,frames in CUTS.items():
            for n in frames:rows.append(extract(scene,shell,k,n,film))
            print('observed',k,round(time.monotonic()-clock,2),flush=True)
        ids,vals=(np.concatenate(u) for u in zip(*rows))
        packet,count=compact(ids,vals)
        print('sparse pages',count,'shape',packet['values'].shape,flush=True)
        scene.room.install_bounce(packet)
        checks=validate(scene,shell,film)
    finally:film.close()
    stats=dict(schema=1,frames=CUTS,width=width,pitch_cm=PITCH,bricks=count,
               gpu_bytes=sum(q.nbytes for q in packet.values()),
               metric='Mean absolute RGB on stationary, unoccluded set samples, levels 0..255. Held-out frames only.',
               tests=checks)
    if sum(r['after'] for r in checks.values())>=sum(r['before'] for r in checks.values()):
        raise ValueError('No improvement on held-out background samples')
    np.savez_compressed(TARGET,**packet)
    (BASE/'evidence'/'bounce.json').write_text(json.dumps(stats,indent=2)+'\n','utf8')
    print('room light',round(time.monotonic()-clock,2),'s',TARGET.stat().st_size)
if __name__=='__main__':bake()

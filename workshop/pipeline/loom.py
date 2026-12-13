"""Local cloth and fibre atlas baker.

Each sample has a material ID, garment, seat, calibrated depth and visibility.
Samples in front of, behind or outside that piece are discarded. The player
gets just the cropped, masked surface fragments and their fitting transforms.
The wearer can move and be viewed from a completely different camera.
"""
from pathlib import Path
import sys,os,math,json,argparse,time
import numpy as np,cv2
from PIL import Image
from scipy.interpolate import RBFInterpolator
from proof import BASE,CACHE,image,fetch
sys.path.insert(0,str(BASE))
from cabin import Cabin,camera_matrix
from cutlist import Edit
from wardrobe_pins import PINS
from blocking import progress
FOLDER=BASE/'asset'/'cabin'
SAMPLES={
    29791:{1:1.,2:1.,3:1.},29995:{1:1.},
    30069:{2:1.,1:.52},30107:{1:1.,3:.747,4:.694,2:.546},
    30156:{2:1.,1:.54},30191:{2:.797,3:.73,4:.664},
}
def cut(z):return np.clip(z,0.,1.)
def ramp(a,b,z):
    u=cut((z-a)/(b-a))
    return u*u*(3.-2.*u)
def segment(ids):
    return np.uint8(ids)
def displace(pts,X,Y,density):
    # Coarse thin-plate registration. A weak prior at the four boundaries
    # prevents the patch expanding into an adjacent sleeve or caption.
    if not pts:return np.zeros_like(X),np.zeros_like(Y)
    u,v,w,h=np.float64(pts).T
    a,b=u.mean(),v.mean()
    sz=max(133.,np.ptp(u),np.ptp(v),np.ptp(w),np.ptp(h))
    corners=np.array([[-1,-1],[0,-1],[1,-1],[1,0],[1,1],[0,1],[-1,1],[-1,0]])
    pin=np.vstack([np.c_[u,v],(a,b)+corners*sz*1.077])
    shift=np.vstack([np.c_[w-u,h-v],np.zeros_like(corners)])
    model=RBFInterpolator((pin-(a,b))/sz,shift,kernel='thin_plate_spline',smoothing=.0064)
    ix=slice(None,None,density)
    x,y=X[ix,ix],Y[ix,ix]
    z=model((np.c_[x.ravel(),y.ravel()]-(a,b))/sz).reshape(x.shape+(2,))
    reach=np.max(np.linalg.norm(shift,axis=-1))+1.5
    delta=cv2.resize(np.float32(z),(X.shape[1],Y.shape[0]),interpolation=cv2.INTER_CUBIC)
    return np.clip(delta[...,0],-reach,reach),np.clip(delta[...,1],-reach,reach)
def register(n,i,part,im,X,Y,scale):
    rx=X.copy();ry=Y.copy()
    for z in range(7):
        pins=PINS.get((n,i,z))
        if not pins:continue
        l,t,w,h=cv2.boundingRect(np.uint8(part==z))
        if not w or not h:continue
        box=np.s_[t:t+h,l:l+w]
        keep=part[box]==z
        dx,dy=displace(pins,X[box],Y[box],9)
        rx[box][keep]+=dx[keep]
        ry[box][keep]+=dy[keep]
    return rx,ry,cv2.remap(im,2.*rx-.5,2.*ry-.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def confidence(n,i,part,role,R,X,Y,scale,pred):
    r,g,b=np.float32(R).transpose(2,0,1)
    lum=.28*r+.57*g+.15*b
    warm=r-np.maximum(g,b)
    chill=np.minimum(g,b)-r
    hair=part==6;chair=part==0;tunic=part==1;sleeve=part==3
    hand=part==4;bouquet=part==5;badge=role==34
    red=ramp(4.,25.,warm)*ramp(.08,.36,warm/(r+1.))
    flash=n==30156
    skin=ramp(3.,18.,r-b)*ramp(-3.,11.,g-b)*ramp(21.,58.,r)*ramp(.3,.599,g/(r+1.))
    conf=np.ones_like(lum)
    conf[hair]=(ramp(104.,38.,lum)*(1.-red*.964)*.907)[hair]
    conf[chair]=(ramp(238. if flash else 165.,133. if flash else 73.,lum)*(1.-red*.863))[chair]
    conf[role==38]=.127
    conf[role==36]*=ramp(131.,50.,lum[role==36])
    conf[badge]*=.283
    conf[hand]=((.421+.579*ramp(2.,22.,r-b))*ramp(196.,145.,lum)*
        ramp(.15,.489,(g+2.)/(r+3.))*(1.-ramp(8.,24.,chill)))[hand]
    conf[hand&(i==2)&flash]=ramp(3.,33.,r-b)[hand&(i==2)&flash]
    if i!=2:
        conf[tunic]*=(1.-.99*red[tunic])*(1.-.98*skin[tunic])
        conf[(part==2)]*=1.-.91*red[(part==2)]
    else:
        conf[tunic]*=(1.-.817*skin[tunic])
    conf[sleeve&~badge]*=1.-.772*red[sleeve&~badge]
    conf[sleeve]*=1.-.81*skin[sleeve]
    cloth=(tunic|sleeve|(part==2))&~badge
    conf[cloth]*=ramp(241. if flash else 207.,182. if flash else 137.,lum[cloth])
    conf[bouquet&(role==39)]=(.068+.917*red)[bouquet&(role==39)]
    conf[bouquet&(role!=39)]=(ramp(141.,94.,lum)*(1.-.961*red))[bouquet&(role!=39)]
    conf[(X<=1.)|(X>=1919.)|(Y<=1.)|(Y>=691.)]=0.
    # Hard matte for the caption regions; do the test in the source gate
    # after registration. Include the drop shadow and the English line.
    if n==29791:conf[(X>747.)&(X<1175.)&(Y>=598.)]=0.
    if n==29995:conf[(X>788.)&(X<1129.)&(Y>=600.)]=0.
    if n in (30156,30191):conf[(X>789.)&(X<1134.)&(Y>=592.)]=0.
    if n in (30107,30191) and i==2:
        conf[hair]*=.376
        if n==30191:conf[~(hand|sleeve)]=0.
    if i==1 and n in (30069,30156):
        conf[~(hair|tunic|chair|bouquet|sleeve)]=0.
        conf[sleeve]*=.448
    # Conservatively pull confidence back from silhouette and material
    # boundaries. Small trims still get colour through the diffuse shader.
    size=1.56 if n==29791 else 2.512
    part_id=part.astype(np.int16)
    sides=((part_id!=np.roll(part_id,1,axis=0))|(part_id!=np.roll(part_id,1,axis=1)))
    valid=((part>=0.)&~sides)
    margin=cv2.distanceTransform(segment(valid),cv2.DIST_L2,3)
    conf*=.076+.924*ramp(.0,size*scale,margin)
    conf[part<.0]=.0
    # Avoid painting a second silhouette onto an adjacent garment. Compare
    # against the model diffuse and colour family before accepting a fold.
    # Support is deliberately independent of the actor's expression.
    base=np.float32(pred)
    diffuse=base.mean(axis=2)
    balance=np.float32(R)-base
    d0=np.abs(lum-diffuse)
    chroma=np.max(balance,axis=2)-np.min(balance,axis=2)
    grey=(role==30)|(role==31)|(role==33)|(role==36)
    fabric=(grey&(sleeve|tunic|(part==2)))&(diffuse>51.)
    colorok=ramp(58.,21.,chroma)
    toneok=ramp(110. if flash else 66.,32. if flash else 16.,d0)
    reject=1.-ramp(37.,13.,lum)
    conf[fabric]*=(colorok*toneok*reject)[fabric]
    conf[grey&~fabric&~bouquet]*=(ramp(96.,33.,chroma)*ramp(80.,23.,d0))[grey&~fabric&~bouquet]
    conf[(part==2)&(i!=2)]*=ramp(.0,1.,(lum[(part==2)&(i!=2)]-17.)*.054)
    conf[chair]=0.
    # Patches always use their own UVs. Unobserved cover surfaces are
    # textured by the physical cloth and woven close-up samples.
    conf[badge]=0.
    conf[~hand&~hair&~bouquet&~grey]*=.24
    if i==1 and n in (30069,30156):conf[~hair]=.0
    if i in (3,4) and n!=29791:conf[~hair]*=.064
    if i==2 and n==30107:conf[~hair]*=.073
    if n==30191 and i==2:conf[sleeve]*=.12
    if i==2 and n==30156:
        conf[(Y<438.)&(X<1615.)&sleeve]=0.
        conf[(X<1646.)&hand]*=.19
    if i==2 and n==30069:
        conf[hand&(X<1367.)]=0.
        conf[sleeve&(X<976.)]=0.
    if n==29791:
        if i==1:
            conf[(X<742.)&tunic]=.0
            conf[((X<801.)&hand)|((X>921.)&(Y<536.)&hand)]=.0
        if i==2:
            conf[hand&((X<1521.)|(X>1654.)|(Y<490.))]=.0
        if i==3:
            conf[hand&((Y<499.)|(Y>548.))]=.0
            conf[(X>216.)&(X<503.)&(Y<424.)&sleeve]=.0
    neck=(tunic & (skin>.278))
    conf[neck]=.0
    if i==2:conf[tunic&(skin>.04)&(Y<407.)]=0.
    if n==30107:
        conf[hair&(lum>62.)]=.0
    # Delicate changes near seams are best left in the physical layer.
    # Throw out small islands instead of projecting a ghost sleeve or
    # attaching a piece of the background to a fast-moving wrist.
    if i in (2,4):conf[hair]=0.
    return cut(conf)
def soft_sample(rgb,pred,trust,part,role,scale):
    # Local, premultiplied colour changes. Refine coarse folds while
    # suppressing a second silhouette on a neighbouring strip of fabric.
    base=np.float32(pred)
    change=np.float32(rgb)-base
    blur=lambda a,r:cv2.GaussianBlur(a,(0,0),r*scale,borderType=cv2.BORDER_REPLICATE)
    col=np.zeros_like(base)
    soft=np.zeros_like(trust)
    close=(part==1)|(part==2)|(part==3)
    groups=[(close&((role==30)|(role==31)|(role==33)|(role==36)),4.14,11.7,.62),
            (part==4,1.79,6.61,.726),((part==5)&(role==39),1.06,6.28,.814),
            ((part==5)&(role!=39),2.15,7.32,.656),(part==6,1.81,7.76,.61)]
    for group,radius,detail,amount in groups:
        active=group&(trust>.001)
        if not active.any():continue
        x,y,w,h=cv2.boundingRect(np.uint8(active))
        zone=np.s_[y:y+h,x:x+w]
        mask=group[zone];weight=trust[zone]*mask
        # Near-boundary clipping keeps a sleeve grip or a bright access
        # lamp from increasing the exposure of the adjacent garment.
        z=change[zone]
        d=np.float32(np.clip(z,-84.,87.))
        mass=blur(weight,detail)
        lf=blur(d*weight[...,None],detail)/np.maximum(.037,mass)[...,None]
        low=np.clip(lf,-52.,56.)
        high=np.clip(d-lf,-51.,43.)
        clean=base[zone]+amount*low+.965*high
        valid=blur(weight,radius)
        conf=weight*ramp(.037,.641,valid)
        # Feather both sides of a material boundary. Tiny invalid islands
        # should not show up as a punched-out region in a full coat.
        feather=ramp(.0,.498,valid)
        conf=(.746*conf+.254*valid*feather)*mask
        col[zone][mask]=clean[mask]
        soft[zone][mask]=conf[mask]
    return np.float32(np.clip(col,.0,255.)),cut(soft)
def crop(n,i,scene,raw,G,cam,shift,scale,pred):
    target=(G[:,:,2]==i)&(G[:,:,1]>=0.)
    x,y,w,h=cv2.boundingRect(segment(target))
    if w*h<120:return None
    t=max(0,y-4);l=max(0,x-4);b=min(y+h+4,len(G));r=min(x+w+4,G.shape[1])
    box=np.s_[t:b,l:r]
    role,part,seat,z=G[box].transpose(2,0,1)
    part=np.where(seat==i,part,-1.)
    X,Y=np.meshgrid((np.arange(l,r,dtype='f')+.5)/scale,(np.arange(t,b,dtype='f')+.5)/scale)
    rx,ry,rgb=register(n,i,part,raw,X,Y,scale)
    trust=confidence(n,i,part,role,rgb,rx,ry,scale,pred[box])
    rgb,trust=soft_sample(rgb,pred[box],trust,part,role,scale)
    # Premultiply for mipmaps / anisotropic filtering, and pack sub-mm
    # relative optical depth in the two spare visibility channels.
    rgba=np.uint8(np.rint(np.dstack([rgb*trust[:,:,None],trust*255.])))
    val=scene.cast[i]
    vp=camera_matrix(cam,shift,scene.w,scene.h)
    q=val.q
    D=vp@q['root']
    C=vp@q['chair']
    H=D@q['head']
    centre=D[3,3]
    dz=np.rint(256.*(z-centre+128.)).clip(0,65535).astype(np.int32)
    mask=np.uint8(np.dstack([dz>>8,dz&255,part+1.,role]))
    mask[trust<.002]=0
    meta=dict(n=n,actor=i,base=D.tolist(),chair=C.tolist(),head=H.tolist(),
              quality=SAMPLES[n][i],crop=[l,t,r,b],scale=scale,
              posture=[float(q['head'][0,2]),*q['motion'].tolist()],
              pose=q['arm'],pixels=int(np.count_nonzero(trust>.1)))
    return meta,rgba,mask
def pack(tiles,max_width):
    order=sorted(range(len(tiles)),key=lambda j:-tiles[j][1].shape[0])
    strips=[];height=0;place={};highest=0
    for j in order:
        image=tiles[j][1]
        h,w=[int(x) for x in image.shape[:2]]
        pad=8
        for row in strips:
            if row[0]+w+pad<=max_width:
                place[j]=(row[0],row[1])
                row[0]+=w+2*pad
                break
        else:
            strips.append([w+3*pad,height+pad])
            place[j]=(pad,height+pad);height+=h+2*pad
        highest=max(highest,place[j][0]+w+pad)
    atlas=np.zeros((height,highest,4),dtype=np.uint8);mask=np.zeros_like(atlas)
    meta=[]
    for j,(d,r,m) in enumerate(tiles):
        x,y=place[j]
        h,w=r.shape[:2]
        atlas[y:y+h,x:x+w]=r;mask[y:y+h,x:x+w]=m
        d['rect']=[x,y,x+w,y+h]
        meta.append(d)
    return atlas,mask,meta
def bake(scale):
    t0=time.monotonic()
    W,H=int(1920*scale),int(692*scale)
    FOLDER.mkdir(exist_ok=True)
    fetch(SAMPLES.keys(),3840)
    scene=Cabin(W,H,False,False)
    scene.measure=2.
    edit=Edit('inside')
    out={i:[] for i in scene.cast}
    for n,takes in SAMPLES.items():
        shot=edit.cue(edit.locate(n)).shot
        cam,shift=scene.at(shot,n)
        scene.measure=1.
        pred=scene.render(cam,shift)[:,:,:3]
        scene.measure=2.
        result=scene.render(cam,shift)
        native=image(n,3840)[112:-112]
        for i in takes:
            pack0=crop(n,i,scene,native,result,cam,shift,scale,pred)
            if pack0:out[i].append(pack0)
        print(n,'surface samples',sum(x[-1][0]['pixels'] for k,x in out.items() if k in takes and x),round(time.monotonic()-t0,3),flush=True)
    report={}
    for i,tiles in out.items():
        if not len(tiles) or len(tiles)>6:raise ValueError('invalid coverage')
        rgba,support,meta=pack(tiles,4096)
        name='tailor%02d'%i
        # This asset contains no face, sky, captions, foreground viewer
        # image or background. UV coordinates depend only on a mesh point.
        raw=FOLDER/(name+'.npz')
        np.savez_compressed(raw,color=rgba,support=support,meta=json.dumps(meta))
        report[name]={m['n']:m['pixels'] for m in meta}
        print(name,rgba.shape,raw.stat().st_size,flush=True)
    path=BASE/'evidence'/'costume.json'
    path.write_text(json.dumps(dict(scale=scale,units='isolated visible sample count',patches=report),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--scale',type=float,choices=[1.,1.5,2.],default=1.5)
    bake(p.parse_args().scale)

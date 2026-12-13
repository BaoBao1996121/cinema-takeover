"""Calibrate broad incident light in garment and scalp space.

Match only like materials on the same object. UV charts are independent
of the viewing camera. Eyes, mouths, specular lenses, letterbox and scenery
are not lighting samples. The runtime holds no source picture or depth maps.
"""
from pathlib import Path
import sys,json,time,argparse
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from proof import BASE
sys.path.insert(0,str(BASE))
from cabin import Cabin
from cutlist import Edit
from luminary import W,H,PER_ROW,place
from vault import Vault

ROOT=BASE/'asset'/'cabin'
# One fitting width per part. A larger kernel steers the fit away from
# individual face features or fingers. The split face charts contain a
# single diffuse change, with a second, broader skin-colour estimate.
SHAPE={1:(0,0,240,120,1.81,.891),2:(240,0,144,120,1.82,1.031)}
for j,(sigma,strength) in enumerate([(3.13,.657),(2.412,.787),(2.632,.6),(1.84,.862),(2.65,.641),
                                     (1.96,.882),(2.51,.823),(2.51,.823),(3.1,.676),(1.91,.94),(1.84,.997)]):
    SHAPE[3+j]=(64*(j%6),120+44*(j//6),64,44,sigma,strength)

def sat(x):return np.clip(x,.0,1.)
def ramp(a,b,x):
    u=sat((x-a)/(b-a))
    return u*u*(3.-2.*u)
def blur(img,sigma):
    return cv2.GaussianBlur(img,(0,0),sigma,borderType=cv2.BORDER_REPLICATE)
def recover(region,w,h,sigma,strength,values):
    u,v,c,a=values
    # Bilinear splatting prevents a large near-field texel being over-
    # represented. Subsequent normalisation is per surface and per key.
    x=np.int32(u);y=np.int32(v)
    dx=u-x;dy=v-y
    bins=(x+w*y)
    plate=np.column_stack([a,a[:,None]*c]).astype('f')
    sums=np.zeros((w*h,4),'f')
    for b,q in ((bins,(1-dx)*(1-dy)),(bins+1,dx*(1-dy)),(bins+w,(1-dx)*dy),(bins+w+1,dx*dy)):
        for j in range(4):sums[:,j]+=np.bincount(b,weights=q*plate[:,j],minlength=w*h)
    sums=sums.reshape(h,w,4)
    # Trim hot outliers before smoothing. A saturated cabin screen behind
    # a lock of hair is never allowed to recolour the entire fringe.
    sums*=np.minimum(1.,12./np.maximum(.01,sums[:,:,:1]))
    def fitted(r):
        layer=blur(sums,r)
        weight=layer[:,:,0]
        norm=layer[:,:,1:]/np.maximum(.019,weight)[:,:,None]
        return norm*ramp(.007,.229,weight)[:,:,None]
    value=fitted(sigma)
    low=fitted(sigma*2.91)
    if region==1:
        estimate=.261*low+.739*value
        # Highlights retain their anisotropy, only modulating the energy.
        estimate=np.clip(estimate,-36.,47.)
    elif region==2:
        estimate=.322*low+.678*value
        estimate=np.clip(estimate,-35.,37.)
    else:
        estimate=.351*low+.649*value
        estimate=np.clip(estimate,-48.,49.)
    return estimate*strength

def fit(frame,shot,G,ref,pred,scale):
    x,y,zone,station=G.transpose(2,0,1)
    key=np.uint8(zone+station*16.)
    edge=(key!=np.roll(key,1,0))|(key!=np.roll(key,1,1))
    mask=(key!=0)&(zone>.4)
    margin=cv2.distanceTransform(np.uint8(mask&~edge),cv2.DIST_L2,3)
    inside=.11+.89*ramp(.0,2.913*scale,margin)
    # Exclude the two lines of dialogue near the foot of the source gate.
    inside[round(578*scale):,round(514*scale):round(1398*scale)]=0.
    rows=np.where(mask&(inside>.02))
    ids=key[rows];u=x[rows]-.5;v=y[rows]-.5
    src=ref[rows].astype('f');dst=pred[rows].astype('f')
    conf=inside[rows]
    dat={}
    for index in np.unique(ids):
        i,j=divmod(int(index),16)
        if i<1 or i>4 or j not in SHAPE:continue
        S=(ids==index)
        if S.sum()<39:continue
        l,t,w,h,radius,strength=SHAPE[j]
        colour=src[S]
        r,g,b=colour.T
        warm=r-b
        lum=r*.295+g*.589+b*.116
        p=dst[S];base=p[:,0]*.295+p[:,1]*.589+p[:,2]*.116
        delta=colour-p
        dy=lum-base
        chrom=np.ptp(delta,axis=1)
        attn=conf[S]
        if j==1:
            # Avoid skin-coloured samples on low bangs, or bright panels
            # through the silhouette. Retain warm light on tips.
            attn*=1.-.883*ramp(13.,41.,warm)*ramp(1.14,1.51,(r+4.)/(g+4.))
            attn*=ramp(72.,18.,abs(dy))*ramp(39.,16.,chrom)
            attn*=ramp(104.,53.,lum)+ramp(49.,138.,base)
            attn*=ramp(44.,4.,np.maximum(b,g)-r)
            delta=np.clip(delta,-52.,57.)
        elif j in (2,3):
            attn*=ramp(80.,29.,abs(dy))*ramp(59.,17.,chrom)
            attn*=ramp(5.,29.,lum)*ramp(-21.,4.,warm)
            attn*=1.-.671*ramp(1.165,2.42,(g+5.)/(r+5.))
            delta=np.clip(delta,-51.,51.)
            if i==3 and j==2 and shot in (44,46):strength*=.84
            if j==3:attn*=ramp(3.,21.,r-b)
        else:
            attn*=ramp(107.,28.,abs(dy))*ramp(57.,19.,chrom)
            if j in (4,5):
                attn*=ramp(46.,12.,r-b)*ramp(47.,17.,g-r)
                attn*=1.-ramp(51.,98.,dy)*ramp(62.,10.,base)
            if j in (6,7,8,9,10,13) and i!=2:
                attn*=ramp(62.,21.,warm)*ramp(36.,16.,r-g)
            if j==11:attn*=ramp(-8.,18.,warm)
            if j==12:attn*=ramp(8.,33.,r-g)
            if j==13:attn*=1.-ramp(8.,25.,r-g)
            delta=np.clip(delta,-64.,68.)
        keep=attn>.018
        if not np.any(keep):continue
        values=(u[S][keep]-l,v[S][keep]-t,delta[keep],np.minimum(1.,attn[keep]))
        if i not in dat:dat[i]=np.zeros((H,W,3),'f')
        dat[i][t:t+h,l:l+w]=recover(j,w,h,radius,strength,values)
    return dat
def bake(step=4,width=1248,ss=1,shots=None):
    start=time.monotonic()
    cv2.setNumThreads(2)
    scale=width/1920.;height=round(scale*692)
    stage=Cabin(width,height,bounce=False)
    stage.lighting=0.
    film=Vault()
    paths=ROOT
    result={i:[] for i in range(1,5)}
    stats=[]
    try:
        for cue in Edit('inside').rails:
            k=cue.shot
            if shots and k not in shots:continue
            keys=sorted(set(range(cue.start,cue.end,step))|{cue.end-1})
            print('incident light',k,len(keys),flush=True)
            row={i:[] for i in range(1,5)}
            for n in keys:
                cam,off=stage.at(k,n)
                stage.measure=.0;live=stage.render(cam,off,ss=ss)
                stage.measure=3.;g=stage.render(cam,off)
                source=cv2.resize(film.decode(n)[0][:,:,::-1],(width,height),interpolation=cv2.INTER_AREA)
                samples=fit(n,k,g,source,live,scale)
                for i in row:
                    row[i].append(samples.get(i))
            for i,items in row.items():
                empty=np.zeros((H,W,3),'f')
                if all(z is None for z in items):continue
                a=np.stack([m if m is not None else empty for m in items])
                # Never smooth across a cut. Filtering the UV signal in time
                # also avoids collecting the passing highlight twice.
                a=gaussian_filter1d(a,max(.506,1.04/step),axis=0,mode='nearest')
                q=np.uint8(np.clip(128.+np.rint(2.*a),.0,255.))
                result[i].extend((k,n,v) for n,v in zip(keys,q))
                stats.append(dict(shot=k,station=i,frames=keys,nonzero=int(np.count_nonzero(q!=128))))
            print('elapsed',round(time.monotonic()-start,2),flush=True)
    finally:film.close()
    for i,records in result.items():
        if not records:continue
        values=np.full((((len(records)+PER_ROW-1)//PER_ROW)*H,W*PER_ROW,3),128,'u1')
        entries=[]
        for j,(k,n,pixels) in enumerate(records):
            x,y=place(j)
            values[y:y+H,x:x+W]=pixels
            entries.append((k,n))
        dest=paths/f'lighting{i:02d}.npz'
        tmp=dest.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,values=values,entries=np.int32(entries))
        tmp.replace(dest)
        print(i,len(entries),dest.stat().st_size,flush=True)
    (BASE/'evidence'/'radiometry.json').write_text(json.dumps(dict(schema=1,width=width,step=step,
        samples=ss,charts=SHAPE,records=stats),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--step',type=int,choices=range(1,17),default=3)
    arg.add_argument('--width',type=int,default=1248)
    arg.add_argument('--ss',type=int,default=1)
    opt=arg.parse_args()
    bake(opt.step,opt.width,opt.ss)

"""Fit an inverse-depth field to three rows. Resolves tracked nose/cheek
relief in the same gate so portraits and seating can be rendered together.
Generates a real metric displacement, never RGB or a 2D warp.
"""
import cv2,numpy as np
from pathlib import Path
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import median_filter,gaussian_filter1d
from vault import LIB,Vault
ROOT=LIB/'performance'
def clean(rows):
    rows=rows.copy()
    c=np.median(rows[:,:,:468,:2],axis=2)
    for j in range(len(c[0])):
        ref=median_filter(c[:,j],size=(5,1),mode='nearest')
        error=np.linalg.norm(c[:,j]-ref,axis=1)
        bad=error>36
        ok=np.where(~bad)[0]
        for i in np.where(bad)[0]:
            a=ok[ok<i][-1] if np.any(ok<i) else ok[0]
            b=ok[ok>i][0] if np.any(ok>i) else ok[-1]
            p=(i-a)/max(1,b-a)
            rows[i,j]=rows[a,j]*(1-p)+rows[b,j]*p
    return rows
def channels(data,n,v):
    c,q=v.decode(n)
    return q.astype('f')
def bake():
    v=Vault()
    data=np.load(ROOT/'track009.npz')
    a,b=int(data['start']),int(data['stop'])
    pts=clean(data['points'])
    inverse=np.reciprocal(np.array([3.83,3.22,2.77],'f'))
    maps=[channels(data,n,v) for n in range(a,b)]
    coeff=[]
    for q,ps in zip(maps,pts):
        values=[]
        for p in ps:
            x,y=np.rint(np.median(p[:468,:2],axis=0)*[672/1920,242/692]).astype(int)
            values.append(float(np.median(q[y-10:y+10,x-10:x+10])))
        scale=(inverse[2]-inverse[0])/np.clip(values[2]-values[0],17.,55.)
        coeff.append((scale,float(np.mean(inverse-np.multiply(values,scale)))))
    archive=ROOT/'relief009.r16'
    triangles=data['faces']
    with archive.open('wb') as f:
        for q,ps,(A,B) in zip(maps,pts,coeff):
            base=q*A+B
            # Clamp foreground motion, not visibility. Directly adjacent faces have
            # measured proportions. The heads retain their front-to-back order.
            q=np.clip(base,.114,.746).astype('f')
            q=cv2.bilateralFilter(q,5,.008,1.18)
            field=1./cv2.resize(q,(960,346),interpolation=cv2.INTER_LINEAR)
            for p,dist in zip(ps,1./inverse):
                p=p[:468].copy()
                xy=p[:,:2]*.5-.5
                centre=np.mean(xy,axis=0)
                ext=np.ptp(xy,axis=0)
                l,t=np.maximum(np.floor(centre-ext*.8),0).astype(int)
                r,g=np.minimum(np.ceil(centre+ext*.82),[960,346]).astype(int)
                yy,xx=np.mgrid[t:g,l:r]
                dz=(p[:,2]-np.median(p[:,2]))*(dist/2600.)
                zfit=LinearNDInterpolator(xy,dz,fill_value=0.)(xx,yy)
                # Extend the FaceMesh to the scalp without a depth step at the jaw.
                r2=((xx-centre[0])/(.656*ext[0]))**2+((yy-centre[1])/(.69*ext[1]))**2
                w=np.clip((1.09-r2)*2.4,0.,1.)
                w=w*w*(3.-2.*w)
                z=dist+zfit+.047*np.clip(r2-.38,0,1)
                field[t:g,l:r]=(1.-w)*field[t:g,l:r]+w*z
            assert np.isfinite(field).all()
            f.write(field.astype(np.float16).tobytes())
    print('metric depth',a,b,archive.stat().st_size,triangles.shape)
    v.close()
if __name__=='__main__':bake()

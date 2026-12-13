"""Recover tile variation from the underside of the lift. Grayscale
reflectance only: store the receptive field on each physical surface, no
source camera at playback. Anchors are x,y on the active 1920 x 692 gate.
"""
import sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from vault import Vault

# Coplanar surface samples avoiding the stencilled serials and the hot plume.
PATCHES=[
 (28211,[(98,168),(512,43),(560,103),(124,229)]),
 (28211,[(643,57),(853,17),(932,185),(784,222)]),
 (28211,[(203,247),(609,134),(708,250),(330,347)]),
 (28167,[(137,548),(597,476),(657,541),(160,617)])]
def whiten(face):
    # Split illumination from mineral patches. Scale against a robust
    # deviation per swatch so that one chipped edge can't white out a tile.
    coarse=cv2.GaussianBlur(face,(0,0),max(6.,face.shape[0]*.227))
    detail=face-coarse
    sigma=max(3.,np.percentile(abs(detail),85))
    v=np.tanh(detail/sigma*.69)
    # Permit repeats without a visible jump on the corner returns.
    edge=max(3,face.shape[1]//36)
    w=np.linspace(.5,.0,edge)[None,:]
    for axis in (0,1):
        v=v.T
        p=v[:,:edge].copy();q=v[:,-1:-1-edge:-1].copy()
        v[:,:edge]=p+(q-p)*w;v[:,-1:-1-edge:-1]=q+(p-q)*w
    return np.clip(127.5+125.*v,.0,255.).astype('uint8')
def build():
    v=Vault()
    fields=[]
    for i,(frame,corners) in enumerate(PATCHES):
        img=v.decode(frame)[0].astype('f')
        w,h=[(512,128),(256,256),(384,192),(512,128)][i]
        screen=np.float32([[0.,0.],[w-1.,0.],[w-1.,h-1.],[0.,h-1.]])
        H=cv2.getPerspectiveTransform(np.array(corners,np.float32),screen)
        face=cv2.warpPerspective(img,H,(w,h),flags=cv2.INTER_CUBIC)
        field=whiten(cv2.cvtColor(face,cv2.COLOR_BGR2GRAY))
        fields.append(cv2.resize(field,(512,512),interpolation=cv2.INTER_CUBIC))
    v.close()
    out=np.stack(fields,-1)
    target=ROOT/'asset'/'ceramic.png'
    Image.fromarray(out).save(target)
    print(target.name,out.shape,np.round(out.std(axis=(0,1)),2))
if __name__=='__main__':build()

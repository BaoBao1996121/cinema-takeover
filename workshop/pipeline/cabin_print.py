"""Perspective-correct local panel samples in the cabin.

The source coordinate convention is the 1920 x 692 active aperture.
Only unobstructed swatches are unpacked. Indexing is shared by the UV
builder and the physical racks, suits, benches, foot rails and lids.
"""
from pathlib import Path
import cv2,numpy as np,sys
from proof import BASE,image,fetch
ROOT=BASE/'asset'/'cabin'
PATCHES=[
('main',29791,(128,104,287,98,286,195,138,196),656,392),
('four',29791,(115,22,215,18,225,68,125,70),414,206),
('bay',29791,(1539,5,1630,5,1644,91,1544,90),362,332),
('indicator',29791,(227,232,277,231,278,250,231,250),268,104),
('outlet',29791,(1085,169,1148,169,1148,242,1080,244),273,320),
('cover',29791,(1687,24,1758,22,1755,99,1688,100),287,310),
('body',29791,(1767,509,1887,549,1874,579,1751,540),509,101),
('cap',29791,(1139,480,1281,479,1291,489,1149,490),578,92),
('top',29791,(1241,569,1316,564,1322,588,1242,593),433,142),
('hood',29791,(1347,56,1382,47,1372,130,1346,130),174,395),
('badge',30195,(1174,333,1226,337,1224,365,1173,361),201,116),
('clasp',29791,(335,56,398,56,398,79,337,78),326,118),
('panel',29791,(518,4,595,5,595,117,518,113),319,456),
('fabric',30069,(945,152,1005,155,996,292,944,292),244,526),
('white',30069,(1826,377,1871,382,1870,525,1836,522),183,551),
('central',29791,(925,7,987,8,996,104,926,99),284,391),
('red',29791,(1448,31,1476,24,1476,84,1449,98),158,323),
('plate',30069,(1607,216,1627,212,1624,241,1609,241),115,171),
('stencil',30107,(955,610,1046,625,1028,678,939,654),378,231),
('device',29791,(39,0,92,0,93,73,38,70),221,273),
('foil',29791,(1479,586,1528,576,1545,604,1492,608),288,133)]
W=2048
def fit():
    pad=9;rows=[];maximum=0
    rect={}
    for label,n,c,w,h in sorted(PATCHES,key=lambda record:-record[-1]):
        for a in rows:
            if a[0]+w+pad<W:
                rect[label]=(a[0],a[1],w,h)
                a[0]+=w+pad*2;break
        else:
            rows.append([w+3*pad,maximum+pad]);rect[label]=(pad,maximum+pad,w,h);maximum+=h+pad*2
    return rect,((maximum+255)//256)*256
RECT,H=fit()
def uv(label,u,v):
    x,y,w,h=RECT[label]
    return np.stack(np.broadcast_arrays((x+u*(w-2)+1.)/W,(y+v*(h-2)+1.)/H),axis=-1)
def bake():
    canvas=np.zeros((H,W,3),np.uint8)
    sources=sorted({p[1] for p in PATCHES})
    fetch(sources,3840)
    for n in sources:
        rgb=image(n,3840)[112:-112]
        for label,frame,quad,w,h in PATCHES:
            if frame!=n:continue
            x,y,w,h=RECT[label]
            a=np.float32(quad).reshape(4,2)*2.
            b=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])
            T=cv2.getPerspectiveTransform(a,b)
            patch=cv2.warpPerspective(rgb,T,(w,h),flags=cv2.INTER_CUBIC)
            canvas[y-7:y+h+7,x-7:x+w+7]=np.pad(patch,((7,7),(7,7),(0,0)),mode='edge')
    ROOT.mkdir(parents=True,exist_ok=True)
    print('UV',W,H,len(RECT))
    if not cv2.imwrite(str(ROOT/'interior.png'),canvas[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,5]):raise IOError('surface samples')
if __name__=='__main__':bake()

"""Track a locally supplied performance. Output stays next to the source cache.
All coordinates are relative to the camera gate. No identification or face swapping.
"""
import os,json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
import cv2, mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions
from vault import Vault,LIB
RAW=Path(os.environ['RUHUA_FACE'])
MODEL=RAW/'face_landmarker.task'
CROPS={9:(28016,28045,[(321,0,371,338),(713,29,385,370),(1104,13,411,403)])}
def boost(img,value):
    return cv2.LUT(img,(np.power(np.arange(256,dtype='f')/255.,value)*255+.5).astype(np.uint8))
def read(locator,img,rect):
    x,y,w,h=rect
    res=[]
    for exp,s,dx,dy in ((.61,1,0,0),(.81,1.13,.02,.03),(.51,.887,-.031,.02),(.96,1.,.015,-.032),(.42,1.31,0.,0.)):
        l=max(0,int(x+w*(.5*(1-s)+dx)));r=min(img.shape[1],int(x+w*(.5*(1+s)+dx)))
        t=max(0,int(y+h*(.5*(1-s)+dy)));b=min(img.shape[0],int(y+h*(.5*(1+s)+dy)))
        view=boost(img[t:b,l:r],exp)
        result=locator.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=view))
        if result.face_landmarks:
            pts=np.asarray([[p.x*(r-l)+l,p.y*(b-t)+t,p.z*(r-l)] for p in result.face_landmarks[0]],'f')
            if not ((x+.14*w)<pts[1,0]<(x+.91*w) and y<pts[1,1]<(y+h)):continue
            if not 71<np.ptp(pts[:,1])<286:continue
            res.append(pts)
            if len(res)>=2:break
    if res:return np.median(res,axis=0)
def follow(pts,i,j,gray):
    field=pts.copy()
    for a in range(i,j,int(np.sign(j-i))):
        pos=field[:,:2].copy()
        q,mask,err=cv2.calcOpticalFlowPyrLK(gray[a],gray[a+(1 if j>i else -1)],pos,None,winSize=(31,31),maxLevel=4)
        mv=(q-pos)
        median=np.median(mv,axis=0)
        bad=(np.linalg.norm(mv-median,axis=1)>10.)|(mask[:,0]==0)
        mv[bad,:]=median
        field[:,:2]+=mv
    return field
def solve(shot):
    a,b,crops=CROPS[shot]
    src=Vault()
    gray=[]
    conf=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(MODEL)),num_faces=1,
              min_face_detection_confidence=.19,min_face_presence_confidence=.265)
    points=np.full((b-a,len(crops),478,3),np.nan,'f')
    with vision.FaceLandmarker.create_from_options(conf) as locator:
        for i,n in enumerate(range(a,b)):
            img=src.decode(n)[0][:,:,::-1].copy()
            gray.append(boost(cv2.cvtColor(img,cv2.COLOR_RGB2GRAY),.59))
            for m,box in enumerate(crops):
                p=read(locator,img,box)
                if p is not None:points[i,m]=p
            print(n,' '.join('--' if not np.isfinite(q).all() else '%d,%d'%tuple(q[1,:2]) for q in points[i]),flush=True)
    src.close()
    valid=np.isfinite(points).all(axis=(2,3))
    for m in range(len(crops)):
        keys=np.where(valid[:,m])[0]
        if not len(keys):raise ValueError('No usable track')
        for j in np.where(~valid[:,m])[0]:
            i=int(keys[np.argmin(np.abs(keys-j))])
            points[j,m]=follow(points[i,m],i,j,gray)
        centre=np.mean(points[:,m,:,:],axis=1,keepdims=True)
        points[:,m]=centre+gaussian_filter1d(points[:,m]-centre,.725,axis=0)
    edges=vision.FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION
    tris=np.array([f.start for f in edges],np.int32).reshape(-1,3)
    assert np.isfinite(points).all()
    folder=LIB/'performance';folder.mkdir(exist_ok=True)
    path=folder/('track%03d.npz'%shot)
    np.savez_compressed(path,gate=(1920,692),start=a,stop=b,points=points,valid=valid,faces=tris)
    print('wrote',path,points.shape,tris.shape,'direct',valid.sum(axis=0),'interpolated',(~valid).sum(axis=0))
if __name__=='__main__':solve(9)

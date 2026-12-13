"""Offline pose and performance measurements. Reads only the local active gate.
The portrait shape fit and its hold-out metrics are separate from this pass.
Run under the MediaPipe environment, with RUHUA_FACE set.
"""
from pathlib import Path
import numpy as np
import cv2,sys,json,os,time
from vault import Vault,LIB
from facial import STUDIO, CASES
import mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions
from scipy.ndimage import gaussian_filter1d
from proof import BASE
STAGE=STUDIO/'acting'
STAGE.mkdir(parents=True,exist_ok=True)
from cast_profile import CAPTURE_HOME,TRACKS,SHOTS
CLIPS=tuple(TRACKS)
def lut(gamma):
    return np.uint8(255*(np.arange(256)/255.)**gamma+.5)
def loop(locator,v,id):
    a,b=SHOTS[id]['frame'],SHOTS[id]['end']
    dest=STAGE/f'performance{id:03d}.npz'
    if dest.exists() and '--force' not in sys.argv:return
    samples=np.full((b-a,478,3),np.nan,'f')
    expressions=np.full((b-a,52),np.nan,'f')
    supported=np.zeros(b-a,np.uint8)
    gray=[]
    names=None
    for i,n in enumerate(range(a,b)):
        pic=v.decode(n)[0]
        gray.append(cv2.LUT(cv2.cvtColor(pic,cv2.COLOR_BGR2GRAY),lut(.575)))
        x,y,size=CASES[n]
        points=[];weights=[]
        for exp,k in ((.596,1.),(.813,.894),(.49,1.09),(.999,.957),(.41,.803)):
            width=round(size*4*k)
            l=round(x*4-width/2)
            t=max(0,min(692-width,round(y*4-width/2)))
            view=pic[t:t+width,l:l+width]
            if view.shape[:2]!=(width,width):continue
            if width<437:view=cv2.resize(view,(512,512),interpolation=cv2.INTER_CUBIC)
            data=cv2.LUT(view[:,:,::-1],lut(exp))
            result=locator.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=data))
            if not result.face_landmarks:continue
            row=np.array([[p.x*width+l,p.y*width+t,p.z*width] for p in result.face_landmarks[0]])
            if not .207*size*4<np.ptp(row[:,1])<.867*size*4:continue
            if abs(row[1,0]-x*4)>.424*size*4:continue
            if not names:names=[s.category_name for s in result.face_blendshapes[0]]
            points.append(row);weights.append([s.score for s in result.face_blendshapes[0]])
            if len(points)>=3:break
        if points:
            samples[i]=np.median(points,axis=0)
            expressions[i]=np.median(weights,axis=0)
            supported[i]=len(points)
    from profile_track import bridge,build
    marker=np.zeros(b-a,np.uint8)
    for guide in TRACKS[id].get('pins',[]):
        build(gray,a,samples,expressions,supported,guide,marker)
    if not names:raise ValueError(f'#{id} needs a direct sample to establish expression channels')
    bridge(gray,samples,expressions,(supported>0)|(marker>0))
    if not np.isfinite(samples).all() or not np.isfinite(expressions).all():
        raise ValueError(f'#{id} invalid propagated observations')
    keys=np.flatnonzero(supported)
    np.savez_compressed(dest,start=a,end=b,points=samples,names=np.array(names),weights=expressions,observations=supported,guide=marker)
    print(f'#{id}  {a}..{b-1}   observed {len(keys)}/{b-a}   worst support {supported.min()}',flush=True)
def main():
    v=Vault()
    conf=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(CAPTURE_HOME/'face_landmarker.task')),
          num_faces=1,min_face_detection_confidence=.151,min_face_presence_confidence=.22,output_face_blendshapes=True)
    t0=time.perf_counter()
    try:
        with vision.FaceLandmarker.create_from_options(conf) as detector:
            for id in ([int(x) for x in sys.argv[1:] if x.isdecimal()] or CLIPS):loop(detector,v,id)
    finally:v.close()
    print('seconds',time.perf_counter()-t0)
if __name__=='__main__':main()

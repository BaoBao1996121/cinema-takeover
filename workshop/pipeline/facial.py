"""Offline multi-view face survey in a head-fixed frame, in centimetres.
Inputs are a role's documented scene crops and the MediaPipe canonical topology.
All data stays in RUHUA_FACE. An evaluation frame has no effect on the fit.
"""
from pathlib import Path
import os,sys,json,hashlib
import numpy as np
import cv2
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from scipy.sparse import coo_matrix,eye
from scipy.sparse.linalg import spsolve
from proof import CACHE,image
from cast_profile import STUDIO,ART,TRAIN,TEST,CASES,CAPTURE_HOME
ART.mkdir(exist_ok=True,parents=True)
def read_template():
    raw=(CAPTURE_HOME/'base.obj').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='8bac80443397e113f41a8b565ea72c59390bc031d9defab289dba7bc0c54e618':
        raise ValueError('Check MediaPipe face topology')
    lines=raw.decode('utf-8').splitlines()
    v=np.array([x.split()[1:] for x in lines if x.startswith('v ')],float)
    faces=np.array([[int(t.split('/')[0])-1 for t in x.split()[1:]] for x in lines if x.startswith('f ')],np.int32)
    return v,faces
def crop(n):
    path=ART/f'crop{n}.png'
    if path.is_file() and '--refresh-crops' not in sys.argv:return cv2.imread(str(path))
    x,y,w=CASES[n]
    a=image(n,3840)[112:-112,:,::-1]
    top=int(max(0,min(a.shape[0]-w*8,round((y-w/2)*8))))
    left=int((x-w/2)*8)
    view=np.ascontiguousarray(a[top:top+w*8,left:left+w*8])
    cv2.imwrite(str(path),view)
    return view

def collect():
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions
    conf=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(CAPTURE_HOME/'face_landmarker.task')),
               num_faces=1,min_face_detection_confidence=.16,min_face_presence_confidence=.25,output_face_blendshapes=True)
    from proof import fetch
    fetch([n for n in TRAIN+TEST if '--refresh-crops' in sys.argv or not (ART/f'crop{n}.png').is_file()],w=3840)
    with vision.FaceLandmarker.create_from_options(conf) as locator:
        for n in TRAIN+TEST:
            path=ART/f'land{n}.npz'
            img=crop(n)
            if path.is_file() and '--force' not in sys.argv:continue
            width=img.shape[1]
            samples,blends=[],[]
            for ratio,exp in [(1.,.66),(.916,.84),(1.,1.),(.844,.58),(1.,.43),(.79,.8),(.91,.5)]:
                start=round(.5*(1.-ratio)*width)
                sample=img[start:width-start,start:width-start,::-1]
                pic=cv2.LUT(sample,(np.power(np.arange(256,dtype='f')/255.,exp)*255+.5).astype(np.uint8))
                res=locator.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=pic))
                if res.face_landmarks:
                    w=width-2*start
                    data=np.array([[p.x*w+start,p.y*w+start,p.z*w] for p in res.face_landmarks[0]])
                    if np.ptp(data[:,1])<.222*width:continue
                    if np.linalg.norm(data[1,:2]-width/2)>.456*width:continue
                    samples.append(data)
                    blends.append([v.score for v in res.face_blendshapes[0]])
                if len(samples)>=4:break
            if samples:
                p=np.median(samples,axis=0)
                print(n,len(samples),width,np.rint([*p[1,:2],np.ptp(p[:,0]),np.ptp(p[:,1])]).astype(int),flush=True)
                np.savez(path,points=p,blends=np.median(blends,axis=0))
            else:
                # An old matching file may predate the current window.
                # Never report a successful detection by reusing a stale one.
                print(n,'no fit',flush=True)
                if '--force' in sys.argv:raise ValueError(f'No face in selected sample {n}. Review the crop or replace this sample.')

def mat(x):
    return Rotation.from_rotvec(x[:3]).as_matrix()
def project(x,v):
    p=v@mat(x).T
    return x[4:6]+p[...,:2]*[x[3],-x[3]]/(1.-p[...,2:3]*x[6])
def pose(V,uv,previous=None):
    # Start from scaled orthographic Procrustes, then solve finite perspective.
    A=V-V.mean(axis=0);xy=uv-uv.mean(axis=0)
    B=np.linalg.lstsq(A,xy*[1,-1],rcond=None)[0].T
    side=B[0]/np.linalg.norm(B[0])
    front=np.cross(side,B[1]);front=front/np.linalg.norm(front)
    up=np.cross(front,side)
    r0=Rotation.from_matrix([side,up,front]).as_rotvec()
    s=np.linalg.norm(B,axis=1).mean()
    u=np.r_[r0,s,uv.mean(axis=0),.006] if previous is None else previous
    def res(x):
        px=(project(x,V)-uv)/max(1.,s)
        return np.r_[px.ravel(),(x[6]-.0049)*81.]
    return least_squares(res,u,bounds=([-6,-6,-6,1,-5000,-5000,.00001],[6,6,6,450,5000,5000,.023]),
               x_scale='jac',loss='soft_l1',f_scale=.16,max_nfev=55).x
def laplacian(tri,k):
    e=np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    e=np.unique(np.sort(e,axis=1),axis=0)
    e=np.vstack([e,e[:,::-1]])
    A=coo_matrix((1/np.bincount(e[:,0])[e[:,0]],e.T),shape=(k,k)).tocsr()
    return eye(k,format='csr')-A
def fit():
    V,F=read_template()
    observations={}
    for n in TRAIN+TEST:
        path=ART/f'land{n}.npz'
        if path.is_file():observations[n]=np.load(path)['points'][:468,:2]
    # Separate the split before initialisation. Held-out cameras are fit after
    # shape is frozen, and never contribute pixels to the texture.
    active=[n for n in TRAIN if n in observations]
    if len(active)!=len(TRAIN) or set(TEST)-observations.keys():
        missing=[n for n in TRAIN+TEST if n not in observations]
        raise ValueError('Missing training or validation observations: '+str(missing))
    L=laplacian(F,len(V))
    from scipy.sparse import diags,kron,block_diag
    from scipy.spatial import cKDTree
    flip=np.array([-1.,1.,1.])
    mirror=cKDTree(V).query(V*flip)[1]
    P=eye(len(V),format='csr')[mirror]
    S=eye(len(V)*3)-kron(P,diags(flip))
    B=kron((L.T@L)*5.26+eye(len(V))*.26,eye(3))+.413*(S.T@S)
    W=V.copy()
    poses={}
    for i in range(11):
        blocks=np.zeros((len(V),3,3))
        rhs=np.zeros_like(V)
        for n in active:
            uv=observations[n]
            x=pose(W,uv,poses.get(n))
            poses[n]=x
            err=(project(x,W)-uv)/x[3]
            loss=np.linalg.norm(err,axis=1)
            ang=abs(mat(x)[2,0])
            weight=1./np.sqrt(1+(loss/.223)**2)
            weight*=.43 if ang>.91 else 1.
            A=mat(x)
            out=(uv-x[4:6])/[x[3],-x[3]]
            M=A[None,:2,:]+x[6]*out[:,:,None]*A[2]
            blocks+=np.einsum('kij,kil,k->kjl',M,M,weight)
            rhs+=np.einsum('kij,ki,k->kj',M,out,weight)
        H=block_diag(list(blocks),format='csr')
        delta=spsolve((H+B).tocsc(),rhs.ravel()-H@V.ravel()).reshape(-1,3)
        new=V+delta
        W=.36*W+.64*new
    for n,uv in observations.items():
        x=pose(W,uv,poses.get(n));poses[n]=x
        err=np.linalg.norm(project(x,W)-uv,axis=1)
        look=mat(x)[2]
        degrees=np.degrees([np.arctan2(-look[0],look[2]),np.arcsin(look[1])])
        print(('shape' if n in active else 'TEST '),n,'angle',np.round(degrees,1),'scale %.2f'%(x[3]),'ME %.2f P90 %.2f'%(err.mean(),np.percentile(err,90)))
    print('ranges',W.min(axis=0),W.max(axis=0))
    np.savez(ART/'fit.npz',vertices=W,faces=F,**{f'p{n}':v for n,v in poses.items()})
if __name__=='__main__':
    if '--collect' in sys.argv:collect()
    if '--capture-only' not in sys.argv:fit()

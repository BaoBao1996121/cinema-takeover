"""Evaluate one frozen head on held-out shots; exclude pose anchors from score.
No model updates or texture builds. Distances are pixel discrepancies, not
perceptual quality or proof of subject identity. The profile is a stress test:
its sole alignment uses two approximate anatomical centres and a fixed 90° yaw.
"""
from pathlib import Path
import os,json,sys
import numpy as np
from facial import ART,TRAIN,TEST,mat,pose,project,crop,read_template
from lookdev import text,tag,NUM,MINT,BRONZE,WHITE,PAPER,MUTED
from PIL import Image, ImageDraw
from portrait import Portrait,ROOT
from cast_profile import ACTOR,LOOK,evidence
from scipy.spatial.transform import Rotation
SNAP=np.load(ART/'fit.npz')
V=SNAP['vertices']
# Nose bridge, outer orbital, malar and glabella points for registering each shot.
PINS=np.array([4,5,6,8,9,51,281,33,263,133,362,168,195,197,101,330,116,345,50,280,127,356,123,352,205,425,117,346,151])
HOLD=np.setdiff1d(np.arange(468),PINS)
def evaluate(v,obs):
    x=pose(v[PINS],obs[PINS])
    gap=np.linalg.norm((project(x,v)-obs)[HOLD],axis=1)
    h=np.ptp(obs[:,1])
    return x,{'N':len(gap),'height_px':h,'mean_px':gap.mean(),'p90_px':np.percentile(gap,90),'mean_by_height':gap.mean()/h}
def camera(x,w):
    r,u,s=mat(x)
    return (s/x[6],-s,r,u,1000*x[3]/w/x[6]), (x[4:6]/w*2-1)*[1.,-1.]
def profile():
    # Hand registration remains isolated from the shape and appearance fit.
    ee=np.array([[455.,453.],[852.,617.]])
    vv=np.array([[3.24,2.906,4.102],[8.24,.215,-4.898]])
    R=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
    a=Rotation.from_matrix(R).as_rotvec()
    x=np.r_[a,1.,0.,0.,1./170.]
    p=project(x,vv)@[1,1j]
    q=ee@[1,1j]
    k=(q[1]-q[0])/(p[1]-p[0]);b=q[0]-k*p[0]
    r=Rotation.from_euler('z',-np.angle(k))*Rotation.from_matrix(R)
    x=np.r_[r.as_rotvec(),abs(k),b.real,b.imag,1./170.]
    assert np.max(abs(project(x,vv)-ee))<1.e-4
    return x
def present(out,poses,stats):
    # Native GL images and the corresponding original test crops, side by side.
    seq=[30017,30183,31686]
    w=656;gap=6
    s=Portrait(w,w)
    canvas=Image.new('RGB',(w*3+2*gap,1650),PAPER)
    d=ImageDraw.Draw(canvas)
    tag(d,canvas.width,'入画    /    换一个镜头验收','原片在上，独立三维模型在下    ·    这三帧均未参与建模或贴图')
    for col,n in enumerate(seq):
        rgb=crop(n)[:,:,::-1].copy()
        x=(w+gap)*col
        canvas.paste(Image.fromarray(rgb).resize((w,w),Image.Resampling.LANCZOS),(x,108))
        pos=poses[n] if n!=31686 else profile()
        cam,s.offset=camera(pos,len(rgb))
        view=s.render(cam,ss=12)
        canvas.paste(Image.fromarray(view),(x,811))
        info=['正面转头','斜侧面','近正侧面'][col]
        text(d,x+26,787,f'{info}     /     #{n}',21,NUM)
        text(d,x+25,1507,['根据 29 个定位点对齐机位','根据 29 个定位点对齐机位','用眼、耳中心对齐，按 90° 侧面检验'][col],21,MINT)
    text(d,30,1570,'模型保持同一个静态表情。上排的眼神、张嘴幅度和光照随镜头变化，未用于驱动下排。',22,WHITE,'m')
    text(d,30,1610,'侧面检验没有调整模型去贴合轮廓。机位误差和表情差异也会反映在鼻尖、嘴唇和下巴的位置上。',20,MUTED,'m')
    canvas.save(out/'03-留出镜头对照.jpg',quality=96,subsampling=0)
    # Only the surface of the face counts towards the silhouette.
    s=Portrait(1376,1376)
    cam,s.offset=camera(profile(),1376)
    s.render(cam,ss=1,diagnostic=True,display=True)
    import gpu as g
    buf=np.empty((1376,1376,4),'f')
    s.geo.use()
    g.ReadPixels(0,0,1376,1376,g.RGBA,g.FLOAT,g.pointer(buf))
    alpha=np.abs(buf[::-1,:,3])
    marks=[('forehead',427,354),('bridge',430,419),('ridge',413,468),('tip',322,614),('upper_lip',363,735),('lower_lip',385,838),('chin',404,929)]
    compare=[]
    for k,x,y in marks:
        model=int(np.flatnonzero(alpha[y]>0)[0])
        compare.append({'region':k,'ref_x':x,'ref_y':y,'model_x_at_y':model,'diff_px':model-x})
    print('Profile (manual readouts)',compare)
    stats['profile_stress']={'frame':31686,'alignment':'Two hand pins (eye and ear), yaw 90, pitch 0, approximate distance 170 cm. Not a metric 3D reconstruction error.','anchors':[[455,453],[852,617]],'sample':compare}
def main(out):
    out.mkdir(exist_ok=True,parents=True)
    assert not(set(TRAIN)&set(TEST))
    if ACTOR=='crew01':assert 31686 not in TRAIN+TEST
    stats={'units':'source crop pixels','measures':'Reprojection of 439 landmarks excluded from per-frame camera fit. Automatic landmarks are not ground truth. No similarity score.','shape_frames':TRAIN,'image_frames':LOOK['views'],'test_frames':TEST,'pins':PINS.tolist(),'cases':[]}
    poses={};canon,_=read_template()
    for n in TEST:
        obs=np.load(ART/f'land{n}.npz')['points'][:468,:2]
        x,measured=evaluate(V,obs)
        poses[n]=x
        y,base=evaluate(canon,obs)
        stats['cases'].append({'frame':n,'template':base,'subject':measured})
        print(n,'shape','%.3f'%measured['mean_px'],'base','%.3f'%base['mean_px'])
    for version in ('template','subject'):
        stats[version]={k:float(np.mean([r[version][k] for r in stats['cases']])) for k in ('mean_px','p90_px','mean_by_height')}
        print(version,stats[version])
    if ACTOR=='crew01' and '--numbers' not in sys.argv:present(out,poses,stats)
    evidence('landmarks').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main(ART if '--numbers' in sys.argv else Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'人物验证')

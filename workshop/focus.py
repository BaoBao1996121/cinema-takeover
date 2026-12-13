"""Pick a real mesh in the last rendered G-buffer, including animated geometry."""
import math
import numpy as np
import gpu as g
from world import V,unit,smooth,altitude
def point(stage,x,y):
    if not (0.<=x<1600 and 0.<=y<900):return
    i=int(x*stage.w/1600);j=stage.h-1-int(y*stage.h/900)
    pix=np.zeros(4,np.float32)
    layer=getattr(getattr(stage,'film_mode',None),'current',None)
    if layer is not None and layer.weight>.49:
        layer.image.use()
        g.ReadPixels(i,j,1,1,g.RGBA,g.FLOAT,g.pointer(pix))
    if pix[3]<=.01:
        stage.geo.use()
        g.ReadPixels(i,j,1,1,g.RGBA,g.FLOAT,g.pointer(pix))
    dist=float(pix[3])
    if not .1<dist<12000.:return
    eye,d,r,q,f=stage.free
    dx=(2*i+1-stage.w)*500/(stage.w*f);dy=(2*j+1-stage.h)*500/(stage.w*f)
    return eye+unit(d+dx*r+dy*q)*dist
def aim(c,stage,x,y,keep=False):
    if c.gallery or c.compare or c.movie or c.help:return
    p=point(stage,x,y)
    if p is None:
        c.notice('请点选实体表面，例如舱门、飞行器或乘员');return
    c.book=(c.t,c.cam,c.base,c.fov,c.mode)
    c.paused=True;c.manual()
    e,d,r,q,f=c.cam
    gap=np.linalg.norm(p-e)
    residual=min(gap,max(.54,min(42.,gap**.79*.35)))
    new=e if keep else p+unit(e-p)*residual
    c.focus=p
    c.glide=(0.,e,new,d,r,f)
    c.notice('已冻结    ·    右拖环绕选中位置    /    退格键返回')
def advance(c,dt):
    t,old,new,forward,right,f=c.glide
    t=min(1.,t+dt/.66)
    k=smooth(t)
    eye=old+(new-old)*k
    d=unit(forward*(1.-k)+unit(c.focus-old)*k)
    q=unit(np.cross(right,d));r=unit(np.cross(d,q))
    c.cam=eye,d,r,q,f
    if c.ground is not None:c.ground=eye[2]+1000.*altitude(c.t)
    c.yaw=math.atan2(d[0],d[1]);c.pitch=math.asin(np.clip(d[2],-1.,1.))
    c.roll=math.atan2(r[2],q[2])
    c.glide=(t,old,new,forward,right,f) if t<1 else None
    c.serial+=1
def back(c):
    if not c.book:return
    t,pose,base,zoom,mode=c.book
    c.book=None;c.paused=True;c.setmode(base)
    c.seek(t);c.cam=pose;c.fov=zoom
    if mode==18 or not mode or mode!=base or any(not np.allclose(x,y) for x,y in zip(pose,__import__('world').camera_view(t,mode))):
        c.manual()
    c.notice('已回到点选前的时刻与机位')

def lens(c,stage,x=800,y=450,toggle=False):
    if c.gallery or c.compare or c.movie or c.help:return
    if toggle and c.lens_distance is not None:
        c.lens_distance=None;c.notice('景深已关闭')
        return
    p=point(stage,x,y)
    if p is None:
        c.notice('请选择近景物体表面对焦')
        return
    e,d,*_=stage.free
    c.glide=None;c.grab=0;c.paused=True;c.lens_distance=max(.09,float(np.dot(d,p-e)))
    c.serial+=1

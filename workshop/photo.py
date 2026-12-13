"""4K off-screen exposure from the live pose. Reuses the scene geometry and texture atlas."""
from pathlib import Path
import copy,time
from PIL import Image
import gpu as gl
def capture(stage,t,samples=12):
    w,h=3840,2160
    if not hasattr(stage,'photo_buffers'):
        stage.photo_buffers=dict(geo=gl.Target(w,h,True,True),hdr=gl.Target(w,h),frame=gl.Target(w,h),
              mips=[[gl.Target(w//k,h//k) for m in range(2)] for k in (2,4,8,16)],
              smear=[gl.Target(w//8,h//8) for i in range(2)],out=gl.Target(w,h,fmt=32856))
    temp=copy.copy(stage)
    temp.__dict__.update(stage.photo_buffers)
    temp.refine_index=None
    temp.w=w;temp.h=h;temp.shutter=0.;temp.quality=2.;temp.display=False
    img=Image.fromarray(temp.render(t,samples))
    stage.last=None
    return img
if __name__=='__main__':
    import sys
    from scene import Stage
    from world import camera_view
    t=float(sys.argv[1]) if len(sys.argv)>1 else 1678.25
    mode=int(sys.argv[2]) if len(sys.argv)>2 else 3
    destination=Path(sys.argv[3]) if len(sys.argv)>3 else Path('Witness-4K.png')
    s=Stage(1280,720);s.free=camera_view(t,mode);s.shutter=0.
    before=s.render(t,2)
    begin=time.perf_counter()
    img=capture(s,t)
    print('native 4K capture',img.size,'time',round(time.perf_counter()-begin,2))
    assert img.size==(3840,2160) and img.getextrema()[1][1]>155
    img.save(destination,compress_level=4)
    after=s.render(t,2)
    assert abs(after.astype('i')-before).max()<=1
    print('normal resolution restored')

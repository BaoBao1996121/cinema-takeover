"""Render a self-contained 24 fps real-time reconstruction reel and verify decoding.
Usage: python screening.py OUTPUT_STEM WIDTH SAMPLES [full]
"""
import sys,subprocess as sp,math,wave
from pathlib import Path

import numpy as np
import world as W, cut,scene,spatial_audio as a
import imageio_ffmpeg as ff
exe=ff.get_ffmpeg_exe()
dst=Path(sys.argv[1]).resolve()
w=int(sys.argv[2]);h=w*9//16;ss=int(sys.argv[3])
plan=[(48,1168.4,7),(72,1676.91,10),(54,1678.25,-1),(36,1678.26,4),(74,48204/24,10),(156,2032.99,-2)]
from premiere import PLAN,sample
if len(sys.argv)>4:plan=PLAN
dur=sum(n for n,_,_ in plan)/24.
wavepath=dst.with_suffix('.wav')
with wave.open(str(wavepath),'wb') as snd:
 snd.setparams((2,2,a.SR,0,'NONE',''))
 for n,t,m in plan:
  raw=[]
  for i in range(math.ceil(n*a.SR/24/a.N)):
   dt=i*a.N/a.SR
   u,c=sample(dt,t,n,m)
   raw.append(a.render(u if m!=-1 else u+dt,c[0],c[2]))
  b=np.concatenate(raw,axis=0)[:round(n*a.SR/24)].astype(float)
  b[:1200]*=np.linspace(0,1,1200)[:,None];b[-1800:]*=np.linspace(1,0,1800)[:,None]
  snd.writeframes((np.tanh(b*.000112)*27000).astype('<i2').tobytes())
class PrintStage(scene.Stage):
    """Integrate the moving lens over a frozen world using a separate camera clock."""
    frozen_lens=None
    def sample(self,t,jit):
        if self.frozen_lens is None:
            return super().sample(t,jit)
        pose=self.free
        try:
            self.free=self.frozen_lens(jit[0])
            return super().sample(t,jit)
        finally:
            self.free=pose

stage=PrintStage(w,h);stage.quality=1.23
cmd=[exe,'-y','-loglevel','error','-f','rawvideo','-s',f'{w}x{h}','-r','24','-pix_fmt','rgb24','-i','-','-i',str(wavepath),'-vf',f"scale=out_color_matrix=bt709,format=yuv420p,fade=t=in:d=0.18,fade=t=out:st={dur-.34}:d=.33".replace('=.33','=0.33'),'-c:v','libx264','-crf','17','-profile:v','main','-pix_fmt','yuv420p','-preset','veryfast','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart','-c:a','aac','-b:a','160k',str(dst.with_suffix('.mp4'))]
proc=sp.Popen(cmd,stdin=sp.PIPE)
for n,t,m in plan:
 stage.trajectory=lambda sec:sample(sec-t,t,n,m)[1]
 for i in range(n):
  v,stage.free=sample(i/24,t,n,m);stage.shutter=0. if m==-1 else (1.08 if ss>=4 else .81)
  # Shorter shutter and more exposure samples on the fast foreground fly-past.
  wing=2009.07<v<2009.59
  if wing:stage.shutter=.55
  chip=40290.<v*24.<40296.
  if chip:stage.shutter=.30
  # The orbit freezes scene time. Temporal sampling would reset its camera to the
  # start of the arc until the view-direction guard suddenly rejected the pose.
  rapid=m!=-1 and 40262.8<v*24.<40281.4
  if rapid:stage.shutter=.64
  # Even a fractional overshoot at a cut changes the camera origin by metres.
  # Never sample either side of an edit inside the same exposure.
  if m==10 and cut.index(v-.46/24)!=cut.index(v+.46/24):stage.shutter=0.
  stage.frozen_lens=None
  if m==-1:
   stage.trajectory=None
   stage.frozen_lens=lambda u:sample(max(0.,i+.47*u)/24.,t,n,m)[1]
   assert stage.shutter==0.
  x=stage.render(v,max(14,ss) if chip or rapid else max(12,ss) if m==-1 else max(9,ss) if wing else ss)
  proc.stdin.write(x.tobytes())
 print(n,t,'ok',flush=True)
proc.stdin.close();assert proc.wait()==0
file=dst.with_suffix('.mp4')
sp.run([exe,'-v','error','-xerror','-i',str(file),'-f','null','-'],check=True)
sp.run([exe,'-v','error','-y','-i',str(file),'-vf',f'fps={20/dur},scale=320:180,tile=4x5','-frames:v','1','-q:v','2',str(dst.with_suffix('.jpg'))],check=True)
print('file',file.stat().st_size,dur)

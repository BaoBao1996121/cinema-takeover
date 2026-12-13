"""Finish the 48fps trailer from two cameras on the 24fps stage."""
from motion import *
import os,sys,json,time,subprocess as sp
import imageio_ffmpeg
take=base/'trailer'/'negative'
reverse=base/'trailer'/'reverse'
show=json.loads((take/'frames.json').read_bytes())
back=json.loads((reverse/'frames.json').read_bytes())
def original(i):
 if 4*FPS<i<5.9*FPS:i=4*FPS
 if (i<4*FPS or 19*FPS<=i<=19.92*FPS or 26.5*FPS<=i<28*FPS or i>=33*FPS):i-=i%2
 return 't%05d'%i
@lru_cache(4)
def primary(key,alt=False):
 path=(reverse if alt else take)/(key+'.jpg')
 frame=cv2.imread(str(path),cv2.IMREAD_COLOR)
 if frame is None:raise IOError(path)
 if frame.shape[1]!=W:frame=cv2.resize(frame,(W,H),interpolation=cv2.INTER_AREA)
 return frame
@lru_cache(6)
def tonal(indoor=False):
 x=np.arange(256,dtype='f4')/255
 # Preserve the underlying directional lighting and all source detail.
 gamma=.894 if indoor else .98
 y=np.power(x,gamma)
 y+=.15*(y-.5)*(1.-(2*y-1)**2)
 y=y*.996+.006
 r=y+.014*y*y-.006*(1-y)**2
 g=y+.0017*(1.-(2*y-1)**2)
 b=y+.012*(1.-y)**2-.01*y*y
 return (np.stack([b,g,r],1).clip(0,1)*255+.5).astype('u1').reshape(256,1,3)
def grade(frame,inside):return cv2.LUT(frame,tonal(inside))
def black(frame,border):
 if border>0:
  frame[:border]=0;frame[-border:]=0
 return frame
def shadow(f,amount,top=False):
 if amount<.005:return
 h=232;target=f[:h] if top else f[-h:]
 ramp=np.linspace(.0,1,h,dtype='f4')**1.53
 if top:ramp=ramp[::-1]
 target[:]=target*(1.-ramp*amount)[:,None,None]
def picture(i):
 t=i/FPS
 if t>=36:return endcard(t)
 key=original(i)
 info=show[key]
 gate=info['gate'];n=info['frame']
 f=grade(primary(key),16<=t<28)
 # No cuts between the frozen movie pose and the actual orbit.
 height=round((1-gate)*194)
 if i<6:f=cv2.convertScaleAbs(f,alpha=.68+.32*rise(i/5))
 black(f,height)
 return f
def finish(f,i):
 t=i/FPS
 if t>=36:return f
 key=original(i)
 info=show[key];n=info['frame'];gate=info['gate']
 under(f,t,'只是复刻了一个电影镜头？',.51,4.,974,57,550)
 if 4<=t<10.92:
  start=win(t,3.97,10.97,.118,.381)
  clock(f,n,67,78+191*(1-gate),start,'自由漫游' if t>=5.77 else '电影机位',t<10)
 keyframe(f,t,'Space','暂停',3.975,4.,5.295)
 keyframe(f,t,'Tab','接管镜头',5.269,5.771,7.855)
 keyframe(f,t,'Space','继续播放',9.27,9.965,10.978)
 keyframe(f,t,'W','飞近电梯',10.91,11.14,12.828,68,977,True)
 keyframe(f,t,'G','脱离跟随',13.588,13.965,15.748,68,976,True)
 under(f,t,'离开电影机位，剧情会停吗？',16,19.18,972,54,547)
 keyframe(f,t,'Tab','舱内漫游',19.32,19.94,21.605,68,968,True)
 if 20.26<=t<26.89:
  enter=rise((t-20.26)/.36)
  expand=smooth(26.466,26.877,t)
  if t>=26.50 and expand<1:
   alt='t%05d'%i
   assert back[alt]['frame']==n
   movie=f[194:886].copy()
   f=grade(primary(alt,True),True)
  else:
   inset='s%04d'%(i//2)
   assert show[inset]['frame']==n
   movie=grade(primary(inset),True)
  if expand>0:
   black(f,round(194*expand))
  fade=enter*(1-smooth(26.39,26.59,t))
  clock(f,n,67,78,fade,'自由漫游',False)
  pip(f,movie,t,n,enter,expand)
 if 21.71<=t<25.66:
  u=win(t,21.81,25.53,.38,.47)
  shadow(f,.54*u)
  # Left-align this line clear of both faces and the reference lens.
  over(f,words('你在漫游，故事还在继续。',48,560,1.7),56,935+(1-u)*9,u,0)
 keyframe(f,t,'Tab','回到电影',25.84,26.48,27.982,68,979,True)
 keyframe(f,t,'Shift+W','加速漫游',28.,28.23,29.983,68,974,True)
 return f
def frame(i):return finish(picture(i),i)
def stills(ts):
 for t in ts:
  i=round(float(t)*FPS)
  f=frame(i)
  cv2.imwrite(str(base/('D%04d.jpg'%i)),f,[int(cv2.IMWRITE_JPEG_QUALITY),95])
def contact(ts,w=476,cols=3,name='draft'):
 h=round(w*.5625)
 out=np.zeros(((len(ts)+cols-1)//cols*h,cols*w,3),'u1')
 for j,t in enumerate(ts):
  i=round(float(t)*FPS)
  pic=frame(i)
  x=(j%cols)*w;y=(j//cols)*h
  out[y:y+h,x:x+w]=cv2.resize(pic,(w,h),interpolation=cv2.INTER_AREA)
  cv2.putText(out,'%05.2f'%float(t),(x+5,y+13),cv2.FONT_HERSHEY_SIMPLEX,.36,(99,226,245),1,cv2.LINE_AA)
 cv2.imwrite(str(base/(name+'.jpg')),out,[int(cv2.IMWRITE_JPEG_QUALITY),93])
def encode(dest,w,h,render,count=1920,crf=16.0,preset='medium',title='入画 · 下一镜，交给你',sound=None,cuts=None,artist='入画'):
 rate=48
 work=dest.with_suffix('.partial.mp4')
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-hide_banner','-nostdin','-y',
      '-f','rawvideo','-s:v',f'{w}x{h}','-pix_fmt','bgr24','-r',str(rate),'-i','pipe:',
      '-i',str(sound or base/'master.wav'),'-map','0:v:0','-map','1:a:0','-map_metadata','-1',
      '-filter_threads','3','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
      '-c:v','libx264','-threads','8','-preset',preset,'-crf',str(crf),'-profile:v','high','-level:v','4.2',
      '-maxrate','40M','-bufsize','65M','-g','96','-bf','3',
      '-force_key_frames',cuts or '0,2,4,6,10,14,16,19,20,24,26.875,28,30,33,34,36',
      '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
      '-c:a','aac','-b:a','256k','-ar','48000','-ac','2',
      '-metadata','title='+title,'-metadata','artist='+artist,'-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-movflags','+faststart+write_colr',str(work)]
 started=time.time()
 task=sp.Popen(cmd,stdin=sp.PIPE,creationflags=0x08000000 if os.name=='nt' else 0)
 try:
  for i in range(count):
   f=render(i)
   if f.shape!=(h,w,3) or f.dtype!=np.uint8:raise ValueError((i,f.shape,f.dtype))
   task.stdin.write(np.ascontiguousarray(f).data)
   if i%144==0:print('TC %02d/%02d • %.1fs'%(i//48,count//48,time.time()-started),flush=True)
 finally:task.stdin.close()
 if task.wait():raise RuntimeError('encode failed')
 work.replace(dest)
 print(dest,dest.stat().st_size,'%.1f s'%(time.time()-started))
if __name__=='__main__':
 a=sys.argv[1:]
 if a and a[0]=='encode':encode(base/'launch.mp4',W,H,frame)
 elif a and a[0]=='still':stills(a[1:])
 else:contact(a or [.22,1.38,3.69,4.5,5.59,6.34,7.72,8.636,10.52,11.42,14.77,17.331,19.85,20.71,21.391,23.51,25.22,26.23,26.65,27.596,28.65,31.46,33.76,38])

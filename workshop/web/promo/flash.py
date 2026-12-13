"""A 15-second vertical edit from the WebGL negatives and original multitrack mix."""
from portrait import *
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d,uniform_filter1d
import re

def measure_loud(path):
 result=sp.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-nostdin','-i',str(path),'-af',
                'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],check=True,capture_output=True)
 m=json.loads(re.search(r'\{\s*"input_i".+?\}',result.stderr.decode('utf8',errors='ignore'),re.S)[0])
 return float(m['input_i']),float(m['input_tp'])

def remix():
 rate,track=wavfile.read(base/'master.wav')
 assert rate==48000 and len(track)==rate*40
 track=track.astype('float64')/32768.
 # Intervals are in beats, 120 bpm. At each join the incoming transient
 # is left intact and the old tail tapers over the preceding 16–60 ms.
 edl=[(0,2.5,.010,0),(2.,5.5,.037,0),(2.5,6.,0,0),
      (5.25,9.75,.065,0),(7.161,18.661,.060,0),
      (10.50,33.,.048,-2.3),(11.5,30.,.037,-.55),(13.5,36.,.017,0)]
 y=np.zeros((rate*15,2))
 for j,(dst,src,fade,db) in enumerate(edl):
  end=edl[j+1][0] if j+1<len(edl) else 15
  offset=int(dst*rate);start=int(src*rate);count=int(round((end-dst)*rate));n=round(fade*rate)
  vol=10**(db/20)
  if n>0 and offset:
   a=np.linspace(0,1,n)[:,None]
   v=a*a*(3-2*a)
   part=y[offset-n:offset]
   part[:]=part*(1-v)+track[start-n:start]*v*vol
  y[offset:offset+count]=track[start:start+count]*vol
 y[:1152]*=np.linspace(0,1,1152)[:,None]
 y[-24000:]*=np.cos(np.linspace(0,np.pi/2,24000))[:,None]**2
 dest=base/'flash.wav'
 mul=1.
 for j in range(4):
  audio=y*mul
  peak=maximum_filter1d(np.abs(audio).max(1),size=979)
  env=np.minimum(1.,10**(-1.87/20)/np.maximum(1e-8,peak))
  audio*=uniform_filter1d(env,size=729)[:,None]
  wavfile.write(dest,rate,np.rint(np.clip(audio,-1,1)*32767).astype('i2'))
  loud,pk=measure_loud(dest)
  print('15s mix',loud,'LUFS',pk,'dBTP',flush=True)
  if abs(loud+14)<=.12:break
  mul*=10**((-14.-loud)/20.)
 return dest

def flash(i):
 t=i/48.
 if t<7.5:
  # Continuous orbit, moving more quickly on the straight leg than at entry.
  if t<1.5:u=2.5+t
  elif t<2.5:u=4.
  elif t<5.5:
   a=(t-2.5)/3
   u=6.+4*a-.113*math.sin(math.tau*a)
  else:u=10+t-5.5
  src=original(round(u*48));meta=log[src];gate=meta['gate']
  f=grade(tallshot(src),False)
  black(f,round((1-gate)*375))
  if i<5:f=cv2.convertScaleAbs(f,alpha=.73+.27*rise(i/4))
  subtitle(f,t,-.17,1.53,'只是电影复刻？',73,250)
  if 1.4375<=t<6.7:
   a=win(t,1.43,6.7,.12,.27)
   clock(f,meta['frame'],round(353-287*gate),233,a,'自由漫游' if t>=2.27 else '电影机位',t<5.5)
  keys(f,t,'Space','暂停',1.26,1.5,2.035,1570)
  keys(f,t,'Tab','接管镜头',1.964,2.275,3.88,1570)
  keys(f,t,'Space','继续播放',4.89,5.5,6.256,1543)
  keys(f,t,'W','飞近电梯',6.16,6.36,7.51,1543)
 elif t<11.5:
  k=i+552;u=k/48
  src=original(k);meta=log[src];n=meta['frame']
  f=grade(tallshot(src),True)
  black(f,round((1-meta['gate'])*354))
  if u<20.4:
   keys(f,t,'Tab','舱内漫游',7.42,7.999,8.78,1556)
  if u>=20.25:
   v=rise((u-20.25)/.31)
   clock(f,n,65,210,v,'自由漫游',False)
   inset2(f,k,u,n)
   alpha=win(t,9.04,11.53,.28,.22)
   if alpha>.001:
    zone=f[210:482]
    layer=np.sin(np.linspace(0,np.pi,len(zone)))**2
    zone[:]=zone*(1-.617*layer[:,None,None]*alpha)
    over(f,words('你在走，故事也在继续。',55,599,1.89),540,347,alpha)
 elif t<13.5:
  k=i+888
  f=grade(tallshot(original(k)),False)
  keys(f,t,'Shift+W','加速漫游',11.425,11.62,13.247,1543)
  if t>13.36:f=cv2.convertScaleAbs(f,alpha=1-.85*smooth(13.361,13.5,t))
 else:
  u=t-13.5
  f=towerSky().copy()
  over(f,scale(logotype(),1.045-.083*rise(u/.729)),540,727,rise((u+.037)/.237))
  over(f,words('下一镜，交给你。',59,556,4.5),552,949+15*(1-rise(u/.4)),rise((u-.067)/.27))
  over(f,words('打开网页   /   按 Tab 接管镜头',35,468,1.2,'sans',ACCENT),540,1217,rise((u-.164)/.31))
  f=cv2.convertScaleAbs(f,alpha=1-smooth(1.273,1.489,u))
 return f

def proof():
 frames=[.5,1.7,2.16,2.68,3.24,4.18,5.17,6.226,6.88,7.87,8.61,9.3,10.11,10.81,11.25,11.8,12.86,14.21]
 imgs=[cv2.resize(flash(round(t*48)),(202,359),interpolation=cv2.INTER_AREA) for t in frames]
 board=np.vstack([np.hstack(imgs[i:i+6]) for i in range(0,18,6)])
 (base/'flash-board.jpg').write_bytes(cv2.imencode('.jpg',board,[int(cv2.IMWRITE_JPEG_QUALITY),94])[1].tobytes())

if __name__=='__main__':
 proof()
 track=remix()
 if 'encode' in sys.argv:
  encode(base/'flash.mp4',1080,1920,flash,720,17.25,title='入画 · 这一秒，接管镜头',sound=track,
         cuts='0,1.5,2.5,5.5,7.5,8.75,11.5,13.5')

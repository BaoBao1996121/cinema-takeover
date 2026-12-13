"""Decode, audit and listen-check a finished delivery."""
from pathlib import Path
import cv2,sys,json,os,subprocess as sp,time,re
import numpy as np
import imageio_ffmpeg as ff
from scipy.io import wavfile
from scipy import signal
cv2.setNumThreads(2)
base=Path(__file__).resolve().parent
name=Path(sys.argv[1]) if len(sys.argv)>1 else base/'launch.mp4'
def verify(name):
 f=ff.get_ffmpeg_exe()
 show=sp.run([f,'-hide_banner','-nostdin','-i',str(name),'-vn','-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,check=True)
 logs=show.stderr.decode('utf8',errors='ignore')
 data=json.loads(re.search(r'\{\s*"input_i".+?\}',logs,re.S).group(0))
 print('\n'.join(x for x in logs.splitlines() if 'Stream #' in x or 'Duration:' in x))
 decoded=sp.check_output([f,'-nostdin','-v','error','-i',str(name),'-vn','-ar','48000','-ac','2','-f','f32le','-'])
 sound=np.frombuffer(decoded,'f4').reshape(-1,2)
 rate,src=wavfile.read(base/('flash.wav' if '15秒' in name.stem or name.stem=='flash' else 'master.wav'))
 length=len(src)//rate
 assert length in (15,40)
 delays=[]
 for start in ((0,6,19,27,36) if length==40 else (0,3,6,9,13)):
  a=src[start*rate:(start+2)*rate].mean(1)
  b=sound[start*rate:(start+2)*rate].mean(1)
  cc=signal.correlate(b,a,mode='full',method='fft')
  delays.append(int(np.argmax(cc)-len(a)+1))
 print('AAC offset',delays)
 assert max(map(abs,delays))<4
 raw=name.read_bytes()
 front=0<raw.find(b'moov')<raw.find(b'mdat')
 assert front
 del raw
 movie=cv2.VideoCapture(str(name))
 fps=movie.get(cv2.CAP_PROP_FPS)
 total=int(movie.get(cv2.CAP_PROP_FRAME_COUNT))
 assert total==length*48 and fps==48
 vals=[];drops=[];first=None;last=None;dif=[]
 width,height=round(movie.get(3)),round(movie.get(4))
 cuttimes=[0,1,2.4,4.4,6.32,7.3,8.91,10.1,11.68,14.786,17.1,20.21,21.4,23.2,25.56,26.66,27.25,28.31,31.7,32.55,33.49,35,36.8,39.2]
 if length==15:cuttimes=[.35,1.1,1.73,2.27,2.63,3.28,3.97,4.81,5.28,5.62,6.3,7.1,7.62,8.24,8.83,9.12,9.77,10.24,11.2,11.64,12.3,13,13.87,14.55]
 ids=[int(round(t*48)) for t in cuttimes];rows=[]
 for i in range(total):
  ok,frame=movie.read()
  if not ok:raise RuntimeError(i)
  if i in ids:rows.append(cv2.resize(frame,(360,202) if width>height else (205,364),interpolation=cv2.INTER_AREA))
  area=cv2.resize(frame,(104,60),interpolation=cv2.INTER_AREA)
  if last is not None:
   d=np.mean(cv2.absdiff(area,last))
   dif.append(round(float(d),4))
  last=area
  m=round(float(np.mean(area)),2)
  if m<3.0:drops.append(i)
  vals.append(m)
 assert not movie.read()[0]
 movie.release()
 assert all(i>48*(length-.55) for i in drops),drops
 print('Frames',len(vals),'darkest',min(vals[:1728]),'black',drops,'cuts',[(round((i+1)/48,3),dif[i]) for i in np.argsort(dif)[::-1][:12]])
 q={k:float(v) for k,v in data.items() if k.startswith('input')}
 print(q)
 assert q['input_tp']<=-1. and -15.5<q['input_i']<-12.5
 result=dict(bytes=name.stat().st_size,dimensions=[width,height],rate=fps,frames=len(vals),duration=len(vals)/fps,fastStart=front,blackFrames=drops,audio=q,sampleDelay=delays)
 (base/(name.stem+'_qc.json')).write_text(json.dumps(result,indent=1,ensure_ascii=False),'utf8')
 cols=4 if width>height else 6
 board=np.vstack([np.hstack(rows[i:i+cols]) for i in range(0,len(rows),cols)])
 (base/(name.stem+'_qc.jpg')).write_bytes(cv2.imencode('.jpg',board,[int(cv2.IMWRITE_JPEG_QUALITY),92])[1].tobytes())
if __name__=='__main__':verify(name)

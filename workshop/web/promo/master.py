"""Mix 48 kHz stereo trailer stems to a measured streaming master."""
from instruments import *
import subprocess as sp, json, re, imageio_ffmpeg as ff
path=root
t=tm(40)
def read(name):
 rate,x=wavfile.read(path/(name+'.wav'))
 assert rate==sr
 return x.astype('f4')/(32768 if x.dtype==np.int16 else 1)
def db(x):return 20*np.log10(max(1e-7,x))
def rms(x):return np.sqrt(np.mean(x*x))
def look(x,ms=8,rel=.08):
 # Stereo-linked, smooth anticipation and exponential release on peaks.
 count=int(sr*ms*.001)
 p=np.max(np.abs(x),axis=1)
 frame=48
 a=p.reshape(-1,frame).max(1)
 m=ndimage.maximum_filter1d(a,size=int(ms)*2+1)
 c=np.exp(-.001/rel)
 for i in range(1,len(m)):m[i]=max(m[i],m[i-1]*c)
 s=np.interp(np.arange(len(x))/frame,np.arange(len(m)),ndimage.gaussian_filter1d(m,float(ms)*.26))
 return s
def measurement(x,final=False):
 report=sp.run([ff.get_ffmpeg_exe(),'-nostdin','-v','info','-f','f32le','-ar','48000','-ac','2','-i','pipe:',
    '-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],
    input=x.astype('<f4').tobytes(),capture_output=True,check=True)
 info=json.loads(re.search(r'\{\s*"input_i".+?\}',report.stderr.decode(errors='ignore'),re.S).group(0))
 info={k:float(v) for k,v in info.items() if k.startswith('input_')}
 print(info,flush=True);return info
def voice(name,a,fin,fade,gain):
 y=read(name);duration=fin-a
 y=y[:round(duration*sr)];tt=np.arange(len(y))/sr
 y=filt(y,198 if name=='control' else 146,11350,3)
 y+=filt(y,890,3830)*.46
 if name=='control':y+=filt(y,3730,7110)*.35
 print(name,db(rms(y)),db(abs(y).max()))
 avg=np.sqrt(ndimage.uniform_filter1d(np.mean(y*y,axis=1),size=round(sr*.11)).clip(.0000003))
 y=y*amp(np.clip(-.53*(20*np.log10(avg)+32),-10,5))[:,None]*ramp(tt,.117,fade)[:,None]
 add('vox',a,y,gain)
def mix(full):
 master=np.zeros_like(bus['hall'])
 for name,gain in dict(brass=-.92,drums=1.4,pulse=-.25,string=-.48,fx=2.9,room=-4.8,hall=-4.7,keys=1.3,strength=-1.8).items():
  x=read(name);print(name,'level',round(db(rms(x)),2),'peak',round(db(np.max(abs(x))),2))
  door=.17 if name=='hall' else .056 if name=='room' else .028
  if name not in ('fx',):
   env=seg(t,0,1,3.972,1,4.001+door,.037,5.9,.028,5.975,1,15.936,1,16.03+door,.29,16.28,.87,16.89,.85,17.79,.57,18.71,.53,19.969,.53,20.34,.77,21.36,.52,23.91,.59,24.83,.86,25.71,1,26.426,.933,26.52+door,.08,27.784,.12,27.981,.61,29.767,.507,29.96,.97,33,1,35.71,.95,35.918,.014,35.993,.007,36.003,1,40,.8)
   if name=='drums':
    env=np.maximum(env,seg(t,0,0,4.01,0,4.1,.56,5.74,.38,5.94,0))
  else:
   env=seg(t,0,.94,3.985,1,4.002,1,5.9,1.12,6.24,1,13.44,1,14.92,.91,15.98,.93,16.034,.17,16.44,.9,25,1,26.49,1,26.74,.27,27.81,.71,30,.97,35.721,1,35.927,.022,35.99,.022,36.012,.91)
  if name in ['room','hall','string','brass','pulse','keys','drums']:
   env*=seg(t,0,1,5.997,1,6.21,.818,6.58,1,9.932,1,10,.73,10.34,1,13.925,1,14,.75,14.34,1,28.95,1,29.8,.89,30,.72,30.32,1,32.98,1,33.58,.4,33.844,.035,33.964,.023,34.,.98,35.5,1,36.,1)
  elif name=='strength':
   env*=seg(t,0,1,33.34,1,33.67,.065,33.948,.033,34,.96,40,1)
  master+=x*env[:,None]*amp(gain)
 if full:
  voice('control',17.5,25.048,.193,23.42)
  voice('dispatch',25.971,29.995,.076,15.82)
  master+=bus['vox']
 master=filt(master,24,18650,2)
 master+=filt(master,2800,10400)*.16
 mid=master.mean(1)
 side=filt((master[:,0]-master[:,1])*.5,89,0,2)
 master=np.stack([mid+side,mid-side],1)
 # Soft 1.6:1 buss compression, linked channels and gentle peak shave.
 level=np.sqrt(ndimage.uniform_filter1d((master**2).mean(1),size=11688).clip(1e-9))
 gain=-.27*(np.maximum(20*np.log10(level)+6,0))
 gain=ndimage.uniform_filter1d(gain,4315)
 master*=amp(gain)[:,None]
 master*=ramp(t,.018,1.12)[:,None]
 print('PRE',round(db(rms(master)),3),db(abs(master).max()),flush=True)
 factor=amp(-14.34-db(rms(master)))
 for i in range(3):
  track=factor*master
  v=look(track,6,.061)
  lim=amp(-1.39)
  reduction=1./np.maximum(1.,v/lim)
  y=track*reduction[:,None]
  y=np.tanh(y*.73)*1.296
  info=measurement(y)
  print('limiter max %.2f mean %.2f, gain %.2f'%(db(reduction.min()),db(reduction.mean()),db(factor)),flush=True)
  delta=-14.-info['input_i']
  if abs(delta)<.1:break
  factor*=amp(delta)
 print('1s RMS: ',np.round(20*np.log10(np.sqrt((y.reshape(40,sr*2)**2).mean(1))),1),flush=True)
 out='master' if full else 'instrumental'
 wavfile.write(root/(out+'.wav'),sr,np.int16(np.clip(y*32767+rng.triangular(-1,0,1,y.shape),-32767,32767)))
 (root/(out+'.json')).write_text(json.dumps(info))
if __name__=='__main__':mix('clean' not in sys.argv)

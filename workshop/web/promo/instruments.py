"""Ruhua cue 'Departure': synthesized instruments, spatial FX and scoring desk.
No external samples. Film voices are mixed separately from the 35.25 s edit.
"""
from pathlib import Path
import os, sys, math
import numpy as np
from scipy import signal as dsp, ndimage
from scipy.io import wavfile
root=Path(__file__).resolve().parent
sr=48000
sec=40
n=sr*sec
rng=np.random.default_rng(874251)
r=rng.uniform
pi=np.pi
def tm(d):return np.arange(round(d*sr),dtype=np.float64)/sr
def hz(k):return 440*2**((k-69)/12)
def sin(x):return np.sin(2*pi*x)
def cos(x):return np.cos(2*pi*x)
def seg(t,*pairs):return np.interp(t,pairs[::2],pairs[1::2])
def S(q):q=np.clip(q,0,1);return q*q*(3.-2.*q)
def ramp(t,a=.002,b=.1):return S(t/a)*S((t[-1]-t)/b)
def filt(x,lo=0,hi=0,order=2):
 f=[lo,hi] if lo and hi else lo or hi
 if not lo and not hi:return x
 k='bandpass' if lo and hi else 'highpass' if lo else 'lowpass'
 return dsp.sosfilt(dsp.butter(order,f,btype=k,fs=sr,output='sos'),x,axis=0)
def norm(x):return x/max(.00001,np.sqrt(np.mean(x**2)))
def noise(t,lo=0,hi=0):
 return norm(filt(rng.standard_normal(len(t)),lo,hi))
def stereo(t,lo=0,hi=0,width=1):
 mid=noise(t,lo,hi)
 side=noise(t,lo,hi)*width
 return np.stack([mid+side,mid-side],axis=1)/np.sqrt(1+width*width)
def pan1(x,p):
 p=np.clip(p,-1,1)
 return np.stack([x*np.sqrt(1-p),x*np.sqrt(1+p)],axis=-1)
def amp(db):return 10.**(db/20)
bus={k:np.zeros((n,2),'f4') for k in ['hall','room','drums','string','brass','fx','pulse','keys','vox','tail']}
def send(track,when,data,gain=1):
 a=round(when*sr); b=min(n,a+len(data))
 if b>max(0,a):bus[track][max(0,a):b]+=data[max(0,-a):b-a]*gain
def add(track,at,x,level,p=0,hall=0,room=0):
 x=x*amp(level)
 if x.ndim==1:x=pan1(x,p)
 send(track,at,x)
 if hall:send('hall',at,x,hall)
 if room:send('room',at,x,room)
def ring(t,f,q=.8):
 return 2*np.pi*(t*f+q*np.exp(-t*13))
def bass(at,k,d,level,sw=.25):
 t=tm(d+.10)
 f=hz(k)
 a=f*(t-.013*np.exp(-16*t))
 x=sin(a)+.27*sin(2*a-.08)+.14*sin(3*a)+.06*sin(5*a)
 env=(1.-sw*.5*(1-cos(2*t)))*ramp(t,.049,.186)
 add('pulse',at,np.tanh(x*1.21)*env,level)
def bell(at,k,level,p=0,d=3,soft=1):
 t=tm(d)
 f=hz(k)
 x=0
 for i,(h,c,b) in enumerate([(1,.8,2.35),(2.003,.53,1.84),(3.009,.229,1.23),(4.027,.118,.75),(5.045,.17,.52),(7.108,.135,.3),(9.19,.083,.23),(12.31,.045,.18),(13.46,.057,.17)]):
  if h*f>16000:continue
  a=t*f*h+r()
  x+=c*(sin(a)+.89*sin(a*1.00119)+.51*sin(a*.99913))*.54*np.exp(-t/(b*soft))*(1-.21*np.exp(-t*6.7))
 x+=.048*noise(t,710,5600)*np.exp(-t*38)
 add('keys',at,x*ramp(t,.0039,.35),level,p,.69,.083)
def harmonic(t,f,kind,accent,ph):
 # Band-limit the bowed/air column carriers. Phase perturbation is integrated
 # per player, giving independent vibrato and a small catch at each attack.
 v=r(4.15,6.05)
 osc=f*t+.00345*f/(2*pi*v)*sin(v*t+ph)*S(t/.201)
 osc+=.00088*f*sin(r(.43,1.52)*t+ph)/5.2 + f*.0025*np.exp(-22*t)*r(.48,2.1)+ph
 bright=.72+.28*accent
 if kind=='horn':
  # broad reed and the uneven formants of an overblown brass bore
  return (sin(osc)+.64*sin(2*osc-.12)+.63*sin(3*osc+.13)
          +bright*(.49*sin(4*osc-.22)+.33*sin(5*osc-.19)+.252*sin(6*osc+.28)
                   +.171*sin(7*osc+.21)+.14*sin(8*osc)+.082*sin(10*osc)+.096*sin(11*osc)))
 if kind=='air':
  return sin(osc)+.41*sin(2*osc-.13)+.17*sin(3*osc)+.065*sin(4*osc)
 # Bow on string. Attacks emphasize upper partials.
 saw=2*(osc-np.floor(osc+.5))
 body=(.72*sin(osc-.18)+.404*sin(2*osc-.37)+.216*sin(3*osc-.43)+.186*sin(4*osc+.31))
 return .69*saw+body*.78
def choir(at,keys,d,level,kind='air',accent=1,attack=.4,rel=.29,spread=.6,pulse=.1,count=4):
 # Section assembled from separately pitched virtual players with a shared envelope.
 t=tm(d+rel*.68)
 a=ramp(t,attack,rel)
 if kind=='horn':a*=seg(t,0,1,.13,1.05,.38,.82,.65,.69,d,.61)
 elif pulse:a*=1-pulse*.5*(1-cos(2*t))
 for j,k in enumerate(keys):
  f=hz(k)
  mix=np.zeros((len(t),2))
  for m in range(count):
   dt=f*2**((r(-9,9)+(-5 if not m%2 else 5))/1200)
   sound=harmonic(t,dt,kind,accent,r())
   env=(.82+.18*sin(t*r(.37,1.69)+r()))*S((t-r(0,min(.036,.3*attack)))/attack)
   mix+=pan1(sound*env,spread*((m%2)*2-1)*r(.4,.98))
  if kind=='string':
   mix=filt(mix,72,min(7380,814+5.8*f+1230*accent))
   mix+=stereo(t,1900,7510)*.049
  elif kind=='horn':
   mix=filt(mix,27,2300)
   mix+=filt(np.tanh(mix*.65),440,1370)*.7
   mix+=stereo(t,613,3810)*.045
  else:mix=filt(mix,64,1390)+stereo(t,556,2240)*.051
  x=norm(mix)*a[:,None]
  add('brass' if kind=='horn' else 'string',at,x,level-6*np.log2(len(keys))*.46,0,.41 if kind=='horn' else .55,.16)
def bow(at,k,level,length=.212,p=0,cutoff=2400):
 f=hz(k);t=tm(length+.212)
 a=t*f+r()
 x=0
 for b in (-.0061,-.002,.0024,.0052):
  q=a*(1+b)+.00096*f*np.exp(-16*t)+r()
  x+=.89*(q-np.floor(q+.5))+.40*sin(q-.21)+.12*sin(3*q)
 x=filt(x,58,min(11000,cutoff+1.4*f))+.117*noise(t,1100,6534)
 e=seg(t,0,0,.025,1,.066,.9,length*.7,.49,length,.12,t[-1],0)
 add('string',at,norm(x)*e*ramp(t,.009,.04),level,p,.351,.16)
def drum(at,level,kind=0,p=0):
 # Impact + stretched drum skin and rim. Two-stage pitch decay.
 t=tm([2.24,1.53,.99,1.74][kind])
 f=[46.7,72.3,101.1,57.3][kind]*r(.976,1.034)
 q=t*f-.0151*f*np.exp(-27*t)-.059*f*np.exp(-9*t)-.83*np.exp(-277*t)
 ring=sin(q)*np.exp(-t*(3.31+kind*1.9))
 over=0
 for a,z,g in [(1.608,6,.59),(2.15,9,.41),(2.58,11,.31),(2.944,16,.31),(3.53,14,.27),(4.11,17,.22),(5.42,27,.27),(7.08,36,.14),(11,66,.12)]:
  over+=sin(q*a+r())*g*np.exp(-t*z*r(.89,1.13))
 tap=noise(t,381,2604)*np.exp(-t*42)*.32+noise(t,1237,8622)*np.exp(-t*120)*.24
 x=ring+.51*over+tap+noise(t,84,348)*.22*np.exp(-t*6)
 add('drums',at,np.tanh(x*1.51)*ramp(t,.0018,.173),level,p,.21,.33)
 if kind==0 or kind==3:
  x=noise(t,42,103)*.193+noise(t,134,903)*.089+noise(t,700,7758)*.057
  x=(x*np.exp(-t*2.63)+.34*sin(36.71*t-.88*np.exp(-5.55*t))*np.exp(-t*1.83))*ramp(t,.021,.29)
  add('drums',at+.014,x,level,0,.14)
def crack(at,level,p=.11):
 t=tm(.77)
 e=np.exp(-t*10.1)*ramp(t,.0007,.06)
 x=(noise(t,1367,9811)*.63+noise(t,281,1353)*.61+sin(197*t-.72*np.exp(-t*56)))*e
 add('drums',at,x,level,p,.51,.66)
 for i in range(4):
  a=at+r(-.010,.043)
  x=noise(t,r(451,1617),r(2900,7600))*np.exp(-t*r(17,28))*ramp(t,.002,.1)
  add('drums',a,x,level-6,r(-.79,.79),.24,.43)
def hit(at,level,small=False):
 drum(at,level,0)
 drum(at+.019,level-3.9,1,-.38)
 drum(at+.035,level-5.2,2,.57)
 if not small:
  t=tm(2.32)
  a=t*36.71-.97*np.exp(-t*11)
  x=np.tanh(1.27*(sin(a)+.41*sin(a*3)+.32*sin(a*4)+.12*sin(7*a)))
  x*=ramp(t,.011,.31)*np.exp(-t*2.15)
  add('pulse',at,x,level-3.7)
  x=stereo(t,1700,13210)*.12+stereo(t,211,1254)*.15
  add('drums',at+.007,x*(ramp(t,.007,.29)*np.exp(-t*1.75))[:,None],level+1,0,.43,.5)
def key(at,level=-13,lock=1,p=.2):
 # Mechanical downstroke, short chassis resonance and bounce on release.
 for i,(offset,gain) in enumerate([(0,0),(.016,-5.73),(.109,-4.2),(.136,-11)]):
  t=tm(.22)
  q=[.87,1.36,1.17,1.33][i]*lock
  body=sum(amp(-a)*sin(f*q*t+r())*np.exp(-t*v) for f,a,v in [(203,2,62),(317,2,83),(645,5,116),(901,6,94),(1377,8,83),(3264,13,143)])
  x=noise(t,660,9630)*np.exp(-t*177)*.8+body
  add('fx',at+offset,x*ramp(t,.00055,.06),level+gain,p,.12,.2)
def shimmer(at,d,level,up=False):
 t=tm(d)
 x=stereo(t,5138,15770)+stereo(t,1267,6060)*.24
 e=(np.exp(-4*t/d)*ramp(t,.006,.12))
 add('fx',at,x*(e[::-1] if up else e)[:,None],level,0,.39)
def passby(at,lead,tail,level,direction=1,power=1):
 t=tm(lead+tail)
 a=t-lead
 fac=np.where(a<0,lead,tail)
 u=a/fac
 gain=np.exp(-np.abs(u)*4.33)*ramp(t,.078,.19)
 w=power*(.5-.5*np.tanh(8*u))
 f=164.*w+46.2
 q=np.cumsum(f)/sr
 body=.43*noise(t,80,343)+.39*noise(t,174,1827)+.25*noise(t,1663,7557)+.61*sin(q)+.3*sin(q*2.0022)+.14*sin(q*4.14)
 add('fx',at-lead,body*gain,level,direction*.87*np.tanh(u*5.41),.427,.284)
def engine(at,d,level,points,rise=1):
 t=tm(d)
 e=ramp(t,.12,.365)*seg(t,*points)
 f=33+2.4*sin(t*.92)+rise*t/d*21.5
 q=np.cumsum(f)/sr
 x=stereo(t,32,88,.27)*.63+stereo(t,141,363,.5)*.39+stereo(t,456,1617)*.18+stereo(t,2392,7200)*.079
 x+=pan1(sin(q*2.1)*.27+sin(q*6)*.12+sin(q*11.02)*.08,.55*sin(t*.34))
 add('fx',at,np.tanh(x)*e[:,None],level,0,.24)
def rise(at,d,level,top=528,fall=False):
 t=tm(d);u=t/d
 q=np.cumsum(top*2**((u-1)*2.7))/sr
 x=stereo(t,75,771,.54)*.88+stereo(t,1480,7666)*u[:,None]*.41
 layer=(.45*sin(q)+.31*sin(q*1.493)+.37*sin(q*.501))
 x+=pan1(layer,cos(t*.8)*.59)
 x*=(S(u)**1.24*np.exp((u-1)*1.14)*ramp(t,.115,.048))[:,None]
 add('fx',at-d if not fall else at,x if not fall else x[::-1],level,0,.29,.11)
def space(source,dur,bright,delay):
 # Early reflections and a diffuse darkening stereo tail.
 out=np.zeros_like(source)
 for i in range(2):
  t=tm(dur)
  ir=(noise(t,193,bright)*np.exp(-5.1*t/dur)+noise(t,501,11420)*.47*np.exp(-10.4*t/dur))
  ir+=.42*noise(t,87,783)*np.exp(-4.92*t/dur)
  ir*=S((t-delay)/(.065*dur))*ramp(t,.006,.126)
  ir/=np.sqrt(np.sum(ir**2))
  for j in range(5):
   off=int((delay+dur*r(.008,.059))*sr)
   ir[off]+=r(.081,.192)*(-1)**j
  y=source[:,i]*.67+source[:,1-i]*.33
  out[:,i]=dsp.oaconvolve(y,ir.astype('f4'))[:n]
 return out

"""Optional stereo ambience. No film audio or files are needed."""
import ctypes as C
import threading,time
import numpy as np
from monitor import Header,Format
from world import P9,P2,BRIDGE,air,flashpoints,altitude
SR=44100
N=1764
X=np.arange(N)/SR
TAU=2*np.pi
rng=np.random.default_rng(780)
NOISE=rng.standard_normal(65536)
def wind(t,f):
    a=t*f;k=np.floor(a).astype('i')
    h=a-k
    return NOISE[k%65536]*(1-h)+NOISE[(k+1)%65536]*h
def render(t,eye,right):
    u=X+t
    z=eye[2]+altitude(t)*1000.
    close=min(np.linalg.norm(eye-BRIDGE),np.linalg.norm(eye-P2))
    cabin=np.clip((20-close)/9,0,1)
    outside=1-.72*cabin
    bass=.018*np.sin(45*TAU*u)+.009*np.sin(91*TAU*u)
    volume=.012 if z<1500 else .004
    sound=np.repeat((bass+volume*wind(u,320))[:,None],2,axis=1)
    def mix(p,data,strength,d0=55.):
        delta=p-eye
        dist=np.linalg.norm(delta)
        pan=np.clip(delta@right/max(.001,dist),-.98,.98)
        gain=strength/(1.+(dist/d0)**1.5)
        sound[:]+=data[:,None]*gain*np.sqrt(np.array([1-pan,1+pan]))
    for x,y,h,age in flashpoints(t):
        if not -.05<age<7.:continue
        a=age+X
        b=np.maximum(a,0)
        pulse=(1.-np.exp(-b*350.))*np.exp(-b*1.23)
        body=np.sin(TAU*(34*b+6.7*(1.-np.exp(-b*11.))))
        rumble=pulse*(.7*body+.41*wind(u,196)+.18*np.exp(-b*4)*wind(u,3600))
        mix(np.array((x,y,h)),rumble,.23*outside,110.)
    if 1164<t<1180:
        mix(P2,(wind(u,104)+.23*wind(u,1310))*np.exp(-.075*(u-1169.)**2),.09*outside,187.)
    if 1284<t<2044:
        for i in range(21):
            if i==14 and t>=2010.04:continue
            p,_=air(t,i)
            if np.linalg.norm(p-eye)>320.:continue
            wave=.25*np.sin((178.+i*6)*TAU*u)+wind(u+i*4,369)+.23*wind(u+i*3,2560)
            mix(p,wave,.061*outside,37.)
    if 1677.<t<1692.:
        w=np.clip(np.sin((u-1677.7)*TAU*1.47)*8.,0.,1.)
        mix(BRIDGE,(np.sin(691*TAU*u)+.17*np.sin(1382*TAU*u))*w,.065,16.)
    if close<24.:
        sound+=cabin*(.008*wind(u,910)+.007*np.sin(128*TAU*u))[:,None]
    return (np.tanh(sound)*24000).astype('<i2')

class Spatial:
    def __init__(self):
        self.target=None;self.alive=True;self.error=False
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def stop(self):
        self.target=None;self.alive=False;self.thread.join(timeout=1.)
    def loop(self):
        dev=C.c_void_p();mm=C.WinDLL('winmm');size=C.sizeof(Header)
        fmt=Format(1,2,SR,SR*4,4,16,0)
        pending=[];when=None;last=np.zeros(2)
        try:
            while self.alive:
                data=self.target
                if data is None or (when is not None and abs(when-len(pending)*N/SR-data[0])>.25):
                    if dev.value:
                        mm.waveOutReset(dev)
                        for h,raw in pending:mm.waveOutUnprepareHeader(dev,C.byref(h),size)
                        pending.clear();mm.waveOutClose(dev);dev=C.c_void_p()
                    when=None;last[:]=0;time.sleep(.012);continue
                if not dev.value and mm.waveOutOpen(C.byref(dev),C.c_uint(-1),C.byref(fmt),0,0,0):
                    raise OSError('waveOutOpen')
                while pending and pending[0][0].flags&1:
                    h,raw=pending.pop(0)
                    mm.waveOutUnprepareHeader(dev,C.byref(h),size)
                if len(pending)>=3:time.sleep(.005);continue
                if when is None:when=data[0]
                buf=render(when,*data[1:])
                buf[:88]=buf[:88]+(last-buf[0])*np.linspace(1.,0.,88)[:,None]
                last=buf[-1].astype(float)
                raw=C.create_string_buffer(buf.tobytes());h=Header(C.addressof(raw),buf.nbytes)
                if mm.waveOutPrepareHeader(dev,C.byref(h),size):raise OSError('waveOutPrepare')
                pending.append((h,raw))
                if mm.waveOutWrite(dev,C.byref(h),size):raise OSError('waveOutWrite')
                when+=N/SR
        except Exception:self.error=True
        finally:
            if dev.value:
                mm.waveOutReset(dev)
                for h,raw in pending:mm.waveOutUnprepareHeader(dev,C.byref(h),size)
                mm.waveOutClose(dev)

if __name__=='__main__':
    x=np.array((1.,0.,0.));e=P9-20*x
    a=render(1678.,e,x)
    assert a.shape==(N,2) and a[:,1].std()>a[:,0].std()*1.4
    assert np.array_equal(a,render(1678.,e,-x)[:,::-1])
    assert np.array_equal(a,render(1678.,e,x))
    assert a.std()>render(1678.,e-x*700,x).std()*2
    s=Spatial();s.stop();assert not s.thread.is_alive() and not s.error
    print('Stereo pan, attenuation, deterministic seek and idle shutdown OK')

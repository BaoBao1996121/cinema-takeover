"""48 kHz stereo score and mechanical sound design, synthesised from scratch."""
import numpy as np
from scipy import signal
from scipy.io.wavfile import write
from pathlib import Path
SR=48000
TAU=np.pi*2.
def smoothstep(x):
    x=np.clip(x,0,1)
    return x*x*(3.-2.*x)
def soundtrack(path,seconds=17.):
    rng=np.random.default_rng(793021)
    n=round(SR*seconds)
    t=np.arange(n)/SR
    master=np.zeros((n,2),dtype=float)
    verb=np.zeros_like(master)
    def mix(start,x,gain,pan=0,wet=.14):
        i=int(start*SR);j=max(0,i);k=min(n,i+len(x))
        if j>=k:return
        v=x[j-i:k-i,None]*gain*np.array([np.sqrt(1.-pan),np.sqrt(1.+pan)])
        master[j:k]+=v;verb[j:k]+=wet*v
    def noise(x,lo,hi):
        s=signal.butter(3,(lo,hi),'bandpass',fs=SR,output='sos')
        r=signal.sosfilt(s,rng.normal(size=len(x)))
        return r/(np.std(r)+1.e-8)
    def envelope(x,d,a=.2,r=.4):
        return smoothstep(x/a)*smoothstep((d-x)/r)
    def pad(start,d,notes,gain,a=1.,r=1.1,brass=0.):
        x=t[:int(SR*d)]
        env=envelope(x,d,a,r)
        for j,f in enumerate(notes):
            for q in range(3):
                det=(q-1)*.0026
                lfo=TAU*rng.uniform(.14,.35)*x+rng.uniform(0,TAU)
                phase=TAU*f*(1.+det)*x+.14*np.sin(lfo)+rng.uniform(0,TAU)
                y=np.sin(phase)+.265*np.sin(phase*2)+.124*np.sin(phase*3)
                if brass:
                    y+=brass*(.21*np.sin(phase*4)+.17*np.sin(phase*5)+.154*np.sin(phase*6)+.088*np.sin(phase*8))*env**2
                y*=env*(.86+.12*np.cos(lfo))
                pan=0 if f<80 else (.37*(q-1)+.22*(-1)**j)
                mix(start,y,gain/np.sqrt(3*len(notes)),pan,.32)
    def hit(start,f,gain,span=2.,crash=.17):
        x=t[:int(SR*span)]
        phase=TAU*(x*f+3.25*(1.-np.exp(-x*39.))+.26*(1.-np.exp(-x*215.)))
        core=np.sin(phase)+.39*np.sin(2.*phase)+.17*np.sin(3.*phase)
        y=core*np.exp(-x*3.1/span)+.42*noise(x,28,121)*np.exp(-4.*x/span)
        y+=crash*noise(x,230,2100)*np.exp(-23.*x)
        mix(start,y*envelope(x,span,.004,.23),gain,0,.23)
    def gust(centre,d,gain,low,high,pan=0.,wet=.12):
        x=t[:int(SR*d)]
        y=noise(x,low,high)
        env=np.exp(-np.abs(2.*x/d-1.)**1.39*5.55)
        mix(centre-.5*d,y*env*envelope(x,d,d*.1,d*.1),gain,pan,wet)
    def bell(start,hz,amp,pan=0.):
        x=t[:int(4.6*SR)]
        y=np.zeros_like(x)
        for i,ratio in enumerate([1.,1.998,3.013,4.217,5.04,6.91]):
            y+=np.sin(TAU*hz*ratio*x)*np.exp(-x*(.91+.34*i))/(1+i)
        mix(start,y*envelope(x,4.6,.012,.86),amp,pan,.51)
    # A winch motoring up through its gears. Ticks track the position of the rail collars.
    x=t[:int(8.37*SR)]
    rev=38.+22.*x
    phase=TAU*np.cumsum(rev)/SR
    for ch in (-1,1):
        engine=.64*noise(x,33,119)+.38*noise(x,145,490)+.098*noise(x,1100,4220)
        motor=np.sin(phase*1.0008)+.41*np.sin(phase*2)+.17*np.sin(phase*6+.4*ch)
        engine+=.24*motor*(.77+.23*np.sin(phase*.029))
        mix(0,engine*envelope(x,8.37,.26,.68)*(.5+.5*x/8.),.188,ch*.66)
    # The tonal bed and passes follow the docking rings, in frames.
    pad(-.11,5.51,[36.71,73.42,110.,146.83,220.],.24,.48,1.56,.46)
    pad(1.65,6.6,[58.27,87.31,116.54,130.81,174.61,220.],.28,3.14,1.3,.76)
    pad(4.03,4.26,[146.83,220.,261.63,293.66,329.63,440.],.14,2.66,.58)
    hit(2.45,43.65,.36,2.9,.035)
    pad(7.51,5.01,[36.71,73.42,110.,146.83,220.,293.66],.38,.74,1.18,.4)
    pad(8.07,4.26,[146.83,185.,220.,277.18,329.63,440.],.15,1.48,1.2,.08)
    pad(11.6,5.38,[32.7,65.4,98.,130.81,164.81,196.,261.63],.37,.57,1.24,.78)
    pad(12.27,4.71,[196.,261.63,293.66,392.,523.25],.105,1.78,.99)
    for frame,pan,v in [(102,-.2,.27),(191,.23,.43),(228,.56,.52),(239,-.6,.18),(283,-.27,.48),(326,.37,.37),(391,-.15,.49)]:
        when=frame/24
        hit(when,37.,v,1.87,.136)
        for off,ch in [(-.086,pan),(.094,-pan)]:
            gust(when+off,1.23,v*.35,46,278,ch)
            gust(when+off,.51,v*.18,380,2000,ch)
    for sec,pan in [(3.,-.3),(6.,.54),(9.2,-.28),(11.4,.51),(14.37,-.44)]:
        gust(sec,6.,.082,52,289,pan)
        gust(sec+.51,3.5,.023,630,3650,-pan)
    for i,h in enumerate([440.,659.25,554.37,329.63]):bell(12.18+i*.84,h,.051,-.4+i*.24)
    # Decorrelated room responses and a soft peak limiter.
    x=t[:int(SR*2.65)]
    for ch in range(2):
        ir=noise(x,161,5981)*np.exp(-2.78*x)*smoothstep(x/.048)
        ir/=np.linalg.norm(ir)
        master[:,ch]+=signal.fftconvolve(verb[:,ch],ir,mode='full')[:n]*.48
    master=signal.sosfilt(signal.butter(2,24.,btype='highpass',fs=SR,output='sos'),master,axis=0)
    master=np.tanh(master*1.12)*.876
    master*=envelope(t,seconds,.135,.91)[:,None]
    assert np.isfinite(master).all()
    print('audio peak %.1f dBFS, RMS %.1f dBFS'%(20*np.log10(abs(master).max()),10*np.log10(np.mean(master**2))))
    write(str(path),SR,np.round(master*32767).astype('<i2'))
if __name__=='__main__':soundtrack(Path('score.wav'))

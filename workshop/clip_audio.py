"""Local stereo clip player, keyed by video samples rather than input events.

The caller opts into sound. Nothing here reads or changes system volume.
"""
from pathlib import Path
import ctypes as c
import wave
I,U,P=c.c_int,c.c_uint,c.c_void_p
Z=c.c_size_t
class Format(c.Structure):
    _pack_=1
    _fields_=[('code',c.c_uint16),('channels',c.c_uint16),('sampleRate',U),('byteRate',U),('align',c.c_uint16),('bits',c.c_uint16),('extra',c.c_uint16)]
class Header(c.Structure):
    _fields_=[('data',P),('size',U),('done',U),('user',Z),('flags',U),('loops',U),('next',P),('reserved',Z)]
class MMTime(c.Structure):
    _fields_=[('code',U),('samples',U),('reserve',U)]
def function(mm,key,*args):
    f=getattr(mm,key)
    f.restype=U;f.argtypes=args
    return f
def read_tracks(folder,info):
    for k,(start,end) in info.items():
        path=folder/f'voice{k}.wav'
        if not path.is_file():continue
        with wave.open(str(path),'rb') as h:
            meta=(h.getnchannels(),h.getsampwidth(),h.getframerate(),h.getnframes())
            if meta==(2,2,48000,2000*(end-start)):yield k,h.readframes(meta[-1])
class Voice:
    def __init__(self,folder,info):
        self.device=P();self.block=None;self.key=-1
        self.start=0;self.total=0;self.sample=0;self.error=False
        self.wav=dict(read_tracks(folder,info))
        mm=c.WinDLL('winmm')
        self.open=function(mm,'waveOutOpen',P,U,P,Z,Z,U)
        self.format=Format(1,2,48000,192000,4,16,0)
        self.prepare=function(mm,'waveOutPrepareHeader',P,P,U)
        self.unprepare=function(mm,'waveOutUnprepareHeader',P,P,U)
        self.send=function(mm,'waveOutWrite',P,P,U)
        self.reset=function(mm,'waveOutReset',P)
        self.shutdown=function(mm,'waveOutClose',P)
        self.position=function(mm,'waveOutGetPosition',P,P,U)
    def can_play(self):
        return not self.open(None,U(-1),c.byref(self.format),0,0,1)
    def stop(self):
        self.key=-1
        if self.block is None:return
        self.reset(self.device)
        self.unprepare(self.device,c.byref(self.block),c.sizeof(Header))
        self.block=None;self.raw=None
    def close(self):
        self.stop()
        if self.device.value:
            self.shutdown(self.device);self.device=P()
    def play(self,k,local_frame):
        self.stop()
        if k not in self.wav:return False
        if not self.device.value:
            if self.open(c.byref(self.device),U(-1),c.byref(self.format),0,0,0):
                self.error=True;return False
        self.start=max(0,int(local_frame*2000))
        stream=self.wav[k][self.start*4:]
        if not stream:return False
        self.raw=c.create_string_buffer(stream)
        self.total=len(stream)//4;self.sample=0
        self.block=Header(c.addressof(self.raw),len(stream))
        if self.prepare(self.device,c.byref(self.block),c.sizeof(Header)) or self.send(self.device,c.byref(self.block),c.sizeof(Header)):
            self.error=True;self.stop();return False
        self.key=k;return True
    def clock(self):
        if self.block is None:return None
        if self.block.flags&1:return (self.start+self.total)/2000.
        m=MMTime(2)
        if self.position(self.device,c.byref(m),c.sizeof(m)):return None
        if m.code==2:n=m.samples
        elif m.code==4:n=m.samples//4
        elif m.code==1:n=m.samples*48
        else:return None
        self.sample=min(self.total,max(self.sample,n))
        return (self.start+self.sample)/2000.

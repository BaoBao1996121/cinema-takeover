"""Optional local-only picture-in-picture. No reference file is redistributed."""
from pathlib import Path
import threading,subprocess as sp,os,time,ctypes as C
from PIL import Image
import imageio_ffmpeg as ff
def findfilm():
    p=os.getenv('SEV_MOVIE')
    if p:return Path(p)
    return None
def source(t,args):
    path=findfilm()
    if path is None or not path.is_file():return None
    cmd=[ff.get_ffmpeg_exe(),'-v','error','-nostdin','-ss','%.7f'%t,'-i',str(path),*args,'-']
    return sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL,creationflags=0x8000000)
class Stream:
    def __init__(self,full=False):
        self.full=full;self.target=None;self.img=None;self.alive=True;self.error=False;self.seq=-1
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def stop(self):
        self.alive=False
        self.thread.join(timeout=1.25)
    def loop(self):
        proc=None;fr=0
        w,h=(1600,576) if self.full else (800,288)
        try:
            while self.alive:
                goal=self.target
                if goal is None or (proc and (goal<fr-1 or goal>fr+36)):
                    if proc:
                        proc.terminate();proc.wait();proc.stdout.close();proc=None
                    if goal is None:time.sleep(.025);continue
                if not proc:
                    fr=goal
                    proc=source(fr/24.,['-an','-vf',f'scale={w}:{w*42//100}:flags=fast_bilinear,crop={w}:{h}:0:{w*3//100}','-pix_fmt','rgb24','-f','rawvideo'])
                    if proc is None:self.error=True;return
                if fr>goal:time.sleep(.006);continue
                a=proc.stdout.read(w*h*3)
                if len(a)!=w*h*3:self.error=True;return
                pic=Image.frombytes('RGB',(w,h),a)
                self.img=(fr,pic if self.full else pic.resize((488,176),Image.Resampling.BILINEAR))
                self.seq=fr;fr+=1
        finally:
            if proc:
                proc.terminate();proc.wait();proc.stdout.close()
# Use the Windows PCM output device only when M is explicitly enabled at normal speed.
class Format(C.Structure):
    _pack_=1
    _fields_=[('code',C.c_uint16),('channels',C.c_uint16),('sampleRate',C.c_uint32),('byteRate',C.c_uint32),('align',C.c_uint16),('bits',C.c_uint16),('extra',C.c_uint16)]
class Header(C.Structure):
    _fields_=[('data',C.c_void_p),('size',C.c_uint32),('done',C.c_uint32),('user',C.c_size_t),('flags',C.c_uint32),('loops',C.c_uint32),('next',C.c_void_p),('reserved',C.c_size_t)]
class LocalAudio:
    def __init__(self):
        self.target=None;self.alive=True;self.error=False
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def stop(self):
        self.alive=False;self.thread.join(timeout=1.25)
    def loop(self):
        dev=C.c_void_p()
        mm=C.WinDLL('winmm')
        fmt=Format(1,2,44100,176400,4,16,0)
        hsize=C.sizeof(Header)
        while self.alive:
            when=self.target
            if when is None:time.sleep(.018);continue
            proc=source(when,['-vn','-f','s16le','-ar','44100','-ac','2'])
            if not proc:self.error=True;return
            headers=[]
            try:
                if mm.waveOutOpen(C.byref(dev),C.c_uint(-1),C.byref(fmt),0,0,0):
                    self.error=True;return
                while self.alive and self.target is not None:
                    while headers and headers[0][0].flags&1:
                        h,raw=headers.pop(0)
                        mm.waveOutUnprepareHeader(dev,C.byref(h),hsize)
                    if abs(self.target-(when-.04*len(headers)))>.48:break
                    if len(headers)>=4:time.sleep(.006);continue
                    data=proc.stdout.read(7056)
                    if not data:break
                    raw=C.create_string_buffer(data);h=Header(C.addressof(raw),len(data))
                    if mm.waveOutPrepareHeader(dev,C.byref(h),hsize) or mm.waveOutWrite(dev,C.byref(h),hsize):
                        self.error=True;return
                    headers.append((h,raw));when+=.04
            finally:
                proc.terminate();proc.wait();proc.stdout.close()
                if dev.value:
                    mm.waveOutReset(dev)
                    for h,raw in headers:mm.waveOutUnprepareHeader(dev,C.byref(h),hsize)
                    mm.waveOutClose(dev);dev=C.c_void_p()

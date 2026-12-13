"""Read exact frame intervals from the supplied clip. Stereo at 48 kHz."""
from pathlib import Path
import numpy as np,sys,json,subprocess as sp,wave
from proof import movie,BASE,ff
def pcm(start,end):
    count=(end-start)*2000
    cmd=[ff.get_ffmpeg_exe(),'-hide_banner','-nostdin','-v','error','-ss','%.8f'%(start/24),'-i',str(movie()),'-vn','-sn',
         '-map','0:a:0','-t','%.8f'%((end-start)/24),'-f','s16le','-ac','2','-ar','48000','-']
    raw=sp.check_output(cmd,creationflags=0x08000000)
    data=np.frombuffer(raw,np.int16).reshape(-1,2)
    if abs(len(data)-count)>100:raise ValueError((start,end,len(data),count))
    if len(data)<count:data=np.pad(data,((0,count-len(data)),(0,0)))
    return data[:count].copy()
def taper(data,edge=428):
    edge=min(len(data)//2,edge)
    x=np.sin(np.linspace(0.,np.pi*.5,edge))**2
    data[:edge]=np.rint(data[:edge]*x[:,None])
    data[-edge:]=np.rint(data[-edge:]*x[::-1,None])
    return data
def save(path,a):
    with wave.open(str(path),'wb') as h:
        h.setnchannels(2);h.setsampwidth(2);h.setframerate(48000)
        h.writeframes(np.asarray(a,np.int16).tobytes())
from cast_profile import ASSETS
def bake(folder=ASSETS):
    info=json.loads((BASE/'evidence'/(folder.name+'_acting.json')).read_text())
    for k,order in info.items():
        a,b=order['start'],order['end']
        audio=pcm(a,b)
        base=folder/f'voice{k}.wav'
        save(base,taper(audio))
        print(k,base.name,len(audio),np.max(np.abs(audio)),flush=True)
if __name__=='__main__':bake()

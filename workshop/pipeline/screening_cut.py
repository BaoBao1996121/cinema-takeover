"""Offline export of the same Programme that handles native mouse input.
The recorded route uses only the numbered stops, orbit, look and zoom.
Neither recording opens the photographic source, RHF cache or any QA image.
"""
from pathlib import Path
import os,sys,time,json,subprocess as sp,hashlib,argparse,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg as ff
from projectionist import Programme,Stages
from captions import Cards,srt
from cutlist import FPS,Edit
import gpu as g

# preset, initial and final mouse orbit angles, zoom wheel, local pan
FLIGHT={
    8:(5,(-26,-7),(5,9),0,(0,0)),
    10:(2,(-56,-7),(24,-27),1,(0,0)),
    12:(3,(-13,13),(49,39),1,(0,0)),
    14:(4,(-43,-4),(21,34),.66,(0,0)),
    15:(4,(-4,-1),(19,-4),-.56,(0,0)),
    28:(1,(-12,-6),(-68,-21),.31,(0,0)),
    39:(1,(-12,-8),(19,4),.72,(0,-11)),
    42:(2,(24,-5),(37,3),4.42,(0.,-27.)),
    43:(3,(-10,4),(-27,-2),2.74,(0,-14.)),
    44:(5,(10,2),(-12,-7),3.76,(0,-28.)),
    45:(3,(18,-2),(24,1),1.25,(0,-3.)),
    46:(4,(34,-4),(24,2),2.13,(0,-16.))}
def prior(s):
    if s.free:s.rail()
    choice,u,v,z,aim=FLIGHT[s.k]
    s.key(48+choice)
    s.drag(u[0]*math.pi/180/.00479,u[1]*math.pi/180/.00479,True)
    s.zoom(z,True)
    s.drag(*aim)
def advance(s,t0,t1):
    _,a,b,_,_=FLIGHT[s.k]
    def roll(t):return .511*t+.489*t*t*(3-2*t)
    dx,dy=(np.subtract(b,a)*(roll(t1)-roll(t0)))*math.pi/180/.00479
    s.drag(float(dx),float(dy),True)
def rehearsal(path,width=960):
    stage=Stages(width,warm=False)
    prog=Programme(stage);prog.suspend();prog.hud=False
    w=343;h=round(w*692/1920)
    img=Image.new('RGB',(w*3+8,h*12+44),'#0b1115')
    pen=ImageDraw.Draw(img)
    try:
        for i,c in enumerate(prog.edit.rails):
            mid=c.length//2
            for j in range(c.length):
                prog.jump(c.at+j)
                if not j:prior(prog)
                else:advance(prog,(j-1)/(c.length-1),j/(c.length-1))
                if j in [0,mid,c.length-1]:
                    x=[0,mid,c.length-1].index(j)*(w+4);y=i*(h+4)
                    im=Image.fromarray(prog.render(ss=2,display=False))
                    img.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
                    if not j:pen.text((x+6,y+1),str(c.shot),fill='#ffbf6e',font=ImageFont.truetype('consolab.ttf',15))
        img.save(path,quality=94,subsampling=0)
    finally:stage.close()
def ffmpeg():
    return [ff.get_ffmpeg_exe(),'-hide_banner','-nostdin','-loglevel','error']
def inspect(path,w,h,n):
    stream=sp.Popen([*ffmpeg(),'-i',str(path),'-map','0:v:0','-vf','scale=160:58','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE,creationflags=0x08000000)
    image=stream.stdout.read()
    if stream.wait():raise RuntimeError('Image stream error')
    rgb=np.frombuffer(image,np.uint8).reshape((-1,58,160,3))
    assert len(rgb)==n,(len(rgb),n)
    avg=rgb.mean(axis=(1,2,3));dev=rgb.std(axis=(1,2,3));mincontrast=float(dev.min())
    assert mincontrast>3.
    pcm=sp.check_output([*ffmpeg(),'-i',str(path),'-map','0:a:0','-ar','48000','-ac','2','-f','s16le','-'],creationflags=0x08000000)
    samples=len(pcm)//4
    peak=int(np.max(np.abs(np.frombuffer(pcm,'<i2').astype('i4'))))
    assert n*2000-1<=samples<=n*2000+1024 and peak>100,(samples,peak)
    return dict(frames=len(rgb),fps=24,duration=n/FPS,encoded_size=[w,h],mean_range=[round(float(avg.min()),3),round(float(avg.max()),3)],
                contrast_min=round(mincontrast,3),audio_samples_decoded=samples,audio_peak=peak,
                audio_samples_source=n*2000,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def capture(dest,free=False,samples=5,mode=2,stay=False):
    start=time.perf_counter()
    w=1920;h=692;edit=Edit('extended')
    cards=Cards();name='留在原位' if stay else '自由漫游' if free else '电影机位'
    if stay and free:raise ValueError('Only one camera can be active')
    dest.mkdir(exist_ok=True,parents=True)
    final=dest/(name+'.mp4')
    part=dest/(name+'.encoding.mp4')
    if part.exists() or final.exists():raise FileExistsError('Use a clean export location')
    cmd=[*ffmpeg(),'-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-framerate',str(FPS),'-i','pipe:0',
         '-i',str(ROOT/'asset'/'voice0.wav'),'-map','0:v:0','-map','1:a:0',
         '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
         '-c:v','libx264','-threads','5','-preset','medium','-crf','15','-g','24',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
         '-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata','title=入画 · '+name,str(part)]
    stage=Stages(w);prog=Programme(stage);prog.suspend();prog.hud=False
    proc=sp.Popen(cmd,stdin=sp.PIPE,creationflags=0x08000000)
    series=[];witness=[]
    try:
        for cue in edit.rails:
            for j in range(cue.length):
                prog.jump(cue.at+j)
                assert prog.source==cue.start+j
                if stay:
                    # A single key press. Transit between physical sets
                    # is handled entirely by the normal player logic.
                    if not series:prog.key(49)
                    if not prog.free:raise ValueError('Unintended take-over')
                    lens=prog.lens
                    obs=np.concatenate([lens.eye,lens.d,lens.u,lens.r,[lens.f],lens.off])
                    if not prog.air:witness.append(obs.copy())
                if free:
                    if j==0:prior(prog)
                    else:advance(prog,(j-1)/(cue.length-1),j/(cue.length-1))
                    assert prog.free and prog.lens.moved
                pix=prog.render(ss=samples,display=False)
                if g.GetError():raise RuntimeError(f'GL issue in {prog.source}')
                if pix.shape!=(h,w,3):pix=pix[:,:,:3]
                frame=cards.burn(Image.fromarray(pix),prog.source,mode,not (free or stay))
                proc.stdin.write(frame.tobytes())
                series.append(int(prog.source))
            print(name,cue.shot,len(series),round(time.perf_counter()-start,2),flush=True)
    finally:
        proc.stdin.close()
        rc=proc.wait()
        stage.close()
    if rc:raise RuntimeError(f'ffmpeg return code {rc}')
    assert series==[int(edit.sample(n)[1]) for n in range(edit.length)]
    data=inspect(part,w,h,edit.length)
    data.update(camera=name,subsamples=samples,caption_mode=mode,seconds=round(time.perf_counter()-start,3),route=FLIGHT if free else None)
    if stay:
        shift=np.ptp(np.array(witness),axis=0)
        if len(witness)!=Edit('inside').length or np.max(shift)>1.e-5:
            raise ValueError(f'Witness station moved {len(witness)} {shift}')
        data['route']=dict(key='1',at=0,cabin_frames=len(witness),cabin_max_drift=float(np.max(shift)),
            cabin_station=witness[0].tolist(),consecutive=[29995,30209])
    part.rename(final)
    (dest/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    (dest/'对白.srt').write_text(srt(edit,2),'utf-8-sig')
    print(name,data['frames'],data['audio_samples_decoded'],data['seconds'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--rehearsal',action='store_true')
    p.add_argument('--roam',action='store_true')
    p.add_argument('--stay',action='store_true')
    p.add_argument('--samples',type=int,default=5)
    p.add_argument('--mode',type=int,default=2,choices=(0,1,2))
    a=p.parse_args()
    if a.rehearsal:rehearsal(a.output)
    else:capture(a.output,a.roam,a.samples,a.mode,a.stay)

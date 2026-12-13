"""Real GL turntable and source comparison for the first seated character."""
from pathlib import Path
import sys,math,os,time,subprocess as sp,shutil
import numpy as np
from PIL import Image, ImageDraw
from portrait import Portrait,orbit,ROOT
from lookdev import text,WHITE,MINT,NUM,MUTED,PAPER,BRONZE
import imageio_ffmpeg as ff
from proof import image
base=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'人物验证'
base.mkdir(exist_ok=True,parents=True)
temp=Path(os.environ.get('RUHUA_LAB',str(base)))/'crew_sample.mp4'
out=base/'入画-乘员环绕.mp4'
proc=sp.Popen([ff.get_ffmpeg_exe(),'-hide_banner','-nostdin','-v','error','-y','-f','rawvideo',
    '-s','1920x1080','-pix_fmt','rgb24','-r','48','-i','-','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
    '-c:v','libx264','-threads','5','-preset','veryfast','-crf','15','-colorspace','bt709','-color_primaries','bt709',
    '-color_trc','bt709','-movflags','+faststart',str(temp)],stdin=sp.PIPE,creationflags=0x08000000)
s=Portrait(1920,1080,True)
def header(im,slug,name,detail,section):
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1919,68),PAPER)
    d.rectangle((0,1011,1919,1079),PAPER)
    text(d,44,34,'入画',26,MINT)
    text(d,157,34,name,26)
    text(d,1875,34,slug,22,NUM,'mono','rm')
    text(d,44,1045,detail,22,WHITE,'m')
    text(d,1875,1045,section+'  /  04',23,MINT,'mono','rm')
    return im
def submit(im,count=1):
    pixels=im.tobytes()
    for _ in range(count):proc.stdin.write(pixels)
def pair(n):
    src=Image.fromarray(image(n,1920)[56:-56])
    real=Image.fromarray(s.render(s.match(n),9)).crop((0,194,1920,886))
    canvas=Image.new('RGB',(1920,1080),PAPER)
    d=ImageDraw.Draw(canvas)
    for y,c,txt,sub,pic in [(3,BRONZE,'原片','电影画面',src),(545,MINT,'实机','无整帧投影',real)]:
        canvas.paste(pic.resize((1472,531),Image.Resampling.LANCZOS),(224,y))
        text(d,43,y+65,txt,36,WHITE)
        text(d,43,y+120,sub,22,c)
    text(d,1741,63,'01  /  04',23,MINT,'mono')
    text(d,1741,122,'同机位',30)
    text(d,1741,174,'#'+str(n),21,NUM,'mono')
    text(d,1741,606,'静态模型',28)
    text(d,1741,657,'局部贴图',20,MUTED)
    submit(canvas,100)
def smooth(t):return t*t*(3.-2.*t)
def sweep():
    s.match(29995);s.offset=np.zeros(2)
    for i in range(528):
        u=i/527.
        a=-18.+360.*(.41*u+.59*smooth(u))
        e=5.8+8.*math.sin(math.pi*u)**2+8.*math.sin(4*math.pi*u)
        h=smooth(min(1.,max(0.,(u-.177)/.301)))*smooth(min(1.,max(0.,(1.-u)/.268)))
        target=np.array([2.12,.92,-4.02])+h*np.array([-2.,-8.,4.2])
        cam=orbit(a,e,122.+h*28.,target,1510.-h*241.)
        frame=Image.fromarray(s.render(cam,ss=4))
        submit(header(frame,('AZ  %+04d'%round(a))+'   /   360','乘员    /    连续环绕','镜头绕着同一位乘员移动，人物保持原姿势。后脑、背面与被遮挡的区域含推测建模。','02'))
        if i%72==0:print('orbit',i,round(time.monotonic()-t0,2),flush=True)
def clay():
    for i in range(144):
        t=i/143.
        a=-18+102*smooth(t)
        im=Image.fromarray(s.render(orbit(a,6.,122.,(2.12,.92,-4.02),1510.),4,True))
        submit(header(im,'SURFACE    /    CLAY','关闭材质    /    检查几何','关闭脸部、头发与衣服的颜色贴图。轮廓、耳机和头发的形状由三维网格保留。','03'))
def seated():
    s.match(29791);s.offset=np.zeros(2)
    for i in range(168):
        t=i/167.
        a=58.-87.*smooth(t)
        u=smooth(t)
        cam=orbit(a,6.1,197.+79.*u,(0.,-16.-30.5*u,5.63),1294.-423.*u)
        im=Image.fromarray(s.render(cam,4))
        submit(header(im,'RIDER    /    01','从半身到全身','切换到另一个头部姿势。手、乘员服、花束和座椅均为独立模型。','04'))
    submit(header(im,'RIDER    /    01','从半身到全身','切换到另一个头部姿势。手、乘员服、花束和座椅均为独立模型。','04'),28)
t0=time.monotonic()
try:
    pair(29995);pair(30195);sweep();clay();seated()
finally:
    proc.stdin.close();ret=proc.wait()
if ret:raise RuntimeError(ret)
shutil.copyfile(temp,out)
print(out,out.stat().st_size,time.monotonic()-t0)

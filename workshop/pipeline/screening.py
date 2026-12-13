"""Render the playable camera with and without the local image layer.
The two-ups are simultaneous native renders. All motion uses the controller.
"""
from pathlib import Path
import math,sys,os,time,subprocess as sp
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg as ff
from scene import Stage
from meshbank import prepare
from operator_view import Controls,clock
from vault import number
import cut
root=Path(__file__).resolve().parents[1]
output=Path(sys.argv[1]) if len(sys.argv)>1 else root/'proof'/'reel.mp4'
output.parent.mkdir(exist_ok=True,parents=True)
temp=Path(os.environ.get('RUHUA_LAB',output.parent))/'render-draft.mp4'
rate=48
def font(n,mono=False):
    return ImageFont.truetype('consolab.ttf' if mono else 'msyhbd.ttc',n)
small,big,tech,digits=font(21),font(31),font(22,True),font(24,True)
dark=(7,15,21);mint=(142,237,215);white=(241,245,245);smoke=(162,180,184);amber=(242,197,146)
s=Stage(1920,1080);service=s.enable_film()
prepare(s)
s.display=True;s.refine_index=None;s.shutter=0.
c=Controls()
t0=time.monotonic()
proc=sp.Popen([ff.get_ffmpeg_exe(),'-hide_banner','-nostdin','-v','error','-y','-f','rawvideo',
          '-s','1920x1080','-pix_fmt','rgb24','-r',str(rate),'-i','-','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
          '-c:v','libx264','-threads','5','-crf','15','-preset','veryfast','-colorspace','bt709','-color_primaries','bt709',
          '-color_trc','bt709','-movflags','+faststart',str(temp)],stdin=sp.PIPE,creationflags=0x08000000)
def submit(frame):
    proc.stdin.write(frame.tobytes())
def draw(samples=5):
    s.free=c.view();service.select(s,c)
    s.render(c.t,samples)
    return Image.fromarray(s.out.read())
def two_up():
    c.showcase(28045)
    for i in range(82):
        c.seek((28045+i)/24.)
        t=clock(c.t)
        view=draw(8)
        assert s.contribution==0.
        ref=service.vault.get(28045+i)[0][:,:,::-1]
        canvas=Image.new('RGB',(1920,1080),dark)
        d=ImageDraw.Draw(canvas)
        for y,src,label,col,txt in [(4,Image.fromarray(ref),'原片',amber,'本地片源'),
                          (544,view.crop((0,194,1920,886)),'实体三维',mint,'整帧投影已关')]:
            canvas.paste(src.resize((1476,532),Image.Resampling.LANCZOS),(222,y))
            d.rectangle((40,y+47,70,y+51),col)
            d.text((40,y+70),label,font=big,fill=white)
            d.text((40,y+121),txt,font=small,fill=col)
        d.text((1735,54),'01 / 03',font=digits,fill=mint)
        d.text((1735,97),'升空',font=big,fill=white)
        d.text((1735,155),t,font=digits,fill=smoke)
        d.text((1735,593),'SEV-07',font=digits,fill=mint)
        d.text((1735,635),'同机位',font=big,fill=white)
        d.text((1735,693),'24 FPS',font=digits,fill=smoke)
        for k in range(2):submit(canvas)
        if i%30==0:print('A',i,round(time.monotonic()-t0,1),flush=True)
def slate(im,n,title,desc,tc):
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1919,78),dark)
    d.rectangle((0,1000,1919,1079),dark)
    d.text((50,40),n+' / 03',font=digits,fill=mint,anchor='lm')
    d.text((187,38),title,font=big,fill=white,anchor='lm')
    d.text((1862,39),tc,font=digits,fill=smoke,anchor='rm')
    d.text((50,1038),desc,font=small,fill=white,anchor='lm')
    d.text((1861,1038),'RUHUA    /    07',font=digits,fill=mint,anchor='rm')
    return im
def orbit():
    c.showcase()
    c.mouse(800,450,True,True)
    count=rate*9
    for i in range(count):
        u=i/(count-1)
        x=u-math.sin(2.*math.pi*u)/(2.*math.pi)
        rot=2*math.pi*x
        c.mouse(800-rot/.004,450+(.647*math.sin(rot)**2+.236*math.sin(rot))/.004,False)
        im=draw(6)
        assert s.contribution==0.
        submit(slate(im,'02','接管镜头   /   07 号舱','时间暂停，绕舱一周。整帧投影已关，舱顶、背面和遮挡区域含推测建模。',clock(c.t)))
        if i%96==0:print('B',i,round(time.monotonic()-t0,1),flush=True)
def passengers():
    count=rate*5
    c.showcase(28032)
    for i in range(count):
        u=i/(count-1)
        c.director();c.take()
        angle=.036*math.sin(2.*math.pi*u)
        c.mouse(800,450,True,True)
        c.mouse(800+angle/(.004*.099),450,False)
        im=draw(1)
        assert s.contribution>.97
        submit(slate(im,'03','乘员舱   /   小范围视差','原片表演投影到深度网格，叠加面部深度。镜头左右环绕，观察左侧前景与三排座椅的相对移动。',clock(c.t)))
        if i%96==0:print('C',i,round(time.monotonic()-t0,1),flush=True)
    for i in range(29):
        c.showcase(28016+i)
        im=draw(1)
        slate(im,'03','乘员舱   /   恢复播放','回到原机位，以每秒 24 帧重放这一镜。',clock(c.t))
        for j in range(2):submit(im)
try:
    two_up()
    orbit()
    passengers()
finally:
    proc.stdin.close()
    status=proc.wait()
    service.close()
if status:raise RuntimeError(status)
import shutil
shutil.copyfile(temp,output)
print(output,output.stat().st_size,time.monotonic()-t0)

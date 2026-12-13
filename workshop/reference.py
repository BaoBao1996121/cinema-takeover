"""Show a frozen frame of the user's own local copy above the matching 3D viewport."""
import subprocess,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import numpy as np
import imageio_ffmpeg as ff
@lru_cache(maxsize=5)
def original(frame):
    path=os.getenv('SEV_MOVIE')
    if not path:return None
    cmd=[ff.get_ffmpeg_exe(),'-loglevel','error','-ss','%.7f'%(frame/24.),'-i',path,'-an','-frames:v','1','-vf','scale=1920:804:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','-']
    try:r=subprocess.run(cmd,capture_output=True,timeout=12,creationflags=0x8000000)
    except Exception:return None
    if r.returncode or len(r.stdout)!=1920*804*3:return None
    return Image.frombytes('RGB',(1920,804),r.stdout).crop((0,56,1920,748))
def stack(image,t,mode):
    width,height=image.size
    out=Image.new('RGB',(1920,1080),(5,10,14));d=ImageDraw.Draw(out)
    ffnt=ImageFont.truetype('msyhbd.ttc',23);sf=ImageFont.truetype('msyh.ttc',19)
    n=round(t*24)
    a=original(n)
    if a:out.paste(a.resize((1464,528),Image.Resampling.LANCZOS),(228,8))
    else:d.text((960,270),'未找到本地原片。请设置 SEV_MOVIE 环境变量后重启。',font=ffnt,fill='white',anchor='mm')
    h=width*692/1920
    b=image.crop((0,round((height-h)/2),width,round((height+h)/2)))
    out.paste(b.resize((1464,528),Image.Resampling.LANCZOS),(228,544))
    for y,s,label,color in [(8,'电影原片','本地视频帧','#ebc09b'),(544,'三维重建','参考机位' if mode==10 else '当前机位','#85ecda')]:
        d.rectangle((33,y+18,38,y+43),fill=color)
        d.text((56,y+14),s,font=ffnt,fill='white')
        d.text((55,y+57),label,font=sf,fill=color)
        d.text((55,y+100),'%02d:%02d:%02d'%(n//1440,(n//24)%60,n%24),font=sf,fill='#a3b9c7')
    d.text((1726,26),'V    返回现场',font=sf,fill='white')
    d.text((1726,66),'C    参考机位',font=sf,fill='white')
    d.text((1726,106),'空格  继续播放',font=sf,fill='white')
    return np.ascontiguousarray(out.resize((width,height),Image.Resampling.LANCZOS))[::-1].copy()

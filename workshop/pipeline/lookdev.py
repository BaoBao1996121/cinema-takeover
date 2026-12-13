"""Deterministic studio renders of the live GL assets, no film texture stream."""
from pathlib import Path
import sys,os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from portrait import Portrait,orbit,ASSETS,ROOT
WHITE='#F5F5EE';MUTED='#A2B0B7';NUM='#C4DBE0';MINT='#7DE0CF';BRONZE='#EBB988';PAPER='#0B141A'
def font(n,kind='c'):
    return ImageFont.truetype({'mono':'consolab.ttf','c':'msyhbd.ttc','m':'msyh.ttc'}[kind],n)
def text(d,x,y,s,size=22,color=WHITE,k='c',a='lm'):
    d.text((x,y),s,font=font(size,k),fill=color,anchor=a)
def tag(d,w,title,subtitle):
    d.rectangle([38,34,43,82],fill=MINT)
    text(d,62,57,title,34)
    text(d,w-40,60,subtitle,21,NUM,'m','rm')
def proof(base):
    w,h=640,692
    s=Portrait(w,h)
    a=Image.new('RGB',(w*3+12,h+216),PAPER);d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    同一个头部，三个机位','15 帧拟合脸形    ·    静态表情    ·    运行时无影片投影')
    for i,(angle,title) in enumerate([(-31,'左前方'),(15,'右前方'),(90,'正侧面')]):
        eye=orbit(angle,5.,101.,(0.,3.65,-3.94),3410.)
        px=s.render(eye,ss=15)
        x=(w+6)*i
        a.paste(Image.fromarray(px),(x,105))
        text(d,x+40,h+151,title,28)
        text(d,x+w-40,h+151,f'{angle:+d}°',26,MINT,'mono','rm')
    text(d,40,h+189,'五官和部分头发沿用片源局部纹理，后脑与未见区域依据轮廓补建。',19,MUTED,'m')
    a.save(base/'01-同一个头部.jpg',quality=97,subsampling=0)
    print(base/'01-同一个头部.jpg')
def structural(base):
    s=Portrait(640,646)
    a=Image.new('RGB',(1932,1515),PAPER);d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    模型检查','上排为材质模式    ·    下排为同机位的无贴图模型')
    for i,n in enumerate([-44,64,157]):
        for mode in [0,1]:
            px=s.render(orbit(n,5.,97.,(0.,3.43,-3.58),3020.),9,diagnostic=bool(mode))
            a.paste(Image.fromarray(px),((646*i),105+652*mode))
        text(d,320+i*646,1458,f'{n:+d}°',28,MINT,'mono','mm')
    a.save(base/'02-材质与白模.jpg',quality=97,subsampling=0)
if __name__=='__main__':
    base=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'人物验证'
    base.mkdir(exist_ok=True,parents=True)
    proof(base);structural(base)

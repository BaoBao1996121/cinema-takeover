"""Capture a contact sheet and check for occluded cameras and invalid poses."""
import os,time,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import scene,world as W
def sheet(stage,lst,dest='audit',width=388,cols=3,ss=2,folder=Path('../proof')):
    folder.mkdir(exist_ok=True)
    h=round(width*stage.h/stage.w)
    a=Image.new('RGB',(width*cols,((len(lst)+cols-1)//cols)*(h+20)),(10,13,16));d=ImageDraw.Draw(a)
    font=ImageFont.truetype('consola.ttf',14)
    stage.shutter=0
    for i,(t,m) in enumerate(lst):
        if callable(m):stage.free=m(t)
        elif isinstance(m,int):stage.free=W.camera_view(t,m)
        else:stage.free=m
        pix=stage.render(t,ss)
        xy=(i%cols*width,(i//cols)*(h+20))
        a.paste(Image.fromarray(pix).resize((width,h),Image.Resampling.LANCZOS),xy)
        d.text((xy[0]+6,xy[1]+h+2),'%02d:%02d.%02d   %s   Y=%.0f, SD=%.0f'%(t//60,int(t)%60,round((t%1)*24),str(m if isinstance(m,int) else i),pix.mean(),pix.std()),font=font,fill=(199,229,222))
    a.save(folder/(dest+'.jpg'),quality=94)
if __name__=='__main__':
    stage=scene.Stage(1280,720)
    print('modules',stage.bay,stage.harbor,stage.highships,flush=True)
    sheet(stage,[(1146,11),(1165.9,12),(1168.5,7),(1360,12),(1532,5),(1638.6,1),(1676,3),(1678.25,3),(1678.25,4),(2010.6,5),(2035,6),(2034.8,W.director)],'wide')

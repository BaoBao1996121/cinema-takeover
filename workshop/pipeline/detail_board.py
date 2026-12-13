"""Generate a side-by-side render from two real builds and the supplied source."""
from pathlib import Path
import sys,os
CONTROL='--control' in sys.argv
if CONTROL:sys.path.insert(0,str(Path(sys.argv[sys.argv.index('--control')+1]).resolve()))
from lookdev import *
from acting import Take
from PIL import Image,ImageDraw
import cv2,numpy as np
W,H=480,419
SETUP=[(29735,(1195.,355.,260.),32.),(30100,(807.,250.,281.),-34.),(30129,(821.,248.,287.),-34.)]
def build(base):
    s=Portrait(W,H,True,True)
    t=Take()
    if not CONTROL:
        from capture_detail import boxes
        from facial import STUDIO
        canvas=Image.new('RGB',(W*4+6*3+48,H*3+12+238),PAPER)
        d=ImageDraw.Draw(canvas)
        tag(d,canvas.width,'入画    /    眼神、口型与肤色','同一表演时刻    ·    说话、低头、抬眼    ·    实机渲染')
        for j,(cap,col) in enumerate([('片源参考',BRONZE),('上一版  /  固定肤色',MUTED),('本次  /  动态细节',MINT),('本次  /  移动机位',MINT)]):
            text(d,34+j*(W+6),122,cap,24,col)
    for i,(n,crop,angle) in enumerate(SETUP):
        t.apply(s,n)
        frame=Image.fromarray(s.render(t.matched(s,crop),ss=6))
        if CONTROL:
            frame.save(base/f'before{n}.png')
            continue
        x,y,w=boxes(n)
        pic=cv2.imread(str(STUDIO/'detail'/f'{n}.png'),cv2.IMREAD_COLOR)
        grid=np.indices((H,W),np.float32).transpose(1,2,0)[:,:,::-1]
        coords=(grid-[.5*W-.5,.5*H-.5])*crop[2]/W
        ref=cv2.remap(pic,np.float32((coords+crop[:2])*2.-[x,y]+.5),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        view=t.face_cam(s,angle,3.25,26.1,focus=(0.,-.428,-2.279))
        side=Image.fromarray(s.render(view,ss=6))
        for j, im in enumerate([Image.fromarray(ref[:,:,::-1]),Image.open(base/f'before{n}.png'),frame,side]):
            canvas.paste(im,(24+j*(W+6),151+i*(H+6)))
    if not CONTROL:
        text(d,38,canvas.height-45,'动态细节取自原片可见的皮肤和五官，贴合在活动的三维表面。换机位时仍用同一组数据。遮挡处与背面为推断。',22,NUM,'m')
        dest=Path(sys.argv[2])
        canvas.save(dest,quality=98,subsampling=0)
        print(dest)
if __name__=='__main__':build(Path(sys.argv[1]))

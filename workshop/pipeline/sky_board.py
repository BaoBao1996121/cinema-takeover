"""Render comparison and off-axis views through the real-time exterior.
Source imagery is read separately and pasted to the left only.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw
from lookdev import text,tag,PAPER,MINT,BRONZE,MUTED
from cutlist import Edit
from vault import Vault
from skyride import Expanse
from gantry import camera

def board(to,ss=6,pier=False):
    to.mkdir(exist_ok=True,parents=True)
    edit=Edit('outside')
    s=Expanse(1920,692)
    w=922;h=round(w*692/1920)
    def tile(im):return Image.fromarray(im[:,:,:3]).resize((w,h),Image.Resampling.LANCZOS)
    def save(im,name):im.save(to/name,quality=96,subsampling=0)
    samples=[(27965,'沿缆索看向上方'),(28009,'减速时的火星'),(28112,'07 号舱'),(28211,'加速与尾流'),
        (28297,'俯视海湾'),(28319,'擦过镜头'),(28380,'穿过上方桁架')]
    title='空中四镜'
    if pier:
        samples=[(28381,'02 号舱'),(28455,'横移与人群'),(29071,'待发'),(29106,'离架'),
            (29128,'加速'),(29158,'越过塔身'),(29184,'升空')]
        title='港区两镜'
    a=Image.new('RGB',(2*w+84,151+len(samples)*(h+45)+55),PAPER)
    d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    '+title+'同帧对照','原机位     ·     24 帧 / 秒     ·     35.25 秒')
    text(d,38,120,'片源参考',23,BRONZE)
    text(d,w+46,120,'三维实机渲染',23,MINT)
    v=Vault()
    try:
        for j,(n,name) in enumerate(samples):
            k=edit.cue(edit.locate(n)).shot
            cam=s.at(k,n)
            right=tile(s.render(cam,ss,shutter=.46))
            left=tile(v.decode(n)[0][:,:,::-1])
            y=149+j*(h+45)
            a.paste(left,(38,y));a.paste(right,(w+46,y))
            text(d,38,y+h+21,f'第 {k:02d} 镜    /    {name}',19)
            text(d,a.width-38,y+h+20,'#'+str(n),18,MUTED,'mono','rm')
    finally:v.close()
    text(d,38,a.height-32,f'右侧使用三维模型、局部材质和体积效果。截帧每像素 {ss} 次采样，未叠放整帧电影。',19,MUTED,'m')
    save(a,'05-港区两镜同帧.jpg' if pier else '03-空中四镜同帧.jpg')
    a=Image.new('RGB',(2*w+84,121+3*(h+61)+63),PAPER)
    d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    '+('走入发射场' if pier else '绕行 07 号舱'),'同一时刻    ·    6 个机位    ·    仅三维渲染')
    n=28424 if pier else 28242
    cam=s.at(15 if pier else 12,n)
    poses=[('电影机位',None),('左前方俯看',(-24.,-8.,66.,678.)),('转到舱体侧面',(69.,-26.,76.,720.)),
           ('逆光看舱背',(144.,16.,87.,774.)),('从下方仰看桁架',(39.,76.,81.,648.)),('从后上方看舱顶编号',(-158.,-27.,91.,830.))]
    if pier:
        poses=[('电影机位',None),('从道路另一侧看向舱体',(24.,-7.,61.,654.)),('控制塔上方',(40.,-36.,61.,630.)),
            ('机库前的车辆',(-7.,-6.,33.,670.,0.,-25.,-.96)),('沿通道看登舱口',(-64.,-6.,14.,589.,-5.,-21.,-.1)),
            ('从空中看港区',(-14.,-61.,114.,680.,0.,-21.,0.))]
    for j,(name,p) in enumerate(poses):
        if p:
            az,el,dist,lens,*target=p
            cam=camera([az,el,0.,dist,960.,402.,lens],np.array(target if target else [0.,0.,0.]))
        texture=s.render(cam,ss,film=not p,shutter=.42 if not p else 0.)
        x=38+(j%2)*(w+8)
        y=116+(j//2)*(h+61)
        a.paste(tile(texture),(x,y))
        text(d,x,y+h+28,name,22,MINT if j else BRONZE)
        text(d,x+w-5,y+h+29,'#'+str(n),18,MUTED,'mono','rm')
    text(d,38,a.height-37,'遮挡区和远景依据可见部分补建。切换视角时使用同一套场景、物体位置和事件时钟。',20,MUTED,'m')
    save(a,'06-港区自由机位.jpg' if pier else '04-绕行07号舱.jpg')
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--port',action='store_true')
    ap.add_argument('--samples',type=int,default=6)
    ap.add_argument('--out',type=Path,default=ROOT.parent/'入画检查')
    args=ap.parse_args()
    board(args.out,args.samples,args.port)

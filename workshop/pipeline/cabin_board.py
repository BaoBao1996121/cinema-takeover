"""QA plates. Only the left column in the comparison opens the source cache."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw
from cabin import Cabin,orbit
from lookdev import text,tag,PAPER,MINT,BRONZE,MUTED
from cutlist import Edit
from vault import Vault

def render(to,ss=6):
    to.mkdir(exist_ok=True,parents=True)
    film=Edit('inside')
    s=Cabin(1920,692)
    w=922;h=round(w*692/1920)
    def shot(n):
        return film.cue(film.locate(n)).shot
    def tile(im):
        return Image.fromarray(im).resize((w,h),Image.Resampling.LANCZOS)
    def save(im,name):
        im.save(to/name,quality=97,subsampling=0)
    a=Image.new('RGB',(2*w+84,151+6*(h+45)+55),PAPER)
    d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    舱内六组同帧对照','24 帧 / 秒     ·     原机位     ·     3D 实机')
    text(d,38,120,'片源参考',23,BRONZE)
    text(d,w+46,120,'独立渲染',23,MINT)
    v=Vault()
    try:
        for j,n in enumerate([29791,29995,30069,30107,30156,30191]):
            k=shot(n)
            cam,offset=s.at(k,n)
            texture=s.render(cam,offset,ss=ss)
            left=tile(v.decode(n)[0][:,:,::-1])
            right=tile(texture)
            y=149+j*(h+45)
            a.paste(left,(38,y));a.paste(right,(w+46,y))
            text(d,38,y+h+21,f'第 {k:02d} 镜    /    {film.by_shot[k].title}',19)
            text(d,a.width-38,y+h+20,'#'+str(n),18,MUTED,'mono','rm')
    finally:v.close()
    text(d,38,a.height-32,'右侧使用三维模型、动作及局部采样材质。未叠加整帧影片、字幕或片中文字。',19,MUTED,'m')
    save(a,'01-舱内六镜同帧.jpg')
    a=Image.new('RGB',(2*w+84,121+3*(h+61)+63),PAPER)
    d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    走进乘员舱','同一时刻    ·    6 个机位    ·    仅三维渲染')
    n=30156
    cam,offset=s.at(shot(n),n)
    poses=[('电影机位',None),('从座位看向过道',(30.,9.,240.,363.,(-22.,-23.,10.))),
           ('走近花束',(-22.,18.,106.,144.,(2.,-27.,22.))),('转向正在说话的乘员',(45.,17.,130.,141.,(100.,-14.,14.))),
           ('从另一排看向舷窗',(-36.,8.,118.,145.,(-174.,-11.,10.))),('绕至头枕后方',(163.,23.,138.,223.,(0.,1.,17.)))]
    for j,(name,p) in enumerate(poses):
        if p:
            az,el,dist,span,target=p
            cam=orbit(az,el,dist,np.array(target),1000.*dist/span)
            offset=np.zeros(2)
            s.dof=.31
        texture=s.render(cam,offset,ss=ss,focus=dist if p else None)
        x=38+(j%2)*(w+8)
        y=116+(j//2)*(h+61)
        a.paste(tile(texture),(x,y))
        text(d,x,y+h+28,name,22,MINT if j else BRONZE)
        text(d,x+w-5,y+h+29,'#'+str(n),18,MUTED,'mono','rm')
    text(d,38,a.height-37,'背面、舱壁与视线外的部分姿势包含推断。可暂停后切换自由视角，绕到座椅另一边查看。',20,MUTED,'m')
    save(a,'02-过道与座位.jpg')

if __name__=='__main__':
    render(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'入画检查')

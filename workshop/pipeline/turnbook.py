"""Same-instant portraits on the stage. Only reference tiles open the film.
The sequence of new angles is a contact sheet of independent 3D renders.
"""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from cabin import Cabin,orbit
from cutlist import Edit
from vault import Vault
from lookdev import tag,text,MINT,MUTED,PAPER,BRONZE
from projectionist import Programme,Stages
from screening_cut import advance,prior

PEOPLE=[
 (4,30103,'眼镜乘员','浅色侧分 · 推短两侧',(304,224,326)),
 (1,29995,'捧花乘员','斜刘海 · 耳机',(869,253,514)),
 (2,30156,'红衣乘员','短寸 · 发际线',(1187,234,472)),
 (3,30187,'左侧乘员','紧卷发 · 轮廓',(563,211,352))]
PICKS=[27978,28009,28074,28112,28189,28211,28297,28329,28380,28381,28434,28455,29072,29106,29131,29158,29183,
       29791,29839,29898,29995,30035,30057,30069,30091,30107,30136,30150,30156,30185,30206]
def savejpg(im,out,q=95):im.save(out,quality=q,subsampling=0)
def square(im,x,y,w):
    x=max(0,min(im.width-w,x-w//2));y=max(0,min(im.height-w,y-w//2))
    return im.crop((x,y,x+w,y+w))
def yawcam(actor,angle):
    # Angles are relative to the performer's own head rather than the rail.
    M=actor['root']@actor['head']
    R=M[:3,:3]/actor['scale']
    pt=M[:3,:3]@np.array([0.,3.74,-2.21])+M[:3,3]
    arm=48. if actor['id']==2 else 57.
    dist=arm*actor['scale']
    a,b,c,d,f=orbit(angle,4.,dist,(0.,0.,0.),1000.*arm/98.)
    return (pt+R@a,R@b,R@c,R@d,f),dist-6.3
def portrait(dest,coarse=False):
    out=dest/'angles';out.mkdir(exist_ok=True,parents=True)
    v=Vault();ed=Edit('inside')
    stage=Cabin(1920,692);side=340
    sheet=Image.new('RGB',(side*5+94,side*4+398),PAPER)
    d=ImageDraw.Draw(sheet);tag(d,sheet.width,'入画    /    发型与侧脸','同帧换位    ·    乘员舱内实机渲染')
    people=[]
    angles=[-54,0,54] if coarse else list(range(-63,64,3))
    heads=['片源参考','电影机位','转到 −54°','正面观察','转到 +54°']
    for i,h in enumerate(heads):text(d,32+(side+7)*i,124,h,20,BRONZE if not i else MINT)
    try:
        for j,(seat,n,role,note,bbox) in enumerate(PEOPLE):
            k=ed.cue(ed.locate(n)).shot
            cam=stage.at(k,n);stage.dof=1.
            orig=square(Image.fromarray(v.decode(n)[0][:,:,::-1]),*bbox)
            main=square(Image.fromarray(stage.render(*cam,ss=5)),*bbox)
            tiles=[orig,main]
            savejpg(orig,out/f'{seat}ref.jpg',97);savejpg(main,out/f'{seat}main.jpg',97)
            stage.dof=.218
            for idx,deg in enumerate(angles):
                lens,focus=yawcam(stage.flow.marks[seat],deg)
                rgb=stage.render(lens,np.zeros(2),ss=4 if not coarse else 2,focus=focus)
                pic=square(Image.fromarray(rgb),960,346,692)
                savejpg(pic,out/f'{seat}_{idx:02}.jpg',93)
                if deg in (-54,0,54):tiles.append(pic)
            y=151+j*(side+51)
            for i,a in enumerate(tiles):
                sheet.paste(a.resize((side,side),Image.Resampling.LANCZOS),(32+i*(side+7),y))
            text(d,32,y+side+22,role+'    /    '+note,19)
            text(d,sheet.width-33,y+side+22,f'#{n}   ·   {ed.locate(n)/24+502/24:.2f} s',17,MUTED,'mono','rm')
            people.append(dict(seat=seat,n=n,role=role,note=note,frame=Edit('extended').locate(n)))
            print('portrait',seat,flush=True)
    finally:v.close()
    text(d,32,sheet.height-31,'右三列绕同一个三维人物换位。角度以头部朝向为基准。原片焦外、遮挡与背面细节有推断。',18,MUTED)
    savejpg(sheet,dest/'07-发型与侧脸.jpg',96)
    (dest/'people.js').write_text('window.people='+json.dumps(dict(cast=people,angles=angles),ensure_ascii=False)+';\n','utf8')
def comparison(dest):
    # The player renders the view, the clay pass and the new vantage.
    # Only afterwards is a separate still decoded for the reference.
    out=dest/'stills';out.mkdir(exist_ok=True,parents=True)
    v=Vault();stages=Stages(1920)
    s=Programme(stages);s.hud=False;s.suspend()
    ed=stages.edit;data=[]
    try:
        for n in PICKS:
            f=ed.locate(n)
            if s.free:s.rail()
            s.jump(f)
            assert s.source==n
            cue=ed.cue(f)
            savejpg(Image.fromarray(s.render(ss=6,display=False)),out/f'{n}main.jpg',97)
            s.key(86)
            savejpg(Image.fromarray(s.render(ss=3,display=False)),out/f'{n}clay.jpg',94)
            s.key(86)
            s.jump(cue.at);prior(s)
            for j in range(1,f-cue.at+1):
                s.jump(cue.at+j)
                advance(s,(j-1)/(cue.length-1),j/(cue.length-1))
            assert s.free and s.source==n
            savejpg(Image.fromarray(s.render(ss=4,display=False)),out/f'{n}roam.jpg',96)
            src=Image.fromarray(v.decode(n)[0][:,:,::-1])
            savejpg(src,out/f'{n}ref.jpg',97)
            data.append(dict(n=n,f=f,k=cue.shot,title=cue.title,at=cue.at))
        (dest/'cuts.js').write_text('window.cuts='+json.dumps(data,ensure_ascii=False)+';\n','utf8')
    finally:v.close();stages.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('dest',type=Path)
    p.add_argument('--draft',action='store_true')
    p.add_argument('--frames',action='store_true')
    a=p.parse_args()
    if a.frames:comparison(a.dest)
    else:portrait(a.dest,a.draft)

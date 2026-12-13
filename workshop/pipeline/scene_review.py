"""Render a photographed pose, independent views and neutral geometry for sign-off."""
from pathlib import Path
import sys,os,math,json
import numpy as np
from PIL import Image,ImageDraw
from lookdev import tag,text,MINT,WHITE,MUTED,BRONZE,PAPER
from proof import BASE
from vault import Vault
import gantry as G
from liftworld import resources,Launch
target=Path(sys.argv[1]) if len(sys.argv)>1 else BASE.parent/'场景验证'
target.mkdir(parents=True,exist_ok=True)
def put(im,id):
    im.save(target/(id+'.jpg'),quality=97,subsampling=0)
def pic(s,r,n,maquette=False,angle=None,car=7):
    s.free=G.framing(n/24.) if angle is None else G.camera([angle[0],angle[1],0.,angle[2],960.,402.,angle[3]])
    s.maquette=maquette
    im=Image.fromarray(r.render(s,n/24.,car,12))
    return im
def gate(im):return im.crop((0,194,1920,886))
def render():
    s=resources(1920,1080);r=Launch(s)
    n=28119
    fore=gate(pic(s,r,n))
    gray=gate(pic(s,r,n,True))
    rear=pic(s,r,n,False,(136,-20,61,673))
    low=pic(s,r,n,True,(-31,21,63,648))
    put(rear,'03-绕到舱后');put(gray,'04-同机位白模')
    vault=Vault()
    ref=Image.fromarray(vault.decode(n)[0][:,:,::-1]);vault.close()
    a=Image.new('RGB',(1504,1294),PAPER);d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    07 号舱外景','第 10 镜     ·     00∶19∶31  +  15 帧')
    for j,(im,name,desc) in enumerate([(ref,'01    片源','原机位参考'),(fore,'02    实机','独立建模    ·    局部材质取样    ·    关闭整帧投影')]):
        y=100+j*578
        a.paste(im.resize((1440,519),Image.Resampling.LANCZOS),(32,y))
        text(d,34,y+544,name,21,BRONZE if j==0 else MINT)
        text(d,1468,y+544,desc,18,MUTED,'m','rm')
    text(d,34,1261,'可对比舱号、窗框、左右导向架与底部桁架。云层、尾流和天空反光仍有差异。',18,WHITE,'m')
    put(a,'01-外景同帧对照')
    a=Image.new('RGB',(1622,1168),PAPER);d=ImageDraw.Draw(a)
    tag(d,a.width,'入画    /    同一个舱体','07     ·     三维结构检查')
    for j,(im,name,desc) in enumerate([(fore,'原机位','关闭整帧投影'),(gray,'同机位白模','舱体去材质，关闭尾流'),(rear,'右后方俯视','舱顶与背板含推断结构'),(low,'左前方仰视白模','检查底板与导向架')]):
        x=32+j%2*782;y=103+j//2*497
        if im.height<1080:
            im=pic(s,r,n,j==1)
        a.paste(im.resize((776,437),Image.Resampling.LANCZOS),(x,y))
        text(d,x+2,y+461,name,21,MINT)
        text(d,x+772,y+462,desc,17,MUTED,'m','rm')
    count=len(np.load(BASE/'asset'/'car07.npz')['verts'])//3
    total=len(json.loads((BASE/'asset'/'car07.json').read_text()))
    text(d,34,1124,f'舱体网格分 {total} 组，共 {count:,} 个三角形。缆索独立建模，云层与光照实时计算。',20,WHITE,'m')
    put(a,'02-舱体与白模')
    print(count,total,flush=True)
if __name__=='__main__':render()

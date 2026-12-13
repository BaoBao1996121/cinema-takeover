"""A single-file offline viewer. All viewpoints use the 1920 × 692 active gate."""
import os,sys,json,base64,io
from pathlib import Path
from PIL import Image
from proof import BASE,FRAMES,image
from portrait import Portrait
lab=Path(os.environ['RUHUA_LAB'])
out=Path(sys.argv[1]) if len(sys.argv)>1 else BASE.parent/'首轮验证'/'实机对照.html'
out.parent.mkdir(exist_ok=True,parents=True)
frames=[];pics={}
def embed(k,im):
    if isinstance(im,(str,Path)):im=Image.open(im)
    assert im.size[0]==1920 and im.size[1] in (692,804,1080),im.size
    top=(im.height-692)//2
    if top:im=im.crop((0,top,1920,top+692))
    buf=io.BytesIO()
    im.save(buf,'WEBP',quality=97,method=4)
    pics[k]='data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()
    return k
def shot(tab,n,title,intro,explain,views,zoom):
    left=embed(f'view{n}',Image.fromarray(image(n,1920)))
    tc='%02d:%02d:%02d'%(n//1440,n//24%60,n%24)
    versions=[]
    for j,(label,desc,pic) in enumerate(views):
        versions.append({'file':embed(f'gl{n}_{j}',pic),'label':label,'info':desc})
    frames.append(dict(tab=tab,frame=n,time=tc,title=title,intro=intro,explain=explain,left=left,versions=versions,x=zoom[0],y=zoom[1],mag=zoom[2]))
s=Portrait(1920,692,True)
for tab,n,title,intro,explain,zoom in [
 ('乘员近景',29995,'乘员 · 近景','拖动竖线，观察眼睛、发际线、下巴和衣领的衔接。','这一帧提供了主要面部纹理。可以切到白模分辨脸形和肤色各自起到的作用。背景保持中性，便于看轮廓。',(44,44,1.98)),
 ('乘员侧面',30195,'乘员 · 侧身','换到另一个机位和头部姿势，检查鼻尖、耳机和肩架。','这一镜为建模提供了侧脸线索。三维人保持同一个静态表情，原片中张嘴、眼神和旁人尚未在这个版本重现。',(43,42,2.49)),
 ('全景',29791,'乘员 · 全景','留意乘员的整体比例，以及花束、手、座椅和肩架之间的位置。','当前重建了中间这位乘员。手指、服装细节和被花束挡住的身体含推断，花束的高度及头部姿态仍有偏差。',(45,48,2.11))]:
    cam=s.match(n)
    views=[('三维材质','独立人物模型，关闭整帧投影。脸和局部服装使用从本地片源取样的材质，光照与模型分开计算。',Image.fromarray(s.render(cam,9))),
           ('无贴图白模','同一机位、同一网格，所有表面换成灰色。发丝、耳机、花瓣、肩架都可以从自由视角观察。',Image.fromarray(s.render(cam,7,True)))]
    shot(tab,n,title,intro,explain,views,zoom)
for n,tab,caption,key,zoom in [(28119,'07 近景','舱号与窗框',('one','baseline'),(50,50,2.05)),(28085,'升空','舱顶与喷流',('aira','airb'),(53,46,2.12)),(28108,'中间帧','飞行中的舱体',(),(52,49,1.95))]:
    views=[('三维材质','使用重新建模的 07 号舱和局部材质图集，关闭整帧投影。云层、尾流和光照由程序计算。',lab/f'n{n}.png')]
    if key:
        views.extend([('仅调机位','保留早期的舱体设计，只调整镜头。对比能看出机位对外轮廓和构图的影响。',lab/(key[0]+'.webp')),
                      ('初版','标定镜头与重建舱体之前的程序输出。',lab/(key[1]+'.webp'))])
    shot(tab,n,'07 号舱 · '+caption,'拖动竖线对照左右轮廓、导轨、舱门和底部桁架。','对齐基于可见结构上的标记点。背面与底部遮挡区域依据结构补全，轮廓、云层和反光仍有差异。',views,zoom)
html=Path(__file__).with_name('inspect.html').read_text(encoding='utf8').replace('__RESULT__',json.dumps(frames,ensure_ascii=False)).replace('__PHOTO__',json.dumps(pics))
out.write_text(html,encoding='utf8')
print(out,len(frames),len(pics),out.stat().st_size)

"""Source-time dialogue captions and a removable, typeset countdown.
The final 3D pass, snapshot and depth targets stay free of typography.
"""
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
from cutlist import FPS

# Half-open source intervals. Adjacent shots can share a cue.
CUES=(
 (28297,28302,'原地出工啊','They’re really rushing us.'),
 (28302,28332,'给不给加班费啊','Are we getting paid for overtime?'),
 (28384,28426,'二号电梯轿箱','Space Elevator Cabin 02'),
 (28426,28456,'紧急发射程序启动','emergency launch initiated.'),
 (29791,29801,'我啥也不知道','I also don’t have any idea.'),
 (29809,29854,'总控','Central Control,'),
 (29854,29873,'听到请回答','do you read me?'),
 (29884,29920,'总控','Central Control,'),
 (29995,30011,'总控','Central Control,'),
 (30011,30036,'听到请回答','can you hear me?'),
 (30147,30170,'同名同姓','Same name.'))
TIMECARD=(29829,29920)
LABELS=('无字幕','中文字幕','中英字幕')
WORDS=(540,576,840,116)
CLOCK=(88,270,760,268)
def index(n,mode,main=True):
    if not mode:return -1,False
    return next((j for j,(a,b,*_) in enumerate(CUES) if a<=n<b),-1),main and TIMECARD[0]<=n<TIMECARD[1]
@lru_cache(None)
def face(name,n):
    try:return ImageFont.truetype(name,n)
    except OSError:return ImageFont.truetype('msyh.ttc',n)
def words(j,mode):
    im=Image.new('RGBA',WORDS[2:])
    if j<0 or not mode:return im
    d=ImageDraw.Draw(im)
    a,b,zh,en=CUES[j]
    def text(y,s,font):
        d.text((420,y+1),s,font=font,anchor='mm',fill='#101114',stroke_width=3,stroke_fill=(9,11,16,108))
        d.text((420,y),s,font=font,anchor='mm',fill='#faf9f9',stroke_width=2,stroke_fill=(22,22,25,194))
    text(45 if mode==2 else 67,zh,face('msyhbd.ttc',32))
    if mode==2:text(87,en,face('arial.ttf',32))
    return im
def clock(mode=2):
    im=Image.new('RGBA',CLOCK[2:])
    d=ImageDraw.Draw(im)
    def block(box,s,f='msyhbd.ttc',rgb='#efedef'):
        ff=face(f,184)
        x,y,w,h=box
        a,b,c,e=ff.getbbox(s)
        tmp=Image.new('RGBA',(c-a+26,e-b+26))
        pen=ImageDraw.Draw(tmp)
        pen.text((13-a,13-b),s,font=ff,fill=rgb,stroke_width=5,stroke_fill=(25,23,29,141))
        pad_x=round(13*w/(c-a));pad_y=round(13*h/(e-b))
        tile=tmp.resize((w+2*pad_x,h+2*pad_y),Image.Resampling.LANCZOS)
        im.alpha_composite(tile,(x-CLOCK[0]-pad_x,y-CLOCK[1]-pad_y))
    block((108,296,382,55),'距空间站坠毁')
    block((371,374,121,55),'还剩')
    block((506,291,178,143),'35','arialnb.ttf','#f20d0b')
    block((699,374,122,55),'分钟')
    if mode==2:
        d.rectangle((344-CLOCK[0],370-CLOCK[1],350-CLOCK[0],520-CLOCK[1]),fill='#eb1912')
        block((371,451,440,26),'THE SPACE STATION CRASH','arial.ttf')
        block((371,494,238,26),'IN 35 MINUTES','arial.ttf')
    return im
class Cards:
    def __init__(self,convert=lambda x:x):
        self.words={(mode,j):convert(words(j,mode)) for j in range(len(CUES)) for mode in (1,2)}
        self.clock={mode:convert(clock(mode)) for mode in (1,2)}
        self.empty=convert(Image.new('RGBA',(1,1)))
    def at(self,n,mode,main=True):
        j,active=index(n,mode,main)
        return self.words.get((mode,j),self.empty),self.clock[mode] if active else self.empty,j>=0,active
    def burn(self,rgb,n,mode=2,main=True):
        sub,caption,a,b=self.at(n,mode,main)
        if a:rgb.paste(sub,WORDS[:2],sub)
        if b:rgb.paste(caption,CLOCK[:2],caption)
        return rgb
def srt(edit,mode=1):
    def timecode(n):
        ms=round(n*1000/FPS)
        return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}'
    items=[]
    for a,b,zh,en in CUES:
        active=[k for n in range(a,b) if (k:=edit.locate(n)) is not None]
        if not active:continue
        text=zh if mode==1 else zh+'\n'+en
        items.append(f'{len(items)+1}\n{timecode(active[0])} --> {timecode(active[-1]+1)}\n{text}\n')
    return '\n'.join(items)
if __name__=='__main__':
    from cutlist import Edit
    for name in ('extended','core','inside','outside'):
        edit=Edit(name)
        for n in range(edit.length):
            shot,i=edit.sample(n)
            assert index(i,0)==(-1,False)
            assert not index(i,1,False)[1]
            assert len([1 for a,b,*_ in CUES if a<=i<b])<=1
        print(name,srt(edit,1).count('-->'))

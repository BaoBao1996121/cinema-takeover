"""Viewer chrome. All pointer targets and the HUD share one 1600 x 900 canvas."""
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw

MINT='#8eeddb'
PALE='#eef4f6'
DIM='#cddde2'
INK='#0a2024'
BACK=(5,15,21,216)
EDGE=(189,229,236,54)
CLOCK_X,CLOCK_Y=89,38
CLOCK_W,CLOCK_H=120,30
def following(c):
    return c.reel is not None or c.mode==10
def key(c):
    return (c.film,c.presentation,c.loopshot,c.enable_capture,c.base,c.speed_step,c.ground is not None,c.short_edit,c.scrub_hover,c.t>1691. if c.mode==3 else False)
def hit(c,x,y):
    if 26<=y<=80:
        if 30<=x<=228:c.key(32)
        elif 618<=x<765:c.director()
        elif 765<=x<=835:c.flip()
        elif 835<x<=982:c.take()
        elif c.film and 1000<=x<1315:c.surface()
        elif c.film and 350<=x<=594:c.key(112 if x<472 else ord('U'))
        elif 1334<=x<=1440:c.key(ord('Z'))
        elif 1440<x<=1568:c.key(ord('I'))
        else:return False
        c.grab=0
        return True
    if c.help:return False
    if 771<=y<=827 and not c.movie and (c.paused or c.scrub_hover):
        if 492<=x<666:c.key(50)
        elif 666<=x<934:
            if c.mode==0:c.ride()
            elif c.film and c.mode==10 and '07' in c.presentation:c.key(ord('T'))
            else:c.take()
        elif 934<=x<=1108:c.key(32)
        else:return False
        c.grab=0
        return True
    return False

@lru_cache(maxsize=1)
def glyphs():
    from operator_view import FT
    result={}
    for symbol in '0123456789:':
        tile=Image.new('RGBA',(15,CLOCK_H),BACK)
        ImageDraw.Draw(tile).text((7,14),symbol,font=FT[2],anchor='mm',fill=PALE)
        result[symbol]=np.asarray(tile)
    return result
def digits(t):
    from operator_view import clock
    letters=glyphs()
    return np.concatenate([letters[c] for c in clock(t)],axis=1)

def chrome(im,cn,ctime):
    from operator_view import FT,TEXT,RATES
    d=ImageDraw.Draw(im)
    def label(x,y,s,j=3,color=PALE):
        d.text((x,y),s,font=FT[j],anchor='mm',fill=color)
    def panel(rect,r=12):d.rounded_rectangle(rect,r,fill=BACK,outline=EDGE,width=1)
    def line(x,y=53):d.line((x,y-10,x,y+10),fill=EDGE)
    panel((32,27,227,79))
    if cn.paused:d.polygon([(55,43),(55,63),(71,53)],fill=MINT)
    else:
        for x in (54,64):d.rounded_rectangle((x,44,x+5,62),1,fill=MINT)
    line(81)
    im.paste(Image.fromarray(digits(ctime)),(CLOCK_X,CLOCK_Y))
    if cn.tempo==0. or cn.rate!=6:
        panel((237,27,342,79))
        label(289,52,'定格' if cn.tempo==0. else '%g ×'%RATES[cn.rate],3,MINT)
    if cn.film and not cn.movie:
        panel((350,27,594,79))
        label(411,52,'F1  电梯',3,MINT if '07' in cn.presentation else PALE)
        line(472);label(532,52,'U  乘员',3,MINT if '乘员' in cn.presentation else PALE)
        panel((1000,27,1315,79))
        label(1110,52,cn.presentation or '实体三维',1,MINT if '投影' not in cn.presentation else '#f2ce92')
        line(1214);label(1264,52,'Shift+V',4,PALE)
    panel((618,27,982,79))
    auto=following(cn) and not cn.movie
    manual=not auto and not cn.movie
    for x,title,active in [(694,'电影镜头',auto),(906,'自由视角',manual)]:
        if active:d.rounded_rectangle((x-69,33,x+69,73),8,fill=MINT)
        label(x,52,title,0,INK if active else DIM)
    d.rounded_rectangle((776,40,824,66),5,outline=(193,213,217,137))
    label(800,52,'Tab',4,PALE)
    panel((1334,27,1568,79))
    line(1440)
    label(1388,52,'Z  场景');label(1504,52,'I  帮助')
    if cn.movie or cn.help or cn.gallery or cn.code is not None:return
    if cn.mode==0:
        middle='随梯中   ·   切为地面' if cn.ground is None else '随地面   ·   切为随梯'
        label_text='E / Q  升降      Shift  加速      × %g'%(2.**cn.speed_step)
    else:
        middle='WASD  从这里接管'
        label_text='导览' if cn.reel is not None else TEXT[cn.mode]
        if cn.mode==10 and cn.reel is None:label_text='跟随当前剧情'
        if cn.film and cn.mode==10:
            label_text='右拖环绕     V  对照原片' if '07' in cn.presentation else 'A / D  横移     右拖环绕'
            if cn.loopshot:label_text='本镜循环    ·    Shift + T 关闭'
            middle='T  回放升空' if '07' in cn.presentation else 'WASD  从这里接管'
    if cn.paused or cn.scrub_hover:
        panel((492,772,1108,826))
        label(579,798,'2  追上电梯',3,MINT)
        line(666,799);line(934,799)
        label(800,798,middle,3)
        label(1021,798,'空格  继续' if cn.paused else '空格  暂停',3)
        d.text((42,798),label_text,font=FT[1],anchor='lm',fill=PALE,stroke_width=2,stroke_fill=(2,9,15,190))
        d.text((1557,798),'H  隐藏界面',font=FT[1],anchor='rm',fill=PALE,stroke_width=2,stroke_fill=(2,9,15,190))
    else:
        # Keep the centre clear during motion.
        panel((32,90,227,128),9)
        status=('%02d 随梯  ·  WASD'%(cn.site if cn.site>0 else 2)) if cn.mode==2 else 'WASD  接管'
        if cn.mode==0:
            speed='× %g'%(2.**cn.speed_step) if cn.speed_step else 'Shift 加速'
            status=('随梯' if cn.ground is None else '地面')+'  ·  '+speed
        label(129,108,status,1,DIM)
    if cn.paused or cn.scrub_hover:
        im.paste(timeline(ctime),(32,841))


def timeline(t):
    from operator_view import MARKS,START,END
    bar=Image.new('RGBA',(1537,42))
    d=ImageDraw.Draw(bar)
    d.rounded_rectangle((0,0,1536,41),9,fill=(3,12,19,167))
    d.line((22,21,1514,21),fill=(171,199,209,122),width=2)
    def position(stamp):return 22+(stamp-START)*1492/(END-START)
    for stamp,_ in MARKS:
        x=position(stamp)
        d.line((x,14,x,28),fill=PALE,width=2)
    x=position(t)
    d.line((22,21,x,21),fill=MINT,width=3)
    d.ellipse((x-5,16,x+5,26),fill=PALE)
    return bar


def shortcuts(im):
    from operator_view import FT
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((157,105,1443,808),20,fill=(5,15,21,245),outline=EDGE,width=2)
    def text(x,y,s,j=1,color=PALE,anchor='lm'):
        d.text((x,y),s,font=FT[j],fill=color,anchor=anchor)
    text(207,156,'入画   /   操作指南',6)
    text(1390,159,'按 I 或点击空白处关闭',1,DIM,'rm')
    d.line((207,201,1393,201),fill=EDGE,width=2)
    d.line((796,238,796,769),fill=EDGE)
    def section(x,y,title,rows):
        text(x,y,title,0,MINT)
        for j,(shortcut,description) in enumerate(rows):
            line=y+41+35*j
            text(x,line,shortcut,3)
            text(x+199,line,description,1,DIM)
    section(207,243,'接管镜头',[
        ('Tab','电影镜头与自由视角互切'),
        ('W A S D   /   E Q','前后左右移动   /   上升、下降'),
        ('左拖   /   右拖   /   滚轮','转向   /   环绕   /   变焦'),
        ('Shift   /   Ctrl','快速飞行   /   精细移动'),
        ('Shift + 滚轮','调节飞行速度，范围为 0.125 至 8 倍'),
        ('2   /   Shift + G','追上电梯   /   原地切换随梯或地面'),
    ])
    section(849,243,'控制时间',[
        ('空格   /   J K L','播放或暂停   /   倒放、暂停、正放'),
        ('Z   /   Y   /   Shift + Y','选场景   /   长导览   /   短导览'),
        ('N   /   Shift + N','下一镜   /   上一镜'),
        ('F1 – F8   /   T','跳至事件   /   从最近事件前 3 秒回放'),
        ('[   ]    /    ,   .','调节播放速度   /   逐帧后退、前进'),
        ('←   →   /   Ctrl + G','跳 1 秒，按住 Shift 跳 10 秒   /   时间码'),
    ])
    section(207,532,'移动到现场',[
        ('1   2   3   4   5','全景、02 号舱、09 号舱、观察舱、伴飞'),
        ('6   7   8   9','桁架、仰看升空、云海、远景'),
        ('G   O   X   B   U','港区、驾驶舱、现场、舱内、乘员'),
        ('C   /   R   /   0','电影镜头   /   归位   /   原地接管'),
        ('中键 / + Shift / 退格','定格靠近   /   跟随物体   /   返回'),
        ('Shift / Ctrl + 数字','记住机位与时刻   /   读取机位'),
    ])
    section(849,532,'观看与拍摄',[
        ('Enter   /   P   /   V','本地原片   /   原片小窗   /   停帧对照'),
        ('M   /   Shift + M','原声   /   立体现场声'),
        ('Shift + 左键   /   + F','点击对焦   /   中心对焦或关闭景深'),
        ('Shift + V   /   Shift + T','影像投影开关   /   循环当前镜头'),
        ('F10   /   Shift + F10','无界面截图   /   保存 4K 照片'),
        ('F   /   H   /   Esc','全屏   /   隐藏界面   /   返回或退出'),
    ])

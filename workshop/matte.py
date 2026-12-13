"""A quiet, clickable 16:9 matte. The principal action is always Tab."""
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
import numpy as np
import gpu as g
from portrait_view import Surface,font
from portrait import full
from cutlist import FPS
from captions import Cards,LABELS,WORDS,CLOCK

WHITE='#F1F4F3';MINT='#9BE6D2';INK='#0A1418';PALE='#B0C0C5'
GRAY='#819196';LINE='#354348';ACTIVE='#24383C';GOLD='#F4CC94'
@lru_cache(None)
def mono(size):return ImageFont.truetype('consola.ttf',size)
def timecode(n):
    a=int(n)//FPS
    return f'{a//60:02d}:{a%60:02d}'
def opt_samples(st,eco=False):
    if eco or not st.at_film_gate or st.clay:return 1
    if st.k in (8,10,12):return 2
    if st.k==14:return 3
    return 1

def draw(st):
    im=Image.new('RGBA',(1600,900));d=ImageDraw.Draw(im)
    def text(x,y,s,sz=18,c=WHITE,b=False,a='lm'):
        d.text((x,y),s,anchor=a,font=mono(sz) if b=='mono' else font(sz,b),fill=c)
    def line(x0,y0,x1,y1,c=LINE,w=1):
        d.line((x0,y0,x1,y1),c,width=w)
    def panel(x,y,w,h,r=8,fill=INK,border=None):
        d.rounded_rectangle((x,y,x+w,y+h),r,fill,border,width=1)
    def hot(k):return k==st.hover
    if not st.show:return im
    # Negative-space viewfinder mark, a rising diagonal echoes the lift.
    x=51;y=61
    d.line([(x,y+23),(x,y),(x+23,y)],fill=MINT,width=3)
    d.line([(x+17,y+40),(x+40,y+40),(x+40,y+17)],fill=MINT,width=3)
    d.polygon([(x+7,y+33),(x+31,y+6),(x+23,y+26)],fill=MINT)
    text(111,80,'入画',29,WHITE,True)
    line(203,66,203,95)
    i=st.edit.shots.index(st.k)+1
    text(233,80,f'{i:02d}',23,MINT,'mono')
    text(266,80,f'/ {len(st.edit.rails):02d}',20,GRAY,'mono')
    text(346,80,st.current.title,22,WHITE,True)
    if st.clay:text(577,80,'白模检查',17,GOLD,True)
    # The current mode and the action are separate, even in a paused frame.
    d.ellipse((926,76,934,84),fill=MINT)
    text(950,80,st.mode,20,MINT,True)
    panel(1074,48,305,65,32,fill='#D3F6E9' if hot(9) else MINT)
    panel(1092,62,59,36,8,fill=None,border='#5D9E91')
    text(1122,80,'Tab',19,INK,True,'mm')
    text(1258,79,'回到电影机位' if st.free else '切到自由视角',22,INK,True,'mm')
    panel(1402,48,147,65,32,ACTIVE if hot(191) else None,LINE)
    text(1462,79,'操作',20,WHITE,True,'mm')
    d.ellipse((1498,68,1523,93),outline=PALE,width=2)
    text(1511,80,'?',17,PALE,True,'mm')
    if st.toast:
        text(800,131,st.toast,17,MINT,False,'mm')
    elif st.free:
        hint='WASD 移动     Q / E 升降     左拖转头     右拖环绕     1 – 6 换位置'
        if st.air:hint+=('     G 留在原地' if st.lens.anchored else '     G 随舱飞行')
        text(800,131,hint,16,PALE,False,'mm')
    # Transport. The playhead itself is drawn directly on the GPU.
    y=840
    def highlight(k,x,w,h=52):
        if hot(k):panel(x,y-h//2,w,h,14,ACTIVE)
    d.ellipse((46,y-27,100,y+27),fill='#D3F6E9' if hot(32) else MINT)
    if st.playing:
        for u in (65,77):d.rounded_rectangle((u,y-10,u+5,y+10),1,fill=INK)
    else:d.polygon([(67,y-11),(84,y),(67,y+11)],fill=INK)
    for cx,k,s in [(146,38,-1),(212,40,1)]:
        highlight(k,cx-27,54)
        d.polygon([(cx-s*8,y-10),(cx+s*5,y),(cx-s*8,y+10)],fill=WHITE)
        line(cx+s*9,y-10,cx+s*9,y+10,WHITE,2)
    line(257,826,257,855)
    text(282,y+1,timecode(st.frame),22,WHITE,'mono')
    text(354,y+1,'/ '+timecode(st.edit.length),21,GRAY,'mono')
    preview=st.preview()
    if preview:
        cue=st.edit.by_shot[preview[0]]
        i=st.edit.shots.index(cue.shot)+1
        text(490,y+1,timecode(st.probe),21,GOLD,'mono')
        text(574,y,f'{i:02d}    {cue.title}',19,WHITE,True)
        text(874,y,'拖动定位' if st.scrubbing else '点击跳转',16,PALE,False,'rm')
    else:
        if st.scrubbing or not st.playing:
            text(477,y+1,f'#{int(st.source)}',18,GOLD,'mono')
            if not st.free:text(577,y,'←  →   逐帧',17,PALE)
        elif st.free:text(483,y,'换个位置',17,PALE)
        else:text(484,y,'空格  暂停    ·    拖动定位',17,GRAY)
        if st.free:
            for j in range(6):
                cx=634+j*44
                chosen=st.lens.pick==j
                fill=MINT if chosen else ACTIVE if hot(49+j) else None
                d.ellipse((cx-18,y-18,cx+18,y+18),fill=fill,outline=MINT if hot(49+j) else LINE,width=1)
                text(cx,y+1,str(j+1),20,INK if chosen else WHITE,'mono','mm')
        else:
            panel(718,818,155,44,22,ACTIVE if hot(49) else None,MINT if hot(49) else LINE)
            text(744,y+1,'1',20,MINT,'mono','mm')
            text(809,y,'随舱飞行' if st.air else '过道观看',17,MINT,True,'mm')
    for k,x,w in ((66,896,108),(84,1024,92),(77,1134,112),(76,1262,120),(72,1392,95),(122,1497,66)):
        highlight(k,x,w)
    text(950,y,LABELS[st.captions],18,MINT if st.captions else PALE,True,'mm')
    text(1070,y+1,{1.:'1.0×',.5:'0.5×',.25:'0.25×'}[st.speed],20,WHITE,True,'mm')
    col=MINT if st.sound and st.speed==1. else PALE
    x=1151
    d.polygon([(x,y-5),(x+6,y-5),(x+14,y-11),(x+14,y+11),(x+6,y+5),(x,y+5)],fill=col)
    if st.sound and st.speed==1.:
        for r in (9,14):d.arc((x+11-r,y-r,x+11+r,y+r),-44,44,fill=col,width=2)
    else:
        line(x+19,y-4,x+27,y+4,col,2);line(x+19,y+4,x+27,y-4,col,2)
    text(1210,y,'原声' if st.sound and st.speed==1. else '静音',18,col,True,'mm')
    text(1321,y,'本镜循环' if st.repeat else '整段连播',18,MINT if st.repeat else WHITE,True,'mm')
    text(1439,y,'H 隐藏',18,PALE,False,'mm')
    for a in (-1,1):
        for b in (-1,1):
            s=-1 if st.fs else 1
            vx=1528+(12 if s==1 else 4)*a;vy=y+(10 if s==1 else 2)*b
            d.line([(vx-a*7*s,vy),(vx,vy),(vx,vy-b*6*s)],fill=WHITE,width=2)
    if st.help:
        d.rectangle((0,161,1599,738),fill=(3,9,12,172))
        panel(238,180,1124,539,24,(10,21,26,246),LINE)
        text(286,232,'进入这一幕',29,WHITE,True)
        text(1304,233,'按 ? 或点击返回',18,PALE,False,'rm')
        line(286,276,1308,276)
        actions=[
            [('Tab','切到自由视角，或回到当前电影机位'),('W A S D','前后左右移动'),('Q  /  E','下降或上升'),('Shift  /  Ctrl','加速或慢移'),
             ('左拖  /  右拖','转头或绕主体转动'),('滚轮','推近拉远，按 Ctrl 改焦距'),('G  /  C','随舱或定点，重新对准主体')],
            [('空格','播放或暂停'),('←  →  /  ↑  ↓','逐帧查看，切换镜头'),('Home  /  L','回到开头，循环当前镜头'),('1 – 6','直接到舱顶、过道或乘员身边'),
             ('M / B / T','原声、字幕、慢放'),('V  /  P','对照白模，保存无界面截图'),('H  /  F11  /  Esc','隐藏界面，全屏，退出')]]
        for j,items in enumerate(actions):
            x=286+j*538
            for i,(a,b) in enumerate(items):
                y=308+i*46
                text(x,y,a,18,MINT,True);text(x+168,y,b,18,WHITE)
        line(286,633,1308,633)
        text(286,675,'时间始终跟着剧情走。暂停后也能自由移动，回到电影机位会保留当前时刻。',18,PALE)
    return im
shader="""in vec2 tc;
out vec4 result;
uniform sampler2D pic,overlay,words,countdown;
uniform vec4 wordBox,cardBox;
uniform float subtitleOn,clockOn;
vec3 overText(vec3 rgb,vec2 where,vec4 rect,sampler2D plain){
    vec2 uv=(where-rect.xy)/rect.zw;
    if(min(uv.x,uv.y)<0.||max(uv.x,uv.y)>=1.)return rgb;
    vec4 tx=texture(plain,uv);
    return mix(rgb,tx.rgb,tx.a);
}
uniform float tick,shown,hover,ratio,count;
uniform vec3 cueRange;
uniform vec4 chapters[3];
float smoothDot(vec2 p,float r){return 1.-smoothstep(r-.5,r+.5,length(p));}
void main(){
    vec2 st=vec2(tc.x,1.-tc.y);
    vec2 p=st*vec2(1600.,900.);
    float v=(tc.y-.5)/ratio+.5;
    bool gate=v>=.0 && v<1.;
    vec3 rgb=gate?texture(pic,vec2(tc.x,v)).rgb:vec3(.019,.036,.045);
    vec2 at=vec2(tc.x,1.-v)*vec2(1920.,692.);
    if(gate&&subtitleOn>.5)rgb=overText(rgb,at,wordBox,words);
    if(gate&&clockOn>.5)rgb=overText(rgb,at,cardBox,countdown);
    if(shown>.5){
        vec4 ui=texture(overlay,st);
        rgb=mix(rgb,ui.rgb,ui.a);
        if(p.x>37. && p.x<1563. && abs(p.y-775.)<15.){
            float x=51.+1498.*tick;
            float r=1.94+hover;
            vec3 teal=vec3(.608,.902,.824);
            vec3 ramp=p.x<x?teal:vec3(.215,.278,.294);
            vec2 q=vec2(p.x-clamp(p.x,51.,1549.),p.y-775.);
            float m=smoothDot(q,r);
            for(int i=1;i<12;i++)if(float(i)<count)
                m*=smoothstep(1.3,2.2,abs(chapters[i/4][i%4]-p.x));
            if(hover>.5 && cueRange.x>=.0 && p.x>=cueRange.y && p.x<=cueRange.z)
                ramp=mix(ramp,vec3(.969,.809,.603),.85);
            rgb=mix(rgb,ramp,m);
            if(hover>.5 && cueRange.x>=.0){
                vec2 delta=p-vec2(cueRange.x,775.);
                vec2 q=delta-vec2(.0,clamp(delta.y,-7.,7.));
                rgb=mix(rgb,vec3(.962,.809,.603),smoothDot(q,1.55));
            }
            rgb=mix(rgb,teal,smoothDot(p-vec2(x,775.),6.36+hover*1.36));
        }
    }
    result=vec4(rgb,1.);
}"""
class CabinBudget:
    """Retain scene, aperture, clock and UI. Scale only live cabin targets.

    This is a second set of framebuffer attachments, not a second stage.
    A pause, a clean still or an offline export always gets the original
    targets. Hysteresis is in rendered frames, not UI or input events.
    """
    def __init__(self,st):
        self.reduced=None;self.pressure=0;self.calm=0;self.used=False
        self.count=0;self.seen=0;self.armed=False
        self.scene=room=st.stages.room
        if room is None or room.w<=1280:return
        w=1280;h=round(w*692/1920)
        self.reduced=dict(w=w,h=h,pixel=(1./w,1./h),
            geo=g.Target(w,h,True,True,fmt=34836),frame=g.Target(w,h),
            out=g.Target(w,h,fmt=32856),
            relays=[g.Target(max(1,w//r),max(1,h//r)) for r in (3,9,27)])
        self.native={k:getattr(room,k) for k in self.reduced}
    def active(self,st,ss):
        return self.reduced is not None and self.armed and not st.air and st.playing and not st.scrubbing and ss==1
    def render(self,st,ss):
        self.used=self.active(st,ss)
        if not self.used:return st.render(ss)
        self.scene.__dict__.update(self.reduced)
        try:return st.render(ss)
        finally:self.scene.__dict__.update(self.native)
    def observe(self,st,ms):
        if self.reduced is None or st.air or not st.playing or st.scrubbing:return
        self.seen+=1;self.count+=int(self.used)
        if self.used:
            self.calm=self.calm+1 if ms<23.5 else 0
            if self.calm>=36:self.armed=False;self.pressure=self.calm=0
        else:
            self.pressure=min(4,self.pressure+2) if ms>34.5 else max(0,self.pressure-1)
            if self.pressure>=3:self.armed=True;self.calm=0

class Screen(Surface):
    def __init__(self,st):
        self.w=st.stages.w;self.h=round(self.w*9/16)
        self.ui=g.Tex(1600,900,32856)
        self.out=g.Target(self.w,self.h,fmt=32856)
        self.cached=self.last=None;self.samples=0
        self.budget=CabinBudget(st)
        self.cards=Cards(lambda im:g.Tex(*im.size,32856,data=np.ascontiguousarray(im)))
        self.composite=g.Shader(full,shader)
        chapters=np.zeros(12)
        chapters[:len(st.edit.rails)]=51.+1498.*np.array(st.edit.entries)/(st.edit.length-1)
        self.markers={f'chapters[{i}]':a for i,a in enumerate(chapters.reshape(3,4))}
        self.markers.update(wordBox=WORDS,cardBox=CLOCK,ratio=st.stages.h/self.h,count=len(st.edit.rails))
        st.preroll=self.prepare_sound
        self.eco=False
    def prepare_sound(self,st):
        self.render(st,self.film_samples(st))
        g.Finish()
    def film_samples(self,st):
        return opt_samples(st,self.eco)
    def render(self,st,ss=1,force=False):
        restore=self.budget.used and not self.budget.active(st,ss)
        if self.last!=st.revision or self.samples<ss or force or restore:
            self.texture=self.budget.render(st,ss)
            self.last=st.revision;self.samples=ss
        key=st.ui_key()
        if self.cached!=key and st.show:
            p=np.ascontiguousarray(draw(st))
            g.ActiveTexture(33984);g.BindTexture(g.T2,self.ui.tex)
            g.TexSubImage2D(g.T2,0,0,0,1600,900,g.RGBA,g.U8,g.pointer(p))
            self.cached=key
        w,c,a,b=self.cards.at(st.source,0 if st.clay or st.help else st.captions,st.at_film_gate)
        cueRange=(-1.,-1.,-1.)
        if st.preview():
            cue=st.edit.cue(st.probe)
            scale=1498./(st.edit.length-1.)
            cueRange=(51.+scale*st.probe,51.+scale*cue.at,51.+scale*(cue.until-1))
        self.composite.draw(self.out,cueRange=cueRange,words=w,countdown=c,subtitleOn=float(a),clockOn=float(b),pic=self.texture,overlay=self.ui,tick=st.progress,shown=float(st.show),
                            hover=float(st.hover=='bar'),**self.markers)
        error=g.GetError()
        if error:raise RuntimeError('display error '+hex(error))

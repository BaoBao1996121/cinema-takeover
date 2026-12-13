"""The interactive 35 second cut. Windows x64, OpenGL 4.5. All assets are local."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys,time,ctypes as c,math,argparse
from ctypes import wintypes as wt
import numpy as np
from PIL import Image,ImageDraw
import gpu as g
from portrait_view import API,HW,GD,DC,viewport,window,font,Surface
from portrait import full
from projectionist import Programme,Stages
from matte import Screen,opt_samples,MINT,WHITE,PALE
from cutlist import ROOT,EDITIONS

def capture(st,samples=9):
    folder=Path(os.getenv('RUHUA_PHOTOS',str(ROOT/'Photos')))
    folder.mkdir(exist_ok=True)
    t=time.localtime()
    tag='Free' if st.free else 'Film'
    name=folder/('Ruhua-'+time.strftime('%Y%m%d-%H%M%S',t)+f'-{time.time_ns()%1000000:06d}-{tag}-{int(st.source)}.png')
    pic=st.render(ss=samples,display=False)
    Image.fromarray(pic).save(name,compress_level=2)
    st.snap=False
    st.message('已保存到 Photos 文件夹')
    return name

class Operator:
    """Window-bound events only. Do not poll keys from other applications."""
    def __init__(self,st,visible):
        self.st=st
        self.visible=visible;self.active=0;self.pos=None;self.dragged=False
        self.rc=wt.RECT()
        self.size()
    def size(self):
        API.GetClientRect(HW,c.byref(self.rc))
        self.width,self.height=max(1,self.rc.right),max(1,self.rc.bottom)
        self.rect=viewport(self.width,self.height)
    def packet(self,m,k,v):
        st=self.st
        if m in (16,18):
            st.quit=True
            return True
        if m in (5,15):
            if m==5:
                self.size();st.version+=1
                if k==1:st.suspend()
            return False
        if m==8:
            st.held.clear()
            st.end_scrub()
            self.active=0
            return False
        if m==256 or m==257:
            if st.hold(k,m==256):return True
            if m==256 and (not v&(1<<30) or k in (37,39,38,40)):
                was=st.fs
                st.key(k)
                if was!=st.fs and self.visible:window(st.fs);self.size()
            return True
        if m in (513,516,519,512):
            l,t,a,b=self.rect
            x=(c.c_short(v&65535).value-l)*1600./a
            y=(c.c_short((v>>16)&65535).value-t)*900./b
            if m==512:
                if self.active==777:
                    if k&1:st.scrub(x)
                elif self.active and self.pos and k&19:
                    dx=x-self.pos[0];dy=y-self.pos[1]
                    if self.dragged or dx**2+dy**2>3.24:
                        self.dragged=True;st.drag(dx,dy,self.active!=513);self.pos=(x,y)
                else:st.mouse_move(x,y)
                return True
            if m==513 and st.click(x,y):
                if st.scrubbing:
                    if self.visible:API.SetCapture(HW)
                    self.active=777
                return True
            self.active=m;self.pos=(x,y);self.dragged=False
            if self.visible:API.SetCapture(HW)
            return True
        if m in (514,517,520,533):
            if self.active==777:st.end_scrub()
            elif self.active==513 and m==514 and not self.dragged and self.pos:
                if 162.<self.pos[1]<738.:st.key(32)
            if self.active and m!=533 and self.visible:API.ReleaseCapture()
            self.active=0;self.pos=None
            return True
        if m==522:
            st.zoom(c.c_short(k>>16).value/120.,bool(k&8 or 17 in st.held));return True
        return False
    def poll(self):
        msg=wt.MSG();paint=False
        while API.PeekMessageW(c.byref(msg),None,0,0,1):
            if msg.message in (5,15):paint=True
            if not self.packet(msg.message,msg.wParam,msg.lParam):
                API.TranslateMessage(c.byref(msg));API.DispatchMessageW(c.byref(msg))
        return paint
def run(st,screen,eco=False):
    ops=Operator(st,True)
    prev=time.perf_counter();last=-1;refined=False;rest=prev
    while not st.quit and API.IsWindow(HW):
        paint=ops.poll()
        if st.quit or not API.IsWindow(HW):break
        if API.IsIconic(HW):
            st.suspend();time.sleep(.141);prev=time.perf_counter();continue
        now=time.perf_counter()
        dt=now-prev;prev=now
        if dt>.5 and not st.audible:dt=.04
        st.tick(dt)
        key=(st.version,ops.width,ops.height)
        changing=ops.active or st.playing or st.scrubbing or st.held
        if key!=last or paint:
            if st.revision!=screen.last:
                refined=False;rest=now
            last=key
            refresh=st.revision!=screen.last
            screen.render(st,opt_samples(st,eco))
        elif not changing and not refined and now-rest>.14:
            refresh=False
            screen.render(st,4 if eco else 7)
            refined=True
        else:
            time.sleep(.0018 if changing else .009)
            continue
        screen.present(ops.width,ops.height)
        if refresh and not st.air and st.playing:
            g.Finish()
            screen.budget.observe(st,1000.*(time.perf_counter()-now))
        if st.snap:
            try:capture(st,6 if eco else 10)
            except OSError:st.snap=False;st.message('截图写入失败，请检查 Photos 目录')
            if not st.audible:prev=time.perf_counter()
        if st.free:
            time.sleep(max(0.,1/72.-(time.perf_counter()-now)))
    st.suspend()

def opening():
    title='入画    /    太空电梯       Tab   切换视角       空格   暂停       H   界面       ?   操作'
    API.SetWindowTextW(HW,title)
    window(False)
    API.SetForegroundWindow(HW)
    w,h=1280,720
    a=Image.new('RGB',(w,h),'#080F12')
    d=ImageDraw.Draw(a)
    def t(y,word,size,ink,b=False):
        d.text((640,y),word,anchor='mm',font=font(size,b),fill=ink)
    t(259,'入 画',56,WHITE,True)
    d.rectangle((622,326,658,328),fill=MINT)
    t(391,'太空电梯',24,MINT,True)
    t(466,'正在准备场景与表演',18,PALE)
    t(662,'Tab   随时切换机位        ·        空格   暂停        ·        M   原声',17,PALE)
    tex=g.Tex(w,h,32849,data=np.ascontiguousarray(np.asarray(a)[::-1]))
    p=g.Shader(full,'in vec2 tc;out vec4 result;uniform sampler2D tile;void main(){result=texture(tile,tc);}')
    slide=Surface(w,h)
    p.draw(slide.out,tile=tex)
    rect=wt.RECT();API.GetClientRect(HW,c.byref(rect))
    slide.present(rect.right,rect.bottom)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--edition',choices=tuple(EDITIONS),default='extended')
    ap.add_argument('--eco',action='store_true')
    ap.add_argument('--quiet',action='store_true')
    ap.add_argument('--paused',action='store_true')
    ap.add_argument('--test',action='store_true')
    ap.add_argument('--paced',action='store_true',help='hidden native-clock test, zero PCM, requires --test')
    ap.add_argument('--quick',action='store_true')
    ap.add_argument('--report',type=Path)
    ap.add_argument('--shots',type=Path)
    ap.add_argument('--at',type=int)
    ap.add_argument('--sound',action='store_true')
    args=ap.parse_args()
    if args.paced and not args.test:ap.error('--paced requires --test')
    started=time.perf_counter()
    if not args.test:opening()
    stages=Stages(1280 if args.eco else 1920,args.edition)
    try:
        st=Programme(stages)
        screen=Screen(st);screen.eco=args.eco
        ops=Operator(st,False)
        screen.render(st,opt_samples(st,args.eco));g.Finish()
        startup=time.perf_counter()-started
        print(f'Ready in {startup:.2f} s; {st.edit.length} frames at 24 Hz',flush=True)
        if args.test:
            from runcheck import check
            return check(st,screen,ops,args,startup,opt_samples)
        if args.at is not None:
            i=st.edit.locate(args.at)
            if i is None:ap.error('frame not in this edit')
            st.jump(i)
        if args.paused:st.suspend()
        ops.size()
        screen.render(st,opt_samples(st,args.eco))
        screen.present(ops.width,ops.height)
        g.Finish()
        st.reveal()
        if args.sound and not args.quiet:st.key(77)
        run(st,screen,args.eco)
    finally:stages.close()
if __name__=='__main__':main()

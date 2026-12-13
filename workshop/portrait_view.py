"""Win32 turntable. Camera control is independent of pose and materials."""
from pathlib import Path
import ctypes as c
from ctypes import wintypes as wt
import time,sys,math,json
from functools import lru_cache
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from portrait import Portrait,orbit,ROOT,ASSETS,full
import gpu as g

API,GD,HW,DC=g.user,g.gd,g.hw,g.hdc
P,I,U=g.P,g.I,g.U
for name,result,params in [
 ('GetClientRect',I,[P,P]),('GetForegroundWindow',P,[]),('SetForegroundWindow',I,[P]),
 ('SetWindowPos',I,[P,P,I,I,I,I,U]),('SetWindowLongPtrW',c.c_ssize_t,[P,I,c.c_ssize_t]),
 ('ShowWindow',I,[P,I]),('IsIconic',I,[P]),('IsWindow',I,[P]),('GetSystemMetrics',I,[I]),
 ('PeekMessageW',I,[P,P,U,U,U]),('SetWindowTextW',I,[P,c.c_wchar_p]),
 ('TranslateMessage',I,[P]),('DispatchMessageW',c.c_ssize_t,[P]),('SetCapture',P,[P]),
 ('ReleaseCapture',I,[]),('GetAsyncKeyState',c.c_short,[I]),('WaitMessage',I,[])]:
    g.fn(API,name,result,*params)
g.fn(GD,'SwapBuffers',I,P)
g.gl('TexSubImage2D',None,U,I,I,I,I,I,U,U,P)
g.gl('BlitFramebuffer',None,I,I,I,I,I,I,I,I,U,U)

def viewport(w,h):
    a=max(1,min(w,round(16*h/9)));b=max(1,min(h,round(w*9/16)))
    return (w-a)//2,(h-b)//2,a,b
def window(fullscreen):
    w,h=API.GetSystemMetrics(0),API.GetSystemMetrics(1)
    if fullscreen:x,y,width,height=0,0,w,h
    else:
        width=min(1720,int(w*.87),int(h*.8*16/9))
        height=round(width*9/16)
        x,y=(w-width)//2,(h-height)//2-16
    API.SetWindowLongPtrW(HW,-16,0x90000000 if fullscreen else 0x10cf0000)
    API.SetWindowPos(HW,0,x,y,width,height,0x64)
    API.ShowWindow(HW,5)
@lru_cache(None)
def font(n,bold=False):return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',n)
INK=(6,16,22,211)
MILK='#EFF6F5';SMOKE='#C4D0D3';MINT='#99F0D8';CALM='#173038'
def glyphs(st):
    im=Image.new('RGBA',(1600,900),(0,0,0,0));d=ImageDraw.Draw(im)
    if not st.hud:return np.asarray(im)
    def pad(l,t,r,b,fill=INK):
        d.rounded_rectangle((l,t,r,b),radius=11,fill=fill,outline=(185,214,212,66),width=1)
    def t(x,y,s,sz=20,col=MILK,b=False,anchor='lm'):
        d.text((x,y),s,font=font(sz,b),fill=col,anchor=anchor)
    pad(32,28,342,84)
    d.rectangle((52,46,55,66),fill=MINT)
    t(71,55,'入画',22,MILK,True)
    t(144,55,'乘员   /   立体观察',19,SMOKE)
    pad(1230,28,1568,84)
    t(1252,55,'V',18,MINT,True)
    t(1278,55,'白模' if st.clay else '材质',19,MILK,True)
    t(1342,55,'·',21,SMOKE)
    t(1367,55,'整帧投影已关',18,SMOKE)
    t(1549,55,'H',17,MINT,True,'rm')
    pad(32,812,1568,870)
    for i,label in enumerate(st.labels):
        x=44+115*i
        active=st.choice==i
        if active:d.rounded_rectangle((x,820,x+110,862),8,MINT)
        t(x+12,840,str(i+1),17,CALM if active else MINT,True)
        t(x+39,840,label,18,CALM if active else MILK,True)
    t(656,840,'左拖旋转    右拖平移    滚轮拉近',18,SMOKE)
    t(987,840,'空格',17,MINT,True)
    t(1038,840,'停转' if st.auto else '环绕',18,MILK)
    t(1130,840,'R',17,MINT,True)
    t(1159,840,'换姿势',18)
    t(1260,840,'Tab',17,MINT,True)
    t(1306,840,'原机位',18)
    t(1411,840,'V',17,MINT,True)
    t(1438,840,'切换白模' if not st.clay else '恢复材质',18)
    if st.notice:
        pad(595,737,1005,784)
        t(800,760,st.notice,18,MILK,True,'mm')
    return np.asarray(im)
class Controls:
    labels=['近景','侧面','半身','全身','背后']
    frames=(29995,30195,29791)
    presets=[(-18.,6.,120.,(2.,.83,-3.8),1704.),(70.,6.,117.,(2.82,.449,-4.584),1639.),
         (-14.,7.,164.,(.0,-13.7,4.1),1180.),(18.,6.,250.,(0.,-47.2,7.15),890.),
         (153.,15.,206.,(0.,-26.,-4.),955.)]
    def __init__(self,m):
        self.stage=m
        self.version=0;self.pose=0
        self.quit=False;self.hud=True;self.auto=False;self.clay=False;self.fs=False
        self.notice='';self.till=0.;self.snap=False;self.source=False
        self.stage.match(self.frames[0]);self.reset(0)
    def reset(self,i):
        self.choice=i;self.source=False;self.auto=False
        self.az,self.el,self.dist,focus,self.f=self.presets[i]
        self.at=np.array(focus)
        self.roll=0.
        self.off=np.zeros(2)
        self.version+=1
    def message(self,s):
        self.notice=s;self.till=time.monotonic()+1.8
    def original(self):
        n=self.frames[self.pose]
        e,d,r,u,f=self.stage.match(n)
        aim=np.array([0.,-23.,.0]) if n==29791 else self.stage.model[:3,3]
        self.dist=np.dot(aim-e,d)
        self.at=e+d*self.dist
        self.f=f
        self.az=math.degrees(math.atan2(-d[0],-d[2]))
        self.el=math.degrees(math.asin(-d[1]))
        _,_,rr,qq,_=orbit(self.az,self.el)
        self.roll=math.atan2(np.dot(r,qq),np.dot(r,rr))
        self.off=self.stage.offset.copy()
        self.choice=-1;self.auto=False;self.source=True
        self.version+=1;self.message('镜头 '+str(n)+'    /    仅对齐三维机位')
    def cam(self):
        self.stage.offset=self.off
        e,d,r,u,f=orbit(self.az,self.el,self.dist,self.at,self.f)
        co,si=math.cos(self.roll),math.sin(self.roll)
        return e,d,r*co+u*si,u*co-r*si,f
    def key(self,k):
        if k==27:self.quit=True
        elif 49<=k<=53:self.reset(k-49)
        elif k==ord('V'):self.clay=not self.clay
        elif k==ord('H'):self.hud=not self.hud
        elif k==32:self.auto=not self.auto;self.source=False
        elif k==ord('R'):
            self.pose=(self.pose+1)%len(self.frames)
            self.stage.match(self.frames[self.pose])
            if self.source:self.original()
            else:self.message('姿势    /    '+str(self.frames[self.pose]))
        elif k==9:
            if self.source:self.reset(self.pose)
            else:self.original()
        elif k in (36,48):
            self.pose=0;self.stage.match(self.frames[0]);self.reset(0)
        elif k==122:self.fs=not self.fs
        elif k==ord('P'):self.snap=True
        elif k in (37,38,39,40):
            self.drag((k==37)*28-(k==39)*28,(k==38)*28-(k==40)*28,False)
        self.version+=1
    def click(self,x,y):
        if not self.hud:return False
        if 1230<=x<=1568 and 28<=y<=84:
            self.key(72 if x>=1520 else 86);return True
        if not (32<=x<=1568 and 812<=y<=870):return False
        if 44<=x<619:self.key(49+int((x-44)//115))
        elif x>=1400:self.key(86)
        elif x>=1240:self.key(9)
        elif x>=1110:self.key(82)
        elif x>=965:self.key(32)
        return True
    def drag(self,dx,dy,pan):
        if pan:
            _,_,r,u,_=self.cam()
            scale=self.dist*1000/(1600*self.f)
            self.at=np.clip(self.at+(-r*dx+u*dy)*scale,[-59,-120,-50],[59,41,67])
        else:
            self.az=(self.az-.217*dx+180.)%360-180.
            self.el=float(np.clip(self.el+.188*dy,-81.,83.))
        self.auto=False;self.source=False;self.choice=-1;self.version+=1
    def zoom(self,delta):
        self.f=max(312.,min(39900.,self.f*1.138**delta))
        self.source=False;self.choice=-1;self.version+=1
    def tick(self,dt):
        if self.till and time.monotonic()>self.till:
            self.notice='';self.till=0.;self.version+=1
        if self.auto:
            self.az=(self.az+dt*19.+180.)%360.-180.
            self.choice=-1;self.version+=1
    def stamp(self):
        return self.choice,self.hud,self.auto,self.clay,self.source,self.pose,self.notice
class Surface:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.ui=g.Tex(1600,900,32856)
        self.composite=g.Shader(full,'''in vec2 tc;out vec4 result;
uniform sampler2D pic,overlay;
void main(){
    vec4 ui=texture(overlay,vec2(tc.x,1.-tc.y));
    result=vec4(mix(texture(pic,tc).rgb,ui.rgb,ui.a),1.);
}''')
        self.out=g.Target(w,h,fmt=32856);self.cached=None
    def render(self,st,ss):
        tex=st.stage.render(st.cam(),ss=ss,diagnostic=st.clay,display=True)
        if self.cached!=st.stamp():
            p=np.ascontiguousarray(glyphs(st))
            g.ActiveTexture(33984)
            g.BindTexture(g.T2,self.ui.tex)
            g.TexSubImage2D(g.T2,0,0,0,1600,900,g.RGBA,g.U8,g.pointer(p))
            self.cached=st.stamp()
        self.composite.draw(self.out,pic=tex,overlay=self.ui)
        if g.GetError():raise RuntimeError('OpenGL display failed')
    def present(self,w,h):
        self.out.use()
        g.BindFramebuffer(36009,0);g.Viewport(0,0,w,h)
        l,t,a,b=viewport(w,h)
        g.ClearColor(.009,.017,.024,1);g.Clear(16384)
        g.BlitFramebuffer(0,0,self.w,self.h,l,h-t-b,l+a,h-t,16384,9729)
        GD.SwapBuffers(DC)
def verify(st,screen):
    t=time.monotonic()
    capture=Path(sys.argv[sys.argv.index('--capture')+1]) if '--capture' in sys.argv else None
    if capture:capture.mkdir(exist_ok=True,parents=True)
    snapshots=[]
    for i,key in enumerate([49,50,51,52,53,49,86,86,9,82,82,9,72,32]):
        st.key(key);st.tick(.01);screen.render(st,3 if capture else 1)
        img=screen.out.read()
        assert img.std()>10 and img.max()>65
        if i==0:original=img
        if i in (5,7):assert np.max(np.abs(original.astype(int)-img))==0
        if i==6:assert np.abs(original.astype(int)-img).mean()>3
        if i in (8,9,10):
            acam=st.cam()
            bcam=st.stage.match(st.frames[st.pose])
            for p,q in zip(acam,bcam):assert np.max(np.abs(p-q))<1e-5
        if i==12 and capture:assert st.hud==False
        if capture and i in (0,1,2,3,4,6,8,10):Image.fromarray(img).save(capture/f'live_{i}.jpg',quality=96,subsampling=0)
    st.key(49);st.key(72);st.drag(-430.,0.,False);st.drag(11.,-20.,True);st.zoom(1.)
    assert 74.<st.az<77. and st.f>1800.
    assert st.click(505.,841.) and st.choice==4
    assert st.click(1470.,841.) and st.clay
    print('PASS: five views, exact camera round-trip, materials, pose, orbit, wheel, pan, HUD toggles',round(time.monotonic()-t,2))
def main():
    w=1280 if '--eco' in sys.argv else 1920
    h=w*9//16
    stage=Portrait(w,h,True)
    st=Controls(stage);screen=Surface(w,h)
    if '--test' in sys.argv:return verify(st,screen)
    run(st,screen,'入画    /    三维乘员      鼠标拖动 · 滚轮拉近      空格  环绕      V  白模      H  隐藏界面      F11  全屏')
def run(st,screen,title):
    stage=st.stage
    API.SetWindowTextW(HW,title)
    window(False)
    API.SetForegroundWindow(HW)
    msg=wt.MSG();rc=wt.RECT()
    prev=time.perf_counter();last=None;active=0;pos=None;refined=False;rest=prev
    while not st.quit and API.IsWindow(HW):
        API.GetClientRect(HW,c.byref(rc))
        width,height=max(1,rc.right),max(1,rc.bottom)
        now=time.perf_counter();dt=min(.09,now-prev);prev=now
        while API.PeekMessageW(c.byref(msg),None,0,0,1):
            k=msg.wParam;m=msg.message
            if m in (16,18):st.quit=True;break
            if m==256:
                if not (msg.lParam & (1<<30)) or k in (37,38,39,40):
                    fs=st.fs;st.key(k)
                    if st.fs!=fs:window(st.fs)
                continue
            if m in (513,516,519,512):
                l,t,a,b=viewport(width,height)
                x=(c.c_short(msg.lParam&65535).value-l)*1600./a;y=(c.c_short((msg.lParam>>16)&65535).value-t)*900./b
                if m==512:
                    if active==777:
                        if k&1:st.scrub(x)
                        continue
                    if active and pos and k&19:st.drag(x-pos[0],y-pos[1],active!=513);pos=(x,y)
                    continue
                if m==513 and st.click(x,y):
                    if getattr(st,'scrubbing',False):API.SetCapture(HW);active=777
                    continue
                API.SetCapture(HW);active=m;pos=(x,y)
                continue
            if m in (514,517,520,533):
                if active==777:st.end_scrub()
                if active and m!=533:API.ReleaseCapture()
                active=0;pos=None;continue
            if m==522:st.zoom(c.c_short(k>>16).value/120.);continue
            if m in (5,15):last=None
            API.TranslateMessage(c.byref(msg));API.DispatchMessageW(c.byref(msg))
        if st.quit or not API.IsWindow(HW):break
        if API.IsIconic(HW):
            if hasattr(st,'suspend'):st.suspend()
            time.sleep(.155);prev=time.perf_counter();continue
        st.tick(dt)
        key=(st.version,width,height)
        if key!=last:
            last=key;refined=False;rest=now
            screen.render(st,1 if active or st.auto or getattr(st,"playing",False) else 3)
        elif not refined and now-rest>.126:
            screen.render(st,10);refined=True
        else:
            time.sleep(.008 if not refined else .023);continue
        screen.present(width,height)
        if st.snap:
            st.snap=False
            folder=ROOT/'Photos';folder.mkdir(exist_ok=True)
            name=folder/time.strftime('Crew-%Y%m%d-%H%M%S.png')
            pixels=stage.render(st.cam(),12,diagnostic=st.clay)
            Image.fromarray(pixels).save(name)
            st.message('已保存至  Photos  文件夹');st.version+=1
        time.sleep(max(0.,1/72-(time.perf_counter()-now)))
if __name__=='__main__':main()

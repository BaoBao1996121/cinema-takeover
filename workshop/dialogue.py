"""Interactive annotated rehearsal of the live cast. Pure 3D, optional audio."""
import sys,time,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import gpu as g
from portrait import Portrait,ASSETS,ROOT,orbit,full
from portrait_view import Controls,Surface,run,font,INK,MILK,MINT,SMOKE,CALM
from acting import Take
from clip_audio import Voice
TITLES={37:'回头问话',39:'转身观察',42:'望向右侧',44:'低头与抬眼',46:'回到正前方',50:'再次转头'}
CROP={37:(1196,348,634),39:(875,202,389),42:(825,304,966),44:(803,245,657),46:(796,286,689),50:(872,193,368)}
class Play(Controls):
    def __init__(self,stage):
        self.stage=stage;self.track=Take()
        self.voice=Voice(ASSETS,self.track.info)
        self.quit=self.clay=self.fs=self.snap=self.auto=self.help=False
        self.playing=True;self.hud=True;self.sound=False
        self.speed=1.;self.till=0.;self.notice='';self.version=0
        self.scrubbing=False;self.loops=False
        self.index=0;self.clock=0.;self.choice=-1
        self.mode='cut';self.restart=False;self.drift=0.
        self.select(0)
    @property
    def frame(self):return self.a+self.clock
    @property
    def progress(self):return min(1.,self.clock/max(1.,self.b-self.a-1.))
    @property
    def listen(self):return self.sound and self.speed==1. and self.playing and not self.scrubbing
    def select(self,i):
        self.voice.stop()
        self.index=i%len(self.track.clips)
        self.k=self.track.clips[self.index]
        self.a,self.b=self.track.info[self.k]
        self.clock=0.
        self.evaluate()
        self.sync()
    def sync(self):
        self.voice.stop()
        self.drift=0.
        if self.listen:
            if not self.voice.play(self.k,self.clock):
                self.sound=False;self.message('本机原声暂不可用')
        self.version+=1
    def evaluate(self):
        self.track.apply(self.stage,self.frame)
        self.version+=1
    def cam(self):
        if self.mode=='cut':return self.track.matched(self.stage,CROP[self.k])
        if self.mode=='full':return self.track.matched(self.stage)
        if self.mode=='head':
            if self.choice==0:return self.track.face_cam(self.stage,2.,4.,55.22,103.,(0.,2.64,-3.6))
            ang=52. if self.k==37 else -52.
            return self.track.face_cam(self.stage,ang,6.,55.22,103.,(0.,2.64,-3.6))
        return super().cam()
    def preset(self,i):
        self.choice=i;self.auto=False
        if i<2:self.mode='head'
        else:
            self.reset(i);self.mode='free'
        self.version+=1
    def detach(self):
        if self.mode=='free':return
        e,d,r,u,f=self.cam()
        aim=self.stage.model@np.array([0.,.653,-3.84,1.])
        self.dist=float(np.dot(aim[:3]-e,d))
        self.at=e+d*self.dist;self.f=f
        self.az=math.degrees(math.atan2(-d[0],-d[2]))
        self.el=math.degrees(math.asin(np.clip(-d[1],-1.,1.)))
        _,_,right,up,_=orbit(self.az,self.el)
        self.roll=math.atan2(np.dot(r,up),np.dot(r,right))
        self.off=self.stage.offset.copy()
        self.mode='free';self.choice=-1
        self.version+=1
    def toggle(self):
        if self.mode in ('cut','full'):self.detach()
        else:
            self.mode='cut';self.choice=-1;self.auto=False;self.version+=1
    def drag(self,dx,dy,pan):
        self.detach();super().drag(dx,dy,pan)
    def zoom(self,d):
        self.detach()
        self.f=max(242.,min(79800.,self.f*1.131**d));self.choice=-1;self.version+=1
    def suspend(self):
        if self.playing:self.playing=False;self.sync()
    def tick(self,dt):
        super().tick(dt)
        if not self.playing or self.scrubbing:return
        elapsed=dt*24.*self.speed
        audible=self.voice.clock() if self.listen else None
        if audible is None:self.clock+=elapsed
        else:
            self.drift+=dt
            if audible>self.clock+1.e-5:self.drift=0.
            self.clock=audible
            if self.drift>.423:
                self.sound=False;self.sync();self.message('音频设备无响应，已切为静音')
        if self.clock>=self.b-self.a-1.e-7:
            carry=self.clock-(self.b-self.a)
            self.select(self.index if self.loops else self.index+1)
            if not self.listen and carry>0.:self.clock=carry
        self.evaluate()
    def scrub(self,x):
        self.clock=float(np.rint(np.clip((x-337.)/(1070.-337.),0.,1.)*(self.b-self.a-1)))
        self.evaluate()
    def end_scrub(self):
        self.scrubbing=False;self.sync()
    def step(self,delta):
        self.playing=False;self.sync()
        self.clock=(round(self.clock)+delta)%(self.b-self.a)
        self.evaluate()
    def key(self,k):
        if k==27:
            if self.help:self.help=False
            else:self.quit=True
        elif 49<=k<=53:self.preset(k-49)
        elif k==9:self.toggle()
        elif k==32:
            self.playing=not self.playing
            if not self.playing:
                self.clock=min(self.b-self.a-1,round(self.clock));self.evaluate()
            self.sync()
        elif k in (37,39):self.step(1 if k==39 else -1)
        elif k in (82,38,40):self.select(self.index+(-1 if k==38 else 1))
        elif k==36:self.select(self.index)
        elif k==48:
            self.mode='cut' if self.mode=='full' else 'full'
            self.choice=-1;self.auto=False
        elif k==ord('M'):
            self.sound=not self.sound;self.sync()
            if self.sound and self.speed!=1:self.message('恢复原速后播放原声')
        elif k==ord('L'):self.loops=not self.loops
        elif k==ord('V'):self.clay=not self.clay
        elif k==ord('B') and self.stage.skin:
            layer=self.stage.skin
            layer.on=not layer.on
            self.evaluate()
            self.message('随表情变化的皮肤' if layer.on else '固定肤色纹理')
        elif k==ord('H'):self.hud=not self.hud;self.help=False
        elif k==191:self.hud=True;self.help=not self.help
        elif k in (188,190,ord('T')):
            seq=(1.,.5,.25)
            self.speed=seq[(seq.index(self.speed)+(1 if k!=190 else -1))%len(seq)]
            self.sync()
        elif k==ord('P'):self.snap=True
        elif k==122:self.fs=not self.fs
        elif k==ord('O'):
            self.detach();self.auto=not self.auto
        self.version+=1
    def click(self,x,y):
        if not self.hud:return False
        if self.help:
            self.help=False;self.version+=1;return True
        if 26<=y<=86:
            if x>=1476:self.key(191);return True
            if x>=1189:self.key(9);return True
            if 28<=x<421:self.key(82);return True
        if not (28<=x<=1572 and 792<=y<=887):return False
        if x<170:self.key(32)
        elif x<313:self.key(82)
        elif x<1090:
            self.scrubbing=True;self.voice.stop();self.scrub(x)
        elif x<1190:self.key(84)
        elif x<1321:self.key(77)
        elif x<1450:self.key(76)
        else:self.key(86)
        return True
    def stamp(self):
        return (self.hud,self.help,self.playing,self.sound,self.speed,self.loops,self.clay,
                self.k,self.mode,self.choice,self.notice)
def hud(st):
    im=Image.new('RGBA',(1600,900));d=ImageDraw.Draw(im)
    if not st.hud:return np.asarray(im)
    def box(x,y,w,h,bg=INK,stroke=(195,222,219,54)):
        d.rounded_rectangle((x,y,x+w,y+h),13,fill=bg,outline=stroke,width=1)
    def t(x,y,name,size=19,col=MILK,b=False,a='lm'):
        d.text((x,y),name,font=font(size,b),fill=col,anchor=a)
    box(30,28,352,58)
    d.rectangle((51,47,55,68),fill=MINT)
    t(70,56,'入画',23,MILK,True)
    t(148,56,TITLES[st.k],20,SMOKE)
    t(361,56,f'{st.index+1:02d} / {len(st.track.clips):02d}',18,MINT,True,'rm')
    box(1191,28,274,58)
    t(1215,56,'Tab',19,MINT,True)
    t(1270,56,'切到自由视角' if st.mode in ('cut','full') else '回到电影机位',20,MILK,True)
    box(1477,28,92,58)
    t(1523,56,'操作',19,MILK,True,'mm')
    box(30,801,1539,72,(6,16,22,229))
    box(41,811,123,52,MINT,None)
    t(102,836,'暂停' if st.playing else '播放',21,CALM,True,'mm')
    t(235,836,'下一镜',20,MILK,True,'mm')
    t(1137,836,{1.:'1×',.5:'½×',.25:'¼×'}[st.speed],22,MINT,True,'mm')
    t(1251,836,('原声' if st.speed==1. else '慢放静音') if st.sound else '静音',19,MINT if st.sound else SMOKE,True,'mm')
    t(1385,836,'本镜循环' if st.loops else '连播',19,MILK,True,'mm')
    t(1506,836,'白模' if not st.clay else '材质',19,MILK,True,'mm')
    for x in (1192,1323,1448):d.line((x,826,x,848),fill=(126,140,144,166))
    if not st.playing and not st.help:
        box(30,720,403,52)
        t(50,746,'←  →  逐帧     拖动旋转     滚轮拉近',18,MILK)
    if st.notice:
        box(602,102,395,52)
        t(800,127,st.notice,18,MILK,False,'mm')
    if st.help:
        box(431,150,738,523,(6,15,20,243))
        t(475,200,'表演观察',28,MILK,True)
        t(1123,201,'点击返回',18,SMOKE,False,'rm')
        for j,(a,b) in enumerate([('空格    /    左右键','暂停或播放    /    逐帧查看'),
              ('Tab    /    0','自由视角与电影近景    /    电影全幅'),
              ('左拖    /    右拖    /    滚轮','旋转    /    平移    /    缩放'),
              ('1    2    3    4    5','正脸    侧脸    半身    全身    背后'),
              ('R    /    Home    /    L','下一镜    /    重播    /    循环本镜'),
              ('M    /    T    /    O','原声    /    变速    /    自动绕看'),
              ('V    /    P    /    H    /    F11','白模    /    截图    /    界面    /    全屏')]):
            t(475,258+47*j,a,18,MINT,True);t(786,258+47*j,b,18,MILK)
        t(475,618,'B 切换动态皮肤纹理。未拍到的部分按已知轮廓补建。',17,SMOKE)
    return np.asarray(im)
class Rehearsal(Surface):
    def __init__(self,w,h):
        super().__init__(w,h)
        self.composite=g.Shader(full,'''in vec2 tc;out vec4 result;
uniform sampler2D pic,overlay;
uniform float tick,show;
void main(){
    vec2 pt=vec2(tc.x,1.-tc.y);
    vec4 ui=texture(overlay,pt);
    vec3 C=mix(texture(pic,tc).rgb,ui.rgb,ui.a);
    vec2 p=pt*vec2(1600,900);
    if(show>.5 && p.x>326. && p.x<1080. && abs(p.y-837.)<12.){
        float x=337.+733.*tick;
        float line=1.-smoothstep(1.66,2.5,length(p-vec2(clamp(p.x,337.,1070.),837.)));
        vec3 a=vec3(.54,.938,.824);
        C=mix(C,p.x<x?a:vec3(.194,.271,.311),line);
        C=mix(C,a,1.-smoothstep(6.,6.78,length(p-vec2(x,837.))));
    }
    result=vec4(C,1.);
}''')
    def render(self,st,ss):
        tex=st.stage.render(st.cam(),ss=ss,diagnostic=st.clay,display=True)
        if self.cached!=st.stamp():
            p=np.ascontiguousarray(hud(st))
            g.ActiveTexture(33984)
            g.BindTexture(g.T2,self.ui.tex)
            g.TexSubImage2D(g.T2,0,0,0,1600,900,g.RGBA,g.U8,g.pointer(p))
            self.cached=st.stamp()
        self.composite.draw(self.out,pic=tex,overlay=self.ui,tick=st.progress,show=float(st.hud))
        if g.GetError():raise RuntimeError('Rehearsal display failed')
def verify(st,s):
    output=Path(sys.argv[sys.argv.index('--capture')+1]) if '--capture' in sys.argv else None
    if output:output.mkdir(parents=True,exist_ok=True)
    def render(tag):
        s.render(st,3 if output else 1)
        im=s.out.read()
        assert im.std()>9. and im.max()>67
        if output and tag:Image.fromarray(im).save(output/('v-'+str(tag)+'.jpg'),quality=96,subsampling=0)
        return im
    print('Audio format available',st.voice.can_play(),len(st.voice.wav),'clips',flush=True)
    st.clock=34.;st.evaluate();render('start')
    st.key(32);assert not st.playing
    st.key(72)
    if st.stage.skin:
        before=render('')
        st.key(ord('B'))
        fixed=render('fixed')
        assert not st.stage.skin.on and np.mean(np.abs(fixed.astype(int)-before))>.4
        st.key(ord('B'));assert st.stage.skin.on and np.array_equal(before,render(''))
        for n in (29703.,29702.75,29718.5,29746.,29701.,29735.):
            st.clock=n-st.a;st.evaluate()
            layer=st.stage.skin
            assert layer.available and layer.tags[0]==int(n)
            if layer.lids:
                assert layer.lids.available and layer.lids.tags==layer.tags
            if n%1:assert layer.tags[1]==int(n)+1 and abs(layer.cursor-n%1)<.0001
        print('PASS fixed/detail A/B, backward seek, subframe UV timing')
    for k in st.track.clips:
        st.select(st.track.clips.index(k));st.mode='cut'
        st.clock=(st.b-st.a)//2;st.evaluate()
        a=render(k)
        st.key(9);b=render('')
        assert np.max(np.abs(a.astype(int)-b))<2,(k,np.max(np.abs(a.astype(int)-b)))
        st.drag(-148.,6.,False);st.zoom(.2);st.drag(8.,-4.,True)
        assert np.abs(render('').astype(int)-a).mean()>1.
        st.key(9);assert np.array_equal(render(''),a)
        st.key(48);a=render('')
        st.key(9);assert np.max(np.abs(a.astype(int)-render('')))<2
        st.key(9)
    st.select(0)
    st.key(72);st.click(1493,65);assert st.help;render('help')
    st.key(27);assert not st.help and not st.quit
    assert st.click(723,835) and st.scrubbing
    st.scrub(1070.);st.end_scrub();assert st.frame==29746
    st.key(39);assert st.frame==29701
    st.key(37);assert st.frame==29746
    st.key(36);assert st.frame==29701
    st.key(32);st.key(84)
    st.tick(.1);assert abs(st.clock-1.2)<1e-6
    st.key(84);st.key(84)
    st.click(1366,850);st.tick(2.);assert st.k==37
    st.key(76);st.tick(2.);assert st.k==39
    st.suspend();assert st.playing==False
    st.select(0);st.clock=34.;st.evaluate()
    for i in range(1,6):st.key(48+i);render('preset'+str(i))
    st.key(9);assert st.mode=='cut';render('pause')
    st.key(86);render('clay')
    st.key(86);st.key(72);st.key(32)
    st.select(0);costs=[]
    seen=set()
    for n in range(sum(b-a for a,b in st.track.info.values())):
        ts=time.perf_counter()
        st.tick(1./24.);s.render(st,1);g.Finish()
        costs.append((time.perf_counter()-ts)*1000)
        seen.add(int(st.frame))
        if st.stage.skin:
            layer=st.stage.skin
            assert layer.tags[0]==int(st.frame)
            if layer.lids:assert layer.tags==layer.lids.tags
    assert seen=={n for a,b in st.track.info.values() for n in range(a,b)},len(seen)
    print('PASS 6 tracks, clocks, drag seek, pause steps, exact Tab detach, five views, HUD and clay modes')
    print('GL 1 sample ms/frame median, p95, p99',np.round(np.percentile(costs,[50,95,99]),2),'mean',round(np.mean(costs),3),flush=True)
def main():
    w=1280 if '--eco' in sys.argv else 1920
    h=w*9//16
    st=Play(Portrait(w,h,True,True));s=Rehearsal(w,h)
    try:
        if '--test' in sys.argv:return verify(st,s)
        if '--repeat' in sys.argv:st.loops=True
        run(st,s,'入画   /   表演观察      空格 暂停      拖动 旋转      Tab 机位切换      M 原声      H 隐藏界面')
    finally:st.voice.close()
if __name__=='__main__':main()

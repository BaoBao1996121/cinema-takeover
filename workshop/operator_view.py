"""Independent clocks for the camera, the guided tour, and the absolute movie timeline."""
from pathlib import Path
from functools import lru_cache
import math,time
from PIL import Image,ImageFont,ImageDraw
import numpy as np
import cut,world as W,focus,rupture
from world import START,END,MARKS,nearest,camera_view,V,unit
TEXT=['自由镜头','全景','02 号舱','09 号舱','观察舱','伴飞','环形桁架','仰看升空','云海','远景','随分镜','港区上空','海岸栈桥','02 舱内','乘员近景','外壁','港区现场','残舱追踪','点选跟随','观察机座舱']
RATES=[-4.,-1.,-.25,.1,.25,.5,1.,2.,4.,8.,16.,32.]
CARDS=[(1141.2,11,'赤道港'),(1169.5,7,'太空电梯点火'),(1292.4,10,'机库疏散'),(1343.6,10,'地面指挥塔'),
       (1532.,5,'云中伴飞'),(1674.56,10,'九号舱外壁'),(1678.25,3,'解体瞬间'),(1678.25,4,'隔窗目击'),
       (1900.56,10,'舱内失重'),(1702.52,10,'残舱坠落'),(2035.16,10,'桁架解体'),(1680.4,10,'失联警报')]
def box(i):
    x=84+i%4*364;y=147+i//4*219
    return (x,y,x+338,y+191)
def clock(t):
    n=round(t*24)
    return '%02d:%02d:%02d'%(n//1440,n//24%60,n%24)
def ramp_seconds(elapsed,delay,seconds):
    """Integral of a smooth 0..1 speed ramp, measured in seconds."""
    live=max(0.,elapsed-delay)
    x=min(1.,live/seconds)
    return seconds*x*x*x*(1.-.5*x)+max(0.,live-seconds)

class Controls:
    def __init__(self):
        self.short_edit=False
        self.film=False;self.site=0;self.site_frame=-1
        self.layer_pref={10:False}
        self.presentation='';self.capture_ok=True
        self.loopshot=None;self.exhibit=False
        self.t=1678.25;self.rate=6;self.paused=True;self.mode=3;self.base=3;self.compare=False
        self.spatial=False;self.mixer=None;self.pip=False;self.audio=False;self.monitor=None;self.track=None;self.help=False;self.visible=True;self.fs=False;self.quit=False;self.grab=0
        self.fov=1.;self.cam=camera_view(self.t,self.mode);self.serial=0
        self.movie=False;self.gallery=False;self.reel=None;self.part=-1;self.tempo=1.;self.ground=None
        self.book=self.focus=self.glide=None;self.roll=0.
        self.lens_distance=None;self.anchor=None;self.lock=None;self.code=None;self.snap=False;self.toast='';self.until=0.;self.slots={};self.suspended=True
        self.speed_step=0;self.flight_time=0.;self.flight_vector=None
        self.scrub_hover=False;self.clean_intro=False
        self.last_speed=0.;self.hold_keys=False
    @property
    def enable_capture(self):
        return self.film and self.layer_pref.get(cut.index(self.t),True)
    def surface(self):
        if self.movie:self.leave_movie()
        if not self.capture_ok:self.notice('本机未连接影像缓存，仍可查看实体模型');return
        self.compare=False
        self.layer_pref[cut.index(self.t)]=not self.enable_capture
        self.notice('已打开影像投影   ·   Shift + V 切换' if self.enable_capture else '仅看三维模型   ·   Shift + V 切换')
    def showcase(self,number=28119,play=False):
        self.film=True;self.reel=None;self.gallery=False;self.help=False;self.movie=False
        self.compare=False;self.paused=not play;self.rate=6;self.loopshot=None
        self.t=number/24.;self.setmode(10)
        self.layer_pref[cut.index(self.t)]=not (28045<=number<28127)
        self.focus=self.book=None
        self.exhibit=True
        self.notice('右键拖动环绕    ·    V 对照原片    ·    T 从升空开始' if 28045<=number<28127 else '按住 A 或 D 横移    ·    Tab 回电影机位    ·    空格播放')
    def notice(self,s):
        self.serial+=1;self.toast=s;self.until=time.perf_counter()+2.
    def tick(self,dt):
        if self.toast and time.perf_counter()>self.until:self.toast='';self.serial+=1
        if self.glide is not None:
            if self.paused:focus.advance(self,dt);return
            self.glide=None
        if not self.paused:self.focus=None;self.lens_distance=None
        if self.reel is not None:
            if not self.paused:self.reel+=dt*RATES[self.rate]
            self.reel=max(0.,self.reel)
            if self.short_edit:
                import premiere
                duration=premiere.DURATION
                self.t,self.cam,self.part,self.tempo=premiere.view(self.reel)
            else:
                duration=cut.DURATION
                self.t,self.cam,self.part,self.tempo=cut.sample(self.reel)
            if self.reel>=duration or (self.reel==0 and self.rate<3):
                self.paused=True;self.manual()
            return
        if not self.paused:
            self.compare=False
            self.t=min(END,max(START,self.t+RATES[self.rate]*dt))
            if self.loopshot is not None:
                a,b=self.loopshot
                self.t=a+(self.t-a)%(b-a)
            if self.t in (START,END):self.paused=True
        if self.mode==18:
            centre=self.anchor(self.t)
            if centre is None:
                self.manual();self.notice('目标已离开场景，转为自由镜头')
            else:
                self.cam=W.look(centre+self.lock,centre,self.cam[4])
            return
        if self.mode==19 and not 1997.<self.t<2026.:self.setmode(10)
        if self.mode==17:
            if not rupture.TIME<=self.t<=rupture.LAST:
                self.setmode(3)
                return
            if self.lock is not None:
                centre=rupture.corner(self.t)
                self.cam=W.look(centre+self.lock,centre,650.)
                return
        if self.mode:self.cam=camera_view(self.t,self.mode)
        elif self.ground is not None:
            e,d,r,q,f=self.cam;e=e.copy()
            e[2]=self.ground-W.altitude(self.t)*1000.
            self.cam=(e,d,r,q,f)
    def end_intro(self):
        if self.clean_intro:self.visible=True
        self.clean_intro=self.short_edit=False
    def setmode(self,m):
        self.end_intro()
        self.hold_keys=False
        self.lens_distance=None
        self.lock=None
        if m==17 and not rupture.TIME<=self.t<=rupture.LAST:m=3
        self.focus=self.glide=None
        self.movie=False;self.compare=False;self.reel=None;self.tempo=1.
        self.flight_time=0.;self.flight_vector=None;self.last_speed=0.
        self.ground=None
        saved=self.site
        self.site=0;self.site_frame=cut.index(self.t)
        if self.film and m in (2,10):
            from immersion import zones
            self.site=zones(self.t)
            if m==2 and self.site<=0:self.site=saved if saved>0 and 1163.<=self.t<1240. else 0
        self.mode=self.base=m;self.fov=1.;self.cam=camera_view(self.t,m);self.serial+=1
    def manual(self):
        self.end_intro()
        if self.movie:self.leave_movie()
        if not self.mode:return
        if self.reel is not None:
            if self.tempo==0:self.paused=True
            self.reel=None;self.tempo=1.
        if self.film and self.mode==10:
            from immersion import zones
            self.site=zones(self.t);self.site_frame=cut.index(self.t)
        self.mode=0
        eye,d,r,q,f=self.cam
        self.yaw=math.atan2(d[0],d[1]);self.pitch=math.asin(np.clip(d[2],-1,1))
        h=eye[2]+1000.*W.altitude(self.t)
        self.roll=math.atan2(r[2],q[2])
        self.ground=h if self.base in (11,12,16) or (abs(h)<1100. and np.linalg.norm(eye[:2])>250) else None
    def director(self):
        # A cut changes position but never seeks, unpauses, or changes playback speed.
        held=self.hold_keys or self.flight_vector is not None
        if self.movie:self.leave_movie()
        else:self.setmode(10)
        self.hold_keys=held
        self.grab=0
    def take(self):
        self.hold_keys=False;self.compare=False
        self.grab=0
        self.manual()
        self.serial+=1
    def flip(self):
        if self.movie or self.mode==10 or self.reel is not None:self.take()
        else:self.director()
    def ride(self):
        # Change only the reference frame, preserving the exact eye position and lens.
        self.take()
        if self.ground is None:
            self.ground=float(self.cam[0][2]+1000.*W.altitude(self.t))
        else:self.ground=None
        self.flight_time=0.
        self.notice('已随电梯同步升降' if self.ground is None else '已切换为相对地面飞行')
    def speed(self,delta):
        self.speed_step=max(-3,min(3,self.speed_step+delta))
        self.notice('飞行速度  × %g    ·    Shift + 滚轮调速'%(2.**self.speed_step))
    def navigate(self,a,b,c,dt,fast=False,fine=False):
        direction=(a,b,c)
        if not any(direction):
            self.flight_time=0.;self.flight_vector=None;self.last_speed=0.;self.hold_keys=False
            return
        if self.gallery or self.code is not None or self.help or self.hold_keys:return
        self.manual()
        # Pick the movement scale on key-down. Crossing the elevator hull
        # mid-flight must not silently turn an outdoor sprint into a walk.
        pos=self.cam[0]
        cabin=min(np.linalg.norm(pos-W.BRIDGE),np.linalg.norm(pos-W.P2))
        height=pos[2]+1000.*W.altitude(self.t)
        rising=c>0 or self.cam[1][2]>.42
        if self.flight_vector is None or sum(u*v for u,v in zip(direction,self.flight_vector))<=0:
            self.flight_time=0.
        if self.flight_time==0.:
            near=min(cabin,np.linalg.norm(pos-W.P9))
            if cabin<10. or (self.base==19 and np.linalg.norm(pos-W.air(self.t,14)[0])<10.):
                self.scale_zone='interior'
            elif self.ground is not None and -10.<height<20. and not rising:
                self.scale_zone='floor'
            else:self.scale_zone='close' if near<32. else 'open'
            self.start_eye=pos.copy()
        elif self.scale_zone=='interior' and np.linalg.norm(pos-self.start_eye)>11.:
            self.scale_zone='close';self.flight_time=0.
        elif self.scale_zone=='floor' and (rising or height>22.):
            self.scale_zone='open';self.flight_time=0.
        self.flight_vector=direction
        dt=min(.09,max(0.,dt))
        start=self.flight_time
        self.flight_time+=dt
        def travel(low,high,delay,duration):
            # Integrate across the frame, including the optional speed ceiling.
            factor=2.**self.speed_step
            low=min(4000.,low*factor);high=min(4000.,high*factor)
            span=ramp_seconds(self.flight_time,delay,duration)-ramp_seconds(start,delay,duration)
            return low*dt+(high-low)*span
        if self.film and self.base==10 and self.site_frame==cut.index(self.t) and not fast and self.site<=0 and self.enable_capture:
            from immersion import distance as capture_distance
            metres=capture_distance(self.t,self.site)
            distance=travel(metres*(.009 if fine else .047),metres*(.039 if fine else .65),.64,1.88)
        elif fine:distance=.92*dt
        elif self.film and self.site>0 and not fast and cabin>12.:
            distance=travel(6.56,504.,.57,1.91)
        elif self.scale_zone=='interior':distance=(15. if fast else 3.4)*dt*2.**self.speed_step
        elif fast:distance=travel(600.,2000.,.23,1.35)
        elif self.scale_zone=='floor':distance=travel(7.,44.,.30,1.32)
        else:distance=travel(16. if self.scale_zone=='close' else 48.,500.,.30,1.32)
        self.last_speed=distance/dt if dt else 0.
        if distance:self.fly(a,b,c,distance)
    def turn(self,x,y):
        self.glide=None
        self.compare=False;self.manual()
        self.yaw+=x*.004/self.fov;self.pitch=max(-1.556,min(1.556,self.pitch-y*.004/self.fov))
        e,d,r,q,f=self.cam
        a=self.yaw;p=self.pitch
        d=V(math.sin(a)*math.cos(p),math.cos(a)*math.cos(p),math.sin(p))
        r=V(math.cos(a),-math.sin(a),0.)
        q=np.cross(r,d);b=self.roll
        self.cam=(e,d,r*math.cos(b)+q*math.sin(b),q*math.cos(b)-r*math.sin(b),f);self.serial+=1
    def fly(self,a,b,c,step):
        self.glide=None
        self.compare=False;self.manual()
        e,d,r,q,f=self.cam
        vec=unit(a*d+b*r+V(0.,0.,c))
        self.cam=(e+step*vec,d,r,q,f);self.serial+=1
        if self.ground is not None:self.ground+=step*vec[2]
    def view(self):return (*self.cam[:4],self.cam[4]*self.fov)
    def seek(self,t):
        if self.loopshot is not None and not self.loopshot[0]<=t<self.loopshot[1]:self.loopshot=None
        self.focus=self.glide=None
        if self.reel is not None:self.manual()
        self.t=min(END,max(START,t));self.tick(0.);self.serial+=1
    def cue(self,i):
        if self.film and i==0:self.showcase();return
        self.seek(MARKS[i][0]-(.0 if self.paused else 2.))
        self.setmode([7,16,5,8,3,13,5,6][i])
    def leave_movie(self):
        frame=self.monitor.img if self.monitor else None
        self.movie=False
        if frame is not None and abs(frame[0]-self.t*24)<24:self.seek(frame[0]/24.)
        self.setmode(10)
    def ascent(self):
        self.seek(1166.5);self.setmode(2)
        self.paused=True;self.rate=6
        self.notice('空格  跟着电梯升空     ·     左拖转向     ·     Tab 回电影镜头')
    def premiere(self):
        self.setmode(10)
        self.short_edit=True
        self.gallery=False
        self.reel=0.
        self.paused=False
        self.rate=6
        self.help=False
        self.tick(0.)
    def tour(self):
        if self.reel is not None:self.manual();return
        self.setmode(10);self.reel=0.;self.paused=False;self.rate=6;self.help=False;self.tick(0.)
    def select(self,i):
        t,m,_=CARDS[i];self.gallery=False;self.paused=True;self.rate=6
        self.seek(t);self.setmode(m);self.grab=0
    def timecode(self):
        self.code='';self.suspended=self.paused;self.paused=True;self.visible=True
        self.help=self.gallery=self.compare=False;self.grab=0;self.toast='';self.serial+=1
    def digit(self,k):
        if k==27:
            self.paused=self.suspended;self.code=None
        elif k==8:self.code=self.code[:-1]
        elif k==13:
            z=self.code.ljust(6,'0')
            m,s,f=int(z[:2]),int(z[2:4]),int(z[4:])
            dest=m*60+s+f/24.
            if len(self.code) not in (4,6) or s>=60 or f>=24 or not START<=dest<=END:
                self.notice('请输入 19:00:00 至 34:05:00 的时间码，帧数为 00 至 23')
                return
            self.code=None;self.toast='';self.paused=True;self.seek(dest);self.setmode(10)
        elif (48<=k<=57 or 96<=k<=105) and len(self.code)<6:
            self.code+=str(k-(96 if k>=96 else 48))
    def key(self,k,shift=False):
        self.serial+=1
        if self.code is not None:self.digit(k);return
        if k in (120,ord('Z')) or (k==27 and self.gallery):
            if self.gallery:self.gallery=False;self.paused=self.suspended
            else:
                self.gallery=True;self.suspended=self.paused;self.paused=True;self.visible=True
                self.compare=False;self.help=False
            return
        if self.gallery:
            if 112<=k<=119:self.gallery=False;self.cue(k-112)
            elif k==ord('Y'):self.gallery=False;self.reel=None;self.tour()
            elif 49<=k<=57:self.select(k-49)
            return
        if k==27:
            if self.help:self.help=False
            elif self.compare:self.compare=False
            elif self.movie:self.leave_movie()
            else:self.quit=True
        elif k==8:focus.back(self)
        elif k==32:
            if self.compare:self.compare=False
            if self.t==END and RATES[self.rate]>0:self.seek(START)
            if self.t==START and RATES[self.rate]<0:self.seek(END)
            self.paused=not self.paused
        elif k in (37,39):self.seek(self.t+(1 if k==39 else -1)*(10 if shift else 1))
        elif k in (188,190):
            self.paused=True;self.seek(self.t+(1 if k==190 else -1)/24.)
        elif k==36:self.seek(START)
        elif k==35:self.seek(END)
        elif k==13:
            if self.movie:self.leave_movie()
            else:
                self.setmode(10);self.movie=True;self.help=False;self.visible=True
        elif k==ord('O') and not shift:
            if not 2007.0<=self.t<2014.0:
                self.paused=True;self.seek(48250/24.)
            self.setmode(19)
            self.notice('观察机座舱    ·    空格播放    WASD 离座    R 回到舱内')
        elif k==ord('Y') and shift:self.premiere()
        elif k==ord('Y'):self.tour()
        elif k==ord('N'):
            self.seek(cut.hop(self.t,-1 if shift else 1))
            if not self.movie:self.setmode(10)
        elif k==ord('P'):self.pip=not self.pip;self.visible=True;self.movie=False;self.compare=False
        elif k==ord('M'):
            if shift:self.spatial=not self.spatial;self.audio=False
            else:self.audio=not self.audio;self.spatial=False
        elif self.film and k==ord('V') and shift:self.surface()
        elif self.film and k==ord('U') and not shift:self.showcase(28032)
        elif self.film and k==ord('T') and shift:
            if self.loopshot is None:
                row=cut.shots[cut.index(self.t)]
                self.loopshot=row['frame']/24.,row['end']/24.
                self.paused=False;self.compare=False
                self.notice('正在循环当前镜头    ·    Shift + T 取消')
            else:self.loopshot=None;self.notice('已恢复连续剧情')
        elif self.film and k==ord('T') and (self.site>0 or cut.index(self.t) in (8,9,10,11,12,13,14)):
            self.showcase(28045,True)
        elif k==ord('V'):
            if self.compare:self.compare=False
            else:
                if self.movie:self.leave_movie()
                self.paused=True;self.seek(round(self.t*24)/24.);self.compare=True
        elif k==ord('C'):self.director()
        elif k==ord('G') and shift:self.ride()
        elif k in map(ord,'GOBUX'):self.setmode(dict(C=10,G=11,O=12,B=13,U=14,X=16)[chr(k)])
        elif k==ord('R'):self.setmode(self.base)
        elif k==ord('H'):self.visible=not self.visible;self.clean_intro=False;self.help=False
        elif k in (191,ord('I')):self.compare=False;self.help=not self.help;self.visible=True;self.grab=0
        elif k==ord('F') or k==122:self.fs=not self.fs
        elif k==123:
            if self.mode in (17,18):self.manual();return
            if not rupture.TIME<=self.t<=rupture.LAST:
                self.seek(1678.25);self.paused=True;self.rate=6
            self.setmode(17)
            self.notice('已锁定 09 号残舱    ·    右拖环绕    /    WASD 脱离')
        elif k==121:
            if self.movie:self.leave_movie()
            self.compare=False;self.paused=True;self.snap=2 if shift else 1
        elif 49<=k<=57 and shift:
            self.slots[k]=self.t,self.view(),self.base
            self.notice('已记住机位和时刻    ·    Ctrl + '+chr(k)+'  返回')
        elif 49<=k<=57:
            self.setmode(k-48)
            if k==50:self.notice('已同步 %02d 号舱    ·    左拖看四周    ·    Tab 回电影镜头'%(self.site if self.site>0 else 2))
        elif 112<=k<=119:self.cue(k-112)
        elif k==ord('0'):self.take()
        elif k in (219,221):self.rate=max(0,min(len(RATES)-1,self.rate+(1 if k==221 else -1)))
        elif k==ord('J'):self.rate=1;self.paused=False
        elif k==ord('L'):self.rate=6;self.paused=False
        elif k==ord('K'):self.paused=True
        elif k==ord('T'):
            self.rate=6
            if self.reel is not None:self.manual()
            self.seek(MARKS[nearest(self.t)][0]-3.)
            self.paused=False
        elif k==9:
            if shift:self.setmode(self.base%16+1)
            else:self.flip()
    def restore(self,k):
        if k not in self.slots:self.notice('用 Shift + '+chr(k)+'  保存机位');return
        t,pose,m=self.slots[k];self.paused=True;self.gallery=False;self.seek(t);self.setmode(m)
        self.cam=pose;self.manual()
    def mouse(self,x,y,down,right=False):
        if self.gallery:
            if down:
                for i in range(len(CARDS)):
                    l,a,r,b=box(i)
                    if l<x<r and a<y<b:self.select(i);return
                if y>788 or y<125:self.key(120)
            return
        if down:
            if self.visible and not right:
                from cockpit import hit
                if hit(self,x,y):return
            if self.help:
                self.key(ord('I'));return
            self.grab=2 if y>837 and self.visible and not self.help else (3 if right else 1)
            self.ox,self.oy=x,y
            if self.grab==2:self.paused=True
            if self.grab==3 and self.mode in (17,18):
                self.grab=4;self.compare=False
                return
            if self.grab==3:
                self.compare=False;self.manual()
                e,d,*_=self.cam
                options=[W.P9,W.P2,W.BRIDGE,V(0,0,W.ring_z(self.t))]
                self.pivot=min(options,key=lambda p:np.linalg.norm(p-e)*(.12+np.linalg.norm(unit(p-e)-d)**2))
                if self.base in (11,12,16) or self.ground is not None:self.pivot=e+d*max(90.,np.linalg.norm(e[:2]))
                elif self.base in (13,14,4,19):self.pivot=e+d*3.
                elif self.base==5:self.pivot=e+d*25.
                if self.focus is not None:self.pivot=self.focus
                if self.film and self.site>0 and self.focus is None:self.pivot=W.P2
                if self.film and self.base==10 and self.site<=0 and self.focus is None:
                    from immersion import distance as capture_distance
                    self.pivot=e+d*capture_distance(self.t,self.site)
                self.radius=max(.22,np.linalg.norm(e-self.pivot))
                # Save the full offset in camera coordinates. A principal point
                # off the hull centre must not snap on the first pixel of drag.
                _,d,r,u,_=self.cam
                self.orbit=np.stack([d,r,u])@(self.pivot-e)
        if self.grab==2:
            t=START+(x-54)/1492*(END-START)
            nearest_t=MARKS[nearest(t)][0]
            if down and abs(nearest_t-t)<5:t=nearest_t
            self.seek(t)
        elif self.grab==4 and self.mode in (17,18):
            delta=self.cam[0]-(self.anchor(self.t) if self.mode==18 else rupture.corner(self.t))
            a=math.atan2(delta[1],delta[0])-(x-self.ox)*.006/self.fov
            radius=np.linalg.norm(delta)
            v=np.clip(math.asin(delta[2]/radius)+(y-self.oy)*.006/self.fov,-1.54,1.54)
            self.lock=radius*V(math.cos(a)*math.cos(v),math.sin(a)*math.cos(v),math.sin(v))
            self.ox,self.oy=x,y;self.tick(0.);self.serial+=1
        elif self.grab in (1,3):
            if x!=self.ox or y!=self.oy:
                slow=.099 if self.film and self.base==10 and self.site<=0 and self.enable_capture else 1.
                self.turn((x-self.ox)*slow,(y-self.oy)*slow)
                if self.grab==3:
                    e,d,r,q,f=self.cam
                    self.cam=(self.pivot-self.orbit@np.stack([d,r,q]),d,r,q,f)
                    if self.ground is not None:self.ground=self.cam[0][2]+1000*W.altitude(self.t)
            self.ox,self.oy=x,y


def font(n,bold=False,mono=False):
    for f in (('consolab.ttf','consola.ttf') if mono else (('msyhbd.ttc','msyh.ttc') if bold else ('msyh.ttc','simhei.ttf'))):
        try:return ImageFont.truetype(f,n)
        except OSError:pass
    return ImageFont.load_default(size=n)
FT=[font(20,True),font(16),font(25,True,True),font(17,True),font(16,True,True),font(14,False),font(31,True)]
cyan='#92f4df';pale='#d4e2e7';orange='#ffb776'
@lru_cache(maxsize=1)
def cards():
    f=Path(__file__).with_name('chapters.jpg')
    return Image.open(f).convert('RGB') if f.exists() else Image.new('RGB',(1352,573))
def hud(cn):
    im=Image.new('RGBA',(1600,900));b=ImageDraw.Draw(im)
    def text(x,y,s,j=1,color='white',anchor='lm'):
        b.text((x,y),s,font=FT[j],fill=color,anchor=anchor,stroke_fill=(0,0,0,70),stroke_width=1)
    video=cn.monitor.img if cn.monitor else None
    ready=video and abs(video[0]-round(24*cn.t))<=(0 if cn.paused else 18)
    wait='本地原片不可用    ·    按回车返回现场' if cn.monitor and cn.monitor.error else '定位原片画面…'
    if cn.movie:
        b.rectangle((0,0,1599,899),fill=(3,7,10,255))
        if ready:im.paste(video[1],(0,162))
        else:text(800,450,wait,0,pale,'mm')
        text(800,128,'本地原片     ·     Enter  返回电影镜头     /     Tab  自由探索',3,orange,'mm')
    if not cn.visible:return im
    ctime=video[0]/24. if cn.movie and ready else cn.t
    from cockpit import chrome
    chrome(im,cn,ctime)
    if cn.pip and not cn.movie:
        b.rounded_rectangle((1053,101,1558,320),9,fill=(4,12,18,233))
        if ready:
            n,img=video;im.paste(img.resize((488,176),Image.Resampling.BILINEAR),(1062,110))
            text(1068,301,'本地原片   /   '+clock(n/24.)+'      Enter  放大      P  关闭',1,pale)
        else:text(1090,202,wait.split('    ')[0],1,pale)
    if cn.spatial:
        msg='Shift + M   现场声' if not cn.paused and not cn.movie and cn.rate==6 and cn.tempo==1. else 'Shift + M   现场声仅在三维 1 倍速播放'
        if cn.mixer and cn.mixer.error:msg='现场声不可用'
        text(54,151 if not cn.paused else 106,msg,1,pale)
    if cn.audio:
        msg='M   本地原声' if not cn.paused and cn.rate==6 and cn.tempo==1. else 'M   原声仅在 1 倍速播放'
        if cn.track and cn.track.error:msg='M   本地原声不可用'
        text(54,151 if not cn.paused else 106,msg,1,pale)
    if not cn.movie and cn.mode==3 and cn.t>1691.:
        text(54,181,'09 号舱已解体    ·    按 F5 回看',3,orange)
    if cn.lens_distance:
        text(54,210,'对焦距离   %.2f m    ·    Shift + 左键重新对焦    /    Shift + F 关闭'%cn.lens_distance,3,cyan)
    if cn.toast and not cn.help:
        b.rounded_rectangle((508,104,1092,151),7,(4,12,18,220))
        text(800,127,cn.toast,3,cyan,'mm')
    if cn.code is not None:
        z=cn.code.ljust(6,'_')
        b.rounded_rectangle((511,324,1089,523),12,(3,13,18,244),outline=(115,176,186,150))
        text(800,364,'定位到原片时刻     /     分  秒  帧',0,cyan,'mm')
        text(800,418,z[:2]+' : '+z[2:4]+' : '+z[4:],6,'white','mm')
        text(800,482,'输入 4 或 6 位数字     ·     Enter  定位     /     Esc  取消',3,pale,'mm')
    if cn.help:
        from cockpit import shortcuts
        shortcuts(im)
    if cn.gallery:
        b.rectangle((0,0,1600,900),fill=(3,11,16,237))
        text(84,85,'太空电梯   /   选择现场',6)
        text(1515,86,'12 个入口     ·     19:00 — 34:05     /     24 FPS',3,cyan,'rm')
        for j,(t,m,title) in enumerate(CARDS):
            l,a,r,bm=box(j);x=j%4*338;y=j//4*191
            im.paste(cards().crop((x,y,x+338,y+191)),(l,a))
            b.rectangle((l,a,l+89,a+28),fill=(4,14,19,245))
            text(l+9,a+14,clock(t),4,cyan)
            b.rectangle((l,bm-38,r-1,bm),fill=(3,12,18,235))
            text(l+12,bm-19,title,3)
            text(r-12,bm-19,'%.2d'%(j+1),4,pale,'rm')
        text(84,840,'点击画面进入对应时刻      /      空格播放，拖动鼠标接管摄影机',1,pale)
        text(1515,840,'Y   导览          Z   返回',3,cyan,'rm')
    return im

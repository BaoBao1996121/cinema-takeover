"""One reversible programme. Camera, playback, sound and inspection controls."""
import time
import math
import numpy as np
from cutlist import Edit,FPS,ROOT,EXTERIORS
from clip_audio import Voice
from dolly import Lens,Clearance
from skyride import Expanse
from cabin import Cabin
from backstage import Preparation

def mixer(edit):
    original=Edit('extended')
    sound=Voice(ROOT/'asset',{0:(0,original.length)})
    if not sound.wav:return sound
    raw=sound.wav[0];pieces=[]
    for cue in edit.rails:
        src=original.by_shot[cue.shot]
        section=raw[src.at*8000:src.until*8000]
        pieces.append(section)
        # Fade ONLY the two ends of an isolated loop. A continuous dialogue
        # sequence uses exactly the audio samples at every internal cut.
        a=np.frombuffer(section,np.int16).reshape(-1,2).copy()
        r=np.sin(np.linspace(0.,np.pi*.5,668))**2
        a[:len(r)]=np.rint(a[:len(r)]*r[:,None])
        a[-len(r):]=np.rint(a[-len(r):]*r[::-1,None])
        sound.wav[cue.shot]=a.tobytes()
    sound.wav[0]=b''.join(pieces)
    return sound

class Stages:
    def __init__(self,width=1920,edition='extended',warm=True):
        self.w=width;self.h=round(width*692/1920)
        self.edit=Edit(edition)
        self.ride=Expanse(self.w,self.h) if any(c.shot in EXTERIORS for c in self.edit.rails) else None
        self.room=Cabin(self.w,self.h) if any(c.shot not in EXTERIORS for c in self.edit.rails) else None
        self.prep=Preparation(self.room) if self.room else None
        self.cabin_gate=next((c for c in self.edit.rails if c.shot==39),None)
        self.guard=Clearance(self.ride.r.pier.motion.fleet if self.ride else None)
        self.voice=mixer(self.edit)
        if warm:self.prime()
    def prime(self):
        import gpu as g
        # Force driver specialisation while the splash screen is up.
        for cue in self.edit.rails:
            if cue.shot in EXTERIORS:
                self.ride.at(cue.shot,cue.start+(cue.length-1)//2)
                self.ride.render(ss=2 if cue.shot in (8,10) else 1,display=True,shutter=.44)
            else:
                self.room.render(*self.room.at(cue.shot,cue.start),display=True)
        if self.prep:self.prep.sample(39,self.cabin_gate.start)
        g.Finish()
    def close(self):
        self.voice.close()
        if self.prep:self.prep.close()
    def sample(self,k,n):
        if k in EXTERIORS:
            if self.prep and self.cabin_gate.at-self.edit.locate(n)<=41 and self.prep.last!=0:
                # Wake only the small CPU queues. Leave the room renderer
                # and final pixels live up to the actual cut.
                self.prep.sample(39,self.cabin_gate.start)
            return (self.ride.at(k,n),np.zeros(2)),None
        return self.room.at(k,n),self.room.flow

class Programme:
    def __init__(self,stages):
        self.stages=stages;self.edit=stages.edit
        self.voice=stages.voice;self.preroll=None
        self.lens=Lens(stages.guard)
        self.lens.gate=stages.h/stages.w
        self.time=0.;self.speed=1.;self.stuck=0.
        self.playing=True;self.free=False
        self.current=None;self.frame=-1
        self.help=self.quit=self.scrubbing=self.repeat=self.clay=self.sound=False
        self.fs=self.snap=False
        self.hud=True;self.held=set();self.captions=2
        self.version=0;self.revision=0
        self.toast='';self.until=0.
        self.last_ui=time.monotonic()+1.8
        self.awake=True;self.hint=False;self.hover=None;self.probe=None
        self.resume=False
        self.force=True
        self.set_frame()
    @property
    def progress(self):return self.frame/(self.edit.length-1.)
    @property
    def audible(self):return self.sound and self.playing and self.speed==1. and not self.scrubbing
    @property
    def show(self):return self.hud and (not self.playing or self.awake or self.scrubbing or self.help)
    @property
    def at_film_gate(self):return not self.free or (not self.lens.moved and self.released==self.frame)
    @property
    def mode(self):
        if not self.free:return '电影机位'
        if not self.air:return '舱内漫游'
        return '随舱飞行' if self.lens.anchored else '定点漫游'
    def sync(self):
        self.voice.stop()
        self.stuck=0.
        self.reveal()
        if self.audible:
            # Draw the first frame and sound HUD *before* starting the
            # sample clock, including after a seek or a silent-to-sound edit.
            if self.preroll:self.preroll(self)
            key=self.k if self.repeat else 0
            pos=self.time-(self.current.at if self.repeat else 0)
            if not self.voice.play(key,pos):
                self.sound=False;self.message('未能打开本机原声')
    def reveal(self):
        self.last_ui=time.monotonic();self.awake=True;self.version+=1
    def message(self,msg):
        self.toast=msg;self.until=time.monotonic()+2.53;self.reveal()
    def mark(self):
        self.revision+=1;self.version+=1
    def set_frame(self):
        value=int(min(self.edit.length-1,self.time+1.e-7))
        if self.frame==value and not self.force:return
        self.force=False;self.frame=value
        self.current,self.source=self.edit.sample(value)
        self.k=self.current.shot;self.air=self.k in EXTERIORS
        self.film,self.flow=self.stages.sample(self.k,self.source)
        if self.free:
            if self.lens.transit(self.k,self.source,self.film,self.flow):
                self.lens.preset(0)
                self.message('已跟随换场，仍可自由移动')
        self.mark()
    def advance(self,dt):
        pos=self.voice.clock() if self.audible else None
        next_at=self.time+dt*FPS*self.speed
        if self.audible:
            if pos is not None:
                next_at=pos+(self.current.at if self.repeat else 0.)
            self.stuck=self.stuck+dt if pos is None or next_at<=self.time+1.e-7 else .0
            if self.stuck>.46:
                self.sound=False;self.sync();self.message('音频设备无响应，已切到静音')
        c=self.current
        lo,hi=(c.at,c.until) if self.repeat else (0,self.edit.length)
        wrap=next_at>=hi-1.e-7
        self.time=lo+max(.0,next_at-hi)%(hi-lo) if wrap else next_at
        if wrap and self.free and not self.repeat:self.free=False;self.held.clear()
        self.set_frame()
        if wrap and self.audible:self.sync()
    def tick(self,dt):
        now=time.monotonic()
        if self.toast and now>=self.until:self.toast='';self.version+=1
        if self.awake and now-self.last_ui>3.35 and not self.hover:
            self.awake=False;self.version+=1
        if self.playing and not self.scrubbing:self.advance(dt)
        if self.free and not self.help and self.lens.keys(min(.076,dt),self.held):
            self.mark()
    def detach(self,announce=True):
        if self.free:return
        self.free=True
        self.toast=""
        self.lens.match(self.k,self.source,self.film,self.flow)
        self.released=self.frame
        if announce:self.message('已接管镜头   ·   再按 Tab 回到剧情')
        self.mark()
    def rail(self):
        self.free=False;self.held.clear();self.message('跟随当前电影机位');self.mark()
    def jump(self,pos):
        self.time=float(max(0,min(self.edit.length-1,round(pos))))
        self.set_frame();self.sync()
    def step(self,d):
        self.playing=False
        cue=self.current
        if self.repeat:dest=cue.at+(self.frame-cue.at+d)%cue.length
        else:dest=(self.frame+d)%self.edit.length
        self.jump(dest)
    def next(self,d):
        i=self.edit.shots.index(self.k)
        self.jump(self.edit.entries[(i+d)%len(self.edit.shots)])
    def frame_at_x(self,x):
        return round((self.edit.length-1)*max(0.,min(1.,(x-51.)/1498.)))
    def scrub(self,x):
        self.probe=self.frame_at_x(x)
        self.time=float(self.probe)
        self.set_frame();self.reveal()
    def end_scrub(self):
        if not self.scrubbing:return
        self.scrubbing=False;self.sync()
    def pause(self):
        self.playing=not self.playing;self.time=float(self.frame);self.sync()
    def suspend(self):
        self.held.clear()
        if self.playing:self.playing=False;self.time=float(self.frame);self.sync()
    def drag(self,dx,dy,right=False):
        if self.help:return
        self.detach(False)
        self.lens.turn(dx,dy,right)
        self.mark()
    def zoom(self,value,ctrl=False):
        if self.help:return
        self.detach(False)
        self.lens.dolly(value,ctrl)
        self.mark()
    def hold(self,code,down):
        if code in (16,17):
            if down:self.held.add(code)
            else:self.held.discard(code)
            return True
        if code not in (87,65,83,68,81,69):return False
        if down and not self.help:
            self.detach(False);self.held.add(code)
        else:self.held.discard(code)
        return True
    def help_card(self):
        if self.help:
            self.help=False
            if self.resume:self.playing=True;self.sync()
        else:
            self.resume=self.playing;self.suspend()
            self.hud=True;self.help=True
        self.reveal()
    def key(self,k):
        self.reveal()
        self.toast=""
        if k in (191,112) or (self.help and k in (27,32,72)):
            self.help_card();return
        if self.help:return
        if k==27:self.quit=True
        elif k==9:
            if self.free:self.rail()
            else:self.detach()
        elif k==48:self.rail()
        elif k==32:self.pause()
        elif k in (37,39):self.step(1 if k==39 else -1)
        elif k in (38,40,82):self.next(-1 if k==38 else 1)
        elif k==36:self.jump(0)
        elif k==35:self.playing=False;self.jump(self.edit.length-1)
        elif k==ord('B'):
            from captions import LABELS
            self.captions=(self.captions+1)%3
            self.message(LABELS[self.captions])
        elif k==ord('H'):
            self.hud=not self.hud;self.probe=self.hover=None
        elif k==122:self.fs=not self.fs
        elif k==ord('P'):self.snap=True
        elif k==ord('V'):self.clay=not self.clay;self.mark()
        elif k==ord('G') and self.air:
            self.detach(False)
            self.lens.anchored=not self.lens.anchored
            self.message('与舱体一起运动' if self.lens.anchored else '镜头停在原地   ·   G 随舱飞行')
        elif k==ord('C'):
            self.detach(False);self.lens.centre_subject();self.mark()
        elif k==ord('L'):
            self.repeat=not self.repeat;self.sync()
            self.message('本镜循环' if self.repeat else '整段连播')
        elif k==ord('M'):
            self.sound=not self.sound;self.sync()
            if self.sound and self.speed!=1.:self.message('恢复原速后播放原声')
        elif k in (ord('T'),188,190):
            choices=(1.,.5,.25)
            self.speed=choices[(choices.index(self.speed)+(1 if k!=190 else -1))%len(choices)]
            self.sync()
        elif 49<=k<=54:
            self.detach(False)
            self.lens.preset(k-49)
            self.mark()
    def mouse_move(self,x,y):
        if not self.hud:return
        row=hit(x,y,self.free)
        target=self.frame_at_x(x) if row=='bar' else None
        if row!=self.hover or self.probe!=target or not self.awake:
            self.hover=row;self.probe=target;self.awake=True;self.version+=1
        self.last_ui=time.monotonic()
    def click(self,x,y):
        self.reveal()
        if self.help:self.help_card();return True
        if not self.hud:
            if y<157. or y>743.:self.hud=True;return True
            return False
        what=hit(x,y,self.free)
        self.hover=what;self.probe=None
        if what=='bar':
            self.voice.stop();self.scrubbing=True;self.scrub(x)
            return True
        if what is not None:
            self.key(what);return True
        return False
    def render(self,ss=1,display=True):
        (cam,off)=self.lens.view() if self.free else self.film
        if self.air:
            s=self.stages.ride;s.s.maquette=self.clay
            gate=self.at_film_gate and not self.clay
            return s.render(cam,ss=ss,film=gate,shutter=.46 if gate else .0,display=display)
        s=self.stages.room;s.clay=self.clay
        s.dof=1. if self.at_film_gate else .218
        # Once the film has advanced, the spectator owns focus even
        # when staying still across a cut to a different speaker.
        focus=-1. if self.free and not self.at_film_gate else None
        return s.render(cam,off,ss=ss,focus=focus,display=display)
    def preview(self):
        if self.probe is None or self.hover!='bar' or self.help:return None
        c=self.edit.cue(self.probe)
        return c.shot,int(self.probe)//FPS
    def ui_key(self):
        if not self.show:return (False,)
        return (True,self.playing,self.k,self.mode,self.help,self.toast,self.fs,self.clay,self.speed,self.hover,
                self.preview(),self.lens.pick if self.free else -1,self.sound,self.repeat,self.captions,self.frame//FPS,
                self.frame if not self.playing or self.scrubbing else 0)
def hit(x,y,free=False):
    if 36.<y<126.:
        if 1067.<x<1386.:return 9
        if 1396.<x<1556.:return 191
    if 753.<y<796. and 40.<x<1561.:return 'bar'
    if 803.<y<881.:
        if 815.<y<865.:
            if free and 612.<=x<876.:return 49+int((x-612.)//44.)
            if not free and 718.<=x<874.:return 49
        for a,b,code in [(35,109,32),(119,176,38),(185,242,40),(896,1004,66),(1022,1117,84),(1131,1246,77),
                         (1260,1383,76),(1391,1487,72),(1491,1569,122)]:
            if a<=x<=b:return code
    return None

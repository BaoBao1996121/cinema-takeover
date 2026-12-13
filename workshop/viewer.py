"""Interactive pinhole camera. Time and camera state are deliberately separate."""
import time,sys,math,ctypes as c
from ctypes import wintypes as wt
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import numpy as np
import gpu as g
from scene import Stage,full,ROOT
from world import START,END,MARKS,nearest,camera_view,V,unit
import world as W,focus,cockpit
API,GD,HW,DC=g.user,g.gd,g.hw,g.hdc
P,I,U=g.P,g.I,g.U
def api(n,r,*a):return g.fn(API,n,r,*a)
api('GetClientRect',I,P,P);api('GetForegroundWindow',P);api('SetForegroundWindow',I,P)
api('GetAsyncKeyState',c.c_short,I);api('ShowWindow',I,P,I)
api('GetSystemMetrics',I,I);api('PeekMessageW',I,P,P,U,U,U)
api('SetWindowTextW',I,P,c.c_wchar_p)
api('SetWindowPos',I,P,P,I,I,I,I,U)
api('SetWindowLongPtrW',c.c_ssize_t,P,I,c.c_ssize_t)
api('TranslateMessage',I,P);api('DispatchMessageW',c.c_ssize_t,P)
api('GetCursorPos',I,P);api('ScreenToClient',I,P,P)
api('IsIconic',I,P);api('IsWindow',I,P)
g.fn(GD,'SwapBuffers',I,P)
g.gl('TexSubImage2D',None,U,I,I,I,I,I,U,U,P)
g.gl('BlitFramebuffer',None,I,I,I,I,I,I,I,I,U,U)
from operator_view import Controls, hud, clock, RATES, CARDS, cut
class Screen:
    def __init__(self,w,h):
        self.w=w;self.h=h
        self.ui=g.Tex(1600,900,32856)
        self.compose=g.Shader(full,'''in vec2 tc;out vec4 result;
uniform sampler2D pic,overlay;
void main(){
vec4 a=texture(overlay,vec2(tc.x,1.-tc.y));
result=vec4(mix(texture(pic,tc).rgb,a.rgb,a.a),1.);
}''')
        self.target=g.Target(w,h,fmt=32856)
        self.key=None
    def show(self,pic,state,width,height,copy=False):
        stamp=((state.monitor.seq,state.monitor.error) if (state.movie or state.pip) and state.monitor else -1,
               state.code,state.lens_distance,state.paused,state.mode,state.visible,state.rate,state.tempo,state.pip,state.movie,state.gallery,state.help,
               state.audio, (state.track.error if state.track else None,state.spatial,state.mixer.error if state.mixer else None), state.toast,state.part if state.reel is not None else -1,
               cockpit.key(state),round(state.t*24) if state.visible and (state.movie or state.pip) else 0)
        if stamp!=self.key:
            a=np.ascontiguousarray(hud(state))
            g.ActiveTexture(33984);g.BindTexture(g.T2,self.ui.tex)
            g.TexSubImage2D(g.T2,0,0,0,1600,900,g.RGBA,g.U8,g.pointer(a))
            self.key=stamp
            self.shown=round(state.t*24)
        elif state.visible and not state.gallery and self.shown!=round(state.t*24):
            # Clock updates are 120 x 30 instead of rebuilding 1600 x 900.
            a=cockpit.digits(state.t)
            g.ActiveTexture(33984);g.BindTexture(g.T2,self.ui.tex)
            g.TexSubImage2D(g.T2,0,cockpit.CLOCK_X,cockpit.CLOCK_Y,cockpit.CLOCK_W,cockpit.CLOCK_H,g.RGBA,g.U8,g.pointer(a))
            if (state.paused or state.scrub_hover) and not (state.movie or state.help or state.code is not None):
                a=np.ascontiguousarray(cockpit.timeline(state.t))
                g.TexSubImage2D(g.T2,0,32,841,a.shape[1],a.shape[0],g.RGBA,g.U8,g.pointer(a))
            self.shown=round(state.t*24)
        self.compose.draw(self.target,pic=pic,overlay=self.ui)
        if copy:return self.target.read()
        g.BindFramebuffer(36009,0);g.Viewport(0,0,width,height)
        l,top,a,b=rect(width,height)
        g.ClearColor(0,0,0,1);g.Clear(16384)
        g.BlitFramebuffer(0,0,self.w,self.h,l,height-top-b,l+a,height-top,16384,9729)
        GD.SwapBuffers(DC)
def rect(w,h):
    a=max(1,min(w,round(16*h/9)));b=max(1,min(h,round(w*9/16)))
    return (w-a)//2,(h-b)//2,a,b
def window(fullscreen):
    w=API.GetSystemMetrics(0);h=API.GetSystemMetrics(1)
    if fullscreen:x,y,Wd,Ht=0,0,w,h
    else:
        Wd=min(1712,int(w*.87),int(h*.80*16/9));Ht=round(Wd*9/16)
        x=(w-Wd)//2;y=(h-Ht)//2-12
    API.SetWindowLongPtrW(HW,-16,0x90000000 if fullscreen else 0x10cf0000)
    API.SetWindowPos(HW,0,x,y,Wd,Ht,0x64)
    API.ShowWindow(HW,5)
def main():
    state=Controls()
    fine='--ultra' in sys.argv
    w=1280 if '--eco' in sys.argv else 2560 if fine else 1920
    h=w*9//16
    stage=Stage(w,h);stage.display=True
    from meshbank import prepare
    prepare(stage)
    screen=Screen(w,h)
    API.SetWindowTextW(HW,'入画  /  太空电梯        Tab  分镜与自由切换      2  追上电梯      Z  场景      I  帮助')
    if '--film' in sys.argv or '--saloon' in sys.argv:
        session=stage.enable_film()
        state.showcase(28032 if '--saloon' in sys.argv else 28119)
        state.capture_ok=session.vault is not None
        API.SetWindowTextW(HW,'入画    /    07 号升空         F1  电梯     U  乘员     Tab  切换机位     V  对照     I  帮助')
    elif '--premiere' in sys.argv:
        state.premiere()
        state.visible=False;state.clean_intro=True
        state.spatial='--test' not in sys.argv
    elif '--tour' in sys.argv:state.tour()
    elif '--ascent' in sys.argv:state.ascent()
    msg=wt.MSG();area=wt.RECT()
    smoke='--test' in sys.argv
    if not smoke:window(False);API.SetForegroundWindow(HW)
    previous=last_frame=None;partial=0
    frames=0;then=time.perf_counter();changed=None
    while API.IsWindow(HW) and not state.quit:
        API.GetClientRect(HW,c.byref(area))
        width=max(1,area.right);height=max(1,area.bottom)
        now=time.perf_counter();dt=min(.09,now-then);then=now
        keydown=lambda k:bool(API.GetAsyncKeyState(k)&0x8000)
        while API.PeekMessageW(c.byref(msg),None,0,0,1):
            k=msg.wParam;m=msg.message
            if m in (16,18):state.quit=True;break
            if m==261 and k==121:continue
            if m==256 or (m==260 and k==121):
                fs=state.fs
                if not (msg.lParam & (1<<30)) or k in (37,39,188,190):
                    if state.code is not None:state.key(k)
                    elif k==ord('F') and keydown(16) and frames:focus.lens(state,stage,toggle=True)
                    elif keydown(17) and k==ord('G'):state.timecode()
                    elif keydown(17) and 49<=k<=57:state.restore(k)
                    else:state.key(k,keydown(16))
                if state.fs!=fs:window(state.fs)
                continue
            if state.code is not None and m in (513,516,512,519,522):continue
            if m in (513,516,512,519):
                dx,dy,vw,vh=rect(width,height)
                x=1600*(c.c_short(msg.lParam&65535).value-dx)/vw;y=900*(c.c_short((msg.lParam>>16)&65535).value-dy)/vh
                if m==512 and not k&3:
                    state.grab=0
                    hover=760<y<=900 and 0<=x<=1600
                    if state.scrub_hover!=hover:
                        state.scrub_hover=hover
                        state.serial+=1
                    continue
                if m==513 and keydown(16) and frames and (not state.visible or 82<y<770) and not state.gallery:
                    focus.lens(state,stage,x,y)
                    continue
                if m==519:
                    if frames and keydown(16):
                        import tracking
                        tracking.hook(state,stage,x,y)
                    elif frames:focus.aim(state,stage,x,y,keydown(17))
                    continue
                state.mouse(x,y,m!=512,m==516);continue
            if m in (514,517):state.grab=0;continue
            if m==522:
                if state.gallery or state.help:continue
                if keydown(16) or k&4:
                    state.speed(1 if c.c_short(k>>16).value>0 else -1)
                    continue
                state.fov=min(4.4,max(.63,state.fov*math.pow(1.12,c.c_short(k>>16).value/120)))
                state.serial+=1;continue
            if m in (5,15):state.serial+=1
            API.TranslateMessage(c.byref(msg));API.DispatchMessageW(c.byref(msg))
        if not API.IsWindow(HW) or state.quit:break
        if not smoke and API.IsIconic(HW):
            if state.track:state.track.target=None
            if state.mixer:state.mixer.target=None
            time.sleep(.16);continue
        if not smoke and API.GetForegroundWindow()==HW:
            a,b,z=[int(keydown(ord(i)))-int(keydown(ord(j))) for i,j in ['WS','DA','EQ']]
            state.navigate(a,b,z,dt,keydown(16),keydown(17))
        elif not smoke:state.navigate(0,0,0,0.)
        if smoke:
            if frames==1:state.key(84)
            if frames==3:state.key(52)
            if frames==6:state.turn(100,1);state.fly(1,0,1,.8)
            if frames==8:state.key(32)
            if frames==10:break
        state.tick(dt)
        if (state.movie or state.pip) and not state.monitor:
            from monitor import Stream
            state.monitor=Stream(full=True)
        if state.monitor:state.monitor.target=round(state.t*24) if (state.movie or (state.pip and state.visible)) and not state.compare and not state.gallery else None
        if state.audio and not state.track:
            from monitor import LocalAudio
            state.track=LocalAudio()
        if state.track:state.track.target=state.t if state.audio and not state.paused and state.rate==6 and state.tempo==1. else None
        if state.spatial and not state.mixer:
            from spatial_audio import Spatial
            state.mixer=Spatial()
        if state.mixer:
            live=state.spatial and not state.movie and not state.paused and state.rate==6 and state.tempo==1.
            state.mixer.target=(state.t,state.cam[0],state.cam[2]) if live else None
        # Camera motion, not the clock label or a tooltip, resets refinement.
        stage.free=state.view()
        stage.trajectory=cut.framing if state.reel is None and state.mode==10 and state.fov==1. else None
        stage.shutter=0. if state.paused or state.tempo==0. else 1.
        stage.lens_distance=state.lens_distance
        routing=stage.film_mode.select(stage,state) if state.film else None
        view=(routing,state.t,*(tuple(v) for v in stage.free[:4]),stage.free[4],state.lens_distance,
              state.paused,state.movie,state.compare,stage.shutter,stage.trajectory)
        if view!=previous:
            previous=view;last_move=now
        settle=state.paused and now-last_move>.16 and not (state.gallery or state.movie)
        tag=(state.serial,state.t,state.reel,width,height,settle,
             (state.track.error if state.track else None,state.spatial,state.mixer.error if state.mixer else None),
             (state.monitor.seq,state.monitor.error) if (state.movie or state.pip) and state.monitor else -1)
        stage.quality=(2. if fine else 1.6) if settle else (1.36 if fine else 1.)
        samples=1
        if settle:samples=16 if fine else 10
        if state.snap:samples=24 if fine else 16
        if state.lens_distance:
            samples=(40 if fine else 28) if state.snap or settle else 3
        # Give a newly pressed key a chance to interrupt any expensive still.
        progressive=settle and not (smoke or state.snap or state.compare)
        frame_key=(view,samples,stage.quality,progressive)
        if frame_key!=last_frame:partial=0
        update=partial<samples or smoke or state.snap
        if tag==changed and not update:time.sleep(.01);continue
        stage.refine_index=partial if progressive and update else None
        if not update or (state.movie and frames):
            pic=stage.out.col
            if state.movie:partial=samples
        else:
            pic=stage.render(state.t,samples)
            if state.film:state.presentation=stage.presentation
            partial=partial+1 if progressive else samples
        last_frame=frame_key
        if state.snap:
            ultra=state.snap==2;state.snap=False
            try:
                folder=ROOT/'Photos';folder.mkdir(exist_ok=True)
                filename='SEV_'+clock(state.t).replace(':','-')+'_'+str(time.time_ns())[-10:]+'.png'
                if ultra:
                    from photo import capture
                    shot=capture(stage,state.t,40 if state.lens_distance else (20 if fine else 12))
                else:shot=Image.fromarray(stage.out.read())
                shot.save(folder/filename,compress_level=2)
                state.notice('已保存     Photos / '+filename)
            except OSError:state.notice('保存失败，请检查目录写入权限')
        if not frames and not smoke:
            api('IsWindowVisible',I,P)
            print('Witness Director window',bool(API.IsWindowVisible(HW)),width,'x',height,'on',clock(state.t),flush=True)
        if state.compare and update:
            from reference import stack
            a=stack(Image.fromarray(stage.out.read()),state.t,state.mode)
            g.ActiveTexture(33984);g.BindTexture(g.T2,pic.tex)
            g.TexSubImage2D(g.T2,0,0,0,w,h,g.RGB,g.U8,g.pointer(a))
        if state.compare:
            was_visible=state.visible;state.visible=False
            screen.show(pic,state,width,height)
            state.visible=was_visible
        else:screen.show(pic,state,width,height)
        if g.GetError():raise RuntimeError('OpenGL display error')
        changed=tag;frames+=1
        if not smoke:time.sleep(max(.0,1/72-(time.perf_counter()-now)))
    if state.monitor:state.monitor.stop()
    if state.track:state.track.stop()
    if state.mixer:state.mixer.stop()
    if state.film:stage.film_mode.close()
    if smoke:print('render, controls, display pipeline OK',frames)
if __name__=='__main__':main()

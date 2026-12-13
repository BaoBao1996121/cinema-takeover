"""Exercise handoffs and interrupted stills inside the actual viewer pump.

Only the hidden viewer receives posted events. Key state and foreground status
are local stand-ins, so real input and the user's desktop remain untouched.
"""
import ctypes
import sys
from time import perf_counter
import numpy as np
import viewer as v
from navigationcheck import same

def test():
    real=v.API
    pressed=set()
    class Input:
        def __getattr__(self,name):return getattr(real,name)
        def SetForegroundWindow(self,_):return 0
        def GetForegroundWindow(self):return v.HW
        def GetAsyncKeyState(self,k):return 0x8000 if k in pressed else 0
    visible=v.api('IsWindowVisible',v.I,v.P)
    send=v.api('PostMessageW',v.I,v.P,v.U,ctypes.c_size_t,ctypes.c_ssize_t)
    def post(msg,w=0,p=0):
        assert send(v.HW,msg,w,p)
    def key(k):post(256,k)
    def click(x,y,w,h):
        l,t,a,b=v.rect(w,h)
        point=l+round(x*a/1600)+((t+round(y*b/900))<<16)
        post(513,1,point);post(514,0,point)
    class ObservedStage(v.Stage):
        def __init__(self,*args):
            super().__init__(*args)
            self.index=None
        def render(self,t,ss=1,fps=24):
            nonlocal sample
            sample=(ss,self.refine_index)
            return super().render(t,ss,fps)
    present=v.Screen.show
    step=0;sample=None;pose=None;started=perf_counter()
    def watch(self,pic,c,w,h,copy=False):
        nonlocal step,pose
        present(self,pic,c,w,h,False)
        v.g.Finish()
        assert not visible(v.HW) and not v.g.GetError()
        assert perf_counter()-started<90
        if step==0:
            assert c.mode==2 and c.t==1166.5 and c.paused
            if sample!=(10,0):return
            key(9)  # interrupt after the first of 10 sub-samples
        elif step==1:
            assert sample==(1,None) and c.mode==10 and c.t==1166.5
            pose=c.view();click(912,52,w,h)
        elif step==2:
            assert c.mode==0 and c.paused
            same(c.view(),pose)
            click(694,52,w,h)
        elif step==3:
            assert c.mode==10
            pressed.add(ord("W"));key(32)
        elif step==4:
            assert c.mode==0 and c.t>1166.5 and not c.paused
            assert np.linalg.norm(c.view()[0]-pose[0])>0.
            key(9)
        elif step==5:
            assert c.mode==10 and c.hold_keys
            pressed.clear();post(522,(120<<16)|4);key(32)
        elif step==6:
            assert not c.hold_keys and c.speed_step==1 and c.fov==1 and c.paused
            key(50)
        elif step==7:
            assert c.mode==2
            pressed.add(16);key(ord("G"));pose=c.view()
        elif step==8:
            assert c.mode==0 and c.ground is not None
            same(c.view(),pose)
            key(ord("G"))
        elif step==9:
            assert c.mode==0 and c.ground is None
            same(c.view(),pose)
            pressed.clear()
            click(1500,51,w,h)
        elif step==10:
            assert c.help
            click(750,478,w,h)
        elif step==11:
            assert not c.help
            click(580,795,w,h)
        elif step==12:
            assert c.mode==2
            key(27)
        step+=1
    v.API=Input()
    v.window=lambda full:None
    v.Stage=ObservedStage
    v.Screen.show=watch
    sys.argv=[sys.argv[0],"--ascent"]
    v.main()
    assert step==13
    print("Viewer pump: 13 states OK. Interrupted sample 1/10, Tab, clicks, W, shift-wheel, ride and release.")
if __name__=="__main__":test()

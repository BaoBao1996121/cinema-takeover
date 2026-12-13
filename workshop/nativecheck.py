"""Black-box check of the Win32 queue and real GPU presentation. No global key events."""
import tempfile,time,sys,ctypes as ct
from pathlib import Path
from PIL import Image
import viewer as v
def test():
    summaries=[]
    post=v.api('PostMessageW',v.I,v.P,v.U,ct.c_size_t,ct.c_ssize_t)
    def send(msg,k=0,param=0):
        if not post(v.HW,msg,k,param):raise OSError('private window queue')
    def mouse(msg,k,x,y):
        w,h=dims
        x0,y0,vw,vh=v.rect(w,h)
        xx=x0+round(vw*x/1600);yy=y0+round(vh*y/900)
        send(msg,k,xx+(yy<<16))
    def key(k):send(256,k if isinstance(k,int) else ord(k))
    show=v.Screen.show;tick=0;dims=(1,1);last=0;begin=0
    def observed(screen,pic,state,w,h,copy=False):
        nonlocal tick,dims,last,begin
        dims=(w,h)
        show(screen,pic,state,w,h,False)
        v.g.Finish()
        tick+=1
        if tick==1:
            assert state.paused and state.mode==3
            key('Z')
        elif tick==2:
            assert state.gallery
            mouse(513,1,193,675);mouse(514,0,193,675)
        elif tick==3:
            assert (state.t,state.mode)==v.CARDS[8][:2]
            key(116)
        elif tick==4:
            assert state.mode==3 and state.t==1677.5
            mouse(516,2,650,357);mouse(512,2,800,411);mouse(517,0,800,411)
        elif tick==5:
            assert state.mode==0 and state.paused
            send(522,120<<16);key('H')
        elif tick==6:
            assert state.fov>1 and not state.visible
            key('R');key('H');key('I')
        elif tick==7:
            assert state.help and state.mode==3 and state.fov==1.
            key('I');send(260,121)
        elif tick==8:
            shot=next((v.ROOT/'Photos').glob('*.png'))
            assert Image.open(shot).size==(screen.w,screen.h)
            key('T')
        elif tick==9:
            assert not state.paused and state.t<1675.
            key('Y')
        elif tick==10:
            assert state.reel is not None;key('Y');key('3');key('L')
        elif tick==11:
            assert not state.paused and state.mode==3
            state.t=1677.225
            begin=time.perf_counter()
        elif tick==83:
            seconds=time.perf_counter()-begin
            print('Window, 72 animated frames including HUD and swap',screen.w,screen.h,round(72/seconds,2),'fps')
            key('K')
        elif tick==84:
            assert state.paused
            key(123)
        elif tick==85:
            assert state.mode==17
            mouse(516,2,657,396);mouse(512,2,819,432);mouse(517,0,819,432)
        elif tick==86:
            assert state.lock is not None and state.mode==17
            key(123)
        elif tick==87:
            assert state.mode==0
            state.timecode()
            for ch in '280005':key(ch)
        elif tick==88:
            assert state.code=='280005'
            key(13)
        elif tick==89:
            assert state.paused and state.mode==10 and round(state.t*24)==40325
            key(27)
        assert tick<100
    with tempfile.TemporaryDirectory() as directory:
        v.ROOT=Path(directory);v.Screen.show=observed
        # Exercise the program's normal pump in its private offscreen window.
        v.window=lambda fullscreen:None
        v.main()
        assert tick==89,tick
    print('Native key, drag, wheel, menu, photograph, tour, playback, tracking drag, timecode, Esc all OK')
if __name__=='__main__':test()

"""Exercise the two camera states, time continuity, chase and speed controls.
No desktop input is sent. The timing tests use simulated 24, 60 and 144 Hz.
"""
import numpy as np
import cut
import world as W
from operator_view import Controls, hud
from PIL import Image

def same(a,b,epsilon=1.e-9):
    for x,y in zip(a,b):
        np.testing.assert_allclose(x,y,atol=epsilon,rtol=0.)

def switches():
    c=Controls()
    count=0
    for segment in cut.shots:
        # Capture at the cut and halfway through it. Check both playback states.
        for frame,paused in [(segment["frame"],True),((segment["frame"]+segment["end"])//2,False)]:
            c.seek(frame/24.);c.setmode(10);c.paused=paused;c.fov=1.21
            before=c.view();stamp=(c.t,c.paused,c.rate)
            c.key(9)
            assert c.mode==0 and (c.t,c.paused,c.rate)==stamp
            same(before,c.view(),0.)
            c.tick(0.)
            same(before,c.view())
            c.key(9)
            assert c.mode==10 and (c.t,c.paused,c.rate)==stamp
            same(W.camera_view(c.t,10),c.view())
            count+=1
    print("Film -> free -> film round trips",count,"cuts",len(cut.shots))
    for rate in (1,6,8):
        c=Controls();c.setmode(10);c.paused=False;c.rate=rate
        c.key(9);t=c.t
        c.tick(.024)
        assert c.rate==rate and (c.t>t)==(rate!=1)
        t=c.t;c.key(9)
        assert c.mode==10 and not c.paused and c.t==t and c.rate==rate
    c=Controls();c.key(9);assert c.mode==10
    c.navigate(1,0,0,.03);assert c.mode==0
    c.key(9);c.navigate(1,0,0,.03)
    assert c.mode==10  # still holding W at the moment of the cut
    c.navigate(0,0,0,.03);c.navigate(1,0,0,.03)
    assert c.mode==0
    c=Controls();c.premiere();c.clean_intro=True;c.visible=False
    c.reel=10.;c.tick(.01);before=c.view();stamp=c.t;c.key(9)
    assert c.visible and c.paused and c.mode==0 and c.t==stamp and c.reel is None
    same(before,c.view())
    class Mock:
        img=(40278,Image.new("RGB",(1600,576)))
    c=Controls();c.monitor=Mock();c.key(13);c.t+=.25;c.key(9)
    assert not c.movie and c.mode==0 and c.t==40278/24.
    same(W.camera_view(c.t,10),c.view())

def clicks():
    c=Controls()
    stamp=c.t
    for x,mode in [(700,10),(900,0),(800,10),(800,0)]:
        c.mouse(x,52,True);assert c.mode==mode and c.t==stamp and c.grab==0
    c.mouse(578,800,True);assert c.mode==2
    c.mouse(800,800,True);assert c.mode==0
    before=c.view();c.mouse(800,800,True)
    assert c.ground is not None;same(c.view(),before)
    c.mouse(1021,798,True);assert not c.paused
    c.mouse(70,48,True);assert c.paused
    c.mouse(1498,49,True);assert c.help
    assert hud(c).size==(1600,900)
    c.mouse(480,470,True);assert not c.help and not c.grab
    c.mouse(1360,56,True);assert c.gallery
    c.key(27);assert not c.gallery
    c.key(9);assert c.mode==10
    c.mouse(500,350,True);c.mouse(548,332,False);assert c.mode==0
    c=Controls();c.key(9,True);assert c.mode==4
    print("Hud buttons, held-key recovery, original video handoff and intro OK")

def chase():
    c=Controls();c.ascent()
    relative=c.view()[0]-W.P2
    c.key(32);assert not c.paused
    for _ in range(300):
        c.tick(1./60)
        np.testing.assert_allclose(c.view()[0]-W.P2,relative,atol=1.e-9)
    c.take();before=c.view()
    c.key(ord("G"),True)
    same(c.view(),before);assert c.ground is not None
    altitude=c.ground;c.tick(.45)
    assert abs(c.view()[0][2]+1000*W.altitude(c.t)-altitude)<1.e-8
    before=c.view();c.key(ord("G"),True);same(c.view(),before)
    assert c.ground is None
    c.tick(.45);same(c.view(),before)
    c=Controls();c.setmode(11);c.take();assert c.ground is not None
    c.key(50);c.navigate(1,0,0,.03)
    assert c.ground is None
    print("Matched 02 car for 5 seconds, detached, reattached without a jump")

def flight():
    results=[]
    for fps in (24,60,144):
        for fast in (False,True):
            c=Controls();c.key(112);c.take()
            c.key(ord("G"),True)  # force ground frame
            assert c.ground is not None
            c.paused=False
            start=c.ground
            for i in range(2*fps):c.navigate(0,0,1,1./fps,fast);c.tick(1./fps)
            assert abs(c.last_speed-(2000 if fast else 500))<1.e-5
            distance=c.ground-start
            results.append(distance)
            c.navigate(0,0,0,.02);assert c.last_speed==0
            assert c.ground==start+distance
            print(f"{fps:3} Hz, fast {fast}, rise over 2s {distance:.3f} m")
    np.testing.assert_allclose(results[::2],results[0],atol=1.e-7,rtol=0.)
    np.testing.assert_allclose(results[1::2],results[1],atol=1.e-7,rtol=0.)
    c=Controls();c.key(112);t=c.t;c.take()
    before=c.view();c.navigate(1,0,0,.03)
    assert c.t==t
    direction=before[1]
    np.testing.assert_allclose(c.view()[0]-before[0],direction*48.*.03,atol=1.e-7)
    c=Controls();c.key(112)
    for i in range(100):c.navigate(1,0,0,.02)
    assert abs(c.last_speed-500.)<1.e-6
    # Ascend straight through the 02 hull at each update rate. A previous
    # implementation slowed to 3.4 m/s midway through this exact trajectory.
    for fps in (24,60,144):
        run=Controls();run.key(112);eye=run.view()[0].copy()
        for i in range(2*fps):run.navigate(1,0,0,1./fps)
        assert abs(np.linalg.norm(run.view()[0]-eye)-566.08)<1.e-6
        assert run.last_speed>499.99
    c.navigate(1,1,0,.02);assert c.last_speed>499.9
    c.navigate(0,0,0,.02);c.navigate(0,0,1,.02,True)
    assert c.last_speed==600.
    for _ in range(10):c.speed(1)
    assert c.speed_step==3
    c.navigate(0,0,1,.02,True);assert c.last_speed==4000.
    for _ in range(10):c.speed(-1)
    assert c.speed_step==-3
    c.navigate(1,0,0,.02,True,True);assert abs(c.last_speed-.92)<1.e-6
    c=Controls();c.key(52);c.navigate(1,0,0,.05)
    assert c.last_speed<4.
    print("Flight speed, vertical controls, gentle tap and exact stop OK")

if __name__=="__main__":
    switches();clicks();chase();flight()

"""Operator acceptance tests. With --source also test the local 4K file and PCM stream."""
import time,sys,json
from pathlib import Path
from viewer import *
from operator_view import box
from monitor import Stream,source
def close(a,b):
    for x,y in zip(a,b):assert np.allclose(x,y,rtol=1.e-7,atol=1.e-7),(x,y)
def main():
    s=Stage(1280,720);screen=Screen(s.w,s.h);s.shutter=0.
    def capture(c):
        s.free=c.view();s.display=True
        return screen.show(s.render(c.t),c,s.w,s.h,True)
    c=Controls();t=c.t;V0=c.view()
    capture(c)
    # Read a real hull point from the HDR geometry buffer, not the final picture.
    hit=False
    for v in (410,396,450,480,430,500,365):
        for u in (1022,968,988,1008,1042,1064,948,910,934,895,876):
            p=focus.point(s,u,v)
            if p is not None and np.linalg.norm(p-W.P9)<39:
                hit=True;break
        if hit:break
    assert hit
    focus.aim(c,s,u,v);start=np.linalg.norm(c.cam[0]-p)
    for i in range(45):c.tick(1/60.)
    assert c.glide is None and c.paused and c.t==t
    size=np.linalg.norm(c.cam[0]-p)
    assert .25<size<start*.75
    c.mouse(780,450,True,True);c.mouse(947,416,False,True)
    assert abs(np.linalg.norm(c.cam[0]-p)-size)<1.e-5
    c.key(8);close(c.view(),V0)
    print('3D surface pick, smooth approach, orbit and back OK. Distance in m',round(start,3),round(size,3))
    c.key(50,True)
    c.mouse(600,400,True,True);c.mouse(948,397,False,True);c.tick(.2)
    assert c.t==t and c.mode==0
    p0=np.linalg.norm(V0[0]-W.P9);p1=np.linalg.norm(c.view()[0]-W.P9)
    assert abs(p0-p1)<1.e-4
    c.fly(1,1,-1,.5);c.key(37,True);c.restore(50);close(V0,c.view())
    assert abs(c.t-t)<1.e-8 and c.paused
    c.key(ord('C'));c.seek(W.START)
    for i in range(1,len(cut.shots)):
        c.key(ord('N'));assert cut.index(c.t)==i
    for i in reversed(range(len(cut.shots)-1)):
        c.key(ord('N'),True);assert cut.index(c.t)==i
    c.seek(1166.);c.key(ord('G'));c.fly(1,0,0,12.)
    offset=c.view()[0][2]+1000.*W.altitude(c.t)
    c.key(76);c.tick(2.8)
    assert abs(c.view()[0][2]+1000.*W.altitude(c.t)-offset)<1.e-7
    c.key(89);c.tick(27.74);a=capture(c);eye=c.view()[0]
    c.tick(3.2);b=capture(c)
    assert c.t==1678.25 and np.linalg.norm(eye-c.view()[0])>50. and np.abs(a.astype(float)-b).mean()>12.
    c.fly(1,0,0,.35);c.tick(1.);assert c.t==1678.25 and c.paused and c.reel is None
    c.key(89);c.tick(cut.DURATION+.1);assert c.paused and c.reel is None
    for i in range(len(CARDS)):
        c.key(ord('Z'))
        l,u,r,b=box(i);c.mouse(l+120,u+30,True)
        t,m,_=CARDS[i];assert c.paused and c.t==t and c.mode==m and not c.gallery
        assert capture(c).std()>12
    for h,w in [(1080,2560),(900,1400),(1234,684),(720,1280)]:
        x,y,a,b=rect(w,h);assert 0<=x and 0<=y and x+a<=w and y+b<=h and abs(a-b*16/9)<=1.
    print('12 entrances, 902 jumps, tour freeze & takeover, free camera, bookmarks, ground altitude, aspect ratio OK',flush=True)
    if '--source' in sys.argv:
        c=Controls();c.monitor=Stream(full=True)
        try:
            for t in (1169.5,1678.25,1914.125,2034.5):
                c.seek(t);c.key(13);n=round(t*24);c.monitor.target=n
                start=time.perf_counter()
                while c.monitor.seq!=n and time.perf_counter()-start<15:time.sleep(.008)
                assert c.monitor.seq==n and c.monitor.img[1].size==(1600,576)
                a=capture(c)
                c.key(13);assert not c.movie and c.t==t and c.mode==10
                close(c.view(),cut.framing(t))
                b=capture(c)
                assert np.abs(a.astype(float)-b).mean()>8 and b.std()>12
                print('Enter handoff',clock(t),n,flush=True)
        finally:c.monitor.stop()
        p=source(1677.75,['-vn','-t','0.25','-ar','44100','-ac','2','-f','s16le'])
        data=p.communicate(timeout=12)[0]
        assert p.returncode==0 and len(data)>=43500 and np.frombuffer(data,'<i2').std()>5,(p.returncode,len(data))
        print('Local PCM stereo decode OK')
    print('FIELDTEST OK',flush=True)
if __name__=='__main__':main()

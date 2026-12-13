"""Check locally synchronised viewing and operator input without opening a window."""
from viewer import *
from reference import original,stack
from monitor import Stream
import os
def test():
    s=Stage(1920,1080);s.display=True;s.shutter=0.
    screen=Screen(1920,1080)
    c1=Controls()
    c1.monitor=Stream()
    c1.key(ord('P'))
    for t in [1677.50,1678.25,1169.5,1678.25]:
        n=int(t*24)
        c1.seek(t)
        c1.monitor.target=n
        start=time.monotonic()
        while c1.monitor.seq!=n and time.monotonic()-start<15:time.sleep(.012)
        assert c1.monitor.seq==n
        x=c1.monitor.img[1];ref=original(n).resize(x.size)
        err=np.abs(np.asarray(x).astype('f')-np.asarray(ref)).mean()
        print('Local movie PIP',n,'mean RGB difference from reference',round(err,2),flush=True)
        assert err<14
    c1.setmode(3)
    s.free=c1.view()
    a=s.render(c1.t,8)
    im=Image.fromarray(screen.show(a,c1,1920,1080,True))
    im.resize((960,540)).save('monitor.jpg',quality=94)
    c1.key(ord('P'));c1.monitor.stop()
    Image.fromarray(screen.show(a,c1,1920,1080,True)).save('Camera.jpg',quality=96)
    c1.mouse(735,401,True);c1.mouse(827,321,False);assert c1.mode==0
    c1.key(82);assert c1.mode==3
    c1.mouse(800,827,True);assert abs(c1.t-(W.START+W.END)/2)<.001
    c1.key(116);c1.key(67);c1.key(86)
    assert c1.t==1677.5 and c1.compare and c1.mode==10
    s.free=c1.view();s.render(c1.t,4)
    p=stack(Image.fromarray(s.out.read()),c1.t,10)
    assert p.shape==(1080,1920,3) and p.std()>15
    c1.key(86)
    c1.key(84)
    assert c1.t==1674.5 and not c1.paused
    for q in range(112,120):
        c1.paused=True;c1.key(q)
        for k in range(1,11):
            c1.setmode(k)
            s.free=c1.view()
            assert np.all(np.isfinite(np.array(s.free[:4])))
            s.render(c1.t)
    print('PIP, 8 cues x 10 cameras, drag, focus, comparison and replay OK')
if __name__=='__main__':test()

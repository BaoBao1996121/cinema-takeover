"""Pick on the actual depth buffer, follow, scrub, change bearing, detach and restore."""
from scene import Stage
from operator_view import Controls
from focus import point
import numpy as np
import tracking
import world as W

def run():
    c=Controls();s=Stage(1024,576);s.shutter=0.
    for t,mode,kind in [(1678.25,17,'09'),(1532.,5,'air'),(2035.,6,'ring')]:
        c.seek(t);c.setmode(mode);s.free=c.view()
        s.render(t,1)
        hit=None
        for radius in range(0,700,42):
            for angle in np.arange(0.,6.28,.28):
                x,y=800+radius*np.cos(angle),450+radius*np.sin(angle)
                pt=point(s,x,y)
                if pt is None:continue
                a=tracking.resolve(s,pt,t)
                if a and a.kind==kind:hit=a;break
            if hit:break
        assert hit,kind
        tracking.hook(c,s,x,y)
        assert c.mode==18
        c.mouse(770,420,True,True);c.mouse(952,371,False,True)
        c.grab=0
        start=c.view()[0];offset=start-pt
        for rate in ('L','J'):
            c.key(ord(rate))
            for k in range(12):
                c.tick(1/24.)
                anchor=c.anchor(c.t)
                e,d,*_=c.view()
                assert np.linalg.norm(anchor-e+offset)<1e-4
                assert np.dot(W.unit(anchor-e),d)>.99999
            s.free=c.view()
            assert s.render(c.t,1).std()>8
        assert np.allclose(start,c.view()[0])
        c.fly(1,0,0,.35);assert c.mode==0
        c.key(8);assert c.paused and c.t==t
        print('follow OK',kind,hit.index,flush=True)
    for code in ['2133','275806','280005','340500','1859','275824','285']:
        c.timecode()
        for n in code:c.key(ord(n))
        c.key(13)
        if code in ['1859','275824','285']:
            assert c.code==code
            c.key(27)
        else:
            assert c.code is None and c.paused and c.mode==10
            assert round(c.t*24)==int(code[:2])*1440+int(code[2:4])*24+int(code[4:] or 0)
    c.key(ord('M'),True);assert c.spatial and not c.audio
    c.key(ord('M'));assert c.audio and not c.spatial
    c.key(ord('M'));assert not c.spatial and not c.audio
    print('timecode and audio mode OK')
if __name__=='__main__':run()

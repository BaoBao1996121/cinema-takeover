"""Exercise the actual controls against each of the 653 frames in the eight-shot edit."""
import numpy as np
from operator_view import Controls, hud
import premiere as P

def main():
    c=Controls()
    c.key(ord('Y'),True)
    assert c.short_edit and not c.paused and c.reel==0
    count=0
    for part,(n,start,mode) in enumerate(P.PLAN):
        for k in range(n):
            c.reel=count/24.
            c.tick(0.)
            t,cam=P.sample(k/24.,start,n,mode)
            assert c.part==part and c.t==t,(count,c.t,t)
            assert c.tempo==(0 if mode==-1 else 1)
            for i,j in zip(cam,c.view()):np.testing.assert_allclose(i,j,rtol=1.e-10,atol=1.e-9)
            count+=1
        assert hud(c).size==(1600,900)
        c.key(32);assert c.paused
        c.tick(.76);assert c.t==t
        c.fly(0.,1.,0.,.3)
        assert c.reel is None and c.mode==0 and not c.short_edit
        c.tick(.05)
        assert c.t==t and np.linalg.norm(c.view()[0]-cam[0])>.29
        c.premiere()
    assert count==P.FRAMES==653
    c.reel=10.;c.tick(0.)
    t=c.t
    c.fly(1.,0.,0.,.25);c.tick(.5)
    assert c.paused and c.t==t and c.mode==0 and c.reel is None
    c.premiere()
    c.reel=1.5;c.tick(.1)
    t=c.t
    c.fly(1.,0.,0.,.15)
    c.tick(.25)
    assert not c.paused and c.t>t
    c.premiere();c.reel=P.DURATION-.001;c.tick(.01)
    assert c.reel is None and c.paused and not c.short_edit
    c.key(ord('Y'));c.tick(.2)
    assert not c.short_edit and c.reel>.1
    c.key(ord('Y'));assert c.reel is None
    print('8 chapters, 653 poses, pause / take-over / end / return to long tour passed')
if __name__=='__main__':main()

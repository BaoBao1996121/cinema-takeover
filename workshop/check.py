"""Non-destructive offline integration check. Run from the unpacked project."""
from viewer import Controls,Stage,Screen,g
import world as W
from PIL import Image
import numpy as np,time,sys
from pathlib import Path
def check():
    s=Stage(1600,900);cn=Controls()
    screen=Screen(1600,900)
    def frame(t,mode,ui=False,ss=4):
        cn.seek(t);cn.setmode(mode)
        s.free=cn.view();s.display=ui
        a=s.render(cn.t,ss)
        if ui:a=screen.show(a,cn,1600,900,True)
        assert a.std()>12
        return a.copy()
    if '--shots' in sys.argv:
        from reference import stack
        for j,t in enumerate([1169.5,1677.50,1678.75,2034.5,1674.25]):
            a=frame(t,10)
            Image.fromarray(stack(Image.fromarray(a),t,10)[::-1]).resize((880,495)).save('match%d.jpg'%j,quality=93)
        for j,(t,m) in enumerate([(1678.26,3),(1678.26,4),(1532.,5),(2035.45,6),(1678.26,1),(1678.26,7)]):
            a=frame(t,m,True)
            Image.fromarray(a).resize((960,540)).save('hud%d.jpg'%j,quality=94)
    for t in (1169.5,1678.25,1900.375,2035.5):
        m=4 if t>1800 and t<2000 else (6 if t>2000 else 3)
        a=frame(t,m)
        _=frame(t-3,7);_=frame(t+.5,1);_=frame(t,4)
        b=frame(t,m)
        err=abs(a.astype('i')-b)
        print('frame repeat at',t,'mean/max diff',err.mean(),err.max(),flush=True)
        assert err.max()<=1
    cn.key(52);cn.paused=True
    a=cn.view()[0];t=cn.t
    cn.turn(280,-58);cn.fly(1.,1.,.2,12.);cn.tick(.17)
    assert abs(np.linalg.norm(a-cn.view()[0])-12.)<.0001 and cn.t==t
    cn.key(188);cn.key(190);assert abs(cn.t-t)<1.e-6
    cn.key(74);cn.tick(1.);assert cn.t<t
    cn.key(75);cn.key(86);assert cn.paused
    cn.key(116);assert cn.t==1677.50
    cn.key(67);assert cn.mode==10
    cn.key(84);assert cn.t==1674.5
    s.display=True
    for mode,t in [(3,1677.87),(4,1900.3),(6,2034.7),(7,1169.5)]:
        g.Finish();begin=time.perf_counter()
        for i in range(72):
            tt=t+i*.008
            s.free=W.camera_view(tt,mode)
            s.render(tt,1)
        g.Finish();print('1600x900 display-independent FPS',mode,round(72/(time.perf_counter()-begin),2),flush=True)
    print('TEST OK',flush=True)
if __name__=='__main__':check()

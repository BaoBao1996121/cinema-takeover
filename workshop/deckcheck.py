"""Cockpit, detached head and default controls on the local renderer."""
import numpy as np
import world as W,tracking,flightdeck
from operator_view import Controls
from scene import Stage
def run():
    c=Controls()
    c.key(ord("O"),True)
    assert c.mode==12
    c.key(ord("O"))
    assert c.mode==19 and c.paused and round(c.t*24)==48250
    stage=Stage(800,450);stage.shutter=.66
    def shoot():
        stage.free=c.view()
        pixels=stage.render(c.t,3)
        assert pixels.std()>10
        return pixels
    a=shoot()
    c.key(ord("L"));c.tick(.45);b=shoot()
    assert np.abs(a.astype(float)-b).mean()>3
    c.key(ord("J"));c.tick(.45);c.key(ord("K"))
    assert np.abs(a.astype(int)-shoot()).max()<=1
    c.fly(1.,0.,1.,2.)
    assert c.mode==0
    c.key(ord("R"));assert c.mode==19
    for kind,t in [("cap",2038.3),("deck",2010.6)]:
        p,axis=tracking.pose(kind,0,t)
        assert np.max(abs(axis.T@axis-np.eye(3)))<1e-6
        x=stage.anchors[kind][0][10].mean(0)
        a=tracking.Anchor(kind,0,x)
        start=a(t)
        assert np.linalg.norm(a(t+.3)-start)>.05
        assert np.allclose(a(t),start)
    c.seek(2035.5)
    assert c.mode==10
    print("Cockpit, quay, seek, shutter, cap and airframe anchors OK")
if __name__=="__main__":run()

"""Validate the aperture, focus plane registration and deterministic paused replay."""
from pathlib import Path
from PIL import Image
import numpy as np
from scene import Stage
import focus
from operator_view import Controls

def run():
    s=Stage(960,540);s.quality=1.3;s.shutter=0.
    c=Controls()
    gallery=Image.new('RGB',(1440,405*3))
    for i,(t,m,x,y) in enumerate([(1678.25,4,800,690),(1900.56,10,800,460),(1676.8,10,1400,460)]):
        c.seek(t);c.setmode(m);s.free=c.view()
        s.lens_distance=None
        original=s.render(t,5)
        focus.lens(c,s,x,y)
        assert c.paused and c.lens_distance
        s.lens_distance=c.lens_distance
        photo=s.render(t,28)
        new=focus.point(s,x,y)
        assert new is not None and abs((new-s.free[0])@s.free[1]-c.lens_distance)<.25
        delta=np.abs(photo.astype(float)-original)
        assert delta.max()>10
        print('Focus distance',round(c.lens_distance,3),'changed pixels',round((delta.max(axis=2)>5).mean(),3),flush=True)
        gallery.paste(Image.fromarray(original).resize((720,405)),(0,i*405))
        gallery.paste(Image.fromarray(photo).resize((720,405)),(720,i*405))
        focus.lens(c,s,toggle=True)
        assert c.lens_distance is None
        s.lens_distance=None
        assert np.array_equal(original,s.render(t,5))
    folder=Path('../proof');folder.mkdir(exist_ok=True)
    gallery.save(folder/'focus.jpg',quality=95)
    print('Lens integration passed')
if __name__=='__main__':run()

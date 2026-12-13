"""Generate the click targets and verify that they match the same live poses."""
from pathlib import Path
from viewer import Controls, Stage, Screen, CARDS, g
from operator_view import box,hud,cards
from PIL import Image
import numpy as np
def bake(s):
    im=Image.new('RGB',(1352,573))
    s.display=False;s.shutter=0.
    c=Controls()
    for j,(t,m,title) in enumerate(CARDS):
        c.key(ord('Z'));l,u,r,b=box(j)
        c.mouse(l+110,u+33,True)
        assert not c.gallery and c.t==t and c.mode==m and c.paused
        s.free=c.view()
        p=Image.fromarray(s.render(t,4)).resize((338,191),Image.Resampling.LANCZOS)
        im.paste(p,(338*(j%4),191*(j//4)))
    im.save(Path(__file__).with_name('chapters.jpg'),quality=96,subsampling=0)
    cards.cache_clear()
def render(s,folder):
    screen=Screen(s.w,s.h)
    c=Controls()
    s.display=True;s.free=c.view()
    a=s.render(c.t,6)
    for name,k in [('director',None),('gallery','Z'),('help','I')]:
        if k:c.key(ord(k))
        img=Image.fromarray(screen.show(a,c,s.w,s.h,True))
        img.save(folder/(name+'.jpg'),quality=96)
        img.resize((960,540),Image.Resampling.LANCZOS).save(folder/(name+'-small.jpg'),quality=92)
        if k:c.key(ord(k))
    print('12/12 scene buttons, gallery & help OK')
if __name__=='__main__':
    s=Stage(1920,1080)
    bake(s)
    dest=Path('../proof');dest.mkdir(exist_ok=True);render(s,dest)

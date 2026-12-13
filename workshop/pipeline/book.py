"""Texture provenance. Patch bounds are coordinates on the half-size 1920 x 804 film gate.
Each face defines its UV corners in that same coordinate system. Only local material
patches and two custom labels are baked. No full movie frames are runtime textures.
"""
from pathlib import Path
import os
SIZE=4096
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'asset'
# source frame, film x0 y0 x1 y1, destination u0 v0
SLOTS={
 'fine':  (28167,0,55,1551,589,8,8),
 'hull':  (28126,370,60,1454,602,8,1092),
 'grid':  (28077,690,305,1190,606,8,2190),
 'dock':  (28230,225,55,1018,748,2192,1092),
 'shade': (28099,660,314,1140,593,1024,2190),
 'berth': (29104,617,178,1606,517,8,2810),
 'pad':   (29127,390,112,706,392,3128,8),
 'under': (28068,734,268,1160,579,2002,2498),
 'roof':  (28312,823,221,1110,532,2890,2498),
 'side':  (42105,1173,92,1525,597,8,3512,1),
}
def tex(which,pixels):
    n,x,y,X,Y,u,v,*s=SLOTS[which];scale=s[0] if s else 2
    coords=[]
    for a,b in pixels:
        if not(x<=a<=X and y<=b<=Y): raise ValueError((which,a,b,(x,y,X,Y)))
        coords.append(((u+scale*(a-x))/SIZE,1-(v+scale*(b-y))/SIZE))
    return coords
def quadrant(frame,xy):
    assert len(xy)==8
    return tex(frame,list(zip(xy[::2],xy[1::2])))
def ink(label):
    # UV space of the painted upper / lower hull numerals. It carries colour only.
    x,y,w,h=LABELS[label]
    return [((x+i*w)/SIZE,1-(y+j*h)/SIZE) for i,j in ((0,0),(1,0),(1,1),(0,1))]
LABELS={'07':(2020,3150,920,592),'02':(3050,3150,920,592),
        '07-back':(420,3514,740,240),'02-back':(1200,3514,740,240),
        '07-side':(420,3810,717,216),'02-side':(1200,3810,717,216),
        'mark':(2064,3788,720,227),'info':(2832,3788,1120,227)}
def build():
    import json
    import numpy as np
    from PIL import Image,ImageFont,ImageDraw
    from proof import image,fetch
    DATA.mkdir(exist_ok=True,parents=True)
    atlas=np.empty((SIZE,SIZE,3),np.uint8);atlas[:]=[44,50,50]
    occupied=np.zeros(atlas.shape[:2],'u1')
    fetch([r[0] for r in SLOTS.values() if len(r)==7],3840)
    for name,(n,x,y,X,Y,u,v,*s) in SLOTS.items():
        scale=s[0] if s else 2
        src=image(n,1920*scale)[y*scale:Y*scale,x*scale:X*scale,:3]
        h,w=src.shape[:2]
        assert u+w+5<=SIZE and v+h+5<=SIZE and not occupied[v-5:v+h+5,u-5:u+w+5].any(),name
        atlas[v-5:v+h+5,u-5:u+w+5]=np.pad(src,((5,5),(5,5),(0,0)),mode='edge')
        occupied[v-5:v+h+5,u-5:u+w+5]=1
    sheet=Image.fromarray(atlas)
    # Author custom roof stencilling (the only overhead angle is heavily motion blurred).
    rng=np.random.default_rng(28126)
    for name,(x,y,w,h) in LABELS.items():
        assert not occupied[y-5:y+h+5,x-5:x+w+5].any(),name
        occupied[y-5:y+h+5,x-5:x+w+5]=1
        dark=len(name)==2 or name=='mark'
        base=(64,71,73) if dark else (194,193,180)
        field=Image.new('RGB',(w+12,h+12),base)
        draw=ImageDraw.Draw(field)
        for i in range(-2,w,19 if dark else 11):
            for j in range(-2,h,18 if dark else 13):
                t=int(rng.normal(0,3))
                draw.rectangle((i,j,i+(17 if dark else 9),j+(16 if dark else 11)),fill=tuple(a+t+3 for a in base))
        tint=(206,202,189) if dark else (55,58,57)
        def text(s,px,cx,cy):
            draw.text((cx+6,cy+6),s,fill=tint,font=ImageFont.truetype('arialbd.ttf',px),anchor='mm')
        if len(name)==2:
            text(name,670,w*.5,h*.465)
            for i in range(0,w,143):draw.line((i,0,i,h+10),fill=(79,84,83))
        elif name.endswith('-back'):
            text('SEV-'+name[:2],139,w*.5,81);text('J R B   U E G  -  G / E '+name[:2]+' A',36,w*.5,193)
        elif name.endswith('-side'):
            text('UEG',41,w*.5,40);text('R E 1   /   '+name[:2],108,w*.5,131)
        elif name=='mark':
            text('UEG',182,w*.5,106)
        else:
            text('SPACE   ELEVATOR     |     UEG',63,w*.5,57)
            for j in range(32):draw.polygon([(18+j*34,194),(31+j*34,194),(58+j*34,153),(45+j*34,153)],fill=(196,143,54))
        sheet.paste(field,(x-6,y-6))
    sheet.save(DATA/'lift_book.png',compress_level=7)
    (DATA/'lift_book.json').write_text(json.dumps({'size':SIZE,'regions':SLOTS,'decals':LABELS},indent=1),'utf8')
    print(DATA/'lift_book.png',(DATA/'lift_book.png').stat().st_size)
if __name__=='__main__':build()

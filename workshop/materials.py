"""Build a panel atlas from a local copy. No full film frames are retained."""
from pathlib import Path
import sys,subprocess,json
from PIL import Image,ImageOps
import imageio_ffmpeg as ff
ROOT=Path(__file__).resolve().parent
# Rectangles on an inspection copy 1000x418. Native texture samples use the 3840-pixel raster.
patches={
0:dict(hatch=(369,101,530,294),rescue=(533,114,963,284),edge=(131,113,368,265),sidewall=(171,299,371,381)),
12:dict(flag=(453,30,756,128)),
24:dict(door=(628,165,681,233),sev=(445,289,605,342),steps=(449,242,587,279)),
42:dict(glass=(543,162,820,209),crest=(535,240,819,303),sill=(375,305,970,328),left=(379,229,496,304),base=(865,225,949,303),nose=(490,102,851,161),roof=(482,65,837,94),lock=(498,164,535,208),corner=(322,62,430,97),tab=(554,291,582,326)),
48:dict(right=(791,110,881,155),end=(867,159,909,197),wall=(155,175,274,302),strip=(372,198,474,223)),
60:dict(engine=(81,112,151,270),arm=(150,119,238,141),toe=(80,273,199,293),rear=(948,155,997,257),mechanics=(208,157,275,261),shade=(370,263,733,297),rim=(310,246,363,268)),
72:dict(under=(298,236,438,299),numbers=(642,295,699,320),dark=(801,144,826,222)),
90:dict(net=(448,273,508,305),net2=(316,314,421,333),tech=(573,275,620,293))}
def sample(src):
    atlas=Image.new('RGB',(4096,4096))
    data={};x=y=height=0;pad=10
    frames=list(patches)
    cmd=[ff.get_ffmpeg_exe(),'-v','error','-ss','843.500','-i',str(src),'-an','-frames:v',str(len(frames)),'-vf','select='+'+'.join('eq(n\\,%s)'%n for n in frames),'-vsync','0','-pix_fmt','rgb24','-f','rawvideo','-']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    for frame,tiles in patches.items():
        im=Image.frombytes('RGB',(3840,1608),p.stdout.read(3840*1608*3))
        for name,(a,b,c,d) in tiles.items():
            t=im.crop((round(a*3.84),round(b*1608/418),round(c*3.84),round(d*1608/418)))
            w,h=t.size
            if x+w+2*pad>4096:x=0;y+=height;height=0
            assert y+h+2*pad<=4096
            import numpy as np
            atlas.paste(Image.fromarray(np.pad(np.asarray(t),((pad,pad),(pad,pad),(0,0)),mode='edge')),(x,y))
            data[name]=[x+pad,y+pad,w,h]
            x+=w+2*pad;height=max(height,h+2*pad)
    assert p.wait()==0
    print('Used atlas height',y+height)
    atlas.save(ROOT/'panels.png',compress_level=3)
    (ROOT/'panels.json').write_text(json.dumps(data,indent=1))
if __name__=='__main__':sample(sys.argv[1])

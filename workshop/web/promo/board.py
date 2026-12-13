from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
base=Path(__file__).parent
p=base/'trailer'/sys.argv[1]
start=float(sys.argv[2]);end=float(sys.argv[3])
w=int(sys.argv[4]) if len(sys.argv)>4 else 310
cols=int(sys.argv[5]) if len(sys.argv)>5 else 4
h=round(w*9/16)
f=ImageFont.truetype('consola.ttf',14)
book=json.loads((p/'frames.json').read_bytes())
frames=sorted([(d['t'],k,d) for k,d in book.items() if start<=d['t']<end and k.startswith('t')])
step=int(sys.argv[6]) if len(sys.argv)>6 else 1
frames=frames[::step]
out=Image.new('RGB',(w*cols,(h+18)*((len(frames)+cols-1)//cols)),'#070a0f')
draw=ImageDraw.Draw(out)
for j,(t,k,d) in enumerate(frames):
 a=Image.open(p/(k+'.jpg')).resize((w,h),Image.Resampling.LANCZOS)
 x=j%cols*w;y=j//cols*(h+18)
 pad=round((h-w*692/1920)/2*(1-d['gate']))
 if pad:a=a.crop((0,pad,w,h-pad))
 out.paste(a,(x,y+pad))
 draw.text((x+3,y+h),'%05.2f  %d  %s'%(t,d['source'],d['tag']),font=f,fill='#ff6363' if d['blocked'] else '#69ded1')
out.save(base/'grid.jpg',quality=92,subsampling=0)

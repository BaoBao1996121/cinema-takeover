"""Titles and restrained controls for the recorded WebGL film. 1920x1080."""
from __future__ import annotations
from pathlib import Path
import numpy as np,cv2
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import math
from math import sin,cos,pi
cv2.setNumThreads(3)
base=Path(__file__).resolve().parent
W,H,FPS=1920,1080,48
ACCENT=(149,247,226,255)
WHITE=(243,248,249,255)
DARK=(9,23,26,255)
MUTED=(190,208,212,255)
FAINT=(177,201,206,146)
S=3
# Every graphic is rendered from paths and CJK type at 3x, then integrated
# as premultiplied linear coverage. Key labels illustrate the real controls.
def clamp(x):return max(0.,min(1.,x))
def smooth(a,b,t):u=clamp((t-a)/(b-a));return u*u*(3-2*u)
def rise(x):return 1-(1-clamp(x))**3
def win(t,a,b,r=.22,f=.22):return smooth(a,a+r,t)*(1-smooth(b-f,b,t))
def mix(a,b,t):return a+(b-a)*t
@lru_cache(None)
def face(px,wt,style):
 if style=='din':
  return ImageFont.truetype('DINNextLTPro-'+('Medium' if wt>=500 else 'Regular')+'.ttf',int(px*S))
 if style=='mono':return ImageFont.truetype('consola.ttf',int(px*S))
 ft=ImageFont.truetype('Noto'+('Serif' if style=='serif' else 'Sans')+'SC-VF.ttf',int(px*S))
 ft.set_variation_by_axes([wt])
 return ft
def measure(s,px,wt=500,style='sans',spacing=0):
 f=face(px,wt,style)
 return (sum(f.getlength(k) for k in s)/S+spacing*max(0,len(s)-1))
def surface(w,h):return Image.new('RGBA',(int(w*S),int(h*S)))
def ink(src):
 # BGRA. Affine coverage is computed on premultiplied colours by Pillow.
 return cv2.cvtColor(np.asarray(src.resize((src.width//S,src.height//S),Image.Resampling.LANCZOS)),cv2.COLOR_RGBA2BGRA)
def line(dr,pts,col,w):
 dr.line([(round(x*S),round(y*S)) for x,y in pts],fill=col,width=round(w*S),joint='curve')
def box(dr,x,y,w,h,c,rad=0,out=None,border=1):
 dr.rounded_rectangle(tuple(round(v*S) for v in (x,y,x+w,y+h)),radius=round(rad*S),fill=c,outline=out,width=round(border*S))
def text(dr,xy,s,px,wt=500,c=WHITE,style='sans',spacing=0,where='mc'):
 f=face(px,wt,style);bounds=f.getbbox(s);x,y=xy
 start=x*S-measure(s,px,wt,style,spacing)*S*({'l':0.,'c':.5,'r':1.}[where[-1]])
 y=y*S-(bounds[1]+bounds[3])*.5
 for k in s:
  dr.text((round(start),round(y)),k,font=f,fill=c)
  start+=f.getlength(k)+spacing*S
def over(frame,s,x,y,alpha=1.,anchor=.5):
 if alpha<=.001:return
 h,w=s.shape[:2]
 x=int(round(x-anchor*w));y=int(round(y-.5*h))
 roi=frame[max(0,y):min(y+h,frame.shape[0]),max(0,x):min(x+w,frame.shape[1])]
 if not roi.size:return
 patch=s[max(0,-y):max(0,-y)+roi.shape[0],max(0,-x):max(0,-x)+roi.shape[1]]
 weight=patch[:,:,3:].astype('f4')*(clamp(alpha)/255.)
 roi[:]=np.clip(roi+(patch[:,:,:3].astype('f4')-roi)*weight+.5,0,255).astype('u1')
@lru_cache(maxsize=38)
def words(s,px=49,wt=530,spacing=3,style='sans',col=WHITE):
 w=math.ceil(measure(s,px,wt,style,spacing)+54)
 im=surface(w,2*px+8);dr=ImageDraw.Draw(im)
 text(dr,(w/2,px+4),s,px,wt,col,style,spacing)
 return ink(im)
def under(frame,t,s,a,b,y=971,siz=49,wt=509):
 u=win(t,a,b,.33,.24)
 if u<.001:return
 v=rise((t-a)/.46)
 over(frame,words(s,siz,wt,2.7),960,y+round((1-v)*14),u)
@lru_cache(maxsize=28)
def keybox(key,desc,pressed,compact=False):
 h=76 if not compact else 66
 y=h/2
 labels=key.split('+') if key else []
 wid=[max(43 if compact else 52,measure(a,27,550,'din',.5)+32) for a in labels]
 tw=measure(desc,31 if compact else 33,540,'sans',1.7)
 front=sum(wid)+7*(len(labels)-1)+18 if labels else 0
 w=round(48+tw+front)
 im=surface(w+4,h+4);dr=ImageDraw.Draw(im)
 box(dr,2,2,w,h,(4,13,17,205),11,(188,226,221,66),1)
 x=18
 for a,b in zip(labels,wid):
  col=ACCENT if pressed else (16,30,32,245)
  box(dr,x,y-20,b,44,col,6,ACCENT if pressed else (196,215,218,206),1.4)
  text(dr,(x+b/2,y+1),a,27,550,DARK if pressed else WHITE,'din',.5)
  x+=b+7
 text(dr,(x+11,y+1),desc,31 if compact else 33,540,ACCENT if pressed else WHITE,'sans',1.7,'ml')
 return ink(im)
def keyframe(frame,t,key,desc,a,at,b,x=960,y=969,left=False):
 u=win(t,a,b,min(.156,at-a) if at>a else .137,.204)
 if u<=.001:return
 v=rise((t-a)/.22);tick=math.exp(-max(0,t-at)*17.)*(1 if t>=at else 0)
 item=keybox(key,desc,t>=at,left)
 over(frame,item,x,y+round(12*(1-v)+5*tick),u,0 if left else .5)
def mark(draw,x,y,extent,col,weight=.078):
 for path in [[(11,4),(3,4),(3,28),(11,28)],[(21,4),(29,4),(29,28),(21,28)],[(9,21),(16,9),(23,21)]]:
  line(draw,[(x+(a-16)*extent/32,y+(b-16)*extent/32) for a,b in path],col,weight*extent)
@lru_cache(maxsize=12)
def badge(lbl,pause=False):
 w=367;h=62
 im=surface(w,h);dr=ImageDraw.Draw(im)
 box(dr,1,1,w-3,h-3,(5,14,17,187),8,(199,238,231,52))
 if pause:
  for dx in [-6,5]:box(dr,34+dx-2.5,21,5,20,ACCENT,1)
 else:dr.polygon([(S*x,S*y) for x,y in ((28,20),(45,31),(28,42))],fill=ACCENT)
 text(dr,(60,30),lbl,25,547,WHITE,'sans',1.4,'ml')
 line(dr,[(188,20),(188,42)],(198,226,231,106),1)
 return ink(im)
@lru_cache(maxsize=32)
def clockdigit(ch,col):
 im=surface(18,40);dr=ImageDraw.Draw(im);text(dr,(9,20 if ch!='.' else 28),ch,27,500,col,'mono')
 return ink(im)
def clock(frame,idx,x,y,alpha,label,still):
 if alpha<.001:return
 over(frame,badge(label,still),x,y,alpha,0)
 # 00:SS.fff for the short 35-second cut. Never display the promo time here.
 stamp='00:'+f'{idx/24:06.3f}'
 for i,ch in enumerate(stamp):over(frame,clockdigit(ch,ACCENT),x+208+16.7*i,y,alpha)
@lru_cache(maxsize=5)
def tagbar(w):
 h=50
 im=surface(w,h);dr=ImageDraw.Draw(im)
 box(dr,0,0,w,h,(5,13,16,239))
 for x in [23,44]:line(dr,[(x+(4 if x<30 else -4),16),(x,16),(x,34),(x+(4 if x<30 else -4),34)],ACCENT,1.9)
 text(dr,(65,25),'电影机位',24,550,WHITE,'sans',1.7,'ml')
 box(dr,198,20,9,9,ACCENT,4.5)
 text(dr,(217,25),'同步',21,485,ACCENT,'sans',1.2,'ml')
 return ink(im)
def pip(f,source,time,idx,enter,expand):
 # The source is a second capture of the exact same frame in film mode.
 x0,y0,w0=1253,748,596
 w=round(mix(w0,1920,expand));h=round(w*692/1920)
 x=round(mix(x0,0,expand));y=round(mix(y0+24*(1-enter),194,expand))
 crop=cv2.resize(source,(w,h),interpolation=cv2.INTER_AREA if w<source.shape[1] else cv2.INTER_CUBIC)
 a=clamp(enter)
 q=f[y:y+h,x:x+w]
 if a>.999:q[:]=crop
 else:cv2.addWeighted(q,1-a,crop,a,0,dst=q)
 fade=a*clamp(1-3*expand)
 if fade>.005:
  over(f,tagbar(w0),x,y-25,fade,0)
  for i,c in enumerate('00:'+f'{idx/24:06.3f}'):over(f,clockdigit(c,ACCENT),x+w0-160+16.7*i,y-25,fade)
  if fade>.2:
   v=round(191*fade)
   cv2.rectangle(f,(x-1,y-51),(x+w,y+h),(v,v,round(.84*v)),1,lineType=cv2.LINE_AA)
@lru_cache(maxsize=1)
def logotype():
 im=surface(702,232);dr=ImageDraw.Draw(im)
 mark(dr,155,116,144,ACCENT,.066)
 text(dr,(267,111),'入画',162,704,WHITE,'sans',27,'ml')
 return ink(im)
@lru_cache(maxsize=1)
def endbg():
 # Slightly off-black with a diffuse lens halo. No stock stills or overlays.
 y,x=np.mgrid[-540:540,-960:960].astype('f4')
 r=(x/630)**2+((y+82)/324)**2
 L=(np.exp(-r)+.16*np.exp(-r*.33)).astype('f4')
 rng=np.random.default_rng(7182)
 n=rng.normal(0,.61,(H,W)).astype('f4')
 return np.stack([7+n+12*L,5+n+10.5*L,3+n+4.1*L],axis=2).clip(0,255).astype('u1')
def endcard(t):
 f=endbg().copy()
 v=clamp((t-36)/3.81)
 a=rise((t-36+.014)/.238)
 log=logotype()
 zoom=1.075-.064*rise((t-36)/.570)-.024*v
 if a>.001:over(f,cv2.resize(log,None,fx=zoom,fy=zoom,interpolation=cv2.INTER_LANCZOS4),960,421,a)
 b=rise((t-36.174)/.43)
 over(f,words('下一镜，交给你。',47,493,7.5),972,608+12*(1-b),b)
 u=rise((t-36.815)/.50)
 if u>0:
  over(f,words('打开网页   /   按 Tab 接管镜头',29,451,1.6,'sans',ACCENT),960,832+12*(1-u),u)
 amount=(1-smooth(39.45,39.978,t))
 return cv2.convertScaleAbs(f,alpha=amount)

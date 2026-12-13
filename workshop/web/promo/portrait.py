"""Portrait negative from an independent WebGL lens, with big safe-area titles."""
from cut import *
up=Path(os.environ['TAKE_ROOT'])/'flying'
log=json.loads((up/'frames.json').read_bytes())
W0,H0=1080,1920
@lru_cache(4)
def tallshot(key):
 src=cv2.imread(str(up/(key+'.jpg')),cv2.IMREAD_COLOR)
 if src is None:raise IOError(key)
 return cv2.resize(src,(W0,H0),interpolation=cv2.INTER_AREA)
def scale(item,f):
 return cv2.resize(item,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC)
def subtitle(f,t,a,b,s,px,y=252):
 u=win(t,a,b,.287,.201)
 if u<.001:return
 over(f,words(s,px,555,1.67),540,y+12*(1-rise((t-a)/.384)),u)
def keys(f,t,k,s,a,down,b,y=1543):
 if t<=a or t>=b:return
 q=win(t,a,b,.143,.213)
 e=math.exp(-max(0,t-down)*18)*(1 if t>=down else 0)
 pix=scale(keybox(k,s,t>=down,False),1.25)
 over(f,pix,540,y+round((1-q)*10+6*e),q)
@lru_cache(1)
def towerSky():
 y,x=np.mgrid[-960:960,-540:540].astype('f4')
 L=np.exp(-((x/530)**2+((y+104)/538)**2))
 g=np.random.default_rng(231).normal(0,.72,(H0,W0)).astype('f4')
 return np.stack([8+g+13.9*L,6+g+12.22*L,3+g+3.9*L],axis=2).clip(0,255).astype('u1')
def vertical(t):
 f=towerSky().copy()
 u=rise((t-36+.014)/.267)
 img=scale(logotype(),1.072-.09*rise((t-36)/.672)-.035*clamp((t-36)*.245))
 over(f,img,540,768,u)
 v=rise((t-36.184)/.413)
 over(f,words('下一镜，交给你。',55,487,5),552,994+(1-v)*13,v)
 v=rise((t-36.844)/.52)
 over(f,words('打开网页   /   按 Tab 接管镜头',34,465,1.63,'sans',ACCENT),540,1345+(1-v)*14,v)
 return cv2.convertScaleAbs(f,alpha=1-smooth(39.45,39.979,t))
def inset2(frame,i,t,n):
 k=f's{i//2:04}'
 assert show[k]['frame']==n
 a=rise((t-20.25)/.41)
 if a<.0001:return
 w=824;h=297;x=91;y=int(1251+(1-a)*33)
 mov=grade(primary(k),True);mov=cv2.resize(mov,(w,h),interpolation=cv2.INTER_CUBIC)
 frame[y:y+h,x:x+w]=cv2.addWeighted(mov,a,frame[y:y+h,x:x+w],1-a,0)
 over(frame,tagbar(w),x,y-25,a,0)
 for j,c in enumerate('00:'+f'{n/24:06.3f}'):
  over(frame,clockdigit(c,ACCENT),x+w-157+16.7*j,y-25,a)
 if a>.25:cv2.rectangle(frame,(x-1,y-51),(x+w,y+h),(161,169,153),1,cv2.LINE_AA)
def tall(i):
 t=i/48
 if t>=36:return vertical(t)
 key=original(i)
 info=log[key];n=info['frame']
 f=grade(tallshot(key),16<=t<28)
 if i<6:f=cv2.convertScaleAbs(f,alpha=.67+.33*rise(i/5))
 gate=info['gate'] if t<33 else 1.
 pad=round((1-gate)*(375 if t<16 else 354 if t<26.5 else 298))
 black(f,pad)
 subtitle(f,t,.494,4.005,'只是复刻了一个电影镜头？',60,245)
 if 4<=t<10.9:
  start=win(t,3.97,10.9,.128,.35)
  clock(f,n,round(353-287*gate),232,start,'自由漫游' if t>=5.77 else '电影机位',t<10)
 keys(f,t,'Space','暂停',3.971,4,5.27,1590)
 keys(f,t,'Tab','接管镜头',5.26,5.767,7.683,1590)
 keys(f,t,'Space','继续播放',9.174,9.97,10.987)
 keys(f,t,'W','飞近电梯',10.934,11.14,12.814)
 keys(f,t,'G','脱离跟随',13.588,13.965,15.697)
 subtitle(f,t,16,19.134,'离开电影机位，剧情会停吗？',58,237)
 keys(f,t,'Tab','舱内漫游',19.287,19.933,20.53,1560)
 if 20.25<=t<26.5:
  v=rise((t-20.25)/.31)
  clock(f,n,65,210,v,'自由漫游',False)
  inset2(f,i,t,n)
  u=win(t,21.55,25.61,.38,.29)
  if u>.005:
   # Darken only the title strip over the real ceiling.
   lo,hi=202,502
   zone=f[lo:hi]
   weight=(1-.532*u*np.sin(np.linspace(0,np.pi,hi-lo,dtype='f4')).clip(0,1)**1.95)[:,None,None]
   zone[:]=zone*weight
   over(f,words('你在漫游，故事还在继续。',52,569,1.53),540,351+12*(1-u),u)
 keys(f,t,'Tab','回到电影',25.812,26.482,27.958,307)
 keys(f,t,'Shift+W','加速漫游',28.,28.214,29.935)
 return f
def sheets(args):
 w,h=248,441;cols=5
 dst=np.zeros((((len(args)+cols-1)//cols)*h,w*cols,3),'u1')
 for j,t in enumerate(args):
  i=round(48*float(t)); pic=tall(i); x=j%cols*w;y=j//cols*h
  dst[y:y+h,x:x+w]=cv2.resize(pic,(w,h),interpolation=cv2.INTER_AREA)
 cv2.imwrite(str(base/'tproof.jpg'),dst,[int(cv2.IMWRITE_JPEG_QUALITY),94])
if __name__=='__main__':
 if sys.argv[1:2]==['encode']:
  assert len(log)==1411 and not any(m['blocked'] for m in log.values())
  encode(base/'short.mp4',W0,H0,tall,crf=16.28)
 else:sheets(sys.argv[1:] or [1,3.5,4.42,5.88,6.21,7.636,9.65,12.35,14.83,16.811,19.5,20.643,23.39,25.52,26.18,27.16,28.842,31.65,34.606,38.31])

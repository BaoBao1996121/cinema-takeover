"""入画 / 点火  •  Original music and sound cues, 120 bpm, 20 measures.
Run from the project root with the production clip used for the desktop mix.
"""
from instruments import *
import time
from pathlib import Path
import json,os
clock=time.perf_counter()
def stamp(tag):print(tag,'%.2fs'%(time.perf_counter()-clock),flush=True)
def opening():
 # From the ground. Delay the resolved note and keep the first bars very sparse.
 engine(-.2,4.23,-17,[0,.45,.9,.7,1.6,.63,2.12,1,3.21,.92,4.2,1.31])
 bass(-.19,26,4.15,-13,.39)
 choir(-.62,[50,57,64],4.54,-24,'air',attack=.76,rel=.14,spread=.52)
 choir(1.86,[45,53,60],2.1,-24,'string',.7,.54,.095,.66)
 for t,k,g in [(.022,69,-16),(1.42,76,-19),(2,74,-15),(3.49,69,-19)]:
  bell(t,k,g,-.17+(k-69)*.05,3.4)
 for t,g in [(0,-7),(1.51,-11),(2,-7),(3,-12),(3.51,-12)]:
  drum(t,g,int(t not in (0,2)))
 for a in np.arange(.0,4.,.5):
  key(a,-27.7+2*(int(a*2)%2),2.33,.34*sin(a/3))
 passby(1.99,1.12,.74,-14,-1,2)
 rise(4,2.2,-13.5)
 # Spool stop. Hard mechanical click survives the cut to vacuum.
 key(4,-9,.96,.03)
 for t in [4.145,4.853,5.387]:
  drum(t,-15 if t<5 else -18,0)
  key(t+.064,-22,1.62,-.45)
 key(5.762,-7,1.21,.07)
 shimmer(4.79,1.16,-29,True)
 rise(5.952,.79,-16.5,590)
 passby(5.923,.51,.06,-18.2,1,.5)
def hook(at,last=False):
 prog1=[(26,[50,57,62,64], [38,45,50], [50,57,62,64,62,57,53,57]),
        (22,[50,53,58,60], [34,41,50], [46,53,58,62,60,58,53,57]),
        (29,[48,53,57,60], [41,48,53], [41,48,53,57,60,57,60,65]),
        (24,[48,55,60,64], [36,43,48], [48,55,60,64,67,64,60,55]),
        (26,[50,57,62,69], [38,45,50], [50,57,62,64,62,57,53,57])]
 prog2=[prog1[1],prog1[3],(26,[50,57,64,69],[38,45,53],[50,57,62,65,64,62,57,53]),(29,[53,60,65,69],[41,48,53],[53,60,65,69,67,65,60,57])]
 for j,(note,a,b,walk) in enumerate(prog2 if last else prog1):
  t=at+2*j
  power=1.5 if last else 0
  if last and j==0:power=-3.5
  if j==0 or not (j%2) or last:hit(t,-5+power,small=j==2)
  else:drum(t,-6,0)
  bass(t,note,1.99,-11.3+power,.41)
  choir(t-.06,b[:2],1.87,-12.8+power,'horn',1.1,.135,.302,.67,.044,6)
  choir(t+.01,a,1.89,-16+power,'string',.82,.34,.474,.83,.11)
  choir(t-.21,[k+12 for k in a[-2:]],2.2,-21+power,'air',1.04,.57,.486,.8,.049)
  for i,k in enumerate(walk):
   dt=t+i/4
   bow(dt+r(-.007,.006),k,(-14.5 if i in [0,3,4,6] else -18.1)+power,.205,-.41,2850)
   if last or j>0:
    bow(dt+r(.002,.011),k-(12 if i<4 else 0),-18+power,.202,.41,1950)
   if last and j and i%2:
    bow(dt+.125,k-12,-19.8,.156,.17,2950)
   if i in (0,3,4,6):
    shimmer(dt,.309,-32.3 if i==0 else -34.4)
   elif last:
    shimmer(dt,.108,-34.7)
  if j or last:crack(t+1.,-13.+power)
  for off,typ,g,p in [(1.,3,-10,.08),(1.5,1,-11,-.28),(.75,1,-11,.17)]:
   if j==0 and off!=1.5 and not last:continue
   drum(t+off,g+power,typ,p)
  if (j%2) or last:
   for off,typ,g,p in [(.375,2,-15,.28),(1.257,2,-14,-.45),(1.77,1,-11,.49)]:
    drum(t+off,g+power,typ,p)
  if j%2==0 or last:shimmer(t,1.97,-25.7)
  if j and j%2==0:shimmer(t-1.77,1.72,-28.3,True)
 # The descending fifth is the same call heard on the launch pad.
 theme=[(0,69,1.38),(1.5,76,.48),(2,74,1.21),(3.26,72,.68),
        (4,69,1.37),(5.5,72,.45),(6,67,.85),(7,64,.89)]
 if not last:theme.extend([(8,69,1.81)])
 for pos,k,d in theme:
  lev=(-14.9 if not last else -12.4)
  if last and pos<2:lev-=5
  bell(at+pos,k,lev-2,-.22,2.9,.8)
  choir(at+pos-.024,[k-12,k],d,lev,'string',.63,.117,.24,.47,.14,6)
  if last:choir(at+pos-.041,[k-17 if pos==5.5 else k-12],d,lev-3,'horn',.74,.161,.136,.56,.2,4)
def release():
 passby(6.264,.58,1.01,-16.6,-1,1.04)
 shimmer(7.68,.57,-33,True)
 key(9.972,-11.5,.93,.05)
 engine(9.78,6.42,-14.3,[0,.21,.38,.67,1.5,.4,2.4,1.18,3.39,1.25,3.98,.54,4.69,1.34,5.56,.2,6.2,.2])
 passby(12.46,.969,.975,-11.7,-1,1.6)
 passby(12.977,.849,1.44,-13.6,1,.62)
 rise(14,2.04,-16.6)
 key(13.937,-12.7,1.31,-.26)
 passby(14.81,.9,.991,-6.7,1,2.42)
 passby(14.844,.61,.602,-9.4,-1,1.15)
 drum(14.808,-4.9,3)
 rise(16,.86,-16.1)
def interior():
 # Rhythm recedes in the cabin. Keep the radio clear of the harmonic lead.
 drum(16,-11.2,0)
 shimmer(15.98,1.97,-33.1)
 engine(15.97,11.95,-26,[0,.18,.89,.55,3,.26,8,.45,10,.69,12,.57])
 for b,k in [(16,26),(18,22),(20,29),(22,24),(24,26),(26,21)]:
  bass(b,k,1.98,-20.8 if b<20 else -17.1,.26)
 for t,k,d,g in [(15.98,74,3,-18),(16.49,76,3,-21),(17,81,4,-23.2),(18,70,3.5,-23.5),(19.5,76,2,-26.1),(20,72,3.6,-22),(22,67,2.6,-22),(23.53,64,3.2,-20.4),(24,69,3.8,-17.5),(26.52,69,1.5,-24)]:
  bell(t,k,g,.41*sin(t*.309),d,1.15)
 for t,ch in [(16,[50,57,62,64]),(18,[46,53,58,62]),(20,[41,48,53,57]),(22,[48,55,60,64]),(24,[50,57,62,69]),(26,[45,52,57,62])]:
  choir(t-.3,ch,2.3,-27.1 if t<=18 else -23.9,'air',.04,.463,.64)
 for t in [16.48,17.49,18.48,19.5]:
  key(t,-31.6,2.57,-.3)
 key(19.938,-13,1.21,.28)
 passby(20.376,.436,1.078,-19.8,-1,.78)
 for a,k in [(20,[41,48,53,57]),(22,[48,55,60,64]),(24,[50,57,62,64])]:
  drum(a,-11.7 if a<24 else -8.7,0)
  choir(a-.036,k[:2],1.915,-23 if a<24 else -19,'horn',.92,.21,.358,.72)
  for j in range(8):
   bow(a+j*.25,k[j%4],-28.5+j*.59+(a-20),.214,.39*(1-2*(j%2)),1807)
  for j in (1,3):
   drum(a+.5*j,-19+(a-20)*1.54,1,-.46 if j==3 else .28)
 rise(25.237,1.89,-20.1,291)
 passby(25.26,.464,.675,-17,-1,1.12)
 drum(25.25,-7.5,3)
 rise(26.478,.94,-17,1090)
 key(26.48,-9,1.25,.06)
 rise(27.964,.97,-20.1,297)
def coda():
 passby(28.306,.491,.91,-15.6)
 passby(29.51,.848,.628,-16.8,-1)
 rise(30,1.581,-15.6)
 engine(29.777,6.24,-11.6,[0,.2,.38,.68,.92,.95,1.4,1.25,2.38,.86,3.19,1.36,3.67,1.41,4.25,.95,5.15,.4,6,.41])
 rise(31.3,.95,-15.6,345)
 hit(31.312,-7.6,True)
 passby(31.68,.762,.821,-13.8,-1,1.26)
 passby(32.351,.576,.625,-17.1,-1,.97)
 passby(33.08,.591,.916,-10.2,1,1.52)
 crack(33.037,-9.5)
 hit(33.007,-8.1)
 passby(33.993,.651,1.367,-10.8,-1,1.84)
 rise(35.87,1.81,-14.1,960)
 for i in range(11):
  drum(34.5+i*.125,-15.9+i*.52,1+i%2,(-1)**i*.436)
 # Black. A spacious logo chord and resonant afterimage on the last bar.
 hit(36,-4.5)
 bell(36.012,74,-12.1,-.23,3.85,1.37)
 bell(36.019,69,-15.7,.34,3.81,1.07)
 bell(37.024,76,-22,.22,2.79,.81)
 choir(35.995,[38,45,50],1.16,-15,'horn',.96,.065,1.21,.67,.02,6)
 choir(36.,[57,62,64,69],1.87,-20.7,'air',1,.24,1.19,.76,.09,5)
 bass(36,26,1.88,-14.2,.15)
 shimmer(36,3.559,-29.1)
def render():
 opening();stamp('opening')
 hook(6);release();stamp('flight')
 interior();stamp('voice')
 hook(28,True);coda();stamp('coda')
 for dest,dur,f,dt,lv in [('room',.581,6709,.009,-4.6),('hall',3.26,3407,.036,-3.63)]:
  bus[dest][:]=space(bus[dest],dur,f,dt)*amp(lv)
  stamp(dest)
 for k,v in bus.items():
  if k not in ('vox','tail'):
   wavfile.write(root/(k+'.wav'),sr,v)
 stamp('stems')
if __name__=='__main__':render()

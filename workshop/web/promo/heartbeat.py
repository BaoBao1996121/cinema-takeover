from instruments import *
# Counter-rhythm. Produce a faster pulse underneath the sustained central chords.
def stamp(t,note=38,db=0,crush=1,p=-.1):
 f=hz(note)
 u=tm(.8)
 q=u*f-.65*np.exp(-u*50)-.48*np.exp(-u*18)-.77*np.exp(-u*330)
 body=sin(q)+.46*sin(1.993*q+.11)+.322*sin(3.018*q+.4)+.206*sin(4.013*q+.24)
 drop=seg(u,0,0,.003,1.3,.014,1,.071,.61,.164,.17,.285,.05,.563,.01,.651,0)
 punch=body+.21*noise(u,117,574)+(.39*noise(u,790,3812)+.5*noise(u,1995,8474))*np.exp(-u*53)*crush
 x=np.tanh(1.6*punch)*drop
 add('drums',t,x,db,p)
 add('drums',t+.031,noise(u,127,646)*.238*drop,db,-p)
 u=tm(1.6)
 for j in range(2):
  q=u*f*(1.64-j*.27)+r()-.43*np.exp(-u*39)
  add('drums',t+.019+.015*j,np.tanh(sin(q)+.49*sin(q*3+r())+.25*noise(u,350,1227))*np.exp(-u*7.5)*ramp(u,.003,.076),db-12,-.66+j*1.34)
def ridge(t,note,db):
 # Grit, stereo brass stabs at the foot of the staccato string line
 u=tm(.342)
 x=np.zeros((len(u),2))
 for j in range(6):
  a=hz(note)*r(.989,1.011)*(1+j//3)
  q=a*u+r()+.12*np.exp(-u*62)
  x+=pan1(.92*sin(q)+.69*sin(q*2)+.55*sin(q*3)+.27*sin(q*5),(-1)**j*.7)
 e=seg(u,0,0,.015,1,.058,.79,.112,.51,.164,.26,.221,.06,.33,0)
 x=np.tanh(x*.66)
 y=filt(x+filt(x,129,631)*.6,53,2850)*e[:,None]
 add('brass',t,y,db)
def slam(at,g=0):
 t=tm(1.391)
 p=t*128.-3*np.exp(-t*23)
 metal=sin(p)*.7+sin(1.89*p)*.62+sin(p*3.331)*.41
 shell=stereo(t,72,379,.49)*.72+stereo(t,1593,12653)*.31+metal[:,None]*.65
 env=seg(t,0,0,.004,1,.018,.75,.041,.69,.115,.28,.31,.136,.67,.052,1,.018,1.34,0)
 add('drums',at,shell*env[:,None],g-6)
 add('drums',at+.196,shell*env[:,None],g-16)
 add('drums',at+.402,shell*env[:,None],g-24)
def main():
 for t,g in [(.07,-9),(2,-7),(6,1),(9.998,.5),(14,-1),(14.814,-1.1),(25.256,-7),(30,1),(31.29,-1),(32.01,1),(33.052,.8),(34,1.35),(36,1.1)]:slam(t,g)
 for t,root0,powa in [(6,38,-2),(8,34,-1),(10,41,-1),(12,36,-.14),(14,38,0),(20,41,-10),(22,36,-9),(24,38,-7),(28,34,-5.9),(30,36,.4),(32,38,.6),(34,41,1.)]:
  for off,tone,g,p in [(0,0,0,0),(.375,12,-7,.38),(.75,0,-4,-.24),(1.0,0,-2.6,.06),(1.26,7,-7.6,.36),(1.5,0,-4,-.27),(1.75,0,-7,.13)]:
   if t==6 and off in [1.26,1.75]:continue
   if off in [.375,1.26,1.75] and 16<t<30:continue
   stamp(t+off,root0+tone,g+powa,1,p)
   ridge(t+off,root0+tone,g+powa-2.)
  for off,k,g in [(0,12,-13),(.25,19,-17),(.375,12,-16),(.5,12,-15),(.75,12,-11),(1,12,-15),(1.25,19,-13),(1.5,12,-13),(1.75,19,-15)]:
   bow(t+off,root0+k,g+powa,.152,.43*cos(3*t+off),1733)
   if t>=30:bow(t+off+.125,root0,-16.7+powa,.139,-.42,1155)
 for t in (7.815,9.72,13.747,20.474,23.15,29.327,32.13):
  shimmer(t,.379,-29)
 passby(14.789,.752,.878,-8,1,4)
 passby(31.26,.654,.67,-12,-1,2)
 passby(32.148,.58,.74,-12,1,3)
 passby(34.057,.77,1.3,-10,1,1.5)
 for t,g in [(7,-13.3),(8.77,-15),(10.74,-13.5),(11,-12),(13,-11),(14.75,-12.9),(30.735,-10),(31,-11),(31.77,-10),(32.74,-9),(33.04,-10),(34.74,-10),(35,-9)]:
  crack(t,g)
 t=tm(2.5)
 # Distant objects recede into an open tail instead of ringing to the next hit.
 x=bus['brass']+bus['string']+bus['drums']+bus['fx']
 x+=space(x,.968,3700,.015)*.23
 wavfile.write(root/'strength.wav',sr,x)
if __name__=='__main__':main()

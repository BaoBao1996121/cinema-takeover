"""Equatorial launch port. Local z=0 is mean sea level, all dimensions in metres."""
from math import cos,sin,pi,tau,hypot,exp
import random
import port_detail as detail
import groundmotion
import numpy as np
from kit import Kit,circles,pos,coal,gun,grey,silver,white,ivory,rust,orange,yellow
import gpu as gl
from world import look

concrete=(.38,.365,.315)
teal=(.105,.22,.24)
blue=(.044,.128,.17)
glass=(.02,.065,.082)
iron=(.23,.245,.242)
slate=(.146,.162,.16)
dark=(.018,.023,.028)
maroon=(.36,.062,.031)
ochre=(.76,.322,.056)
paint=(.82,.77,.65)
cyan=(.91,1.94,2.1)
amber=(3.1,1.1,.104)
stop=(5.1,.086,.014)
def mesh(b):
    a=b.arrays()
    a[a[:,9]==0,9]=5
    return gl.Mesh(a)

def dais():
    b=Kit();B=b.box;E=b.beam;R=b.ring
    # Tidal caisson, chamfered wave wall and the six launch sockets.
    b.shape([(283,-9),(285,3,coal),(281,9,concrete),(279,11,gun),(44,11,iron),(44,-1,coal)],n=108)
    for r,z,w,h,c in [(282,5,4,1.1,rust),(277,11,2,1.8,grey),(255,11.07,18,.2,coal),(198,14,68,6,gun),(194,17,62,.8,slate),(151,21,22,19,iron),(147,36,12,18,coal),(144,46,15,2,gun),(149,51,14,4,silver),(149,53,12,.6,iron),(64,23,17,27,coal),(62,42,17,12,gun),(64,49,23,4,grey),(60,51,14,1,iron),(47,9,6,17,grey)]:
        R(r,z,w,h,c,n=108)
    for r in [246,263.8,274,144,151]:
        R(r,11.22 if r>160 else 53.41,.25,.08,yellow if r!=144 else paint,n=108)
    for z in (30,34,40,43,47):R(154,z,5,1.25,grey if z!=34 else rust,n=108)
    for j,a in enumerate(circles(108)):
        q=a+tau/108
        E(pos(a,156,31),pos(q,156,47),1.24,grey)
        E(pos(a,156,47),pos(q,156,31),.84,gun)
        E(pos(a,154,52),pos(a,185,16),1.62,concrete)
        B(a,155,39,4,1.7,25,silver if j%3 else gun)
        B(a,156,48,3,5,.42,cyan if j%3 else amber,3)
        B(a,277,9.4,5,3,6,grey)
        B(a,278.5,12.3,1.9,1.4,1.1,ochre)
        B(a,255,11.23,.34,6,.08,paint)
        B(a,65,43,20,1.8,17,grey)
        if j%3==0:
            B(a,267,16,.34,.34,10,grey)
            B(a,267,21,3.5,.86,.45,cyan,3)
    return mesh(b)

def wedge():
    # Repeat this sector six times. The gap is the flight channel.
    b=Kit();B=b.box;E=b.beam
    rng=random.Random(1586)
    a=pi/6
    B(a,105,23,62,68,22,coal)
    B(a,105,36,58,63,4,iron)
    B(a,105,39,55,61,3,dark)
    B(a,105,40.6,47,53,.22,maroon)
    for j in range(13):
        B(a,105,40.74,44,1.25,.15,coal,t=(j-6)*3.75)
    for s in (-1,1):
        B(a,106,44,63,7,16,gun,t=29*s)
        B(a,106,52,62,5,1,concrete,t=29*s)
        B(a,106,52.6,62,.36,.21,yellow,t=26.6*s)
        B(a,106,48,65,.86,1.1,amber,3,t=25.32*s)
        for i in range(7):
            r=79+i*9
            B(a,r,48,3.4,9,10,grey,t=29*s)
            B(a,r,53,2.4,3,.9,ochre,t=29*s)
            B(a,r,53.4,.82,1.1,.6,cyan,3,t=29*s)
        for r in ((77,130) if s==1 else ()):
            B(a,r,46,6,55,10,gun)
            B(a,r,51,6,55,1,grey)
            B(a,r,51.63,1.5,45,.34,paint)
        for j in range(14):
            y=s*(34+j*2.2)
            E(pos(a,72,49,y*.56),pos(a,142,49,y),.91,rng.choice((concrete,coal,grey)),h=3.4)
    for j in range(8):
        a0=(j-3.5)*pi/28
        for r in [186,222,235]:
            if r<200 and abs(a0)<.31:continue
            if abs(a0)>.37 and r>212:continue
            base=11 if r>221 else 17.42
            z=base+rng.uniform(4,12)
            B(a0,r,(base+z)/2,11,17,z-base,rng.choice((slate,teal,grey,iron)))
            B(a0,r,z+.18,12,18,.5,concrete)
            for k in range(4):
                B(a0,r+2,z+.74,3,1.8,.8,gun,t=k*3-5)
                B(a0,r+5.6,z-1.4,.3,2.1,1.1,glass,t=k*3-5)
            B(a0,r-2.9,z+.56,.7,14,.63,grey)
    return mesh(b)

def service():
    """Small scale elements used around the launch apron."""
    b=Kit();B=b.box;E=b.beam
    rng=random.Random(2101)
    for j in range(24):
        a=j*pi/72;z=11.8
        # Narrow cast-in sea-wall inspection walk.
        q=a+pi/72
        for h in (12.06,12.6):E(pos(a,274,h),pos(q,274,h),.085,paint)
        B(a,274,z,.13,.13,1.75,iron)
        B(a,281,7,2.2,1.52,7,coal)
        B(a,280.5,10,2.6,2,1.4,gun)
        B(a,278,11.38,1.7,2.2,.42,ochre)
        if j%3==1:
            B(a,276,12.2,1.1,1.1,1.5,gun)
            B(a,276,13,.83,.83,.41,amber,3)
        for h,r,d in ((11.63,243,.32),(11.91,242.3,.53),(12.04,241.45,.29)):
            E(pos(a,r,h),pos(q,r,h),d,gun if r!=242.3 else silver)
        if j%4==0:
            for h in (2.6,5.8,8.6):B(a,283.25,h,1,5,.47,grey)
            for side in (-2,2):B(a,282.7,5.7,.83,.54,8,gun,t=side)
        # Extra bollards, runway lights and markings large enough to read from above.
        B(a,264.5,11.53,.67,1.4,.78,gun)
        B(a,264.5,11.99,.52,1.08,.31,cyan,3)
        if j%6==2:
            for k in range(-4,5):B(a,269,11.1,4,.72,.12,paint,t=k*1.2)
    # Emergency response bay and exposed pipe truss.
    a=pi/6
    B(a,216,17.7,27,38,12.1,slate)
    B(a,216,23.8,28,40,.61,concrete)
    for y in (-13,-4.5,4.5,13):
        B(a,229.6,16.3,1.2,7.4,9,coal,t=y)
        B(a,230.3,16.3,.47,6.8,8.8,gun,t=y)
        B(a,230.68,21,.54,6,.32,amber,3,t=y)
        B(a,230.6,15.8,.4,6.57,.92,rust,t=y)
        B(a,230.67,18.1,.44,5.6,.97,glass,t=y)
        B(a,236,11.53,10,.39,.08,paint,t=y-3.9)
        B(a,205,25.34,5,6,2.6,gun,t=y)
        for i in range(4):
            B(a,205,26.64,4,.5,.21,grey,t=y+i-1.5)
    for i in range(2):
        r=213+7*i
        B(a,r,30,2.4,1.4,12.8,gun,t=17)
        B(a,r,35,2.7,1.7,1.6,maroon,t=17)
        B(a,r,36.6,1,1,.48,stop,3,t=17)
    for j in range(-8,9):
        B(a,188,25,1.74,1.48,14,grey,t=j*3.8)
        if j%3==1:B(a,188,32,2,2,.38,cyan,3,t=j*3.8)
        for h in [27,29,31]:B(a,188,h,2.2,1.95,.54,rust,t=j*3.8)
    for h in [22,25,28,31]:
        B(a,188,h,1.7,64,.87,gun)
        for j in (-1,1):E(pos(a,188,h,-32*j),pos(a,201,h-2,-23*j),.85,gun)
    return mesh(b)

def tower(high):
    # Paired launch pylons: tapered buttresses, open diagonal lacing, heat
    # shields, service lifts, cable trays and a suspended observation gallery.
    b=Kit();B=b.box;E=b.beam
    rng=random.Random(1871+high)
    levels=11 if high else 7
    Z=34+levels*26
    def radius(z):return 180+26*((Z-z)/(Z-34))**2
    for s in (-1,1):
        B(0,193,26,61,26,21,grey,t=21*s)
        B(0,195,35,49,22,8,gun,t=21*s)
        E((219,s*28,37),(188,s*22,Z*.56),8,concrete,h=12)
        E((213,s*33,37),(183,s*27,Z*.53),2.6,gun,h=4.2)
        E((209,s*33,37),(179,s*27,Z*.53),1.4,silver)
        B(0,165,(Z+31)/2,13,14,Z-31,coal,t=s*19)
        for y in (11,27):
            B(0,165,(Z+31)/2,16,2.8,Z-31,grey,t=s*y)
            B(0,157,(Z+31)/2,1.9,3.1,Z-31,silver,t=s*y)
        for k in range(4):
            B(0,158,(Z+27)/2,2.1,1.4,Z-27,(gun,grey,teal,silver)[k],t=s*(14+3*k))
        for j in range(levels):
            z=34+j*26;x=radius(z);X=radius(z+26)
            pale=concrete if j%5<4 else maroon
            for y in (14,26):
                E((x,s*y,z),(X,s*y,z+26),3.7,pale,h=6)
                E((171,s*y,z),(X,s*y,z+26),1.7,grey)
                E((x,s*y,z),(171,s*y,z+26),1.35,gun)
            E((x,s*14,z),(X,s*26,z+26),1.71,grey)
            E((x,s*26,z),(X,s*14,z+26),1.58,grey)
            B(0,(x+161)/2,z,x-151,21,3.15,iron,t=s*20)
            B(0,(x+161)/2,z+1.4,x-150,21.4,.64,silver,t=s*20)
            B(0,164,z+13,11,4,20,pale,t=s*27)
            B(0,164,z+13,8,.65,16,gun,t=s*29)
            for k in range(4):
                B(0,164,z+7+k*3.7,7,.6,1.05,slate if k else ochre,t=29.5*s)
            if j%3==0 or j==levels-1:
                B(0,161,z+1,12,3,5,rust,t=s*30)
                B(0,161,z+3.6,3,1,.5,stop,3,t=s*31)
            if j%2==1:
                B(0,x,z,8,20,6,coal,t=20*s)
                B(0,x+4,z,1.31,18,4.3,grey,t=20*s)
                B(0,x+4.7,z+.5,.31,13,.6,cyan,3,t=20*s)
            for k in range(6):
                B(0,rng.uniform(160,171),z+rng.uniform(3,23),rng.uniform(1,3),2,rng.uniform(2,6),rng.choice((slate,gun,iron,concrete)),t=s*29.1)
            E((163,s*12,z),(163,0,z+13),1.2,silver)
            E((x,s*12,z),(X,0,z+26),1.65,rust if j%3==0 else gun)
            if s==1:B(0,166,z,19,24,2.4,grey)
        B(0,174,Z,36,20,11,gun,t=s*20)
        B(0,173,Z+6,33,22,2.3,concrete,t=s*20)
        B(0,173,Z+7.5,30,19,2.2,rust,t=s*20)
        B(0,172,Z+10,20,12,4,silver,t=s*20)
        H=35 if high else 22
        for r in [165,180]:
            B(0,r,Z+12+H/2,1.1,1.1,H,grey,t=s*21)
            B(0,r,Z+12+H,1.3,1.3,1.2,stop,3,t=s*21)
            for n in range(5):B(0,r,Z+14+n*H/6,2,2,.8,maroon,t=s*21)
        for r in [173,174.4,176,177]:
            B(0,r,Z*.5+19,.84,.84,Z-24,silver if r==173 else gun,t=7*s)
        # Tension stays leave the central launch corridor unobstructed.
        for j in range(4):
            E((185,s*(20+j),Z-11*j),(231,s*(53+5*j),14),.49,gun)
            B(0,231,15,7,6,8,grey,t=s*(53+5*j))
    for z in [59,Z-40,Z-18]:
        B(0,171,z,35,70,9,gun)
        B(0,171.6,z+3,37,71,2,concrete)
        B(0,172,z+4.56,34,68,1.6,iron)
        B(0,171,z,36,71,3,glass)
        for i in range(-8,9):
            B(0,189.2,z,.61,3.4,.76,cyan if i%3 else amber,3,t=i*3.8)
            B(0,153.35,z,.5,3.05,.62,cyan,3,t=i*3.8)
            B(0,189,z+3.5,1.1,.23,4.1,grey,t=i*3.8)
    detail.balcony(b,levels)
    return mesh(b)

def land():
    b=Kit();B=b.box;E=b.beam
    def box(x,y,z,w,d,h,c,m=0):B(0,x,z,w,d,h,c,m,t=y)
    rng=random.Random(286)
    b.quad([(-15800,-15800,0),(15800,-15800,0),(15800,15800,0),(-15800,15800,0)],(.033,.11,.142),10)
    # Coastline rises behind the reclaimed apron. Subdivide to keep rock faces visible.
    xx=np.linspace(-11500,11500,180)
    yy=np.array([600,850,970,1140,1290,1470,1700,1840,2200,2550,2780,2990,3210,3530,3880,4250,4490,4890,5440,6100,7030,7800,9050,11100,13200])
    def pt(x,y):
        u=rng.uniform(-43,43)+x;v=rng.uniform(-55,55)+y
        coast=988-350*sin(.0012*u)**2+120*sin(.004*u)
        h=.48+.21*sin(.00131*u+.002*v)+.096*sin(.0027*u-.0015*v)+.093*sin(.0017*u-.003*v)+.026*sin(.007*u-.005*v)
        h+=rng.uniform(-.024,.024)
        z=max(-37,min(24+min(1300,(v-1770)*.225)+h*54,v-coast)*h) if v>1720 else min((v-coast)*.23,4+h*5)
        if v<990 and abs(u)<2300:z=-20
        return (u,v,z)
    pts=[[pt(x,y) for x in xx] for y in yy]
    for j,row in enumerate(pts[:-1]):
        for i,p in enumerate(row[:-1]):
            a,c,d=row[i+1],pts[j+1][i+1],pts[j+1][i]
            r=rng.uniform(.86,1.13)
            col=np.array((.097,.129,.074) if p[2]<580 else (.164,.168,.145))*r
            b.quad([p,a,c,p],col)
            b.quad([c,d,p,c],col)
    # Central industrial park. Mismatched roof heights, hangars, solar sawteeth.
    box(0,1410,1,4500,970,20,gun);box(0,1410,11.1,4502,968,.41,slate)
    box(0,930,11.4,4504,7,.7,concrete)
    for j in range(9):
        for i in range(39):
            x=110*(i-19);y=992+j*103
            if abs(x)<50 or abs(abs(x)-440)<80 or rng.random()<.14:continue
            h=rng.uniform(16,55)+(rng.random()**7*210 if j>3 else 0)
            w=rng.uniform(54,98);d=rng.uniform(61,91)
            box(x,y,11+h*.5,w,d,h,rng.choice((teal,iron,concrete,gun,slate)))
            box(x,y,11+h,w+1.4,d+1.4,1.3,rng.choice((concrete,silver,iron)))
            box(x-18,y,13+h,w*.24,18,4,grey)
            if h<62:
                for k in (-1,0,1):
                    box(x+k*w*.28,y,12+h,w*.18,d*.93,1.4,gun)
                    box(x+k*w*.28,y-.5*d,20,w*.19,1,15,coal)
            else:
                for k in range(17,int(h),14):
                    box(x,y,k,w+.4,d+.4,4,glass)
                box(x+7,y,22+h,1.1,1.1,24,gun)
                box(x+7,y,34+h,1.8,1.8,1.6,stop,3)
    for s in (-1,1):
        # Long marine terminals and quay head, piled trestles and short breakwaters.
        for x,y,w,d in [(456,210,191,1430),(893,627,251,600),(1280,485,205,890),(1730,577,264,702),(2200,280,175,1300)]:
            x*=s
            box(x,y,1,w,d,17,slate);box(x,y,9.5,w+4,d+1,3,concrete)
            box(x,y,11.1,w-4,d-5,.26,iron)
            for a in (-1,1):
                box(x+a*w*.5,y,5,4,d,1.65,maroon)
                box(x+a*(w*.5-4),y,11.24,.64,d,.15,yellow)
                for k in range(int(d/32)):
                    Y=y-d*.5+13+32*k
                    box(x+a*(w*.5+2),Y,4,2.5,4.5,11,coal)
                    box(x+a*(w*.5-1.),Y,11.8,2.2,2.2,1.84,ochre)
            if abs(x)>600:
                for k in range(int((d-25)/70)):
                    Y=y-d*.5+49+70*k
                    if k%4==0:
                        box(x,Y,26,w*.73,58,30,slate);box(x,Y,41,w*.73+2,60,2,concrete)
                        for n in range(7):box(x+15*(n-3),Y,42,8,51,1.51,gun)
                    else:
                        for n in range(10):
                            dh=rng.randint(1,5)*3
                            box(x+(n-4.5)*w*.076,Y,11+dh*.5,w*.069,45,dh,rng.choice((maroon,ochre,gun,grey,teal,concrete)))
        # Twin access decks bridge the navigation cuts.
        box(s*318,0,9,90,49,4,grey);box(s*318,0,11,88,34,.6,coal)
        for j in range(4):
            x=s*(287+21*j)
            box(x,0,4,6,34,10,slate)
            for a in (-1,1):E((x,a*20,9),(x+16*s,a*20,2),1,gun)
        for y in (-21,21):
            box(s*318,y,11.9,90,1,2,concrete)
            box(s*318,y,13,90,.26,.24,ochre)
        x=s*456
        box(x,211,11.25,27,1427,.18,coal)
        for u in (-13,0,13,-79,-61,61,79):
            box(x+u,211,11.37,.41,1426,.2,yellow if abs(u)<42 else gun)
        for j in range(68):
            y=-500+21*j
            for u in (-6.5,6.5):box(x+u,y,11.38,.24,8,.09,paint)
            if j%3==0:
                box(x+14,y,22,.54,.54,22,gun)
                box(x+12,y,33,5,.51,.61,grey)
                box(x+10,y,32.65,1.5,.88,.41,cyan,3)
            if abs(y)<42 or j%6==0:continue
            for a in (-1,1):
                for k in range(4):
                    p=x+a*(24+k*8)
                    z=11.4
                    for n in range(rng.randint(1,4)):
                        box(p,y,z+1.41,6,17.9,2.78,rng.choice((blue,teal,slate,maroon,concrete,iron,ochre,gun)))
                        z+=2.83
    detail.skyline(b)
    # Raised guideway from the terminal to mainland.
    box(0,635,9,73,715,4,slate);box(0,635,11,64,718,.53,coal)
    for u in (-33,-29,-18,-14,0,14,18,29,33):
        box(u,635,11.51,.71,714,.45,concrete if abs(u)>16 else yellow)
    for j in range(18):
        y=290+40*j
        box(0,y,3,52,8,10,gun)
        for s in (-1,1):
            box(s*32,y,17,.43,.43,12,iron)
            box(s*32,y,23,2,.52,.44,cyan,3)
            E((s*32,y,10),(s*32,y+18,2),1.42,grey)
            E((s*32,y+18,2),(s*32,y+40,10),1.42,grey)
    return mesh(b)

def crane(raw=False):
    b=Kit();B=b.box;E=b.beam
    orange2=(.62,.15,.04)
    def box(x,y,z,w,d,h,c,m=0):B(0,x,z,w,d,h,c,m,t=y)
    for a in (-1,1):
        for s in (-1,1):
            x=a*9;y=s*18
            box(x,y,1.7,4,12,3.4,coal)
            box(x,y,4,4.5,9,2.6,ochre)
            E((x,y,5),(x,s*9,38),3.4,orange2)
            E((x,y,6),(-x,y,35),1.3,maroon)
            E((x,y,5),(x,y,37),1.2,maroon)
        box(a*9,0,36,4,42,5,maroon)
        E((a*9,-17,15),(a*9,17,15),2.8,maroon)
        E((a*9,17,15),(a*9,-17,36),1.5,orange2)
        y=a*7
        E((-15,y,38),(0,y,79),2.3,orange2)
        E((18,y,38),(0,y,79),2.4,orange2)
        for x in (-36,-24,31,48,71,85):
            E((x,y,43),(0,y,78),.39,coal)
        for z in (38,43):box(23,y,z,131,1.3,1.5,orange2)
        for j in range(26):
            x=-42+j*5
            E((x,y,38+5*(j%2)),(x+5,y,43-5*(j%2)),.73,orange2)
        for j in range(2):
            x=54+j*9
            E((x,a*3,39),(x,a*3,27),.155,coal)
    box(59,0,39,14,17,4,ochre);box(59,0,26,11,8,2.2,yellow)
    box(0,0,79,6,18,4,maroon);box(0,0,81.1,1.2,1.2,1,stop,3)
    box(21,0,37,131,15,1,gun)
    box(-28,0,43,18,16,10,concrete);box(-30,0,48,12,15,1.8,grey)
    box(17,0,34,8,15,6,grey);box(17,0,34,8.5,15.3,2.4,glass)
    box(88,0,43,2,16,2,maroon);box(88,0,44,1.2,1.2,1,stop,3)
    # Walkways, trolley wheels, end stops and segmented operator glazing.
    for s in (-1,1):
        box(23,s*7.75,39,131,.13,.15,paint)
        box(23,s*7.75,39.62,131,.13,.15,paint)
        for i in range(22):
            box(-40+i*6,s*7.75,38.7,.18,.17,2.02,iron)
        for i in range(7):
            box(13.58+i*1.12,s*7.79,34,.19,.16,2.71,grey)
        for i in range(4):
            x=-39+40*i
            box(x,s*7.8,40.22,.49,.56,.37,amber,3)
        box(0,s*7,76,2.71,3.94,6,rust)
        box(0,s*7,78,2.83,4.14,1.61,paint)
        box(-31,s*8.16,42,9.6,.6,3,gun)
        for i in range(11):box(-35+i*.82,s*8.6,42,.52,.21,2.8,iron)
    return b.arrays() if raw else mesh(b)

def freighter(tug=False):
    b=Kit();B=b.box;E=b.beam
    def box(x,y,z,w,d,h,c,m=0):B(0,x,z,w,d,h,c,m,t=y)
    # Hard chine hull. Cross sections narrow towards the bulbous bow.
    L=26 if tug else 172
    W=10 if tug else 28
    H=4 if tug else 12
    frames=[(-.5,.27,.86),(-.46,.48,.94),(-.31,.5,1),(.28,.5,1),(.383,.367,1.06),(.467,.16,1.15),(.5,.003,1.18)]
    def p(i,s,z):
        x,w,h=frames[i]
        return (L*(x-.018*(x+.5)*(1-z)),W*w*s*(.85+z*.15),H*h*z)
    for j in range(1,len(frames)):
        for s in (-1,1):
            for a,d,c in ((-.2,.16,rust),(.16,.86,maroon if tug else blue),(.86,.97,ochre if tug else gun),(.97,1,ivory)):
                b.quad([p(j-1,s,a),p(j,s,a),p(j,s,d),p(j-1,s,d)],c)
            b.quad([p(j-1,s,1),p(j,s,1),p(j,0,1),p(j-1,0,1)],iron)
            E(p(j-1,s,1),p(j,s,1),.15 if tug else .28,paint)
        if j in (1,len(frames)-1):
            i=0 if j==1 else j
            b.quad([p(i,-1,-.1),p(i,1,-.1),p(i,1,1),p(i,-1,1)],gun)
    if tug:
        box(2,0,5,11,7,2.6,concrete);box(.7,0,7,7,7.4,2.1,ochre)
        box(.7,0,7.72,7.23,7.6,1.45,glass);box(.7,0,8.5,8,8,.4,paint)
        for s in (-1,1):
            box(-4,s*2.6,6,1.4,1.3,5,maroon);box(-4,s*2.6,8.65,1.5,1.35,.84,coal)
            for j in range(6):box(j*3-7.5,s*4.9,2,1.3,.8,2.6,coal)
        box(0,0,10.8,.25,.25,5,gun);box(0,0,12,.24,4,.28,paint)
        box(0,0,13.5,.33,.33,.35,cyan,3)
    else:
        box(-57,0,18,26,25,13,ivory);box(-56,0,25,18,23,10,paint)
        box(-55,0,31,15,31,5,ivory);box(-55,0,31,15.42,31.49,2.42,glass)
        box(-55,0,34,16.2,32,1,concrete)
        for y in (-11,11):
            for j in range(9):
                x=-67+j*2.5
                box(x,y*1.15,20,1.5,.4,1,glass)
            box(-55,y,34.6,2.7,1.3,.75,cyan,3)
            box(-70,y*.61,23,6,5,21,rust);box(-70,y*.61,34,6.3,5.2,4,coal)
        for z in (15,19,23,28):box(-57,0,z,27,26,.6,silver)
        box(-55,0,40,.78,.78,13,grey);box(-55,0,44,.6,12,.71,silver)
        box(74,0,17,.58,.58,9,grey);box(-55,0,46.6,.92,.92,.9,stop,3)
        rng=random.Random(130)
        for j in range(8):
            for k in range(9):
                for r in range(rng.randint(2,5)):
                    box(j*12.4-36,k*2.73-10.92,13.7+r*2.87,12,2.51,2.75,rng.choice((teal,maroon,ochre,ivory,gun,slate,blue)))
    return mesh(b)

def wake(tug):
    b=Kit()
    L=26 if tug else 172
    W=10 if tug else 28
    rng=random.Random(278)
    for a in (-1,1):
        for j in range(200):
            u=rng.random()
            x=L*(.44-2.1*u);y=(W*(.46+u*.78+rng.uniform(-.24,.24)*u)+rng.uniform(-.8,.8))*a
            if x>L*.25:y*=1-(x/L-.25)*1.7
            w=L*rng.uniform(.01,.06)
            d=rng.uniform(.12,.82)
            z=.19+rng.random()*.19
            k=(1-u)*rng.uniform(.14,.61)
            b.quad([(x,y,z),(x-w,y-.1*w*a,z),(x-w*1.5,y+d*a,z),(x-w*.6,y+d*a+.14*w*a,z)],(.75*k,k,k))
    return mesh(b)

def shuttle():
    b=Kit();B=b.box
    B(0,0,1.15,11,2.9,1.3,gun)
    B(0,-1.45,2.4,7.3,2.81,2.55,concrete)
    B(0,-1.45,2.5,7.33,2.86,1.55,teal)
    B(0,4.01,2.19,2.9,2.92,2.3,ochre)
    B(0,4.01,2.53,2.96,2.97,1.16,glass)
    B(0,4.1,3.45,3.01,3.07,.3,paint)
    for s in (-1,1):
        for x in (-4,-2.5,4):B(0,x,.65,1.3,.55,1.3,coal,t=s*1.34)
        B(0,5.53,1.4,.18,.51,.44,cyan,3,t=s*1.09)
        B(0,-5.53,1.4,.14,.42,.39,stop,3,t=s*1.09)
        B(0,3.4,3.74,.6,.3,.28,amber,3,t=s*.69)
    return mesh(b)

class Port:
    def __init__(self):
        self.apron=Apron();self.land=land();self.pad=dais();self.wedge=wedge()
        self.towers=(tower(True),tower(False))
        self.service=service()
        b=Kit()
        rng=random.Random(729)
        for i in range(97):
            x,y=rng.gauss(0,1.7),rng.gauss(0,1.6)
            z=rng.gauss(0,.87)
            w=rng.uniform(.08,.45)
            b.beam((x,y,z),(x*.93,y*.93,z+rng.uniform(.19,1.23)),w,rng.choice((paint,ivory,white,silver)))
        self.spray=mesh(b)
        self.crane=crane();self.cargo=freighter();self.tug=freighter(True)
        self.wake=(wake(False),wake(True))
        self.truck=shuttle()
        self.failure=crane(True)
        self.bent=gl.Mesh(self.failure)
        self.last=None
        b=Kit();rng=random.Random(137)
        for i in range(67):
            x,y,z=rng.uniform(-18,18),rng.uniform(-9,9),rng.uniform(.1,4)
            p=(x,y,z)
            b.beam(p,(x+rng.uniform(-6,6),y+rng.uniform(-6,6),rng.uniform(1,6)),rng.uniform(.35,2.9),rng.choice((gun,coal,maroon,dark)))
            if i%4==0:b.box(0,x,z,1.3,1,1.2,amber,3,t=y)
        self.scrap=mesh(b)
    def buckle(self,age):
        # Absolute-time deformation keeps the fall identical after a rewind.
        dt=min(4.75,age)
        if self.last==dt:return self.bent
        self.last=dt
        arr=self.failure.copy()
        x,y,z=arr[:,:3].T.copy()
        fx=min(1.,dt/3.76)
        theta=1.165*fx**1.81
        sway=.044*sin(11.7*dt)*exp(-dt*1.7)
        if dt>3.76:theta+=.11*sin((dt-3.76)*9)*exp(-4.7*(dt-3.76))
        a=theta+sway
        c=cos(a);s=sin(a)
        arr[:,0]=x*c+(z-3.4)*s
        arr[:,2]=3.4+(z-3.4)*c-x*s
        arr[:,1]=y+z*.075*fx
        # Crack the long truss span into independently falling pieces.
        j=np.arange(len(x))//36
        delta=np.clip(dt-.38-(j%7)*.13,0,3.35)
        separate=((x.reshape(-1,36).mean(axis=1)>22)&(z.reshape(-1,36).mean(axis=1)>20)).repeat(36)
        arr[:,1]+=np.where(separate,delta*5.61*np.cos(j*2.39),0)
        arr[:,0]+=np.where(separate,delta*3.83*np.sin(j*3.67),0)
        arr[:,2]-=np.where(separate,delta**2*4.85,0)
        # Jam the counterweight against the fractured trestle.
        arr[:,2]-=np.maximum(-x-8.,0.)*fx**1.64
        arr[:,2]=np.maximum(arr[:,2],np.where(arr[:,0]<26.5,.72,-15))
        arr[:,3]=self.failure[:,3]*c+self.failure[:,5]*s
        arr[:,5]=self.failure[:,5]*c-self.failure[:,3]*s
        arr[:,6:9]*=1.-.66*fx
        self.bent.radius=None
        gl.BindBuffer(34962,self.bent.buf)
        gl.BufferData(34962,arr.nbytes,gl.pointer(arr),35040)
        return self.bent
    def draw(self,draw,t,ground,eye):
        z=ground;centre=(0,0,z)
        dz=eye[2]-ground
        if dz>13000:return
        self.apron.draw(draw,t,z,eye)
        draw(self.land,centre,0.)
        draw(self.pad,centre,0.)
        for i,a in enumerate(circles(6)):
            draw(self.towers[(i+1)%2],centre,a)
            if dz<3200:draw(self.wedge,centre,a)
            if dz<1400:draw(self.service,centre,a)
        if dz>5200:return
        for s in (-1,1):
            for k in range(7):
                side=s if k%3!=1 else -s
                model=self.buckle(t-1349.75) if s==-1 and k==1 and t>=1349.75 else self.crane
                draw(model,(s*456+70*side,-431+199*k+25*s,z+11.5),0 if side>0 else pi)
            for k in range(4):
                draw(self.crane,(s*792,372+154*k,z+11.5),pi if s>0 else 0)
            draw(self.cargo,(s*581,171+s*80,z+.23*sin(t*.47)),s*pi*.5)
            if dz>2400:continue
            # Two-way haulage, one truck at a time through each marked lane.
            for j in range(5):
                # The western terminal closes to traffic at the first impact.
                ts=1350.+2.*(1-exp(-(t-1350.)*.5)) if s<0 and t>1350. else t
                angle=.014*(ts-1140)+j*1.18+s*.4
                y=335+687*sin(angle)
                c=cos(angle)
                bend=(c*c+.00035)**.5
                offset=6.3*c/bend
                yaw=np.arctan2(687*c,-6.3*.00035*sin(angle)/bend**3)
                draw(self.truck,(s*456+offset,y,z+11.44),yaw)
        if 1351.62<t<1357.83:
            # Displaced water leaves the surface in delayed parabolic arcs.
            for j in range(26):
                dt=t-1351.62-j*.061
                if dt<0:continue
                a=j*2.457
                h=(9.71+5.8*sin(3.21*j))*dt-4.905*dt*dt
                if h< -3:continue
                r=3+dt*(4+2.1*cos(j))
                draw(self.spray,(-301+r*cos(a)-.94*j,-256+r*sin(a),z+h),a)
        if t>1351.32:draw(self.scrap,(-454,-208,z+11.6),0.)
        if t>2041.68:draw(self.scrap,(88,-152.42,z+250),pi/6)
        for i in range(8):
            is_tug=i>1
            d=(-1)**i
            x=(t*(5.81+i*.17)+i*715+534)%7600-3800
            y=-(602+52*(i-2) if is_tug else 945+287*i)
            p=(d*x,y,z+.29*sin(t*.8+i*1.3))
            yaw=pi if d<0 else 0
            draw(self.tug if is_tug else self.cargo,p,yaw)
            draw(self.wake[is_tug],(p[0],p[1],z),yaw)
        if dz>2300:return
        # Port launches run continuous return loops inside their own channels.
        for s in (-1,1):
            a=.029*(t-1346)+s*.29
            x=s*(274+33*cos(a))
            y=-334+169*sin(a)
            d=np.arctan2(169*cos(a),-s*33*sin(a))
            draw(self.tug,(x,y,z+.16*sin(1.41*t)),d)
            draw(self.wake[True],(x,y,z),d)
            a=.023*(t-1140)+s
            x=s*(681+42*cos(a))
            y=34+452*sin(a)
            d=np.arctan2(452*cos(a),-s*42*sin(a))
            draw(self.tug,(x,y,z+.13*cos(t)),d)
            draw(self.wake[True],(x,y,z),d)
        for i in range(7):
            a=i*tau/7+.033*(t-1140)
            draw(self.truck,pos(a,251,z+11.19),a+pi/2)

def camera(t,ground):
    u=t-1140
    a=-2.026+1.19*sin(.029*u)
    r=713+181*cos(.086*u)
    return look(pos(a,r,ground+356+169*cos(.072*u)),(0,0,ground+127),660.)

def quay_camera(t,ground):
    u=t-1140
    x=-380+74*sin(.034*u)
    return look((x,-614-49*cos(.052*u),ground+64+46*cos(.049*u)),(-44,0,ground+132),636.)



def crisis_camera(t,ground):
    if t>2030.:
        u=t-2041.68
        return look((240+49*sin(u*.12),-494+31*sin(u*.17),ground+215+25*sin(u*.19)),(39,-103,ground+216),711)
    u=t-1349.75
    return look((-230+59*sin(u*.09),-506+58*sin(.132*u),ground+114+58*sin(.124*u)),(-387,-241,ground+46-16*sin(.18*u)),735.)


# Apron C. Coordinates are relative to the centre of the through-hangar, at deck height.
def _xyz(b):
    return lambda x,y,z,w,d,h,c,m=5:b.box(0,x,z,w,d,h,c,m,t=y)

def _hangar():
    import crew
    b=Kit();B=_xyz(b);E=b.beam
    rng=random.Random(291)
    # A single solid deck. Sub-centimetre discontinuities are shaded in
    # port_detail so the concrete cannot flicker at high camera altitudes.
    B(0,0,-6.83,155,182,13.66,(.209,.210,.196),24)
    B(0,132.5,-2.34,49,83,4.55,iron)
    for s in (-1,1):
        B(s*24,131,.51,.54,86,1.07,grey)
        for x in (3,13,17,22):
            B(s*x,0,.008,.137,174,.014,paint if x==17 else ochre)
        for j in range(-24,25):
            B(s*.22,j*3.5,.009,.13,1.61,.018,paint)
            if j%3==0:B(16*s,j*3.5,.011,3,.22,.018,paint)
        for y in range(-74,75,17):
            B(73*s,y,7,.36,.36,14,iron)
            B(73*s,y,14,3.4,.74,.25,cyan,3)
    for x in (-53,0,53):
        # Three adjacent through hangars with faceted skylights and open web trusses.
        for s in (-1,1):
            u=x+s*23
            B(u,0,8,.8,72,16,teal,27)
            B(u,0,1,.91,72,2,slate)
            B(u,0,2.3,.94,72,.31,ochre)
            B(u,0,10.7,.96,72,3.7,glass,26)
            B(u,0,12.6,1.2,72,.29,silver)
            B(u,0,8.8,1.2,72,.63,gun)
            B(u,0,15,2.3,76,2.7,iron)
            B(u,-36,8,3.3,1.4,16,concrete)
            B(u,-36.9,6,2.9,.46,3,teal)
            B(u,-37,16,3.6,.3,.46,amber,3)
            for j in range(-8,9):
                y=j*4.5
                B(u,y,7.5,1.51,.68,15,grey)
                E((u-s,y,10),(u-s*4.8,y,14.3),.61,gun)
                B(u-s*1.5,y,6.2,1.16,.56,.34,cyan,3)
                E((x+s*.4,y,19.67),(u,y,16.73),.69,concrete)
                if j%2:continue
                E((x,y,14.3),(u,y,14.3),.44,silver)
                for k in range(8):
                    r=x+s*k*2.875
                    h=19.6-.37*k
                    E((r,y,h if k%2 else 14.3),(r+s*2.875,y,14.3 if k%2 else h-.37),.236,grey)
                for k in (3,10,16):
                    r=x+s*k
                    B(r,y,13.86,4.4,.82,.44,gun)
                    B(r,y,13.59,3.17,.394,.129,(2.79,3.23,2.81),3)
            for j in range(8):
                a=x+s*(j*.125+1.6)
                B(a,0,19.24,.084,72,.19,silver)
            E((x+s*3,0,19.11),(u,0,16.51),72,concrete,27,h=.42)
            E((x,0,19.5),(x+s*3,0,19.11),72,glass,h=.22)
            for k in [8,14,19]:
                B(x+s*k,0,14.49,.44,73,.48,gun)
            if not x:
                for k in range(-6,7):
                    y=k*5
                    B(u-1.3*s,y,1.6,1.37,3.9,3.2,rng.choice((iron,gun,teal)))
                    B(u-2*s,y,1.3,.22,3,1.78,coal)
                    for q in range(-3,4):B(u-2.18*s,y+.31*q,1.34,.26,.184,1.59,grey)
                    B(u-2*s,y,2.81,.51,1.9,.19,amber if k%3==2 else cyan,3)
                    E((u-2*s,y,4),(u-2*s,y,8.2),.23,ochre)
                    B(u-2*s,y,3.97,.28,5,.27,ochre)
        for y in (-36.22,36.22):
            B(x,y,14.9,45,1.15,2.2,teal)
            B(x,y,13.49,44,1.8,.54,iron)
            B(x,y,13.17,41,1,.15,cyan,3)
            for j in range(8):B(x,y-.6,14+j*.23,42,.41,.093,grey)
        crew.sticker(b,7,x,-37.07,15,6,1.77,6)
    # Recessed work zones, floor fasteners and tool trolleys.
    for j in range(4):
        y=-21+j*14
        for x in (-8,8):
            for s in (-1,1):
                B(x+4*s,y,.012,.13,10.3,.015,paint)
                B(x,y+s*5,.012,8.2,.15,.018,paint)
                for h in range(6):
                    B(x+4.31*s,y-4+1.54*h,.026,.32,.18,.043,ochre)
        for x in (-16,16):
            for k in range(6):
                u=x+rng.uniform(-1,1)
                v=y+rng.uniform(-2,2)
                B(u,v,.49,.91,.86,.91,rng.choice((concrete,slate,gun)))
                B(u,v,.94,.94,.91,.15,iron)
                B(u,v,.69,.95,.92,.054,ochre)
    # Wall-mounted optical monitor looks over the tow lane.
    B(21.91,-3.02,4.74,1.53,.38,.43,gun)
    B(20.87,-3.02,4.74,.73,.91,.53,ivory)
    B(20.87,-3.45,4.71,.63,.1,.45,glass,11)
    B(21.06,-3.511,4.86,.058,.034,.04,stop,3)
    B(20.82,-3.56,4.69,.32,.2,.32,coal)
    B(20.82,-3.68,4.69,.27,.09,.27,blue,11)
    detail.annex(b)
    detail.workshop(b)
    return mesh(b)

def _transport():
    import crew
    b=Kit();B=_xyz(b);E=b.beam
    # Rising rescue capsule, pressure hull and outboard ducted rotors.
    detail.shell(b)
    B(0,0,1.39,2.31,4.48,1.27,concrete,25)
    B(0,.29,2.27,1.68,2.396,.142,paint,25)
    B(0,-2.348,1.621,2.289,.643,.918,slate,25)
    B(0,-2.737,1.884,1.989,.315,.392,glass,26)
    B(0,-2.888,1.881,.062,.069,.44,paint,25)
    B(0,-2.79,1.267,1.28,.209,.443,slate,25)
    B(0,0,.68,2.23,4.33,.41,gun)
    B(0,0,2.47,.994,2.41,.101,paint,25)
    for s in (-1,1):
        B(s*1.074,0,1.21,.103,3.11,.39,iron,25)
        for v in (-1.58,1.4):
            E((s*.83,v,.83),(s*1.42,v,.22),.18,gun)
            B(s*1.44,v,.13,.39,1.12,.23,coal)
        E((s*.62,-1.16,2.18),(s*2.87,-.57,2.01),.29,grey)
        E((s*.62,1.16,2.18),(s*2.87,-.16,2.01),.33,concrete)
        B(s*.96,-2.709,1.35,.44,.14,.17,cyan,3)
        B(s*.75,-2.39,1.044,1,.18,.12,ochre)
    crew.sticker(b,7,0,-2.904,1.25,1.24,.41,6)
    # Recessed mounting point on every carrier. The first bay carries an active status pod.
    B(0,-2.61,.86,.81,.72,.39,gun,25)
    B(0,-2.96,.86,.73,.11,.33,dark,25)
    B(-.21,-3.04,.86,.2,.12,.22,glass,11)
    for j in range(3):B(.015+.118*j,-3.021,.86,.083,.07,.106,dark)
    for j in range(4):
        B(-.86+j*.57,-2.863,2.17,.5,.036,.043,silver)
    # Profile lathe oriented along the flight path.
    for s in (-1,1):
        q=Kit()
        q.shape([(1.43,-.33),(1.62,-.28,iron),(1.68,-.17,concrete),(1.66,.21,paint),(1.59,.32,grey),(1.39,.34,concrete),(1.34,.28,iron),(1.34,-.33,gun),(1.43,-.33,grey)],n=44)
        q.ring(.31,0,.136,.486,gun,n=20)
        q.ring(.21,0,.41,.62,gun,n=20)
        q.ring(1.59,.321,.038,.04,maroon,n=44)
        for a in circles(6):
            q.box(a,.92,-.25,1.38,.069,.103,coal)
            q.box(a,1.63,0,.135,.39,.44,iron)
            q.box(a,1.52,.36,.09,.24,.06,ochre)
        detail.impeller(q,s)
        arr=q.arrays()
        arr[:,[0,1,2]]=arr[:,[0,2,1]]*(1,-1,1)+(s*3.11,-.27,1.92)
        arr[:,[3,4,5]]=arr[:,[3,5,4]]*(1,-1,1)
        arr[arr[:,9]==0,9]=5
        b.v.extend(arr)
    detail.capsule(b)
    return mesh(b)

def _tow():
    return gl.Mesh(detail.tractor())

def _optics(radius,recess=False):
    b=Kit()
    b.shape([(radius,0),(radius,.072,gun),(.93*radius,.088,grey),(.88*radius,.089,coal),(.86*radius,.089,silver),(.80*radius,.089,gun),(.79*radius,.085,dark),(.66*radius,.095,blue,11),(.59*radius,.097,teal,11),(.38*radius,.10,glass,11),(.024*radius,.109,dark,11)],n=32)
    for j,a in enumerate(circles(30)):
        b.box(a,radius,.057,.011,.007,.051,iron)
    if recess:
        for a in (.66,.82,1.21):
            b.box(a,radius*.17,.109,.0019,.0039,.001,(.123,.28,.41),3)
    else:b.box(.8,radius*.39,.111,.021,.013,.005,(.56,.82,.91),3)
    a=b.arrays()
    a[:,[0,1,2]]=a[:,[0,2,1]]*(1,-1,1)
    a[:,[3,4,5]]=a[:,[3,5,4]]*(1,-1,1)
    a[a[:,9]==0,9]=5
    if recess:
        coated=a[:,9]==11
        a[coated,9]=28
        a[coated,6:9]=(.005,.009,.011)
        a[(a[:,9]==5),9]=25
    return gl.Mesh(a)

def _wheel(b,x,y,z,r,w):
    """Layered tyre and hub, axle along the local Y axis."""
    q=Kit();darkrubber=(.016,.019,.018)
    q.shape([(0.,-w),(r*.58,-w,gun),(r*.76,-w,darkrubber),(r*.94,-.82*w,coal),
             (r,-.57*w,darkrubber),(r,w*.57,darkrubber),(r*.94,w*.82,coal),
             (r*.76,w,darkrubber),(r*.58,w,iron),(r*.46,.91*w,gun),
             (.26*r,.9*w,slate),(.23*r,w,silver),(0.,w,gun)],n=28 if w>.16 else 16)
    # Outward bearing face on both sides of the chassis.
    v=q.arrays()
    sign=1 if y>0 else -1
    v[:,[0,1,2]]=v[:,[0,2,1]]*(1,sign,-sign)+(x,y,z)
    v[:,[3,4,5]]=v[:,[3,5,4]]*(1,sign,-sign)
    b.v.extend(v)
    if w>.16:
        B=_xyz(b)
        for i in range(8):
            a=i*pi/4
            c,h=cos(a),sin(a)
            B(x+.36*r*c,y+sign*w,z+.36*r*h,.086*r,.045,.086*r,silver,25)
            B(x+.507*r*c,y+sign*(w+.007),z+.507*r*h,.113*r,.021,.113*r,dark,25)
        # Inner edge of tyre and rubber flap behind the axle.
        B(x-r-.069,y,z-.043,.052,w*1.91,r*1.17,dark,25)

def _apron_transport(full):
    import flight,crew
    b=Kit();E=b.beam;B=_xyz(b)
    plane=flight.airframe(full).copy()
    plane[(plane[:,9]==3)&(plane[:,0]<-7.),6:10]=[.032,.044,.059,5]
    b.v.extend(plane)
    # Livery patches, hydraulic fairings and bearing housings.
    for s in (-1,1):
        for x,y,r in [(-1.3,1.76,.416),(4.39,.147,.312)]:
            z=-2.21+r
            _wheel(b,x,s*y,z,r,.126)
            E((x-.32,s*y*.85,-.42),(x,s*y,z),.132,iron)
            E((x-.93,s*y*.72,-.61),(x-.12,s*y,z+.37),.069,silver)
            E((x,s*y,z+.13),(x,s*y,z+.39),.088,white)
            B(x-.08,s*y,z+.49,.22,.191,.14,grey)
            B(x-.27,s*y,z+.79,.28,.18,.56,silver)
            if full:
                for j in range(5):
                    B(x-.32+j*.021,s*y,z+.76+j*.072,.34,.21,.029,gun)
        for k in range(8):
            B(-3.+.29*k,s*2.27,.42,.22,.93,.081,slate if k%2 else iron)
        if full:
            for i in range(5):
                E((-6.28+.067*i,1.87*s,2.09),(-6.28+.067*i,1.82*s,1.96),.027,gun)
            E((2.13,1.071*s,.43),(3.8,s*.876,.374),.028,gun)
            E((1.96,s*1.083,.433),(2.05,s*1.066,.071),.028,gun)
            E((-1.23,s*1.894,-.55),(-4.81,s*1.795,-.51),.053,silver)
    crew.sticker(b,7,1.96,-1.154,.19,1.04,.39,6,gain=.85)
    B(-3.71,0,-.694,2.3,2.41,.62,gun)
    return mesh(b)

def _hover():
    b=Kit()
    for s in (-1,1):
        for j in range(9):
            a=j*tau/9
            c=(.95,3.36,6.6) if j%3==0 else (.235,.54,1.22)
            h=1.52+.62*abs(sin(4.87*j))
            b.beam((-3.85+.212*cos(a),s*.77+.212*sin(a),-1.05),
                   (-3.85+.08*cos(a),s*.77+.08*sin(a),-1.07-h),.073,c,3)
    return mesh(b)

def _response_vehicle():
    """Airport fire service tender, including hose housings and rooftop ladder."""
    import crew
    b=Kit();B=_xyz(b);E=b.beam
    paint=(.545,.046,.014)
    B(0,0,.87,9.5,2.51,.71,slate);B(-1.31,0,1.91,6.85,2.84,1.94,paint)
    B(3.51,0,1.88,2.65,2.88,2.1,paint);B(3.65,0,2.42,2.49,2.92,.77,glass,26)
    detail.windscreen(b,4.928,2.037,4.91,2.803,2.864)
    B(4.87,0,1.47,.16,2.49,.58,gun);B(4.94,0,.84,.34,2.78,.29,silver)
    B(3.51,0,2.89,2.64,2.99,.14,concrete)
    B(-1.24,0,2.92,6.81,2.71,.16,iron)
    B(4.91,0,2.46,.06,.071,.84,silver)
    for s in (-1,1):
        B(-1.32,s*1.44,1.83,6.74,.16,.21,ivory)
        B(3.54,s*1.46,2.3,.11,.06,.91,ivory)
        B(3.13,s*1.46,1.66,1.36,.06,.82,maroon)
        detail.projectors(b,5.003,s*1.06,1.25,.487,.239)
        B(4.971,s*1.296,1.676,.071,.104,.754,ivory,25)
        B(5.089,s*.945,.858,.086,.413,.096,coal,25)
        B(4.853,s*1.418,2.409,.125,.117,.83,iron,25)
        E((4.46,s*1.438,2.553),(4.804,s*1.823,2.643),.059,silver,25)
        B(4.801,s*1.816,2.461,.168,.236,.453,coal,25)
        for k in range(7):
            B(4.968,s*.526,1.24+k*.088,.038,1.017,.031,slate,25)
        for k in range(3):
            B(4.652,s*(.623+.177*k),3.124,.044,.043,.242,gun,25)
        B(4.34,s*.83,3.12,.61,.51,.23,(.25,.55,2.6),3)
        B(-1.31,s*.65,3.11,6.61,.12,.17,concrete)
        for x in (-3.62,-1.9,1.,3.72):
            _wheel(b,x,1.33*s,.623,.622,.21)
            B(x,1.44*s,1.33,.97,.312,.089,dark,25)
            for fl in (-1,1):
                E((x+fl*.457,1.55*s,1.33),(x+fl*.738,1.55*s,.898),.118,dark,25,.083)
        for x in (-3.89,-2.65,-1.41,-.16,1.1):
            B(x,s*1.466,2.31,1.07,.13,.78,slate)
            for j in range(6):B(x,s*1.54,2.04+j*.107,1.05,.073,.063,grey)
        for j in range(15):B(-4.36+j*.435,s*.33,3.11,.07,.66,.071,silver)
    crew.sticker(b,7,3.1,-1.517,1.73,1.19,.47,6)
    return mesh(b)

def _hardstand():
    b=Kit();B=_xyz(b);E=b.beam
    rng=random.Random(901)
    # Tie-down points, safety stripes, worn rubber on the concrete and inset lights.
    for s in (-1,1):
        B(0,-63+s*5.6,.027,151,.12,.02,paint,25)
        for i in range(19):
            x=-72+i*8.
            B(x,-63+s*5.75,.067,.31,.31,.09,cyan,3)
            if s>0:B(x,-63,.029,3.36,.14,.021,yellow)
        for j in range(9):
            x=-74+j*17.
            B(x,-63+s*14,.027,.099,14,.022,paint)
            for k in range(3):
                B(x+.13,-63+s*(9+4*k),.046,.34,.37,.05,gun)
                B(x+.13,-63+s*(9+4*k),.076,.26,.134,.05,grey)
            for i in (-1,1):
                u=x+8.5+i*1.81
                B(u,-63+s*14,.026,.33,5.64,.018,(.069,.075,.071))
                B(u,-63+s*13.61,.037,.16,4.93,.017,slate)
        for j in range(9):
            x=-68+17*j
            if abs(x)<21:continue
            for i in range(4):
                y=-63+s*(22+.87*i)
                B(x,y,.14,6.25,.7,.24,teal if i%2 else slate)
                B(x,y,.29,4.05,.31,.03,gun)
        for j in range(8):
            x=-73+20*j
            y=-63+s*23
            B(x,y,.6,.66,.67,1.16,ochre);B(x,y,4.72,.19,.19,8.52,grey)
            B(x,y,9.,3.74,.81,.19,gun)
            for k in (-1,0,1):B(x+1.13*k,y,8.86,.91,.65,.14,cyan,3)
    # Corrugated outer bulkheads and recessed sliding shutters, roof seam flashings.
    for x in (-53,0,53):
        for s in (-1,1):
            for j in range(18):
                X=x+s*(1.1+j*1.29)
                h=19.66-.129*abs(X-x)
                B(X,-36.77,15.6+.5*(h-15.6),1.25,.74,h-15.6,rng.choice((grey,iron,concrete)))
                B(X,0,h+.12,.092,72,.22,iron)
            for j in range(5):
                y=-31+j*15
                if (s+j+x//53)%4==0:
                    B(x+9*s,y,18.87,6.3,7.4,.544,glass,26)
                    for n in range(4):B(x+9*s,y-2.69+1.78*n,19.19,6.5,.137,.144,silver)
                    B(x+9*s,y,19.19,.15,7.51,.152,silver)
                elif (j-x//53)%4<=1:
                    B(x+9*s,y,18.89,6,7,.69,slate,27)
                    for n in range(9):B(x+9*s,y-2.68+.675*n,19.31,5.4,.41,.26,iron,25)
                if (j+x//53+s)%3:
                    B(x+20*s,y,18,2.42,3,1.55,concrete,27)
                    B(x+20*s,y,18.823,2.53,3.1,.154,gun,25)
                B(x+17*s,y,17.818,.097,15.13,.186,silver,25)
            B(x+s*20.71,-36.2,7.,3.3,.72,13.72,grey)
            for j in range(6):
                B(x+s*(19.61+.43*j),-36.62,7,.163,.24,13.67,iron)
            B(x+s*20.83,-36.81,.74,3.14,.29,1.16,ochre)
            for k in range(4):
                u=x+s*(19.65+.72*k)
                E((u,-37.,.2),(u+.33,-37.,1.27),.25,coal)
        B(x,-37.33,15.98,44,.56,.41,grey)
        B(x,-37.44,13.31,44,.42,.21,coal)
        for j in range(-10,11):
            B(x+2*j,-37.27,14.68,.067,.3,2.27,iron)
    for s in (-1,1):
        for j in range(13):
            x=s*25.65
            y=j*5.42-33
            B(x,y,7.8,2.73,5.38,15.6,concrete)
            B(x,y,12.92,2.86,4.48,2.3,glass,7)
            B(x,y,15.79,2.94,5.35,.49,gun)
    # Modular freight pallets and hand carts.
    for x,y in [(-69,-39),(-54,-40),(-42,-37),(-18,-40),(14,-41),(36,-38),(49,-38),(64,-41),(-47,-87),(62,-87)]:
        for k in range(7):
            u=x+(k%4)*1.33;v=y+2.27*(k//4)
            h=rng.uniform(.77,1.95)
            B(u,v,.17,1.26,1.96,.23,gun)
            B(u,v,.26+h*.5,1.19,1.86,h,rng.choice((teal,slate,grey,concrete)))
            for s in (-1,1):
                B(u+s*.44,v,.27+h*.5,.073,1.9,h+.08,iron if k%3 else ochre)
                B(u,v,.29+h*.5+s*h*.31,1.26,1.96,.064,gun)
    return mesh(b)



def _dash(t,kind,rig=None):
    """Sample the crew rig at a running cadence, with a planted stance foot.
    Torso, visor, elbow drive, knee flexion and heel lift use distinct joints.
    """
    import crew
    raw,limits=crew._suit((1,0,2,1,0,1)[kind])
    phase=(t*1.636+.173*kind)%1.
    stride=1.94
    dip=sin(2*tau*(phase-.04))
    height=.786-.05*dip
    lean=.255+.055*sin(tau*phase)+.06*(kind%3)
    twist=.16*sin(tau*phase+.7)
    def rotation(r,y=0.):
        c,s=cos(r),sin(r);a,b=cos(y),sin(y)
        return ((a,-b*c,b*s),(b,a*c,-a*s),(0,s,c))
    poses=[((0,0,height),rotation(-lean,twist))]
    glance=(.25*sin(t*1.2+kind)+.92*max(0.,cos(1.85*t+kind))**6)*(-1 if kind%2 else 1)
    poses.append(((0,.72*sin(lean),height+.72*cos(lean)),rotation(-.035+.086*dip,glance)))
    def segment(p,q,h):
        dx,dy,dz=(q[j]-p[j] for j in range(3))
        m=max(1.e-5,hypot(dy,dz));l=hypot(dx,m)
        poses.append((p,((m/l,0,dx/h),(-dx*dy/(m*l),-dz/m,dy/h),(-dx*dz/(m*l),dy/m,dz/h))))
    for s in (-1,1):
        p=(phase+(.5 if s<0 else 0.))%1.
        swing=sin(tau*(p-.16))
        arm=swing*.93-.24
        sh=(s*.213,sin(lean)*.462+.218*s*twist,height+.462*cos(lean))
        elbow=(s*.283,sh[1]+.281*sin(arm),sh[2]-.281*cos(arm))
        hand=(s*.215,elbow[1]+.304*cos(arm*.87),elbow[2]+.304*sin(arm*.87))
        segment(sh,elbow,.296);segment(elbow,hand,.318)
        u=max(0.,(p-.35)/.65)
        f=sin(pi*u)
        y=(.175-p)*stride if p<.35 else -.175*stride*cos(pi*u)-.264*sin(tau*u)
        z=.078+.275*f*f+.108*max(0.,sin(tau*u))
        ankle=(s*.118,y,z)
        hip=(s*.099,0,height)
        length=hypot(y,z-height)
        h=(max(0.,.405**2-.25*length*length)**.5)/max(length,.01)
        knee=(s*.136,.5*y+(height-z)*h,.5*(height+z)+y*h)
        segment(hip,knee,.407);segment(knee,ankle,.379)
        poses.append((ankle,rotation(-.84*f*(1-u)+.11*sin(tau*u))))
    scale=.96+.016*(kind%6)
    if rig is not None:
        origins,rotations=zip(*poses)
        rig.pose(rotations,np.asarray(origins,'f')*scale,scale)
        return rig
    out=raw.copy()
    for (a,b),(p,m) in zip(limits,poses):
        R=np.array(m,dtype='f').T
        out[a:b,:3]=(raw[a:b,:3]@R+np.asarray(p,'f'))*scale
        out[a:b,3:6]=raw[a:b,3:6]@R
    return out

def _height_exterior(t):
    # The observation craft rises from its chocks, then accelerates along the harbour.
    d=max(0.,t-1477.98)
    h=min(15.,.36*d+1.24*d*d)
    fly=max(0.,d-3.15)
    return (-31+.13*d*d+5.6*fly*fly,-51+.31*fly*fly,2.235+h+4.13*fly)

def _sparkshower():
    b=Kit();rng=random.Random(930)
    colors=[(8.,3.3,.38),(6.,1.43,.26),(11.,6.,2.6)]
    for i in range(69):
        p=(rng.gauss(0,.47),rng.gauss(0,.4),rng.gauss(0,.69))
        q=(p[0]*1.31,p[1]*1.31,p[2]*1.23-.14)
        b.beam(p,q,rng.uniform(.009,.021),rng.choice(colors),3)
    return mesh(b)

def _outside(a,draw,item,t,z,eye,d):
    item(a.pad_detail,0,0,.0)
    if d<212.:item(a.equipment,0,0,0.)
    if d>730.:return
    for j in range(-8 if d<440 else -1,17 if d<440 else 9):
        x=-65+j*17.
        if j not in range(8) and (j%6==2 or abs(x-eye[0])>338):continue
        if j not in (2,4):
            item(a.aircraft,x,-49.+.47*cos(j*1.2),2.234,-pi/2+.09*sin(j*2.1))
        if j%6!=3:item(a.aircraft,x+2.2,-78.+1.17*cos(j*.8),2.234,pi/2+.092*cos(j*1.7))
    X,Y,H=_height_exterior(t)
    if t<1501:
        item(a.lead,X,Y,H)
        if 1478.18<t<1487.1:item(a.hover,X,Y,H+.064*sin(72.*t))
    if t>=1501:item(a.aircraft,-31,-51.,2.23)
    # Additional response vehicles and equipment, including mobile steps.
    item(a.response,-7.,-54.42,.0)
    item(a.medical,11.61,-41.85,.001,.247)
    item(a.medical,3.01,-41.17,.001,-1.169)
    item(a.medical,-28.92,-84.18,.001,2.84)
    item(a.response,46.74,-54.93,.0,pi)
    item(a.tow,17.,-58.86,.002,-.19)
    item(a.response,-19.21,-71.53,.0,0.07)
    item(a.tow,-51.,-63.,.002)
    item(a.tow,-.13,-61.,.002)
    for x in (-55,-12,19,36):
        item(a.cart,x,-57.8,.037)
    if 1484.6<t<1492.:
        for i in range(13):
            u=t-1485.-i*.135
            item(a.scout,-98.+49.*u+9.*i,39.+15.*i,46.+21.*sin(i*8.19)+3.*u,.413+.17*cos(i))
    if d>240:return
    for i in range(6):
        # Departing survey drones cross the field at staggered heights.
        u=(t-1291.87)-.33*i
        if -.92<u<13.8:item(a.scout,42*i-133.,-72+u*13,27+12*i+2.5*u,.87)
        u=(t-1299.85)-1.58*i
        if -1.92<u<3.58:item(a.scout,11-62*u,-58+7*i,11+2.3*i,pi)
    if d>154.:return
    # The hero runner passes the near side of the stationary inspection craft.
    alarm=1291.52 if t<1400 else 1472.04 if t<1550 else 1616.4
    dt=t-alarm
    if dt< -5 or dt>31:return
    def worker(i,x,y,heading,job=2,clock=t):
        if hypot(eye[0]-x,eye[1]+463-y)>98:return
        a.actor(draw,i,t,(x,y-463,z+.033),heading,job,clock,1 if job!=4 else 0)
    # Both lanes retain a clear route between hangar carts and the aircraft noses.
    if t<1400:groundmotion.evacuation(a,draw,t,z,eye,dt)
    for i in range(28 if t>=1400 else 0):
        row=i//7
        base=-25+7.92*(i%7)+row*2.13
        v=max(0.,dt-.094*(i%7)-.23*row)
        heading=1 if row<2 else -1
        x=base+heading*(3.174*v+.47*sin(v*1.51+i))
        y=(-59.44,-62.6,-65.1,-67.16)[row]+.29*sin(v*1.2+i*.61)
        if abs(x)>70:continue
        if row in (0,1):
            # Walkers split on either side of carts crossing the tow lane.
            dy=sum(exp(-.106*(x-start)**2) for start in (-51.,0.,17.))
            y+=(3.18 if not row else -2.11)*dy

        if t>1400 and abs(x+31)<6.8 and y>-62.4:continue
        if v<=0:worker(i,x,y,.19*i,2,1676.91+min(1.,max(0.,dt+1.42))*.53)
        else:worker(i,x,y,-heading*pi/2,4,t)
    if t>1400:
        if 1471.1<t<1478.1:
            delay=max(0.,t-1473.26)
            for j in range(5):
                lag=(.85,.22,1.04,.63,.04)[j];progress=max(0.,delay-lag)
                worker(j,-31.79+1.19*j+progress*3.08,-54.61-.63*(j%3)-.46*progress,-1.72,4 if progress else 2,t)
        span=max(0.,min(8.5,t-1472.))
        worker(1,-36.6+3.174*span,-58.34,-pi/2,4 if span else 2,t)
    else:
        for j in range(8):
            u=t-1294.54-.147*j
            if 0<=u<1.65:
                item(a.sparks,-.27+u*(2.21*cos(j*9.27)),-62.84-u*(1.22+cos(j)),1.17+u*(4.71+sin(j*.99))-5.63*u*u,.27*j)



class Apron:
    def __init__(self):
        import flight
        self.building=_hangar()
        self.pad_detail=_hardstand()
        self.response=_response_vehicle()
        self.medical=gl.Mesh(detail.rescue(_wheel))
        b=Kit();detail.equipment(b);self.equipment=mesh(b)
        self.lead=_apron_transport(True)
        self.aircraft=_apron_transport(False)
        self.scout=gl.Mesh(flight.skimmer())
        self.hover=_hover()
        self.sparks=_sparkshower()
        self.front=_optics(.109,True);self.monitor=_optics(.164)
        self.portal=_optics(.073,True)
        self.craft=_transport()
        self.tow=_tow()
        self.actors={}
        b=Kit();B=_xyz(b)
        detail.service_lamp(b,True)
        self.panel=mesh(b)
        b=Kit()
        detail.service_pod(b)
        self.rim=mesh(b)
        self.auxiliary=_optics(.056,True)
        self.flank=_optics(.023,True)
        b=Kit();B=_xyz(b)
        B(0,0,.23,1.27,1.89,.16,gun)
        B(0,0,.61,1.22,1.72,.69,teal)
        B(0,0,.97,1.26,1.81,.1,grey)
        for s in [-1,1]:
            for y in (-.72,.72):B(s*.51,y,.12,.18,.27,.23,coal)
            B(s*.52,.98,.64,.09,.09,.96,ochre)
        B(0,.98,1.09,1.05,.12,.12,ochre)
        self.cart=mesh(b)
        self.last={}
    def actor(self,draw,idx,t,p,yaw,job,clock,pool=0):
        import crew
        key=(idx%(6 if job==4 else 3),job,pool)
        if self.last.get(key)!=clock:
            kind=(1,0,2,1,0,1)[idx%6] if job==4 else (2,1,0)[idx%3]
            if key not in self.actors:
                from rig import Actor
                src,bounds=crew._suit(kind)
                a=src.copy()
                a[a[:,9]==4.5,9]=6
                a[a[:,9]==1.,9]=11
                self.actors[key]=Actor([a[lo:hi] for lo,hi in bounds])
                self.actors[key].radius=4.5
            model=self.actors[key]
            if job==4:_dash(clock,idx%6,rig=model)
            else:crew._sample(clock,idx%3,0,0,0,1.+.025*(idx%3-1),kind,job,rig=model)
            self.last[key]=clock
        draw(self.actors[key],p,yaw)
    def draw(self,draw,t,z,eye):
        z+=11.35
        d=hypot(hypot(eye[0],eye[1]+463),eye[2]-z)
        if d>2600:return
        draw(self.building,(0,-463,z),0.)
        if d>790:return
        def item(m,x,y,h=.035,a=0.):draw(m,(x,y-463,z+h),a)
        _outside(self,draw,item,t,z,eye,d)
        flying=max(0.,min(1,(t-1150.)/3.))
        floating=(1.41+.14*cos(3*t))*flying*min(1.,max(0.,(1167.-t)/4.))
        for j,y in enumerate([-21,-7,7,21]):
            for s in (-1,1):
                h=.036+(floating if s==1 and j==2 else 0.)
                item(self.craft,s*8,y,h,0.)
                if j==1 and s<0 and (1146.77<t<1151.1 or 1469.38<t<1471.7 or (t>1154. and sin(.61*t+j)>.46)):
                    item(self.panel,s*8,y,h)
        item(self.rim,-8,-7,.036)
        item(self.front,-7.979,-10.124,.871)
        item(self.auxiliary,-7.793,-10.108,.926)
        item(self.flank,-8.246,-10.091,.838)
        item(self.monitor,20.82,-3.715,4.69)
        item(self.portal,24.57,-38.983,8.702)
        item(self.tow,-2,-2)
        item(self.tow,2,15)
        item(self.tow,12,-38)
        item(self.tow,-11,24)
        item(self.tow,1,-41+8*sin(t*.43),.038,pi)
        # A passing inspection shuttle clears the roof.
        if 1804<t<1816:
            item(self.craft,33*(t-1809.96),-35,27+5*sin(t*.97),pi/2)
        if d>164.:return
        action=max([r for r in (1291.98,1472.65,1616.56) if r<=t] or [0])
        dt=t-action
        if dt>22:dt=0.
        u=max(0.,min(1.,(t-1617.6)/10))
        travel=17.5*u
        item(self.cart,-1.8,-11-travel)
        if d>112.:return
        crewpos=[(-7.04,-10.66,.5),(-6.62,-9.69,2.17),(-4.57,-9.62,.23),(-2.7,-5.,-.77),(-1.36,-4.9,.9),
                  (3.4,-4.1,-1.),(4.81,-4.7,.42),(6.19,-3.47,2.33),(-8.65,-11.29,-1.2),(-3.42,-10.79,1.77),
                  (4,-15,2.7),(-5.,-16.,-2.86),(-8.83,-2.,-.51),(7.,-11.,.5),(-6.,3.,.4),(2.3,2.,-2.7),
                  (2.,-21.,.49),(-4.,-24.,2.1),(-2.5,7.6,-1.46),(1.,11.,1.64)]
        for i,(x,y,a) in enumerate(crewpos):
            clock=t;job=2
            if 1289<t<1291.98:clock=1676.85+(t-1289.)*.32
            if dt and dt>.125*(i%6):
                use=min(1.,max(0.,(dt-.125*(i%6))*.16))
                if dt>13:use=min(use,(22.-dt)/9.)
                dy=-(10.3+1.4*(i%4))*use
                dx=((i%5)-2)*2.1*use
                x+=dx;y+=dy
                a=np.arctan2(-dx,dy)+(pi if dt>13. else 0)
                if 0<use<1:job=4;clock=t
                elif use>=1.:clock=1678.6+.14*sin(t)
            if abs(eye[0]-x)+abs(eye[1]+463-y)>54 and i%2:continue
            self.actor(draw,i,t,(x,-463+y,z+.028),a,job,clock)
        self.actor(draw,9,t,(-1.8,-472.62-travel,z+.028),pi,0,t)
        if 1617.6<t<1627.6:
            self.actor(draw,10,t,(-.53,-472.81-travel,z+.028),pi,3,t*1.75)

def framing(t,ground,k,elapsed):
    """Ground-level lens cuts, relative to the shared launch-apron clock."""
    u=elapsed
    def lens(p,q,f=640):
        def base(r):return r[0],r[1]-463.,r[2]+ground+11.35
        return look(base(p),base(q),f)
    if k==0:return lens((-1.71-.115*u,-10.299-.303*u,4.867-.197*u),(-7.25,-8.882-.118*u,1.507),635)
    if k==166:return lens((-8.122+.044*u,-10.911,.922),(-7.969,-10.107,.881),798)
    if k==1:return lens((-7.951-.012*u,-11.003+.016*u,.922),(-7.99,-10.12,.887),867)
    if k==2:return lens((8.12,-28.31+.792*u,3.374+.133*u),(7.084,8.,5.214),591)
    if k==3:return lens((-.89+u*.32,-8.55,1.47),(-2.13,-4.49,1.25),865)
    if k==4:return lens((9.64+u,-64.51+.36*u,1.524),(.1,-37.36,9.381),479)
    if k==5:return lens((-83+11*u,-146.,117.),(4,-54.,4.),707)
    if k==6:return lens((-.57,-10.12+u,1.5),(4.24,-4.21,1.11),711)
    if k==7:return lens((1.,-26+2*u,1.85),(3.,-5.,11.2+3.2*u),425)
    if k==61:return lens((3.63-.43*u,-67.39,1.25),(3.21,-61.1,1.286),1122)
    if k==62:return lens((30.92-3*u,-65.41,1.16),(-7,-52.91,6.77),619)
    if k==63:return lens((8.67,-72.18+.68*u,1.73),(6.427-1.87*u,-57.12,1.484),1112)
    if k==64:return lens((7.84-5.08*u,-70.75,1.41),(.21,-61.,1.14),913)
    if k==65:return lens((-2.08+1.51*u,-71.8,1.539),(.8,-61.,1.17),1157)
    if k==66:return lens((3.74-.61*u,-65.29,1.37),(1.806,-61.92,1.368+.04*u),1334)
    if k==67:return lens((-47.+3*u,-81.,33.),(-13,-61.,1.),609)
    if k==68:return lens((62.-3*u,-112.,47.),(2.,-41.,6.),644)
    if k==167:return lens((-74.+17.47*u,-63.25,16.84+.87*u),(-8.+20.*u,-63.,-.54),589)
    if k==168:
        x=-36.6+3.174*(t-1472.)
        return lens((x-1.77,-63.38,.96),(x,-58.25,1.28),723)
    if k==169:
        x=-36.6+3.174*(t-1472.)
        return lens((x+3.,-63.4,5.61),(x,-56.9,1.29),618)
    if k==172:
        x,y,h=_height_exterior(t)
        return lens((-39.52+2.23*u,-70.,1.09+u*.23),(x+.68,y,h+1.06),713)
    if k==176:
        return lens((-97.+16.4*u,-91.+4.18*u,48.-2.*u),(9.+12.44*u,-27.-3.48*u,2.61+.331*u),591)
    if k==244:return lens((-14.6+u*3.8,-71.,4.27),(20.96,-39.31,11.),617)
    if k==245:
        q=-(t-1617.6)*1.75
        return lens((-4.07,-12.82+q,1.27),(-1.8,-10.37+q,1.03),693)
    if k==340:return lens((-9,-63,1.1),(19*(u-1.4),-32,22.),419)
    if k==341:return lens((57,-94+2*u,12.),(18,26,37),618)
    if k==343:return lens((24.93-u*.086,-40.39,7.814+.074*u),(24.568,-38.922,8.771),773)
    return (camera,quay_camera)[k%2](t,ground)

def shader(source):
    return groundmotion.shader(detail.shader(source))

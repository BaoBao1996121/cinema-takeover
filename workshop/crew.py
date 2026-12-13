"""Industrial observation bridge and real-time articulated operations crew.
All geometry, including the avionics artwork, is generated locally. No accumulator
is used. Every body and panel samples the same film clock after a reverse seek.
"""
from math import sin, cos, sqrt, pi, tau, atan2, exp
from functools import lru_cache
from random import Random
import crew_control
from crew_control import framing
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from kit import Kit, gun, grey, coal, ivory, silver, yellow, rust, orange

ink=(.009,.013,.015)
steel=(.075,.095,.102)
enamel=(.44,.455,.417)
teal=(.24,.56,.63)
blue=(.048,.18,.21)
amber=(1.58,.507,.084)
frost=(2.24,2.04,1.75)
leaf=(.11,.55,.26)

# Subrectangles of the cargo livery atlas. Inset mip-safe image boundaries.
def rect(n):
    if n<6:return (2144+n%2*968,2820+n//2*350,950,334)
    if n==6:return (2144,3872,944,206)
    if n==7:return (3112,3872,438,206)
    return (3560,3872,502,206)

@lru_cache(None)
def font(px,face=0):
    return ImageFont.truetype(('consola.ttf','consolab.ttf','msyhbd.ttc','arialbd.ttf')[face],px)
def instruments(tex):
    crew_control.art(tex,font)
    rng=Random(712)
    ice=(178,216,218);fg=(224,230,223);faint=(62,90,94)
    warm=(247,163,77);cold=(103,172,183)
    for k in range(9):
        x,y,w,h=rect(k)
        patch=Image.new('RGB',(w,h),(10,19,24));d=ImageDraw.Draw(patch)
        def text(u,v,s,size=16,c=ice,f=0):
            d.text((u,v),s,font=font(size,f),fill=c,anchor='lm')
        def box(x1,y1,x2,y2,c=faint):
            d.rectangle((x1,y1,x2,y2),fill=c)
        if k<6:
            title=['LOAD DISTRIBUTION','TRACK ALIGNMENT','ORBITAL RELAY','THERMAL CYCLE','ASCENT TELEMETRY','BERTH STATUS'][k]
            text(14,22,'%02d'%(k+1),23,warm,1)
            text(60,22,title,23,fg,1)
            text(448,22,'UTC  /  06  :  47  :  31',15,ice,1)
            text(760,22,'SEV    /    LOCAL',16,warm,1)
            box(14,41,w-16,42)
            for j in range(7):
                v=76+35*j
                text(15,v,['V/S','ACC','PWR','TMP','FRQ','CMD','LINK'][j],14,cold)
                text(68,v,'%0.2f'%rng.uniform(11,86),17,fg,1)
                box(130,v-3,216,v+3)
                box(130,v-3,rng.randint(143,215),v+3,ice if j!=3 else warm)
                d.line((228,v,236,v),fill=ice)
            for i in range(14):d.line((249+i*34,62,249+i*34,291),fill=(23,43,47))
            for i in range(8):d.line((249,62+i*32,692,62+i*32),fill=(23,43,47))
            if k in (1,2,5):
                for rad in (39,62,77,103,108):
                    d.ellipse((469-rad,173-rad,469+rad,173+rad),outline=cold if rad%2 else faint,width=1+int(rad==77))
                for j in range(48):
                    phi=tau*j/48
                    x1,y1=cos(phi),sin(phi)
                    far=135 if j%8==0 else 111
                    d.line((469+x1*98,173+y1*98,469+x1*far,173+y1*far),fill=fg,width=3 if j%8==0 else 1)
                for j in range(6):
                    x1,y1=cos(j*pi/3),sin(j*pi/3)
                    d.line((469+x1*13,173+y1*13,469+x1*80,173+y1*80),fill=faint,width=3)
                    d.ellipse((460+x1*78,164+y1*78,478+x1*78,182+y1*78),fill=warm if j==k else ice)
                text(273,90,'AXIAL',15,ice,1);text(273,112,'Δ 0.018',15,fg)
                text(596,242,'TRACK',15,cold);text(596,264,'S / A',15,warm)
                d.line((269,253,654,103),fill=warm,width=2)
            else:
                for i in range(4):
                    phase=rng.random()*6.
                    d.line([(249+j,98+i*48+14*sin(j*.027+phase)+9*sin(j*.087)+rng.uniform(-5,5)) for j in range(444)],fill=warm if i==2 else ice if i==0 else cold,width=2)
                for j in range(3):
                    x1=303+129*j+k*13
                    d.line((x1,62,x1,287),fill=faint,width=1)
                    d.polygon([(x1,68),(x1-6,60),(x1+6,60)],warm)
            for i in range(11):
                y1=69+i*21
                text(717,y1,'%s%02d  %04d   %04d'%(chr(65+k),i+1,rng.randint(1,890),rng.randint(1234,7902)),14,cold if i%4 else fg)
                box(883,y1-4,928,y1+4,(52,75,72))
                box(883,y1-4,rng.randint(891,928),y1+4,warm if i==6 else ice)
            box(14,299,933,300)
            text(16,317,'SYS  MONITOR     |     G-09    +    LOCAL     |     CHANNEL  0%d      LATCH     MANUAL     TOWER     ONLINE'%k,15,ice,1)
        elif k==6:
            box(0,0,w,h,(29,38,40))
            text(34,74,'观  测  舱',82,fg,2)
            text(42,165,'OBSERVATION   DECK',33,ice,1)
            box(513,25,516,183,faint)
            text(569,73,'SEV-09',92,fg,3)
            text(578,162,'E  /  09      供电正常',27,warm,2)
        elif k==7:
            box(0,0,w,h,(202,203,184))
            text(27,67,'U E G',84,(29,35,37),3)
            text(23,153,'ASCENT  /  OPS',35,(33,40,43),1)
            for i in range(19):
                x1=318+i*5
                box(x1,26,x1+rng.randint(1,4),178,(20,23,25))
        else:
            box(0,0,w,h,(47,49,44))
            box(13,18,w-13,66,(229,170,67))
            text(42,39,'CAUTION   /   注意',32,(14,17,19),2)
            text(21,101,'高 压  ·  检 修 前 断 电',31,fg,2)
            text(21,162,'MAINTENANCE    ACCESS',29,fg,1)
        tex.paste(patch,(x,y))

def sticker(b,n,x,y,z,w,h,m=6.5,s=1.,gain=1.):
    a,v,u,t=rect(n)
    u0,v0,u1,v1=(a+1)/4096,(v+1)/4096,(a+u-1)/4096,(v+t-1)/4096
    a=x-s*w/2;d=x+s*w/2
    b.quad([(a,y,z+h/2),(d,y,z+h/2),(d,y,z-h/2),(a,y,z-h/2)],(gain,)*3,m,uv=((u0,v0),(u1,v0),(u1,v1),(u0,v1)))

def _cable(b,p,q,bow,d,c=ink,m=5):
    last=np.array(p)
    for u in np.arange(1,8)/7.:
        point=np.array(p)*(1.-u)+np.array(q)*u+np.array(bow)*(4.*u*(1.-u))
        b.beam(last,point,d,c,m)
        last=point



def deck():
    b=Kit()
    rng=Random(1705)
    def box(x,y,z,w,d,h,c,m=5):
        b.box(0,x,z,w,d,h,c,m,t=y)
    E=b.beam
    # Damped deck plates and two contrasting lines through the central aisle
    box(0,0,-.19,20,14,.30,ink)
    for j in range(14):
        y=j-6.5
        for i in range(20):
            x=i-9.5
            box(x,y,-.025,.982,.976,.05,rng.choice([gun,steel,steel,gun,coal]))
            if abs(x)<2. or abs(x)>8.:
                for a in (-.41,.41):
                    box(x+a,y,.003,.018,.72,.005,coal)
                for a in (-.35,.35):
                    box(x+a,y+.41,.003,.14,.044,.005,ink)
        for s in (-1,1):
            x=s*1.77
            box(x,y,.006,.065,.966,.01,(.48,.26,.061))
            box(x-s*.11,y,.007,.021,.94,.01,enamel)
            box(x+s*.12,y,.009,.089,.86,.009,ink)
            box(x+s*.12,y,.016,.026,.38,.009,(.181,.228,.225),3)
            if j%2==0:
                E((x-.28*s,y,.012),(x-.52*s,y+.18,.012),.042,enamel,5,.01)
                E((x-.52*s,y+.18,.012),(x-.76*s,y,.012),.042,enamel,5,.01)
    # Service passage behind the observers
    box(0,-7,2.69,20,.32,5.38,coal)
    box(0,-6.75,1.63,3.99,.32,3.26,ink)
    for s in (-1,1):
        box(.93*s,-6.53,1.52,1.83,.12,3.02,grey)
        box(.95*s,-6.45,1.93,1.31,.06,.74,ink)
        box(.95*s,-6.416,1.93,1.16,.022,.57,(.043,.146,.177),3)
        box(1.72*s,-6.438,1.54,.064,.09,2.9,yellow)
        box(.24*s,-6.37,1.31,.085,.11,.48,silver)
        for j in range(7):
            x=s*(2.57+j*1.06)
            box(x,-6.53,2.23,1.01,.63,4.46,steel)
            for z in (.64,1.61,2.58,3.55):
                box(x,-6.186,z,.91,.075,.94,grey)
                box(x,-6.139,z+.3,.64,.032,.071,ink)
                box(x+.26,-6.11,z+.3,.066,.018,.041,leaf,3)
                for a in range(5):box(x,-6.141,z-.32+.061*a,.57,.023,.035,coal)
    box(0,-6.475,3.34,2.26,.072,.069,teal,3)
    # Edge-lit pressure windows with projecting buttresses
    box(0,6.92,.36,20,.43,.72,ink)
    box(0,6.63,.71,20,.39,.09,silver)
    box(0,6.41,.63,20,.032,.044,blue,3)
    box(0,6.94,5.19,20,.68,.56,gun)
    for x in (-9.74,-6.83,-3.97,3.97,6.83,9.74):
        s=1 if x>0 else -1
        E((x,6.91,.59),(x-.35*s,6.91,5.17),.21,grey,5,.41)
        E((x+.005,6.65,.60),(x-.35*s,6.65,5.19),.07,silver,5,.09)
        for z in (.96,4.72):
            box(x-s*.073*(z-.5),6.74,z,.41,.53,.28,gun)
            box(x-s*.073*(z-.5),6.457,z,.24,.06,.051,teal,3)
    # Laminated pressure window sill, rail saddles and intermittent alert lights.
    for j in range(-5,6):
        x=j*1.8
        box(x,6.029,1.013,.127,.086,.091,gun)
        box(x,5.981,1.018,.068,.017,.026,ink)
        for s in (-1,1):
            box(x+s*.042,5.98,1.017,.011,.018,.012,silver)
        box(x,6.42,.736,1.76,.083,.14,coal)
        box(x,6.371,.732,1.67,.039,.041,ink)
        for k in range(12):
            box(x-.748+.136*k,6.34,.732,.109,.028,.018,(.054,.112,.133),3)
        for k in range(2):
            box(x-.741+.29*k,6.355,.684,.229,.025,.012,grey)
    for z in (.42,1.015):
        E((-9.65,6.03,z),(9.65,6.03,z),.054,silver)
    for x in np.arange(-9.,9.2,1.8):
        E((x,6.03,.02),(x,6.03,1.05),.064,steel)
        box(x,6.03,.08,.18,.26,.15,gun)
    # Equipment bay, vented power blocks, trunking, canopy and shoulder lights
    box(0,0,5.53,20,14,.15,coal)
    for s in (-1,1):
        box(9.97*s,0,2.7,.21,14,5.4,ink)
        for i in range(8):
            y=-5.99+1.64*i
            box(9.56*s,y,2.,.62,1.58,4.,steel)
            box(9.2*s,y,2.07,.16,1.33,3.68,coal)
            for j in range(9):
                z=.58+j*.37
                box(9.08*s,y,z,.22,1.22,.32,grey if j<3 else gun)
                box(8.955*s,y,z,.038,1.09,.194,ink)
                for a in range(3):
                    box(8.932*s,y+.43-a*.08,z,.021,.048,.053,rng.choice([leaf,blue,amber,ink]),3)
            box(8.96*s,y-.67,2.23,.085,.043,2.66,teal,3)
        for i in range(8):
            box(s*(.64+i*1.19),0,5.36,1.15,13.67,.16,gun if i%2 else steel)
        for j in range(6):
            y=-5.13+j*2.24
            box(4.7*s,y,5.18,9.36,.31,.34,coal)
            E((s*9.5,y,3.21),(s*7.5,y,5.18),.3,grey,5,.37)
            for k in range(4):
                x=(.96+2.04*k)*s
                box(x,y,4.945,1.68,.52,.17,ink)
                box(x,y,4.85,1.51,.25,.03,frost if k in (0,2) else (.192,.223,.201),3)
        for u in (1.8,2.01,7.1,7.4,7.7):
            box(u*s,0,5.01,.112,13.73,.14,grey)
        for y in (-2.16,2.07):
            for j in range(3):
                x=s*(3.+1.96*j)
                # Upright displays have a recessed rim, status matrix, raster trace and side lamps.
                box(x,y,.43,1.73,.81,.78,coal)
                box(x,y-.418,.44,1.42,.049,.6,gun)
                box(x,y-.456,.43,1.14,.036,.42,steel)
                box(x,y,.89,1.94,1.06,.17,grey)
                box(x,y-.55,.89,1.91,.09,.126,ink)
                box(x,y-.596,.93,1.73,.03,.01,steel,5)
                box(x,y+.21,1.26,1.84,.22,.69,ink)
                sticker(b,(j+(3 if y>0 else 0)+(1 if s>0 else 0))%6,x,y+.091,1.263,1.742,.611)
                box(x-.371,y+.088,1.589,.153,.067,.012,amber if j==0 else ink,3)
                for i in range(16):
                    box(x-.7+.091*i,y+.068,.942,.053,.051,.026,rng.choice([coal,gun,grey,steel]))
                    box(x-.696+.091*i,y-.031,1.009,.035,.025,.009,amber if i%7==1 else blue,3)
                for col in range(20):
                    for row in range(5):
                        box(x-.736+.071*col,y-.457+row*.062,.999,.06,.053,.024,rng.choice([steel,gun,grey]) if col not in (0,19) else ink,5)
                for a in (-1,1):
                    box(x+.906*a,y+.009,1.079,.073,.58,.17,gun)
                    box(x+.916*a,y-.411,.96,.041,.12,.075,yellow)
        # Upper station status boards leave the central view unobstructed.
        for x in (5.18,7.92):
            box(s*x,4.95,4.15,2.58,.31,1.26,coal)
            sticker(b,1 if x>6. or s==1 else 4,s*x,4.768,4.15,2.414,.85)
            for a in (-1,1):
                box(s*x+.9*a,4.95,5.,.116,.11,.8,grey)
    # Layered utility spine, locator, warning and bent pressure ribs.
    box(0,6.57,4.57,3.76,.41,.94,ink)
    box(0,6.348,4.57,3.69,.08,.861,grey)
    sticker(b,6,0,6.298,4.57,3.57,.793,6.5,gain=.91)
    for side in (-1,1):
        for x in (2.31,5.66,8.34):
            for j in range(3):
                u=(x+.12*j)*side
                box(u,-.03,4.952,.063,13.67,.069,grey if j!=1 else ink)
                for y in (-4.76,-.27,4.19):box(u,y,4.905,.123,.095,.15,steel)
        for j in range(6):
            y=-5.13+j*2.24
            for k in (0,1,2,3):
                x=(.96+2.04*k)*side
                for a in (-1,1):
                    box(x,y+.155*a,4.817,1.62,.034,.065,steel)
                    box(x+.76*a,y,4.826,.072,.36,.072,grey)
                for i in range(3):
                    box(x-.48+i*.48,y,4.832,.029,.298,.042,coal)
            # Bundled cables passing from the conduit down to the rack.
            for a in range(3):
                _cable(b,(side*(8.06+a*.095),y,4.92),(side*8.97,y+.93,3.15+.124*a),(-.036*side,.29,-.075-.056*a),.045,(.06,.064,.056) if a else (.32,.166,.052))
            for x in (4.01,6.56):
                box(x*side,y,4.91,.45,.59,.19,gun)
                for i in range(5):box(x*side,y-.21+i*.102,4.81,.351,.033,.032,ink)
        # Repeating panels along a recessed aisle.
        for i in range(6):
            y=-5.41+i*2.18
            box(1.75*side,y,.011,.22,.138,.013,ink)
            box(1.75*side,y,.022,.145,.041,.008,(.59,.64,.56),3)
            for a in range(5):
                box(1.5*side,y+.22+a*.04,.006,.13,.021,.009,ink)
        for x in (-9.67,-6.84,-3.93,3.93,6.84,9.67):
            s=1 if x>0 else -1
            E((x+.15*side,6.612,.61),(x+.15*side-.35*s,6.61,5.15),.038,silver,5,.14)
        for j in range(7):
            x=side*(2.57+j*1.06)
            for z in (.64,1.61,2.58,3.55):
                box(x-.28,-6.089,z+.11,.081,.073,.18,ink)
                box(x-.28,-6.036,z+.11,.035,.045,.16,silver)
            if j%3==2:sticker(b,8,x,-6.107,2.51,.44,.18,4.5,-1.)
    # Padded crew seats stowed beneath the idle workstations.
    for x,y in [(-6.95,-3.1),(3.02,-3.11),(6.95,-3.1),(-3.02,1.06),(4.93,1.13),(-6.93,1.12),(6.93,1.12)]:
        box(x,y,.041,.59,.66,.08,coal)
        box(x,y,.258,.23,.25,.42,steel)
        box(x,y,.445,.59,.56,.12,ink)
        box(x,y,.505,.54,.482,.065,coal)
        E((x,y-.245,.39),(x,y-.35,1.115),.421,ink,5,.084)
        for s in (-1,1):
            E((x+.224*s,y-.209,.402),(x+.224*s,y-.309,1.22),.057,grey)
            box(x+.255*s,y,.681,.073,.35,.063,ink)
            for j in range(3):box(x-.131+j*.131,y-.399,.918+s*.073,.08,.045,.037,steel)
        box(x,y-.345,1.183,.393,.144,.211,ink)
        box(x,y-.429,1.174,.187,.031,.028,enamel)
    # Loose binders, pull tabs, status tags and maintenance kits.
    for side in (-1,1):
        for y in (-2.16,2.07):
            for j in range(3):
                x=side*(3.+1.96*j)
                box(x,y-.38,.978,1.58,.32,.028,ink)
                box(x,y+.46,1.26,1.78,.18,.59,coal)
                for u in (-.745,.745):
                    box(x+u,y+.561,1.24,.072,.062,.57,grey)
                    for z in (.99,1.22,1.49):
                        box(x+u,y+.606,z,.15,.04,.043,gun)
                sticker(b,8,x,y+.566,1.26,.43,.177,4.5,-1.)
                for k in range(3):
                    _cable(b,(x-.35+k*.13,y+.527,1.106),(x-.42+k*.08,y+.402,.512),(.045,.119+.07*k,-.049),.019)
                for k in range(4):
                    box(x+.697,y-.18+k*.051,1.027,.133,.028,.081,steel if k%2 else silver)
            for i in range(4):
                b.box(.11,side*5.845,.979+.015*i,.206,.283,.013,ivory if i%2 else grey,5,t=y-.863*side)
    # Downstage oxygen trunks and framed guards for peripheral close-ups.
    for side in (-1,1):
        for j in range(4):
            y=-4.82+j*2.62
            box(side*8.45,y,.515,.61,.94,1.,steel)
            for i in range(7):
                box(side*8.135,y,.206+i*.097,.06,.84,.047,coal)
            for s in (-1,1):
                box(side*8.085,y+.382*s,.53,.056,.05,1.07,grey)
                box(side*8.082,y+.382*s,.85,.072,.084,.133,(.41,.245,.065))
            for z in (1.37,2.64):
                box(side*8.93,y,z,.26,.99,.168,gun)
                box(side*8.755,y,z,.16,.72,.084,(.72,.55,.28),3)
    crew_control.model(b,_cable,sticker)
    return b.arrays()


def _lathe(b,rings,n=10):
    """(z, radius-x, radius-y, color[, material]) rings, elliptical soft suit sections."""
    for p,q in zip(rings,rings[1:]):
        z,x,y=p[:3]; Z,X,Y,c,*mat=q
        for i in range(n):
            a=i*tau/n; t=(i+1)*tau/n
            def normal(u):
                slope=((x-X)*cos(u)**2+(y-Y)*sin(u)**2)/(Z-z)
                d=sqrt(1+slope*slope)
                return (cos(u)/d,sin(u)/d,slope/d)
            u,v=normal(a),normal(t)
            b.quad([(x*cos(a),y*sin(a),z),(x*cos(t),y*sin(t),z),
                    (X*cos(t),Y*sin(t),Z),(X*cos(a),Y*sin(a),Z)],c,*mat,normal=(u,v,v,u))


def _earcap(b,s,gold):
    # Axis along the side of the helmet, local Y vertical.
    rings=[(.127,.062),(.153,.063),(.164,.053),(.17,.043),(.171,.009)]
    colors=[ink,grey,gold,coal]
    for ((x,r),(u,R)),c in zip(zip(rings,rings[1:]),colors):
        for j in range(12):
            def p(t,X,r):return (X*s,r*cos(t),r*sin(t)-.013)
            a=j*tau/12;q=a+tau/12
            b.quad((p(a,x,r),p(q,x,r),p(q,u,R),p(a,u,R)),c,5)

@lru_cache(None)
def _suit(kind):
    cloth=[(.178,.215,.216),(.718,.699,.616),(.53,.198,.072)][kind]
    seam=[(.074,.087,.085),(.31,.321,.303),(.205,.103,.045)][kind]
    badge=[(.684,.19,.036),(.078,.198,.227),(.722,.576,.293)][kind]
    pale=(.542,.539,.471);seal=(.023,.026,.024);gold=(.373,.24,.105)
    components=[]
    def piece():
        b=Kit()
        components.append(b)
        return b,lambda x,y,z,w,d,h,c,m=5:b.box(0,x,z,w,d,h,c,m,t=y)
    b,B=piece()
    def clothpiece(b,rings,n=12):
        _lathe(b,[rings[0]]+[(z,x,y,c,5.5) for z,x,y,c in rings[1:]],n)
    # Torso, safety harness and neck ring
    clothpiece(b,[(-.092,.01,.01),(-.064,.169,.117,ink),(.056,.187,.13,seam),
            (.106,.19,.132,seal),(.131,.174,.126,coal),(.157,.174,.125,seam),
            (.202,.162,.116,cloth),(.264,.186,.133,cloth),(.314,.18,.129,seam),
            (.43,.225,.144,cloth),(.466,.227,.147,cloth),(.523,.17,.131,cloth),
            (.55,.129,.109,seam),(.56,.138,.131,ivory),(.577,.133,.131,gun),
            (.587,.142,.136,grey),(.6,.134,.127,seal),(.62,.115,.107,coal)],16)
    # Split backplate and redundant power cells with protective cages.
    B(0,-.144,.354,.302,.103,.345,ink)
    B(0,-.21,.359,.259,.044,.296,steel)
    B(0,-.236,.4,.224,.026,.143,enamel)
    sticker(b,7,0,-.2494,.406,.185,.083,4.5)
    B(0,-.229,.282,.214,.052,.064,seal)
    B(0,-.247,.197,.238,.017,.047,gun)
    for j in range(8):B(-.087+j*.024,-.258,.282,.013,.008,.044,steel)
    for j in range(3):B(.061+j*.018,-.264,.208,.013,.007,.011,teal if j==0 else amber if j==1 else coal,3)
    # Recessed grab handle, connectors and webbing keep this readable from behind.
    B(0,-.212,.51,.246,.026,.032,seal)
    B(0,-.233,.51,.223,.015,.006,silver)
    for j in range(6):B(-.052+j*.021,-.263,.196,.015,.007,.007,coal)
    for s in (-1,1):
        B(.124*s,-.215,.458,.022,.06,.11,coal)
        B(.124*s,-.243,.463,.019,.013,.033,silver)
        B(s*.081,-.207,.538,.021,.027,.055,gun)
        B(.138*s,-.211,.262,.031,.029,.102,seal)
        B(.138*s,-.23,.272,.021,.011,.076,badge)
        for k in range(3):
            B(.138*s,-.237,.259+.018*k,.018,.006,.005,ink)
        b.beam((s*.135,-.11,.498),(s*.082,-.209,.56),.025,gun,5,.018)
        _cable(b,(.155*s,-.163,.435),(.124*s,-.212,.317),(.029*s,-.052,.022),.009,coal)
    B(0,-.208,.562,.18,.027,.021,steel)
    B(0,-.208,.571,.106,.028,.011,badge)
    # Chest control, latch hardware, rescue tether and shoulder straps
    B(0,.14,.372,.211,.065,.166,steel)
    B(0,.174,.386,.195,.026,.102,ink)
    sticker(b,7,0,.188,.387,.15,.069,4.5,-1.)
    for j in range(4):B(-.064+.043*j,.181,.308,.031,.022,.024,(gold,leaf,grey,rust)[j])
    B(0,.147,.09,.106,.033,.083,silver)
    B(0,.166,.09,.061,.012,.039,ink)
    for s in (-1,1):
        B(s*.146,.118,.336,.043,.048,.302,seal)
        B(s*.146,.148,.317,.03,.024,.079,grey)
        B(s*.146,.163,.311,.021,.008,.047,ink)
        B(s*.145,.146,.461,.033,.019,.072,badge)
        B(s*.172,-.007,.077,.078,.142,.152,seam,5.5)
        B(s*.2,-.014,.123,.044,.148,.039,seal)
        B(s*.07,-.124,.067,.108,.056,.081,ink)
        B(s*.168,-.155,.328,.055,.078,.31,gun)
        for z in (.186,.276,.446):
            B(s*.171,-.157,z,.061,.086,.025,badge if z==.276 else pale)
        b.beam((s*.156,.118,.43),(s*.13,-.046,.542),.046,seal,5,.02)
        b.beam((s*.13,-.046,.542),(s*.139,-.155,.491),.047,gun,5,.019)
        _cable(b,(s*.168,-.192,.238),(s*.149,.115,.18),(s*.079,0,-.069),.023,seal)
        if s==1:_cable(b,(s*.166,-.193,.236),(s*.143,.108,.191),(s*.067,0,-.048),.013,gold)
        for j in range(4):B(s*.096,-.247,.393+(j-1.5)*.032,.016,.01,.014,gun)
    # Helmet shell. The faceplate is a curved continuous visor with elastomer gasket.
    b,B=piece()
    _lathe(b,[(-.148,.063,.064),(-.139,.118,.13,steel),(-.106,.128,.153,coal),(-.082,.141,.158,cloth),
              (-.032,.144,.162,cloth),(.043,.143,.156,cloth),(.074,.132,.145,enamel),(.11,.105,.112,enamel),
              (.134,.071,.083,enamel),(.145,.046,.05,enamel),(.152,.0001,.0001,enamel)],18)
    for i in range(14):
        a=(i-7)*.182;q=a+.182
        def vec(angle,sl):
            # Smooth eyelid contour and compound spherical surface
            v=sl*(1.-.19*(abs(angle)/1.3)**2)
            ca,sa,cv,sv=cos(angle),sin(angle),cos(v),sin(v)
            return ((.162*sa*cv,.181*ca*cv+.014,.175*sv-.002),(sa*cv,ca*cv,sv))
        for j in range(6):
            pitch=[-.536,-.44,-.25,-.041,.19,.37,.461]
            u,v=pitch[j:j+2]
            pts=[vec(a,u),vec(q,u),vec(q,v),vec(a,v)]
            rim=i in (0,13) or j in (0,5)
            b.quad([p[0] for p in pts],seal if rim else (.025,.062,.071),5 if rim else 1,normal=[p[1] for p in pts])
        for k in (-.54,.465):b.beam(vec(a,k)[0],vec(q,k)[0],.007,gun)
    B(-.03,.138,.102,.124,.034,.027,ink)
    B(-.034,.159,.103,.083,.011,.009,(.76,.83,.82),3)
    # Compound shell seam across the crown and nape. Each strip follows the
    # actual curvature, leaving the moving visor and ear pieces clear.
    for height,rx,ry,width,paint in ((.045,.143,.157,.007,seal),(.057,.139,.153,.009,badge),(-.085,.14,.16,.009,gun)):
        for j in range(14):
            def q(k):
                a=pi*(.51+.98*k/14.)
                return rx*cos(a),ry*sin(a),height
            b.beam(q(j),q(j+1),width,paint,5,width)
    for side in (-1,1):
        for j in range(3):
            B(side*.077,-.135,-.042+j*.013,.04,.014,.006,gun)
        B(side*.052,-.161,-.061,.011,.021,.014,silver)
        B(side*.065,-.139,.063,.018,.019,.031,gun)
        B(side*.065,-.151,.063,.01,.008,.006,silver)
        b.beam((side*.105,-.066,.103),(side*.062,-.113,.097),.011,gun,5,.007)
    B(0,-.158,.001,.127,.023,.051,gun)
    B(0,-.168,.002,.105,.01,.031,ink)
    for j in range(4):
        B(.006+j*.011,-.185,.002,.006,.006,.012,leaf if j<2 else steel,3)
    for s in (-1,1):
        B(s*.034,-.163,-.052,.014,.009,.022,coal)
        B(s*.035,-.166,-.059,.011,.01,.004,grey)
    B(0,-.159,-.076,.073,.016,.014,seal)
    B(-.031,-.176,.002,.037,.014,.012,amber,3)
    B(.021,-.176,.002,.046,.013,.012,steel)
    B(0,.155,-.11,.073,.049,.039,gun)
    for j in range(4):B(-.025+j*.017,.181,-.109,.009,.008,.021,ink)
    for s in (-1,1):
        _earcap(b,s,gold)
        for j in range(6):
            a=j*pi/3.
            B(s*.169,.046*cos(a),.046*sin(a)-.013,.008,.006,.006,ink)
        B(.171*s,0,-.013,.008,.033,.033,gun)
        for j in range(3):
            B(.176*s,0,-.013+(j-1.)*.008,.005,.019,.003,coal)
        b.beam((s*.089,-.103,.088),(s*.127,.023,.083),.017,badge)
    # Segments are built along +Z in their own frame. Each pair of rings turns
    # the pressure fabric back on itself; small pleats catch the practical lights.
    for s in (-1,1):
        b,B=piece()
        clothpiece(b,[(-.062,.044,.042),(-.011,.09,.091,cloth),(.018,.097,.087,cloth),
            (.069,.091,.085,cloth),(.079,.094,.088,seam),(.089,.093,.086,pale),
            (.113,.089,.084,badge),(.133,.089,.08,seam),(.176,.082,.079,cloth),
            (.184,.079,.072,seam),(.193,.081,.078,cloth),(.224,.079,.072,cloth),
            (.245,.068,.069,seam),(.269,.073,.065,cloth),(.298,.064,.064,gun),(.34,.038,.041,coal)],10)
        B(s*.086,0,.057,.026,.105,.061,gun)
        B(s*.101,0,.057,.006,.079,.046,(.55,.084,.039))
        B(s*.106,.022,.047,.005,.011,.011,(.962,.72,.09))
        for j in range(4):
            a=(j-1.5)*.71
            B(s*.106,.021-.017*cos(a),.046+.015*sin(a),.005,.004,.004,(.962,.72,.09))
        b,B=piece()
        clothpiece(b,[(-.036,.039,.048),(.004,.069,.069,gun),(.031,.064,.061,coal),
            (.053,.072,.071,seam),(.078,.073,.066,cloth),(.092,.068,.064,seam),
            (.102,.07,.07,cloth),(.174,.056,.056,cloth),(.191,.061,.059,cloth),
            (.196,.058,.057,seam),(.209,.061,.062,badge),(.225,.063,.062,gun),
            (.235,.061,.059,grey),(.243,.045,.05,seal),(.296,.047,.053,gun),(.319,.042,.043,seal)],10)
        B(s*.052,-.011,.116,.041,.097,.123,steel)
        B(s*.072,-.011,.117,.012,.083,.081,ink)
        B(s*.08,-.012,.111,.007,.041,.035,blue,3)
        B(s*.046,0,.279,.036,.036,.071,gun)
        for j in range(4):
            h=.047+.027*sin(pi*j/3.)
            y=(j-1.5)*.023
            b.beam((0,y,.3),(-s*.014,y,.3+h*.62),.023,steel,5,.035)
            b.beam((-s*.014,y,.3+h*.62),(-s*.036,y,.3+h),.021,ink,5,.028)
        b,B=piece()
        clothpiece(b,[(-.048,.064,.059),(.062,.102,.113,cloth),(.119,.099,.103,cloth),
            (.152,.105,.105,seal),(.173,.096,.096,seam),(.256,.091,.089,cloth),
            (.269,.087,.083,seam),(.302,.088,.091,cloth),(.323,.086,.083,seam),
            (.356,.086,.087,cloth),(.37,.076,.077,seal),(.41,.083,.082,gun),(.447,.043,.054,gun)],10)
        B(s*.086,.006,.188,.058,.131,.164,seam,5.5)
        B(s*.105,.006,.126,.042,.142,.053,cloth,5.5)
        B(s*.126,.006,.145,.012,.024,.057,coal)
        b,B=piece()
        clothpiece(b,[(-.039,.058,.052),(.012,.081,.084,gun),(.064,.077,.077,coal),
            (.103,.081,.079,seam),(.157,.085,.079,cloth),(.222,.072,.069,cloth),
            (.247,.076,.072,seam),(.265,.074,.071,cloth),(.281,.073,.072,cloth),
            (.302,.067,.063,gun),(.316,.072,.074,grey),(.329,.074,.074,gun),
            (.357,.067,.068,seal),(.398,.068,.064,ink)],10)
        B(0,.061,.025,.114,.054,.133,steel)
        B(0,.088,.028,.089,.022,.082,gun)
        for j in range(2):B(0,.098,.012+.029*j,.072,.012,.012,coal)
        b,B=piece()
        B(0,.038,-.054,.143,.273,.035,ink)
        B(0,-.025,.051,.132,.17,.096,steel)
        # Tapered instep, rubber toe cap and heel reinforcement.
        for y,w,h in [(-.068,.138,.069),(-.006,.14,.084),(.046,.144,.067),(.099,.143,.05),(.148,.12,.039)]:
            B(0,y,h-.039,w,.057,h*2.,gun if y<.14 else seal)
        for y in (.045,.075,.104):B(0,y,.134-.79*y,.135,.021,.025,ink)
        B(0,-.102,.039,.106,.027,.062,ink)
        B(0,-.119,.046,.064,.011,.013,badge)
    pieces=[b.arrays() for b in components]
    bounds=np.cumsum([0]+[len(p) for p in pieces])
    return np.vstack(pieces),list(zip(bounds,bounds[1:]))


def _smooth(u):
    u=min(1.,max(0.,u));return u*u*(3.-2.*u)

# Event onset in source time, intensity, recovery duration.
_events=((1165.95,.41,5.5),(1349.84,.86,6.9),(1531.76,.38,4.1),
         (1638.46,.53,4.2),(1645.83,.41,3.2),(1677.68,1.,7.9),
         (1900.27,1.,9.4),(2010.04,.76,5.8),(2033.86,1.,10.6))

def watch(t):
    """Walk the centre aisle to the port side of the watch officer.
    Use the same world-space car as every other viewpoint. The last few metres
    clear the monitor rack before the lens tightens. No simulation advances here.
    """
    import world as W
    V=W.V
    move=_smooth((t-1668.)/5.)*(1.-_smooth((t-1682.5)/5.5))
    if move<=0.:return W.look(W.BRIDGE+V(0.,-5.67,1.98),W.BRIDGE+V(0.,4.,2.14),422.)
    approach=_smooth((t-1672.35)/4.85)
    age=t-1677.70833333333
    startle=_smooth((age-.08)/.23)*(1.-_smooth((age-.34)/1.29))
    settling=_smooth((age-.48)/2.8)
    fall=_smooth((age-2.41)/1.86)
    sq_time=((age-.988)/.59)**2
    eye=W.BRIDGE+V(move*(-.43+.218*approach-.08*settling)+.44*sin(pi*move),
                   -5.67+move*(8.28+.34*approach-.141*startle-.12*settling),
                   1.98+move*(-.38-.069*approach-.127*startle-.115*settling-.083*exp(-sq_time)+.325*fall))
    lens=_smooth((move-.24)/.76)
    base=V(0.,1.,.0165)
    # P9 is about 168 metres away in our comoving reference frame.
    toward=W.P9+V(-4.+3.*approach,0.,-7.7-3.4*startle-23.*settling-8.69*exp(-sq_time)-15.3*fall)-eye
    aim=base*(1.-lens)+toward/toward[1]*lens
    focal=422.+lens*(391.+103.*approach-65.*settling-41.*startle)
    return W.look(eye,eye+aim,focal)

@lru_cache(None)
def _deck_suit(kind,close):
    """Reuse the cargo pressure hardware, preserving each watch's livery.
    Attachment points and sleeve texture coordinates live in bone space.
    """
    import suits
    src,bounds=_suit(kind)
    parts=[]
    cloth=np.array([(.178,.215,.216),(.718,.699,.616),(.53,.198,.072)][kind])
    for k,(a,b) in enumerate(bounds):
        piece=src[a:b].copy()
        if k==1 or (close and k in (0,2,3,7,8)):
            piece=suits.piece(kind,k,piece)
            if k in (2,7):
                # Curve the woven sleeve insignia around the shoulder. The
                # embroidery and its thread pattern remain in sleeve space.
                tri=piece.reshape(-1,3,12)
                piece=tri[~((tri[:,0,6]>.95)&(tri[:,0,7]>.70)&(tri[:,0,8]<.12))].reshape(-1,12)
                flag=(np.abs(piece[:,6]-.55)<.001)&(np.abs(piece[:,7]-.084)<.001)
                piece[flag,9]=5.7
                piece[flag,10]=.5+piece[flag,1]/.079
                piece[flag,11]=.5+(piece[flag,2]-.057)/.046

                mount=flag|((np.abs(piece[:,0])>.072)&(np.abs(piece[:,0])<.100)&(np.abs(piece[:,1])>.051)&(np.abs(piece[:,1])<.054)&(piece[:,2]<.09))
                dy=piece[mount,1].copy()
                piece[mount,1]=(piece[mount,2]-.057)*1.19
                piece[mount,2]=.058+dy*.939
                piece[mount,0]*=1.036
            if k in (3,8):
                # Fold the distal joints onto the comms cup rather than
                # stretching the four fingers in parallel.
                side=-1 if k==3 else 1
                joint=np.clip((piece[:,2]-.274)/.086,0.,1.)
                curl=joint*joint*(.79-.39*np.sin(piece[:,1]*81.+.22))
                piece[:,0]-=side*.042*curl
                piece[:,1]*=1.-.241*joint
                piece[:,2]-=.037*curl
                piece[:,6:9]*=(1.-.32*joint)[:,None]
            m=piece[:,9]
            fabric=(m>=41)&(m<=43)
            piece[fabric,6:9]*=cloth/np.asarray(suits.CLOTH[kind])
            m[fabric]=5.65
            if k==1:
                # The face shield is parameterised clockwise from the front.
                lens=m==46
                piece[lens,3:6]*=-1.
                m[lens]=1.
                if kind==2:
                    paint=(m==44)&(piece[:,6]>.44)&(piece[:,2]<.067)
                    piece[paint,6:9]=(.46,.145,.048)
            m[(m==44)|(m==45)]=5.
        parts.append(piece)
    edges=np.cumsum([0]+[len(p) for p in parts])
    return np.vstack(parts),list(zip(edges,edges[1:]))


def _sample(t,i,x,y,heading,scale,kind,job,deck=False,rig=None):
    src,bounds=_deck_suit(kind,i in (1,5,6)) if deck else _suit(kind)
    phase=.71*t+i*2.37
    glance=brace=recall=0.
    walktime=t
    for k,a,r in _events:
        # Seated staff brace against their own consoles in a staggered wave.
        f=t-k-((.18,.057,.33,.24,.17,.108,.22,.36)[i] if deck else .044*(i%6))
        if -3.<f<r+5.:
            glance=max(glance,a*_smooth((f+1.82)/1.21)*(1.-_smooth((f-.09)/1.74)))
            brace=max(brace,a*_smooth((f-.068)/.43)*(1.-_smooth((f-.45*r)/(.55*r))))
            recall=max(recall,a*_smooth((f-r*.49)/1.7)*(1.-_smooth((f-r*.89)/2.6)))
        # Patrol officers stop where they are during the event, then resume their
        # old route on a shifted walk cycle. Absolute time remains reversible.
        if job==1:walktime-=min(max(0.,f-.09),r-.43)*min(1.,a*1.71)
    # Two distinct performances at the window: the observer on the left
    # indicates the passing car, the lead on the right turns to alert the room.
    # The three stages overlap, with a separate recoil delay for each person.
    alert=radio=pointing=flinch=lookback=follow=0.
    shield=grip=twist=seek=plant=liftHeel=duck=scan=0.
    if deck and job==0:
        scan=.5+.5*sin(.92*t+i*3.283)
        # Follow the second tremor at the tower while keeping one hand planted.
        onset=t-2014.16-(.33,.09,.55,.21)[i]
        duck=_smooth(onset/.37)*(1.-_smooth((onset-1.42-.25*i)/1.38))
        brace=max(brace,duck*(.81 if i==1 else .59))
        brace*=.74+.061*i
        recall=max(recall,.81*_smooth((onset-1.48)/1.31)*(1.-_smooth((onset-3.7)/.98)))
    if deck and i in (5,6) and 1670.<t<1688.:
        u=t-1677.70833333333
        alert=_smooth((u+6.6)/1.14)*(1.-_smooth((u-7.24)/2.69))
        dt=u-(.123 if i==5 else .232)
        def beat(lo,attack,off,release):
            return _smooth((dt-lo)/attack)*(1.-_smooth((dt-off)/release))
        pointing=beat(-3.64,.83,-.58,.64)
        flinch=beat(0.,.158,.205,.4)
        follow=_smooth((dt-.56)/2.41)
        if i==5:
            # The lead drops the earpiece, shields the glass and checks the room.
            lookback=beat(.65,.6,2.15,1.14)
            twist=beat(.81,.72,2.3,1.19)
            radio=max(beat(-2.19,.63,-.81,.63),beat(1.27,.48,2.24,.64))
            shield=beat(.047,.203,.61,.525)
            seek=beat(.059,.39,.52,1.34)
            plant=beat(.18,.39,2.77,.58)
            liftHeel=sin(pi*plant)
        else:
            # A delayed catch, independent downward glance and a check over the shoulder.
            grip=beat(.018,.35,2.13,1.14)
            shield=beat(.051,.19,.41,.56)
            lookback=beat(.79,.47,1.15,.75)
            twist=beat(.89,.48,1.36,.77)
            seek=beat(.027,.35,.59,1.12)
            plant=beat(.08,.38,2.42,.59)
            liftHeel=sin(pi*plant)
        brace=brace*(1.-alert)+alert*seek
    pace=step=turn=0.
    if job==1:
        p=(walktime+i*.74+1.6)%10.
        u=min(p,10.-p)
        if p>9.33:p-=10.
        if p<.67:turn=pi*(_smooth((p+.67)/1.34)-1.)
        else:turn=pi*_smooth((p-4.33)/1.34)
        q=min(1.,max(0.,(u-.67)/3.66))
        heading+=turn
        y+=3.65*(q-.5)
        pace=_smooth(q*10.)*_smooth((1.-q)*10.)*(1.-brace)
        step=q*3.0
        if p>4.33:step=3.-step
    if job==3:
        step=t/1.21667+i*.3;pace=1.
    sway=sin(tau*step)
    lean=.063+.051*sin(.71*phase)+(.55+.07*(i%3))*brace-.122*glance
    if job==0:lean+=.103+.045*sin(phase*1.07)
    h=.852-(.29+.035*(i%3))*brace-.031*pace*(.5-.5*cos(2.*tau*step))+.005*sin(phase)
    wobble=.015*sin(phase)+.032*pace*sway+(.065 if i%2 else -.052)*brace
    yaw=heading+(.023 if job in (1,3) else .093)*sin(phase*.69)
    if job==2:yaw+=.36*sin(phase*.41)+.194*recall
    if deck and job==0:
        yaw+=(.11+.085*scan)*(-1 if i%2==0 else 1)+.139*recall
        lean+=.082*scan-.078*glance+.09*duck
        wobble+=.043*(scan-.5)
    if alert:
        facing=(-.235+.893*twist+.084*flinch if i==5 else -.619+.104*pointing-.412*twist+.152*grip)
        yaw+=(facing-yaw+.048*sin(phase*1.44))*alert
        lean+=alert*(.041-.218*flinch-.063*twist+.061*grip)
        wobble+=alert*(.043*flinch-.082*twist if i==5 else -.076*flinch-.042*seek)
        h+=alert*(.053*seek-.029*flinch+.032*twist)
    c,s=cos(yaw),sin(yaw)
    root=np.array([[c,-s,0],[s,c,0],[0,0,1]],np.float32)
    t0=np.array((x,y,.004),'f')
    # Shift weight toward the rail as the observer glances behind.
    shift=.109*grip*twist
    wobble+=shift*root[1,0]
    hip=(wobble,-.16*brace+.211*grip-.044*plant*(i==5)+shift*root[1,1],h)
    c,s=cos(lean),sin(lean)
    trunk=np.array([[1,0,0],[0,c,s],[0,-s,c]],'f')
    joints=[(hip,trunk)]
    look=.158*sin(phase*.51)+.149*sin(phase*.19)
    if job!=0:look+=.54*sin(phase*.66)
    a=look+(.56 if i%2 else -.42)*glance+.75*recall*(-1)**(i+1)
    p=.126*sin(phase*.4)+.36*glance-.54*brace-(.28 if job==0 else -.086)
    if deck and job==0:
        a+=.31*(scan-.5)+(.46 if i%2 else -.38)*recall
        p+=.111*(.5-scan)-.051*duck
    if alert:
        # A gaze toward +X/+Y corresponds to a negative world yaw.
        turn=(-.558-yaw+.072*sin(t*2.3))
        if i==5:
            turn+=1.14*(1.-_smooth((u+4.77)/.728))+2.137*lookback+.266*flinch
        else:
            turn-=.72*_smooth((u+2.61)/.51)*(1.-_smooth((u+1.77)/.39))+1.39*lookback+.28*flinch
        turn=max(-1.15,min(1.13,turn))
        a+=(turn-a)*alert
        p+=alert*(.124+.022*sin(phase*3.7)-.239*follow-.401*brace-.23*flinch-.127*lookback-p)
    ca,sa,cp,sp=cos(a),sin(a),cos(p),sin(p)
    neck=(wobble,hip[1]+s*.721,h+c*.721)
    # Roll lags the first startle. Keep the helmet's centre on the collar ring.
    roll=(.158*flinch-.083*lookback+.069*brace)*(1 if i%2 else -1) if deck else 0.
    cr,sr=cos(roll),sin(roll)
    joints.append((neck,((ca*cr-sa*sp*sr,-sa*cp,ca*sr+sa*sp*cr),
                         (sa*cr+ca*sp*sr,ca*cp,sa*sr-ca*sp*cr),(-cp*sr,sp,cp*cr))))
    def bone(start,end,length,upper=False):
        dx,dy,dz=(end[j]-start[j] for j in range(3))
        r=max(1e-6,sqrt(dy*dy+dz*dz)); l=sqrt(dx*dx+r*r)
        u=dx/l
        if deck and upper:
            # Parallel-transport the shoulder patch from the resting upper arm.
            # Unlike a fixed transverse axis, this frame stays continuous when
            # the elbow swings through horizontal while answering the radio.
            v,w=dy/l,dz/l
            r=1./max(1.e-6,1.-w)
            joints.append((start,((1.-u*u*r,-u*v*r,dx/length),
                                  (-u*v*r,1.-v*v*r,dy/length),(u,v,dz/length))))
            return
        # Keep +Y pointing towards the front of the knee in a neutral stance.
        joints.append((start,((r/l,0.,dx/length),(-u*dy/r,-dz/r,dy/length),(-u*dz/r,dy/r,dz/length))))
    for side in (-1,1):
        wave=sin(phase*3.1+.9*side)
        sh=(wobble+.219*side,hip[1]+s*.461,h+c*.461)
        rise=glance*(.51 if job==0 else .93) if side==1 else 0.
        if job==2 and side==1:rise=max(rise,.93*max(0.,sin(phase*.51))**4)
        if alert:rise*=1.-alert
        if job==0:
            reach=.486+.053*wave
            target=(side*(.18+.087*sin(phase+.4*side)),reach,1.059/scale+.032*wave)
        else:
            target=(side*.279,.142+.286*pace*side*cos(tau*step),sh[2]-.558+.125*abs(pace*cos(tau*step)))
        point=(side*.156,sh[1]+.38,sh[2]+.394)
        contact=(side*.18,sh[1]+.17,sh[2]+.24)
        if job==0 and side<0:contact=(-.31,.493,1.054/scale)
        target=tuple((v+(v1-v)*rise)*(1.-brace)+v2*brace for v,v1,v2 in zip(target,point,contact))
        if deck and job==0:
            keyTap=.018*sin(phase*16.+side)*(.5+.5*sin(phase*3.+i))
            planted=(side*(.205+.072*scan),.485,1.071/scale+keyTap)
            target=tuple(v+(w-v)*brace for v,w in zip(target,planted))
        if alert:
            def into(goal,weight):
                return tuple(v+(w-v)*weight for v,w in zip(target,goal))
            if i==6 and side==1:
                target=into((.408,.513,sh[2]+.225),pointing)
                # Inverse-transform a fixed point on the upper railing.
                dx=(.407-x)/scale;dy=(6.004-y)/scale
                target=into((dx*root[0,0]+dy*root[1,0],dx*root[0,1]+dy*root[1,1],1.079/scale),grip)
            if i==5 and side==-1:
                target=into((wobble-.199*ca,neck[1]-.199*sa,neck[2]-.037),radio)
            if (i==5 and side==1) or (i==6 and side==-1):
                target=into((wobble+side*.248,neck[1]+.252,neck[2]+.03),shield)
            elif i==5:
                target=into((wobble-.356,sh[1]+.226,sh[2]-.194),flinch)
            # Carry the glove in a forward arc on the way to the ear or visor.
            # Linear interpolation would fold the elbow through the shoulder.
            weight=(radio if side<0 else shield) if i==5 else (shield if side<0 else 0.)
            arc=4.*weight*(1.-weight)*(1.-lookback)
            target=(target[0]+side*.071*arc,target[1]+.229*arc,target[2])
            # The padded knuckle must remain outside the shell, even on transitions.
            d=[v-w for v,w in zip(target,neck)]
            radius=sqrt(sum(v*v for v in d))
            clearance=.239-.045*radio*(side<0)
            if radius<clearance:
                target=tuple(v+clearance*w/max(.0001,radius) for v,w in zip(neck,d))
        # Two-link arm IK with a pole behind and outside the arm.
        vx,vy,vz=[b-a for a,b in zip(sh,target)]
        L=max(.0001,sqrt(vx*vx+vy*vy+vz*vz))
        vx/=L;vy/=L;vz/=L
        L=max(.14,min(.608,L))
        ax=(.49-.261*alert)*side;ay=-.57;az=-.64
        dot=ax*vx+ay*vy+az*vz
        ax-=vx*dot;ay-=vy*dot;az-=vz*dot
        ol=(.294**2-.317**2+L*L)/(2.*L)
        stretch=sqrt(max(0.,.294**2-ol*ol))/max(.001,sqrt(ax*ax+ay*ay+az*az))
        elbow=(sh[0]+ol*vx+stretch*ax,sh[1]+ol*vy+stretch*ay,sh[2]+ol*vz+stretch*az)
        end=(sh[0]+L*vx,sh[1]+L*vy,sh[2]+L*vz)
        bone(sh,elbow,.296,True);bone(elbow,end,.317)
        # From heel strike to toe off, world-space Y of the planted foot is fixed.
        u=(step+(.5 if side<0 else 0.))%1.
        lift=sin(pi*max(0.,2.*u-1.))**1.38
        stride=.60833*((.5-2.*u) if u<.5 else (_smooth((u-.5)*2.)-.5))
        ankle=(side*(.131+.085*brace),side*.051*(1.-pace)+pace*stride,.075+.125*pace*lift)
        if alert:
            off=side==(-1 if i==5 else 1)
            q=plant if off else 0.
            dx=side*(.143+.112*q)
            dy=side*.051+q*(-.165 if i==5 else .124)
            # Counter-rotate planted soles while the officer turns from the waist.
            yawFoot=(-.211 if i==5 else -.597)-yaw
            foot=(dx*cos(yawFoot)-dy*sin(yawFoot),dx*sin(yawFoot)+dy*cos(yawFoot),
                  .075+(.068*liftHeel if off else 0.))
            ankle=tuple(v+(w-v)*alert for v,w in zip(ankle,foot))
        thigh=(wobble+side*.1,hip[1],h)
        dy,dz=ankle[1]-hip[1],ankle[2]-h
        r=sqrt(dy*dy+dz*dz)
        forward=sqrt(max(0.,.417**2-.25*r*r))
        knee=(side*(.135+.073*brace)+wobble*.42,hip[1]+.5*dy-forward*dz/r,h+.5*dz+forward*dy/r)
        bone(thigh,knee,.407);bone(knee,ankle,.379)
        a=-.18*lift*pace
        if alert:
            r=alert*(yawFoot-.106*side)
            joints.append((ankle,((cos(r),-sin(r),0.),(sin(r),cos(r),0.),(0.,0.,1.))))
        else:
            joints.append((ankle,((1,0,0),(0,cos(a),-sin(a)),(0,sin(a),cos(a)))))
    rot=root@np.asarray([mat for _,mat in joints],dtype='f')
    origins=(np.asarray([ori for ori,_ in joints],dtype='f')@root.T)*scale+t0
    if rig is not None:
        rig.pose(rot,origins,scale)
        return rig
    out=src.copy()
    for k,(a,b) in enumerate(bounds):
        out[a:b,:3]=src[a:b,:3]@(rot[k].T*scale)+origins[k]
        out[a:b,3:6]=src[a:b,3:6]@rot[k].T
    return out

actors=[
    (-3.,-3.12,.04,1.02,0,0),(4.96,-3.12,.08,.96,1,0),
    (-4.96,1.11,-.06,1.03,1,0),(3.,1.11,-.1,1.04,2,0),
    (-.79,.18,0.,1.,1,1),(.85,3.92,.24,.99,2,2),
    (.028,5.31,-.32,1.025,1,2),(5.73,5.11,.41,1.,1,2)]
def deck_actors():
    from rig import Actor
    models=[]
    for i,(_,_,_,_,kind,_) in enumerate(actors):
        src,bounds=_deck_suit(kind,i in (1,5,6))
        obj=Actor([src[a:b] for a,b in bounds])
        obj.radius=4.
        obj.centre=(actors[i][0],actors[i][1],1.)
        models.append(obj)
    return models

def people(t,rigs=None):
    if rigs is not None:
        for i,actor in enumerate(actors):_sample(float(t),i,*actor,deck=True,rig=rigs[i])
        crew=[]
    else:crew=[_sample(float(t),i,*actor,deck=True) for i,actor in enumerate(actors)]
    markers=Kit()
    state=max((0.,)+tuple(amp*(1.-abs(t-f)/r) for f,amp,r in _events))
    pulse=state*(.5+.5*sin(11*t))
    for x in (-3.3,-2.86,2.86,3.3):
        markers.box(0,x,4.86,.34,.055,.066,(.09+5.1*pulse,.15+.28*pulse,.15),3,t=6.54)
    for s in (-1,1):
        for j in range(6):
            markers.box(0,s*2.146,4.891,.19,.27,.084,(.04+4.*pulse,.08+.21*pulse,.085),3,t=-5.13+j*2.24)
    return np.vstack(crew+[markers.arrays()])


def shader(source):
    """Add the crew's materials to the live surface pass. No new GL bindings."""
    insertion=r"""
    if(interior>.5 && abs(pos.y+195.)<8.){
        // Project ceiling and window illumination into a soft working volume.
        vec3 R=reflect(-v,n);
        vec3 ceiling=normalize(vec3(-.56,-.46,1.));
        vec3 pane=normalize(vec3(.12,.94,.27));
        vec3 accent=vec3(.66,.853,.93);
        vec3 bulb=vec3(1.,.851,.69);
        float alert=0.;
        for(int i=0;i<9;i++){
            float t0=float[9](1165.95,1349.84,1531.76,1638.46,1645.83,1677.68,1900.27,2010.04,2033.86)[i];
            alert=max(alert,smoothstep(-1.,.3,time-t0)*(1.-smoothstep(3.5,10.,time-t0)));
        }
        float strobe=alert*(.16+.84*smoothstep(-.3,.8,sin(11.*time)));
        // Light arrives at the observation deck before the occupants recoil.
        // The near-white ignition gives way to a broader orange bloom and
        // a delayed dimming cycle controlled by the emergency bus.
        float age9=time-1677.7083333;
        float power=smoothstep(.18,.26,age9)*(1.-smoothstep(2.21,4.35,age9));
        float start=smoothstep(0.,.038,age9);
        float flash=start*exp(-max(age9-.061,0.)*5.91);
        float blaze=smoothstep(.11,.46,age9)*exp(-max(age9-.86,0.)*.9);
        float fire=blaze*(.82+.18*sin(27.*age9)*sin(11.34*age9));
        vec3 firePos=baseDeck?vec3(-49.,132.,21.):vec3(89.201,143.5,24.2);
        vec3 fireDir=normalize(firePos-loc);
        float frameY=6.72-loc.y;
        vec3 fireHit=loc+fireDir*frameY/max(.1,fireDir.y);
        float postX=abs(fireHit.x)+.076*(fireHit.z-.6);
        float penumbra=.049+max(0.,frameY)*(.012+.103*blaze);
        float postDistance=min(abs(postX-3.97),min(abs(postX-6.83),abs(postX-9.74)));
        float opening=smoothstep(.74-penumbra,.82+penumbra,fireHit.z)
                     *(1.-smoothstep(4.8-penumbra,5.2+penumbra,fireHit.z));
        float throughPane=opening*mix(.12,1.,smoothstep(.068-penumbra,.13+penumbra,postDistance));
        vec3 radiance=vec3(3.21,1.88,1.13)*flash+vec3(2.05,.621,.164)*fire;
        float gx=abs(loc.x);
        vec2 aisleSpace=vec2(gx-2.,abs(loc.y+.045)-.53);
        float deskDistance=length(max(vec2(-aisleSpace.x,abs(aisleSpace.y+.53-2.115)-.54),0.));
        float floorAO=1.-.75*exp(-max(0.,loc.z)*3.-3.9*deskDistance);
        float shadow=.91-.6*exp(-max(0.,(10.-gx))*1.5)-.33*exp(-abs(5.37-loc.z)*2.);
        float desk=exp(-1.37*abs(abs(loc.y+.693)-2.115)-1.5*abs(loc.z-1.11))*smoothstep(1.2,2.7,gx);
        float surfaceNoise=n3(loc*33.)-.5;
        float grainNoise=n3(loc*167.)-.5;
        float level=.89+.11*sin(2.77*loc.y-1.1)+.05*cos(4.7*loc.x);
        float key=sat(dot(n,ceiling));
        float rim=sat(dot(n,pane));
        float top=pow(sat(n.z),3.);
        float facing=sat(dot(n,-pane));
        if(mat==1.){
            // Tinted curved visor with precise reflections of the pressure window,
            // ceiling bars and telemetry rack. These move with the viewer.
            vec3 hitPoint=loc+R*((4.84-loc.z)/max(.01,R.z));
            vec2 lamp=abs(fract((hitPoint.xy+vec2(0.,5.13+1.12))/vec2(2.04,2.24))-.5);
            float liner=smoothstep(.0,.07,R.z)*(1.-smoothstep(.065,.106,lamp.y))*(1.-smoothstep(.33,.41,lamp.x));
            float glass=smoothstep(.1,.32,R.y)*(1.-smoothstep(.13,.7,abs(R.z)));
            vec3 panelHit=loc+R*((6.6-loc.y)/max(.005,R.y));
            float sill=smoothstep(.28,.48,panelHit.z)*(1.-smoothstep(4.61,4.9,panelHit.z));
            float bg=glass*sill*smoothstep(.036,.091,abs(fract(panelHit.x*.3)-.5));
            c=vec3(.007,.014,.018)+accent*(.014+.042*max(0.,R.z));
            c+=accent*bg*(.11+.14*n3(panelHit*.4));
            c+=bulb*liner*(.52+.16*n3(loc*28.))*smoothstep(.02,.32,R.z);
            c+=vec3(1.,.33,.082)*strobe*.21*pow(max(0.,R.x),5.);
            c+=vec3(.39,.44,.48)*pow(fres,3.);
            // Convex glass sees the elevator, the gantry behind the camera
            // and its telemetry rack. Bound the ceiling reflections to the cabin.
            float room=1.-smoothstep(5.12,8.1,max(abs(hitPoint.x)*.72,abs(hitPoint.y)));
            c-=bulb*liner*(.52+.16*n3(loc*28.))*smoothstep(.02,.32,R.z)*(1.-room);
            vec3 rack=loc+R*((loc.y+6.23)/max(.005,-R.y));
            vec2 rackUV=(rack.xz-vec2(-6.33,.64))/vec2(2.11,.88);
            float monitor=smoothstep(.06,.38,-R.y)*(1.-smoothstep(5.9,7.2,abs(rack.x)))
                         *smoothstep(.58,.99,rack.z)*(1.-smoothstep(3.53,3.8,rack.z));
            vec2 bezel=abs(fract(rackUV)-.5);
            float signal=monitor*(1.-smoothstep(.41,.5,max(bezel.x,bezel.y)));
            c+=vec3(.06,.26,.33)*signal*(.39+.61*n3(rack*19.));
            c+=vec3(.064,.23,.29)*smoothstep(.22,.84,-R.z)*(.12+.34*n3(R*11.));
            vec3 ray=loc+R*((firePos.y-loc.y)/max(.06,R.y))-firePos;
            vec2 trace=ray.xz+vec2(-3.,6.+8.*max(age9,0.));
            float glint=pow(sat(dot(R,fireDir)),21.);
            float rising=clamp(age9,0.,5.);
            vec3 plume=vec3(trace.x,trace.y-10.*rising,9.*rising);
            float billow=.57*n3(plume*.145)+.28*n3(plume*.29)+.15*n3(plume*.67);
            float radius=10.+32.*smoothstep(.02,1.01,rising);
            float glow=1.-smoothstep(.06,1.21,length(trace*vec2(.88,1.))/radius+.83*(.5-billow));
            float flame=smoothstep(.25,.84,billow);
            vec3 hot=vec3(1.48,.32,.043)+vec3(1.92,1.53,.861)*flame*flame;
            float cable=abs(fract(ray.x*.167)-.5);
            float lattice=mix(.18,1.,smoothstep(.031,.075,cable));
            c+=vec3(.053,.132,.146)*bg*lattice;
            vec3 glassRay=reflect(-v,n);
            float broad=pow(sat(dot(glassRay,fireDir)),3.8);
            vec3 rg=glassRay*3.74+vec3(0.,-.92,.64)*max(0.,age9);
            float curls=.64*n3(rg)+.36*n3(rg*3.);
            float reflectedFire=fire*(.095+.51*broad+.51*glint)*(.21+1.78*curls*curls);
            // The tinted dome covers a recessed anonymous occupant. Refract
            // the view onto a shallow facial relief behind a shadowed brow.
            vec3 tang=normalize(cross(vec3(0.,0.,1.),n)+vec3(.0001));
            vec3 binorm=normalize(cross(n,tang));
            vec2 human=vec2(sin(uv.x),uv.y)+.242*vec2(dot(v,tang),-dot(v,binorm));
            float lobe=1.-smoothstep(.76,1.,length((human-vec2(0.,-.017))*vec2(1.69,2.24)));
            float brow=exp(-sq((human.y-.136+.31*sq(human.x))*24.));
            float cheek=exp(-sq((abs(human.x)-.261)*6.9)-sq((human.y+.105)*8.2));
            float bridge=exp(-sq((human.x+.032)*13.)-sq((human.y+.022)*7.5));
            float socket=exp(-sq((abs(human.x)-.199)*7.6)-sq((human.y-.033)*14.));
            float lash=exp(-sq((abs(human.x)-.195)*9.6)-sq((human.y-.039)*52.));
            float relief=(.29+.72*cheek+1.18*bridge+.57*brow)*lobe*(1.-.74*socket);
            float hood=smoothstep(.37,.51,abs(human.x))+.61*smoothstep(.17,.33,-human.y);
            vec3 under=vec3(.111,.055,.032)*relief*(.68+.51*sin(human.x*5.2));
            under+=vec3(.019,.023,.023)*(1.-lash)*(.59+.13*hood);
            under+=vec3(.153,.072,.028)*fire*(cheek+brow+bridge)*lobe;
            under+=vec3(.108,.086,.064)*lash*exp(-sq((abs(human.x)-.174)*89.));
            c=mix(c,vec3(lum(c)),.51)*(.129+.142*pow(fres,2.))+under;
            // The wide copper reflection grazes the dome as the lead turns.
            vec3 plumeRay=normalize(fireDir+vec3(.12,-.05,-.24-.04*min(4.,rising)));
            float edgeFlame=exp(-7.7*(1.-sat(dot(glassRay,plumeRay))));
            float eddy=.57*n3(rg*3.1)+.27*n3(rg*7.)+.16*n3(rg*14.);
            c+=vec3(1.04,.28,.047)*edgeFlame*fire*(.13+1.43*smoothstep(.32,.81,eddy));
            c+=vec3(1.34,.438,.082)*reflectedFire*(.43+.57*throughPane);
            c+=radiance*(.004+.091*glint);
            c+=bg*lattice*(flash*vec3(5.,3.21,1.86)*glow+hot*glow*fire*(.31+1.93*flame));
            // Thin gold visor coating close to grazing incidence.
            c+=vec3(.79,.312,.059)*fire*fres*fres*(.12+sat(dot(n,fireDir)))*throughPane;
            c+=vec3(.07,.22,.32)*(.032+.046*desk)*(1.-smoothstep(.002,.017,abs(uv.y+.225+.038*sin(uv.x*2.9))));
        }else if(mat==6.5){
            // Data screens. Thin live scan and alarm stripes are evaluated in atlas space.
            vec3 raster=texture(livery,uv).rgb;
            vec2 grid=uv*4096.;
            float line=exp(-sq(10.*(fract(grid.y*.004-time*.16)-.5)));
            vec2 cell=mod(grid-vec2(2144.,2820.),vec2(968.,350.));
            // Individual display channels have their own clock and scan cursor.
            float channel=floor((grid.x-2144.)/968.)+2.*floor((grid.y-2820.)/350.);
            float sweep=249.+444.*fract(channel*.17+time*.28);
            float signal=exp(-sq((cell.x-sweep)*.42))*step(62.,cell.y)*step(cell.y,289.)*step(grid.y,3870.);
            c=pow(raster,vec3(2.2))*color*(.73+.13*line);
            c+=vec3(.002,.004,.006)+vec3(.02,.04,.05)*pow(fres,3.)+vec3(.023,.126,.133)*signal;
            c+=vec3(.25,.037,.005)*strobe*smoothstep(.49,.5,abs(fract((grid.y-2820.)/350.)-.5));
            c+=vec3(.07,.025,.016)*strobe*step(3870.,grid.y);
        }else if(mat==4.5){
            c=pow(texture(livery,uv).rgb,vec3(2.2))*color*(.29+.49*key+.22*rim);
        }else if(mat==3.){
            if(loc.z>4.77 && abs(n.z)>.72)c*=1.-.878*power;
            if(abs(loc.y-6.34)<.021 && abs(loc.z-.732)<.012)
                c+=vec3(2.14,.095,.021)*strobe;
            if(loc.z>1.15 && loc.z<1.85 && loc.y>2.86 && loc.y<5.7)
                c+=vec3(2.98,.28,.031)*power*strobe;
        }else{
            float fabric=mat==5.5?1.:0.;
            float metallic=1.-fabric;
            vec3 albedoPatch=color;
            if(mat==5.7){
                vec2 st=uv*vec2(1.65,1.);
                vec2 rimDist=min(uv,1.-uv);
                float hem=1.-smoothstep(.029,.066,min(rimDist.x,rimDist.y));
                float star=0.;
                for(int j=0;j<5;j++){
                    vec2 center=vec2[5](vec2(.29,.303),vec2(.568,.091),vec2(.674,.23),vec2(.674,.388),vec2(.568,.528))[j];
                    vec2 u=st-center;
                    float a=atan(u.y,u.x)+float(j)*.87;
                    float r=(j==0?.144:.058)*(.75+.266*sin(a*5.));
                    star=max(star,1.-smoothstep(r-.014,r+.014,length(u)));
                }
                float stitch=sin(st.x*183.+.9*cos(st.y*151.))*sin(st.y*143.);
                float wear=.79+.156*stitch+.29*n2(st*14.)-.46*hem;
                albedoPatch=mix(vec3(.381,.046,.028),vec3(.923,.684,.172),star)*wear;
                metallic=0.;
            }
            if (fabric>.5){
                // Fine alternating grain and broad tension creases on pressure fabric.
                float crinkle=sin(loc.z*184.+8.*n3(loc*19.));
                if(mat==5.65){
                    // Fold and seam coordinates are carried by the articulated mesh.
                    vec2 twill=uv*vec2(478.,627.);
                    float yarn=sin(twill.x)*sin(twill.y+1.64*sin(twill.x));
                    float resolve=1.-smoothstep(.91,4.7,length(fwidth(twill)));
                    grainNoise=.5*yarn*resolve;
                    surfaceNoise=n3(vec3(uv*33.,.61))-.5;
                    crinkle=sin(uv.y*294.+3.15*sin(uv.x*29.)+5.*surfaceNoise);
                    float stitch=abs(fract(uv.x*6.25)-.5);
                    float thread=smoothstep(.452,.489,stitch)*(.42+.58*resolve*cos(uv.y*762.));
                    surfaceNoise+=.62*thread;
                }
                vec3 bump=vec3(.04*grainNoise,.037*surfaceNoise,crinkle*.047);
                n=normalize(n+bump);
                key=sat(dot(n,ceiling));
                rim=sat(dot(n,pane));
                surfaceNoise+=.41*crinkle;
            }
            float fill=.028+.031*sat(n.z*.5+.5);
            float sheen=pow(sat(dot(R,ceiling)),mix(39.,10.,fabric));
            vec3 beam=normalize(vec3(.37,-.91,.32));
            float localGlow=desk*(.11+sat(dot(n,beam))*.83);
            vec3 illumination=bulb*(.46-.16*alert)*level*(.48*key+.69*top+.064*sat(-n.y));
            illumination+=accent*(.026+.41*rim*rim+.06*max(0.,n.z)+fill+.16*localGlow);
            illumination+=vec3(.39,.73,.86)*(.054*pow(fres,2.)+.13*pow(sat(dot(R,pane)),9.));
            illumination+=vec3(.53,.06,.01)*strobe*(.075+.5*sat(dot(n,normalize(vec3(sign(-loc.x)*.78,.31,.44))))+.51*top);
            float noiseFactor=1.+.21*surfaceNoise+.21*grainNoise+.08*(n3(loc*5.)-.5);
            c=color*illumination*max(.18,shadow)*floorAO*noiseFactor;
            c+=bulb*(.018+.061*metallic)*sheen*(1.+.6*surfaceNoise);
            c+=accent*pow(fres,3.)*(.014+.021*fabric);
            if(loc.z<.04 && n.z>.7){
                // Worn rubber anti-slip floor and pools of reflected work light.
                vec2 uvFloor=loc.xy*vec2(37.,33.);
                float tread=(1.-smoothstep(.28,.43,length(fract(uvFloor)-.5)))*(1.-smoothstep(.48,1.8,length(fwidth(uvFloor))));
                c*=.69+.26*tread;
                c+=accent*.025*floorAO*pow(sat(R.y),5.)*(1.+.9*surfaceNoise);
            }
            // Soft contact of the two foreground officers and the workstation boots.
            if(loc.z<.04&&n.z>.7){
                vec2 d1=(loc.xy-vec2(.85,3.93))*vec2(2.65,3.43);
                vec2 d2=(loc.xy-vec2(.03,5.31))*vec2(2.61,3.86);
                vec2 d3=vec2(min(abs(gx-3.),abs(gx-4.96)),abs(loc.y+1.005)-2.115)*vec2(2.7,3.3);
                c*=1.-.73*exp(-min(min(dot(d1,d1),dot(d2,d2)),dot(d3,d3)));
            }
            float edge=sq(fres)*.32+.092*sat(n.z);
            float skin=sat(dot(fireDir,n));
            float window=exp(-max(0.,6.4-loc.y)*.165);
            float reflectance=pow(sat(dot(R,fireDir)),19.);
            c*=1.-power*.521;
            float coat=pow(sat(dot(R,fireDir)),68.);
            float grazing=pow(fres,2.65)*smoothstep(-.29,.12,dot(n,fireDir));
            float scatter=.037*skin+.013+.019*top;
            c+=window*radiance*((.084+color)*(throughPane*(skin+.021+edge)+scatter)
                 +throughPane*(reflectance*.205+grazing*.45+coat*.84*metallic));
            c+=power*vec3(.72,.073,.018)*(.016+.63*strobe)*(.056+color)*(.149+sat(dot(n,normalize(vec3(-.84,-.21,.43)))));
            c+=(eventGlow(fx0)+eventGlow(fx1)+eventGlow(fx2)+eventGlow(fx3))*(.06+c)*.8;
        }
    }
    """
    insertion=crew_control.shader(insertion).replace('c=color*illumination*','c=albedoPatch*illumination*')
    return source.replace('result=vec4(c,depth);',insertion+'\n    result=vec4(c,depth);')

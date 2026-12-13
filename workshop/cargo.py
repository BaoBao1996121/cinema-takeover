"""SEV-02 payload / transfer cabin. Deterministic local inertial motion in metres."""
from math import sin,cos,pi
import numpy as np
from kit import Kit,coal,gun,grey,silver,white,orange,yellow
import crew,suits,baycraft
import gpu as gl
import world as W

dark=(.012,.016,.021)
pad=(.113,.087,.064)
bronze=(.39,.305,.22)
lamp=(3.5,1.78,.65)
blue=(.1,.84,1.32)
red=(3.9,.078,.013)
F=-2.65

def build():
    b=Kit()
    return b,lambda x,y,z,w,d,h,c,m=5:b.box(0,x,z,w,d,h,c,m,t=y)

def display(b,B,x,y,z,s):
    if hasattr(crew,'sticker'):
        B(x,y,z,1.062*s,.119,.663*s,dark)
        B(x,y-.06,z,.998*s,.024,.598*s,gun)
        crew.sticker(b,round(x/1.68)+1+(3 if z<0. else 0),x,y-.076,z,.947*s,.557*s,gain=1.58)
        for j in range(4):B(x+(-.41+j*.068)*s,y-.077,z-.302*s,.043*s,.021,.012*s,blue if j==2 else grey,3)
        return
    def D(a,u,w,h,c,depth=-.061):
        B(x+a*s,y+depth,z+u*s,w*s,.006,h*s,c,3)
    B(x,y,z,1.04*s,.10,.65*s,dark)
    D(0,0,.949,.529,(.002,.018,.036),-.054)
    D(0,.225,.913,.015,blue)
    for j in range(8):
        D(-.23,.154-j*.041,.388,.003,(.024,.113,.217))
        D(-.41+j*.051,0,.003,.36,(.024,.113,.217))
        D(.22,.159-j*.043,.33,.012,(.018,.108,.15))
        w=.14+.119*cos(x+4.6*j)
        D(.06+w*.5,.159-j*.043,w,.012,lamp if j==2 else blue,-.066)
    for j in range(27):
        a=2*pi*j/27
        D(-.219+.162*sin(a),.156*cos(a),.014,.014,blue if j<19 else (.062,.17,.39),-.069)
    D(-.21,.009,.127,.036,(.38,1.33,1.9),-.073)
    D(-.17,-.217,.49,.012,(.097,.37,.42))
    D(.33,-.21,.17,.022,lamp)

def cabin():
    from meshbank import archive
    stored=archive().get("cabin")
    if stored is not None:return stored
    b,B=build()
    _aft_rack(b,B)
    suits.cabin(b,B)
    B(0,0,F-.18,12,23.6,.27,dark)
    B(0,0,3.71,12,23.6,.25,coal)
    for i in range(-6,6):
        y=1.92*(i+.5)
        for x in range(-5,6):
            c=(.317,.325,.314) if not x else (grey if abs(x)==4 else gun)
            B(x,y,F-.04,.982,1.903,.08,c)
            B(x,y+.81,F+.004,.176,.066,.011,coal)
            B(x,y+.81,F+.008,.111,.016,.015,silver)
        B(0,y,3.47,9.68,1.86,.21,gun)
        B(0,y,3.31,2.69,1.46,.22,dark)
        for j in range(8):B(0,y+(j-3.5)*.167,3.201,2.262,.08,.065,gun)
        for s in (-1,1):
            B(s*5.65,y,.45,.21,1.93,6.29,coal)
            B(s*5.49,y,.39,.154,1.803,4.796,(.248,.244,.211))
            for z in (-1.99,.87,1.19,2.445):B(s*5.40,y,z,.045,1.79,.047,coal)
            B(s*5.357,y-.527,.03,.18,.433,1.34,gun)
            for q in range(9):B(s*5.26,y-.527,.41-.105*q,.03,.295,.043,dark)
            B(s*5.233,y-.528,.563,.061,.236,.028,red if i%4==1 else lamp,3)
            B(s*5.386,y+.43,-.32,.086,.43,.134,bronze)
            B(s*5.236,y+.91,.58,.43,.156,5.982,gun)
            b.beam((s*5.236,y+.91,1.72),(s*3.43,y+.91,3.38),.197,grey,5,.345)
            B(s*4.993,y+.91,-.16,.044,.132,2.66,bronze)
            B(s*5.21,y,-2.315,.52,1.92,.606,gun)
            B(s*2.91,y,3.235,.51,1.88,.209,dark)
            B(s*2.91,y,3.117,.296,1.414,.043,lamp if i%4!=1 else bronze,3)
            for j in range(3):B(s*(1.58+.132*j),y,3.246,.102,1.92,.148,(silver,bronze,grey)[j])
            B(s*3.95,y,2.71,.47,1.89,.35,gun)
            B(s*3.95,y,2.524,.278,1.07,.025,(1.43,1.63,1.47),3)
            B(s*4.01,y,F,.235,1.92,.024,coal)
            B(s*4.01,y,F+.014,.071,1.92,.015,bronze)
            B(s*.862,y,F+.003,.034,1.732,.012,yellow)
            B(s*.901,y+.78,F+.014,.082,.051,.02,lamp,3)
            B(s*4.77,y,-1.98,.081,1.92,.077,bronze)
            B(s*4.77,y+.911,-2.26,.083,.089,.66,grey)
    for s in (-1,1):
        y=s*11.59
        B(0,y,.437,11.56,.229,6.39,gun)
        B(0,y-.142*s,-.36,5.53,.24,4.57,coal)
        B(0,y-.293*s,1.377,4.88,.122,.64,dark)
        for i in range(-3,4):
            B(i*.673,y-.36*s,1.377,.625,.041,.415,lamp,3)
        for k in (-1,1):
            B(k*1.118,y-.252*s,-.779,2.19,.132,3.423,grey)
            B(k*1.117,y-.342*s,-.712,1.87,.098,2.94,gun)
            for j in (-1,1):
                b.beam((k*(1.119-.82*j),y-.418*s,-2.076),(k*(1.119+.82*j),y-.418*s,.648),.113,grey)
            for j in range(6):B(3.85*k,y-.16*s,-1.7+j*.66,1.54,.197,.57,(.188,.204,.204))
    # Pressure partition with two open passages and a broad observation aperture.
    for s in (-1,1):
        B(s*3.096,2.676,.405,.79,.46,6.149,gun)
        B(s*3.096,2.408,.46,.603,.133,5.952,grey)
        B(s*3.095,2.32,.407,.49,.084,2.586,coal)
        for j in range(9):
            B(s*3.095,2.266,1.27-j*.207,.396,.032,.116,gun)
            B(s*3.217,2.235,1.27-j*.207,.081,.038,.046,red if j%4==1 else blue,3)
        B(s*4.427,2.67,1.99,1.922,.42,2.65,gun)
        B(s*4.427,2.42,.842,.968,.061,.074,red,3)
        B(s*3.59,2.411,-1.126,.133,.464,3.05,bronze)
    B(0,2.686,-1.945,5.452,.48,1.42,grey)
    B(0,2.686,2.401,5.46,.48,2.056,gun)
    for z in (1.28,-1.194):
        B(0,2.47,z,5.496,.51,.214,dark)
        B(0,2.18,z,5.12,.119,.107,silver)
    for x in (-2.592,2.592):B(x,2.51,.052,.221,.41,2.33,dark)
    for x in (-1.68,0,1.68):
        B(x,2.49,1.86,1.474,.126,.074,lamp,3)
        B(x,2.186,1.405,.13,.25,.713,gun)
        display(b,B,x,2.052,1.19,1.208)
        B(x,2.098,-1.509,1.512,.65,.502,gun)
        display(b,B,x,1.743,-1.475,.716)
        if hasattr(crew,'_cable'):
            for j in range(-2,3):
                crew._cable(b,(x+j*.121,2.141,1.446),(x+.56+j*.069,2.445,1.87),(.061,-.23,.15+j*.034),.023)
            for j in range(2):
                crew._cable(b,(x-.51+j*.09,1.932,-1.677),(x+.53+j*.061,2.11,-1.761),(-.012,-.059,-.48+j*.061),.043)
            crew.sticker(b,8,x+.63,2.181,2.14,.43,.181,4.5)
            B(x,2.436,2.227,1.273,.061,.29,grey)
            for j in range(8):B(x-.475+.132*j,2.389,2.221,.101,.056,.229,dark)
        for j in (-1,1):
            for k in range(4): B(x+j*(.456+k*.072),1.74,-1.48,.033,.073,.071,lamp if k==2 else silver,3)
    # Acceleration couches with cutout backs, restraints and seat-mounted controls.
    for y in (-3.84,-5.898,-7.956,-10.014):
        for x in (-3.161,-1.86,1.86,3.161):
            B(x,y,-2.345,.605,.593,.59,gun)
            B(x,y,-2.071,.873,.819,.225,pad)
            B(x,y-.358,-1.602,.681,.238,.914,coal)
            B(x,y-.196,-1.587,.614,.174,.719,pad)
            for k in (-1,1):
                B(x+k*.442,y-.33,-1.617,.086,.411,1.517,grey)
                B(x+k*.364,y-.563,-1.371,.081,.118,.547,bronze)
                B(x+k*.476,y,-1.807,.137,.871,.129,grey)
                B(x+k*.47,y+.361,-1.734,.086,.121,.026,red,3)
                b.beam((x+k*.272,y-.094,-1.166),(x+k*.156,y+.278,-1.789),.079,dark,5,.034)
                B(x+k*.476,y+.141,-1.739,.091,.229,.023,coal)
                B(x+k*.445,y-.557,-1.014,.053,.042,.212,bronze)
                B(x+k*.392,y+.012,-2.307,.068,.722,.512,grey)
                B(x+k*.394,y+.381,-2.307,.053,.042,.373,coal)
                B(x+k*.367,y+.421,-2.433,.151,.108,.122,bronze)
                for j in range(4):
                    B(x+k*.435,y-.547,-1.18-j*.087,.062,.061,.039,gun)
            B(x,y+.476,-2.467,.54,.473,.083,grey)
            for j in range(7):B(x+(j-3)*.07,y+.507,-2.413,.035,.292,.025,coal)
            B(x,y-.541,-1.32,.528,.095,.342,gun)
            B(x,y-.594,-1.32,.459,.025,.261,dark)
            if hasattr(crew,'sticker'):
                crew.sticker(b,round(x+3.17)%6,x,y-.609,-1.32,.423,.231,gain=.509)
            for j in range(3):
                B(x-.166+j*.161,y-.498,-1.661,.111,.073,.062,silver)
    # Insulated grab rail along the upper starboard bulkhead. The white suit
    # brakes against its centre span, not against an invisible target.
    for x in (1.836,3.573):
        b.beam((x,2.231,1.973),(x,.819,1.463),.062,grey)
        b.beam((x,.819,1.463),(x,1.71,2.892),.043,gun)
        B(x,.819,1.463,.114,.117,.119,bronze)
        B(x,.751,1.46,.063,.03,.054,coal)
    # Round core with overlapping bias-cut bands, matching the glove contact.
    for j in range(38):
        x=1.797+j*.048
        c=(.568,.447,.328) if j%9!=1 else gun
        for k in range(14):
            def edge(dx,ang,r):
                return (x+dx+.005*sin(ang),.819+r*cos(ang),1.463+r*sin(ang))
            a,beta=k*pi/7.,(k+1)*pi/7.
            for dx,h,r,R,dye in ((0.,.006,.032,.035,bronze),(.006,.048,.035,.032,c)):
                b.quad((edge(dx,a,r),edge(dx,beta,r),edge(h,beta,R),edge(h,a,R)),dye,47)
    for x in (-2.37,-2.19,2.19,2.37):
        for j in range(4):
            B(x,2.136,-.949+.493*j,.073,.065,.137,bronze)
            B(x,2.091,-.949+.493*j,.033,.032,.104,coal)
    for x in (-4.29,4.29):
        for y in (-1.073,2.998,-6.416):
            for j in range(4):
                crew._cable(b,(x+j*.081,y,2.861),(x+j*.081,y+1.65,2.917),(.09,0,-.386+.043*j),.028,coal)
    return np.vstack([b.arrays(),baycraft.dressing()])

def crate(c):
    b,B=build()
    suits.fasteners(b,B)
    B(0,0,0,1.485,1.09,1.105,c)
    for k in (-1,1):
        B(0,0,k*.56,1.536,1.147,.057,gun)
        B(k*.754,0,0,.068,1.151,1.143,grey)
        for j in (-1,1):
            B(k*.734,j*.56,0,.086,.09,1.199,bronze)
            B(k*.431,j*.56,0,.077,.071,1.164,dark)
            B(k*.431,j*.607,.16,.115,.041,.178,silver)
            B(k*.431,j*.633,.16,.063,.017,.101,coal)
            B(k*.431,0,j*.593,.077,1.172,.031,dark)
            B(k*.794,j*.319,0,.043,.041,1.119,gun)
        B(0,k*.562,.202,.42,.052,.162,white)
        B(0,k*.593,.199,.315,.018,.047,coal)
        B(0,k*.55,-.318,.717,.076,.096,gun)
        B(0,k*.61,-.318,.414,.067,.051,silver)
        if hasattr(crew,'sticker'):crew.sticker(b,8,0.,k*.608,.209,.391,.151,4.5,-k)
        for j in range(9):B(k*.79,.064*(j-4),.023,.028,.027,.92,gun)
    return b.arrays()


def rot(x,y,z):
    c,s=cos(x),sin(x)
    d,f=cos(y),sin(y)
    e,g=cos(z),sin(z)
    return np.asarray(((e*d,e*f*s-g*c,e*f*c+g*s),(g*d,g*f*s+e*c,g*f*c-e*s),(-f,d*s,d*c)),'f')

def transform(a,R,center,pivot):
    a[:,:3]=(a[:,:3]-np.asarray(pivot,'f'))@R.T+np.asarray(center,'f')
    a[:,3:6]=a[:,3:6]@R.T
    return a

def seated(kind,t=None):
    """Fit arm, leg and torso chains to the acceleration couch."""
    src,bounds=crew._suit(kind) if t is None else _pressure_kit(kind)
    if len(bounds)!=12:
        return crew._sample(1882,kind,0.,0.,0.,1.,kind,2)
    a=src.copy()
    def joint(n,point,r):
        j,k=bounds[n]
        transform(a[j:k],r,point,(0,0,0))
    sway=duck=0.
    pitch=-.14
    yaw=.34-kind*.37
    reach=0.
    if t is not None:
        phase=t*1.14+kind*3.64
        yaw+=.411*sin(phase*.726)+.107*sin(phase*.293)
        pitch+=.15*sin(phase)
        reach=max(0.,cos(phase*1.58))**4
        # Sequential reaction to the cabin lurch, delayed by one seat.
        k=t-.117*kind
        duck=envelope(k,1167.67,1168.24,.428)+envelope(k,1897.06,1897.51,.37)
        sway=.087*sin(.67*phase)+.13*duck
        pitch-=.282*duck
        yaw+=.43*envelope(k,1168.34,1169.31,.451)
        for mark in (1168.8,1204.9,1219.3,1239.6,1256.1,1276.6,1305.48,1311.,1321.72,1337.75,1385.,1394.66,1760.,1945.6):
            reach=max(reach,W.smooth(1.35-1.47*abs(t-mark)))
    chest=rot(.099-.145*duck,.035*duck,sway)
    hip=_v(0,.002,-1.88)
    joint(0,hip,chest)
    joint(1,hip+chest@_v(0,0,.712),rot(pitch,0,yaw+sway))
    if t is not None:
        for side,n in ((-1,3),(1,8)):
            a0,b0=bounds[n]
            suits.flex(a[a0:b0],side,.55+duck*.32-reach*.35,-.12*reach,side*.41*reach)
    for i,s in enumerate((-1,1)):
        j=2+i*5
        arm=.36-pi+reach*(.662 if s==-1 else .084)
        shoulder=hip+chest@_v(s*.228,.0,.465)
        upper=rot(arm+.121*duck,-.148*s*duck,sway)
        lower=rot(-1.65+reach*(1.35 if s==-1 else .48)+.19*duck,0,.31*s*reach+sway)
        if kind==0 and t is not None:
            # Guide the bundle under the harness with the inside hand.
            carry=1.-W.smooth((t-1900.93)/.484)
            if s>0:
                upper=rot(arm+.097*carry,.133*s*carry,sway)
                lower=rot(-1.65+.227*carry,.097*s*carry,.572*s*carry+sway)
        joint(j,shoulder,upper)
        joint(j+1,shoulder+upper@_v(0,0,.296),lower)
        joint(j+2,(.124*s,.008,-1.88),rot(-1.743,0,0))
        joint(j+3,(.124*s,.41,-1.95),rot(-2.93,0,0))
        joint(j+4,(.124*s,.49,-2.32),rot(-.12,0,0))
    return a

def envelope(t,a,b,r):
    return W.smooth((t-a)/r)*(1.-W.smooth((t-b)/r))

def pose(t,i):
    # Local inertial centres also serve as the tracking targets of the shot cameras.
    if 1892.41<=t<1920.89:
        xyz=_transit(t,i)
        return xyz[:3],rot(*xyz[3:])
    x,y,angle=((-0.77,.168,2.85),(2.06,.987,.05),(-3.12,-1.15,-1.15))[i]
    u=max(0.,min(22.,t-1900.3-.168*i))
    lift=(1.-(1.-min(1.,u*.303))**2)*(1.-W.smooth((u-18.9)/1.85))
    dx=(.73,.84,.35)[i]*sin(u*.189)
    dy=(-1.38,-1.03,.46)[i]+.62*sin(u*.233+i)
    dz=(2.188,3.144,1.593)[i]+.388*sin(u*.441+i)
    x+=dx*lift;y+=dy*lift;z=F+.87+lift*dz
    rx=((-1.068,1.476,.346)[i]+.222*sin(.643*u+i))*lift
    ry=((.34,-.68,1.368)[i]+.35*cos(.326*u+i))*lift
    rz=angle+lift*(.7*sin(u*.36+i)+(.041 if i==0 else .11)*u)
    if t<1897. or t>1921.:
        if i==1:
            visit=max(envelope(t,a,b,r) for a,b,r in ((1304.,1326.,3.6),(1395.,1405.,3.),(1426.,1429.,1.35),(1487.,1499.,2.1),(1534.,1548.,2.36),(1783.,1791.,2.41),(1921.,1934.,2.45),(1939.,1952.,1.96)))
            x-=visit*(1.54+.24*cos(t*.72))
            y-=visit*(3.92+.55*sin(t*.91))
            rz+=visit*(2.07+.7*sin(t*.82))
            rx-=.37*visit*(.5+.5*cos(3.16*t))
        if i==2:
            visit=max(envelope(t,1411.,1438.,3.),envelope(t,1441.,1469.,2.))
            x+=visit*1.29;y+=visit*1.39
            rz+=visit*(.51+.58*sin(t))
        fly=max(envelope(t,a,b,r) for a,b,r in ((1753.,1764.,2.49),(1857.,1874.,2.64),(1886.5,1894.8,2.)))
        if fly:
            z+=fly*(2.21+.68*i+.495*sin(t*.77+i))
            y-=fly*(1.01+.623*sin(t*.84+i))
            x+=.57*fly*sin(t*.4+i)
            rx+=fly*((-.68,2.58,.6)[i]+.773*sin(t*1.52+i))
            ry+=fly*.69*cos(t*.86)
            rz+=fly*(.84*sin(t*.6+i))
        if i==0:
            prone=max(envelope(t,a,b,r) for a,b,r in ((1439.96,1463.,.95),(1492.69,1498.,.94),(1534.95,1539.,1.1),(1921.08,1940.,1.34),(1950.04,1952.,.52)))
            rx+=prone*(1.49+.054*sin(t*3.))
            rz+=prone*(.73+.224*sin(t*1.36))
            z-=.613*prone**2
            y-=1.14*prone
            kneel=W.smooth((t-1954.69)/2.69)
            x+=.623*kneel;y-=kneel*2.58;z-=.267*kneel
            rx-=kneel*(.16+.14*sin(t*1.86))
            rz+=kneel*(.25+.24*sin(t*.74))
    if 1890.63<t<1892.41:
        before=np.asarray((x,y,z,rx,ry,rz))
        xyz=_transit(t,i)
        xyz[3:]-=np.round((xyz[3:]-before[3:])/(2*pi))*2*pi
        xyz=before+(xyz-before)*W.smooth((t-1890.63)/1.78)
        return xyz[:3],rot(*xyz[3:])
    return W.V(x,y,z),rot(rx,ry,rz)

def floaters(t):
    actors=[]
    for i in range(3):
        p,r=pose(t,i)
        if 1891.45<=t<1920.66:
            actors.append(_flight_body(t,i,p,r))
            continue
        job=0 if i==1 or (i==0 and 1977.<t) else 2
        a=crew._sample(t,8+i,0.,0.,0.,1.,i,job)
        if i==0 and 1954.69<t:
            # Fold the legs under the kneeling observer, keeping the thigh and boot rigid.
            k=W.smooth((t-1954.69)/2.69)
            _,bounds=crew._suit(i)
            for j,s in enumerate((-1,1)):
                n=4+5*j
                aa,bb=bounds[n][0],bounds[n+2][1]
                hip=np.array((.105*s,0,.87))
                knee=np.array((.139*s,.075,.467))
                d=rot(1.23*k,0,0)
                pivot=hip+d@(knee-hip)
                transform(a[aa:bb],d,hip,hip)
                transform(a[bounds[n+1][0]:bb],rot(-1.53*k,0,0),pivot,pivot)
        transform(a,r,p,(0,0,.87))
        if (t<1749. or t>1922.) and i!=2:
            floor_z=a[:,2].min()
            if floor_z<F+.21:a[:,2]+=F+.006-floor_z
        actors.append(a)
    return actors

def flowers():
    b,B=build()
    for i in range(14):
        a=i*2.39996
        r=.039*i**.5
        h=.173-.45*r
        x=r*cos(a);y=r*sin(a)
        b.beam((-.23*x,-.23*y,-.215),(x,y,h),.008,(.052,.132,.024))
        b.beam((.45*x,.45*y,.019),(1.27*x,1.27*y,h-.037),.038,(.079,.226,.037),5,.006)
        # Spiral buds open from the dark calyx, with overlapping flared lips.
        for j in range(10):
            u=j*2.39996+a
            r0=.007+.0035*j
            tone=((.716,.016,.019),(.523,.006,.015),(.949,.055,.041))[(i+j)%3]
            for k in range(4):
                def petal(arc,tip):
                    f=(arc-2)*.48
                    rad=r0*(.41+.69*tip-.18*f*f)
                    z=h-.014+tip*(.051-.00165*j-.014*f*f)
                    return (x+rad*cos(u+f),y+rad*sin(u+f),z)
                b.quad((petal(k,0),petal(k+1,0),petal(k+1,1),petal(k,1)),tone,69)
    b.shape([(.051,-.161),(.033,-.071,bronze,5),(.121,.04,(.725,.539,.31),5)],12)
    b.ring(.041,-.088,.009,.024,(.701,.036,.012),5,14)
    return b.arrays()

def flower_pose(t):
    lift=W.smooth((t-1900.93)/4.16)
    fall=W.smooth((t-1919.67)/2.68)
    collect=W.smooth((t-1980.48)/2.46)
    p=W.V(1.849,-3.515,-1.514)+lift*W.V(-1.659,-.041,2.016)
    jolt=envelope(t,1167.76,1168.26,.377)
    p+=(1.-lift)*W.V(.041*jolt,-.05*jolt,-.068*jolt)
    p+=lift*(1.-fall)*W.V(.41*sin(t*.51)-.681,.64*sin(.272*t),.314*sin(.355*t)-.623)
    p+=fall*W.V(-.184,.46,-3.009)+collect*W.V(-.078,.219,.742)
    return p,rot(.28-.196*jolt+lift*(1.-fall)*sin(t*.52)+fall*(1.28-.96*collect),-.271+.34*lift,.17+lift*(1.-fall)*sin(.36*t))

class Flakes:
    def __init__(self,n=1696):
        # Broken laminate, foil and a scatter of torn red petals from the aisle.
        rng=np.random.default_rng(1309)
        self.q=q=rng.random((n,10),dtype='f')
        p=np.empty((n,6,12),'f')
        p.fill(0.)
        p[:,:,9]=3
        self.v=p
    def sample(self,t):
        dt=t-1897.16
        q=self.q
        u=(dt-q[:,1]*.32).clip(0.,23.916)
        fall=((u-21.85)/2.066).clip(0.,1.)
        slide=np.log1p(u*3.21)
        u=u*(1.-fall)+23.916*fall
        x=-1.641+slide*(q[:,2]*2.036-.691)
        y=2.38-slide*(2.171*q[:,3]+.177)
        z=(.27+slide*(q[:,4]-.502)*1.456).clip(-2.53,2.71)
        z=z*(1.-fall**2)+(F+.019)*fall**2
        p=np.stack((x,y,z),1)
        a=q[:,5]*6.28+slide*q[:,6]*5.18
        b=q[:,7]*3.14+u*q[:,8]*2.
        b*=1.-fall
        sa,ca,sb,cb=np.sin(a),np.cos(a),np.sin(b),np.cos(b)
        r=(.0048+.023*q[:,9]**2)*(u>0.)
        dx=np.stack((ca*r,sa*r,r*0.),1)
        dy=np.stack((-sa*cb*r,ca*cb*r,sb*r),1)*.7
        v=self.v
        v[:,0,:3]=p-dx
        v[:,1,:3]=p+dy
        v[:,2,:3]=p+dx
        v[:,3,:3]=p-dx
        v[:,4,:3]=p+dx
        v[:,5,:3]=p-dy*.72
        v[:,:,3:6]=np.stack((-sa*sb,ca*sb,-cb),1)[:,None,:]
        color=np.maximum(.048,.64+.46*np.sin(a*2.7)+.34*cb)
        color+=np.exp(-u*3.)*1.39
        color*=.39+.293*q[:,7]
        color=np.where(q[:,0]<.101,.67*color,color)
        v[:,:,6:9]=np.where((q[:,0]<.101)[:,None],(.873,.032,.017),(.643,.697,.694))[:,None,:]*color[:,None,None]
        return v.reshape(-1,12)

class Bay:
    def __init__(self):
        # Lazily allocate graphics resources once an observer reaches this car.
        self.set=None
        self.last=None
        self.live=None
    def prepare(self):
        self.set=gl.Mesh(cabin())
        self.fixed=[]
        self.boxes=[]
        for i,c in enumerate((bronze,grey,(.226,.203,.128))):
            self.boxes.append(crate(c))
        pallets=[gl.Mesh(c) for c in self.boxes]
        for s in (-1,1):
            for j in range(4):
                for k in range(3 if j!=2 else 2):
                    self.fixed.append((pallets[(j+k*s)%3],W.V(s*4.02,4.49+1.534*j,-2.031+1.205*k),0.))
            for j in range(2):
                for k in range(2 if j else 1):
                    self.fixed.append((pallets[(s+j+k)%3],W.V(s*(.826+1.61*j),8.65,-2.03+1.205*k),0.))
        riders=[gl.Mesh(seated(i)) for i in range(3)]
        self.flowers=flowers()
        self.front=[]
        for j,y in enumerate((-3.84,-5.898,-7.956,-10.014)):
            for i,x in enumerate((-3.161,-1.86,1.86,3.161)):
                if (i+2*j)%5!=1:
                    if j==0 and i in (2,3):self.front.append(((i+j+1)%3,W.V(x,y,0)))
                    else:self.fixed.append((riders[(i+j+1)%3],W.V(x,y,0),0.))
        self.flakes=Flakes()
        self.petals=baycraft.Petals()
        self.laminate=Laminate()
    def draw(self,draw,t,eye):
        if np.linalg.norm(eye-W.P2)>21.:return
        if self.set is None:self.prepare()
        draw(self.set,W.P2,0.)
        for mesh,p,a in self.fixed:draw(mesh,W.P2+p,a)
        if t!=self.last:
            components=floaters(t)
            if 1672.83<=t<1678.4:
                components.extend(_aft_reach(t))
            p,r=flower_pose(t)
            components.append(transform(self.flowers.copy(),r,p,(0,0,0)))
            for kind,p in self.front:
                rider=seated(kind,t)
                rider[:,:3]+=p
                components.append(rider)
            for i in range(2):
                u=max(0.,min(21.3,t-1900.3-.21*i))
                lift=(1.-(1.-min(1.,u*.182))**2)*(1.-W.smooth((u-18.1)/2.9))
                p=(-1.141+2.413*i+.21*sin(u*.492)*lift,5.313+.576*i+.743*lift*sin(u*.337+i),-2.023+lift*(2.23+.71*i+.52*sin(u*.416)))
                R=rot(lift*(.3+i*.227+u*.14),lift*(.41-.14*u),.137+lift*u*.154)
                components.append(transform(self.boxes[i].copy(),R,p,(0,0,0)))
            if t>1897.16:components.append(self.flakes.sample(t))
            if t>1901.45:components.append(self.petals.sample(t))
            if 1897.12<t<1921.65:components.append(self.laminate.sample(t))
            if t>1912.41:components.append(_lost_coupler(t))
            a=np.ascontiguousarray(np.vstack(components),dtype='f')
            if self.live is None:self.live=gl.Mesh(a)
            else:
                self.live.radius=None
                gl.BindBuffer(34962,self.live.buf)
                gl.BufferData(34962,a.nbytes,gl.pointer(a),35040)
                self.live.n=len(a)
            self.last=t
        draw(self.live,W.P2,0.)

def camera(t):
    if 1895.92<=t<1915.67:return _coverage(t)
    d=t-1900.3
    lift=W.smooth((d+.16)/3.35)*(1.-W.smooth((d-18.76)/2.13))
    shock=max(0.,1.-abs(d)*.62)
    if 1895.74<t<1899.62:
        u=t-1895.74
        eye=(-3.83+.331*u,-1.35+.16*u,-.03)
        target=(-1.51,2.41,.216)
        lens=791.
    elif 1902.15<=t<1905.23 or 1924.25<t<1929.5 or (t<1895. and (t-1848.)%22<6.):
        u=sin(.68*t)
        eye=(.96+.39*u,1.248,.133+.113*u)
        target=(-.527,-5.271,-1.234+.267*lift)
        lens=492.
    elif (t>1929.5 or t<1887.) and (t-1832.)%19.<5.:
        u=cos(.57*t)
        eye=(-2.121+.36*u,1.838,.257)
        target=(1.038,6.22,-1.11)
        lens=628.
    elif (t>1929.5 or t<1895.) and (t-1833.)%19.<10.:
        u=sin(.397*t)
        eye=(-2.231+.278*u,-2.826,-1.014+.093*u)
        target=(-.873,.282,-1.442)
        lens=681.
    elif 1911.53<t<1916.53:
        u=t-1911.53
        eye=(.153+.277*u,-3.397,.86+.098*sin(u))
        target=(2.06+.84*sin((d-.168)*.189),-.043+.62*sin((d-.168)*.233+1.),1.364+.388*sin((d-.168)*.441+1.))
        lens=749.
    else:
        u=t-1899.62
        eye=(.19+.72*sin(.139*u)*lift,-8.527+.687*lift*cos(.273*u),-.261+1.483*lift+.098*cos(.277*t))
        target=(-.17,.291,-1.011+1.051*lift)
        lens=634.+41.*cos(.31*u)
    view=W.look(W.P2+np.asarray(eye)+shock*W.V(.083*sin(d*67),.081*cos(d*33),.122*sin(d*42)),W.P2+np.asarray(target),lens)
    p,v,r,q,f=view
    a=.308*lift*cos(1.17-.183*d)+shock*.047*sin(51.*d)
    return p,v,r*cos(a)+q*sin(a),q*cos(a)-r*sin(a),f


def shader(source):
    """Track local lighting in the moving SEV-02 frame without affecting the exterior."""
    code=r"""
    if(interior>.5 && abs(pos.y+103.)<12. && abs(pos.x)<8.){
        vec3 L=pos+vec3(0,103,0);
        vec3 refl=reflect(-v,n);
        float lx=abs(L.x);
        float shatter=exp(-3.7*abs(time-1897.31));
        float burst=exp(-2.33*abs(time-1900.5));
        float eventT=smoothstep(1897.22,1899.2,time)*(1.-smoothstep(1920.1,1924.2,time));
        float emergency=eventT*smoothstep(.37,.85,sin((time-1900.)*7.5));
        float drift=smoothstep(1895.8,1897.1,time)*(1.-smoothstep(1916.6,1919.3,time));
        if(mat==6.5){
            vec2 crt=uv*4096.;
            float refresh=exp(-sq(16.*(fract(crt.y*.0043-time*.22)-.5)));
            c=pow(texture(livery,uv).rgb,vec3(2.2))*color*(.869+.117*refresh);
            c+=vec3(.002,.008,.012)+vec3(.013,.033,.047)*pow(fres,3.);
            c+=vec3(.197,.026,.007)*emergency*smoothstep(.46,.498,abs(fract((crt.y-2820.)/350.)-.5));
        }else if(mat==4.5){
            c=pow(texture(livery,uv).rgb,vec3(2.2))*color*(.47+.57*sat(n.z));
        }else if(mat==1.){
            // The lower window and upper light banks resolve separately in the visor.
            vec3 roof=L+refl*(3.13-L.z)/max(.02,refl.z);
            vec3 wall=L+refl*(2.35-L.y)/max(.02,refl.y);
            float bar=smoothstep(.08,.21,refl.z)*(1.-smoothstep(.09,.346,abs(abs(roof.x)-2.91)));
            bar*=smoothstep(.048,.17,abs(fract(roof.y/1.92)-.5));
            float panel=smoothstep(.1,.41,refl.y)*(1.-smoothstep(.22,.47,abs(wall.z-1.27)));
            panel*=(1.-smoothstep(.34,.49,abs(fract(wall.x/1.68)-.5)));
            float light=pow(sat(dot(refl,normalize(vec3(.23,-.541,.819)))),29.);
            float grit=.94+.06*n3(L*135.);
            c=vec3(.005,.016,.022)*(.72+.61*refl.z);
            c+=grit*(bar*vec3(.74,.529,.286)+panel*vec3(.074,.193,.311)+light*vec3(.384,.238,.107));
            c+=vec3(.513,.606,.692)*pow(fres,3.1)+vec3(.11,.021,.003)*emergency*sat(refl.x);
        }else if(mat==3.){
            if(L.z>2.4)c*=.82-.68*burst-.16*emergency;
            if(c.r>1.8 && c.g<.3)c*=.21+1.8*emergency;
        }else if(abs(mat-5.83)<.001){
            vec2 m=abs(uv-.5);
            float chip=n2(uv*7.2+color.rr*31.);
            float margin=min(.5-max(m.x,m.y),.739+color.r*.169-m.x-m.y)-chip*.058;
            // Taper sub-centimetre chips as they cross the near focus limit.
            margin-=.52*(1.-smoothstep(.11,.382,depth));
            if(margin<.0)discard;
            float edge=1.-smoothstep(.001,.047,margin);
            float glint=pow(abs(dot(refl,normalize(vec3(.37,.69,.62)))),37.);
            float reflection=pow(abs(dot(refl,normalize(vec3(.117,-.4,.899)))),15.);
            c=vec3(.012,.011,.009)+vec3(1.,.796,.591)*(edge*.128+glint*4.21+reflection*.573);
            c+=vec3(.476,.413,.396)*pow(fres,3.)+color*.46*glint;
            float catchLight=pow(abs(dot(refl,normalize(vec3(-.78,.49,.56)))),9.);
            float outer=1.-smoothstep(.003,.014,margin);
            c+=vec3(1.,.818,.659)*(catchLight*(.327+burst)+outer*(.241+.31*burst));
            if(color.g<.05)c=color*(.129+abs(n.z)*.53)+.193*c*glint;
            else {
                // Darker core below the polished chipped rim.
                float rimFilm=1.-smoothstep(.006,.032,margin);
                c*=.39+.51*rimFilm+.28*glint;
                c+=color*(.023+.074*chip+.179*reflection);
            }
        }else{
            float occ=1.-.45*exp(-2.*abs(5.324-lx))-.36*exp(-2.2*abs(3.11-L.z));
            float lamps=exp(-sq((lx-2.85)*.89));
            float lit=.37+.53*lamps+.23*sin(.84*L.y+1.87)*sin(.96*L.x);
            float heat=.34+.66*exp(-.53*abs(2.5-L.y));
            float lightOcclusion=.93-.45*exp(-1.27*abs(2.45-L.y))*smoothstep(1.58,3.14,lx);
            vec3 amber=vec3(1.,.65,.324);
            vec3 lampPos=vec3(sign(L.x)*2.91,1.92*(floor(L.y/1.92)+.5),3.1);
            vec3 delta=lampPos-L;
            float ln=sat(dot(n,normalize(delta)));
            float cone=ln*(1.13+lamps*2.4)/(1.+.17*dot(delta,delta));
            c*=vec3(1.14,.978,.815)*occ*lightOcclusion*(.66+lit*.317);
            if(mat!=6.5 && mat!=1.){
                c+=color*amber*(.154*heat+.67*cone)*occ*(.93-.52*emergency);
                float rim=sat(dot(n,normalize(vec3(-.48,.67,.11))));
                c+=color*vec3(.27,.57,.85)*.144*rim*rim;
                float mark=exp(-sq((lx-4.3)*.903)-sq((L.z-.81)*1.31)-sq((L.y-2.4)*.56));
                c+=vec3(.51,.017,.003)*mark*(.21+1.17*emergency);
                vec3 front=vec3(-1.61,2.37,.34)-L;
                c+=amber*(.16+color)*(.22+sat(dot(n,normalize(front))))*(3.71*shatter+4.61*burst)/(1.+dot(front,front)*.55);
                if(drift>0.){
                    float key=pow(sat(dot(n,normalize(vec3(-.596,-.623,.578)))),1.43);
                    float back=pow(sat(dot(n,normalize(vec3(.74,.386,.586)))),1.61);
                    float shaft=exp(-.13*sq(L.y+.45)-.17*sq(L.z-.541));
                    float facing=clamp(1.-abs(dot(v,n)),.0,1.);
                    float falloff=.417+.264*shaft;
                    c*=mix(vec3(1.),vec3(1.028,.944,.879)*falloff,drift);
                    c+=color*shaft*drift*(vec3(.938,.583,.339)*key+vec3(.546,.712,.886)*back*.247);
                    c+=vec3(.31,.207,.133)*pow(facing,2.64)*shaft*key*drift;
                    if(abs(mat-5.57)<.001){
                        vec3 pc=floor(vec3(uv.x,uv.y,uv.x-.7*uv.y)*75.)*.34;
                        float fleck=n3(pc*.64)+.61*n3(pc*2.37);
                        c*=mix(vec3(.613,.597,.569),vec3(1.46,1.48,1.42),smoothstep(.668,.881,fleck));
                    }
                }
                vec3 hit=L+refl*((3.16-L.z)/max(.04,refl.z));
                float streak=exp(-sq((abs(hit.x)-2.91)*2.95));
                c+=amber*.115*streak*smoothstep(.025,.48,refl.z);
                if(L.z<-2.57 && n.z>.65){
                    // Contact shadows under the seats, partition, pallets and standing crew.
                    float f=abs(mod(L.y+3.84+1.029,2.058)-1.029);
                    float a=min(abs(lx-1.86),abs(lx-3.161));
                    float seats=exp(-1.59*a*a-1.85*f*f)*(1.-smoothstep(-3.89,-2.71,L.y));
                    float stow=smoothstep(2.77,3.62,lx)*smoothstep(3.17,4.55,L.y);
                    float aisle=exp(-2.87*abs(L.y-2.64))*smoothstep(-3.71,-2.93,-lx);
                    vec2 xy=L.xy;
                    float persons=exp(-4.*dot(xy+vec2(.765,-.137),xy+vec2(.765,-.137)))
                          + exp(-4.*dot(xy-vec2(2.03,.975),xy-vec2(2.03,.975)))
                          + exp(-4.*dot(xy+vec2(3.12,1.14),xy+vec2(3.12,1.14)));
                    c*=max(.13,1.-.74*seats-.61*stow-.84*aisle-.74*persons*(1.-eventT));
                }
            }
        }
    }
    """
    code+=r"""
    if(interior>.5 && abs(pos.y+103.)<12. && pos.y+103.>3.95 && mat!=3. && mat!=6.5){
        float localT=time-1675.333333;
        float on=smoothstep(-1.4,-.46,localT)*(1.-smoothstep(1.64,2.42,localT));
        float crossfade=smoothstep(3.97,4.9,pos.y+103.);
        float glint=exp(-sq((localT-.752)*11.));
        vec3 key=normalize(vec3(.79,.027,.576));
        vec3 blue=vec3(.246,.329,.42)*(.58+.37*max(0.,n.z));
        float pool=exp(-sq((pos.y+97.34)*.694)-sq(pos.x*.72));
        float sheen=pow(max(dot(reflect(-v,n),key),.0),16.);
        vec3 a=c*blue+color*vec3(.383,.448,.561)*max(.0,dot(n,key))*(.17+.55*pool);
        a+=vec3(.981,.849,.724)*(.31+1.79*glint)*pool*color*pow(max(.0,n.x),2.);
        a+=vec3(.139,.194,.238)*sheen;
        c=mix(c,a,on*crossfade);
    }
    """
    return source.replace('result=vec4(c,depth);',code+suits.shader()+suits.treatment()+baycraft.shader()+'\n result=vec4(c,depth);')


# Shot numbers use the zero-based index of the 24 fps edit list in shots.json.
# Each line is a setup group; a camera lives in local car coordinates.
_SETUPS={
    'row':(11,26,37,40,50,55,58,73,79,115,139,293,315,364,405,423,425,433),
    'reverse':(29,30,49,84,107,116,133,155,157,188,292,314,420,432),
    'pilot':(13,51,54,59,72,74,77,78,80,82,86,88,105,114,119,126,127,130,136,141,145,152,185,207,209,215,275,277,319,322,330,361,375,395,399,402,404,409,412,416),
    'pair':(18,25,27,31,110,124,140,143,155,165,178,179,180,181,183,184,206,212,213,217,312,313,335,363,392),
    'rose':(39,42,44,46,81,85,400,429,430),
    'buckle':(24,41,56,69,70,75,83,87,91,92,120,129,135,320,332,370,411,413,414),
    'rider':(23,38,43,45,47,48,71,76,108,122,123,125,138,333,360,419),
    'panel':(17,20,52,53,57,89,90,106,109,117,132,368,376),
    'freight':(19,111,112,148,214,216,311,365,393),
    'orange':(16,113,146,147,149,150,151,153,154,156,159,161,163,186,211,323,366,367,369,371,372),
    'low':(118,131,142,158,160,162,164,182,187,208,210,394,396,397,398,401,403,406,407,408,417,418,427,428),
    'tracking':(121,128,134,137,144,177,321,324,329,362,374,377,378,389,390,410,415,421,422,424,426,434,451)
}
_SHOT={k:name for name,keys in _SETUPS.items() for k in keys}

def framing(t,k,elapsed):
    """Coverage for the shot-by-shot edit. The separate camera() still drives the reel."""
    if k==9:
        return W.look(W.P2+_v(.112+.092*elapsed,-1.662,-1.112-.036*elapsed),
                      W.P2+_v(2.231,-4.337,-1.289),1354.)
    if k==277:return _aft_camera(t)
    if 1895.74<=t<1915.67:
        return camera(t)
    setup=_SHOT.get(k,'tracking')
    a=elapsed
    phase=k*2.39996323
    slide=.133*sin(phase+a*.621)
    truck=.184*sin(phase*.39+a*.412)
    sign=1 if k%2 else -1
    bank=.011*sin(a*.42+phase)
    lens=634.
    def focus(i,height):
        p,R=pose(t,i)
        return p+R@W.V(0.,.027,height)
    if setup=='row':
        if k in (26,37,40,50,73,293,425):
            eye=(.127+slide,-4.674+truck,-1.062+slide)
            target=(sign*2.04,-5.773,-1.292)
            lens=612.+(k%3)*69
        elif k in (405,423):
            eye=(slide,.953+truck,-2.454 if k==405 else -.94)
            target=(.12,-7.337,-1.446)
            lens=542.
        else:
            eye=(sign*(1.036+slide),1.227+truck,.643+.671*sin(phase))
            target=(sign*.66,-5.791+slide,-1.501)
            lens=512.+(k%4)*43.
        if k==364:bank=1.39+.368*a
        if k==30:bank+=.048*sin(16.*a)
    elif setup=='reverse':
        eye=(.33*sign+slide,3.32+truck,.094+.227*cos(phase))
        target=(sign*1.627,-4.392,-1.282)
        lens=511.+(k%5)*81.+18.*a
        if k in (133,155,188,292,314):
            eye=(slide,-5.372+truck,-.39+.175*sin(a))
            target=(.16,2.521,-.118)
            lens=549.+(k%3)*104.
    elif setup=='rose':
        p,_=flower_pose(t)
        if t<1897.:
            eye=(1.86+sign*(.67+slide),-2.275+truck,-1.063+slide)
            target=p+W.V(.024,0,.207 if k in (39,44,81,85) else .064)
            lens=923.+(k%4)*123.
        else:
            eye=p+W.V(.612+slide,-.894+truck,.434 if k==400 else .846)
            target=p+W.V(0.,.012,.041 if k==400 else .218)
            lens=1271. if k==400 else 683.
    elif setup in ('rider','buckle'):
        x=3.161 if k in (41,43,47,48,56,69,70,76,83,87,91,108,120,123,129,135,138,320,332,333,370) else 1.86
        z=-1.49 if setup=='buckle' else -1.178
        target=(x,-3.722,z)
        eye=(x+sign*(.424+slide),-2.748+truck,-1.09+.146*sin(phase+.86*a))
        lens=1366.+(k%4)*74. if setup=='buckle' else 962.+(k%4)*79.
        if k in (23,76,138,333):
            eye=(-1.694+slide,-2.446+truck,-1.217)
            target=(-3.161,-3.67,-1.169)
            lens=1048.
    elif setup=='panel':
        x=(-1.68,0.,1.68)[k%3]
        if k in (52,57,89,132,368,376):
            eye=(1.171+slide,.72+truck,-1.222)
            target=(1.756,1.674,-1.465)
            lens=941.
        elif k==53:
            eye=(1.068+slide,-2.785,-1.458)
            target=(1.384,-3.479,-1.734)
            lens=1557.
        else:
            eye=(x+slide+sign*.347,.879+truck,1.046+slide)
            target=(x,1.976,1.18)
            lens=896.+(k%3)*85.
    elif setup=='freight':
        if k in (311,393):
            eye=(.154+slide,3.596+truck,2.64)
            target=(.576,6.359,-1.267)
            lens=437.
        elif k in (111,112,19):
            eye=((-1.991 if k==111 else -.437)+slide,3.772+truck,-.961)
            target=(-1.134,5.199,-1.925)
            lens=914.
        else:
            eye=(.49*sign+slide,9.829+truck,.912)
            target=(-1.11*sign,4.736,-1.282)
            lens=561.
    elif setup=='pair':
        p0=focus(0,.36)
        p1=focus(1,.36)
        target=(p0+p1)*.5
        if k in (217,312,335,392):
            eye=(slide,-2.96+truck,2.449)
            lens=536.
        elif k%3==0:
            eye=(2.913+slide,-2.573+truck,.494+.65*sin(phase))
            lens=564.
        elif k%3==1:
            eye=(-2.703+slide,-2.786+truck,-.421+truck)
            lens=663.
        else:
            eye=(.04+slide,-5.965+truck,-.633+.286*sin(a))
            lens=591.+43.*cos(phase)
        bank+=.073*sin(phase+.844*a)
    elif setup=='low':
        p=focus(0,.386)
        if k in (118,406,407,427):
            eye=(.96*sign+slide,-3.884+truck,-2.391)
            target=(.119,-2.839,-2.324)
            lens=837.
        elif k in (397,401,403,418):
            eye=(p[0]-.937+slide,p[1]+1.102+truck,-2.114+slide)
            target=p
            lens=752.+(k%4)*63
        elif k%3==0:
            eye=(p[0]+.626+slide,p[1]-1.163+truck,-.663)
            target=p
            lens=769.
        else:
            eye=(p[0]+sign*1.453+slide,p[1]-.676+truck,-2.292+slide)
            target=p
            lens=868.+(k%5)*57
    else:
        i=1 if setup=='pilot' else (2 if setup=='orange' else 0)
        if k in (377,378):i=1
        h=.37 if k in (144,151,186,277,321,324,329,362,371,390,410,421) else .592
        p=focus(i,h)
        target=p
        if i==1:
            if k in (13,51,59,119,126,275):
                eye=p+W.V(-.956+slide,-1.127+truck,.369)
                lens=697.
            elif k in (319,322,361,375,378):
                eye=p+W.V(-.706+slide,-2.315+truck,-.426+slide)
                lens=711.
                bank+=.373*sin(.86*a+phase)
            else:
                # Workstation is on +Y. Approach the operator's face from the inner aisle.
                if p[1]>.3:eye=(p[0]-1.413+slide,1.416+truck,p[2]+.24*sin(phase))
                else:eye=(p[0]-1.293+slide,p[1]+sign*.949+truck,p[2]+.291*sin(phase))
                lens=767.+(k%5)*100.
        elif i==2:
            eye=p+W.V(1.248+slide,sign*.923+truck,.43*sin(phase+.218*a))
            lens=732.+(k%4)*103.
        else:
            eye=p+W.V(sign*(.913+slide),-1.43+truck,.246+.52*sin(phase))
            lens=802.+(k%4)*89.
            if k in (324,362,374,390):bank+=.321+.167*a
            if k in (422,424,434,451):
                eye=p+W.V(.748*sign+slide,-1.978+truck,1.019)
                lens=657.
    p,d,r,q,f=W.look(W.P2+np.asarray(eye),W.P2+np.asarray(target),lens)
    return p,d,r*cos(bank)+q*sin(bank),q*cos(bank)-r*sin(bank),f


# Transit through the observation frame. Each knot stores the pelvis followed by
# unwrapped roll, pitch and yaw. A monotone cubic keeps clearances at the sills.
from functools import lru_cache
_DRIFT=(
    ((1891.,-.92,-.87,.42,-.72,.46,3.31),
     (1893.4,-1.39,.73,-.105,-1.41,.05,3.19),
     (1895.68,-1.43,3.19,-.047,-1.56,.062,3.14),
     (1896.86,-1.46,3.776,-.08,-1.57,.084,3.14),
     (1899.19,-1.43,2.87,-.07,-1.53,-.116,3.18),
     (1900.92,-1.164,1.71,-.072,-1.59,-.028,3.13),
     (1902.,-1.034,.382,.132,-1.539,-.092,3.238),
     (1904.34,-.675,-1.541,.116,-1.384,-.147,3.32),
     (1907.63,-.314,-2.185,.24,-1.069,-.212,3.23),
     (1908.62,-.243,-2.389,.321,-1.278,-.133,3.16),
     (1909.77,-.157,-2.482,.219,-1.027,.032,2.86),
     (1912.53,.239,-2.792,.378,-1.39,.331,2.093),
     (1914.18,.511,-2.695,.496,-1.388,.618,1.737),
     (1916.73,.83,-2.214,.193,-1.205,.193,2.41),
     (1919.11,-.549,-1.691,.62,-.842,-.107,2.98),
     (1920.89,-.77,.168,-1.78,0.,0.,2.85)),
    ((1891.,2.281,-.428,1.418,2.494,.42,.37),
     (1896.63,1.69,.814,-.106,1.92,-.4,.791),
     (1899.63,.348,3.368,-.057,1.617,-.285,.277),
     (1900.48,.188,2.967,-.075,1.603,-.226,.211),
     (1901.62,-.081,1.329,.438,1.575,-.172,.081),
     (1902.88,-.238,-.612,.841,1.547,-.143,-.133),
     (1904.66,.33,-1.58,1.284,1.162,.18,.161),
     (1907.62,2.113,-1.883,1.694,1.394,.41,1.283),
     (1909.49,2.571,-1.61,1.91,1.959,.384,1.624),
     (1910.71,2.969,-1.291,1.624,3.395,.783,1.336),
     (1911.56,3.019,-.923,1.733,4.121,.612,.822),
     (1912.83,2.841,-.495,1.824,4.755,.272,.157),
     (1913.73,2.696,-.158,1.789,4.766,.069,.016),
     (1914.18,2.69,-.098,1.761,4.708,.019,.004),
     (1914.59,2.701,-.052,1.817,4.739,.009,.018),
     (1914.86,2.69,-.093,1.829,4.788,.029,.0),
     (1915.14,2.643,-.33,1.966,5.19,.113,-.316),
     (1916.56,2.24,-1.303,1.325,5.027,.214,-.643),
     (1919.11,1.938,-.519,1.219,5.347,.032,-.174),
     (1920.89,2.06,.987,-1.78,2*pi,0.,.05)),
    ((1891.,-3.118,-1.032,.271,.191,.013,-1.461),
     (1896.84,-2.841,-.792,-.307,.146,-.133,-1.606),
     (1900.52,-2.963,-1.364,-.56,.238,.174,-2.261),
     (1903.73,-2.73,-1.86,.028,.052,.151,-2.858),
     (1905.62,-2.59,-1.692,.191,-.13,.137,-2.801),
     (1906.69,-2.48,-1.374,.299,.108,-.196,-2.998),
     (1907.46,-2.391,-1.17,.431,.046,-.319,-2.769),
     (1909.14,-2.239,-.812,.592,.246,-.184,-2.394),
     (1910.31,-1.906,-.724,.824,.47,.927,-1.643),
     (1911.38,-1.273,-.912,1.046,1.013,1.169,-1.127),
     (1912.06,-.916,-1.104,1.193,1.237,.914,-.726),
     (1913.63,-.578,-1.217,1.649,1.414,1.254,-.167),
     (1914.93,-.329,-1.37,1.736,1.657,1.027,-.881),
     (1916.43,-.896,-1.62,1.539,1.34,.615,-1.44),
     (1918.9,-2.745,-.718,-.024,.449,.361,-1.129),
     (1920.89,-3.12,-1.15,-1.78,0.,0.,-1.15))
)

@lru_cache(maxsize=3)
def _curve(i):
    p=np.array(_DRIFT[i])
    m=np.diff(p[:,1:],axis=0)/np.diff(p[:,0,None],axis=0)
    a,b=m[:-1],m[1:]
    d=np.zeros_like(p[:,1:])
    np.divide(2.*a*b,a+b,where=a*b>0,out=d[1:-1])
    return p,d

def _transit(t,i):
    path,m=_curve(i)
    j=max(0,min(len(path)-2,path[:,0].searchsorted(t)-1))
    h=path[j+1,0]-path[j,0]
    u=max(0.,min(1.,(t-path[j,0])/h))
    v=(1.-W.smooth(u))*path[j,1:]+W.smooth(u)*path[j+1,1:]
    return v+h*u*(1.-u)*((1.-u)*m[j]-u*m[j+1])

def _v(x,y,z):
    return np.array((x,y,z),dtype='f')

@lru_cache(maxsize=3)
def _pressure_kit(i):
    """Per-bone sleeve and strap meshes. Each can be re-used while seeking."""
    from meshbank import archive
    stored=archive().get(f"kit{i}")
    if stored is not None:return stored
    a,bounds=crew._suit(i)
    out=[]
    for k,(aa,bb) in enumerate(bounds):
        src=a[aa:bb].copy()
        b,B=build()
        s=1 if k>=7 else -1
        part=(k-2)%5 if k>=2 else -1
        cloth=((.255,.223,.187),(.867,.827,.718),(.387,.394,.349))[i]
        seam=((.073,.048,.034),(.49,.458,.384),(.166,.174,.182))[i]
        if k!=1:
            fabric=src[:,9]==5.5
            src[fabric,6:9]=np.asarray(cloth)*(.84+.42*src[fabric,6:9])
            if i==2:src[fabric,9]=5.57
            if i==1:
                light=(src[:,9]==5.) & (src[:,6]<.3)
                src[light,6:9]=src[light,6:9]*.49+_v(.32,.294,.259)
        if k==0:
            for q in (-1,1):
                b.beam((q*.174,.141,.467),(q*.121,.138,.13),.037,seam,5,.017)
                for j in range(5):
                    B(q*(.136+.006*j),.167,.183+.041*j,.044,.019,.009,bronze if j==3 else grey)
                if i==0:
                    b.beam((q*.181,-.203,.464),(q*.235,-.182,.551),.069,grey,5,.079)
                    b.beam((q*.235,-.182,.551),(q*.261,-.034,.515),.068,silver,5,.063)
                    b.beam((q*.261,-.034,.515),(q*.237,.021,.459),.066,gun)
                    for j in range(3):
                        crew._cable(b,(q*.189,-.194,.42-j*.023),(q*.225,-.013,.242),(.07,-.108-j*.018,.002),.011,(bronze,coal,gun)[j])
        if part in (0,1,2,3):
            length=(.296,.237,.406,.377)[part]
            starts=(.089,.072,.099,.083)[part]
            ends=(.067,.058,.081,.066)[part]
            center=(.21,.126,.317,.186)[part]
            radius=starts+(ends-starts)*center/length
            # The pressure fabric gathers on the compression side of each joint.
            rings=[(center-.047,radius*.941,radius*.942)]
            for j in range(10):
                r=radius*(1.07+.072*sin(3.43*j+.87*i)+.037*cos(1.2*j))
                rings.append((center-.043+j*.0097,r,r*.97,cloth if j%4 else seam,5.57 if i==2 else 5.5))
            crew._lathe(b,rings,14)
            if part==0:
                B(s*.103,0.,.104,.014,.114,.047,(.038,.188,.259))
                B(s*.114,.002,.101,.012,.048,.022,(.64,.702,.67))
                for j in range(4):B(s*.123,.034-j*.009,.105,.006,.006,.016,bronze)
            if i==0 and part in (0,1):
                b.beam((s*.095,-.031,.022),(s*.081,-.044,length-.019),.041,gun,5,.036)
                b.beam((s*.091,-.051,.01),(s*.081,-.065,length-.018),.018,silver,5,.01)
                B(s*.091,-.041,.054,.043,.084,.071,bronze)
                for q in (-1,1):B(s*.114,-.04+q*.021,.058,.012,.012,.037,coal)
                crew._cable(b,(s*.093,.067,.063),(s*.092,.02,length-.009),(.013*s,.069,.003),.014,coal)
                if part==1:
                    B(s*.089,-.013,.179,.034,.098,.082,dark)
                    for j in range(3):B(s*.109,-.044+j*.024,.181,.009,.009,.047,(1.21,.554,.212),3)
        if k==1 and i==0:
            B(0.,-.167,.067,.094,.035,.027,bronze)
            for q in (-1,1):B(q*.173,-.019,.004,.023,.059,.043,gun)
        piece=np.vstack((src,b.arrays()))
        if i==2:
            # Anchor the print in sleeve coordinates so it travels with the cloth.
            mask=piece[:,9]==np.float32(5.57)
            piece[mask,10]=piece[mask,0]+.62*piece[mask,1]
            piece[mask,11]=piece[mask,2]-.43*piece[mask,1]
        out.append(suits.piece(i,k,piece))
    bounds=np.cumsum([0]+list(map(len,out)))
    return np.vstack(out),tuple(zip(bounds[:-1],bounds[1:]))

def _arm_axis(vec):
    """An orthonormal local frame with positive Z along the actual limb."""
    z=vec/max(np.linalg.norm(vec),1.e-8)
    # Parallel transport from the chest's forward axis without a lateral
    # basis switch when an elbow crosses X. The antipode is behind the back.
    f=z[0]/max(1.e-7,1.+z[1])
    x=_v(1.-f*z[0],-z[0],-f*z[2])
    x/=max(1.e-7,np.linalg.norm(x))
    y=_v(z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0])
    return np.column_stack((x,y,z))

def _flight_body(t,i,p,R):
    src,bounds=_pressure_kit(i)
    u=t-1899.
    # Motion of each wrist is independent of the pelvis path and drives an IK chain.
    charge=envelope(t,1896.7,1904.13,1.08)
    reach=envelope(t,1907.36,1908.64,.693)
    inspect=envelope(t,1903.71,1905.64,.54)
    toss=envelope(t,1905.75,1906.86,.5)
    rail=envelope(t,1912.98,1914.836,.533)
    flip=envelope(t,1909.37,1911.74,.72)
    handoff=envelope(t,1911.83,1913.82,.654)
    # First look towards the glass, contract, then reach out against the drift.
    # Separate timings, fixed in scene time, keep the wrist from leading the gaze.
    flinch=envelope(t-.092*i,1899.67,1900.49,.538)
    follow=envelope(t-.153*i,1900.45,1901.57,.672)
    look=envelope(t,1908.27,1909.42,.392)
    tilt=.152*flinch-.23*follow if i==0 else -.126*flinch
    lean=-.087+.069*sin(.974*u+i)-(.127*inspect if i==2 else .041*flip)
    trunk=rot(lean+.122*flinch-.041*follow,.061*cos(u*.974+3.*i)+.56*tilt,.053*sin(u*.631+i)+tilt)
    head_pitch=(.873 if i==0 else .228 if i==1 else -.154)+.116*cos(.92*u+i)
    if i==1:head_pitch+=.52*rail
    if i==2:head_pitch+=-.228*inspect+.31*toss
    head_yaw=.262*sin(1.71*u+1.77*i)+.171*cos(.733*u+i)
    if i==0:
        head_pitch+=.285*charge-.185*flinch+.041*follow+.248*look
        head_yaw+=-.388*charge-.348*flinch+.238*follow-.51*look
    elif i==1:
        head_yaw+=.28*flip-.32*rail
        head_pitch+=.268*rail
    else:
        head_yaw+=.256*inspect-.43*toss
    out=src.copy()
    joints=[(_v(0,0,0),trunk),(trunk@_v(0,0,.712),trunk@rot(head_pitch,.072*sin(u*1.45),head_yaw))]
    for s in (-1,1):
        sh=trunk@_v(s*.227,.0,.465)
        f=sin(1.26*u+s*1.7+i)
        delay=.147*s
        catch=envelope(t-delay,1899.86,1900.47,.573)
        extend=envelope(t+delay,1900.54,1901.68,.687)
        close=envelope(t+.058*s,1913.826,1914.707,.207)
        grip=.31+.193*sin(u*1.617+s*1.59+i*.541)
        pitch=.121*sin(u*1.16+s*1.837)
        twist=s*(.232+.197*f)
        wrist=sh+_v(s*(.183+.11*f),.296+.12*cos(1.26*u+s*.82+i),-.214+.287*f)
        if i==0:
            intercept=_v(s*(.083+.063*f-.113*catch+.087*extend),
                         .192+.073*f+.155*catch-.104*extend,
                         .483+.035*f-.222*catch+.049*extend)
            wrist+=(sh+intercept-wrist)*charge
            pitch+=-.39*catch+.163*extend
            twist+=s*(.56*catch-.48*extend)
            grip+=.468*catch-.32*extend-.273*reach
            # Drag catches the nearer arm first. The far hand braces high,
            # leading with its index finger, as the near elbow folds underneath.
            tuck=envelope(t,1900.831,1901.559,.565)
            brace=envelope(t,1901.112,1901.985,.641)
            recoil=envelope(t,1901.482,1902.427,.546)
            if s>0:
                wrist+=(sh+_v(.091,.296,.178)-wrist)*tuck
                wrist+=(sh+_v(-.082,.224,.426)-wrist)*recoil
                twist+=1.064*tuck-.482*recoil
                grip+=.79*tuck+.236*recoil
                pitch+=-.331*tuck+.098*recoil
            else:
                wrist+=(sh+_v(-.083,-.201,.459)-wrist)*brace
                wrist+=(sh+_v(-.134,-.093,.333)-wrist)*(.668*recoil)
                pitch+=.222*brace-.358*recoil
                twist-=.97*brace-.423*recoil
                grip+=.172*brace+.48*recoil
            hand=_v(-.146,.358,.945) if s<0 else _v(.444,.261,.251)
            wrist+=(hand-wrist)*reach
            wrist+=(sh+_v(s*.171,.404,.36)-wrist)*handoff
        elif i==1:
            wrist+=(sh+_v(s*.204,.306,.412)-wrist)*charge
            wrist+=(_v(.16*s,.349,.712)-wrist)*flip
            pitch-=.238*close
            twist+=s*(1.22*rail-.663*flip)
            grip+=.565*close-.19*rail
            hold=R.T@(_v(2.69+s*.363,.811,1.512)-p)
            delta=hold-sh
            palm=hold-.043*delta/max(.01,np.linalg.norm(delta))
            wrist+=(palm-wrist)*rail
        else:
            grip+=.372*inspect-.41*toss
            pitch-=.28*inspect
            twist-=s*.648*inspect
            wrist+=(_v(s*.102,.319,.558+.019*f)-wrist)*inspect
            gesture=sh+(_v(-.108,.279,.478) if s<0 else _v(.234,.463,-.021))
            wrist+=(gesture-wrist)*toss
            wrist+=(sh+_v(.075*s,.347,.439)-wrist)*handoff
        start,end=bounds[3 if s<0 else 8]
        suits.flex(out[start:end],s,min(1.,max(.015,grip)),pitch,twist)
        direction=wrist-sh
        length=np.linalg.norm(direction)
        direction/=max(length,.0001)
        length=min(.557,max(.11,length))
        wrist=sh+length*direction
        pole=_v(.917*s,-.437,-.72)
        pole-=direction*pole.dot(direction)
        pole/=max(np.linalg.norm(pole),.0001)
        along=(.296**2-.271**2+length*length)/(2.*length)
        elbow=sh+along*direction+pole*max(0.,.296**2-along**2)**.5
        joints.extend(((sh,_arm_axis(elbow-sh)),(elbow,_arm_axis(wrist-elbow))))
        phase=.827*u+1.61*i+s*1.18
        a=.327+.237*sin(phase)
        b=.677+.39*sin(phase+.67)
        if i==0:
            lag=envelope(t+.19*s,1900.09,1901.17,.78)
            a=a*(1.-.642*charge)+lag*(.212+.176*s)
            b=b*(1.-.69*charge)+lag*(.325+.208*s)
        if i==1:
            a+=.344*flip
            b+=.424*flip+.323*rail
        thigh=_v(s*.105,0,0)
        upper=rot(-pi+a,-s*(.211+.134*cos(.773*u+s)),.141*sin(phase))
        lower=rot(pi-b,-s*(.109+.093*sin(phase)),.079*cos(phase))
        knee=thigh+upper@_v(0.,0.,.407)
        ankle=knee+lower@_v(0.,0.,.381)
        joints.extend(((thigh,upper),(knee,lower),(ankle,rot(-b+.138,.063*s,-s*.083))))

    mats=R@np.asarray([r for _,r in joints],dtype='f')
    points=np.asarray([q for q,_ in joints],dtype='f')@R.T+p
    for j,(aa,bb) in enumerate(bounds):
        out[aa:bb,:3]=out[aa:bb,:3]@mats[j].T+points[j]
        out[aa:bb,3:6]=out[aa:bb,3:6]@mats[j].T
    return out


def _lost_coupler(t):
    # A dislodged orange service coupling spins through the aisle.
    b,B=build()
    b.shape([(.004,-.153),(.075,-.144,gun),(.079,-.123,bronze),(.062,-.08,silver),(.073,.104,gun),
             (.064,.132,silver),(.051,.134,bronze),(.043,.078,coal),(.003,.071,dark)],14)
    for j in (-1,1):
        b.ring(.074,j*.104,.016,.029,bronze,5,14)
        B(.074*j,.0,-.013,.03,.036,.119,orange)
    for j in range(7):b.ring(.067,-.057+.013*j,.014,.007,grey,5,12)
    u=min(1.,(t-1912.41)/1.8)
    # The coupling glances off the top brace, then settles with the falling petals.
    coast=max(0.,min(6.,t-1914.21))
    fall=W.smooth((t-1919.63)/1.53)
    p=(.73+2.27*u-.138*coast,-2.91+3.817*u-.56*coast,
       (.142+2.138*u-.186*coast)*(1.-fall)+(F+.089)*fall)
    angle=rot(9.*u+.86*coast,5.*u-1.12*coast,-2.*u+1.93*coast) if fall==0. else rot((9.+.86*coast)*(1.-fall)+fall*4.5*pi,(5.-1.12*coast)*(1.-fall)-fall*pi*.44,-2.+1.93*coast)
    return transform(b.arrays(),angle,p,(0,0,0))

class Laminate:
    """Two fronts of irregular, independently tumbling glass and foil flakes."""
    def __init__(self,n=3958):
        self.q=q=np.random.default_rng(744).random((n,9),dtype='f')
        self.v=np.zeros((n,6,12),'f')
        self.edge=1580
        tint=np.array([.741,.778,.792],dtype='f')*(.19+.73*q[:,4,None])
        tint[:,0]+=.171*q[:,1]
        tint[:,2]-=.113*q[:,2]
        red=(q[:,7]<.034)&(np.arange(n)>=self.edge)
        tint[red]=(.521,.012,.016)
        self.v[:,:,6:9]=tint[:,None,:]
        self.v[:,:,9]=5.83
        self.v[:,:,10:12]=np.array([(0,0),(1,0),(1,1),(0,0),(1,1),(0,1)],dtype='f')
    def sample(self,t):
        q=self.q
        u=(t-1897.139-q[:,0]*.331-1.746*(q[:,1]>.37)).clip(0.,24.)
        dist=np.log1p(u*1.081)
        fall=((u+1.746*(q[:,1]>.37)-21.66)*.578).clip(0.,1.)
        x=-1.44+(q[:,2]-.44)*(.492+dist*2.631)
        y=2.298-(q[:,3]*2.597+.297)*dist
        z=-.076+(q[:,4]-.50)*(.544+dist*1.835)
        z=(1.-fall**2)*z+fall**2*(F-.092)
        # The central ply releases later, dragged towards the aisle by the
        # trapped air. Tangential velocity peaks at the rolled outer edge.
        wing=slice(self.edge,None)
        a=q[:,5]*6.283+dist*(4.+q[:,1]*8.)
        e=q[wing]
        age=np.clip(t-1899.137-.782*e[:,1],0.,23.)
        travel=np.log1p(age*.68)
        coast=1.-np.exp(-.368*age)
        az=e[:,0]*6.283+coast*(1.377+e[:,3])
        radius=(.23+.43*e[:,4])*(.53+travel**1.71*1.53)
        x[wing]=-1.37+np.cos(az)*radius+.34*travel*(e[:,6]-.536)
        y[wing]=2.354-.185*(e[:,4]-.42)-travel*(.821+1.366*e[:,2])
        z[wing]=(-.116+.875*radius*np.sin(az)+.31*e[:,6])*(1.-fall[wing]**2)+(F-.092)*fall[wing]**2
        center=np.stack((x,y,z),axis=1)
        b=q[:,6]*3.14+dist*(6.+q[:,4]*7.)
        sa,ca,sb,cb=np.sin(a),np.cos(a),np.sin(b),np.cos(b)
        size=(.006+.031*q[:,7]**3)*(u>0.)
        size[wing]=(.004+.017*e[:,7]**3+.015*e[:,5]**4+.009*(e[:,7]<.034))*(age>0.)
        # A full third spin axis breaks parallel silhouettes in the side view.
        psi=q[:,2]*6.283+dist*(.73+4.27*q[:,1])
        c,s=np.cos(psi),np.sin(psi)
        dx=np.stack((ca*c-sa*cb*s,sa*c+ca*cb*s,sb*s),1)*size[:,None]
        dy=np.stack((-ca*s-sa*cb*c,-sa*s+ca*cb*c,sb*c),1)*(size*(.284+q[:,8]*.647))[:,None]
        v=self.v
        # The two faces share a diagonal, with separate bevels only on the
        # fracture perimeter. Vary truncation and slant at all four corners.
        v[:,0,:3]=center-dx-dy*(.15+.51*q[:,2,None])
        v[:,1,:3]=center+dx*(.52+.51*q[:,3,None])-dy*(.27+.58*q[:,6,None])
        v[:,2,:3]=center+dx*(.19+.59*q[:,8,None])+dy*(.28+.64*q[:,4,None])
        v[:,3,:3]=v[:,0,:3]
        v[:,4,:3]=v[:,2,:3]
        v[:,5,:3]=center-dx*(.32+.63*q[:,1,None])+dy*(.45+.49*q[:,0,None])
        v[:,:,3:6]=np.stack((sa*sb,-ca*sb,cb),1)[:,None,:]
        return v.reshape(-1,12)

def _coverage(t):
    """Camera positions in car space for the cut through the observation window."""
    g,rg=pose(t,0)
    w,rw=pose(t,1)
    o,ro=pose(t,2)
    roll=.017*sin(2.11*t)
    if t<1899.16667:
        eye=_v(-3.691+.107*(t-1895.9),.287,-.062)
        target=_v(-1.31,2.391,.048)
        lens=787.
    elif t<1902.:
        f=(t-1899.16667)/2.8333
        target=g+rg@_v(0,.047,.488)
        eye=target+_v(-1.873-.365*f,-1.294+.867*f,.083)
        lens=944.-69.*f
    elif t<1904.5:
        f=(t-1902.)/2.5
        target=g+_v(.13,.042,.292)
        eye=_v(-3.582,-.669-.514*f,.441+.226*f)
        lens=752.-97.*f
        roll=-.047
    elif t<1907.375:
        f=t-1904.5
        target=o+ro@_v(.014,.144,.565)
        eye=target+_v(.606-f*.149,-1.136-.175*f,-.097-.041*f)
        lens=887.+35.*sin(f)
        roll=-.363+.152*f
    elif t<1908.45833:
        f=t-1907.375
        eye=_v(.274+.43*f,-10.716+.683*f,.539)
        target=_v(-.24,.05,-.376)
        lens=742.
        roll=.307
    elif t<1909.70833:
        f=t-1908.45833
        target=g+rg@_v(.0,.039,.638)
        eye=target+_v(.693-.417*f,-1.562+.16*f,.46-.33*f)
        lens=931.
    elif t<1911.83333:
        f=(t-1909.70833)/2.125
        target=w+rw@_v(.0,.0,.294)
        eye=_v(.752+.14*f,-3.135-f*.514,2.467-1.569*f)
        roll=-.411+.879*f
        lens=691.-107.*f
    elif t<1912.45833:
        target=o+ro@_v(0,.05,.582)
        eye=target+ro@_v(.433,1.213,.29)
        roll=.197
        lens=872.
    elif t<1914.125:
        f=(t-1912.4583)/1.66667
        target=_v(.68+1.681*f,-2.717+3.133*f,.374+1.222*f)
        eye=_v(-.419+1.379*f,-5.273+2.572*f,1.176+.58*f)
        roll=-.216+.291*f
        lens=861.-194.*f
    else:
        f=(t-1914.125)/1.545
        eye=_v(3.388+.218*f,1.865-.066*f,1.923+.094*f)
        settle=W.smooth((t-1914.786)/.666)
        target=_v(2.647,.465,1.615)*(1.-settle)+settle*(w+rw@_v(0,.048,.523))
        lens=713.-48.*f
        roll=-.089+.15*f
    k=max(0.,1.-abs(t-1900.381)*2.67)
    eye=eye+k*_v(.012*sin(t*57),.014*cos(t*46),.021*sin(t*64))
    p,v,r,q,f=W.look(W.P2+eye,W.P2+target,lens)
    return p,v,r*cos(roll)+q*sin(roll),q*cos(roll)-r*sin(roll),f


# SEV-02 aft loading deck. The camera looks down from the service truss.
def _aft_camera(t):
    sec=t-40208./24
    eye=W.V(-.134+.034*sec,4.662+.067*sec,2.937)
    target=W.V(.032,7.626,-2.072)
    p,d,r,q,f=W.look(W.P2+eye,W.P2+target,702.)
    bank=-.241-.029*sec
    return p,d,r*cos(bank)+q*sin(bank),q*cos(bank)-r*sin(bank),f

def _aft_rack(b,B):
    # Segmented pallets, recessed channels and restraining grids.
    for i in range(-6,7):
        x=i*.439
        B(x,6.8,F+.022,.427,4.896,.031,(.153,.17,.181) if i%3 else gun)
        for k in range(4):
            y=4.989+k*1.259
            B(x,y,F+.043,.417,.025,.01,coal)
            B(x+.171,y+.079,F+.052,.031,.046,.013,grey)
            B(x-.171,y+.079,F+.052,.031,.046,.013,grey)
    for j in (-1,1):
        B(j*1.38,6.93,F+.047,.13,5.184,.037,coal)
        for m in range(19):
            B(j*1.38,4.742+.239*m,F+.079,.102,.044,.022,gun)
    # Front lip of the handling rack and interlocking wear strips.
    B(0,8.492,.011,5.966,.871,.157,grey)
    B(0,8.046,.002,5.842,.064,.124,coal)
    for x in (-1.679,.714,2.282):
        B(x,7.941,-.218,.368,.21,.187,grey)
        B(x,7.818,-.222,.336,.047,.106,coal)
        B(x,7.785,-.205,.282,.043,.052,(2.093,1.498,.774),3)
    for x in (-2.441,1.821):
        for j in range(4):
            crew._cable(b,(x+.081*j,8.022,-.071),(x+.397+.061*j,8.038,-.114),(.019,-.046,-.341-j*.032),.026,dark)
    B(0,8.034,-.037,5.841,.093,.019,bronze)
    for i in range(-8,9):
        x=i*.331
        B(x,8.503,.111,.312,.803,.051,gun if i%3 else grey)
        B(x,8.073,.125,.076,.061,.071,grey)
        for j in range(4):
            B(x,8.241+.113*j,.143,.257,.013,.02,coal)
        B(x,8.037,-.093,.118,.151,.169,grey)
        if i%5==1:B(x,7.954,-.114,.087,.023,.041,(1.389,1.004,.651),3)
    for i in range(-5,5):
        x=i*.159-.18
        B(x,8.493,.223,.147,.454,.137,silver if i%3 else bronze)
        for j in range(3):
            B(x,8.329+.137*j,.218,.158,.035,.181,gun)
        B(x,8.24,.215,.121,.057,.113,coal)
        B(x,8.204,.215,.081,.04,.082,grey)
    B(0,9.613,-.209,6.528,1.34,.16,gun)
    B(0,8.948,-.198,6.515,.09,.185,grey)
    B(0,8.887,-.186,6.436,.047,.042,coal)
    for j in range(-6,7):
        x=j*.483
        B(x,9.58,-.074,.461,1.195,.114,(.189,.207,.221) if j%2 else grey)
        B(x,8.884,-.213,.073,.115,.183,grey)
        B(x,9.525,-.011,.33,.031,.016,coal)
        B(x,9.525,.001,.113,.014,.011,bronze)
    for j in range(12):
        x=(j-5.5)*.217-.3
        for h in (-.011,.174):
            b.beam((x,9.32,h+.104),(x,10.017,h+.104),.17,grey if j%4 else silver,5,.163)
            for k in range(3):
                B(x,9.339+k*.275,h+.101,.188,.034,.188,gun)
            B(x,9.276,h+.107,.134,.067,.134,gun)
            B(x,9.233,h+.111,.093,.034,.093,bronze if j%3 else grey)
            B(x,9.206,h+.114,.055,.044,.055,coal)
    for x in (-2.911,1.531,2.799):
        B(x,9.233,-.548,.513,.442,.482,gun)
        B(x,8.98,-.517,.376,.08,.057,(2.412,1.511,.776),3)
    for j in (-1,1):
        x=j*2.374
        for k in range(3):
            y=5.172+k*1.125
            h=.66 if k%2 else .912
            B(x,y,F+.083,1.203,1.088,.121,gun)
            B(x,y,F+.154+.5*h,1.116,.993,h,(.22,.236,.253))
            for w in range(9):
                xx=x-.489+w*.122
                B(xx,y,F+.174+h,.021,1.02,.043,coal)
                B(xx,y-.504,F+.159+.5*h,.021,.029,h+.019,coal)
                B(xx,y+.504,F+.159+.5*h,.021,.029,h+.019,coal)
                yy=y-.471+w*.118
                B(x,yy,F+.185+h,1.162,.021,.041,gun)
                for side in (-1,1):B(x+side*.565,yy,F+.147+.5*h,.02,.023,h+.067,gun)
            for side in (-1,1):
                B(x+.373*side,y,F+.212+h,.068,1.089,.043,bronze)
                B(x+.373*side,y-.517,F+.182+.5*h,.062,.031,h+.043,bronze)
            B(x,y-.542,F+.109+h,.225,.03,.102,silver)
            B(x,y-.571,F+.109+h,.188,.03,.053,gun)

def _aft_reach(t):
    # The right-hand tracker leads the wrist until the fingers close on it.
    tau=t-40208./24
    u=min(1.,max(0.,tau/1.25))
    p,d,r,q,f=_aft_camera(t)
    p=p-W.P2
    def ray(x,y,dist):
        return p+(d+r*(x-371.)/(.742*f)+q*(155.-y)/(.742*f))*dist
    head=ray(257.-60.*u,134.-36.*u,2.71-1.537*u)
    target=ray(379.-26.*u,63.-11.*u,1.482-.121*u)
    root=rot(.199+.112*u,.113+.051*u,pi-.169)
    hip=head-root@_v(0.,0.,.712)
    src,bounds=_pressure_kit(1)
    joints=[(_v(0,0,0),np.eye(3)),(_v(0,0,.712),rot(.621+.087*u,.041,.266+.162*u))]
    grasp=W.smooth((tau-.044)/.558)
    retract=W.smooth((tau-.64)/.666)
    device=target.copy()
    for s in (-1,1):
        sh=_v(.226*s,0,.463)
        if s<0:
            want=root.T@(target-hip)
            towards=root.T@(ray(331.,57.,.879)-hip)
            want=want*(1.-retract)+towards*retract
            offset=(1.-grasp)*_v(-.204,.341,.092)+grasp*(want-sh)
            offset*=max(.18,min(1.,.556/max(.01,np.linalg.norm(offset))))
            pole=_v(-.88,-.241,-.68)
        else:
            offset=_v(.203+.134*u,.16+.078*sin(3.*u),-.47+.071*u)
            pole=_v(.538,-.836,-.27)
        length=np.linalg.norm(offset)
        direct=offset/length
        pole-=direct*pole.dot(direct);pole/=max(.001,np.linalg.norm(pole))
        along=(.296**2-.27**2+length*length)/(.002+2.*length)
        el=sh+direct*along+pole*max(.0,.296**2-along**2)**.5
        wr=sh+offset
        axis=_arm_axis(wr-el)
        joints.extend(((sh,_arm_axis(el-sh)),(el,axis)))
        if s<0:
            clamp=W.smooth((tau-.388)/.207)
            device=(1.-clamp)*target+clamp*(hip+root@(wr+axis@_v(.004,.031,.048)))
        th=_v(.109*s,.0,.0)
        tu=rot(-pi+.229+.147*s*u,-s*.173,0.)
        ku=rot(pi-.593-.207*s*u,-s*.097,0.)
        knee=th+tu@_v(0,0,.407)
        foot=knee+ku@_v(0,0,.38)
        joints.extend(((th,tu),(knee,ku),(foot,rot(-.381,.0,.1*s))))
    result=src.copy()
    for side,n in ((-1,3),(1,8)):
        aa,bb=bounds[n]
        squeeze=W.smooth((tau-.426)/.208)
        curl=.08+.846*squeeze if side<0 else .39-.23*grasp
        suits.flex(result[aa:bb],side,curl,-.21*grasp+.16*retract,.32*side*grasp)
    for j,(a,b) in enumerate(bounds):
        org,axis=joints[j]
        transform(result[a:b],root@axis,hip+root@org,(0,0,0))
    b,B=build()
    B(0.,0.,0.,.091,.064,.179,(.009,.013,.018))
    for side in (-1,1):
        B(.044*side,0.,0.,.009,.068,.164,(.046,.056,.069))
        B(.027*side,-.034,.054,.016,.007,.015,gun)
    for j in range(6):B(.0,-.034,.031-j*.013,.061,.006,.006,(.038,.043,.049))
    B(0.,-.036,.067,.049,.009,.022,(6.7,.041,.019),3)
    B(.031,.0,.099,.017,.02,.024,bronze)
    B(.031,.0,.117,.012,.016,.022,coal)
    out=[result,transform(b.arrays(),rot(-.472+.231*grasp,.929-.67*u,-.281+.439*u),device,(0,0,0))]
    for j in (0,2):
        sign=j-1
        p=_v(1.823*sign+.151*sin(u*2.+j),6.745-.41*sign+.169*u,-.819+.166*sin(2.*u+j))
        q=rot(-1.483+u*1.124+.593*j,.63*sign-.424*u,1.463+.583*j+u)
        out.append(_flight_body(1876.22+tau,j,p,q))
    return out

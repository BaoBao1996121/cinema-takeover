"""Deterministic world. Source-media time, in seconds, is the only clock.
All transforms use an elevator-comoving frame. No positions depend on the viewer."""
import math
from math import pi,sin,cos,tau,exp
import numpy as np
from kit import Kit,gun,coal,grey,silver,white,ivory,orange,rust,unit,pos,circles,cabin,station,tiles
START,END=1140.,2045.
def V(x,y,z):return np.array((x,y,z),float)
P2=V(0,-103,0)
P9=V(89.201,-51.5,19.)
BRIDGE=V(0,-195,-5.2)
CABLES=[V(103*cos(a),103*sin(a),0) for a in circles(6,-pi/2)]
MARKS=[(1169.5,'新一轮升空'),(1349.,'警报响起'),(1532.,'机群穿云'),(1646.,'缆索之间'),(1677.5,'09 号舱失联'),(1900.3,'舱内冲击'),(2010.,'空中解体'),(2034.5,'环架坠落')]
def clip(x):return min(1.,max(0.,x))
def smooth(x):
    x=clip(x)
    return x*x*(3.-2.*x)
def altitude(t):
    if t<=1165.25:return .065
    if t<1170.:
        # Accelerate gently from the berth and then leave the launch sleeve.
        return .065+.68*((t-1165.25)/4.75)**2.12
    if t<1200.:return .745+7.*(1.-math.exp(-.042*(t-1170.)))
    return float(np.interp(t,[1140,1166,1170,1200,1260,1360,1510,1590,1643,1664,1667,1682,1686,1778,1800,1830,1899,1990,2034,2045],
      [2.5,3.3,4.3,5.7594218,8.,4.3,6.3,9,14.,27.,96.,104.,7.,13.,75.,11.,16.,13.,6.1,3.8]))
def nearest(t):return min(range(len(MARKS)),key=lambda i:abs(t-MARKS[i][0]))
def ring_z(t):
    # Different sections of a repeating support spine pass through the selected frame.
    return 112.-(t-1677.68)*22.5+15.*smooth((t-1682.)/100.)+460*min(17,math.floor(((t-1677.68)*22.5+170)/460))
def air(t,i):
    # The first group meets the carriages at a memorable instant, even on a reverse seek.
    j=i%7
    clock=t-(1677.68 if i<7 else 1532. if i<14 else 2010.)
    period=16.5+i%4*2.2
    dt=(clock-1.4*(j//3)+period*.5)%period-period*.5
    pace=84.+j*7.
    sign=1 if i<7 or i>13 else -1
    a=.135*sin(clock*.64+i*.4)
    omega=tau/period
    turn=dt*omega
    x=sign*pace*sin(turn)/omega+72.-j*23.
    y=-146.+j*20.+23*sin(turn+i*.57)+pace*.72*(1.-cos(turn))/omega
    z=29.+(j%3-1)*24.+sin(turn)/omega*(3.1+j*2.6)+6*sin(2.*turn+i)
    if i>=7 and i<14:y+=175.;z-=36
    if i>13:y-=80;z+=56.
    return V(x,y,z),math.atan2(.72*sin(turn)+23*omega*cos(turn+i*.57)/pace,sign*cos(turn))
def activity(t):
    return smooth((t-1282)/5)*(1.-smooth((t-2035)/9))
def flashpoints(t):
    a=t-1677.70833333333
    h=ring_z(t)
    b=t-2033.86
    # All origins in metres. The fourth component is age.
    ground=-1000.*altitude(t)
    quay=[(x,y,ground+h,t-when) for when,x,y,h in (
        (1290.82,-11,-513,13),(1293.92,12,-515,13),(1299.93,-16,-540,13),
        (1470.76,-15,-540,13),(1471.57,9,-513,13),(1472.27,48,-540,13),
        (1479.19,-15,-512,13),(1485.27,37,-515,14),(1485.74,-54,-421,15),(1486.31,-4,-366,29)) if 0<t-when<11]
    # The wall flash and the subsequent structural event are distinct visual beats.
    if -.66<=a<.91:
        quay.append((*(P9+V(-3.3,-17.9,.25)),a+.653))
    if .04<a<9.:
        quay.append((*(P9+V(11.,-12.,-7.7)),a-.04))
    if 1.65<a<7.1:
        quay.append((*(P9+V(32.,-23.,-30.)),a-1.65))
    if 2007.97<t<2018.97:
        quay.append((-88.,-157.,57.,t-2007.97))
    return [*quay,(*P9,a+.018),
      (*V(-9,-442,12-1000*altitude(t)),t-1291.95),(*V(8,-458,13-1000*altitude(t)),t-1301.75),
      (*V(10,-465,13-1000*altitude(t)),t-1616.19),(*V(33,-451,18-1000*altitude(t)),t-1810.4),
      (*V(-24,-430,34-1000*altitude(t)),t-1837.99),
      (*air(1819.31,8)[0],t-1819.31),(*air(1824.33,16)[0],t-1824.33),
      (*air(1826.13,10)[0],t-1826.13),(*V(-53,-18,h-14),b+1.06),(*V(38,-47,h-8),b+.38),(*V(43,39,h-9),b-.05),(*V(-29,37,h),b-1.8),
      (*V(1.,-3.,h-7.-2.47*max(0.,t-2036.54)**2), t-2036.68),
      (*V(-386,-257,48-1000*altitude(t)),t-1349.75),
      (*V(-454,-208,18-1000*altitude(t)),t-1351.32),
      (*V(88,-152.42,253-1000*altitude(t)),t-2041.68),
      (*V(-13,-145,11),t-1350.12),(*air(2010.04,14)[0],t-2010.04),(*V(-114,45,-75),t-1638.5)]
def car9():
    v=cabin()
    # Rebind the surface of the starboard car with a separate livery.
    for name in ('engine','right','sev'):
        x,y,w,h=tiles[name]
        sel=(v[:,9]==4)&(v[:,10]>=x/4096)&(v[:,10]<(x+w)/4096)&(v[:,11]>=y/4096)&(v[:,11]<(y+h)/4096)
        v[sel,9]=6.
    return v
def airframe():
    b=Kit()
    def section(x,w,h,y,z):
        return [V(x,y+cos(t)*w,z+sin(t)*h) for t in circles(12)]
    def tube(stages,y=0,z=0,color=grey):
        last=None
        for x,w,h in stages:
            row=section(x,w,h,y,z)
            if last is not None:
                for j in range(len(row)):
                    b.quad([last[j-1],last[j],row[j],row[j-1]],color)
            last=row
    tube([(-7.,.01,.01),(-6.8,1.12,.64),(-2.8,1.83,.95),(2.4,1.21,.72),(4.6,.82,.52),(8.1,.03,.022)],color=(.29,.35,.39))
    tube([(.04,.56,.1),(1.5,.72,.61),(3.4,.62,.71),(4.74,.35,.15)],0,.45,coal)
    for s in (-1,1):
        for a,d,l,c in [(2.75,-5.02,6.2,grey),(-4.3,-7.,3.21,gun)]:
            side=[(a,s*.55,.19),(d+.83,s*l,.15),(d-.82,s*l,.115),(d-.92,s*.55,.16)]
            b.quad(side,c)
            for i in range(4):b.beam(side[i-1],side[i],.12,silver if i==1 else gun)
            b.beam((d-.4,s*l,.18),(d+.1,s*l,.18),.14,(3,.12,.04) if s<0 else (.18,1.8,1.9),3)
        b.quad([(-3.42,s*.85,.31),(-5.91,s*1.95,2.66),(-6.54,s*2.,2.63),(-6.86,s*1.11,.22)],grey)
        b.beam((-6.44,s*2.,2.61),(-5.96,s*1.95,2.61),.15,silver)
        tube([(-7.08,.42,.42),(-6.21,.56,.56),(-2.8,.71,.71),(1.25,.58,.53)],s*.92,-.2,gun)
        b.box(0,-7.09,-.21,.14,.64,.64,(4.,1.13,.41),3,t=s*.92)
        b.beam((1.15,s*.76,.54),(3.7,s*.57,.58),.079,silver)
    return b.arrays()
def deckExterior():
    b=Kit()
    for i in (-1,1):
        b.box(0,i*10.6,2.7,1.15,14.8,6.45,gun)
        for j in range(17):
            b.box(0,i*11.28,2.82,.38,.71,5.4,grey,t=j*.82-6.5)
        b.box(0,0,2.79+i*3.21,22,15,.78,gun)
        b.box(0,0,2.79+i*3.21,21.7,.25,.57,silver,t=7.57)
        for j in range(8):b.box(0,j*2.73-9.53,2.79+i*3.64,2.59,11.,.18,grey)
        b.box(0,0,2.87+i*2.,18,.3,.16,(.8,1.3,1.4),3,t=-7.65)
        for j in (-1,1):
            b.beam((i*8,-6,2.5+j*3.2),(i*18,-6,2.5+j*6.3),.64,grey)
            b.beam((i*8,5,2.5+j*3.2),(i*18,-6,2.5+j*6.3),.52,gun)
            b.box(0,i*17.8,2.5+j*6.3,3.6,4.,2.4,grey,t=-6)
            b.box(0,i*17.8,2.5+j*6.3,2.4,.2,.23,(2.,.12,.05),3,t=-8.1)
    b.box(0,0,2.57,21.5,.4,5.9,grey,t=-7.34)
    return b.arrays()
def beacons():
    b=Kit()
    for i in range(-90,91):
        z=i*14.
        for s in (-1,1):
            b.box(0,s*13.86,z,.58,.63,1.,grey,t=-13.99)
            b.box(0,s*13.86,z,.64,.72,.33,(5.,.23,.043) if i%4==0 else (.6,1.12,1.41),3,t=-13.99)
    return b.arrays()
def debris():
    # Deterministic seeded fragment mesh. Each vertex stores its launch vector and age offset.
    b=Kit();rng=np.random.default_rng(9002)
    for i in range(870):
        d=unit(rng.standard_normal(3));d*=rng.uniform(9.,78.)
        w=float(rng.uniform(.015,.091) if i%4 else rng.uniform(.11,.61))
        alloy=i%4==0 or i%3==2
        b.box(float(rng.uniform(0,tau)),0,0,w*(2. if i%4==0 else 3.6),w,w*.32,d,9 if alloy else 8)
    v=b.arrays()
    # Crumple each sheet in its local space, keeping shared corners watertight.
    xyz=v[:,:3].reshape(-1,36,3)
    bend=rng.uniform(-1.,1.,(len(xyz),1))
    xyz[:,:,2]+=bend*xyz[:,:,0]+.63*np.abs(xyz[:,:,1])
    xyz[:,:,1]+=np.maximum(xyz[:,:,0],0.)*bend*.57
    normals=np.cross(xyz[:,1::3]-xyz[:,::3],xyz[:,2::3]-xyz[:,::3])
    v[:,3:6]=np.repeat((normals/np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1.e-8)).reshape(-1,3),3,axis=0)
    v[:,10]=np.repeat(rng.uniform(0,.66,len(v)//36),36)
    v[:,11]=np.repeat(rng.uniform(1.,14.,len(v)//36),36)
    return v
def split_mesh(vertices,parts=12):
    f=vertices.reshape(-1,6,12)
    pts=np.mean(f[:,:,:3],axis=1)
    a=np.floor((np.arctan2(pts[:,1],pts[:,0])+pi)*parts/tau).astype(int)%parts
    return [np.ascontiguousarray(f[a==i].reshape(-1,12)) for i in range(parts)]
def look(eye,target,focal=567.):
    eye=np.array(eye,dtype=float)
    d=unit(np.array(target)-eye)
    r=unit(np.cross(d,[0.,0.,1.]))
    q=np.cross(r,d)
    return eye,d,r,q,focal
def camera_view(t,mode):
    if mode==19 and 1997.<t<2026.:return __import__('flightdeck').camera(t)
    if mode==19:return camera_view(t,10)
    if mode==17:
        import rupture
        if rupture.TIME<=t<=rupture.LAST:return rupture.follow(t)
        return camera_view(t,3)
    if mode==10:
        from cut import framing
        return framing(t)
    if mode in (11,12):
        import port
        return (port.camera if mode==11 else port.quay_camera)(t,-1000.*altitude(t))
    if mode==13:
        import cargo
        return cargo.camera(t)
    if mode==14:
        return look(BRIDGE+V(1.63,4.74,1.574),BRIDGE+V(.85,3.92,1.43),580.)
    if mode==16:
        import port
        return getattr(port,'crisis_camera',port.quay_camera)(t,-1000*altitude(t))
    if mode==15:
        return look(P2+V(-14.23,-24.,1.85),P2+V(-7.5,-14.5,.55),610.)
    if mode==1:
        a=.072*t+2.68
        return look(V(250.*cos(a),-225.+82.*sin(a),106.+37.*sin(a*1.5)),V(24,-39,4),487)
    if mode==2:return look(P2+V(-27,-43,10),P2,564)
    if mode==3:
        fall=min(12.,max(0.,t-1679.))**2*3.32*(1.-smooth((t-1687.)/4.))
        return look(P9+V(46,-61.-fall*.24,-17.-fall),P9-V(0,0,fall),562.)
    if mode==4:
        import crew
        return crew.watch(t)
    if mode==5:
        import flight
        return flight.camera(t)
    if mode==6:
        h=ring_z(t) if 2028.<=t else 16.
        return look(V(-68,-169,202+h),V(-18,-19,h),552)
    if mode in (7,8,9) and t<1166.95:
        return launch_view(t)
    if mode==7:
        if 1166.95<=t<=1172.5:return ascent(t)
        return look(V(-43,-146,-88),V(6,-83,25),467.)
    if mode==8:return look(V(30.,-21.,-22.),V(28.,-109.,-7.),460.)
    return look(V(146.,-199.,-60.),V(35.,-43.,36.),551.)
def detailed_car(number=2):
    b=Kit()
    for j in range(2):
        x=(-1)**j
        b.box(0,x*5.3,5.16,6.57,24,.21,gun)
        b.box(0,x*7.87,5.43,.48,23.6,.29,silver)
        for i in range(11):
            b.box(0,x*4.66,5.34,4.7,1.98,.26,grey if i%4 else gun,t=(i-5)*2.06)
            b.box(0,x*8.07,5.6,.54,.15,.22,grey,t=(i-5)*2.06)
        for i in range(10):
            b.box(0,x*11.53,-.23,.4,1.9,4.76,gun if i%3==0 else grey,t=(i-4.5)*2.12)
            b.box(0,x*11.75,1.63,.15,1.81,.53,silver,t=(i-4.5)*2.12)
            b.box(0,x*11.78,-1.92,.11,1.81,.09,silver,t=(i-4.5)*2.12)
        for z in (-2.5,2.36):
            b.box(0,0,z,18,.4,.31,grey,t=15.2)
            b.box(0,x*7,z,2.1,.22,.111,(1.82,.59,.066),3,t=15.47)
        for i in range(10):
            b.box(0,x*(1.65+.71*i),0,.68,.67,4.51,silver if i%4==0 else grey,t=15.21)
            for z in (-1.74,0,1.74):
                b.box(0,x*(1.65+.71*i),z,.42,.31,.24,gun,t=15.54)
        for y in (-1,1):
            # Sealed lips and actual light cones at the eight corners.
            for u in (15.86,18.03):
                for a in circles(14):
                    b.box(a,.71,-4.67,.19,.34,.36,gun)
                    p,d,f,h,k=b.boxes[-1]
                    b.boxes[-1]=((p[0]+x*u,p[1]+y*14,p[2]),d,f,h,k)
            for k in range(3):
                b.box(0,x*13.,5.12+.15*k,3.,2.38,.096,gun,t=y*14.05)
    b.box(0,0,5.23,3.6,24.1,.3,coal)
    for i in range(46):b.box(0,0,5.41,3.19,.18,.19,grey,t=(i-22)*.51)
    for j in range(8):b.box(0,0,-2.+.54*j,2.21,1.,.38,gun,t=15.57)
    return np.ascontiguousarray(np.vstack((np.vstack((car9(),face9())) if number==9 else cabin(),b.arrays())))
def clearance_ring(full):
    # The hub fits inside the six channels, leaving clearance for passing cars.
    mesh=station(full)
    mesh[:,:2]*=.62
    b=Kit()
    for a in circles(6):
        for s in (-1,1):
            b.beam(pos(a,59,1,s*6),pos(a,118,4,s*2),1.18,grey)
            b.beam(pos(a,59,-5,s*7),pos(a,118,-4,s*2),.83,silver)
            for i in range(7):
                rr=61+i*8
                b.beam(pos(a,rr,-4,s*4),pos(a,rr+8,3.5,s*4),.66,gun)
                b.beam(pos(a,rr,3.5,s*4),pos(a,rr+8,-4,s*4),.46,grey)
        b.box(a,118,0,9.7,12.,11,gun)
        b.box(a,118,-6,8.7,11,.73,silver)
        for i in range(6):
            b.box(a,118,-6.5,6.6,.95,.44,grey,t=i*1.6-4)
        b.box(a,122,0,1.2,6.1,11.6,grey)
        b.box(a,122,0,1.5,2.,9.,(.26,.85,1.45),3)
    for r,z,thick in ((140,-4,1.45),(140,4,1.45),(144,-4,1.1),(142,-4,1.01)):
        b.ring(r,z,thick,thick,grey,n=120)
    for a in circles(120):
        b.beam(pos(a,140,4),pos(a+tau/120,140,-4),.6,silver)
        b.beam(pos(a,140,-4),pos(a,144,-4),.47,gun)
    for a in circles(6):
        b.box(a,130,0,23,4.4,6.,grey)
    return np.vstack((mesh,b.arrays()))

def launch_view(t):
    # Constrain the lens above the solid launch collar as the car starts to rise.
    a=max(t,1165.2)-1169.5
    delta=smooth((t-1165.25)/1.42)
    z=max(-44.-a*5.,54.8-altitude(t)*1000.)
    e=P2+V(1.45*(1-delta)+(19+a*5)*delta,-41.-(15+2.*a)*delta,z)
    return look(e,P2+V(2.5*delta,0.,-1.6),423.+85*delta)
def ascent(t):
    a=t-1169.5
    dolly=math.exp(-1.48*max(0.,a+.958333))
    h=max(-47.-157.*dolly+10.1*a,57.-1000.*altitude(t))
    e,d,r,q,f=look(P2+V(-14.+5.7*a,-55.-1.85*a,h),P2+V(1.3,0.,-.56),681.+a*5.)
    angle=-.038+.037*a
    return e,d,r*cos(angle)+q*sin(angle),q*cos(angle)-r*sin(angle),f
def collapse_view(t):
    import spine
    return spine.collapse_view(t)
def director(t):
    """Approximate photographed camera positions, plus connective tracking views."""
    if 1164.5<=t<1183:
        if t>=1167.3 and t<1172.5:return ascent(t)
        return launch_view(t)
    if 1664.8<=t<1668.:
        return look(P9+V(-56.,-77.,-211.+26*(t-1665)),P9+V(24.,31.,28.),445.)
    if 1668<=t<40148./24:
        return look(P9+V(-211.+(t-1668)*12.,-115.,-29.),P9+V(18.,20.,-4.),706.)
    if 40148./24<=t<40318./24:
        import rupture
        return rupture.camera(t)
    if 2032.6<=t<=2043.4:
        return collapse_view(t)
    if 1896.2<t<1916:return camera_view(t,4)
    if 1511<t<1601 or 1631<t<1650:return camera_view(t,5)
    return camera_view(t,1)

def face9():
    # Cargo variant, inlaid pressure door, corner rails and hinge feet.
    b=Kit()
    b.box(0,0,.1,19.5,.56,8.19,gun,t=-16.22)
    def region(x,X,z,Z,l,r,u,v,lit=1.):
        def uv(u,v):return ((u+8)/4096.,(v+2820)/4096.)
        b.quad([(x,-16.55,z),(X,-16.55,z),(X,-16.55,Z),(x,-16.55,Z)],(lit,)*3,6,uv=[uv(l,u),uv(r,u),uv(r,v),uv(l,v)])
    region(-8.1,8.1,4.18,-3.3,0,2080,0,960)
    region(-8.1,-4.2,4.15,-3.3,0,500,0,960,.36)
    for sign in [-1.,1.]:
        for i in range(4):
            x=sign*(7.2+.65*i)
            b.box(0,x,.6,.56,1.19,6.98,gun if i%2 else silver,t=-16.69)
            b.box(0,x,.7,.37,.16,6.3,(.57,.44,.32) if i%2 else ivory,t=-17.33)
            for z in (-2.67,3.89):
                b.box(0,x,z,.73,1.5,.23,coal,t=-16.54)
                b.box(0,x,z+.22,.7,1.3,.135,grey,t=-16.7)
        b.box(0,sign*6.06,2.17,.137,.4,.74,coal,t=-16.59)
        for j in range(16):
            x=sign*(.22+j*.49)
            b.box(0,x,-3.45,.4,.65,.36,grey,t=-16.62)
            b.box(0,x,-3.37,.18,.14,.12,coal,t=-16.94)
            b.box(0,x,-3.91,.411,.85,.21,gun,t=-16.57)
    b.box(0,0,-3.86,19.5,.87,.45,gun,t=-16.49)
    for i in range(13):
        b.box(0,0,3.91-i*.58,14.4,.03,.012,grey,t=-16.56)
    return b.arrays()
def transfer_hub():
    b=Kit();rng=np.random.default_rng(834)
    for r,z,h,w in [(9,-10,9,8),(20,-11,5,14),(39,-6,7,16),(54,-8,10,12),(66,-4,4,6),(90,-2,1,4)]:
        b.ring(r,z,w,h,gun,n=88)
    for i,a in enumerate(circles(96)):
        for j in range(7):
            t=a+j*.0019
            r=13+j*8.
            c=[gun,coal,grey,silver][int(rng.integers(0,4))]
            if rng.random()<.09:c=(4.,.65,.085)
            z=rng.uniform(-16,-8)
            b.box(t,r,z,6.41,.052*r,rng.uniform(2.,12.),c,3 if c[0]>2 else 5)
            if j%2==1:b.box(t,r,-20,rng.uniform(2,6),.042*r,1.6,grey,5)
            if i%7==0:b.box(t,r,-22,6,.24,.56,(4.,1.,.12),3)
        if i%4==0:
            b.beam(pos(a,13,-25),pos(a,63,-18),.92,grey)
            b.beam(pos(a,13,-25,2),pos(a,63,-18,2),.55,gun)
            b.box(a,30.,-21.5,4.36,2.5,4.3,silver)
    return b.arrays()

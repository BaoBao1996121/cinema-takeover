"""Replayable collapse of the drive head, suspension lines and machinery decks."""
import numpy as np
from kit import Kit
from world import ring_z,V
import gpu as gl

def head_pose(t):
    """The drive head stays intact as the three outer couplings pull away."""
    if t<=2020.:return None
    u=max(0.,t-2036.54)
    d=np.log1p(u)
    return V(1.84*d,-2.78*d,ring_z(t)+36.*max(0.,2030.-t)**2-2.47*u*u),-.074*d*u

def power_head():
    from kit import pos,circles,grey,gun,silver
    from spine import steel,shadow,alloy,copper,enamel
    from math import tau
    k=Kit();R=k.ring;B=k.box;E=k.beam
    scars=np.random.default_rng(773)
    for r,z,w,h,c in [
        (1.94,-21.,3.86,13.5,steel),(3.49,-19.41,1.66,15.1,shadow),
        (4.6,-20.,.75,13.54,alloy),(5.68,-19.,1.31,13.37,shadow),
        (6.52,-21.37,.27,12.82,copper),(7.63,-17.88,1.88,18.04,alloy),
        (8.73,-17.28,.36,18.93,steel),(9.4,-17.11,.96,18.81,enamel),
        (10.7,-18.73,1.97,11.66,shadow),(9.2,-8.8,.39,1.97,steel),
        (3.4,-12.2,4.9,1.89,steel),(2.43,-10.81,.37,2.19,silver)]:
        if r==2.43 or r==9.2:
            # Broken raised lips. Cut back to the darker bearing below.
            lo,hi=z-h/2,z+h/2
            l,b=r-w/2,r+w/2
            for j in range(48):
                if (j+(6 if r<3 else 17))%48 in (3,4,5,6,7,8,9,10,16,17,31,32,33,34,35):continue
                a=tau*j/48.
                H=hi+scars.uniform(-.27,.13)
                for u,v,U,W in ((b,lo,b,H),(l,H,l,lo),(b,H,l,H),(l,lo,b,lo)):
                    k.band(u,v,U,W,steel if j%5 else alloy,37,1,False,a,tau/48.)
        else:R(r,z,w,h,c,37,n=48)
    # Crushed ceramic plates and the bent ribs under the retaining flange.
    for j in range(98):
        a=scars.uniform(0.,tau)
        r=scars.uniform(2.74,10.47)
        z=-11.29 if r<6.59 else (-8.91 if r<8.52 else -7.83)
        if 7.<r<9.4 and j%3==0:continue
        length=scars.uniform(.34,1.74)
        rise=scars.uniform(.03,.86)
        end=pos(a+scars.uniform(-.069,.074),r+length,z+rise)
        E(pos(a,r,z-.32),end,scars.uniform(.075,.39),steel if j%4 else alloy,35,.12)
        if j%3==0:
            E(end,pos(a+.073,r+length+.51,z-.22),.073,copper,35)
        if j%2:B(a,r,z+.036,scars.uniform(.44,1.94),scars.uniform(.11,.72),scars.uniform(.07,.32),shadow,36)
    for j in range(23):
        a=scars.uniform(0.,tau)
        r=scars.uniform(2.94,9.35)
        z=-11.18 if r<6.6 else -8.83
        start=pos(a,r,z-.12)
        for i in range(5):
            end=pos(a+.074*i,r+.47*i,z+.4+scars.uniform(-.25,.29)+.27*i-.059*i*i)
            E(start,end,.045 if j%2 else .094,copper if j%4==1 else shadow,35)
            start=end
    for i,a in enumerate(circles(60)):
        if i%5!=0:
            base=pos(a,9.37,-7.84)
            torn=pos(a+scars.uniform(.01,.14),scars.uniform(8.29,10.27),-7.69+scars.uniform(-.07,.74))
            E(base,torn,scars.uniform(.15,.66),shadow if i%3 else alloy,35,.12)
        if i%7==1:
            E(pos(a,8.8,-7.45),pos(a+.28,10.1,-7.38),.065,copper,35)

        if i%3==0:
            B(a,7.1,-27.01,.72,.47,.51,gun,35)
            B(a,4.51,-28.,1.21,.19,.57,(2.92,.62,.091) if i%6==0 else silver,3 if i%6==0 else 35)
            B(a,8.59,-8.87,2.87,.89,1.52,grey,35)
        B(a,9.42,-26.6,1.07,.221,.47,steel,35)
        if i%2==1:
            B(a,11.76,-17.5,.65,1.21,9.4,alloy,35)
            E(pos(a,6.73,-11.62),pos(a,10.77,-9.1),.42,gun,35)
            if i not in (5,7,15,17,19,41,43,45,53):
                B(a,6.72,-11.84,1.86,.47,1.21,(.32,.073,.018) if i in (9,29,49) else shadow,81 if i in (9,29,49) else 36)
    # Triangular box girders with a closed lower walkway and open upper lattice.
    for a in circles(3,.31):
        for s in (-1.,1.):
            for z in (-24.6,-13.3):
                E(pos(a,8.,z,s*1.68),pos(a,36.17,z+1.2,s*2.6),.61,alloy,35,.78)
                E(pos(a,9.,z-.65,s*1.67),pos(a,36.83,z+.55,s*2.64),.18,steel,35)
            E(pos(a,8.,-26.8,s*1.97),pos(a,35.2,-25.4,s*2.78),.27,steel,35)
            for j in range(10):
                x=8.91+2.68*j
                z0=-24.6+j*.116
                h0=s*(1.68+.089*j)
                h1=h0+.089*s
                z1=z0+11.3
                E(pos(a,x,z0,h0),pos(a,x,z1,h0),.27,gun,35)
                E(pos(a,x,z0 if j%2 else z1,h0),pos(a,x+2.68,z1 if j%2 else z0,h1),.24,grey,35)
                # Torn web plates and curled service lines bridge the open bays.
                start=pos(a,x,z1,h0)
                end=pos(a,x+2.68,z1+.11,-h1)
                if j in (3,5,6,8) and (j!=6 or s>0.):
                    end=pos(a,x+1.21,z1-scars.uniform(.68,3.46),-.27*h1)
                E(start,end,.23,steel if j%3 else alloy,35,.27)
                if j not in (4,7):
                    E(pos(a,x,z1+.28,h0),pos(a,x+.83,z1-.12,h0*.71),.19,shadow,35,.63)
                for layer in range(2):
                    start=pos(a,x,z1+.39,h0+layer*.16)
                    for l in range(1,6):
                        sag=(1.3 if j in (3,5,6,7) else .27)*l*(5-l)*.19
                        end=pos(a,x+l*.536,z1+.38-sag+scars.uniform(-.095,.08),h0+layer*.16)
                        E(start,end,.057 if layer else .091,copper if layer else steel,35)
                        start=end
        B(a,21.12,-24.91,25.7,2.52,2.71,gun,36)
        B(a,21.12,-26.77,25.4,1.61,1.23,enamel,35)
        B(a,21.12,-27.43,25.2,.57,.18,steel,36)
        for j in range(9):
            B(a,10.5+j*2.71,-26.71,.42,3.62+.142*j,.47,steel,35)
            if j not in (3,4,6):
                B(a,10.5+j*2.71,-12.86+.105*j,.37,3.74+.148*j,.52,steel,35)
            else:
                x=10.5+j*2.71
                E(pos(a,x,-12.5,-2.17),pos(a,x-.57,-14.43,.17),.26,steel,35,.47)
        B(a,33.47,-18.78,1.64,5.62,10.94,steel,36)
        B(a,33.47,-13.19,1.42,4.98,1.19,grey,35)
        for side in (-1.,1.):
            B(a,32.87,-15.,.82,.69,2.8,alloy,81,t=side*2.14)
    # Three pressure shrouds with sections of the insulation stripped away.
    # The broken skins hang from the hub, so a dolly past them has real parallax.
    rng=np.random.default_rng(36387)
    from math import sin,cos
    for j in range(84):
        a=.31+tau*j/84
        u=(j%28)/28
        if .32<u<.48 or .74<u<.96:continue
        z=-23.8+1.52*cos(3.*a)+.51*sin(7.*a)
        rim=29.+2.86*sin(a*3.1)+rng.uniform(-.61,1.11)
        p,q=pos(a,rim,z),pos(a+.075,rim,z)
        E(p,q,.92,alloy,35,1.65)
        E(pos(a,rim-2.35,z+.7),pos(a+.076,rim-2.35,z+.7),.37,steel,35,1.3)
        E(p,pos(a,rim-2.48,z+.56),.42,shadow,35)
        B(a,rim-.81,z-1.24,1.9,rim*.068,.66,enamel if j%4 else steel,35)
        if j%3:
            root=pos(a,rim-1.,z+.1)
            bend=pos(a+.035,rim+.26,z+1.19)
            tip=pos(a+scars.uniform(-.06,.128),rim+scars.uniform(.17,2.97),z+scars.uniform(1.58,4.83))
            E(root,bend,.46,steel,35,.62)
            E(bend,tip,scars.uniform(.18,.53),alloy if j%2 else shadow,35,.31)
            if j%2:E(tip,pos(a+.09,rim+1.8,z+.27),.075,copper,35)
        if j%4==0:
            knee=pos(a+.031,21.45,z+scars.uniform(.55,4.22))
            E(pos(a,rim,z+.7),knee,.37,steel,35)
            E(knee,pos(a-.026,12.2,-18.),.32,steel,35)
            E(knee,pos(a+.09,rim-2.,z-.31),.17,alloy,35)
            E(pos(a-.026,12.2,-18.),pos(a+.09,rim-2.,z-.31),.24,copper,35)
        if u<.09 or .27<u<.58 or u>.66:
            # Severed lines bend away from the underside of the broken lip.
            for off in range(3):
                end=pos(a,rim-.57,z-.52,off*.3)
                extent=rng.uniform(2.,9.1)
                bow=rng.uniform(-2.,2.)
                for k1 in range(1,5):
                    v=k1*.25
                    start=end
                    end=pos(a,rim-.57+bow*v+sin(v*2.1),z-.52-extent*v*v,off*.3+v*bow)
                    E(start,end,.094 if off else .18,copper if off==2 else steel,35)
    for j in range(65):
        a=rng.uniform(0.,tau)
        r=rng.uniform(9.,15.)
        z=rng.uniform(-26.8,-21.)
        E(pos(a,9.45,-21.),pos(a+.061,r,z),.21,grey,35)
        B(a,r,z,rng.uniform(.28,1.47),.85,rng.uniform(.42,2.3),alloy if j%2 else steel,35)
    m=k.arrays()
    # Mark only the drive head for the local damage material.
    m[(m[:,9]>=35)&(m[:,9]<=37),10]=-73.
    hot=m[:,9]==81
    m[hot,10]=1.47;m[hot,11]=6.67
    return m


def _section_pose(anchors,labels,age):
    """Batch the same twelve sector transforms as tracking.offset()."""
    axis=(labels+.5)*np.pi/6.+np.pi
    length=np.log1p(age)*(12.+labels%5*5.)
    spin=age*(.07+.014*labels)*np.where(labels%2,-1.,1.)
    c,s=np.cos(spin),np.sin(spin)
    x,y,z=anchors.T
    return np.stack((c*x-s*y+length*np.cos(axis),c*y+s*x+length*np.sin(axis),
                    z+(labels%4-1.5)*6.*age-3.32*age*age),axis=-1)

def _sections(p):
    return np.floor((np.arctan2(p[:,1],p[:,0])+np.pi)*6/np.pi).astype(np.int32)%12

def _update(mesh,vertices):
    mesh.radius=None
    gl.BindBuffer(34962,mesh.buf)
    gl.BufferData(34962,vertices.nbytes,gl.pointer(vertices),35040)

def _skins(r):
    """Two joined, non-coplanar quads. Fold length, rake and torn tips differ."""
    n=len(r);w=.13+1.57*r[:,0]**2;h=.34+4.1*r[:,1]**3
    v=np.empty((n,6,3),dtype='f')
    v[:,:,0]=h[:,None]*np.array([-.58,.02,.39,.42,.01,-.48])
    v[:,2,0]+=h*(r[:,2]-.4)*.41
    v[:,5,0]-=.25*r[:,3]
    v[:,:,1]=w[:,None]*np.array([-.23,-.49,-.43,.36,.51,.19])
    v[:,:,2]=w[:,None]*np.array([.24,0.,-.16,-.22,0.,.13])
    v[:,2:4,2]+=w[:,None]*(r[:,4,None]-.33)*1.08
    u=v[:,[0,1,4,0,4,5,1,2,3,1,3,4]].reshape(n,4,3,3)
    normal=np.cross(u[:,:,1]-u[:,:,0],u[:,:,2]-u[:,:,0])
    normal/=np.maximum(1.e-6,np.linalg.norm(normal,axis=2,keepdims=True))
    data=np.zeros((n,12,12),dtype='f')
    data[:,:,:3]=u.reshape(n,12,3)
    data[:,:,3:6]=normal.repeat(3,axis=1)
    data[:,:,6:9]=(.059+.71*r[:,5,None,None]**3)*np.array([.88,.93,.96])
    data[:,:,9]=81
    data[:,:,10]=r[:,6,None]**6*np.array([.01,.02,.11,.01,.11,.31,.03,1.45,1.24,.03,1.24,.12])
    return data

def _stiffeners(r):
    k=Kit()
    for v in r:
        k.box(0.,0.,0.,1.07+6.48*v[0]**3,.11+.46*v[1],.12+.22*v[2],
              (.074+.49*v[3]**2)*np.array([.9,.94,1.]),81)
    data=k.arrays().reshape(len(r),-1,12)
    data[:,:,10]=np.maximum(0.,data[:,:,0])*.49*r[:,4,None]**4
    return data

def _frames(r):
    """Twisted gallery segments: rolled flanges, buckled diagonals and cladding."""
    from spine import steel,alloy,enamel,shadow
    k=Kit()
    for v in r:
        length=7.8+17.*v[0]**2
        width=.58+1.64*v[1]
        def at(i,side):
            s=.25*i
            return (length*(s-.5),side*width*(1.-.31*s),
                    width*((v[2]-.48)*1.75*side*s+.37*s*s))
        for j in range(4):
            k.beam(at(j,1),at(j+1,1),.37,alloy,81,.51)
            k.beam(at(j,-1),at(j+1,-1),.33,steel,81,.52)
            k.beam(at(j,(-1)**j),at(j+1,(-1)**(j+1)),.24,alloy,81)
            k.beam(at(j,1),at(j,-1),.25,shadow,81)
        k.box(0,-.31*length,.39,.22*length,width*1.93,.33,enamel,81)
        k.beam(at(4,-1),(length*.55,-1.04*width,v[4]*1.94),.16,steel,81)
    data=k.arrays().reshape(len(r),-1,12)
    data[:,:,10]=(data[:,:,0]>data[:,:,0].max(axis=1,keepdims=True)*.71)*r[:,6,None]*1.2
    return data

class Shards:
    def __init__(self,n,builder,rng,mass):
        self.n=n
        r=rng.random((n,18))
        data=builder(r)
        # Emission follows the failure front around twelve machinery bays.
        sector=rng.integers(0,12,n)
        a=sector*(np.pi/6.)+rng.normal(0.,.136,n)
        x,y=np.cos(a),np.sin(a)
        radius=18.+118.*r[:,7]**.84
        # A few groups fall through the central opening; most spill outwards.
        plunge=r[:,6]>.74
        radius[plunge]=24.+43.*r[plunge,7]
        origin=np.stack([x*radius,y*radius,-16.+6.*r[:,8]],axis=1)
        delay=np.array([2.02,3.46,2.71,4.12,1.92,2.18,1.28,2.90,3.72,2.11,2.43,3.48])
        self.release=2030.+delay[sector]+r[:,9]**2.24*4.39
        self.origin=_section_pose(origin,_sections(origin),np.maximum(0.,self.release-2034.55)**1.7*.059)
        # Distinct radial, tangential, and downward impulses, with the largest
        # buckled galleries lagging behind the lightweight insulation.
        v=np.where(plunge,-5.-16.*r[:,10],3.+r[:,10]**1.8*36.)
        tangent=(r[:,11]-.37)*40.
        self.velocity=np.stack([v*x-tangent*y,v*y+tangent*x,-4.-r[:,12]**2*49.],axis=1)
        self.velocity+=rng.normal(0.,8.1,(n,3))
        self.velocity/=mass
        self.drag=(.34+.95*r[:,13])/mass
        self.yaw=a+.5*np.pi
        self.rate=(r[:,14]-.5)*12.1/(mass*mass)
        self.roll=r[:,15]*np.pi
        self.twist=(r[:,16]-.5)*11./mass
        self.pitch=r[:,17]*2.2-1.1
        self.data=data
        self.data[:,:,11]=self.release[:,None]-2030.
        self.model=data[:,:,:6].copy().reshape(n,-1,3)
        self.mesh=gl.Mesh(data.reshape(-1,12))

    def step(self,t):
        dt=np.maximum(0.,t-self.release)
        seconds=np.log1p(dt*self.drag)/self.drag
        pos=self.origin+seconds[:,None]*self.velocity
        pos[:,2]-=3.84*dt*dt/(1.+dt*.044)
        spin=self.yaw+seconds*self.rate
        roll=self.roll+seconds*self.twist
        elevation=self.pitch+(.37*seconds+.17*dt)*self.rate
        c,s=np.cos(spin),np.sin(spin)
        p,q=np.cos(roll),np.sin(roll)
        g,h=np.cos(elevation),np.sin(elevation)
        rotation=np.stack((c*g,s*g,h,-s*p-c*h*q,c*p-s*h*q,g*q,
                           s*q-c*h*p,-c*q-s*h*p,g*p),axis=-1).reshape(-1,3,3).astype('f')
        self.data[:,:,:6]=(self.model@rotation).reshape(self.n,-1,6)
        self.data[:,:,:3]+=pos.astype('f')[:,None,:]
        self.data[dt<=0.,:,:3]=0.
        _update(self.mesh,self.data)

class TornLines:
    """Inextensible segmented conduits. Roots follow the actual moving sectors."""
    def __init__(self,rng):
        n=36;links=9
        a=np.repeat(np.arange(12)*np.pi/6.+.061,3)+rng.normal(0,.018,n)
        self.a=a[:,None]
        self.root=np.column_stack((np.cos(a),np.sin(a),a*0))
        self.root*=np.tile([35.65,68.18,72.37],12)[:,None]
        self.root[:,2]=np.tile([-15.65,-20.8,-18.17],12)
        self.sector=_sections(self.root)
        self.length=rng.uniform(13.,45.,(n,1))
        self.time=rng.uniform(2031.4,2036.8,(n,1))
        self.phase=rng.uniform(0.,6.28,(n,1))
        self.frac=(np.arange(links)[None,:]+.5)/links
        self.radius=rng.uniform(.093,.262,(n,1,1,1))
        self.data=np.zeros((n,links,4,6,12),'f')
        self.data[:,:,:,:,6:9]=np.array([[.18,.18,.16],[.35,.29,.22],[.09,.11,.12]]*12)[:,None,None,None,:]
        self.data[:,:,:,:,9]=81
        self.data[:,-1,:,:,10]=rng.uniform(.39,1.83,(n,1,1))
        self.data[:,:,:,:,11]=self.time[:,None,None]-2030.
        self.mesh=gl.Mesh(self.data.reshape(-1,12))
        # Indexed tube quads, shared corners at each bend.
        edges=np.arange((links+1)*4).reshape(-1,4)
        pair=np.roll(edges,-1,axis=1)
        self.indices=np.stack([edges[:-1],pair[:-1],pair[1:],edges[:-1],pair[1:],edges[1:]],axis=-1)
    def step(self,t):
        root=_section_pose(self.root,self.sector,max(0.,t-2034.55)**1.7*.059)
        dt=np.maximum(0.,t-self.time)
        s=self.frac
        pull=np.minimum(1.,dt*.93+.3*s)
        pitch=pull*(1.24+.64*s+.42*np.cos(self.phase+dt*2.-s*4.74))
        yaw=self.a+1.54+.47*s+self.phase*.125+.66*pull*np.sin(self.phase-3.7*dt+s*5.42)
        tangents=np.stack([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),-np.sin(pitch)],axis=-1)
        nodes=np.empty((len(root),tangents.shape[1]+1,3))
        nodes[:,0]=root
        nodes[:,1:]=root[:,None,:]+np.cumsum(tangents,axis=1)*(self.length[:,:,None]/len(s[0]))
        # Build two independent surface directions per bend.
        normal=np.stack([-np.sin(yaw),np.cos(yaw),yaw*0],axis=-1)
        across=np.cross(tangents,normal)
        basis=np.stack((normal,across,-normal,-across),axis=2)
        basis=np.concatenate((basis,basis[:,-1:]),axis=1)
        tube=nodes[:,:,None,:]+basis*self.radius
        self.data[:,:,:,:,:3]=tube.reshape(len(root),-1,3)[:,self.indices]
        self.data[:,:,:,:,3:6]=basis.reshape(len(root),-1,3)[:,self.indices]
        _update(self.mesh,self.data)

def fairing():
    """Chamfered maintenance fairing released from a lower service ring."""
    from spine import steel,shadow,grey,alloy,enamel
    k=Kit()
    k.box(0.,0.,0.,61.,112.,7.4,steel,82)
    for x in (-26.,-9.,8.,25.):
        k.box(0.,x,0.,15.8,116.,7.27,shadow,82)
        k.box(0.,x,4.21,14.92,108.,1.49,alloy,82)
        for y in (-39.04,0.,39.04):
            # Rolled outside sheets span a central channel. Frame edges are
            # made of beams so the bevels remain visible when seen end-on.
            k.box(0.,x,-4.04,16.81,38.92,2.18,enamel,82,t=y)
            k.box(0.,x,-5.28,14.26,35.21,.35,steel,82,t=y)
            k.box(0.,x,-5.47,13.55,34.46,.31,alloy,82,t=y)
            for side in (-1.,1.):
                k.box(0.,x+side*7.24,-5.39,.53,35.6,.72,grey,82,t=y)
                for j in range(15):
                    k.box(0.,x+side*7.26,-5.81,.27,.21,.17,steel,82,t=y-16.1+2.3*j)
            k.box(0.,x,-5.65,5.4,.55,.23,shadow,82,t=y+11.2)
            k.box(0.,x,-5.77,4.4,.27,.15,grey,82,t=y+11.2)
    # A recessed lock housing and a buckled thermal cover interrupt the seams.
    k.box(0.,-17.,-5.92,6.4,5.7,.94,steel,82,t=-4.8)
    k.box(0.,-17.,-6.43,4.5,3.87,.27,shadow,82,t=-4.8)
    for side in (-1.,1.):
        k.beam((-17.+side*1.7,-4.,-6.1),(-17.+side*6.7,-7.4,-8.1),1.14,grey,82,.47)
        k.beam((-17.+side*6.7,-7.4,-8.1),(-17.+side*10.1,-6.,-6.1),.83,alloy,82,.41)
    for s in (-1.,1.):
        k.box(0.,s*34.,2.36,1.86,113.,13.72,steel,82)
        k.box(0.,s*35.,3.45,.46,111.,11.21,alloy,82)
        for j in range(13):
            k.box(0.,s*34.6,2.46,1.54,1.64,12.72,grey,82,t=j*8.7-52.)
    for i in range(8):
        k.box(0.,0.,7.26,67.,1.82,4.73,grey,82,t=-52.+14.6*i)
        if i%2:k.beam((-29.,-52.+14.6*i,6.),(32.,-52.+14.6*(i-1),6.),1.52,alloy,82)
    # Change the firing angle of the skin relative to its long edge.
    tilt=-.38
    c,s=np.cos(tilt),np.sin(tilt)
    m=k.arrays()
    m[:,:6]=(m[:,:6].reshape(-1,3)@np.array(((c,0.,s),(0.,1.,0.),(-s,0.,c)))).reshape(-1,6)
    return m

def fairing_pose(t):
    u=t-2032.9
    p=V(98.7-33.7*u,-73.6+19.48*u,ring_z(t)-295.-76.*u-3.84*u*u)
    return p,-.287+.115*u



class Fallout:
    def __init__(self):
        m=power_head()
        self.head_tri=m[:,:3].copy().reshape(-1,3,3)
        self.head=gl.Mesh(m)
        self.fairing=gl.Mesh(fairing())
        rng=np.random.default_rng(53204)
        self.count=4086
        self.groups=(Shards(3370,_skins,rng,1.),Shards(644,_stiffeners,rng,1.19),
                     Shards(72,_frames,rng,1.94))
        self.lines=TornLines(rng)
        self.t=None
    def draw(self,draw,t):
        head=head_pose(t)
        if head is None:return
        draw(self.head,*head)
        if t>2026.:draw(self.fairing,*fairing_pose(t))
        if t<2030.:return
        if t!=self.t:
            self.lines.step(t)
            if t>2031.27:
                for group in self.groups:group.step(t)
            self.t=t
        here=V(0,0,ring_z(t))
        draw(self.lines.mesh,here)
        if t>2031.27:
            for group in self.groups:draw(group.mesh,here)

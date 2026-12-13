"""Parted short cut, in centimetres. The part, clumps, loose tips and
azimuths stay in head space, including for shots from behind the chair.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from headform import TAU,unit,clamp,smooth,grid,LOOK
Y0=5.026
Z0=-5.392
RY=11.37
# A short taper behind each ear, and the forehead seen between the locks.
bounds=np.array([
    (-180,-5.21),(-152,-5.12),(-128,-3.97),(-115,-1.68),(-105,.83),
    (-97,2.8),(-89,3.61),(-80,3.22),(-73,2.42),(-67,1.8),
    (-62,3.29),(-56,5.15),(-46,6.87),(-36,8.12),(-30,8.54),
    (-24,9.14),(-17,10.13),(-12,10.6),(-8,10.23),(-2,9.52),
    (8,9.23),(17,8.96),(25,8.81),(36,8.15),(45,7.57),(52,6.97),
    (57,5.73),(63,3.48),(69,2.27),(75,2.92),(84,3.68),(91,3.79),
    (99,2.98),(105,.85),(116,-1.74),(130,-4.61),(154,-5.08),(180,-5.21)])
level=PchipInterpolator(*bounds.T)
def rim(az):
    az=(az+np.pi)%TAU-np.pi
    return level(np.degrees(az))-1.081*smooth(1.364,.545,np.abs(az))+.127*np.cos(17.*az+.73)+.051*np.cos(32.*az-.09)
def tilt(az):
    return np.arcsin(np.clip((rim(az)-Y0)/RY,-.95,.95))
def form(az,b,dr):
    p=np.cos(b)
    x,y,z=p*np.sin(az),np.sin(b),p*np.cos(az)
    # Taller lobe to the wearer's left. Break the part with a shallow
    # irregular depression leading from the brow to the crown.
    side=smooth(.55,.89,y)
    bang=smooth(.1,.79,z)
    curl=.078*np.cos(12.*az+2.1*b)+.071*np.cos(16.*az-4.2*b)+.039*np.cos(29.*az-7.056*b)
    offset=dr+p*curl
    w=9.613+1.098*smooth(.12,.643,y)-1.166*smooth(-.06,-.64,y)
    x=x*(w+offset)-.22*side
    z=z*(11.822+offset-.635*side)+Z0
    y=Y0+y*(RY+offset)
    y+=.303*np.exp(-((x+4.48)/3.6)**2)*smooth(7.,16.,y)
    y+=1.137*np.exp(-((x-3.36)/4.46)**2)*smooth(8.,16.,y)
    y-=.238*side
    y-=.433*np.exp(-((x-.084)/2.29)**2)*smooth(13.17,16.574,y)
    y+=.677*np.exp(-((x-5.12)/2.53)**2)*smooth(10.13,15.464,y)*smooth(-5.6,.3,z)
    z+=.226*smooth(10.13,15.464,y)*smooth(-5.6,.3,z)
    x+=.159*smooth(8.3,14.4,y)*np.clip(x/6.,-1.,1.)
    z+=.434*bang*np.exp(-((y-10.18)/3.4)**2)
    xp=x+1.967-.315*smooth(-4.,-9.,z)+.057*np.sin(z*2.83)
    split=np.exp(-(xp/.703)**2)*smooth(9.733,14.14,y)*smooth(-8.9,-.3,z)
    y-=1.264*split
    cowl=smooth(12.36,16.63,y)
    y-=.331*np.exp(-((x-.73)/2.56)**2)*cowl
    y+=.666*np.exp(-((x+5.09)/2.59)**2)*cowl
    y+=.221*np.exp(-((x-5.87)/3.11)**2)*cowl
    y-=.132*smooth(11.7,16.9,y)
    z-=.54*split
    # Raise the swept lobe, and keep the taper above the ear broad. The
    # silhouette follows the same crown when viewed from the aisle.
    lift=smooth(9.11,16.78,y)
    y+=lift*(.389+.489*np.exp(-((x-3.36)/4.07)**2))
    x+=np.clip(x/5.91,-1.,1.)*smooth(7.19,12.02,y)*.297
    z-=.307*lift*smooth(-1.7,-8.67,z)
    # Forehead reveal, centimetres in front of the crown. Keep the
    # notch and the temple wisp attached on large turns.
    fringe=smooth(.03,4.32,z)*smooth(3.1,6.14,y)*smooth(14.12,9.31,y)
    root=np.exp(-((x+2.46)/2.449)**2)
    parting=np.exp(-((x+2.455)/1.156)**2)
    y+=fringe*(.597+.926*root+.584*parting+.46*smooth(.37,3.99,x))
    x-=fringe*(.082+1.348*root)
    z-=fringe*(.086+.318*parting)
    return np.stack([x,y,z],axis=-1)
def scalp(az,t,offset=.0):
    low=tilt(az)
    return form(az,low+(1.57071-low)*t,offset)
def atlas(az,t):
    return np.stack([(248+((az/TAU+.5)%1.)*1531)/2048.,(1041+clamp(t)*982)/2048.],axis=-1)
def normal(p):
    return unit((p-np.array([.0,Y0,Z0]))/np.array([93.,125.,131.]))
def pigment(tan,gain):
    # Store the tangent on the lower hemisphere and a negative dye key.
    # The tangent is undirected, so the reconstructed y <= 0 is sufficient.
    s=np.where(tan[...,1]>.0,-1.,1.)
    return np.stack([s*tan[...,0],s*tan[...,2],-1.-gain],axis=-1)
def style(a):
    u,t=np.meshgrid(np.linspace(-np.pi,np.pi,245),np.linspace(.0,1.,64))
    p=scalp(u,t,-.129)
    uv=atlas(u,t)
    edge=p[0];bot=edge.copy()
    bot[:,[0,2]]=edge[:,[0,2]]*.765+np.array([.0,Z0])*.235
    bot[:,1]+=.11
    low=bot.copy();low[:,1]+=1.986
    pp=np.concatenate([low[None],bot[None],p])
    n=normal(pp)
    col=pigment(unit(np.gradient(pp,axis=0)),np.full(n.shape[:2],.61))
    a.surface('06  Low taper',pp,23,tint=col.reshape(-1,3),
              uv=np.concatenate([uv[:1],uv[:1],uv]),n=n,wrap=True)
    rng=np.random.default_rng(71)
    def locks(az0,tip,start,splay,thick,width,count,steps,fluff=False,tuft=False):
        # The terminal flight direction is a property of a clump, not
        # independent noise per strand. Pigment and curvature have a second,
        # finer signal so the locks break up before the silhouette.
        n=len(az0)
        val=lambda d:np.repeat(np.atleast_1d(np.broadcast_to(d,(n,))),count)[:,None]
        rnd=lambda s:rng.normal(.0,s,(n*count,1))
        cl=lambda s:val(rng.normal(.0,s,n))
        f=np.linspace(.0,1.,steps)[None,:]
        spread=np.clip(rnd(.551),-1.,1.)
        a0=val(az0)
        b0=np.arcsin(np.clip((val(tip)-Y0)/RY,-.99,.99))
        b0+=rnd(.034)+np.square(spread)*(.048 if not fluff else .029)
        if tuft:b0+=.044*abs(spread)
        b1=val(start)+rnd(.034)
        b=b0+(b1-b0)*f
        swing=val(splay)
        # A gentle hook at the brow and overlapping, fanned-out roots.
        bend=cl(.038)+.038*np.cos(6.07*a0)+rnd(.012)
        az=a0+(swing+rnd(.019))*f**1.22+bend*np.sin(f*np.pi)-.029*smooth(-.188,.042,a0)*np.sin(f*TAU*.841)
        az+=spread*val(width)*(.697+.643*smooth(.0,.291,f))+.005*np.sin(9.28*f+cl(4.)+rnd(.48))
        out=val(thick)-.406*f**3-.329*smooth(1.39,1.563,b)+cl(.062)+rnd(.052)
        out+=np.sin(f*np.pi)*(cl(.091)+.242+rnd(.045))-.138*np.square(spread)
        out+=.039*np.sin(7.63*f+cl(3.)+rnd(.53))
        if fluff:
            out+=rnd(.154)+.29*np.sin(np.pi*f)
        if tuft:
            # Comb the outer edge of a wisp into a single point.
            az-=spread*val(width)*.515*(1.-smooth(.0,.213,f))
            out+=.134*(1.-f)**2
        p=form(az,b,out)
        tangent=unit(np.gradient(p,axis=1))
        base=normal(p)
        cross=unit(np.cross(tangent,base))
        N=unit(base+cross*(spread*.637+cl(.116)+rnd(.054))[...,None])
        radius=(.038 if not fluff else .011)*np.clip(1.+rnd(.22),.59,1.52)
        # Keep close shots clean without relying on alpha blending. A
        # narrow opaque blade tapers nearly to zero over the last 20%.
        R=np.clip(radius*(.057+.943*smooth(-.01,.239,f))*(1.-.394*f**3),.001,.041)
        if not fluff:
            inner=np.arange(n*count)[:,None]%count<3
            R=np.where(inner,(.116-.047*np.abs(spread))*(.071+.929*smooth(-.009,.189,f)),R)
            p=p-.025*inner[...,None]*base
        if tuft:
            R*=1.124
            R=np.maximum(R,(.096-.041*np.abs(spread))*smooth(-.014,.159,f)*
                         (np.arange(n*count)[:,None]%count<4))
        R[:,0]=.0013
        P=np.stack([p-R[...,None]*cross,p+R[...,None]*cross],axis=2)
        N=unit(np.stack([N-.13*cross,N+.13*cross],axis=2))
        low=tilt(az)
        coord=atlas(az,(b-low)/(1.57071-low))
        tint=np.clip(1.+cl(.169)+rnd(.106)+.088*np.cos(f*6.21+cl(3.)),.316,1.968)
        idx=grid(2,steps)[None]+np.arange(n*count)[:,None,None]*(2*steps)
        rgb=pigment(tangent,tint)
        a.add('07  Guided wisps' if fluff else '07  Overlapping locks',P,idx,24,
              np.repeat(rgb,2,axis=1).reshape(-1,3),np.repeat(coord,2,axis=1),N)
    # Per-lock fringe ends, in degrees and skull-local height.
    tips=np.array([(-81,2.69),(-76,2.13),(-70,1.46),(-67,1.154),
        (-64,1.969),(-60,3.256),(-57,4.242),(-52,5.36),(-48,5.78),
        (-44,5.94),(-40,6.65),(-36,7.35),(-32,7.51),(-29,7.75),
        (-26,8.009),(-23,8.489),(-20,8.617),(-17,8.673),(-14,9.211),
        (-8,8.255),(-4,7.977),(.5,7.83),(3.62,7.528),(6.421,7.481),
        (9.913,8.044),(13.18,7.336),(16.1,7.249),(20.4,7.258),
        (24.83,7.994),(28.5,7.819),(32.6,7.553),(36.67,7.781),
        (40.37,7.363),(44,6.977),(47.5,6.626),(52,6.19),(55,5.122),
        (59,4.041),(62,3.565),(66,1.823),(69,1.473),(72,2.109),(76,2.674),(81,3.064)])
    a0=np.radians(tips[:,0])
    a0+=.128*smooth(-.29,.3,a0)*smooth(1.16,.74,a0)
    tips[:,1]-=.117*smooth(1.16,.09,np.abs(a0))+.093
    tips[:,1]+=.338*smooth(.897,.109,np.abs(a0))
    tips[:,1]-=.501*np.exp(-((a0+.786)/.14)**2)
    tips[:,1]-=np.array([.0,.18,.5,-.17,.35,-.33,.23,.09,-.42,-.35,.03])[np.arange(len(a0))%11]
    split=np.radians(-16.)
    spray=np.clip(.972*(split-a0),-.897,.826)
    drift=np.where(a0<split,-.146,-.345)
    spray+=drift
    b=np.arcsin((tips[:,1]-Y0)/RY)
    locks(a0,tips[:,1],np.clip(b+.73+rng.normal(.0,.074,len(a0)),.61,1.323),
          spray,.341,.053,29,15)
    locks(a0-.007,tips[:,1]-.013,np.minimum(b+.573,1.21),spray*.842,.217,.062,5,13,True)
    # Fuller underlayer behind the separate points of the fringe.
    brow=np.radians([-65,-60,-55,-50,-46,-42,-37,-34,-31,-29,-26,-22,-19,
                      -12,-9,-6,-3,1,5,10,14,18,22,25,29,32,36,40,43,47,51,56,61])
    tang=np.clip((split-brow)*.892,-1.,.631)+np.where(brow<split,.019,-.226)
    tips2=rim(brow)-.329+.326*np.cos(12.722*brow+.417)
    tips2-=.433*np.exp(-((brow-.312)/.257)**2)
    locks(brow,tips2,tilt(brow)+.76,tang,.271,.082,24,14)
    a0=np.radians(np.linspace(80.,280.,87))
    spray=.238*np.sin(a0-.166)
    b0=tilt(a0)
    locks(a0,rim(a0)-.18,b0+.943,spray,.188,.077,19,11)
    # A few long combed pieces falling over the left temple
    a0=np.radians([-72,-64,-56,-54,-51,-43,-34,-31,-23,-22,-18,-10,1,7,17,23,34,39,44,51,54,59,67,73,78])
    height=np.array([1.14,.588,2.85,3.36,4.19,5.15,5.78,6.14,7.13,7.45,7.618,7.047,6.917,6.235,6.643,6.125,6.849,6.714,6.322,5.597,5.146,3.689,1.401,1.87,2.712])
    spray=np.clip(.865*(split-a0),-1.171,.529)+np.where(a0<split,.0,-.229)
    height+=.177
    locks(a0,height,rng.uniform(.812,1.071,len(a0)),spray,.396,.038,13,13)
    # Narrow split ends following the lock, with sparse flyaway tips.
    a1=np.radians([-57.7,-52.,-43.,-37.3,-28.,-22.7,-16.,-11.,1.,4.,7.,13.,16.,21.,24.,29.,32.,37.,43.,45.8,48.,51.,54.,57.,63.])
    tips1=np.array([3.48,3.97,5.337,5.93,6.739,6.87,7.48,7.755,7.145,6.726,6.398,6.993,6.714,6.372,6.018,6.67,6.589,6.13,6.262,6.421,6.072,5.883,5.296,4.324,2.156])
    spr=np.where(a1<split,.176,-.47)-.327*(a1+.18)
    locks(a1,tips1,rng.uniform(.619,1.164,len(a1)),spr,.399,.035,11,12,True)
    # Fine separate wisps continue past the denser, grouped undercoat.
    b0=np.radians(np.linspace(-64.,55.,71))+rng.normal(.0,.013,71)
    curve=np.clip((split-b0)*.851,-.943,.61)+np.where(b0<split,-.016,-.274)
    lip=rim(b0)-.416+.331*np.sin(b0*10.)+rng.uniform(-.523,.662,len(b0))
    locks(b0,lip,tilt(b0)+.661,curve,.268,.056,8,12,True)
    # Feathered sides instead of a disconnected cap above the ear.
    a0=np.radians([-86,-81,-79,-75,-72,-69,-66,-63,-59,-55,-52,-49,-47,-45,-42,-39,-35,-31,-29,-24,-22])
    height=rim(a0)-rng.uniform(.29,1.93,len(a0))
    locks(a0,height,tilt(a0)+rng.uniform(.39,.674,len(a0)),rng.uniform(.018,.266,len(a0)),.228,.049,13,13)
    a0=-a0[:10]
    height=rim(a0)-rng.uniform(.22,1.03,len(a0))
    locks(a0,height,tilt(a0)+rng.uniform(.422,.623,len(a0)),rng.uniform(-.267,-.131,len(a0)),.253,.038,12,13)
    # Upper layers sweep from the part to the temples. The rear continues
    # in the direction of growth around the occipital bone.
    for i in range(3):
        n=109
        a0=np.linspace(-np.pi,np.pi,n)+rng.uniform(-.04,.04,n)
        r=tilt(a0)
        forehead=smooth(1.99,.72,np.abs(a0))
        h=r+.07+.258*i+rng.normal(.0,.067,n)
        h+=np.where(forehead>0.,forehead*(.063+.065*i),.0)
        tgt=(Y0+RY*np.sin(h))
        spray=(.232*np.sin(a0-.1))*(1.-forehead)+forehead*.893*(split-a0)
        spray+=rng.normal(.0,.066,n)-.194*forehead*smooth(split,.11,a0)
        lift=.187+.061*i+.208*forehead+.139*np.sin(a0+1.)
        locks(a0,tgt,np.minimum(1.566,np.maximum(h+.597+.167*i,1.103)),spray,lift,
              .088,15,13)
        if i!=1:
            locks(a0,tgt-.092,np.minimum(1.563,np.maximum(h+.69,1.04)),spray,
                  lift+.133,.09,3,12,True)
    # The bangs separate into unequal points. A thin, solid underlock
    # holds at grazing angles and 1x sampling, fine tips sit above it.
    group=np.array([[-58.,4.26],[-52.,5.105],[-47.,5.41],[-43.,5.36],
        [-39.,5.89],[-35.,6.28],[-32.,6.50],[-28.,6.77],[-25.,7.23],[-21.,7.508],
        [-18.,7.73],[-12.,8.321],[-6.,7.855],[-1.,7.20],[5.,6.779],
        [9.,6.39],[12.,6.83],[18.,6.269],[21.,6.116],[24.,6.758],
        [31.,6.514],[34.,6.299],[40.,6.24],[43.,6.50],[49.,5.896],
        [52.,5.228],[55.,4.169],[59.,3.657],[63.,2.836]])
    group[:,1]+=np.where(group[:,0]<-16.,-.365,.147)
    a0=np.radians(group[:,0])
    bend=np.where(a0<split,.153-.291*(a0-split),-.511-.389*(a0-split))
    locks(a0,group[:,1],rng.uniform(.918,1.231,len(a0)),bend,.652,.061,17,16,tuft=True)
    # Fine flyaways crossing the crest in silhouette.
    a0=np.linspace(-np.pi,np.pi,61)+rng.uniform(-.05,.05,61)
    h=rng.uniform(.801,1.191,len(a0))
    angle=np.clip((split-a0)*.571,-1.07,.936)*smooth(2.187,.41,abs(a0))
    locks(a0,Y0+RY*np.sin(h),np.minimum(h+.607,1.565),angle,.659,.083,4,10,True)
    # Fine tapered strands cross the part and run over the locks.
    a0=np.radians([-30,-26,-21,-18,-17,-13,-11,-6,-3,-2,2,8,13,17,18,22,28,33,36,44])
    h=np.array([6.11,6.21,6.52,7.,7.39,6.717,6.434,7.162,6.27,6.781,6.42,6.27,6.31,6.0,6.11,6.18,6.41,6.29,6.541,6.174])
    bend=np.where(a0<split,.12,.0)-.428-.471*(a0-split)
    locks(a0,h,rng.uniform(.835,1.154,len(a0)),bend,.699,.047,7,13,True)

"""Camera-independent coiled and tapered hair. Scalp and fibres share UVs.

Fine helices grow around irregular main bundles. Orientations and radii are
in head coordinates, so the silhouette and texture are stable on turns.
"""
import numpy as np
from headform import unit,grid,smooth,clamp,TAU,scalp
def texcoords(az,t):
    return np.stack([(248.+np.mod(az/TAU+.5,1.)*1531.)/2048.,(1041.+clamp(t)*982.)/2048.],-1)
def knots(a):
    rng=a.rng
    count=1118
    # Sample a wrapped, staggered scalp lattice, denser at the hairline.
    index=np.arange(count)
    az=(np.mod(index*.61803398875,1.)-.5)*TAU+rng.normal(0,.018,count)
    u=(index+rng.uniform(.07,.93,count))/count
    t=(1.-np.sqrt(1.-u))*.936-.003
    root=scalp(az,t)
    N=unit((root-[0,4.6,-5.53])/[84.,121.,127.])
    east=unit(np.stack([np.cos(az),np.zeros(count),-np.sin(az)],1))
    north=unit(np.cross(N,east))
    east=unit(np.cross(north,N))
    crown=smooth(1.8,9.73,root[:,1])
    front=smooth(-.68,.903,np.cos(az))
    front_line=smooth(-.006,.165,t)
    lift=(.55+.45*front_line)*(.388+.632*crown)
    h=(1.287+.886*crown+.551*front)*lift*rng.uniform(.755,1.472,count)
    h*=1.+.125*np.sin(6.25*az+9.*t)+.083*np.cos(13.*az-2.*t)
    size=rng.uniform(.396,.813,count)*(.58+.42*lift)
    # Short coils cluster into swept tufts. Increase volume at the
    # brow and break the round contour with longer neighbouring tips.
    brow=smooth(.378,.897,np.cos(az))*smooth(7.62,10.21,root[:,1])*smooth(.742,.084,t)
    brow*=.77+.23*smooth(-.029,.139,t)
    flank=smooth(1.66,6.95,root[:,1])*smooth(12.28,9.44,root[:,1])
    wind=np.sin(24.*az+16.94*t)*.49+np.sin(11.792*az-9.37*t)*.279+np.sin(41.07*az)*.231
    tops=smooth(9.75,15.51,root[:,1])
    plume=smooth(.083,.74,wind)*(.18+.82*crown)
    h*=.786+plume*.458+.174*flank-.273*tops
    h+=brow*(1.031+.863*plume)+flank*.416
    size*=1.161+.138*brow
    side=-.352*front*crown+.177*np.sin(az*7.+t*18.)+rng.normal(.0,.126,count)
    upslope=.621+.249*front-.245*brow+.308*wind
    swept=unit(N+north*upslope[:,None]+east*side[:,None]+brow[:,None]*[.152,.129,.817])
    # Punctuate the dense short coils with separated, tightly gathered
    # locks. The tips open up just above the smooth outline of the cap.
    exposed=front*crown*smooth(.018,.135,t)
    peak=(np.mod(index*.3027756,1.)>.818).astype(float)
    peak*=crown*smooth(.011,.099,t)
    h=h*(1.-.161*exposed)+peak*(1.48+.713*front+.614*wind)*(1.-.479*tops)
    fringe=smooth(.75,.934,np.cos(az))*smooth(.334,-.076,t)
    h*=1.-.227*fringe
    brush=unit(N+east*rng.uniform(-.453,.49,(count,1))+north*.436+np.stack([.027*front,.091*front,front*.18],1))
    swept=unit(swept+peak[:,None]*(brush-swept)*.73)
    size*=1.+peak*.116-.216*fringe
    # Tangled coils end in round clusters. Avoid long needle-like
    # spikes when the visitor stands at the port side.
    h*=.967-.187*peak-.132*brow
    # Reduce the width at the sides. Preserve the off-centre curl
    # above the middle of the forehead and the individual flyaways.
    h*=1.-.199*np.sin(az)**2*smooth(.94,.67,t)
    h*=1.+.106*tops
    swept[:,0]*=1.-.219*flank
    swept[:,1]+=tops*.064
    swept=unit(swept)
    size*=.993+.071*peak
    # Coils at the sides flare toward the rim and separate from the
    # clump as their length increases. Retain the volume behind the ear.
    halo=smooth(2.84,9.34,root[:,1])*smooth(15.221,11.572,root[:,1])
    h+=halo*(.122+.562*peak+.198*np.abs(np.sin(az)))
    swept[:,0]+=.247*np.sin(az)*halo
    swept[:,1]+=.197*halo*(.513+.487*front)
    swept=unit(swept)
    swept=unit(.876*swept+.124*N)
    turn=rng.uniform(0.,TAU,count)
    orbit=TAU*rng.uniform(.712,1.58,count)
    def arc(s):
        S=s[None,:,None]
        phase=(turn[:,None]+orbit[:,None]*s[None,:])[:,:,None]
        shift=(np.cos(phase)*east[:,None]+np.sin(phase)*north[:,None])*(.131-.019*peak[:,None,None])*h[:,None,None]
        guide=root[:,None]+N[:,None]*(S-.16)*h[:,None,None]+(swept-N)[:,None]*(S**1.37)*h[:,None,None]
        guide[:,:,1]-=.278*crown[:,None]*(S[:,:,0]**2)
        guide[:,:,2]+=(.43*(1.-front[:,None])+.544*brow[:,None])*(S[:,:,0]**2)
        guide[:,:,1]+=peak[:,None]*(.791*(1.-tops[:,None])-.619*tops[:,None])*(S[:,:,0]**2)
        guide[:,:,0]+=np.sin(az)[:,None]*(flank*.136)[:,None]*(S[:,:,0]**2)
        return guide+shift*S**.74
    def grouped(name,P,n,rgb,uv):
        nf,nt,ns,_=P.shape
        faces=grid(ns,nt)[None]+np.arange(nf)[:,None,None]*(nt*ns)
        colors=np.broadcast_to(rgb,P.shape)
        st=np.broadcast_to(uv,(nf,nt,ns,2))
        a.add(name,P,faces,24,colors.reshape(-1,3),st,unit(n))
    # Soft, dark interior of each tapered bundle. Tips split into loose
    # coils below. Real geometry is retained at the back of the crown.
    phi=np.linspace(0.,TAU,7)[None,None,:]
    s=np.linspace(0.,1.,10)
    omega=phi+s[None,:,None]*3.61+turn[:,None,None]
    ring=east[:,None,None]*np.cos(omega)[...,None]+north[:,None,None]*np.sin(omega)[...,None]
    radius=size[:,None,None]*np.maximum(.0,1.-s[None,:,None]**2.81)**.359*(.867+.133*np.sin(phi*3.+s[None,:,None]*18.42))
    P=arc(s)[:,:,None]+radius[...,None]*ring
    n=N[:,None,None]*.726+ring*.752
    st=texcoords(az[:,None,None]+np.cos(omega)*.048,t[:,None,None]+np.sin(omega)*.022+s[None,:,None]*.025)
    val=rng.uniform(.314,.686,(count,1,1,1))*(.421+.717*s[None,:,None,None])
    grouped('08  Coiled undercoat',P,n,val*[[[[1.027,1.,.981]]]],st)
    for bunch in range(6):
        s=np.linspace(.041,1.023 if bunch<4 else 1.118,16)
        phase=rng.uniform(0.,TAU,(count,1))+s[None]*rng.uniform(9.2,19.6,(count,1))
        wing=east[:,None]*np.cos(phase)[:,:,None]+north[:,None]*np.sin(phase)[:,:,None]
        offset=size[:,None]*rng.uniform(.731,1.207,(count,1))*(1.-.446*s[None]**2.231)
        shape=arc(s)+wing*offset[:,:,None]
        shape+=((rng.normal(0.,.057,(count,1,3))+.025*N[:,None])*s[None,:,None]**2)*h[:,None,None]
        side=unit(np.cross(N[:,None],np.gradient(shape,axis=1)))
        rad=rng.uniform(.023,.071,(count,1,1))*(1.-.891*(s[None,:,None]/s[-1])**1.72)
        P=np.stack([shape-side*rad,shape+side*rad],axis=2)
        A=.759*N[:,None]+.552*wing
        n=np.stack([A-side*.421,A+side*.421],axis=2)
        val=rng.uniform(.782,1.816,(count,1,1,1))*(.767+.411*s[None,:,None,None])
        st=texcoords(az[:,None]+.043*np.cos(phase),t[:,None]+s[None]*.038+.011*np.sin(phase))
        grouped('09  Fine coils',P,n,val*[[[[1.083,1.,.934]]]],st[:,:,None])
    # Sparse fine fibres fan out ahead of the guide. Their root tangent
    # still follows the underlying scalp, including on reverse views.
    s=np.linspace(.06,1.,16)
    base=arc(s)
    for j in range(3):
        phase=rng.uniform(.0,TAU,(count,1))+s[None]*rng.uniform(9.,23.,(count,1))
        v=east[:,None]*np.sin(phase)[:,:,None]+north[:,None]*np.cos(phase)[:,:,None]
        radius=rng.uniform(.22,.68,(count,1,1))*(.56+.44*s)[None,:,None]
        u=s[None,:,None]
        scale=rng.uniform(.091,1.54,(count,1))*(.254+.746*halo[:,None])*(.72+.28*crown[:,None])
        newdir=unit(.481*swept+.427*N+.25*rng.normal(size=(count,3)))
        ext=newdir[:,None]*scale[:,None]*u**2.15
        P=base+ext+v*radius
        side=unit(np.cross(v,np.gradient(P,axis=1)))
        uv=texcoords(az[:,None]+.036*np.cos(phase),t[:,None]+s[None]*.052+.017*np.sin(phase))
        width=rng.uniform(.01,.034,(count,1,1))*(1.-.913*u**2.97)
        hair=np.stack([P-width*side,P+width*side],axis=2)
        A=.791*N[:,None]+.606*v
        n=np.stack([A-side*.372,A+side*.372],axis=2)
        val=rng.uniform(.965,1.897,(count,1,1,1))*(.663+.69*u[:,:,None])
        grouped('09  Curl ends',hair,n,val*[[[[1.114,1.,.92]]]],uv[:,:,None])
    hairline(a)
    # Raise the dense frontal coils and their shared undercoat as a
    # unit. Individual ringlets keep their taper at the new boundary.
    for _,v,_ in a.groups:
        if v[0,9] not in (23.,24.):continue
        x,y,z=v[:,:3].T
        w=smooth(-.832,3.562,z)*smooth(5.86,8.78,y)*smooth(14.413,10.227,y)
        rise=(.717+.224*np.cos(.573*x))*w
        v[:,1]+=rise
        v[:,2]-=.309*rise
def hairline(a):
    """Finer transition from the short crew cut to the temple."""
    rng=a.rng
    count=5612;steps=7
    u=np.linspace(0.,1.,steps)[None]
    az=rng.uniform(-2.713,2.713,(count,1))
    az+=np.sign(az)*.02*rng.normal(size=(count,1))
    fall=rng.uniform(.016,.062,(count,1))*(.774+.226*np.sin(az*4.31)**2)
    curve=-fall+rng.uniform(.036,.091,(count,1))*u
    arc=az+.0151*np.sin(az*5.2+u*2.4)+.027*u
    thickness=rng.uniform(.043,.144,(count,1))-.27*(1.-u)**1.6
    P=scalp(arc,curve,thickness)
    N=unit((P-[0.,4.47,-5.21])/[89.,122.,107.])
    width=rng.uniform(.0085,.023,(count,1,1))*(.077+u[...,None]**.74)
    side=unit(np.cross(np.gradient(P,axis=1),N))
    back=np.stack([P-side*width,P+side*width],2)
    faces=grid(2,steps)[None,:,:]+np.arange(count)[:,None,None]*(steps*2)
    tint=rng.uniform(.59,1.263,(count,1,1,1))*np.ones_like(back)
    coord=texcoords(arc,curve)
    a.add('08  Temple fibres',back,faces,24,tint.reshape(-1,3),np.repeat(coord,2,axis=1),
          unit(np.stack([N-side*.33,N+side*.33],axis=2)))

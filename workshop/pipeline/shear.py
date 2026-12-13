"""Two lengths cut into one scalp. Centimetres, head space.

The clipper guard follows the ear, not the projected contour. The longer
top uses transverse coordinates (part to temple and forehead to crown);
all guide curves and loose fibres are fixed in the same skull frame.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from headform import TAU,unit,grid,smooth,extension,LOOK,clamp
from functools import lru_cache
C=np.array([0.,4.,-5.354])
RAD=np.array([8.467,10.573,10.877])
def normal(p):return unit((p-C)/(RAD*RAD))
def uv(p,f):
    # Negative v denotes a three-dimensional groom with root pigments at
    # the vertices. It has no portrait texture lookup. u is tuft length.
    return np.stack([np.broadcast_to(f,p.shape[:-1]),np.full(p.shape[:-1],-2. if LOOK.get('hair_tint')=='sand' else -1.)],axis=-1)
def ribbons(a,label,p,n,tint,rad,weight):
    count,steps,_=p.shape
    tangent=unit(np.gradient(p,axis=1))
    side=unit(np.cross(tangent,n))
    S=side*rad[...,None]
    P=np.stack([p-S,p+S],axis=2)
    norm=unit(np.stack([n-side*.365,n+side*.365],axis=2))
    rgb=np.broadcast_to(tint[:,:,None],P.shape)
    ix=grid(2,steps)[None]+np.arange(count)[:,None,None]*(2*steps)
    a.add(label,P,ix,24,rgb.reshape(-1,3),uv(P,np.asarray(weight)[...,None]),norm)
@lru_cache(None)
def clipper(gold):
    return PchipInterpolator(
         [0.,9.,19.,28.,38.,43.,47.,51.,54.,57.,60.,64.,69.,75.,79.,86.,94.,101.,109.,121.,136.,152.,180.],
         [10.74,10.77,10.631,10.53,10.19,9.87,9.54,9.1,8.38,7.19,5.74,4.01,3.05,3.31,3.62,3.87,3.53,2.51,.42,-1.79,-2.82,-3.03,-3.084] if gold else
         [9.27,9.32,9.21,9.15,8.75,8.31,7.924,7.49,6.43,5.03,3.63,2.29,1.75,2.15,2.98,3.47,3.29,2.04,-.02,-2.73,-4.15,-4.89,-4.99])
@lru_cache(None)
def head_radius():
    """Sample a smooth horizontal distance field from the fitted surface.

    Units are radians and centimetres. A very small projected patch at
    the back is multivalued where the skull meets the neck. Keep those
    samples out of the ear and temple fit.
    """
    from headform import V,T,refine,uv_source
    from cervical import cap,contour
    from scipy.interpolate import LinearNDInterpolator
    from scipy.ndimage import gaussian_filter,distance_transform_edt
    face=refine(V,T,uv_source(),2,.251)[0]
    head=cap(contour())[0].reshape(-1,3)
    x,y,z=np.vstack((head,face)).T
    a=np.arctan2(x,z-C[2])
    r=np.hypot(x,z-C[2])
    keep=(y>-1.41)&(y<13.95)&(r>1.56)
    a,y,r=a[keep],y[keep],r[keep]
    support=np.c_[a,y]
    u=np.linspace(-np.pi,np.pi,457)
    v=np.linspace(.0,13.2,193)
    grid=LinearNDInterpolator(support,r)(*np.meshgrid(u,v))
    bad=~np.isfinite(grid)
    if np.any(bad):
        idx=distance_transform_edt(bad,return_distances=False,return_indices=True)
        grid=grid[tuple(idx)]
    return gaussian_filter(grid,(1.92,1.61))

def root_fit(P,t,blond,d):
    # Attach all three layers to the same temple and forehead, rather
    # than to the standard ellipsoid. Avoid a visible underside to the
    # front sweep in profile. Preserve the elevation of the hairline.
    from scipy.ndimage import map_coordinates
    x,y,z=np.moveaxis(P-C,-1,0)
    a=np.arctan2(x,z)
    r=np.maximum(.01,np.hypot(z,x))
    row=P[...,1]*192./13.2; col=(a+np.pi)*(228./np.pi)
    skin=map_coordinates(head_radius(),np.stack([row,col]),order=1,mode='nearest')
    front=smooth(.21,.908,np.cos(a))
    fade=smooth(-.018,.086,t)
    growth=-.038+.115*fade
    wave=.015*np.sin(59.*a+23.*t)+.014*np.cos(127.*a-26.*t)
    if blond:
        growth+=.265*smooth(.019,.302,t)
        influence=smooth(.337,.025,t)
    else:
        growth+=.659*smooth(.023,.292,t)+front*.256*smooth(.034,.243,t)
        influence=smooth(.48,.018,t)
    influence*=smooth(-.397,.99,P[...,1])*smooth(13.12,11.694,P[...,1])*smooth(2.35,1.597,abs(a))
    target=skin+growth+wave+d*(.186+.814*fade)
    delta=np.clip(target-r,-3.72,.97)*influence/r
    P[...,0]+=x*delta
    P[...,2]+=z*delta
    if not blond:
        # Profile the frontal sweep in elevation. An ellipsoid thickened
        # along its normal otherwise develops an overhang at the first
        # long locks. Keep the short hairs inside a continuous comb arc.
        y=P[...,1]
        forward=np.cos(a)
        wave=np.sin(21.3*a+2.088*y)*.054+.066*np.sin(2.13*a+.477*y)
        top=smooth(11.32,15.06,y)
        maximum=np.interp(y,[8.,9.5,10.,10.5,11.,11.5,12.,12.5,13.,13.5,14.,14.5,15.,15.5,16.,16.75],
                            [4.667,3.86,3.41,3.096,2.885,2.692,2.485,2.233,1.944,1.592,1.206,.764,.154,-.636,-1.804,-3.913])
        limit=(maximum-C[2]+wave+np.asarray(d)*(.276+.291*fade))*(1.-.038*np.sin(a)**2)
        qz=P[...,2]-C[2]
        dist=np.maximum(.01,np.hypot(P[...,0],qz))
        # The outer fibres keep a small amount of lift and a side part.
        weight=smooth(.537,.955,forward)*smooth(9.975,11.573,y)
        weight*=smooth(1.137,3.92,dist)
        blend=np.minimum(.167,np.maximum(-.709,(limit-dist)/dist))
        P[...,2]+=qz*blend*weight
        # Move the sides towards the back rather than narrowing the
        # temples. The tip of the crop must remain swept across the head.
        P[...,0]*=1.+blend*weight*(.101+.366*top)
        P[...,2]-=smooth(.034,.652,forward)*(1.-smooth(.671,.959,forward))*top*.766
    return P

def buzz(theta,t,blond,d=.0):
    arc=clipper(blond)(np.abs(np.degrees(np.arctan2(np.sin(theta),np.cos(theta)))))
    arc+=.075*np.cos(theta*7.81)+.046*np.sin(theta*17.55)+.046*np.sin(theta*29.+.78)+.019*np.cos(theta*70.)
    if blond:
        # The part ends close to the ear. Keep a vertical temple
        # between the sparse sideburn and the part.
        arc+=.187*np.sin(theta*2.7)
        front=smooth(.62,.99,np.cos(theta))
        temple=smooth(.52,.681,np.cos(theta))*smooth(.863,.735,np.cos(theta))
        side=smooth(-.07,-.63,np.sin(theta))
        arc+=.487*front+(.338+1.019*side)*temple
        arc+=.872*side*smooth(.427,.611,np.cos(theta))*smooth(.984,.735,np.cos(theta))
    else:
        # Trim the soft graduation over the forehead. This moves the
        # undercoat, the stubble and the roots of the long sections together.
        temple=smooth(.297,.865,np.cos(theta))
        arc+=temple*(.479+.162*np.sin(theta*3.14-.427))
        arc+=.137*np.exp(-((theta+.42)/.379)**2)
        arc+=.637*smooth(.05,.433,np.cos(theta))*smooth(.673,.29,np.cos(theta))
    rad=RAD if blond else (RAD+np.array([.122,.019,.035]))
    start=np.arcsin(np.clip((arc-C[1])/rad[1],-.98,.98))
    b=start+(np.pi*.499994-start)*t
    D=np.stack([np.cos(b)*np.sin(theta),np.sin(b),np.cos(b)*np.cos(theta)],axis=-1)
    lift=smooth(.036,.579,b)
    grade=smooth(-.017,.187,t)
    fringe=smooth(-.04,.59,np.cos(theta))*smooth(.778,1.,np.cos(theta))
    # The front plane meets the brow at a sharper angle than the back.
    top=smooth(.287,1.318,b)
    cut=.009+.048*grade+(.144 if blond else .557)*lift*grade
    cut+=(.048 if blond else .352)*top
    cut+=.019*np.cos(theta*48.+b*8.78)+.024*np.sin(theta*12.+b*14.19)
    cut+=.6*(1.-grade)*np.minimum(.0,t)
    P=C+D*(rad+(cut+d)[...,None])
    P[...,2]+=(.05 if blond else .171)*fringe*lift
    back=smooth(-7.23,-13.395,P[...,2])
    P[...,2]+=back*smooth(7.91,-3.11,P[...,1])*(2.22+.714*smooth(.0,-2.13,P[...,1]))
    P[...,0]*=1.-.054*back*smooth(7.29,-2.68,P[...,1])
    P[...,2]+=1.172*smooth(-.91,-3.87,P[...,1])*back
    if blond:P[...,0]*=1.-.029*smooth(9.34,4.52,P[...,1])
    else:
        # A broader crown and short upward flick above the temple.
        up=smooth(6.51,12.181,P[...,1])
        P[...,0]*=1.+.07*up
        P[...,1]+=up*(.714+.096*np.sin(theta*3.67)*np.cos(b))
        P[...,2]+=smooth(.234,4.521,P[...,2])*up*.626
        P[...,1]+=.434*smooth(.77,.225,t)*fringe-.238*smooth(.114,.012,t)*fringe
        P[...,1]-=.212*np.sin(theta*4.91)*fringe*(1.-top)
        fringeShift=(-.054+.072*np.cos(theta*13.)+.017*np.sin(theta*5.2))*smooth(.003,.853,np.cos(theta))
        P[...,1]-=fringeShift*(1.-smooth(.056,.779,t))
        P[...,2]+=.053*fringeShift*(1.-smooth(.03,.39,t))
        P[...,1]-=.364*up*top
        # Slight asymmetry where the two swept front sections meet.
        side=smooth(-.05,.6,np.cos(theta))
        P[...,1]+=.381*side*np.sin(theta*4.41+.36)*smooth(.29,.04,t)
        P[...,0]+=.453*side*top
        P[...,1]+=.22*top*np.sin(theta*3.31)*np.cos(b)
        P[...,0]*=1.-.032*up
        P[...,1]+=.176*up*np.sin(theta*2.91+.26)*np.cos(b)
        # Square off the crown, leaving a round silhouette in profile.
        edge=smooth(.46,1.33,b)
        P[...,1]-=.681*edge**1.3+.406*fringe*smooth(.312,.0,t)
        P[...,0]*=1.+.087*edge
        P[...,1]+=.113*np.sin(9.417*theta+5.*b)*edge*np.cos(b)
        P[...,1]+=.142*smooth(10.32,14.43,P[...,1])*smooth(7.2,1.26,P[...,2])
        # Open the temple arc, with a longer ridge slightly to one side.
        # Let the front fibres lift away from the close-trimmed crown.
        ridge=smooth(.352,.941,np.cos(theta))*smooth(.026,.238,t)*smooth(.798,.344,t)
        P[...,2]+=.338*ridge
        P[...,1]+=.228*ridge-.299*fringe*smooth(.268,.006,t)
        P[...,0]*=1.+.035*smooth(4.41,10.51,P[...,1])*smooth(15.271,12.198,P[...,1])
        # The two shorter corners fade first. A low wave combed
        # diagonally across the centre interrupts the clipper arc.
        hairline=smooth(.03,.411,np.cos(theta))*smooth(.243,-.016,t)
        tuck=smooth(.668,1.104,abs(theta))*smooth(1.514,1.267,abs(theta))
        P[...,1]+=hairline*(.174+.584*tuck-.313*np.sin(theta*3.72+.474))
        P[...,0]*=1.-.039*smooth(4.592,8.77,P[...,1])*smooth(14.3,10.542,P[...,1])
        P[...,1]-=.294*smooth(11.61,15.6,P[...,1])
        P[...,2]+=.22*ridge*np.cos(3.714*theta+.36)
        # Round the transition into the crown and trim the protruding
        # lip visible in profile. Avoid changing the radius over the ear.
        y=P[...,1];x=P[...,0];z=P[...,2]
        side=smooth(3.81,8.7,abs(x))
        high=smooth(8.491,13.487,y)
        taper=smooth(7.52,14.091,y)
        P[...,0]*=1.-.052*high*side+.029*smooth(2.,7.7,y)*(1.-taper)
        P[...,2]-=.728*high*smooth(.5,5.,z)
        P[...,1]+=(.932-.643*side)*taper-.381*side*high*smooth(-11.,3.,z)
        P[...,1]+=.114*np.sin(1.827*x+.431*z)*taper*smooth(.916,.227,top)
    P[...,0]*=1.+.029*smooth(.793,.297,b)*smooth(.174,.854,b)
    P[...,1]+=.124*fringe*lift+.076*lift*np.cos(3.*theta)*np.cos(b)
    P=root_fit(P,t,blond,d)
    if not blond:
        # The short crop rounds off behind the temples, with a small
        # asymmetric upsweep at the front of the part.
        corner=smooth(3.597,7.625,np.abs(P[...,0]))
        height=smooth(7.103,13.291,P[...,1])
        P[...,0]*=1.+.051*height*corner
        P[...,1]+=.273*height*(1.-.746*corner)
        P[...,1]+=.217*smooth(7.688,11.933,P[...,1])*smooth(14.214,11.262,P[...,1])*smooth(-1.03,2.03,P[...,2])
        P[...,1]+=.19*np.sin(P[...,0]*.618-2.731)*smooth(.261,.014,t)*smooth(.392,.938,np.cos(theta))
    else:
        # The shaved area frames the temple. Follow the grain towards
        # the part instead of drawing a straight wedge to the ear.
        corner=smooth(.131,.647,np.cos(theta))*smooth(.974,.618,np.cos(theta))
        P[...,1]+=.115*corner*smooth(.328,.024,t)
    return P
def pigment(P,t,blond):
    y=P[...,1];z=P[...,2];x=P[...,0]
    if blond:
        root=np.array([.143,.121,.102])
        fibre=np.array([.254,.217,.189])
        density=smooth(2.27,9.24,y)*.59+.41*smooth(.001,.198,t)
        color=fibre+(root-fibre)*density[...,None]
        ash=smooth(3.79,8.73,y)*smooth(9.848,7.96,y)
        tint=smooth(8.857,13.87,y)*(.63+.37*smooth(-15.48,-5.17,z))
        color+=ash[...,None]*[.012,.013,.014]+tint[...,None]*[.079,.058,.046]
        fade=smooth(.006,.219,t)*(.441+.559*smooth(3.518,10.863,y))
        fade=smooth(.0,1.,fade+.523*smooth(.015,.084,t)*smooth(8.12,10.62,y))
    else:
        color=np.array([.061,.053,.047])+smooth(1.99,12.52,y)[...,None]*[.029,.034,.038]
        fade=smooth(-.021,.124,t)*(.741+.259*smooth(.41,8.71,y))
        fade=.203+.797*fade
    skin=extension(P)
    skin+=smooth(3.5,7.729,y)[...,None]*np.array([.026,.018,.01])
    frontal=smooth(.07,3.29,z)*smooth(5.89,9.74,y)
    skin=skin*(.832-.258*frontal[...,None])
    return skin+(color-skin)*fade[...,None]
def fade(a,blond):
    rng=np.random.default_rng(28842)
    theta,t=np.meshgrid(np.linspace(-np.pi,np.pi,289),np.linspace(-.004,1.,92))
    p=buzz(theta,t,blond)
    N=normal(p)
    tone=pigment(p,t,blond)
    tone*=1.+(.081*rng.normal(size=t.shape)+.046*np.sin(theta*123.4-t*13.))[...,None]
    fold=p[:1].copy()-1.77*N[:1]*smooth(1.62,2.291,abs(theta[:1]))[...,None]-.34*N[:1]
    fold[...,1]+=.084+.174*smooth(.0,4.,fold[...,2])
    P=np.vstack([fold,p])
    color=np.vstack([tone[:1]*.936,tone])
    a.surface('06  Graduated cut',P,23,color.reshape(-1,3),uv=uv(P,-smooth(.135,-.01,np.vstack([t[:1],t]))),n=normal(P),wrap=True)
    count=15105 if blond else 16821
    theta=rng.uniform(-np.pi,np.pi,(count,1))
    q=rng.random((count,1))
    t=(q**1.736)*(.639 if blond else .979)-.026
    s=np.linspace(0.,1.,6)[None]
    reach=rng.uniform(.014,.07 if blond else .113,(count,1))
    angle=theta+s*(.021*np.sin(theta*2.74)+rng.normal(.011,.013,(count,1)))
    if not blond:
        angle-=s*.16*smooth(1.227,.131,abs(theta))*smooth(.021,.134,t+.068)
    u=t+s*reach
    h=rng.uniform(.024,.093 if blond else .159,(count,1))*(.36+.69*np.sin(s*1.973))-.09*(1.-s)**3
    if not blond:
        h+=.282*smooth(1.152,.197,np.abs(theta))*rng.uniform(.0,1.41,(count,1))*s
        angle+=.084*u*np.sin(1.7*theta+.74)*smooth(.116,.36,u)
        h+=.041*np.cos(theta*48.+t*13.)*np.sin(s*np.pi)
    points=buzz(angle,u,blond,h)
    radius=rng.uniform(.008,.029 if blond else .044,(count,1))*(1.-s**2*.926)
    tint=pigment(points,u,blond)*rng.uniform(.458,1.277,(count,1,1))
    ribbons(a,'07  Temple stubble',points,normal(points),tint,radius,.115-.369*smooth(.147,.002,u))
def crest(phi,t):
    """Arcs spanning the top. Increase the entry angle at the parted side."""
    sn=np.sin(phi);cs=np.cos(phi)
    low=10.71-.806*sn**2-.346*np.sin(phi*5.61)+.259*np.cos(phi*3.71)
    start=np.arcsin(np.clip((low-4.)/(RAD[1]*cs),.06,.956))
    b=start+(2.586-start)*t
    direction=np.stack([sn,cs*np.sin(b),cs*np.cos(b)],-1)
    slope=smooth(1.14,.64,np.abs(phi))
    fore=smooth(.83,.09,t)
    fullness=(.495+.916*fore)*(.26+.74*slope)+.174*np.cos(phi*5.91)*slope
    top=.821*fullness+.249*np.sin(3.39*phi+.51)*fore+.145*np.cos(phi*7.713)*fore
    P=C+direction*(RAD+fullness[...,None])
    P[...,1]+=.017+.093*top+.238*np.sin(2.53*phi+.413)*fore
    # Locks bend back towards the root line at both temples instead of
    # extending sideways like the brim of a cap.
    entry=smooth(.432,.004,t)
    P[...,1]-=(.942+.154*sn)*entry
    P[...,0]*=1.+.082*fore-.064*entry*sn**2
    P[...,2]-=(.213+.996*entry+.204*sn**2)*fore
    P[...,2]+=.316*np.cos(3.93*phi+.71)*fore
    P[...,0]-=.062*fore*(1.-sn**2)
    # Slight asymmetry under the part. Carry the long swept ridge above
    # the temple rather than combing the entire head into a round cap.
    shelf=smooth(.03,.38,phi)*smooth(.992,.665,phi)*smooth(.767,.083,t)
    lift=smooth(.026,.243,t)*smooth(.864,.396,t)
    P[...,0]+=.344*shelf
    P[...,1]+=.588*lift+.377*shelf+.137*fore
    P[...,2]+=.733*fore+.263*shelf
    P[...,2]-=.481*smooth(.091,-.106,t)
    # Shorter front taper and a distinct channel separating the swept
    # crest from the close grade, visible from above and from the ear.
    groove=np.exp(-((phi-.606+.109*t)/.114)**2)*smooth(.801,.03,t)
    P[...,1]-=.601*groove+.328*lift
    P[...,2]-=.348*groove+.264*fore
    P[...,1]+=.143*np.sin(6.51*phi+7.641*t)*fore
    P[...,0]-=.216*fore*(1.-np.abs(sn))
    P[...,2]-=.209*entry*(1.-sn**2)
    # A flattened upper sweep with a loose forelock, rooted above the
    # brow. Let both the dark lining and each fibre follow the same path.
    P[...,1]+=.487*smooth(.219,-.003,t)*smooth(.921,.467,abs(phi))
    P[...,1]-=.575*smooth(10.57,15.924,P[...,1])
    P[...,0]-=.233*fore*smooth(.932,.452,abs(phi))
    P[...,0]-=.189*smooth(.0,-.72,phi)*smooth(.842,.251,t)
    P[...,1]+=.293*smooth(.016,-.61,phi)*smooth(.793,.25,t)
    P[...,0]*=1.+.038*smooth(6.,13.18,P[...,1])
    P[...,2]-=.212*fore
    P[...,1]+=.146*fore*np.sin(10.77*phi+8.167*t)
    return P
def comb(a):
    # The overhang under the swept fringe is a dark undercoat; lengths
    # grade to individual flyaways along the trailing edge.
    rng=np.random.default_rng(66389)
    phi,t=np.meshgrid(np.linspace(-.934,.863,103),np.linspace(.0,1.,121))
    p=crest(phi,t)
    N=normal(p)
    border=np.minimum.reduce([t,1.-t,.863-phi,.934+phi])
    p-=N*(.142+1.46*smooth(.227,.009,border)+1.34*smooth(.516,.943,t))[...,None]
    p-=N*(.69*smooth(.527,.974,np.abs(phi)))[...,None]
    shade=(.59+.344*smooth(.0,.141,t))*(.754+.221*np.cos(t*138.1+phi*3.48)**2)
    color=shade[...,None]*[.225,.186,.152]
    a.surface('08  Crest undercoat',p,23,color.reshape(-1,3),uv=uv(p,.869),n=N)
    s=np.linspace(.0,1.,26)[None]
    for kind,count in enumerate((1246,2357,749)):
        layer=rng.uniform(.0,1.,(count,1))
        seed=rng.uniform(.0,1.,(count,1))
        front=seed**(1.498 if kind!=2 else 2.161)
        start=rng.normal(.747,.102,(count,1))
        # Some locks start at interior guides. Direction at the part, and
        # elevation towards the crown, both change with row depth.
        start-=rng.uniform(.11,.81,(count,1))*smooth(.16,.53,front)
        end=rng.uniform(-1.026,-.662,(count,1))
        if kind==2:
            start=start-.16*rng.random((count,1))
            end=rng.uniform(-.961,-.582,(count,1))
        wave=(.018+.029*layer)*np.sin(4.473*s+front*12.814)
        phi=(start+(end-start)*s+.041*np.sin(5.486*s+front*3.))*1.
        curve=front*(.671 if kind==2 else .756)
        fluke=np.sin(5.35*s+2.041*front+1.536)*.035
        t=curve+(.242*s+.033)*smooth(.08,.387,front)+wave+fluke
        t+=.044*s**2-.012*np.sin(np.pi*s)
        t+=rng.normal(.0,.025 if kind==2 else .0087,(count,1))*np.sin(s*4.373)
        t=np.minimum(t,.93)
        P=crest(phi,t)
        N=normal(P)
        taper=np.sin(np.pi*s).clip(.0,1.)**.882
        lift=(-.472-.071*rng.random((count,1)))+(layer*.457+.125+.324*taper)
        lift+=(.106+.098*np.sin(front*55.4))*np.sin(7.9*s+front*8.01)
        lift+=.096*np.cos(19.2*s+front*22.019)*taper
        lift-=.831*smooth(.607,.948,t)+.727*smooth(.663,.977,np.abs(phi))
        lift+=kind*(.078+.031*layer)
        lift-=.493*smooth(.064,-.027,t)
        lift+=.186*np.sin(51.67*front+3.56*s)*smooth(.507,.167,front)
        lift-=.161*smooth(.333,.784,front)
        lift+=.122*np.sin(34.711*front+4.144*s)
        lift+=.117*np.cos(124.77*front+4.449*s)*smooth(.49,.137,front)
        lift+=.096*np.sin(front*51.2+s*2.778)*taper-.251*smooth(.52,.037,front)*s**2
        if kind==2:lift+=rng.uniform(.0,.263,(count,1))*s
        P+=N*lift[...,None]
        shade=(.461+.439*smooth(.0,.428,s)+.212*layer)*rng.uniform(.71,1.268,(count,1))
        shade*=1.+.216*np.sin(73.*front+3.467*s)+.143*np.cos(8.2*s-31.331*front)+.155*np.sin(167.71*front+8.421*s)
        shade*=.43+.57*smooth(.904,.487,t)*smooth(1.093,.539,np.abs(phi))
        shade*=.729+.331*smooth(.008,.127,t)
        tint=shade[...,None]*[.343,.283,.223]
        radius=rng.uniform(.51,1.33,(count,1))*(.071,.031,.014)[kind]*(.991-.926*s**3)
        ribbons(a,'09  Swept fibres',P,N,tint,radius,.999)
def sweep(a):
    # The hair lies slightly diagonally above the fade. The clumps follow
    # the scalp at their roots, with separate tapered tips at the hairline.
    rng=np.random.default_rng(207)
    for layer,count in ((0,2236),(1,1484)):
        cluster=np.repeat(np.linspace(-1.513,1.44,79),1+count//79)[:count,None]
        az=cluster+rng.normal(.0,.094,(count,1))
        length=rng.uniform(.106,.327,(count,1))
        loc=.85*rng.random((count,1))**1.64-.042
        if layer:loc=.36*rng.random((count,1))**1.53-.051
        s=np.linspace(0.,1.,10)[None]
        rise=np.sin(s*np.pi)
        curl=.028*np.sin(6.*s+cluster*4.+loc*6.6)*rise
        t=loc+s*length
        t=np.minimum(.994,t)
        di=s*(.428+.119*np.cos(cluster*4.33)+.098*np.sin(7.7*loc))
        arc=az+di+curl+rng.normal(.0,.031,(count,1))*s
        height=(.064+.077*layer+rng.uniform(.0,.199,(count,1)))*rise
        height+=.094*np.cos(26.*az-5.*t)+.065*np.cos(38.*az+4.*t)
        height+=(-.031+.127*layer)*(.5+.5*rise)
        height+=.153*smooth(.0,.207,t)*rise
        height+=.209*smooth(.97,.24,np.abs(az))*smooth(.02,.35,t)*smooth(.831,.437,t)
        p=buzz(arc,t,False,height)
        nr=normal(p)
        radius=rng.uniform(.021,.059 if not layer else .033,(count,1))*smooth(-.044,.361,s)*(.989-.862*s**3)
        gray=(.693+.167*np.sin(cluster*37.58)+.131*np.cos(loc*21.396+5.11*az))*rng.uniform(.51,1.676,(count,1))
        tint=gray[...,None]*[.098,.09,.085]+np.zeros_like(p)
        ribbons(a,'08  Short brushed fringe',p,nr,tint,radius,.339)
    # Individual temple locks comb toward a common part. Preserve a
    # small number of silver fibres, mostly at the tapered side.
    count=1224
    u=rng.uniform(.0,1.,(count,1))
    root=rng.uniform(-1.29,.06,(count,1))
    f=np.linspace(0.,1.,15)[None]
    arcs=root+(.477+.614*np.sin(np.pi*u)+.127*np.sin(13.*root))*f
    curl=np.sin(np.pi*f)
    t=.094+u*.341+f*.093+.031*np.sin(arcs*5.411+1.741*u)-curl*.133
    z=.071+.264*curl+.078*np.cos(14.*u+6.*arcs)
    P=buzz(arcs,t,False,z)
    radius=rng.uniform(.013,.035,(count,1))*(.052+.948*curl**.66)
    steel=rng.uniform(.0,1.,(count,1))
    tint=(.671+.216*np.sin(74.3*u+arcs*6.11)+.371*steel+.49*(steel>.951))[...,None]*[.093,.089,.087]
    ribbons(a,'08  Combed front',P,normal(P),tint,radius,.736)

def down(a,gold):
    # Tapered individual hairs at the last millimetres of the hairline.
    # Fan the roots out in head space. Keep the ends finer than the body.
    rng=np.random.default_rng(781842)
    count=1792 if not gold else 1570
    s=np.linspace(0.,1.,6)[None]
    ring=rng.uniform(-1.338,1.371,(count,1))
    if gold:
        ring=(.31+.772*np.abs(ring))*np.sign(ring)
    y=rng.uniform(-.039,.04,(count,1))+rng.uniform(.046,.166,(count,1))*s
    sweep=rng.uniform(.033,.144,(count,1))
    wave=rng.normal(.0,.0167,(count,1))*np.sin(np.pi*s)
    direction=ring+s*sweep*(-1. if gold else 1.)+.436*wave
    p=buzz(direction,y,gold,.099*np.sin(np.pi*s))
    n=normal(p)
    p+=n*(.097*np.sin(np.pi*s)+.038+rng.uniform(.0,.065,(count,1)))[...,None]
    salt=rng.normal(.0,.049,(count,1))+rng.uniform(.047,.257,(count,1))*(s*.513+.487)
    tint=np.array([.234,.194,.159] if gold else [.053,.049,.047])*(.93+salt[...,None])
    radius=rng.uniform(.009,.027,(count,1))*(.909-.832*s**2)
    ribbons(a,'10  Feathered roots',p,n,tint,radius,-.692+.792*s)
def style(a):
    gold=LOOK.get('hair_tint')=='sand'
    fade(a,gold)
    if gold:comb(a)
    else:sweep(a)
    down(a,gold)

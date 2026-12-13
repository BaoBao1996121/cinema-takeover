"""Construct one deformable facial mesh with open apertures, corneas and an oral cavity.

The identity mesh and UVs never change with the source camera. Capture data
contains only scalar controls and head / camera transforms. All positions cm.
"""
import os,json
import numpy as np
from headform import ASSETS,Actor,unit,V,T,RIM,refine,uv_source,smooth,clamp,normals
LU=[33,246,161,160,159,158,157,173,133]
LD=[33,7,163,144,145,153,154,155,133]
RU=[362,398,384,385,386,387,388,466,263]
RD=[362,382,381,380,374,373,390,249,263]
MU=[78,191,80,81,82,13,312,311,310,415,308]
MD=[78,95,88,178,87,14,317,402,318,324,308]
OU=[61,185,40,39,37,0,267,269,270,409,291]
OD=[61,146,91,181,84,17,314,405,321,375,291]
LOOPS=[(LU,LD),(RU,RD),(MU,MD)]
BLACK=np.logical_or.reduce([np.isin(T,a+b).all(axis=1) for a,b in LOOPS])
F=T[~BLACK]
UV=uv_source()*.5
NAMES=['Blink.R','Blink.L','LookAcross','LookUp','LipGap','Brow.R','Brow.L',
       'Smile','Funnel','JawForward','Squint','BrowInner','JawSide',
       'Width','Roll','LipHeight','UpperShift','Corner.R','Corner.L','EyeWide.R','EyeWide.L']
def center(P):
    up=P[MU];dn=P[MD]
    mid=up*.49+dn*.51
    mid[:,2]+=.033
    e=np.sin(np.linspace(0,np.pi,len(MU)))
    mid[:,2]-=.033*(1-e)
    P[MU]=mid+np.outer(e,[0.,.0013,.0123])
    P[MD]=mid+np.outer(e,[0.,-.0013,0.])
    return P
BASE=center(V.copy())
def sculpt(weights):
    l,r,gx,gy,m,b0,b1,s,p,j,q,i,a,w,roll,h,up,c0,c1,e0,e1=weights
    Z=BASE.copy()
    x,y,z=BASE.T
    fx=np.abs(x)
    def blob(x0,y0,sx,sy):return np.exp(-((x-x0)/sx)**2-((y-y0)/sy)**2)
    for k,(sign,upper,lower,blink,brow,wide) in enumerate(((-1,LU,LD,l,b0,e0),(1,RU,RD,r,b1,e1))):
        xc=sign*(3.06+.104*k)
        yc=2.79+.087*k
        hood=blob(xc,yc+.361,1.38,.422)
        bag=blob(xc,yc-.462,1.31,.434)
        browzone=blob(xc*.972,4.61+.095*k,2.07,1.263)
        arch=blob(xc*.625,4.693,1.671,1.102)
        Z[:,1]+=brow*browzone*.86+i*arch*.156
        Z[:,2]+=brow*browzone*.122
        Z[:,1]+=(.126*wide-.609*blink)*hood+(.146*blink+.158*q-.097*wide)*bag
        Z[:,2]+=blink*(hood*.163+.092*bag)
        Z[:,1]+=blob(xc*1.15,1.479,1.666,1.12)*(q*.147+s*.233)
        U=BASE[upper];D=BASE[lower]
        # Symmetric contact line with a slight wrapped bow. The two lids
        # share every point at full closure and keep their own fixed UVs.
        sh=np.sin(np.linspace(.0,np.pi,len(upper)))
        close=U*.225+D*.775+np.outer(sh,[0.,-.061,.144])
        top=U+(close-U)*blink+np.outer(sh,[0.,.218*wide,.033])
        low=D+(close-D)*blink+np.outer(sh,[0.,.086*q-.109*wide,.034])
        Z[upper]=top;Z[lower]=low
    # Lower face: an opening jaw and a deformable ring round each lip. The
    # lower cheek moves with the mandible, not with the tip of the nose.
    lower=smooth(-3.938,-4.941,y)
    taper=smooth(7.66,2.81,fx)*smooth(-2.262,3.961,z)
    cheek=blob(0.,-4.691,3.594,1.31)
    lip=blob(0.,-4.144,2.70,1.06)
    corner=blob(-2.23,-4.43,.93,1.06)*c0+blob(2.23,-4.43,.93,1.06)*c1
    spread=blob(0.,-4.493,3.199,1.684)
    central=blob(0.,-4.17,1.984,1.616)
    chin=lower*taper
    motion=smooth(-8.72,-6.847,y)
    Z[:,1]+=m*(.139*central*(1.-lower)-lower*(.541*taper+.209*central))*motion
    Z[:,1]+=(up*.36+roll*.15)*(1.-lower)*lip
    Z[:,2]+=chin*(j*.394-m*.139)*motion
    Z[:,0]+=a*.386*chin*motion
    Z[:,0]+=x*spread*(.211*w-.256*p+.235*s)
    Z[:,1]+=s*.713*(blob(-2.39,-4.21,1.926,1.698)+blob(2.39,-4.21,1.926,1.698))
    Z[:,1]+=corner*.508+h*.418*spread
    Z[:,2]+=p*(lip*.63+cheek*.066)-roll*.228*lip
    # Corners, wet line and vermilion. Force the lips to meet exactly, even
    # with strong protrusion. Width and gap are independent speech channels.
    for lower,ids in enumerate([MU,MD]):
        X,Y,Z0=BASE[ids].T
        u=np.abs(X/2.202)
        f=np.maximum(0.,1.-u**1.86)**.838
        f[0]=f[-1]=0.
        b=smooth(.26,2.111,np.abs(X))
        rim=(1.-u*u)
        bias=np.where(X<0.,c0,c1)
        Z[ids,0]=X*(1.+.173*w-.20*p+.21*s)+a*m*.094*f*lower
        Z[ids,1]=Y+(.173-lower)*f*m-.179*(1.-f)*m+s*b*.601+bias*b*.463+h*.417+up*.177*f
        Z[ids,2]=Z0+.65*p-.16*p*u**2-.171*roll+(j*.16-.099*m)*lower*f-.073*s*b
    # Shape corrections are damped at the boundary; the adjoining scalp
    # receives its jaw motion from the same function in the vertex shader.
    Z[RIM]=V[RIM]
    return Z

def edge(v,ids):
    a=np.linspace(0.,len(ids)-1,(len(ids)-1)*4+1)
    return np.stack([np.interp(a,np.arange(len(ids)),c) for c in v[ids].T],axis=1)
def eyes(a,Z,w):
    # The limbus is a recessed surface. The rolled edges of both mobile
    # lids cover it. The two under-surfaces collapse together at a blink.
    rng=np.random.default_rng(3367)
    for j,(top,low) in enumerate(((LU,LD),(RU,RD))):
        sign=j*2.-1.
        U,D=edge(Z,top),edge(Z,low)
        t=np.linspace(.0,1.,len(U))
        taper=np.sin(np.pi*t)**.638
        inner=(1.-t) if j else t
        opening=1.-w[j]
        thickness=taper*opening
        # The eyeball lies behind the skin at both edges. The medial and
        # lateral canthi have very little depth, preventing pinched corners.
        upper=U+np.stack([sign*.039*taper,-.062*thickness,-.136*taper],axis=-1)
        lower=D+np.stack([sign*.039*taper,.046*thickness,-.112*taper],axis=-1)
        u,v=np.meshgrid(t,np.linspace(0.,1.,17))
        p=upper*(1.-v[:,:,None])+lower*v[:,:,None]
        arc=np.sin(np.pi*u)*np.sin(np.pi*v)
        p[:,:,2]+=.082*arc*opening
        p[:,:,0]-=sign*.032*arc
        uv=np.stack([u,v],axis=-1)
        a.surface('Cornea',p,51+j,uv=uv,flip=True)
        f=np.linspace(0.,1.,7)[:,None,None]
        for k,(start,end) in enumerate(((U,upper),(D,lower))):
            roll=start*(1.-f)+end*f
            curve=np.sin(np.pi*f[:,:,0])
            roll[:,:,1]+=(-1. if not k else 1.)*.025*curve*thickness
            roll[:,:,2]+=.031*curve*taper
            tc=np.stack(np.meshgrid(t,f.ravel()),axis=-1)
            a.surface('Lid margin',roll,57+k,uv=tc,flip=k==0)
        line=U+[.0,-.009,.012]
        a.pipe('Lashes',line,.003+.031*taper*(1.081-.631*inner),55,(.073,.047,.033),8)
        line=D+[.0,-.003,.003]
        a.pipe('Tear line',line,.003+.014*taper,56,(.297,.167,.132),7)
        # A few dozen tapered sub-millimetre lash ribbons follow the lid.
        # Their root positions never detach from the outline at a blink.
        n=52
        a0=(np.arange(n)+rng.uniform(.04,.904,n))/n
        d=a0 if j else 1.-a0
        root=np.stack([np.interp(a0,t,q) for q in U.T],axis=-1)
        taper=np.sin(np.pi*a0)**.48
        length=rng.uniform(.138,.385,n)*(.821+.324*d)*taper
        side=sign*(.17+.61*d+rng.normal(0.,.139,n))
        q=np.linspace(0.,1.,6)[:,None]
        delta=np.stack([side*q,(.69*q*q+.071*q-1.128*q*w[j])*(1.-.369*d),(.991*q-.146*q*q)*np.ones(n)],axis=-1)
        center=root+delta*length[None,:,None]
        half=(1.-q)**.91*taper*rng.uniform(.003,.012,n)
        strand=np.stack([center,center.copy()],axis=2)
        strand[:,:,0,0]-=half
        strand[:,:,1,0]+=half
        strand=strand.transpose(1,0,2,3)
        tri=np.array([[0,1,2],[1,3,2]])[None,None]+2*np.arange(5)[None,:,None,None]+12*np.arange(n)[:,None,None,None]
        normal=np.broadcast_to([.0,.726,.688],strand.shape)
        a.add('Eyelashes',strand,tri,55,(.078,.054,.046),n=normal)

def cavity(a,Z,w):
    U,D=edge(Z,MU),edge(Z,MD)
    gap=w[4]
    t=np.linspace(-1.,1.,len(U))
    ar=1.-t*t
    um=U.copy();dm=D.copy()
    for line,sign in ((um,1.),(dm,-1.)):
        line[:,2]-=.31+.412*ar
        line[:,1]+=sign*(.181*ar+.032)
        line[:,0]*=1.041
    for edge0,deep,sign in ((U,um,1.),(D,dm,-1.)):
        t1=np.linspace(.0,1.,8)[:,None,None]
        pts=edge0*(1-t1)+deep*t1
        pts[:,:,1]-=.056*np.sin(np.pi*t1[:,:,0])*sign*ar
        tint=np.broadcast_to(np.array([.075,.023,.021])+(.125,.060,.052)*(1.-t1)**3,pts.shape)
        a.surface('Wet line',pts,53,tint=tint.reshape(-1,3),flip=(sign<0))
    u,v=np.meshgrid(np.linspace(-1.,1.,len(um)),np.linspace(0.,1.,19))
    patch=um*(1-v[:,:,None])+dm*v[:,:,None]
    patch[:,:,2]-=1.763*np.sin(v*np.pi)*ar
    patch[:,:,0]*=1.+.117*np.sin(v*np.pi)
    a.surface('Mouth',patch,53,(.055,.019,.018),flip=True)
    # The rows follow two different jaw frames. Buried tooth roots produce
    # a continuous row and lips occlude them naturally at low gape.
    for row in range(2):
        for sign in (-1.,1.):
            lastx=0.
            widths=np.array([.794,.623,.581])*(1.-row*.167)
            for k,width in enumerate(widths):
                x=lastx+.488*width
                lastx+=width
                theta=sign*x*.543
                X=sign*x*(1.-.064*x*x)
                z=5.387-.248*x*x-row*.193
                z+=row*(.086*w[9]-.081*gap)
                # Ivory under the upper lip receives very little key light.
                y=-3.777-.07*x*x-.034*gap if row==0 else -4.814-.475*gap-.054*x*x
                dy=.611 if row==0 else .428
                col=(.572,.542,.502) if row==0 else (.43,.382,.346)
                u,b=np.meshgrid(np.linspace(-np.pi,np.pi,16),np.linspace(-np.pi/2,np.pi/2,14))
                def shape(q):return np.sign(q)*np.abs(q)**.388
                dx=.541*width*shape(np.sin(u)*np.cos(b));dz=.197*shape(np.cos(u)*np.cos(b))
                pts=np.stack([X+dx*np.cos(theta)+dz*np.sin(theta),y+dy*shape(np.sin(b)),z+dz*np.cos(theta)-dx*np.sin(theta)],axis=2)
                a.surface('Incisors',pts,54,col,wrap=True)
    a.ellipsoid('Tongue',[0.,-4.847-.67*gap,4.338],[1.81,.488,.591],53,(.19,.074,.061),sx=26,sy=16)

def geometry(w):
    a=Actor()
    Z=sculpt(w)
    X,tri,uv=refine(Z,F,UV,2,.251)
    a.add('Skin',X,tri,20,uv=uv)
    eyes(a,Z,w)
    cavity(a,Z,w)
    xyz=[];f=[];off=0
    for key,pts,tr in a.groups:
        xyz.append(pts);f.append(tr+off);off+=len(pts)
    return np.ascontiguousarray(np.concatenate(xyz),np.float32),np.ascontiguousarray(np.concatenate(f),np.uint32)
def bake():
    print('Removed',int(BLACK.sum()),'sealed triangles')
    base,faces=geometry(np.zeros(len(NAMES)))
    delta=[];ids=[]
    for j in range(len(NAMES)):
        if j in (2,3):continue
        v,tri=geometry(np.eye(len(NAMES))[j])
        assert np.array_equal(tri,faces)
        delta.append(v[:,:6]-base[:,:6]);ids.append(j)
    result=dict(vertices=base,triangles=faces,deltas=np.array(delta),names=np.array(NAMES),channels=np.array(ids))
    print('Animated vertices',len(base),'faces',len(faces),'shapes',len(ids),flush=True)
    np.savez_compressed(ASSETS/'expression.npz',**result)
if __name__=='__main__':bake()

"""The seated rider's two hands and bouquet. No billboards or alpha cards."""
from craftwear import *
from seated import loft
FLESH=color((108,74,58));FILLET=color((123,85,67));NAIL=color((88,63,53))
def digit(a,index,path,r0,side,up):
    line=np.array(path)
    shape=spl(line,np.linspace(0.,1.,24),arc=True)
    tangent=strip_normal(shape)
    radii=spl([.91*r0,1.04*r0,1.05*r0,.933*r0,.871*r0,.852*r0,.831*r0,.838*r0,.8*r0,.72*r0,.522*r0,.19*r0,.019*r0],np.linspace(0.,1.,24),monotone=True)
    k='61   '+side+' fingers'
    n=unit(up-tangent[0]*np.dot(up,tangent[0]))
    u,v=passing(shape,n,True)
    phi=np.linspace(0.,TAU,19)
    p=shape[:,None,:]+radii[:,None,None]*(xp(np.cos(phi),.918)[None,:,None]*u[:,None,:]+.952*xp(np.sin(phi),.86)[None,:,None]*v[:,None,:])
    tint=np.ones_like(p)*(FLESH if side=='L' else FILLET)
    tint*=np.interp(np.linspace(0,1,len(p)),[0.,.24,.32,.51,.67,.74,.83,.99],[.89,1.,1.155,.946,1.095,.96,1.07,1.146])[:,None,None]
    tint*=1.+.072*np.cos(phi)[None,:,None]
    a.surface(k,p,SKIN,tint.reshape(-1,3),wrap=True)
    rot=np.stack([tangent[19],u[19],v[19]],axis=1)
    a.ellipsoid(k,shape[19]+u[19]*radii[19]*.861,[r0*.739,r0*.157,r0*.501],SKIN,NAIL,rot,sx=14,sy=10)
def palms(a):
    # Right hand wraps around the bouquet just below the paper fold.
    guide=[(-10.81,-40.12,19.65,3.585,2.593),(-8.11,-39.985,21.853,3.537,2.477),(-6.62,-39.639,23.439,3.684,2.26),
           (-4.263,-39.473,25.444,4.016,2.168),(-2.278,-39.38,27.106,3.897,1.69),(-1.436,-39.243,27.453,3.138,1.36),(-1.077,-39.179,27.751,1.671,.741)]
    pp,n,l=loft(a,'60   R hand',guide,FLESH,SKIN,axis=(0.,1.,0.),power=.814,amount=.049,ny=29,nx=31)
    for j in range(4):
        h=-36.96-j*1.802
        pts=np.array([[-3.14,h,26.1],[-1.04,h+.192,28.068],[1.488,h+.24,28.357],[3.36,h+.472,27.917],[4.531,h+.512,26.754],[4.609,h+.227,25.039],[4.251,h+.147,24.218]])
        pts[:,0]+=(np.array([0,.328,.052,-.668])[j])*np.linspace(0.,1.,7)
        pts[:,2]+=.784-abs(j-1.06)*.136
        pts[:,1]+=np.array([0.,-.15,-.087,-.06,.07,.13,.16])*(j-1.5)
        digit(a,j,pts,[1.015,1.021,.984,.878][j],'R',np.array([0.,0.,1.]))
        a.ellipsoid('60   R hand',[-1.367,h,27.233],[1.969,.991,.998],SKIN,FILLET,mat3(0.,-8.,-1.),18,12)
    digit(a,4,[[-6.7,-38.,23.4],[-5.8,-36.2,23.746],[-4.639,-35.86,23.51],[-2.871,-35.043,22.161],[-.918,-34.889,21.546],[1.179,-34.796,21.461]],1.329,'R',np.array([0.,1.,0.]))
    # Left hand lies on the raised thigh, four fingertips slightly splayed.
    guide=[(19.617,-52.908,19.934,3.488,2.745),(18.366,-52.382,21.691,3.379,2.703),
           (17.351,-51.019,23.670,3.689,2.445),(16.83,-50.194,26.036,4.029,2.116),
           (16.131,-49.833,28.466,4.033,1.73),(15.513,-49.883,30.431,3.943,1.570),(15.42,-49.88,31.22,3.161,1.174)]
    pp,n,l=loft(a,'60   L hand',guide,FLESH,SKIN,axis=(1.,0.,.274),power=.793,amount=.051,ny=28,nx=31)
    for j in range(4):
        x=12.558+j*1.879
        z=30.273+.362*(1.5-j)
        k=[.927,1.,.964,.755][j]
        dx=[-3.11,-1.93,-.144,1.424][j]
        yy= -.36*abs(j-1.4)
        arr=[[x+.308,-49.782+yy,z-1.225],[x,-49.719+yy,z],[x+dx*.285,-49.968+yy,z+2.376*k],
             [x+dx*.551,-50.477+yy,z+4.11*k],[x+dx*.785,-51.214+yy,z+5.483*k],[x+dx*.961,-52.733+yy,z+6.45*k],
             [x+dx,-53.818+yy,z+6.625*k]]
        digit(a,j,arr,[1.,1.03,.993,.885][j],'L',np.array([0.,1.,0.]))
    digit(a,4,[[15.22,-51.913,23.956],[13.4,-51.393,24.757],[11.442,-51.306,25.515],
               [9.546,-51.994,26.68],[8.211,-52.257,27.792],[7.549,-53.273,28.61]],1.286,'L',np.array([0.,1.,0.]))
    for key,mesh,_ in a.groups:
        if '   L ' in key:
            z=mesh[:,2]
            mesh[:,1]+=3.448*(1.-smooth(22.38,31.947,z))
def bloom(a,c,n,size,id):
    rng=a.rng
    n=unit(n)
    u=unit(np.cross(n,[.647,.24,.01]))
    v=np.cross(n,u)
    phase=rng.uniform(0.,6.28)
    # Each petal is a tapered shell curved independently along its rim.
    allp=[];allf=[];allc=[];count=0
    for j in range(24):
        f=j/23.
        p=phase+2.39996323*j+rng.uniform(-.179,.179)
        ang,h=np.meshgrid(np.linspace(-1.,1.,11 if j>12 else 9),np.linspace(0.,1.,8))
        angle=p+ang*(1.34-.661*f)*(.683+.317*h)+.647*(1.-h)*(1.-.376*f)
        z=1.722+.674*(1.-f)*h+(.68-.98*f)*h+.582*(1.-ang**2)*h
        z+=.168*np.sin(3.12*ang+j)*h**3+.052*np.cos(11.*ang-p)*h**5
        z-=.351*ang**2*h
        r=(.12+f*2.43)*(.523+.414*h)+(.332+f*.536)*np.sin(h*1.97)
        r+=h**4*(.062+.47*f+.123*np.sin(ang*6.33-p)*f)
        r*=1.-.129*ang**2
        phi=r*np.cos(angle);theta=r*np.sin(angle)
        along=z*h-1.14*(1.-h)
        points=c+size*(u*phi[...,None]+v*theta[...,None]+n*along[...,None])
        tint=color((115,12,9))*rng.uniform(.75,1.181)
        rgb=tint*(.342+.69*h**1.157+.052*np.cos(angle*7.16))[:,:,None]
        rgb+=color((17,4,4))*(h**9)[:,:,None]
        allp.append(points.reshape(-1,3));allc.append(rgb.reshape(-1,3))
        allf.append(count+grid(points.shape[1],points.shape[0]))
        count+=points.shape[1]*points.shape[0]
    a.add('70   Rose corollas',np.concatenate(allp),np.concatenate(allf),FLORA,np.concatenate(allc))
    a.ellipsoid('71   Calyx',c-n*1.586,[1.23,1.318,1.183],RIB,color((29,43,28)),sx=11,sy=8)
def bouquet(a):
    rng=a.rng
    for ring,k,rad,height in [(0,1,0.,-12.094),(1,6,5.723,-13.17),(2,12,10.901,-15.83),(3,7,14.151,-18.36)]:
        for j in range(k):
            theta=j*TAU/k+(.563 if ring==1 else (.271 if ring==2 else 0.))
            if ring==3:theta=j*np.pi/(k-1)
            sin,cos=np.sin(theta),np.cos(theta)
            x=rad*cos+.203+rng.uniform(-.47,.459)
            z=rad*sin*.814+29.28+rng.uniform(-.63,.68)
            y=height+rng.uniform(-1.26,.95)+.53*cos-1.77*sin
            c=np.array([x,y,z])
            n=unit(np.array([.647*cos*ring/2,1.-.186*ring,.83*sin+.7])+rng.normal(0,.191,3))
            stem=spl([[.085*x,-54,21.838+.97*sin],[.079*x,-40,24.443+1.161*sin],[x*.143,-33.8,25.911+1.366*sin],[.606*x,-26.,28.1+3.3*sin],c-n*1.6],np.linspace(0.,1.,18),monotone=True)
            a.seam('72   Stems',stem,.145,color((43,54,34)),SOFT)
            bloom(a,c,n,rng.uniform(1.043,1.235),j)
            # Ribbed leaves underneath the outer blossoms hide bare stems
            # when the player comes round the side of the bunch.
            if ring>1:
                T,R=np.meshgrid(np.linspace(.0,1.,13),np.linspace(-1.,1.,9))
                leaf=vector(cos,-.48,sin)
                side=vector(-sin,.0,cos)
                point=c+[.0,-.831,.0]
                line=point+vector(-2.74*cos*T,-7.16*T,-3.233*sin*T)
                line+=leaf*(np.sin(T*np.pi)*1.832)[...,None]
                line+=side*(np.sin(T*np.pi)**.791*1.47*R)[...,None]
                line-=leaf*(R*R*.695*np.sin(T*np.pi))[...,None]
                a.surface('71   Outer leaves',line,RIB,color((27,38,24)))
    # An opaque folded cone lines the cut sheets, so looking down
    # between two folds reveals tissue instead of the opposite forearm.
    aa,qq=np.meshgrid(np.linspace(0.,TAU,121),np.linspace(0.,1.,38))
    top=-17.62-1.21*np.sin(aa*6.7)-5.003*smooth(-.43,.88,np.cos(aa))
    h=-42.4+qq*(top+42.4)
    radius=2.779+13.627*smooth(-37.54,-18.62,h)
    radius+=qq**2*(.44*np.sin(8.*aa+qq)+.218*np.cos(19.*aa-qq))
    core=vector(.154+radius*np.sin(aa),h,23.817+4.506*qq+.641*radius*np.cos(aa))
    a.surface('73   Paper lining',core,SOFT,color((125,132,127)),wrap=True)
    for i in range(8):
        theta=i*TAU/8.+.206
        t,q=np.meshgrid(np.linspace(-1.,1.,21),np.linspace(0.,1.,33))
        phase=rng.uniform(-.234,.254)
        ang=theta+t*(.585+.346*q)+phase*.75*q
        front=smooth(-.31,.931,np.cos(ang))
        top=rng.uniform(-17.12,-13.34)-2.83*t*t+3.617*t+.266*np.sin(t*9.)-5.761*front
        top+=1.866*np.sin(theta*3.138+.93)*(.22+.78*front)
        y=-43.757+(43.757+top)*q
        r=2.766+.507*q+14.916*smooth(-37.54,-18.68,y)
        r+=.44*np.abs(t)*q+1.346*np.sin(3.1*t+.711)*q**4
        r-=.785*front*smooth(-38.,-28.,y)
        r+=.214*np.sin(5.1*t+theta+q*9.289)+.179*np.cos(13.532*t+5.45*q+theta)+.046*np.sin(26.2*t-8.*q)
        r+=np.abs(t+.4*q-.526)*1.371*q
        r+=.596*np.abs(np.sin(8.312*t-3.11*q))
        r=lerp(2.961+.145*np.sin(9.14*t),r,smooth(-36.34,-30.61,y))
        zz=23.718+4.72*q
        p=vector(.171+.536*q+r*np.sin(ang),y,zz+r*(.64+.174*(1.-q))*np.cos(ang))
        tint=color((138,144,143))*rng.uniform(.816,1.078)
        a.surface('73   Paper wrap',p,SOFT,tint)
        a.seam('73   Fold',p[-1],.041,tint*1.167,SOFT,5)
        a.seam('73   Fold',p[:,-1],.045,tint*1.093,SOFT,5)
    # A second, shorter tissue layer closes the opening visible from
    # behind the passenger, without a flat cap over the stems.
    for i in range(9):
        ang=i*TAU/9.
        t,q=np.meshgrid(np.linspace(-1.,1.,16),np.linspace(0.,1.,15))
        theta=ang+.472*t+.13*q
        r=5.43+10.79*q**.74+1.106*t*t*q
        y=-35.1+q*(17.31+1.74*np.sin(ang*3.44)+2.41*t-4.02*np.cos(theta))
        z=25.4+2.27*q+.644*r*np.cos(theta)
        p=vector(.271+r*np.sin(theta),y,z)
        a.surface('73   Tissue',p,SOFT,color((112,119,121))*rng.uniform(.78,1.07))
    for i in range(6):
        theta=i*TAU/6
        t,q=np.meshgrid(np.linspace(-1.,1.,16),np.linspace(0.,1.,17))
        ang=theta+t*.909
        y=-40.64-q*(14.941-.73*t**2+rng.uniform(-1,1))
        r=2.528+q*3.556+.107*np.sin(11.512*t+.7*q)+.476*np.sin(t*5.-q*3.+theta)
        p=vector(.03+r*np.sin(ang)+1.55*q,y,24.187+r*.793*np.cos(ang)-2.564*q)
        a.surface('73   Paper wrap',p,SOFT,color((153,158,155))*rng.uniform(.83,1.07))
    for sign in [-1,1]:
        theta=np.linspace(0.,TAU,36)
        p=vector(3.226*np.sin(theta),-40.711+.226*sign,24.4+3.601*np.cos(theta))
        a.seam('74   Binding',p,.18,color((117,85,69)),SATIN)
def bake():
    from handshape import skin
    a=Outfit();palms(a);skin(a);a.save(ASSETS/'hands.npz')
    a=Outfit();bouquet(a)
    # Tilt the blooms toward the lap. The grip stays on the wrapped stalks.
    for _,v,f in a.groups:
        tilt=smooth(-38.11,-18.,v[:,1])
        v[:,2]-=tilt*1.581
        cone=smooth(-25.8,-12.48,v[:,1])
        up=smooth(-35.3,-26.1,v[:,1])
        # Let the central buds crest above the ring. The outer leaves
        # remain behind the folds of paper and the grip is invariant.
        v[:,1]+=tilt*(.179+1.774*cone)-.341*smooth(7.,14.,abs(v[:,0]))
        v[:,0]-=tilt*1.148-.043*tilt*v[:,0]
        v[:,2]+=.61*up+.312*cone
        # Tie the paper tail in a narrow bundle. It sits in the space
        # between the thighs while the right arm lowers the flowers.
        tuck=smooth(42.25,49.6,-v[:,1])
        v[:,0]-=tuck*(.689*v[:,0]+.91)
        v[:,2]+=tuck*(2.26+.267*(22.1-v[:,2]))
        v[:,3:6]=normals(v[:,:3],f)
    a.save(ASSETS/'roses.npz')
if __name__=='__main__':bake()

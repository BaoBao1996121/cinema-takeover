"""Offline tailoring of the photographed seated rider. Measured in centimetres.
Padded panels share one set of guide curves with the hems, patch and labels.
"""
from craftwear import *
from cast_profile import LOOK

def underlayer(a):
    a.roll('10   Flight suit',[
      (-66,1,2,-7),(-64,15.6,10.,-7.6),(-57,18.2,12.,-7.6),(-50,16.32,11.3,-6.5),(-45,16.,10.2,-5.17),
      (-38,16.55,11.,-5.27),(-32,17.42,11.72,-5.51),(-25,18.34,11.81,-6.),(-19,18.55,11.19,-6.51),
      (-15,19.,10.82,-6.81),(-12,18.62,9.56,-7.),(-9.56,15.61,8.66,-7.0),(-7.2,9.62,7.64,-6.8),(-5.8,3.1,2.77,-6.3)],
      BORDER,SOFT,123,101,.76,.331)
    a.roll('11   Thermal liner',[
        (-38,7.5,4.2,2.03),(-28,9.89,5.66,1.366),(-21,12.49,7.73,-1.764),
        (-15,14.91,9.81,-4.81),(-11.,15.12,9.28,-5.34),(-8.9,11.52,8.35,-5.79),(-6.8,9.45,7.25,-6.42),(-5.6,7.11,5.66,-5.43)],
        LINER,WOVEN,65,81,.873,.175)
    # Padded neck seal down to the thermal liner, also visible while the
    # head articulates. Keep the front cutaway clear of the mandible.
    for k in (-1,1):
        a.ellipsoid('11   Thermal liner',[k*6.871,-4.87,-8.844],[3.61,5.121,6.17],WOVEN,LINER,mat3(-7.,k*5.,k*2.4),38,26)
    a.ellipsoid('11   Thermal liner',[0,-5.184,-11.392],[10.441,5.592,5.344],WOVEN,LINER)
    a.roll('11   Neck seal',[(-11.89,10.13,8.611,-5.832),(-7.41,8.449,7.721,-5.751),(-4.34,7.51,6.062,-5.793),(-3.84,5.14,4.886,-5.84)],BLACK,WOVEN,20,54,.945,.066)
    inner=[(0.17,-12.6,4.86),(.69,-11.26,4.49),(2.4,-9.82,3.63),(4.8,-8.,2.51),
           (6.54,-6.5,1.49),(7.31,-5.22,.053),(7.86,-4.46,-1.37),
           (7.697,-3.74,-4.4),(7.438,-3.19,-7.44),(6.28,-2.893,-10.14),(4.544,-2.4,-11.88),(2.01,-1.9,-12.733),(0.,-1.79,-12.87)]
    outer=[(.17,-23.86,6.51),(.93,-21.63,6.16),(1.98,-19.84,5.98),(4.06,-17.14,5.56),(6.26,-15.17,5.09),
           (7.93,-13.9,4.334),(9.24,-12.55,2.958),(10.78,-11.542,-.834),(11.55,-9.99,-5.83),
           (11.4,-8.69,-10.06),(8.19,-8.28,-13.94),(4.33,-7.5,-14.79),(0.,-7.16,-14.94)]
    for side in (-1,1):
        key='12   Collar tape'
        q,u=np.meshgrid(np.linspace(0.,1.,95),np.linspace(0.,1.,21))
        edge=spl(inner,q)
        foot=spl(outer,q)
        p=lerp(edge,foot,u[...,None])
        p[:,:,0]*=side
        n=unit((p+[0.,0.,5.])*[1.,0.,1.])
        swell=np.sin(u*np.pi)*(.346+.24*np.sin(9.6*q+4.*u)+.109*np.cos(18.*u-5.*q)+.069*np.sin(41.*q-7.*u))
        p+=n*swell[...,None]
        a.surface(key,p,WOVEN,WEB)
        top=edge[0]*[side,1,1]
        a.seam(key,top,.233,WEB,RIB,10)
        a.seam(key,top-n[0]*.136+[0,.097,0],.12,BLACK,WOVEN)
        a.seam(key,p[2]+n[2]*.059,.036,LEATHER)
        a.seam(key,p[4]+n[4]*.029,.022,STITCH)
        # Laminated black gasket turns towards the neck.
        p2=top-n[0]*.47
        back=lerp(p2[None],foot[0,None]*[side,1,1]-n[0]*1.03,u[...,None])
        a.surface(key,back,RIB,BLACK)
        a.seam(key,p2,.24,LINER,WOVEN,8)
        line0=top[:50]-n[0,:50]*.126+[0,.21,0]
        for i in range(len(line0)-1):
            p=(line0[i]+line0[i+1])*.5
            t=unit(line0[i+1]-line0[i])
            v=unit(np.cross(t,n[0,i]))
            rot=np.stack([t,v,np.cross(t,v)],axis=1)
            a.box('13   Zip teeth',p,(.183,.221,.392),.043,color((52,57,59)) if i%4 else LEATHER,HARD,rot,3)
    data=[(0.,-12.16,4.644),(0.,-14.45,5.264),(0.,-18.19,6.05),(0.,-23.56,6.95),(0.,-28.8,7.33),(0.,-36.,6.11),(0.,-42.,6.4)]
    strip=spl(data,np.linspace(0.,1.,89))
    a.tube('13   Zip',strip,.671,.193,LINER,WOVEN)
    for sign in (-1,1):
        a.seam('13   Zip',strip+[.164*sign,0.,.187],.119,BLACK,RIB)
        a.seam('13   Zip',strip+[.588*sign,0.,.17],.031,LEATHER,SOFT)
    a.box('13   Zip',(0.,-13.343,5.248),(.59,1.15,.41),.095,METAL,HARD,mat3(15.,2.,-5.))
    a.box('13   Zip',(.1,-14.31,5.719),(.28,1.665,.273),.063,CLIP,HARD,mat3(11.,2.,6.))
# Inner edge and outer piping trajectory travelling from back over shoulder to chest.
CUT=np.array([
 [1.06,-21.6,-17.4,  15.77,-23.2,-16.2, .4],
 [2.15,-10.92,-16.86, 16.88,-11.9,-15.6,.77],
 [2.98,-4.85,-15.44, 16.57,-6.94,-13.94,1.26],
 [4.79,-1.07,-13.78, 15.6,-3.34,-12.2,1.57],
 [6.24,1.18,-11.76, 15.76,-1.79,-9.,1.44],
 [7.5,1.42,-8.73,  16.83,-1.53,-6.19,1.53],
 [8.173,.16,-5.16,17.47,-3.26,-4.12,1.56],
 [8.69,-2.27,-2.37, 17.66,-5.84,-2.29,1.84],
 [8.79,-5.08,.159, 17.76,-8.66,-.758,1.98],
 [8.47,-7.62,2.3, 17.79,-11.3,1.02,2.13],
 [6.66,-10.34,4.67,17.8,-14.58,3.43,2.08],
 [3.57,-14.21,6.07,17.93,-18.65,5.38,2.41],
 [1.77,-18.48,7.517, 18.1,-22.0,6.36,2.87],
 [1.35,-22.93,8.36, 18.28,-26.2,6.7,2.86],
 [1.64,-27.63,8.05,18.46,-30.12,6.33,2.65],
 [1.86,-31.62,7.44,17.85,-33.2,5.76,2.13],
 [1.86,-33.6,6.85,17.16,-34.23,4.84,1.3],
 [2.12,-34.22,6.09,16.72,-34.73,4.41,.79]])
S=len(CUT)-1
def vest(s,u,v,offset=.0):
    u,v=np.broadcast_arrays(u,v)
    a=spl(CUT,np.clip(v/S,0.,1.),monotone=False)
    b=lerp(a[...,:3],a[...,3:6],u[...,None])
    x,y,z=np.moveaxis(b,-1,0)
    slope=smooth(3.7,7.8,v)*1.48+(1.-smooth(2.,4.96,v))*(-1.34)
    slope+=.196*smooth(8.4,10.,v)
    slope+=1.088*smooth(14.,18.,v)
    axis=unit(vector((u-.5)*.6,np.cos(slope),np.sin(slope)))
    # Two broad folds at the shoulder and a softer tacked line over the chest.
    wrinkles=(.088*np.sin(1.81*y+1.83*z+.466*x)+.095*np.sin(2.33*x+z*.774-y*.288+s*.78)+
              .211*np.cos(x*1.01+z*.946+y*.46)+.057*np.cos(2.59*z-1.66*x+.87*y)+.033*np.cos(4.88*u+9.*v))
    wrinkles*=.17+.86*smooth(.06,.39,u)*(1.-smooth(.52,1.,u))+.49*np.exp(-((v-9.64)/1.3)**2)
    broad=.253*np.sin((y*.67+x*.66+.47*s))
    depress=-.243*np.exp(-((v-9.27+.142*np.sin(u*6.82))/.255)**2)
    wrinkles*=.657+.252*smooth(5.,7.,v)*(1.-smooth(10.,12.,v))
    puff=np.power(np.maximum(np.sin(u*np.pi),0.),.66)*(a[...,6]+broad)+wrinkles+depress+offset
    puff-=.057*np.exp(-((u-.941)/.017)**2)
    out=b+puff[...,None]*axis
    out[...,0]*=s
    out[...,1]-=s*.101*np.sin(2.*v)*np.sin(2.03*u)
    return out
def jacket(a):
    for side in (-1,1):
        key='14   Acceleration vest'
        u,v=np.meshgrid(np.linspace(0.,1.,73),np.linspace(0.,S,169))
        p=vest(side,u,v)
        a.surface(key,p,SOFT,SHELL,flip=side==1)
        # A separate gusset connects the raised panel to the fleece below.
        for j,k in [(0,1),(-1,-1)]:
            line=p[:,j];m=np.linspace(0.,1.,10)
            dst=line.copy();dst[:,0]+=k*side*.951
            dst[:,1]-=1.51;dst[:,2]=dst[:,2]*.753-1.03
            q=lerp(line[None],dst[None],m[:,None,None])
            q[:,:,0]-=np.sin(np.pi*m[:,None])*side*k*.285
            a.surface(key,q,SOFT,BORDER)
            a.seam('15   Vest piping',line,.131,BORDER,SOFT)
        a.surface(key,np.stack([p[-1],p[-1]-[0.,.6,1.8],p[-1]-[0.,-.3,3.8]]),RIB,STITCH)
        a.seam('15   Vest piping',p[-1],.115,BORDER)
        for s1 in (.047,.949):
            line=vest(side,s1,np.linspace(1.,16.85,141),.024)
            a.seam('15   Vest piping',line,.026,STITCH)
        # Inset shoulder tape made of dark-coated textile.
        t,r=np.meshgrid(np.linspace(0.,1.,32),np.linspace(0.,1.,93))
        v=1.79+r*7.72
        u=(.373+.027*np.sin(v*1.12))*(1.-t)+.911*t
        p=vest(side,u,v,.087)
        a.surface('16   Shoulder panel',p,SATIN,LEATHER)
        for j in [0,-1]:
            a.seam('16   Shoulder panel',p[:,j],.033,BORDER)
        a.seam('16   Shoulder panel',p[-1],.046,BORDER)
        # Lower step onto the chest and its narrow topstitch.
        t,r=np.meshgrid(np.linspace(0.,1.,29),np.linspace(0.,1.,19))
        u=.512+.399*t
        p=vest(side,u,9.406+.609*r-.17*t,.105)
        a.surface('16   Shoulder panel',p,SATIN,LEATHER)
        a.seam('16   Shoulder panel',p[-1],.038,BORDER)
        a.seam('16   Shoulder panel',p[:,0],.04,BORDER)
        q=vest(side,np.linspace(.04,.95,61),15.27,.029)
        a.seam('15   Vest piping',q,.037,STITCH)
        if side>0:
            corners=np.array([[11.81,-11.93,7.379],[17.61,-12.336,4.462],[18.06,-15.02,5.761],[12.314,-14.65,8.971]])
            p=np.mean(corners,axis=0)
            n=unit(np.cross(corners[3]-corners[0],corners[1]-corners[0]))
            t=unit(corners[1]-corners[0])
            a.box('17   Nameplate',p-.14*n,(6.933,3.33,.244),.114,METAL,HARD,np.stack([t,np.cross(n,t),n],axis=1))
            a.decal('17   Nameplate','badge',corners+.054*n,tint=(1.1,1.082,1.053))
        else:
            uu,tt=np.meshgrid(np.linspace(0.,1.,33),np.linspace(0.,1.,17))
            q=vest(side,.742-.584*uu,(11.17+.99*tt-.146*uu),.066)
            a.surface('18   Suit legend',q,STENCIL,SHELL,uv=atlas('label',uu,tt))
            q=vest(side,.707-.451*uu,12.332+1.656*tt-.079*uu,.069)
            a.surface('18   Suit legend',q,STENCIL,SHELL,uv=atlas('stamp',uu,tt))
def cushion(a,side=1,red=False):
    # A puffed U-shaped roll joins the front lapels under the ear.
    # The axial curve, radial thickness and folds share centre-lines.
    key='14   Padded neck roll'
    S=np.array([[.0,-2.67,-14.49,3.52,3.976],
                [4.15,-2.32,-13.57,4.11,4.732],
                [8.192,-2.287,-10.973,4.461,5.13],
                [10.787,-3.258,-7.611,4.273,5.27],
                [11.434,-4.882,-4.453,4.296,5.331],
                [10.49,-7.981,-.86,4.439,4.97],
                [8.173,-11.42,2.274,4.27,4.83],
                [5.377,-15.56,4.655,3.63,3.42],
                [5.27,-21.89,5.647,2.21,1.067]])
    if red:
        S[:,1]+=np.array([2.29,2.34,2.3,2.01,2.03,2.716,3.138,2.69,.0])
        S[:,2]+=np.array([.0,.0,.317,1.768,1.173,.913,.276,-.051,-.364])
        S[:,3]*=1.113;S[:,4]*=1.012
        if side>0:
            S[:,0]+=[.0,.8,1.062,1.224,1.56,1.61,1.915,2.451,2.267]
            S[:,2]-=[.7,1.,1.135,2.11,2.744,3.45,2.674,2.137,2.337]
            S[:,1]-=np.array([1.34,1.368,2.016,2.535,2.043,1.296,1.17,1.89,2.67])
        else:
            S[:,0]+=[.0,.426,.816,1.019,1.112,1.588,1.855,1.921,1.991]
            S[:,2]-=[.71,1.,.76,.54,-.184,.497,.746,.836,.271]
            S[:,1]-=np.array([1.34,1.368,1.09,1.221,.572,.134,.596,1.311,.916])
        S[-3:,3]*=[.877,.712,.45];S[-3:,4]*=[.91,.59,.31]
    else:
        S[:,0]+=[0.,.273,.681,1.155,1.083,1.365,1.774,2.326,2.344]
        S[:,2]-=[.635,.81,.782,.921,1.04,2.22,3.011,3.512,2.3]
        S[:,1]+=[-.22,-.274,.454,1.32,1.27,.659,.187,-.207,.0]
        S[:,3]*=.981;S[:,4]*=.914
        if side>0:
            S[:,0]+=[.0,.11,.247,.121,.059,.163,.214,.373,.109]
            S[:,1]+=[.0,.09,.317,.391,.136,-.39,-.413,-.264,.0]
            S[:,2]-=[.0,.0,.43,.58,.685,.508,.127,.01,.0]
            S[:,3]*=[1.,1.,.974,.971,.927,.77,.756,.743,.79]
        S[-3:,3]*=[.786,.641,.374];S[-3:,4]*=[.764,.588,.319]
    def sculpt(ang,t,off=.0):
        ang,t=np.broadcast_arrays(ang,t)
        u=spl(S,t/8.)
        aim=spl(S,(t+.01)/8.)[...,:3]-spl(S,(t-.01)/8.)[...,:3]
        aim=unit(aim)
        # Cross sections rotate from up at the nape to forward on the chest.
        bias=smooth(1.7,8.,t)
        ref=unit(vector(np.zeros_like(t),1.-bias*.783,bias+.001))
        pole=unit(np.cross(aim,ref))
        up=unit(np.cross(pole,aim))
        c=xp(np.cos(ang),.819);s=xp(np.sin(ang),.819)
        pressure=smooth(1.,3.,t)*smooth(7.7,6.1,t)
        crease=t+.27*np.cos(ang*2.)+.134*np.sin(ang*3.)
        ripples=.071*np.sin(ang*11.+.17*t)+.044*np.cos(ang*16.-t*2.318)+.167*np.sin(6.034*crease-.628)
        ripples-=.345*np.exp(-((crease-4.103)/.166)**2)+.209*np.exp(-((crease-5.47)/.112)**2)
        ripples+=.082*np.cos(ang*8.+3.552*t+.86*side)
        r=off+.781*ripples*(.65+.35*pressure)
        P=u[...,:3]+(c*(u[...,4]+r))[...,None]*up+(s*(u[...,3]+r))[...,None]*pole
        P[...,0]*=side
        return P
    A,T=np.meshgrid(np.linspace(-np.pi,np.pi,85),np.linspace(.0,8.,102))
    a.surface(key,sculpt(A,T),SOFT,color((92,29,20)) if red else color((141,144,129)),wrap=True,flip=side>0)
    A,T=np.meshgrid(np.linspace(-1.894,-.405,44) if red and side<0 else np.linspace(-.871,.397,31),np.linspace(1.51,6.482,65))
    p=sculpt(A,T,.09)
    a.surface('16   Neck roll facing',p,SATIN,color((94,102,103)) if red and side<0 else color((75,27,21)) if red else color((133,137,127)))
    for j in (0,-1):
        a.seam(key,p[:,j],.043,color((69,77,74)),WOVEN)
    for j in (-1.984,-.332) if red and side<0 else (-1.12,.517):
        a.seam(key,sculpt(j,np.linspace(.17,6.211,99),.049),.086,color((114,34,23)) if red else color((88,92,85)),WOVEN)

def storm_guard(a):
    # The floral passenger has a raised, unfastened inner collar. Guide
    # curves on the two halves are different, as is the pitch of the zip.
    # Work in torso centimetres so it stays attached when the chin moves.
    tape='12   Raised inner facing'
    for sign in (-1.,1.):
        lip=np.array([[.14,-11.4,6.39],[1.08,-9.4,6.44],[2.03,-7.66,6.49],
            [3.46,-6.28,6.18],[5.43,-5.82,5.48],[7.59,-5.076,3.81],
            [8.91,-4.439,1.777],[9.447,-3.9,-.97],[9.257,-2.86,-4.67],
            [7.87,-1.72,-8.54],[5.34,-1.317,-10.89],[.01,-1.06,-12.68]])
        low=np.array([[.14,-22.917,7.03],[.98,-20.174,7.354],[2.51,-17.73,7.263],
            [4.9,-15.67,6.73],[6.89,-14.47,5.878],[8.375,-13.37,5.216],
            [10.16,-11.047,3.729],[11.451,-10.95,1.134],[12.06,-11.,-3.29],
            [10.221,-9.571,-8.103],[5.92,-7.956,-12.284],[.11,-7.91,-14.235]])
        if sign<0.:
            lip[:,1]-=[1.34,2.87,3.75,3.64,2.04,1.22,.824,.837,.49,.29,.13,.0]
            lip[:,2]-=[.04,1.13,1.18,.97,.811,.943,.45,.113,.0,.0,.0,.0]
        lip[:,0]*=sign;low[:,0]*=sign
        t,v=np.meshgrid(np.linspace(.0,1.,144),np.linspace(.0,1.,21))
        edge=spl(lip,t)
        upper=edge[0]
        normal=unit((edge+[.0,.0,5.17])*[1.,.0,1.])
        fold=.141*np.sin(17.2*t+7.38*v)+.104*np.sin(34.18*t-7.2*v)+.079*np.cos(45.3*t+21.1*v)
        shell=lerp(edge,spl(low,t),v[:,:,None])+normal*((.47+fold)*np.sin(np.pi*v))[:,:,None]
        a.surface(tape,shell,RIB,color((38,42,43)),flip=sign>0)
        lining=shell-normal*(.421+.513*v[:,:,None])
        a.surface(tape,lining,WOVEN,LINER,flip=sign<0)
        a.seam(tape,upper,.237,color((40,45,47)),RIB,10)
        a.seam(tape,upper-normal[0]*.294,.217,BLACK,WOVEN,9)
        a.seam(tape,shell[2]+normal[2]*.067,.053,BLACK,RIB)
        a.seam(tape,shell[3]+normal[3]*.046,.023,color((92,96,91)),SOFT)
        n=normal[0]
        # Rounded teeth at an even physical pitch along the open edge.
        line=upper[:107]-.072*n[:107]+[0.,.246,.0]
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
        points=np.stack([np.interp(np.arange(.15,s[-1],.354),s,u) for u in line.T],axis=1)
        for j,pt in enumerate(points[:-1]):
            tangent=unit(points[j+1]-pt)
            out=unit((pt+[.0,.0,5.17])*[1.,.0,1.])
            up=unit(np.cross(out,tangent))
            rot=np.stack([tangent,up,np.cross(tangent,up)],axis=1)
            a.box('13   Inner zip',pt,(.195,.226,.38),.05,color((57,61,61)),HARD,rot,2)

def bake():
    bake_atlas()
    a=Outfit()
    underlayer(a)
    jacket(a)
    if LOOK.get('wardrobe')=='bouquet':
        for name,v,faces in a.groups:
            x,y,z=v[:,:3].T
            # Thick rolled extension around the seated neck, resting behind
            # the ears and settling inside the crown of the shoulder belt.
            if int(name[:2])>=14:
                side=smooth(-2.8,5.4,x)
                rise=smooth(-13.31,-.21,y)*smooth(6.2,-5.08,z)
                x+=np.sign(x)*(.831*rise+.473*smooth(-26.,-13.,y))
                z-=.218*rise
                y-=(1.892+1.321*side)*rise
                shade=(.82+.064*smooth(-.3,6.,z))[:,None]
                if name.startswith('14'):v[:,6:9]*=shade*.926
                if name.startswith('16'):v[:,6:9]*=.866
            elif int(name[:2])>=11:
                y+=smooth(-12.79,-4.16,y)*smooth(2.41,-4.36,z)*.732
                v[:,6:9]*=.827
    if LOOK.get('wardrobe')=='flight':
        for name,v,faces in a.groups:
            q=v[:,:3];x,y,z=q.T
            drop=float(LOOK.get('collar_drop',0.))
            if drop and int(name[:2])==10:
                # The undersuit stays beneath the raised ring, also on a
                # short collar. Taper the upper section into the neck seal.
                contract=smooth(-24.6,-7.15,y)
                y-=drop*1.347*contract
                z-=contract*(2.891+.36*drop)*smooth(-8.3,1.4,z)
                x-=.263*x*contract
                v[:,6:9]*=1.-.519*contract[:,None]
            if drop and int(name[:2])>=11:
                # Adjust the rolled-down shoulder to the seated head height.
                # Keep the rear support behind the wearer.
                drape=smooth(-22.46,-5.02,y)*smooth(-14.,-2.2,z)
                bias=.551+.449*smooth(-4.29,3.61,x)
                if int(name[:2])<14:bias*=.52
                y-=drape*drop*bias
                z-=.439*drape*drop*bias
            if int(name[:2])>=14:
                y-=smooth(-14.9,1.7,y)*(2.733+1.418*smooth(-16.,-.16,z))
                x*=1.024
                z-=smooth(-13.,-3.,y)*.91
    if LOOK.get('wardrobe')=='bouquet':
        for side in (-1,1):cushion(a,side)
        storm_guard(a)
        # The unused U coordinate is a garment section tag on these
        # unprinted parts. Use it in both the shadow and main passes.
        for name,vertices,_ in a.groups:
            if name in ('12   Raised inner facing','13   Inner zip'):vertices[:,10]=2.
            if name in ('14   Padded neck roll','16   Neck roll facing'):vertices[:,10]=3.
    a.save(ASSETS/'tunic.npz')
if __name__=='__main__':bake()

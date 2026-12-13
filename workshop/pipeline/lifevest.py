"""Two-piece red overvest with sewn reflectors, coupling and pressure belt.

Guides and offsets in centimetres, cut in seat space. Text and small markings
are surface samples from the supplied frames. The reverse is inferred.
"""
import sys
import numpy as np
from craftwear import *
import wardrobe,seated
from cast_profile import ASSETS

CLOTH=color((103,34,26))
SHADE=color((65,23,20))
TRIM=color((122,46,31))
STRAP=color((63,60,55))
TAPE=color((113,119,117))
def labels():
    # Re-use unused rectangles in the common costume sheet. These are
    # unwrapped small surface signs, never the active picture of the shot.
    for label,n,pts in (
            ('badge',29791,[[1620,266],[1641,270],[1642,367],[1623,364]]),
            ('label',29791,[[1447,319],[1499,300],[1522,354],[1475,363]]),
            ('stamp',29791,[[1473,445],[1512,431],[1516,454],[1478,467]]),
            ('blue',30156,[[1076,568],[1139,507],[1184,532],[1112,609]]),
            ('red',30156,[[1118,612],[1188,539],[1213,563],[1151,634]]),
            ('grid',30156,[[1556,469],[1606,455],[1629,547],[1577,558]]),
            ('sleeve',30156,[[1381,544],[1484,527],[1506,614],[1406,635]])):
        patches[label]=(patches[label][0],n,pts)
    bake_atlas()

def padded(side,u,v,off=0.):
    p=wardrobe.vest(side,u,v)
    u,v=np.broadcast_arrays(u,v)
    # The orange safety cover has a large wraparound neck and two soft
    # chest pockets with diagonal tucks under the shoulder webbing.
    high=smooth(2.86,5.03,v)*smooth(11.63,8.36,v)
    inflate=smooth(7.7,9.46,v)*smooth(17.76,14.92,v)
    out=unit(vector(side*(u-.5)*.697,np.cos(-1.45+smooth(2.01,9.647,v)*3.09),
                    np.sin(-1.45+smooth(2.01,9.647,v)*3.09)))
    p[...,0]+=side*(1.66*u+high*(.79-.25*u)+inflate*.459)
    p[...,1]-=high*(1.886-.296*side)+.97*inflate*(1.-u)
    p[...,2]+=inflate*1.491-high*1.097
    wave=(.51*np.cos(1.92*v+3.9*u)+.199*np.sin(v*3.47-7.8*u))*np.sin(np.pi*u)
    wave+=.221*np.sin(25.*u+3.73*v)*np.exp(-((v-9.1)/1.3)**2)
    wave-=.407*np.exp(-((v-9.1-u*.627)/.148)**2)
    wave-=.152*np.exp(-((u-.058)/.021)**2)
    wave+=.165*np.cos(u*18.-v*2.14)*np.exp(-((v-11.5)/1.61)**2)
    return p+out*(wave+off+.914*high+inflate*.606)[...,None]

def assembly(a):
    key='14   Inflatable yoke'
    wardrobe.underlayer(a)
    for side in [-1,1]:
        uv,vv=np.meshgrid(np.linspace(0.,1.,65),np.linspace(.07,17.,159))
        p=padded(side,uv,vv)
        a.surface(key,p,SOFT,CLOTH,flip=side>0)
        inside=p.copy()
        inside[...,1]-=2.367*smooth(1.,7.,vv)
        inside[...,2]=inside[...,2]*.72-2.63
        inside[...,0]*=.938
        a.surface(key,inside,SOFT,SHADE,flip=side<0)
        for border,turn in ((0,1),(-1,-1)):
            curve=p[:,border]
            t=np.linspace(0.,1.,9)[None,:,None]
            strip=lerp(curve[:,None],inside[:,border,None],t)
            strip[:,:,0]-=.462*side*turn*np.sin(t[:,:,0]*np.pi)
            a.surface(key,strip,SOFT,SHADE)
            a.seam('15   Rolled hem',curve,.157,TRIM,SOFT,9)
        for edge in (0,-1):
            a.surface(key,np.stack([p[edge],inside[edge]]),SOFT,SHADE)
            a.seam('15   Rolled hem',p[edge],.146,TRIM)
        for u in (.037,.95):
            a.seam('15   Rolled hem',padded(side,u,np.linspace(2.,16.7,157),.053),.027,TRIM)
        U,V=np.meshgrid(np.linspace(0.,1.,29),np.linspace(0.,1.,79))
        q=padded(side,.195+.541*U,2.6+5.89*V+.295*U,.109)
        a.surface('16   Reflective tape',q,SATIN,TAPE)
        for j in [0,-1]:a.seam('16   Reflective tape',q[:,j],.039,BORDER)
        a.seam('16   Reflective tape',q[-1],.054,STITCH)
        q=padded(side,.087+.834*U,8.72+.84*V+.314*U,.128)
        a.surface('16   Reflective tape',q,RIB,LEATHER)
        a.seam('16   Reflective tape',q[-1],.034,STITCH)
        # Stamped text is attached to the curved cloth, continuing under the bar.
        U,V=np.meshgrid(np.linspace(0.,1.,29),np.linspace(0.,1.,55))
        if side>0:
            q=padded(side,.525+.183*U,9.632+4.476*V-.062*U,.083)
            a.surface('17   Emergency legend',q,TEXT,(1.309,1.32,1.304),atlas('badge',U,V))
        else:
            q=padded(side,.748-.534*U,10.67+2.368*V-.16*U,.094)
            a.surface('18   Vest instructions',q,TEXT,(1.388,1.326,1.286),atlas('label',U,V))
        q=padded(side,.104+.783*U,14.87+.345*V+.057*U,.12)
        a.surface('19   Reflective band',q,SATIN,STRAP)
        a.seam('19   Reflective band',q[-1],.054,SHADE)
        # Side buckles hold the thick front panels against the underlayer.
        for j in range(3):
            p0=padded(side,.981,10.16+j*1.253,.166)
            rot=mat3(-13.,48*side,-19*side)
            a.box('20   Side retainers',p0,(2.217,3.893,.877),.178,SHADE,WOVEN,rot)
            a.box('20   Side retainers',p0+rot@[0.,.176,.517],(1.654,1.906,.264),.103,SILVER if j==0 else METAL,HARD,rot)
            a.box('20   Side retainers',p0+rot@[0.,.56,.661],(.793,1.142,.185),.064,LINER,HARD,rot)
        pts=np.array([(side*.435,-15.58,7.41),(side*1.291,-19.77,8.97),(side*1.272,-26.461,9.583),(side*1.786,-31.8,8.464),
                      (side*1.942,-41.18,7.638),(side*1.38,-46.92,6.361)])
        a.tube('20   Vest fastening',spl(pts,np.linspace(0.,1.,52)),.674,.176,LINER,WOVEN)
    a.box('20   Vest fastening',(0.,-22.,9.566),(3.661,10.47,.938),.414,LINER,WOVEN)
    a.box('20   Vest fastening',(.03,-20.98,10.231),(4.95,4.986,1.364),.387,WEB,HARD)
    for side in [-1,1]:a.box('20   Vest fastening',(side*2.21,-20.76,10.76),(.584,4.86,.73),.199,METAL,HARD,mat3(z=side*12.))
    a.roll('21   Abdominal cell',[(-53.,16.,9.5,-5.),(-51.22,17.67,11.87,-5.32),(-47.,18.188,12.821,-5.29),
           (-41.,18.7,13.942,-5.343),(-36.68,19.218,14.09,-5.951),(-31.,19.02,14.61,-5.82),(-24.,17.9,12.489,-6.073)],CLOTH,SOFT,66,93,.739,.326)
    for h in (-49.,-45.,-36.9,-32.3):
        u=np.linspace(0.,TAU,92)
        q=vector(18.78*xp(np.sin(u),.746),h+.84*np.sin(u),-5.36+13.498*xp(np.cos(u),.746))
        a.seam('21   Abdominal cell',q,.14,SHADE)
    a.box('22   Strap',(0.,-39.83,8.487),(2.487,12.689,.814),.38,WEB,WOVEN)
    a.box('22   Strap',(-9.08,-39.941,7.886),(10.976,7.318,1.39),.565,SHADE,SOFT,mat3(0.,-15.,13.))
    rot=mat3(0.,-15.,13.)
    corners=np.array([[-3.64,1.76,0.],[3.64,1.76,0.],[3.64,-1.76,0.],[-3.64,-1.76,0.]])
    a.decal('22   Strap','stamp',corners@rot.T+[-9.08,-39.927,8.64],tint=(1.23,1.24,1.21))
    for side in (-1,1):
        a.box('22   Strap',(side*14.55,-41.83,5.15),(1.758,15.,.95),.281,STRAP,RIB,mat3(y=32*side,z=side*5.))
    for r,offset,dep,col in [(3.93,0.,.916,BLACK),(3.6,.5,1.,WEB),(2.985,1.217,.89,STITCH),(2.416,1.676,.459,METAL),(1.87,2.,.484,WEB),(1.43,2.186,.566,CLIP),(.798,2.71,.288,CHROME)]:
        norm=unit(np.array([.306,.126,1.]))
        a.disk('23   Pressure valve',[11.96,-38.33,7.697]+norm*offset,r,dep,col,HARD,norm,38)
    a.roll('24   Cinch',[(-55.7,17.817,12.648,-5.16),(-53.48,18.748,12.988,-5.431),(-50.12,18.719,13.141,-5.732)],LINER,WOVEN,16,67,.741,.036)
    a.box('24   Cinch',(0.,-52.859,8.16),(12.417,5.116,1.62),.518,WEB,HARD)
    a.box('24   Cinch',(.612,-52.731,8.841),(8.93,4.975,.926),.351,color((121,154,171)),HARD,mat3(-5.,-7.,7.))
    a.box('24   Cinch',(1.943,-52.731,9.403),(5.93,4.24,.57),.235,color((69,104,126)),GLASS,mat3(-5.,-7.,7.))

def trousers(a):
    seated.legs(a)
    for key,arr,_ in a.groups:
        if 'Thigh' not in key and 'Knee' not in key:continue
        v=arr[:,:3];t=smooth(44.,38.,v[:,2])*smooth(-66.,-61.,v[:,1])
        if arr[0,9] in [GLASS]:continue
        arr[:,6:9]=lerp(arr[:,6:9],(arr[:,6:9]*np.array([.691,.19,.133])),t[:,None])
    for side in (-1,1):
        p=np.array([[side*17.43,-53.991,17.051],[side*17.763,-54.418,21.61],[side*18.331,-55.578,26.736],[side*18.817,-57.757,30.39]])
        strip=spl(p,np.linspace(0.,1.,30))
        a.tube('27   Reflective safety strip',strip,.882,.212,TAPE,SATIN,12,.47,axis=(1.,.314*side,.0))

def seal(a):
    # A ribbed flexible placket between the compressed air cell and the
    # helmet liner. Each side stops well short of the lower mandible.
    key='22   Raised storm collar'
    for side in (-1.,1.):
        path=np.array([[.0,-.762,-16.43],[4.61,-.883,-15.543],[7.368,-1.463,-12.949],
                       [9.04,-2.142,-10.141],[9.67,-2.708,-7.131],[9.485,-3.52,-4.554],
                       [8.867,-4.927,-2.262],[7.543,-6.318,.221],[5.418,-8.217,1.863],
                       [3.843,-9.661,2.946],[2.381,-10.99,4.366]])
        u,v=np.meshgrid(np.linspace(0.,1.,103),np.linspace(0.,1.,24))
        top=spl(path,u)
        top[...,0]*=side
        N=unit((top+[.0,.0,5.851])*[1.,.0,1.])
        V=top+[.0,-1.,.0]*(7.71*v[...,None])+N*(.22+.891*v+.263*np.sin(7.87*v+4.11*u)+.087*np.sin(23.*u-12.61*v))[...,None]
        W=V-N*.83
        a.surface(key,V,WOVEN,color((39,42,43)),flip=side>0)
        a.surface(key,W,WOVEN,BLACK,flip=side<0)
        a.surface(key,np.stack([V[0],W[0]]),RIB,BLACK)
        a.surface(key,np.stack([V[:,-1],W[:,-1]]),WOVEN,BLACK)
        a.seam(key,V[0],.238,color((52,54,56)),RIB,10)
        a.seam(key,V[3]+N[3]*.066,.071,color((63,65,65)),WOVEN,8)
        a.seam(key,V[6]+N[6]*.046,.056,color((26,26,27)),RIB,6)
        # Russet piping on the rear, beyond the padded roll.
        z=V[0,:69].copy()+N[0,:69]*3.86+[.0,.76,.0]
        a.seam(key,z,.91,color((106,39,23)),SOFT,14)
        a.seam(key,z+N[0,:69]*.824,.122,color((79,24,16)),RIB,9)
def bake():
    labels()
    a=Outfit();assembly(a)
    for name,v,_ in a.groups:
        if int(name[:2]) not in (14,15,16,17,18,19):continue
        x,y,z=v[:,:3].T
        hold=smooth(-15.931,.661,y)*smooth(2.984,-6.731,z)
        # Roll the upper yoke in toward the nape without moving the
        # shoulder pivots or interfering with the raised arm.
        x*=1.-.181*hold
        y-=hold*(.823+1.317*smooth(12.,-5.,x))
        z-=hold*.797
        if name.startswith('16'):
            v[:,6:9]*=.512
            v[:,6:9]=lerp(v[:,6:9],color((73,24,19)),smooth(-11.,-.51,y)[:,None])
        if name.startswith('14'):v[:,6:9]*=[.896,.771,.69]
        if name.startswith('18'):v[:,6:9]*=.791
    for side in (-1,1):wardrobe.cushion(a,side,True)
    seal(a)
    a.save(ASSETS/'tunic.npz')
    a=Outfit();trousers(a);a.save(ASSETS/'trousers.npz')
if __name__=='__main__':bake()

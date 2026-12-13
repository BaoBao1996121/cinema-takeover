"""Terminal two. The lifting shoes sit on independent guides. The central
shaft steps down to two cable sockets high over the low transfer bridge.
All stations are in apron coordinates. Model units follow the 02 car.
"""
from yard import Builder,rot,pi,cos,sin,np,unit,gain,shift
from apron import Z,lamp,steel_post
from quay_labels import plaque,label
EAST=np.array((1.,.0,.0))
NORTH=np.array((.0,1.,.0))
UP=np.array((.0,.0,1.))

def crown(a):
    # Four faces under cladding, separate parapets and the free opening
    # between the two root piers visible from the boarding deck.
    for s in (-1,1):
        x=10.14*s+(10.63 if s>0 else -1.91)
        w=(12.81 if s>0 else 21.12)
        a.frame((x,48.,Z))
        a.box((0.,.0,11.71),(w,15.63,24.12),'beam',35)
        for j in (-1,1):
            a.box((j*(w*.5-.584),-.62,9.4),(1.286,16.498,19.87),'metal',21)
            a.box((j*(w*.5-1.762),-8.3,10.243),(.642,1.114,20.672),'dark')
            a.box((j*(w*.5-1.812),-8.903,9.4),(.152,.115,18.315),'fog')
            a.girder((j*(w*.5-.9),-7.,18.),(j*(w*.5-.5),-12.5,1.3),1.23,'metal',2.46)
            a.box((0.,j*7.815,9.4),(w-6.4,.84,18.664),'brace',27)
            a.box((0.,j*8.325,10.9),(w*.429,.272,12.53),'beam',35)
            a.box((2.23,j*8.347,10.942),(1.812,.49,8.583),'metal')
        for j in range(-2,3):
            a.box((.471*j,-8.526,10.12),(.191,.311,17.69),'roof')
        a.box((.0,.0,21.27),(w+.81,17.716,1.456),'metal')
        a.frame()
        a.truss((x,42.,19.274),(.0,42.,19.482),(.0,0.,2.62),7,.39)
        a.truss((x,54.,19.274),(.0,54.,19.482),(.0,0.,2.62),7,.39)
    a.frame((.0,49.,.0))
    a.box((0.,0.,39.514),(31.62,14.638,41.506),'beam',35)
    a.box((.0,.0,20.216),(37.64,17.6,2.164),'metal')
    a.box((.0,.0,22.8),(34.69,16.681,2.881),'roof')
    a.box((.0,.0,60.37),(31.33,14.86,1.14),'roof')
    for j in (-1,1):
        a.box((.0,j*7.38,39.56),(11.71,.537,40.942),'roof',27)
        for x in (-6.903,6.903):
            a.box((x,j*7.67,39.47),(1.52,.99,40.912),'metal')
        for s in (-1,1):
            a.box((s*12.66,j*7.066,40.02),(8.872,1.272,43.187),'brace')
            a.box((s*10.79,j*7.631,39.323),(5.328,.593,39.116),'7C8580')
            a.box((s*14.069,j*8.009,39.3),(.347,.373,39.24),'dark')
            a.box((s*16.36,j*7.448,39.026),(1.034,2.064,39.181),'beam')
            a.box((s*16.91,j*7.448,38.985),(.361,.46,41.42),'brushed')
            a.box((s*7.58,j*8.327,23.457),(2.219,.613,4.821),'dark',35)
            a.box((s*7.61,j*8.611,23.684),(1.764,.281,3.909),'metal',36)
            a.girder((s*14.19,j*6.,60.03),(s*8.04,j*5.,70.486),1.748,'beam',2.336)
            for i in range(2):
                a.pipe((s*(8.51+i*.49),j*7.77,18.113),(s*(8.51+i*.49),j*7.77,61.171),.139,'metal',21)
        for x in np.linspace(-4.7,4.7,10):
            a.box((x,j*7.814,39.2),(.163,.172,39.42),'beam')
        for z in (20.01,33.94,46.93,53.69,60.51):
            a.box((.0,j*8.031,z),(32.86,.641,.395 if z<60 else 1.74),'beam')
        a.truss((j*16.56,-6.7,17.),(j*16.56,-6.7,60.),(0.,13.4,0.),5,.73,'metal','beam',double=True)
    a.box((.0,.0,97.86),(17.94,13.013,75.13),'beam',35)
    for j in (-1,1):
        a.box((j*8.39,.0,96.694),(2.912,13.703,77.528),'metal',27)
        a.box((j*9.373,.0,96.459),(1.162,12.79,74.73),'dark')
        a.box((.0,j*6.19,97.283),(13.164,.886,73.27),'roof',27)
        for s in (-1,1):
            a.box((s*9.588,j*6.44,95.24),(.612,.881,77.5),'metal',21)
            a.box((s*6.61,j*6.983,97.273),(.91,.691,73.441),'beam')
            a.pipe((s*5.513,j*6.737,61.713),(s*5.513,j*6.737,137.978),.19,'brushed',21)
        a.truss((j*9.843,-5.52,67.),(j*9.843,-5.52,126.),(0.,11.04,0.),8,.486,'beam','metal')
    for z in (68.4,78.63,94.93,112.08,128.04,133.31):
        a.box((.0,.0,z),(20.631,15.913,1.346),'beam')
        a.box((.0,.0,z+.51),(20.781,16.038,.319),'metal')
        for s in (-1,1):
            a.guard((-10.27,s*7.87,z+.69),(10.27,s*7.87,z+.69),.814,.039,'metal','brushed',1.976)
    # The broad transverse overhang cuts across the sky just as the
    # two faces of the lower pressure shoe separate.
    for s in (-1,1):
        a.box((s*22.32,.0,120.83),(28.84,14.19,17.858),'beam',35)
        a.box((s*23.36,.0,129.928),(30.36,14.77,1.37),'metal')
        for j in (-1,1):
            a.girder((s*7.41,j*5.718,104.59),(s*28.73,j*5.718,116.34),1.15,'brace',1.56)
            a.truss((s*10.32,j*7.328,116.37),(s*36.622,j*7.328,116.37),(0.,0.,6.524),6,.44,'beam','brushed',double=True)
            a.girder((s*9.838,j*7.544,117.65),(s*37.362,j*7.544,117.65),.229,'metal')
        for x in (17.66,20.928,29.53,32.272):
            a.box((s*x,0.,118.731),(2.625,14.658,4.591),'brace',27)
        a.guard((s*9.83,-7.26,130.62),(s*37.961,-7.26,130.62),1.03,.044,'metal','ochre',1.64)
    # Side bearing casings and arched shoulders
    for s in (-1,1):
        a.box((s*17.74,.0,105.6),(13.12,13.63,10.52),'beam',27)
        a.box((s*16.47,.0,110.98),(15.78,15.203,1.156),'metal')
        a.girder((s*7.3,.0,98.),(s*21.61,.0,106.108),11.726,'beam',5.174)
        a.pipe((s*16.,0.,108.),(s*16.,.0,115.16),3.189,'roof',21,20)
        a.pipe((s*16.,0.,114.6),(s*16.,.0,115.38),3.61,'metal',21,20)
        for j in range(16):
            u=j*(2.*pi/16)
            x=s*16.+cos(u)*3.34;y=sin(u)*3.34
            a.pipe((x,y,115.15),(x,y,116.23),.121,'brushed',21,6)
        a.box((s*6.551,.0,137.49),(6.782,13.888,7.125),'metal')
        a.box((s*6.248,.0,141.34),(8.,14.143,.97),'roof')
    a.box((.0,.0,139.971),(8.432,13.127,2.692),'roof')
    a.frame()
    for s in (-1,1):
        a.box((s*6.18,50.,156.39),(1.883,9.74,33.982),'beam',27)
        a.box((s*6.18,50.,174.23),(2.436,11.9,5.94),'metal')
        for j in (-1,1):
            a.box((s*6.18,50.+j*5.51,168.99),(1.218,.874,55.99),'metal',21)
            a.girder((s*6.18,50.+j*5.51,175.),(s*9.84,50.+j*5.51,196.38),.437,'beam')
            a.girder((s*6.18,50.+j*5.51,189.67),(s*14.85,50.+j*5.51,203.6),.796,'metal')
            a.girder((s*6.18,50.+j*5.51,197.12),(s*24.71,50.+j*5.51,205.31),1.571,'beam',2.128)
        a.truss((s*6.61,44.,173.),(s*6.61,44.,202.1),(0.,12.,0.),5,.61,'metal','beam')
        a.pipe((s*21.74,50.161,201.6),(s*21.74,50.161,207.14),2.27,'beam',21,12)
    for z in (145.68,173.49,197.61):
        a.box((0.,50.,z),(12.636,9.089,1.536 if z>180. else .674),'beam')
    for j in (-1,1):
        a.truss((-21.,45.+5.*j+4.8,204.),(21.,45.+5.*j+4.8,204.),(0.,0.,2.71),12,.431,'beam','metal')
    # Correct the aperture on the back of the pad from the crossed
    # camera rays at shots 15 and 28. The upper saddle stays in place.
    mesh=a.mesh()
    z=mesh[:,2]
    z+=6.16*np.clip((z-6.)/11.,.0,1.)*np.clip((45.-z)/17.,.0,1.)
    # Preserve the masonry at ground level and taper the landing between
    # the two terraces. The key and fill should meet on the long shoulders.
    mesh[:,0]*=np.interp(z,[22.,36.,60.,78.,100.,154.],[1.,.918,.732,.814,1.,1.])
    a.data=[mesh]
    return a

def dock(a):
    for s in (-1,1):
        for j in (-1,1):
            # Sliding shoes, twin polished guide strips and inspection tracks.
            x=s*28.76;y=j*5.24
            a.box((s*31.17,y,34.),(7.327,5.67,94.4),'beam',27)
            a.box((s*29.12,y,32.5),(3.233,4.979,89.6),'brace',35)
            a.box((x,y,34.7),(2.677,4.336,91.69),'brushed')
            a.box((s*27.357,y,32.8),(.447,2.374,88.93),'roof',21)
            a.box((s*27.24,y,32.8),(.716,.338,87.77),'metal',21)
            for f in (-1,1):
                a.box((s*27.263,y+f*1.088,33.95),(.877,.272,90.146),'shell',21)
                a.pipe((s*28.44,y+f*2.19,-10.66),(s*28.44,y+f*2.19,79.17),.219,'metal',21)
                a.box((s*29.28,y+f*2.796,39.66),(2.078,.74,84.04),'7A8079')
                a.box((s*29.34,y+f*3.193,39.41),(.78,.078,82.692),'cream',21)
            for z in range(0,79,6):
                a.box((s*28.091,y+j*2.924,z),(.88,.607,.451),'beam')
                a.box((s*28.28,y+j*3.226,z+.055),(.514,.097,.154),'ochre')
                a.box((s*29.71,y+j*3.21,z+.23),(1.712,.101,.472),'beam',36)
        # The foreground tower face extends from the car's outer edge to
        # the bridge bearing. Access stairs are separate scenery.
        a.box((s*35.72,-5.35,40.44),(6.36,32.91,85.64),'dark',27)
        a.box((s*36.24,-21.071,39.533),(9.852,7.342,84.33),'roof',35)
        for y in (-23.86,-13.21,11.42):
            for x in (29.3,40.09):
                a.box((s*x,y,39.59),(1.721,1.937,83.48),'brushed')
                a.box((s*x,y-.71,39.59),(1.63,.851,83.441),'fog')
                a.box((s*(x+.66),y-1.148,39.56),(.139,.116,83.614),'shell')
                a.box((s*x,y-1.166,40.41),(.636,.075,81.632),'96988F')
                a.box((s*(x-.62),y-.718,39.512),(.354,.96,83.617),'metal',21)
                a.box((s*(x+1.042),y,39.4),(.527,1.622,83.117),'metal')
        for y in (-23.957,-13.91,10.88):
            a.truss((s*29.46,y,-1.),(s*29.46,y,80.7),(s*10.39,0.,0.),11,.797,'brushed','metal',double=True)
            a.truss((s*29.74,y-.737,-1.),(s*29.74,y-.737,80.7),(s*9.969,0.,0.),11,.41,'brace','brushed')
            for z in np.linspace(-1.,80.7,12):
                a.box((s*34.735,y-.82,z),(9.477,.732,.813),'brushed')
                a.box((s*34.824,y-1.16,z+.367),(9.968,.243,.199),'cream')
                for p in (30.85,38.61):
                    a.girder((s*p,y-1.,z-.38),(s*(p-.6 if p<31 else p+.62),y-1.,z-1.616),.372,'brace')
        for x in (30.01,39.728):
            a.truss((s*x,-23.99,.0),(s*x,-23.99,81.05),(0.,10.22,0.),11,.63,'metal','brushed',double=True)
            a.truss((s*x,-13.56,.0),(s*x,-13.56,81.05),(0.,25.12,0.),7,.849,'beam','metal',double=True)
            for y in (-20.732,-14.912,8.91):
                a.pipe((s*x,y,-1.91),(s*x,y,81.35),.263,'brushed',21,12)
                for z in np.arange(2.11,79.24,7.453):
                    a.pipe((s*x,y,z),(s*x,y,z+.421),.351,'metal',21,9)
        for z in (4.384,19.913,34.79,49.643,64.491,80.762):
            a.box((s*34.841,-7.318,z),(12.421,36.112,.512),'metal',21)
            a.box((s*34.921,-24.267,z+.11),(12.482,2.071,.316),'brushed')
            a.guard((s*29.087,-25.372,z+.288),(s*40.934,-25.372,z+.288),.599,.026,step=1.3)
            if z<=70.:
                a.box((s*34.718,-25.411,z-.271),(9.98,.145,.368),'roof',36)
                for i in range(-3,4):
                    a.box((s*34.72+i*1.352,-25.603,z-.331),(.318,.248,.133),'light',23)
            for j in (-1,1):
                a.guard((s*(34.64+j*5.689),-25.,z+.288),(s*(34.64+j*5.689),-14.761,z+.288),.666,.026,step=1.293)
        # Angled faces further aft; carry longitudinal support rail.
        a.truss((s*28.,12.,.0),(s*28.,12.,77.),(s*12.,.0,.0),11,.89,'metal','beam',double=True)
        a.box((s*30.233,12.83,38.222),(5.152,4.713,80.417),'brace',27)
        a.box((s*31.11,16.11,39.08),(2.983,2.134,80.033),'metal')
        a.box((s*35.213,-6.8,81.425),(10.674,36.727,1.872),'brace')
        for y in (-21.,-16.,-5.,6.,9.):
            a.box((s*35.24,y,82.193),(10.98,1.046,.778),'brushed')
        for y in (-21.,-3.,11.2):
            a.box((s*29.881,y,82.311),(1.227,1.142,1.636),'metal')
            a.pipe((s*29.881,y,83.),(s*29.881,y,83.66),.219,'red',34)
        # Running track framed into the bridge below the great chord.
        a.girder((s*33.4,-19.972,75.46),(s*29.71,-10.,80.412),1.988,'brushed',2.722)
        a.girder((s*34.59,-19.52,86.014),(s*29.61,-9.871,81.617),1.359,'metal',1.676)
    return a


def shoe(a):
    # Top of the carrier is immediately under the surveyed -9.347 boss.
    # Do not put a solid plate through the jets or cable groups.
    a.box((.0,.0,-9.94),(25.26,14.032,.92),'7A7970',21)
    a.box((.0,.0,-9.46),(24.42,11.96,.201),'beam',35)
    for j in (-1,1):
        a.box((j*6.131,.0,-10.441),(11.961,13.647,.213),'85857A',20)
        a.box((j*6.131,.0,-10.554),(4.78,6.649,.08),'dark',35)
        for v in (-1.,1.):
            a.box((v*12.171,j*4.31,-10.517),(.427,3.436,.319),'metal')
            a.box((v*12.344,j*4.31,-10.626),(.217,2.834,.132),'brushed')
        for k in range(5):
            a.box(((k-2)*4.811,j*7.025,-9.912),(4.697,.122,.846),'metal',27)
        for t in np.linspace(-1.99,1.99,10):
            a.girder((j*6.131+t,-3.187,-10.59),(j*6.131+t,3.187,-10.59),.107,'beam')
        for t in np.linspace(-3.04,3.04,13):
            a.girder((j*6.131-2.21,t,-10.621),(j*6.131+2.21,t,-10.621),.061,'brushed')
        a.box((0.,j*6.243,-10.348),(24.71,.279,.298),'metal',21)
        a.box((.0,j*6.463,-10.18),(24.198,.188,.163),'brushed')
        a.box((.0,j*6.416,-9.666),(24.424,.163,.128),'fog')
        a.box((.0,j*8.351,-9.765),(10.263,3.984,.771),'beam')
        a.box((.0,j*8.367,-10.106),(9.991,3.879,.234),'brace',36)
        a.box((.0,j*10.332,-9.61),(10.043,.236,.414),'brushed',21)
        for i in range(-3,4):
            a.box((i*1.382,j*10.564,-9.619),(.843,.213,.193),'metal')
        a.box((0.,.0,-10.63),(.433,16.78,.19),'metal')
        for t in (-3.14,.0,3.14):
            a.box((.0,t,-10.607),(3.392,1.723,.156),'roof',36)
            a.box((j*.866,t,-10.693),(.09,1.703,.15),'metal')
        for u in np.arange(-11.,11.7,1.317):
            a.box((u,j*6.442,-9.987),(.209,.217,.704),'brace')
        for s in (-1,1):
            # Independent terminal lock, hydraulic ram and flexible hose.
            a.frame((.0,j*5.24,.0))
            a.box((s*26.345,0.,-4.428),(1.46,3.923,13.977),'beam',35)
            a.box((s*26.141,.0,-4.09),(1.243,4.241,13.67),'brushed',21)
            a.box((s*25.503,.0,-4.46),(.371,3.083,12.84),'metal',27)
            for z in (-9.877,-8.75,-7.591,-6.84,-5.76,-4.636,-3.511,-2.387,-1.264,1.557):
                a.box((s*25.39,.0,z),(.64,3.96,.211),'beam')
                a.box((s*25.99,j*2.11,z),(1.27,.14,.163),'brushed')
            for side in (-1,1):
                for z in (1.713,-9.978):
                    a.pipe((s*26.32,side*1.24,z),(s*26.32,side*2.21,z),.431,'roof',21,12)
                    a.pipe((s*26.32,side*2.181,z),(s*26.32,side*2.256,z),.236,'brushed',21,9)
                a.box((s*23.913,.918*side,-5.68),(.368,.274,6.118),'metal')
                a.girder((s*23.891,side*.961,-8.612),(s*25.761,side*1.179,-1.42),.38,'beam',.63)
                a.girder((s*23.887,side*.894,-7.437),(s*25.537,side*1.318,-10.14),.351,'fog')
                a.girder((s*24.026,side*.876,-4.351),(s*25.42,side*1.217,-3.031),.239,'metal')
            a.box((s*24.327,.0,-6.391),(1.16,2.361,6.108),'brace',27)
            a.box((s*25.044,.0,-10.181),(2.074,2.743,2.293),'beam')
            a.girder((s*24.396,.0,-9.12),(s*12.791,.0,-10.103),.878,'897559',1.163)
            for y in (-.451,.451):
                a.girder((s*24.481,y,-9.121),(s*13.,y,-10.137),.142,'brushed',.894)
            a.box((s*12.651,.0,-9.904),(1.191,2.236,1.197),'beam')
            a.pipe((s*12.633,-1.464,-9.852),(s*12.633,1.464,-9.852),.571,'brushed',21,16)
            # A variable-length tension member follows each shoe until
            # the stroke ends. Its upper end is pinned on the mast.
            hinge=np.array((s*19.184,-j*.021,-4.282))
            joint=np.array((s*28.16,-j*.021,78.214))
            a.pipe(hinge,joint,.154,'686B63',39,12)
            a.pipe(hinge,hinge*.979+joint*.021,.266,'brushed',39,9,r2=.163)
            a.pipe(hinge-[.0,1.271,.0],hinge+[0.,1.273,.0],.618,'brace',21,14)
            a.pipe(hinge-[.0,1.389,.0],hinge+[0.,1.394,.0],.283,'brushed',21,14)
            p=np.asarray((s*25.42,0.,.973));q=np.asarray((s*12.668,0.,-9.846))
            center=lambda t:p*(1.-t)+q*t
            a.pipe(p,q,.799,'beam',21,16)
            a.pipe(center(.183),center(.641),1.174,'brace',21,14)
            for t in (.13,.178,.243,.339,.494,.61,.649,.712,.927):
                a.pipe(center(t),center(t+.039),1.217 if .15<t<.671 else .972,'fog' if t in (.178,.712) else 'brushed',21,14)
            for side in (-1,1):
                pad=NORTH*side*.966-UP*.452
                a.girder(p+.48*pad,q+.48*pad,.441,'metal',.794)
                a.pipe(center(.063)+pad,center(.921)+pad,.178,'brushed',21)
                a.pipe(center(.346)+pad,center(.521)+pad,.23,'bronze',21)
                a.line([p+[.0,side*1.44,.0],center(.419)+[0.,side*1.31,-1.226],
                        center(.674)+[0.,side*1.21,-1.228],q+[0.,side*1.11,.0]],.07,'roof')
            a.pipe((s*25.513,-1.722,.837),(s*25.513,1.722,.837),1.1,'beam',21,14)
            a.pipe((s*25.513,-1.88,.837),(s*25.513,1.88,.837),.64,'metal',21,14)
            a.line([(s*(25.-12.463*x),j*1.041,-9.61-.8*x-2.41*sin(pi*x)) for x in np.linspace(.0,1.,14)],.112,'roof',21)
            a.frame()
    return a

def build(parts=()):
    for name,fn in [('tower',crown),('dock',dock),('sled',shoe)]:
        if parts and name not in parts:continue
        a=fn(Builder(782))
        # The visible rack extends beyond the lift's own return rope.
        # Move its mounting and the matching sliding carriage as a unit.
        if name in ('dock','sled'):
            mesh=a.mesh()
            x=mesh[:,0]
            x+=np.sign(x)*np.interp(abs(x),[12.78,24.88],[.0,2.91])
            a.data=[mesh]
        a.save(name)
if __name__=='__main__':
    import sys
    build(sys.argv[1:])

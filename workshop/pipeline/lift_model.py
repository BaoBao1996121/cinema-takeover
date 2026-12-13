"""Two related lift cars: hand-authored metric shells from calibrated motion-picture evidence.
x right, y rear, z up. The passenger saloon faces -Y. The origin rides the car.
"""
from workshop import *
from book import tex
import random,math
N=(0,-1,0);B=(0,1,0);Z=(0,0,1);D=(0,0,-1)
def face(x,X,z,b,y,Y=None):
    return [(x,y,z),(X,y,z),(X,Y if Y is not None else y,b),(x,Y if Y is not None else y,b)]
def paint02(*xy):
    # Surveyed in the 989 x 339 crop at the berth. Keep one coordinate
    # convention for all facets. See 'berth' in book.py for plate provenance.
    assert len(xy)==8
    return [v+(617 if i%2==0 else 178) for i,v in enumerate(xy)]

def skin(a):
    a.part('01   Pressure hull',.046)
    rings=[(-6.94,10.65,11.30,2.1,2.24),(-6.65,11.15,11.47,2.48,2.3),(-3.5,12.12,13.32,2.72,2.84),
           (-3.16,12.17,13.58,2.83,2.98),(1.83,12.08,13.55,3.65,3.22),(3.18,11.91,12.91,3.42,3.14),
           (5.18,9.77,11.03,2.83,2.87)]
    loops=[[(x,y,z) for x,y in octagon(xm,ym,dx,dy)] for z,xm,ym,dx,dy in rings]
    a.section(loops,['tile','tile','gun','grey','paint','paint'])
    for s in (-1,1):
        a.rounded((s*8.84,.0,4.43),(2.62,20.11,1.97),.51,'bone')
        a.rounded((s*10.51,0,2.85),(2.15,18.39,2.55),.5,'grey')
        a.rounded((s*11.21,0,-.41),(1.82,19.45,5.67),.27,'ash')
        a.rounded((s*11.76,0,-1.05),(1.,17.95,4.69),.23,'grey')
    a.box((0,-13.5,-.71),(16.38,.86,4.69),'gun')
    a.rounded((0,-13.75,1.15),(17.57,1.,1.36),.12,'ash',1)
    a.box((0,-13.77,-2.58),(16.6,.83,.47),'grey')
    a.box((0,-13.355,-3.06),(16.53,.6,.51),'tile')
    a.part('02   Forward fascia',.017)
    # The small rectangular windows are separate from the structural mullions.
    def flat(x,X,z,b,y,slot,uv,mt='film',steps=2):
        a.photo(face(x,X,z,b,y),slot,uv,N,mt,steps)
    # upper tapered pilot shoulder and outer reveal
    crown=[(-5.57,-11.068,5.54),(5.57,-11.068,5.54),(5.57,-12.858,3.838),(-5.57,-12.858,3.838)]
    if a.name=='02':
        a.photo(crown,'berth',paint02(147,36,529,36,511,84,161,84),(0,-1,1),'coat',6)
    else:
        a.photo(crown,'hull',[735,210,981,180,965,194,730,225],(0,-1,1),'coat',4)
    forehead= [(-8.,-12.72,3.91),(8.,-12.72,3.91),(8.1,-14.22,1.767),(-8.1,-14.22,1.767)]
    if a.name=='07':
        a.photo(forehead,'hull',[650,217,1026,173,1015,215,630,263],(0,-1,1),'film',6)
    else:
        a.photo(forehead,'berth',paint02(57,85,618,85,591,165,84,165),(0,-1,1),'film',6)
    for side in (-1,1):
        a.prism([(side*x,y,z) for x,y,z in [(5.36,-12.72,3.91),(9.13,-12.47,3.94),(9.39,-10.52,5.37),(5.88,-10.89,5.33)]],
                [(side*x,y+.47,z-.26) for x,y,z in [(5.36,-12.51,3.8),(9.13,-12.47,3.78),(9.76,-10.51,5.4),(5.88,-10.89,5.4)]],'bone')
        a.box((side*7.83,-10.94,5.285),(1.8,.42,.093),'shadow')
        a.bar((side*7.01,-11.22,5.23),(side*8.63,-11.22,5.23),.072,'rim')
    if a.name=='02':
        flat(-8.12,-4.76,1.775,.365,-14.261,'berth',paint02(86,167,186,167,186,209,86,209))
        flat(-4.03,4.03,1.775,.365,-14.27,'berth',paint02(213,167,461,167,461,209,213,209),steps=6)
        flat(4.76,8.12,1.775,.365,-14.261,'berth',paint02(490,167,588,167,588,209,490,209),steps=4)
    else:
        flat(-8.12,-4.76,1.775,.365,-14.261,'hull',[625,264,698,255,698,286,626,298])
        flat(-4.03,4.03,1.775,.365,-14.27,'hull',[718,256,905,236,906,271,716,295],steps=6)
        flat(4.76,8.12,1.775,.365,-14.261,'fine',[502,205,659,174,659,258,502,286],steps=4)
    # Recessed, independently scaled central panel with a measured wing insignia.
    a.rounded((0,-13.981,-1.05),(8.27,.18,2.45),.14,'plate',1)
    if a.name=='07':
        flat(-4.01,4.01,.14,-2.133,-14.085,'hull',[733,302,894,282,895,340,730,352],'film',6)
        flat(-7.62,-5.02,-.12,-1.862,-14.118,'hull',[638,311,699,307,696,348,635,354])
    else:
        flat(-4.01,4.01,.14,-2.133,-14.085,'berth',[835,401,1074,401,1074,464,835,464],'film',4)
        flat(-7.62,-5.02,-.12,-1.862,-14.118,'berth',[711,401,798,401,798,454,711,455])
    if a.name=='02':
        flat(4.96,7.82,-.12,-1.86,-14.118,'berth',paint02(496,227,582,227,582,277,496,277),'film',3)
        flat(-8.06,8.06,-2.19,-2.78,-14.315,'berth',paint02(84,291,587,291,587,311,84,311),'film',5)
    else:
        flat(4.96,7.82,-.12,-1.86,-14.118,'hull',[937,279,1016,270,1016,317,936,326],'film',3)
        a.photo(face(-8.06,8.06,-2.19,-2.78,-14.315),'hull',[627,365,1015,330,1015,344,628,379],N,'film',5)
    for s in (-1,1):
        # The bevel of the photographic window has a thin graphite gasket.
        # Do not overlay a second row of panes in front of that surface.
        for x in (1.102,1.764,2.408,3.033):
            a.box((s*x,-14.29,.523),(.293,.019,.026),'alum')
        a.box((s*4.404,-14.08,-.373),(.802,.472,3.56),'shadow')
        a.rounded((s*4.404,-14.278,1.02),(.769,.236,1.531),.09,'ash',1)
        a.rounded((s*4.404,-14.415,1.006),(.626,.045,1.403),.072,'paint',1)
        a.cylinder((s*4.404,-14.46,1.225),(s*4.404,-14.49,1.225),.134,'gun',16)
        for j in range(6):
            a.box((s*(4.126+j*.115),-14.325,-1.00),(.06,.088,2.19),'brace')
        for h in (.08,-1.86):
            a.bar((s*4.15,-14.374,h),(s*7.84,-14.374,h),.065,'alum',.103)
        for x in (4.86,7.91):
            a.box((s*x,-14.127,-.977),(.057,.12,1.78),'alum')
        for z in (1.773,.365):
            a.box((s*2.06,-14.293,z),(3.89,.021,.036),'rim')
        a.box((s*4.03,-14.17,1.975),(.223,.22,.45),'case')
        a.cylinder((s*4.03,-14.18,2.13),(s*4.03,-14.18,2.37),.041,'steel')
        a.box((s*5.899,-14.345,-2.172),(.11,.13,.25),'gun')
        a.box((s*3.01,-14.339,-2.49),(.93,.218,.574),'ash')
        a.box((s*3.01,-14.472,-2.8),(.94,.158,.16),'safety')
        for j in range(3):
            a.bar((s*(2.65+.31*j),-14.561,-2.864),(s*(2.756+.31*j),-14.561,-2.736),.094,'case',.094)
        for x in [3.3,2.72]:
            a.box((s*x,-14.43,-2.258),(.07,.076,.53),'gun')
        # End light box, diagonal cheek, latch and lower bumper. Chamfers taper in two axes.
        a.rounded((s*8.536,-13.88,1.034),(1.1,.73,1.377),.13,'gun',1)
        a.rounded((s*8.536,-14.256,1.034),(.914,.082,.983),.11,'case',1)
        a.rounded((s*8.536,-14.303,1.045),(.781,.051,.372),.059,'steel',1)
        for dz in (.429,.314,-.314,-.429):
            a.bar((s*8.169,-14.306,1.04+dz),(s*8.881,-14.306,1.04+dz),.039,'gun' if dz>0 else 'case')
        for j in (-1,1):
            a.cylinder((s*(8.536+j*.372),-14.302,1.04),(s*(8.536+j*.372),-14.336,1.04),.035,'gun',9)
        a.box((s*4.701,-14.534,1.006),(.018,.012,1.153),'ring')
        def corner(x,y,z):return s*x,y,z
        def wing(lo,hi,w1=8.117,w2=11.286,d1=-14.,d2=-11.011):
            return [corner(w1,d1,hi),corner(w2,d2,hi),corner(w2,d2,lo),corner(w1,d1,lo)]
        a.photo(wing(-2.16,.31,8.115,11.409,-14.067,-11.154),'fine',[731,291,899,316,903,440,734,434],(s,-1,0),'film',4)
        for x in (.0,.071,1.846,1.901,2.447):
            a.bar(corner(8.417+x,-13.948+x*.927,-1.893),corner(8.417+x,-13.948+x*.927,.117),.043,'steel')
        a.prism(wing(-2.777,-2.162,8.102,11.434,-14.31,-11.357),wing(-2.777,-2.162,8.102,11.434,-13.71,-10.757),'grey')
        a.prism(wing(.287,1.773,8.932,11.352,-14.23,-11.75),wing(.287,1.773,8.932,11.352,-13.53,-11.05),'grey')
        a.prism([corner(8.11,-14.21,1.75),corner(8.,-12.715,3.91),corner(9.76,-10.54,5.39),corner(11.47,-11.52,1.78)],
                [corner(8.1,-13.93,1.45),corner(8.,-12.415,3.72),corner(9.76,-10.15,5.16),corner(11.47,-11.42,1.48)],'paint')
        for i in range(5):a.bar(corner(9.065+i*.22,-13.98+.193*i,1.57),corner(9.065+i*.22,-13.98+.193*i,.496),.019,'rim')
        for z in (1.94,-2.38):
            for x in (5.,6.65,7.91):
                a.cylinder((s*x,-14.335,z),(s*x,-14.357,z),.047,'gun',6)
    # Continuous lip avoids a light leak at grazing angles.
    a.box((0,-13.82,.181),(16.3,.542,.261),'grey')
    a.box((0,-13.842,-2.184),(16.58,.68,.093),'ash')
    a.part('03   Ablative shield',.014)
    for s in (-1,1):
        # Reinforced lower-facing chamfer is dark even under the bright photo exposure.
        a.prism([(s*7.61,-13.56,-3.49),(s*10.44,-11.27,-3.52),(s*9.62,-9.91,-6.81),(s*7.11,-12.02,-6.85)],
                [(s*7.58,-13.41,-3.49),(s*10.33,-11.19,-3.52),(s*9.41,-9.81,-6.81),(s*7.11,-11.72,-6.85)],'case')
        a.bar((s*8.32,-13.593,-3.65),(s*7.55,-12.136,-6.85),.19,'gun')
    for i in range(15):
        x=(i-7)*1.04
        a.prism([(x-.51,-13.56,-3.365),(x+.51,-13.56,-3.365),(x+.51,-11.585,-6.833),(x-.51,-11.585,-6.833)],
                [(x-.51,-13.39,-3.365),(x+.51,-13.39,-3.365),(x+.51,-11.415,-6.833),(x-.51,-11.415,-6.833)],'tile' if i%4 else 'case')
        a.photo([(x-.51,-13.58,-3.34),(x+.51,-13.58,-3.34),(x+.51,-11.62,-6.83),(x-.51,-11.62,-6.83)],
                 'shade',[756+i%4*44,354,798+i%4*44,350,817+i%4*44,413,779+i%4*44,417],(0,-1,-1),'ceramic')
    for j in range(21):
        a.box(((j-10)*.727,-13.623,-3.25),(.627,.118,.164),'shadow')
        if j%3==2:
            for k in range(4):
                a.bar(((j-10)*.727-.23+k*.136,-13.698,-3.308),((j-10)*.727-.18+k*.136,-13.698,-3.218),.056,'bronze')
    a.part('03B   Bumper lamps and clips',.004)
    # Light strips are backed by a folded shield. Their location moves with
    # the nose, remaining visible from underneath at the inspection lens.
    for s in (-1,1):
        x=s*3.008
        a.box((x,-14.521,-2.794),(1.037,.218,.197),'gun')
        a.box((x,-14.632,-2.79),(.902,.039,.131),'amber')
        a.box((x,-14.534,-2.896),(.919,.164,.03),'amber')
        for xx in (-.48,.48):
            a.bar((x+xx,-14.636,-2.903),(x+xx,-14.636,-2.68),.044,'rim')
        for u in (.942,1.932,4.12,5.027,6.08,7.161):
            a.box((s*u,-13.685,-3.216),(.834,.241,.194),'case')
            for k in range(6):
                dx=(k-2.5)*.131
                a.bar((s*(u+dx-.032),-13.809,-3.302),(s*(u+dx+.032),-13.809,-3.121),.061,'safety',.031)
            a.box((s*u,-13.816,-3.056),(.263,.029,.04),'ash')
        # Chamfered joints and latch pulls set into the corner faces.
        for v in (.141,.541,.863):
            px=8.18+3.12*v;py=14.12-2.908*v
            a.bar((s*px,-py,-2.211),(s*(px+.118),-py+.101,-2.715),.036,'rim')
            for z in (-.351,-1.723):
                a.cylinder((s*px,-py,z),(s*(px+.071),-py-.085,z),.055,'case',8)
    # Flat belly markings from the close pass, separate from the moving docking truss.
    if a.name=='07':
        a.photo([(6.54,-9.84,-6.966),(9.77,-9.84,-6.966),(9.77,-7.73,-6.966),(6.54,-7.73,-6.966)],
                'dock',[853,310,963,254,1005,322,894,379],D,'ceramic',3)
    else:
        a.photo([(6.54,-9.84,-6.966),(9.77,-9.84,-6.966),(9.77,-7.73,-6.966),(6.54,-7.73,-6.966)],
                '02',None,D,'ceramic')
    a.photo([(-9.77,-9.84,-6.966),(-6.54,-9.84,-6.966),(-6.54,-7.73,-6.966),(-9.77,-7.73,-6.966)],
            'dock',[337,573,405,538,443,594,382,638],D,'ceramic',3)


def corner_modules(a):
    for sideX,sideY,label in [(-1,-1,'FL'),(1,-1,'FR'),(-1,1,'RL'),(1,1,'RR')]:
        sx,sy=sideX,sideY
        front=sy==-1
        def p(x,y,z):return (sx*x,sy*y,z)
        # Outer cladding is not a box: the faces turn out from the car by 21 degrees.
        def point(x,z,d=0):return p(x,12.04+(x-11.)*.349+d,z)
        name='04   Guide '+label
        a.part(name+' | castings',.047)
        shell=[(15.83,13.74),(19.18,14.92),(19.53,14.89),(20.91,12.42),(20.86,11.91),(17.4,9.55),(15.88,9.74),(15.51,10.5)]
        def loop(z,scale=1):
            return [p(18+(x-18)*scale,12.16+(y-12.16)*scale,z) for x,y in shell]
        a.prism(loop(-3.84),loop(3.15),'paint')
        a.prism(loop(-4.51),loop(-3.79,1.016),'gun')
        a.prism(loop(-4.66,.942),loop(-4.50),'case')
        a.prism(loop(3.105),loop(3.44,.959),'bone')
        a.prism(loop(3.39,.895),loop(3.62,.822),'ash')
        a.prism(loop(3.62,.822),loop(3.68,.806),'gun')
        a.rounded(p(18.12,12.32,3.68),(2.48,2.15,.16),.39,'steel')
        # Upper arm, lower arm, recessed pocket and aft reinforcement.
        a.prism([point(10.78,2.21),point(15.96,3.352),point(15.96,1.997),point(10.78,1.326)],
                [point(10.78,2.21,-2.93),point(15.96,3.352,-2.93),point(15.96,1.997,-2.93),point(10.78,1.326,-2.93)],'paint')
        a.prism([point(10.72,-3.494),point(16.03,-3.143),point(16.03,-4.603),point(10.72,-4.525)],
                [point(10.72,-3.494,-3.03),point(16.03,-3.143,-3.03),point(16.03,-4.603,-3.03),point(10.72,-4.525,-3.03)],'grey')
        a.box(p(13.38,9.494,-.71),(5.31,1.42,6.65),'grey' if sx==1 else 'gun')
        a.box(p(11.43,10.15,-.23),(1.22,3.51,5.4),'grey')
        a.part(name+' | enamel')
        dir=(sx*.15,sy,0)
        # Preserve the handedness of the pressure cylinder serials on all four assemblies.
        left=sx!=sy
        def group(photo,uv,points,finish='film',facing=dir,n=3):
            a.photo(points,photo,uv,facing,finish,n)
        xI,xO=15.93,19.32
        # The front is split into a number patch and a service hatch to allow independent ID changes.
        def patchI(z,b):
            return [point(xI,z,.137),point(xO,z,.137),point(xO,b,.137),point(xI,b,.137)]
        if a.name=='07':
            if left:
                group('hull',[1254,157,1345,124,1354,214,1261,232],patchI(3.217,.341))
            else:
                group('hull',[471,253,401,251,394,315,465,317],patchI(3.217,.341))
        else:
            u,v=(841,952) if left else (952,841)
            group('berth',paint02(u,128,v,128,v,217,u,217),patchI(3.217,.341))
            group('berth',paint02(u,217,v,217,v,305,u,305),patchI(.341,-3.633))
            # The recessed inspection eye has a curved lower sill,
            # with its own catchlight in grazing illumination.
            for j in range(9):
                x0=17.663+.434*math.cos(3.141593*j/9)
                x1=17.663+.434*math.cos(3.141593*(j+1)/9)
                z0=-2.24-.425*math.sin(3.141593*j/9)
                z1=-2.24-.425*math.sin(3.141593*(j+1)/9)
                a.bar(point(x0,z0,.161),point(x1,z1,.161),.052,'rim')
            if left:group('fine',[1089,508,1305,415,1319,470,1101,555],patchI(-3.633,-4.517))
            else:group('hull',[461,413,388,413,384,431,464,435],patchI(-3.633,-4.517))
        if a.name=='07' and left:
            group('hull',[1261,232,1353,213,1365,341,1255,355],patchI(.341,-3.633))
            group('fine',[1089,508,1305,415,1319,470,1101,555],patchI(-3.633,-4.517))
        elif a.name=='07':
            group('hull',[465,317,394,315,385,413,459,415],patchI(.341,-3.633))
            group('hull',[461,413,388,413,384,431,464,435],patchI(-3.633,-4.517))
        group('fine',[928,132,1147,60,1149,92,924,167],[point(x,z,.043) for x,z in ((10.78,2.21),(15.96,3.352),(15.96,1.997),(10.78,1.326))])
        group('fine',[929,521,1080,476,1065,558,923,559],[point(x,z,.053) for x,z in ((10.72,-3.494),(16.03,-3.143),(16.03,-4.603),(10.72,-4.525))])
        group('fine',[1339,57,1505,64,1524,399,1356,391] if left else [1505,64,1339,57,1356,391,1524,399],
              [p(19.566,14.89,3.),p(20.933,12.437,2.7),p(20.933,12.437,-3.608),p(19.566,14.89,-3.608)],'film',(sx,0,0))
        # Pipe junctions remain solid geometry when the user moves off the photographed surfaces.
        a.part(name+' | cavity',.015)
        a.rounded(p(13.58,11.663,-.624),(3.64,.229,5.236),.26,'paint' if sx==1 else 'case',1)
        a.rounded(p(13.46,11.847,-.559),(2.83,.05,4.096),.12,'grey' if sx==1 else 'gun',1)
        slab=[p(x,11.912,z) for x,z in [(11.912,1.434),(15.183,1.434),(15.183,-3.239),(11.912,-3.239)]]
        if a.name=='02':
            u,v=(684,823) if left else (823,684)
            a.photo(slab,'berth',paint02(u,156,v,158,v,293,u,293),(0,sy,0),'film',4)
        elif left:
            a.photo(slab,'hull',[1132,238,1241,210,1240,330,1138,359],(0,sy,0),'film',3)
        else:
            a.photo(slab,'hull',[589,295,477,285,477,396,592,403],(0,sy,0),'film',3)
        for x in (11.61,15.438):
            a.cylinder(p(x,12.023,-3.535),p(x,12.023,1.937),.165,'steel',12)
            a.cylinder(p(x,12.023,-1.77),p(x,12.023,1.42),.214,'alum',12)
            for z in (-2.98,-.48,1.36):
                a.box(p(x,12.24,z),(.41,.69,.27),'gun')
                a.cylinder(p(x,12.562,z),p(x,12.697,z),.116,'alum',8)
                a.cylinder(p(x,12.69,z),p(x,12.723,z),.052,'gun',6)
        a.bar(p(12.071,12.039,1.24),p(14.691,12.039,1.24),.094,'steel')
        a.box(p(15.17,11.962,-.707),(.549,.17,4.029),'case')
        a.box(p(15.18,12.067,.019),(.062,.079,.289),'safety')
        for x,z in ((12.,-2.56),(14.813,-1.1),(14.994,.813)):
            a.box(p(x,12.035,z),(.174,.197,.52),'rim')
        a.part(name+' | carriage',.028)
        # Twin vertical cable sleeves. A hollow bore rather than a capped cylinder.
        cx,cy=sx*13.83,sy*10.085
        a.tube(cx,cy,[(-4.89,.682),(-4.89,1.102,'gun'),(-4.68,1.36,'steel'),(-3.31,1.36,'gun'),
            (2.08,1.41,'ash'),(2.59,1.55,'steel'),(4.39,1.55,'gun'),(4.48,1.5,'steel'),
            (6.04,1.498,'gun'),(6.198,1.617,'ring'),(7.226,1.597,'gun'),(7.45,1.463,'steel'),
            (7.51,1.35,'ring'),(7.51,.673,'case'),(-4.89,.682,'shadow')],n=24)
        for z in (2.436,2.666,4.74,6.097,6.34,7.235):
            a.cylinder(p(13.83,10.085,z-.037),p(13.83,10.085,z+.037),1.604,'ring',24,cap=False)
        a.box(p(13.83,11.631,5.753),(.922,.368,.821),'brace')
        a.bar(p(13.83,11.817,5.742),p(16.808,12.9,3.729),.268,'bronze',.31)
        a.bar(p(13.83,11.817,5.612),p(15.907,13.329,3.33),.269,'bronze',.27)
        a.bar(p(15.211,12.496,2.833),p(15.153,12.489,4.768),.371,'brace',.46)
        a.bar(p(15.39,12.504,3.464),p(17.96,13.088,4.036),.238,'bronze',.17)
        for j in (-1,1):
            a.box(p(12.48+j*.82,11.828,2.36),(.322,.413,.15),'gun')
            for z in (2.148,1.889):
                a.cylinder(point(12.408+j*.57,z,.091),point(12.408+j*.57,z,.172),.095,'steel',10)
        # Ceramic shield between the cable and the pair of hot exhaust throats.
        a.prism([p(15.068,9.315,-3.991),p(15.066,13.71,-4.442),p(15.454,12.803,-10.05),p(15.56,10.82,-10.585)],
                [p(15.312,9.315,-3.991),p(15.32,13.71,-4.442),p(15.673,12.803,-10.05),p(15.79,10.82,-10.585)],'brace')
        a.bar(p(15.521,12.765,-9.971),p(15.696,10.803,-10.41),.115,'gun')
        a.bar(p(18.22,15.05,-4.221),p(15.291,13.42,-6.14),.127,'bronze',.16)
        a.bar(p(16.52,13.999,-4.22),p(15.313,13.42,-6.15),.085,'rim')
        for i,x in enumerate((16.339,18.399)):
            cx,cy=sx*x,sy*12.27
            a.tube(cx,cy,[(-4.41,1.057),(-4.761,1.051,'case'),(-4.907,.978,'gun'),
                          (-5.028,.956,'ring'),(-5.012,.748,'bronze'),(-4.82,.72,'bore')],n=20)
            a.cylinder((cx,cy,-4.76),(cx,cy,-4.858),.775,'bore',20)
            for z in (-4.674,-4.793):a.cylinder((cx,cy,z+.017),(cx,cy,z-.017),1.062,'steel',20,cap=False)
        for i in range(5):
            pos=point(16.48+i*.49,-4.05,.23)
            a.rounded(pos,(.24,.14,.081),.031,'ruby' if i%2==1 else 'seal',1,2)


        # Deep angular heat shields on the return faces. These panels are visible
        # from a low angle past the forward assembly, and in free orbit.
        a.part(name+' | outer hatches',.018)
        def endcap(u,z,h=0):
            return p(17.40+3.46*u+h*.55,9.545+2.36*u-h*.832,z)
        def raised(u,U,z,Z,h,d,m):
            quad=lambda v:[endcap(t,k,v) for t,k in ((u,z),(U,z),(U,Z),(u,Z))]
            a.prism(quad(h),quad(h+d),m)
        outer=(sx,-sy,0)
        def surface(u,U,z,Z,h):
            return [endcap(u,z,h),endcap(U,z,h),endcap(U,Z,h),endcap(u,Z,h)]
        raised(.05,.934,-3.631,2.872,.001,.061,'ash')
        raised(.076,.912,-3.56,2.772,.041,.069,'bone')
        raised(.035,.955,-4.476,-3.71,.033,.086,'gun')
        panel=surface(.085,.908,2.767,-3.533,.126)
        if sx!=sy:panel=[panel[1],panel[0],panel[3],panel[2]]
        if a.name=='07':
            a.photo(panel,'hull',[1255,142,1351,130,1362,341,1250,356],outer,'film',4)
        else:
            a.photo(panel,'berth',[1457,315,1568,315,1568,392,1457,392],outer,'film',4)
        for u in (.116,.278,.79,.868):
            for z in (-3.284,.18,2.539):
                a.cylinder(endcap(u,z,.112),endcap(u,z,.151),.052,'gun',6)
        a.bar(endcap(.12,-3.806,.137),endcap(.906,-3.806,.137),.058,'steel')
        for u in (.188,.323,.449,.581,.717,.84):
            a.bar(endcap(u,-4.011,.13),endcap(u+.063,-4.011,.13),.047,'ruby')
        # Hinge geometry following the corner chamfer.
        def fin(x,z,d=0):return p(19.55+1.382*x+d*.875,14.901-2.47*x+d*.484,z)
        for begin,end in ((.03,.123),(.893,.971)):
            a.bar(fin(begin,-3.569,.015),fin(begin,2.966,.015),.086,'grey')
        a.bar(fin(.09,3,.04),fin(.891,2.783,.04),.105,'alum')
        a.bar(fin(.132,-3.643,.03),fin(.933,-3.642,.03),.142,'ash')
        a.prism([fin(.24,2.716,.04),fin(.819,2.599,.04),fin(.467,.76,.04),fin(.25,.74,.04)],
                [fin(.24,2.716,.213),fin(.819,2.599,.213),fin(.467,.76,.213),fin(.25,.74,.213)],'alum')
        a.bar(fin(.24,.81,.183),fin(.529,.83,.183),.16,'case')
        a.bar(fin(.22,.708,.17),fin(.56,.734,.17),.123,'gun')
        for i in (.131,.842):
            a.bar(fin(i,-3.316,.061),fin(i,.472,.061),.018,'gun')
        for j in range(9):
            for k in (.17,.89):a.cylinder(fin(k,j*.696-3.218,.033),fin(k,j*.696-3.218,.078),.039,'ring',7)
        for h in (-3.274,-2.933,1.354,1.792):
            a.bar(point(11.154,h,.065),point(12.183,h+.104,.065),.069,'ash')
        for v in range(4):
            a.bar(point(15.758+v*.051,-3.521,.067),point(15.758+v*.051,3.019,.067),.028,'alum')
        for x in (11.913,12.277,12.62,12.93):
            for z in (-2.919,-.621,.712):
                a.cylinder(p(x,11.939,z),p(x,12.027,z),.041,'steel',6)
        # Thin brass band between the pressure housing and the guide.
        a.bar(point(15.837,-3.673,.215),point(15.727,-4.777,.215),.286,'bronze',.402)
        a.cylinder(point(15.832,-3.969,.277),point(15.832,-3.969,.476),.126,'rim',12)
        for z in (-8.461,-8.283,-7.38,-6.235):
            a.bar(p(15.262,12.972,z),p(15.454,10.902,z-.16),.061,'bronze',.075)
        for i in range(4):
            a.bar(p(13.33+i*.178,11.658,6.48),p(13.33+i*.178,11.658,7.14),.101,'case')
        for i in range(6):
            a.bar(p(13.291,11.701,6.459+i*.117),p(13.961,11.701,6.459+i*.117),.047,'steel')
        for i in (-1,1):
            for j in range(4):
                t=11.915+.276*j
                a.box(p(18.111+i*.74,t,3.798),(.438,.17,.11),'ring')
        for i in range(3):
            a.cylinder(point(19.119,1.908+i*.197,.14),point(19.119,1.908+i*.197,.175),.031,'gun',6)

def underside(a):
    rng=random.Random(761)
    a.part('05   Berthing collar',.012)
    a.tube(0,0,[(-9.06,4.44),(-8.497,4.57,'gun'),(-8.445,6.26,'tile'),
                  (-7.81,6.327,'shadow'),(-7.54,6.77,'case'),(-7.21,7.1,'steel'),(-6.84,7.1,'tile')],n=40)
    for j in range(32):
        c=cos(j*pi/16);s=sin(j*pi/16)
        a.bar((5.7*c,5.7*s,-7.853),(6.65*c,6.65*s,-7.422),.143,'steel' if j%3 else 'gun',.15)
        if j%4 in [1,3]:a.cylinder((6.2*c,6.2*s,-8.36),(6.2*c,6.2*s,-7.3),.092,'bronze')
    a.rounded((0,0,-8.327),(23.42,5.75,1.148),1.176,'tile')
    a.rounded((0,0,-8.251),(9.868,19.63,1.036),.976,'shadow')
    # Centre net and lock beams. One continuous dark ground sits behind the open trusses.
    a.photo([(-4.64,-2.819,-9.069),(4.64,-2.819,-9.069),(4.64,2.819,-9.069),(-4.64,2.819,-9.069)],
            'grid',[851,498,1028,473,1052,521,883,546],D,'mesh',4)
    for s in (-1,1):
        a.bar((4.61*s,-2.93,-9.179),(4.61*s,2.93,-9.179),.134,'steel')
        a.bar((-4.61,2.88*s,-9.164),(4.61,2.88*s,-9.164),.159,'gun')
    for s in (-1,1):
        a.bar((-1.794,s*2.593,-9.221),(1.794,-s*2.593,-9.221),.129,'ring')
    for j in (-1,0,1):
        a.bar((-1.831,2.317*j,-9.184),(1.831,2.317*j,-9.184),.117,'steel')
    for s in (-1,1):
        a.part('06   Lock '+('A' if s<0 else 'B'),.013)
        # Truss geometry hangs below a photographic surface, with a left and a right hinge.
        a.photo([(-4.81,s*10.201,-9.104),(4.81,s*10.201,-9.104),(4.81,s*3.069,-9.104),(-4.81,s*3.069,-9.104)],
            'dock',[454,548,767,395,914,574,606,724],D,'mesh',6)
        a.photo([(-4.831,s*10.224,-8.29),(4.831,s*10.224,-8.29),(4.831,s*10.224,-9.273),(-4.831,s*10.224,-9.273)],
            'hull',[742,536,974,529,973,554,745,558],(0,s,0),'mesh',3)
        a.photo([(s*12.26,-2.739,-9.099),(s*4.802,-2.739,-9.099),(s*4.802,2.739,-9.099),(s*12.26,2.739,-9.099)],
            'grid',[743,522,851,498,894,544,765,566],D,'mesh',4)
        for y in [3.221,6.296,10.041]:
            a.bar((-4.86,s*y,-9.167),(4.86,s*y,-9.167),.173,'gun',.174)
        for y in (5.293,8.903,11.87):
            a.box((s*y,0,-8.961),(.741,4.515,.337),'gun')
            for j in range(5):a.box((s*y,-1.745+j*.874,-9.181),(.573,.484,.134),'case')
        for h in (-1,1):
            for x in (1.969,4.871):
                a.bar((h*x,s*3.012,-9.219),(h*x,s*10.068,-9.219),.183,'steel')
                a.bar((h*x,s*3.039,-8.516),(h*x,s*9.998,-8.516),.147,'gun')
            for y in (3.096,4.758,6.517,8.343,10.112):
                a.box((h*4.661,s*y,-8.991),(.524,.201,.59),'steel' if y>9. else 'gun')
                if y<10.:a.bar((h*4.866,s*y,-9.132),(h*4.866,s*(y+1.682),-8.42),.071,'ash')
                a.cylinder((h*4.63,s*y,-9.285),(h*4.63,s*y,-9.347),.087,'alum',6)
            for y in [2.779,1.5]:
                a.bar((s*4.83,h*y,-9.185),(s*12.33,h*y,-9.185),.164,'steel' if y>2 else 'gun')
            for k in range(6):
                x=4.861+k*1.215
                a.bar((s*x,h*2.782,-9.171),(s*(x+1.199),h*2.782,-8.587),.086,'steel')
                a.bar((s*x,h*2.782,-8.587),(s*(x+1.199),h*2.782,-9.171),.073,'gun')
            for x in [1.937,4.647]:
                a.box((x*h,s*10.255,-8.764),(.261,.146,.788),'alum')
                a.cylinder((x*h,s*10.322,-8.734),(x*h,s*10.4,-8.734),.09,'case',8)
        a.rounded((s*12.193,0,-8.77),(.63,5.077,.777),.29,'gun')
        for k in range(7):
            a.bar((s*12.19,(-2.22+.727*k),-8.91),(s*12.19,(-2.22+.727*k),-8.55),.257,'case')
        for k in range(32):
            x=rng.uniform(-4.264,4.264);y=rng.uniform(3.635,9.618)
            a.box((x,s*y,-8.065),(rng.uniform(.132,.696),rng.uniform(.22,.819),rng.uniform(.526,1.7)),rng.choice(['case','steel','gun','black']))
    a.part('06B   Docking ribs and return flanges',.004)
    for s in (-1.,1.):
        for i in (-1.,1.):
            a.bar((i*4.898,s*3.14,-9.25),(i*4.898,s*10.113,-9.25),.113,'gun',.09)
            for j in range(4):
                t=s*(3.153+j*1.733)
                a.bar((i*2.139,t,-9.23),(i*4.641,t+1.549*s,-9.23),.083,'gun',.054)
                a.bar((i*4.641,t,-9.233),(i*2.139,t+1.549*s,-9.233),.061,'steel',.052)
                for q in (-.691,.691):
                    a.cylinder((i*3.207+q,t,-9.204),(i*3.207+q,t,-9.331),.064,'steel',7)
            for j in range(5):
                x=i*(.324+.919*j)
                a.box((x,s*10.281,-8.921),(.622,.037,.266),'case')
                a.box((x,s*10.306,-8.922),(.472,.018,.128),'alum')
            # White polished ends used to centre the lock.
            a.box((i*2.148,s*10.257,-8.417),(3.968,.087,.094),'rim')
            a.box((i*2.148,s*10.257,-9.192),(3.968,.087,.103),'alum')
        for j in (-4.548,-1.981,1.981,4.548):
            a.box((j,s*10.364,-8.717),(.104,.071,.886),'bone')
    a.part('07   Titanium lattice')
    # Actual over-under rigid diagonals rather than flat black-painted boundaries.
    for s in (-1,1):
        for j in range(-8,9):
            y=j*.38
            for m in (-1,1):
                x0=max(-1.64,-1.72-y);x1=min(1.64,1.72-y)
                if x1>x0:
                    a.bar((x0,s*(8.175+m*(x0+y)),-9.224),(x1,s*(8.175+m*(x1+y)),-9.224),.055,'steel' if m>0 else 'gun')
            for m in (-1,1):
                a.bar((s*(3.033+x0*.62),m*(x0+y)*1.266,-9.215),(s*(3.033+x1*.62),m*(x1+y)*1.266,-9.215),.037,'gun')

def roof(a):
    a.part('08   Heat shield',.023)
    for s in (-1,1):
        a.rounded((s*7.694,0,5.384),(2.659,20.85,.43),.32,'bone')
        a.rounded((s*8.806,.0,5.599),(1.148,14.9,.144),.14,'case')
        for i in range(4):
            a.box((s*8.801,3.61*(i-1.5),5.674),(.964,3.469,.114),'gun')
        for x in range(-4,5):
            a.box((s*6.822,x*2.269,5.612),(.099,.104,.071),'grey')
        a.bar((s*6.501,-10.121,5.658),(s*6.501,10.121,5.658),.097,'ash')
        for i in (-1,1):
            a.rounded((s*7.94,i*8.938,5.595),(1.934,1.344,.156),.133,'case')
            for j in range(6):
                a.bar((s*7.13,i*(8.484+j*.162),5.679),(s*8.776,i*(8.484+j*.162),5.679),.071,'steel',.105)
    a.rounded((0,0,5.308),(12.92,22.16,.581),.902,'case')
    for y in (-1,1):
        for x in (-2,-1,0,1,2):
            for j in range(3):
                a.box((x*2.48,y*(j*1.753+6.181),5.615),(2.461,1.736,.075),'gun' if (x+j*2)%3 else 'case')
    # Seen from above in the fly-by. On the roof the marks read from
    # the rear service gallery. Do not reverse the forward number plates.
    a.rounded((0.,.1,5.621),(12.68,21.057,.086),.53,'case')
    a.photo([(4.016,-2.43,5.677),(-4.016,-2.43,5.677),(-4.016,4.65,5.677),(4.016,4.65,5.677)],a.name,None,Z,'coat')
    a.photo([(2.281,-6.721,5.702),(-2.281,-6.721,5.702),(-2.281,-4.914,5.702),(2.281,-4.914,5.702)],'mark',None,Z,'coat')
    for y in (-10.158,-7.661,-3.61,5.289,9.986):
        a.box((0.,y,5.678),(11.62,.029,.016),'gun')
    for y in (-9.638,9.392):
        for x in (-5.58,5.58):
            a.rounded((x,y,5.672),(.975,.938,.065),.09,'steel')
            for k in (-1,1):a.box((x+.281*k,y,5.731),(.11,.627,.061),'gun')
    for x in (-6.182,6.182):
        a.box((x,0.,5.669),(.037,19.652,.016),'gun')
    for s in (-1,1):
        a.bar((s*4.518,-5.418,5.673),(s*4.518,5.549,5.673),.048,'case')
        a.bar((-4.51,s*5.47,5.67),(4.51,s*5.47,5.67),.061,'case')
    a.part('09   Service trunk',.04)
    # The unexplored flanks use repeated bolted lids, vents and longitudinal pipe galleries.
    for s in (-1,1):
        a.rounded((s*12.181,0,-.396),(.329,16.89,5.765),.397,'case',0)
        a.box((s*12.248,0,2.072),(.385,18.29,.348),'rim')
        a.box((s*12.279,0,-2.764),(.387,17.929,.42),'ash')
        for j in range(7):
            y=(j-3)*2.391
            a.rounded((s*12.381,y,-.27),(.334,2.311,4.346),.217,'grey' if abs(j-3)!=2 else 'gun',0)
            if abs(j-3)==2:
                for i in range(16):
                    z=-2.239+i*.24
                    a.box((s*12.599,y,z),(.193,1.962,.099),'steel')
            else:
                a.rounded((s*12.554,y,-.095),(.122,2.111,3.806),.187,'bone' if j%3==0 else 'paint',0)
                for k in (-1,1):
                    for l in (-1,1):
                        a.cylinder((s*12.61,y+.887*k,l*1.61),(s*12.7,y+.887*k,l*1.61),.071,'steel',8)
                a.box((s*12.622,y,-1.38),(.077,.461,.173),'gun')
                a.box((s*12.622,y+.62,1.197),(.077,.334,.09),'safety')
        for z in (-3.172,-3.375,-3.591):
            a.cylinder((s*12.162,-8.872,z),(s*12.162,8.872,z),.098,'steel',10)
        for i in range(11):
            y=(i-5)*1.561
            a.box((s*12.222,y,-3.367),(.26,.105,.78),'gun')
        for z in (2.734,3.06):
            a.cylinder((s*11.816,-7.997,z),(s*11.816,7.997,z),.107,'ash',10)
        for y in (-7.,7.):
            a.bar((s*12.143,y,2.11),(s*10.168,y,5.23),.181,'alum',.26)
        # IDs readable from either side.
        a.photo([(s*12.71,s*y,z) for y,z in [(-.979,.927),(.979,.927),(.979,.287),(-.979,.287)]],
                a.name+'-side',None,(s,0,0),'film')
    a.part('10   Aft service door',.017)
    a.rounded((0,13.555,-.72),(18.36,.452,6.309),.366,'gun',1)
    a.rounded((0,13.858,-.655),(16.86,.43,5.777),.179,'grey',1)
    for s in (-1,1):
        a.box((s*3.95,14.06,-.66),(7.858,.177,5.22),'paint')
        for j in range(15):
            a.box((s*3.96,14.151,-3.15+j*.35),(7.831,.015,.012),'grey')
        for i in range(3):
            x=s*(5.391+i*.892)
            a.box((x,14.274,-.61),(.144,.26,5.861),'gun')
            for z in [-3.117,-.957,.193,1.9]:
                a.box((x,14.532,z),(.301,.411,.437),'bronze')
        for x in [8.1,8.469,8.891]:
            a.box((s*x,13.888,-.72),(.233,.774,6.039),'steel')
        for z in [-3.692,2.223]:
            a.box((s*3.944,14.163,z),(7.85,.422,.199),'ring')
        a.cylinder((s*4.761,14.358,-3.191),(s*4.761,14.358,2.126),.117,'bronze')
    a.photo(face(3.614,-3.614,1.105,-1.613,14.178),a.name+'-back',None,B,'film')
    a.photo(face(2.607,-2.607,-1.963,-3.02,14.179),'info',None,B,'film')

def make(number):
    a=Build(number)
    skin(a);corner_modules(a);underside(a);roof(a)
    if number=='02':
        # Higher shoulder over the pilot windows on the launch variant.
        # Transform all panels at the seam together, including the bevel.
        for name,(_,verts,*_) in a.groups.items():
            if not name.startswith(('01 ','02 ')):continue
            for j,(x,y,z) in enumerate(verts):
                dz=max(0.,1.-abs(z-3.899)/1.71)*min(1.,max(0.,(-y-10.)/1.725))
                verts[j]=(x,y,z+.357*dz)
    a.report()
    return a
if __name__=='__main__':
    make('07');make('02')

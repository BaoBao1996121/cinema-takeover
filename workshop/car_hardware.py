"""Inspectable service equipment and panels. Coordinates in metres, in the SEV body frame."""
from functools import lru_cache
from math import pi,sin,cos
import numpy as np
from carriage import Face, reflected, brass, black, cool, amber, slate, silver, gun, grey, aluminium, porcelain
from kit import circles,coal,ivory,tiles

steel=(.326,.311,.266)
stain=(.235,.192,.139)
nickel=(.56,.518,.441)
vinyl=(.018,.023,.025)
edge=(.49,.511,.49)
ochre=(.91,.502,.101)

def bracket():
    f=Face('xzy')
    t=Face()
    # Six-bar floating linkage, buried in the carrier's dark recess. Different
    # levels of extension let sunlight catch only the knuckles and plate edges.
    for j in (-1,1):
        z=-.576+j*1.512
        a,b,c=11.01,14.66,15.72
        f.cover(a,z,16.84,1.52,1.12,1.99,.118,steel,gun)
        f.cover(c,z,16.891,1.06,.923,.964,.083,steel,slate)
        for k in (-1,1):
            f.bar(a-.626*k,z,16.977,.142,.95,.288,nickel,30)
            f.skin(a,z+.257*k,16.861,.877,.114,vinyl)
            f.skin(a-.03,z+.252*k,16.863,.449,.058,black)
            f.bar(a+.464*k,z+.277*k,16.924,.091,.281,.149,aluminium,30)
            f.beam((a+.48,z+.236*k,16.296),(b,z+.519*k,16.43),.133,steel,30,h=.17)
        for k in (-1,1):
            x=a+.481*k
            for v in (-.42,.42):
                f.skin(x,z+v,16.85,.064,.059,gun,31)
        f.skin(a-.236,z-.019,16.851,.262,.123,ochre,32)
        f.bar(b,z,16.404,.987,1.12,.484,gun,30)
        f.bar(b,z,16.676,.898,.903,.142,stain,30)
        f.bar(b-.38,z,16.814,.181,.799,.257,nickel,30)
        f.beam((a+.546,z,16.48),(b,z,16.55),.197,aluminium,30,h=.134)
        f.beam((a+.641,z-.648*j,16.196),(b,z-.858*j,16.024),.214,steel,30,h=.188)
        f.beam((a+.653,z-.678*j,16.316),(b-.089,z-.886*j,16.136),.074,edge,30,h=.081)
        f.lathe(b+.161,z,[(16.72,.263),(16.845,.241,gun),(16.879,.207,nickel,30),
                             (16.879,.156,slate),(16.935,.132,steel,30),(16.955,.007,nickel,30)],10)
    for x in (10.05,11.24,15.06):
        t.lathe(x,16.346,[(-3.28,.157),(-2.36,.16,slate),(-2.27,.109,edge,30),
                          (.788,.109,aluminium,30),(1.087,.174,gun),(2.65,.17,nickel,30)],10)
    # Side guide pad, cable duct and flexible copper return.
    for k in range(4):
        d=15.89+k*.087
        f.pipe([(11.58,-1.81,d),(12.01,-1.38,d+.218),(13.03,-1.136+k*.133,d+.238),
                (14.22,-1.136+k*.133,d+.238),(14.54,-1.339,d)],.082,(brass,black,gun,grey)[k])
    for k in range(6):
        f.bar(12.35+k*.348,-.943,16.48,.063,.397,.22,slate,30)
    return np.vstack((f.mesh(),t.mesh()))

def door():
    f=Face('xzy')
    s=Face('yzx')
    b=Face('xyz',-1)
    # Recessed equipment access beneath the car number. Painted lip,
    # graphite seal, inspection grating and reinforced lifting points.
    f.cover(17.63,-1.612,16.739,1.442,3.232,.09,.403,slate)
    f.cover(17.63,-1.624,16.777,1.322,3.111,.065,.37,black)
    f.cover(17.63,-1.622,16.797,1.244,3.021,.039,.36,steel)
    f.grille(17.632,-.902,16.812,1.008,1.019,11,blade=slate)
    f.cover(17.632,-2.034,16.86,1.115,.888,.074,.151,gun)
    f.skin(17.63,-2.028,16.871,.799,.586,slate,33)
    for x in (16.141,19.016):
        f.bar(x,.005,16.705,.103,6.37,.149,nickel,30)
        for z in (-3.026,-1.56,.34,1.365,3.113):
            f.bar(x,z,16.781,.212,.189,.084,gun,30)
            f.skin(x,z,16.83,.139,.127,aluminium,31)
    for dx in (-1,1):
        x=17.63+dx*1.049
        f.bar(x,-1.66,16.685,.46,2.982,.04,grey,33)
        f.skin(x,-.703,16.722,.36,.145,ochre,32)
        f.skin(x,-1.04,16.716,.232,.236,aluminium,31)
        f.bar(x,-1.876,16.774,.183,.793,.168,gun,30)
        for z in (-2.31,-1.46):
            f.bar(x,z,16.804,.268,.171,.234,silver,30)
    for z in (3.154,.217,-3.187):
        f.bar(17.606,z,16.692,2.83,.073,.059,gun,30)
        f.skin(17.612,z+.046,16.721,2.892,.031,nickel)
    # Side reinforcement is gilded only at the wear edges. Oversized handles,
    # staggered hinges and bolt rows make the bogie readable after separation.
    for i in (-1,1):
        y=14.04+i*2.309
        s.bar(y,-.014,19.836,.163,5.775,.187,slate,30)
        for z in (-2.618,-1.218,-.299,.892,2.56):
            s.bar(y,z,19.946,.369,.39,.218,gun,30)
            s.skin(y,z,20.064,.316,.347,nickel,31)
        for z in (-2.933,-.586,2.548):
            s.bar(14.032+i*1.025,z,19.868,1.977,.131,.182,gun,30)
            s.skin(14.032+i*1.025,z,19.964,1.877,.067,edge,30)
        y=14.032+i*1.34
        s.bar(y,1.635,19.912,.13,1.567,.127,slate,30)
        for z in (1.123,2.14):
            s.bar(y,z,19.999,.299,.162,.166,gun,30)
            s.skin(y,z,20.087,.102,.112,aluminium,31)
        s.skin(14.032+i*.711,1.772,19.893,.982,.778,slate,33)
        s.skin(14.032+i*1.486,-.331,19.946,.626,.203,ochre,32)
        s.cover(14.032+i*1.443,-3.438,19.727,1.391,.64,.213,.123,slate)
        s.skin(14.032+i*1.444,-3.438,19.736,1.115,.36,vinyl,33)
    # Throat shrouds with annular flanges and separated petals.
    for u in (15.86,18.03):
        b.lathe(u,14.,[(4.775,.925),(5.069,.887,slate,30),(5.117,.817,nickel,30),
                       (5.157,.716,steel,30),(5.126,.638,vinyl),(4.963,.608,brass,30)],18)
        for a in circles(12):
            x=u+.877*cos(a);y=14.+.877*sin(a)
            b.beam((x,y,4.736),(x-.067*cos(a),y-.067*sin(a),5.137),.089,steel,30)
        for j in (-1,1):
            y=14.+1.652*j
            b.cover(u,y,4.861,1.718,.734,.343,.118,slate)
            b.skin(u,y,4.872,1.39,.47,gun,33)
    return np.vstack((f.mesh(),s.mesh(),b.mesh()))

def exposed():
    # Seat the severed raceways behind the splayed outer fairings. Nothing
    # depends on the shot direction. The same ribs travel with the fragments.
    s=Face('yzx',-1)
    f=Face('xzy',-1)
    t=Face()
    for a in (0,1,2):
        x=10.17+a*2.46
        f.cover(x,-.275,-9.981,2.336,5.931,.521,.254,gun)
        f.cover(x,.537,-9.901,1.911,3.994,.11,.157,slate)
        f.skin(x,.49,-9.873,1.702,3.73,gun,33)
        for j in (-1,1):
            f.beam((x+j*.891,-1.294,-9.753),(x-j*.891,2.316,-9.753),.092,steel,30)
        f.grille(x,-2.263,-9.841,1.832,1.014,5)
        t.lathe(x,11.49,[(-4.43,.551),(-3.45,.551,slate),(-3.223,.451,nickel,30),
                          (2.568,.451,gun,30),(2.69,.572,steel),(3.97,.572,slate)],10)
        for j in (-1,1):
            f.bar(x+j*1.123,-.3,-9.718,.123,5.67,.193,aluminium,30)
    for v in (-3.4,2.84):
        f.bar(12.64,v,-9.946,7.683,.282,.788,steel,30)
        f.bar(12.61,v,-9.532,7.61,.077,.073,nickel,30)
    for j in range(3):
        y=10.5+2.12*j
        s.cover(y,-.133,-10.014,2.036,5.32,.6,.184,gun)
        s.skin(y,-.181,-9.998,1.821,4.785,slate,33)
        for v in (-1.735,.211,1.646):
            s.bar(y,v,-9.842,1.844,.183,.356,steel,30)
            s.skin(y,v,-9.649,1.661,.088,aluminium,30)
    for j in range(3):
        d=-9.82+j*.182
        s.pipe([(10.05,-2.819,d),(11.326,-1.283,d+.141),
            (14.128,-1.025+j*.205,d+.141),(15.71,-.137+j*.152,d+.02)],.128,(slate,gun,brass)[j])
    return np.vstack((f.mesh(),s.mesh(),t.mesh()))

@lru_cache(None)
def combined():
    quad=np.vstack((door(),exposed(),bracket()))
    return np.vstack([reflected(quad,x,y) for x in (-1,1) for y in (-1,1)])


@lru_cache(None)
def secondary():
    """Rear pressure lock and external utility racks under the bottom carriage."""
    rear=Face('xzy')
    rear.cover(0,.011,16.27,3.215,5.74,.663,.32,slate)
    rear.cover(0,.011,16.358,2.834,5.37,.175,.27,aluminium)
    rear.cover(0,-.041,16.455,2.432,4.971,.138,.331,gun)
    rear.decal(0,-.041,16.463,2.226,4.49,'hatch',1.14)
    rear.cover(0,.813,16.514,1.665,1.159,.109,.151,slate)
    rear.cover(0,.807,16.577,1.533,.995,.084,.172,nickel)
    rear.skin(0,.807,16.591,1.318,.799,(.006,.015,.017),7)
    for i in (-1,1):
        rear.bar(i*1.385,-.47,16.467,.086,3.441,.281,steel,30)
        for z in (-1.96,.233,1.31):
            rear.bar(i*1.385,z,16.591,.315,.196,.16,gun,30)
            rear.skin(i*1.385,z,16.683,.152,.159,edge,31)
        rear.bar(i*2.082,2.717,16.164,1.103,.372,.522,gun,30)
        rear.skin(i*2.082,2.717,16.44,.946,.123,(2.71,2.89,2.92),3)
        rear.skin(i*.531,-1.861,16.5,.967,.124,ochre,32)
    # Overhead trough and light rails along the roof rim.
    t=Face()
    b=Face('xyz',-1)
    t.cover(10.476,12.327,5.867,2.051,3.381,1.214,.349,slate)
    t.grille(10.476,12.327,5.916,1.753,2.65,17,blade=aluminium)
    for x in (10.016,10.98):
        t.bar(x,12.327,5.965,.076,2.819,.083,edge,30)
    t.lathe(9.502,14.192,[(4.365,.736),(5.329,.736,gun),(5.441,.599,steel,30),
                            (5.831,.597,edge,30),(5.879,.417,slate),(5.889,.004,vinyl)],12)
    t.bar(9.507,14.19,5.927,.139,1.148,.121,steel,30)
    for x in (8.721,9.154):
        t.pipe([(x,1.651,5.277),(x,9.713,5.357),(x+.647,10.445,5.467),
                (x+1.114,10.646,5.441)],.122,gun if x<9 else steel)
    for y in (2.281,5.828,8.922):
        t.bar(8.937,y,5.367,.744,.102,.222,slate,30)
        t.skin(8.937,y,5.489,.624,.071,aluminium,30)
    for x in (5.655,8.365):
        b.cover(x,10.548,8.239,2.508,3.269,.973,.373,slate)
        b.cover(x,10.551,8.357,2.243,3.017,.247,.263,gun)
        b.grille(x,10.552,8.411,1.814,2.513,13,blade=grey)
        for k in (-1,1):
            b.bar(x+k*.747,10.561,8.486,.089,2.847,.098,aluminium,30)
            b.skin(x+k*.768,11.813,8.539,.126,.117,nickel,31)
    for j in range(2):
        a=4.965+j*.333
        b.pipe([(a,4.791,7.881),(a,7.024,8.126),(a+.511,7.68,8.501),
            (a+3.188,7.93,8.501),(a+4.218,9.126,8.501),(a+4.218,11.956,8.481)],
            .163,steel if j else gun)
    quad=np.vstack((t.mesh(),b.mesh()))
    return np.vstack((rear.mesh(),*[reflected(quad,x,y) for x in (-1,1) for y in (-1,1)]))

@lru_cache(None)
def sill():
    f=Face('xzy',-1)
    for j in range(7):
        x=.551+j*.905
        f.cover(x,-3.931,17.087,.852,.696,.433,.062,steel)
        f.bar(x,-3.869,17.118,.656,.409,.109,slate,30)
        f.skin(x,-3.861,17.178,.527,.271,gun,33)
        for k in (-1,1):
            f.skin(x+k*.341,-4.169,17.091,.084,.087,edge,31)
    t=f.mesh()
    mark=Face('xzy',-1)
    x,y,w,h=tiles['crest']
    uv=[((x+a*w)/4096.,(y+b*h)/4096.) for a,b in ((.31,.086),(.69,.086),(.69,.758),(.31,.758))]
    mark.quad([(1.132,3.98,16.623),(2.941,3.98,16.623),(2.941,3.416,16.623),(1.132,3.416,16.623)],(.93,)*3,4,uv=uv)
    return np.vstack((t,reflected(t,-1,1),mark.mesh()))

@lru_cache(None)
def cabin_ports():
    f=Face('xzy',-1)
    for x in (1.498,2.155,2.809,3.477,6.151):
        w=.631 if x>5 else .313
        f.cover(x,1.237,16.049,w+.183,.638,.084,.087,aluminium)
        f.cover(x,1.237,16.074,w+.093,.534,.034,.074,vinyl)
        f.cover(x,1.237,16.09,w,.461,.024,.069,slate)
        f.skin(x,1.237,16.095,w-.051,.378,(.007,.013,.018),7)
        f.skin(x,1.399,16.102,w-.073,.015,edge,30)
    for x in (.947,3.817,5.111,8.043):
        f.bar(x,1.224,16.022,.057,1.116,.062,grey,30)
        for z in (.819,1.243,1.658):
            f.skin(x,z,16.066,.076,.077,slate,31)
    f.bar(2.172,.804,16.051,3.2,.055,.049,grey,30)
    f.bar(6.596,.693,16.043,2.881,.088,.083,gun,30)
    f.lathe(5.324,1.272,[(15.992,.136),(16.143,.12,grey,30),(16.152,.084,edge,30),(16.16,.002,slate)],9)
    f.cover(8.683,3.482,16.053,.547,.329,.297,.045,grey)
    f.skin(8.682,3.482,16.06,.421,.201,black,33)
    for z in (3.869,4.169):
        f.skin(2.011,z,15.292,3.912,.042,gun)
    t=f.mesh()
    return np.vstack((t,reflected(t,-1,1)))

@lru_cache(None)
def guide_serials():
    """Service-number aprons on the outboard truck castings of the 09."""
    # Deep drawn backing plate with a dark recessed ceramic stencil area,
    # narrow alloy return and mechanically fastened corner straps.
    def plaque():
        t=Face("yzx")
        t.cover(0,.148,20.115,4.597,5.872,.291,.42,aluminium,slate,.093)
        t.cover(0,.198,20.167,4.301,5.493,.086,.356,gun,black,.042)
        t.cover(0,.216,20.209,3.953,5.131,.077,.262,(.071,.08,.077),black,.034)
        # Mat 34 projects filtered paint in the panel's own continuous UVs.
        # With the ribs and door moving together, the digits hold at any angle.
        t.skin(0,.471,20.216,3.822,4.021,(.126,.14,.131),34)
        for s in (-1,1):
            t.bar(s*2.005,.082,20.214,.138,4.376,.093,grey,30)
            t.bar(s*2.01,.079,20.27,.052,4.042,.034,silver,30)
            for v in (-1.94,-.995,.932,2.101):
                t.bar(s*1.982,v,20.276,.317,.198,.096,slate,30)
                t.skin(s*1.981,v,20.331,.153,.146,aluminium,31)
            t.bar(0,s*2.578+.178,20.18,3.063,.121,.209,aluminium,30)
        t.bar(0,-1.905,20.246,3.013,.477,.135,black,30)
        for k in range(4):
            t.bar(0,-1.736-.104*k,20.312,2.867,.049,.106,slate,30)
        for j in range(3):
            t.bar((j-1)*1.166,-1.879,20.379,.071,.491,.083,grey,30)
        for u in (-1.491,1.491):
            t.skin(u,1.868,20.229,.374,.125,brass,32)
        t.bar(0,2.633,20.221,1.252,.314,.271,slate,30)
        t.skin(0,2.657,20.361,.899,.077,grey,30)
        t.skin(.316,2.645,20.366,.112,.078,(1.07,.552,.143),3)
        return t.mesh()
    arr=plaque()
    ends=[]
    for sign in (-1,1):
        # Mirror the whole assembly across the centre but restore the text.
        a=reflected(arr,sign,sign)
        for side in (-1,1):
            b=a.copy()
            b[:,1]+=14.042*side
            ends.append(b)
    return np.vstack(ends)

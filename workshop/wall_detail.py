"""Local surface detail for the SEV-09 cabin bulkhead.

The vent cover, labels and brackets are independent geometry.  The panel face
uses the existing livery and the fine mesh below leaves the serial visible.
"""
import numpy as np
from carriage import Face
from kit import gun, grey, silver, ivory

ceramic=(.91,.886,.788)
nickel=(.42,.401,.363)
shale=(.153,.161,.15)
beige=(.537,.429,.298)
anodized=(.081,.087,.079)
black=(.015,.019,.019)

def stencil(f,x,z,d):
    # Narrow industrial type cut into the long service cover. Local lettering
    # keeps its edges clean regardless of texture resolution or camera angle.
    glyph={
        'U':('10001','10001','10001','10001','10001','10001','01110'),
        'E':('11111','10000','10000','11110','10000','10000','11111'),
        'G':('01110','10001','10000','10111','10001','10001','01110'),
        '0':('01110','10001','10001','10001','10001','10001','01110'),
        '9':('01110','10001','10001','01111','00001','00001','01110'),
        'A':('00100','01010','01010','10001','11111','10001','10001'),
        '-':('00000','00000','00000','11111','00000','00000','00000'),
    }
    for j,ch in enumerate('UEG-09A'):
        for line,row in enumerate(glyph[ch]):
            a=0
            while a<5:
                if row[a]=='0':
                    a+=1
                    continue
                b=a+1
                while b<5 and row[b]=='1':
                    b+=1
                f.skin(x+(3-line)*.016,z-j*.139-(a+b-1)*.0101,d,.0164,.0204*(b-a),black)
                a=b

def lattice(f):
    # The ceramic weave is analytically filtered in the shader. The larger
    # joints still cast their own shadows in the close-up.
    # Perforated divider plates and a pair of small rebate lines.
    for z in (2.958,-1.358):
        for a,b,col in ((-6.83,-4.21,gun),(-4.2,6.83,silver)):
            f.bar((a+b)/2,z,16.568,b-a,.176,.055,col)
            f.skin((a+b)/2,z+.065,16.599,b-a,.02,grey)
            f.skin((a+b)/2,z-.076,16.599,b-a,.018,nickel)
            for j in range(int((b-a)/.106)):
                x=a+.053+j*.106
                f.skin(x,z,16.603,.037,.051,gun if col==silver else black)
                f.skin(x-.008,z-.028,16.604,.047,.012,ivory if col==silver else grey)
    # Subtle vertical joints between the removable ceramic tiles.
    for x in (-5.46,-4.191,-2.935,2.72,4.195,5.422):
        for z,h in ((-2.37,1.779),(.791,4.09),(3.61,1.079)):
            if z>3 and -3.62<x<-1.89:continue
            f.bar(x,z,16.581,.027,h,.035,shale if x<-4.19 else nickel)

def mounting(f):
    # Sculpted recess with two trapezoidal brackets and a split dark gasket.
    f.cover(-4.615,1.415,16.668,1.022,4.768,.148,.098,shale)
    f.cover(-4.601,1.446,16.721,.778,4.534,.071,.089,gun)
    f.grille(-4.615,1.371,16.754,.64,3.891,42,base=black,blade=shale)
    for x in (-4.989,-4.236):
        f.bar(x,1.404,16.807,.044,4.158,.122,nickel)
    for z in (-.183,1.631,3.264):
        f.cover(-4.179,z,16.891,1.421,.717,.325,.094,nickel)
        f.cover(-4.211,z,16.952,1.191,.504,.105,.069,grey)
        f.bar(-3.637,z,16.984,.953,.355,.338,gun)
        f.bar(-3.502,z,17.091,.686,.268,.294,silver)
        for j in (-1,1):
            f.beam((-4.324,z+j*.19,16.967),(-3.493,z+j*.123,17.168),.071,ivory)
            f.lathe(-4.638,z+.168*j,[(16.948,.058),(16.979,.057,anodized),
                     (16.989,.042,grey),(16.989,.012,silver)],6)
        f.bar(-4.16,z,16.98,.394,.104,.094,black)
        f.skin(-4.142,z,17.031,.239,.038,beige)
    for j in range(27):
        f.bar(-4.581,-.631+j*.157,16.892,.303,.018,.034,grey)

def service_cover(f):
    x=-3.302
    f.cover(x,1.478,17.191,.534,4.314,.366,.102,grey,shale)
    f.cover(x,1.486,17.342,.457,4.183,.205,.106,ceramic,silver)
    # Offset slim, glazed inspection window and the raised seam beside it.
    f.cover(x+.016,2.372,17.363,.103,.349,.034,.044,gun)
    f.skin(x+.023,2.363,17.371,.041,.242,black)
    f.skin(x+.021,2.428,17.38,.018,.076,silver)
    for j in (-1,1):
        f.bar(x+j*.209,1.478,17.326,.023,3.684,.036,silver)
    stencil(f,x,2.06,17.349)
    f.cover(x,.728,17.365,.224,.619,.044,.033,ivory)
    f.skin(x,.721,17.372,.041,.394,shale)
    f.skin(x,.657,17.376,.019,.129,black)
    for z in (-.373,3.285):
        f.cover(x,z,17.396,.526,.338,.353,.067,ivory,silver)
        for j in (-1,1):
            f.bar(x,z+j*.123,17.402,.396,.022,.025,nickel)
    for z in (-.681,3.601):
        f.cover(x,z,17.271,.422,.355,.224,.133,ivory,grey)
        f.bar(x,z,17.242,.436,.047,.112,grey)

def hinge(f,s):
    # Broad ivory sliding blocks flank the door.  Small details sit proud
    # of the pre-existing hinge strips, leaving the stencilled name clear.
    for j in range(2):
        x=s*(7.556+1.264*j)
        f.cover(x,.604,17.714,1.11,6.109,.423,.133,beige if j else silver,shale)
        f.cover(x,.608,17.798,.94,5.947,.164,.077,ivory if j==0 else beige,nickel)
        for k in (-1,1):
            f.bar(x+k*.463,.612,17.771,.042,5.489,.081,nickel)
            for h in range(8):
                y=-2.051+h*.733
                f.skin(x+k*.384,y,17.805,.037,.041,grey)
        for z in (3.531,-2.297):
            f.cover(x,z,17.858,1.254,.537,.582,.116,shale)
            f.cover(x,z,17.949,.961,.375,.176,.066,nickel)
            f.lathe(x,z,[(17.902,.157),(17.986,.141,gun),(18.001,.117,nickel),
                         (18.001,.061,grey),(17.976,.058,black)],10)
    for z in (-2.197,2.869):
        f.bar(s*7.041,z,16.911,.331,1.033,.672,shale)
        f.bar(s*6.839,z,17.13,.151,.593,.368,silver)
        f.bar(s*6.775,z,17.333,.068,.489,.093,anodized)
    for j in range(5):
        x=s*(7.103+j*.547)
        f.bar(x,-3.122,17.222,.396,.327,.242,shale)
        f.skin(x,-3.017,17.346,.26,.042,silver)

def make():
    """Return fresh float32 vertices in P9 coordinates, six rows per quad."""
    f=Face('xzy',-1)
    lattice(f)
    plaques(f)
    g=Face('xzy',-1)
    mounting(g)
    service_cover(g)
    for sign in (-1,1):
        hinge(f,sign)
    trim=g.mesh()
    trim[:,0]-=.329
    trim[:,2]-=.248
    out=np.ascontiguousarray(np.vstack((f.mesh(),trim)),dtype=np.float32)
    out[out[:,9]==0.,9]=30.
    return out
def plaques(f):
    # Inset name panels use the original nine-car stencil coordinates. Offset
    # the small upper plate to keep all lettering visible past the side trim.
    def nameplate(x,X,z,Z,dx=0):
        corners=[(x,Z),(X,Z),(X,z),(x,z)]
        uv=[((8+(u+8.1)*2080/16.2)/4096.,(2820+(4.18-v)*960/7.48)/4096.) for u,v in corners]
        f.quad([(u+dx,v,16.604) for u,v in corners],(1.,1.,1.),6,uv=uv)
    nameplate(-2.696,2.573,-.246,1.869)
    nameplate(-5.36,2.213,3.311,4.151,1.162)
    for z in (-.245,1.878):
        f.skin(-.061,z,16.614,5.274,.015,nickel)
    for z in (.329,2.295):
        f.cover(-4.852,z,16.961,.679,1.118,.234,.042,silver)
        f.cover(-4.845,z,17.004,.539,.978,.101,.036,nickel)
        for i in range(9):
            f.skin(-4.845,z-.411+i*.1,17.011,.483,.013,grey)
        # Angled lips break the silhouette around each recessed plate.
        f.quad([(-5.035,z+.406,17.015),(-4.616,z+.406,17.015),
                (-4.616,z-.426,17.015),(-5.035,z-.426,17.232)],shale)
    for sign in (-1,1):
        x=6.704*sign
        f.lathe(x,2.391,[(16.597,.155),(16.711,.151,nickel),
                           (16.738,.138,silver),(16.738,.061,gun)],10)
        for j in range(4):
            z=-2.219+j*1.568
            f.bar(x,z,16.843,.109,.964,.412,grey)
            f.bar(x,z,17.064,.057,.946,.111,silver)
            f.bar(x,z+.444,17.076,.194,.113,.186,nickel)
            f.bar(x,z-.444,17.076,.198,.114,.188,nickel)
    # Narrow upright return at the outboard door edge.
    for sign in (-1,1):
        x=9.462*sign
        f.bar(x,.474,17.181,.551,6.879,.699,gun)
        f.bar(x,.491,17.537,.253,6.497,.213,silver)
        for j in range(3):
            z=-2.269+j*2.681
            f.bar(x,z,17.614,.429,.598,.29,shale)
            f.bar(x,z+.177,17.783,.467,.099,.167,nickel)
            f.bar(x,z-.177,17.783,.467,.099,.167,nickel)

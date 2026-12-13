"""Surfaces behind the cabin, equipment alcoves and pressure suits."""
from fittings import *

def suits(a,origin,factor=.84,trim=False):
    with a.frame(origin,scale=factor*(np.array([.847,1.,1.]) if trim else 1.),key='13   Stowed pressure suit'):
        shade=(144,149,145);nylon=(156,165,162)
        def pad(p,rad,R=I3,c=nylon):a.ball(p,rad,c,SILK,R,21,15)
        # Rail, restraint points and soft torso. This is a stowed suit,
        # with a closed reflective helmet, boot lugs, seals and fixed gloves.
        a.block([0.,7.,-14.17],[39.3,77.,13.64],TRIM,4.,PAINT,k=4)
        a.block([0.,7.,-13.3],[36.,62.,16.94],EDGE,3.11,STEEL,k=3)
        a.roll(a.code,[(-27.,11.,8.,-1.),(-25.,15.46,10.86,-1.),(-19.8,18.13,11.33,0.),
              (-9.,18.03,11.61,-.27),(3.39,18.462,11.406,-.673),(19.,21.684,13.76,-1.43),(25.,22.819,13.465,-.92),
              (31.12,19.07,11.482,-.581),(34.,14.252,10.57,-.381)],color(nylon),SILK,49,33,.693,.336)
        for y,r,d,c,mat in ((30.,14.7,3.879,WALL,STEEL),(32.,14.78,1.83,EDGE,SHINY),(34.,14.34,2.34,DARK,GASKET),(35.1,14.07,1.31,SILVER,STEEL)):
            a.stud([0.,y,.0],r,d,c,mat,(0.,1.,0.))
        pad((.0,45.,-.267),(15.467,15.549,14.224),c=BONE)
        a.ball([0.,45.732,7.11],[14.761,12.81,9.056],HOSE,SHINY)
        a.ball([0.,45.628,7.495],[14.49,12.33,9.11],DARK,VISOR)
        for r,y in [(1.01,1.916),(.583,-5.1)]:
            t=np.linspace(-1.4,1.4,26)
            x=14.26*np.sin(t)
            a.hose(vector(x,45.+y+7.12*np.cos(t),8.+6.58*np.cos(t)),r,BODY,STEEL,0)
        a.block([0.,16.88,11.59],[24.859,19.836,5.221],BONE,1.62,PAINT)
        a.tag('central',[0.,16.8,14.23],21.995,16.361,1.17)
        a.block([0.,4.134,11.81],[27.25,7.728,5.711],nylon,.829,PAINT)
        for t in range(6):
            a.stud([4.42*(t-2.5),4.231,14.74],1.152,.467,TRIM)
            a.stud([4.42*(t-2.5),4.231,15.036],.666,.306,HOSE,GASKET)
        a.block([0.,-7.,9.67],[35.884,6.334,5.371],shade,1.152,CLOTH)
        a.block([0.,-7.,12.452],[7.711,7.56,2.156],EDGE,1.046,STEEL)
        for side in (-1.,1.):
            a.stud([side*14.342,45.467,1.762],4.896,3.311,TRIM,STEEL,(side,.0,.0))
            a.stud([side*16.977,45.467,1.762],2.881,2.13,EDGE,PAINT,(side,.0,.0))
            a.ball([side*12.268,31.,-.881],[5.211,5.262,10.926],SILVER,STEEL)
            p=[[side*13.,32.,-8.66],[side*12.4,32.24,4.741],[side*12.6,23.66,11.91],[side*13.1,12.28,13.59],[side*13.,-7.,12.79]]
            a.strap(p,1.836,.389,TRIM)
            a.block([side*12.89,16.8,13.97],[5.054,4.774,1.219],SILVER,1.08,STEEL)
            a.label([side*12.89,16.8,14.591],3.986,1.791)
            # Pressurized soft arms with separate ribbed joints.
            rot=mat3(x=5.69,z=side*13.)
            with a.frame([side*25.26,13.07,.0],rot):
                pad((0.,4.931,.0),(8.394,16.,8.487))
                pad((0.,-12.27,-.179),(6.928,11.714,7.471))
                if trim:
                    # Contrast tape on the arm and the outer rim of the
                    # cuff can be seen from across the row.
                    a.stud([.0,-2.968,.0],8.417,1.7,(112,27,22),SILK,(.0,1.,.0),29)
                    for j in (-1.,1.):
                        a.stud([.0,-2.968+j*1.111,.0],8.458,.116,BONE,CLOTH,(.0,1.,.0),29)
                for y,r,c,h in ((5.81,8.056,nylon if trim else (151,33,26),2.533),(-5.871,7.045,TRIM,3.182),(-14.494,6.994,shade,2.86),(-20.184,6.31,TRIM,2.39),(-21.498,5.96,DEAD,1.657)):
                    a.stud([0.,y,.0],r,h,c,GASKET if c==DEAD else SILK,(.0,1.,.0))
                for y in np.arange(-8.662,-4.4 if trim else -1.4,1.394):
                    a.stud([0.,y,.0],7.132,.726,EDGE,CLOTH,(0.,1.,0.),17)
                a.block([0.,-15.79,6.734],[6.278,9.964,1.944],BONE,.848,STEEL)
                a.block([0.,-15.79,7.683],[5.07,7.694,1.156],DEAD,.548,SHINY)
                pad((0.,-27.24,1.311),(4.964,6.514,3.569),mat3(-9.),EDGE)
                for j in range(4):
                    pad(((j-1.5)*2.142,-31.805+.264*abs(j-1.29),2.582),(1.201,5.307-abs(j-1.25),1.649),mat3(-13.),TRIM)
                pad((-side*4.815,-27.,2.569),(1.812,4.419,1.76),mat3(-17.,.0,side*-31.51),TRIM)
            # Bent knee seals, thigh pockets and maintenance tabs.
            leg=side*10.167
            pad((leg,-29.,-.2),(10.,21.77,10.175))
            pad((leg,-57.23,.36),(8.603,21.05,8.721))
            for y,r,c,length in [(-14.314,10.36,shade,4.),(-19.38 if trim else -26.2,10.451,(149,39,30),2.21),(-42.,9.47,TRIM,6.),(-70.,8.86,EDGE,4.),(-74.,8.717,TRIM,3.772)]:
                a.stud([leg,y,.16],r,length,c,SILK,(.0,1.,0.))
            for y in np.arange(-48.,-36.,2.):a.stud([leg,y,.0],9.367,.918,shade,CLOTH,(.0,1.,0.))
            a.block([leg,-18.218,8.862],[11.432,13.016,3.681],BONE,1.436,SILK)
            a.tag('cover',[leg,-18.218,10.751],10.719,11.631,1.63)
            a.block([leg,-78.,2.881],[14.986,12.,24.373],EDGE,4.818,SILK,k=5)
            a.block([leg,-82.636,3.6],[15.849,4.,25.118],DARK,1.87,GASKET)
            a.stud([leg,-6.86,13.631],1.884,1.511,TRIM)
            a.stud([leg,-6.86,14.14],1.125,1.533,DARK)
def bay(a,x,y,z,w=62.,h=155.,scale=.819,trim=False):
    with a.frame([x,y,z],key='12   Suit recess'):
        a.block([0.,0.,-2.08],[w,h,4.2],DEAD,2.044,GASKET)
        for s in (-1.,1.):
            a.block([s*w*.5,-.278,10.377],[2.78,h+1.33,27.46],TRIM,1.36,STEEL)
            a.block([s*w*.5,-.28,24.117],[.93,h,.736],EDGE,.31,STEEL)
            a.block([.0,s*h*.5,11.477],[w+1.,3.2,27.446],BODY,.71,STEEL)
            for j in range(-2,3):
                a.block([s*w*.5,j*h/5.,22.947],[3.764,12.684,5.19],EDGE,.46,STEEL)
                a.screw([s*w*.5,j*h/5.,25.761],.37)
            xx=s*(w*.5-3.27)
            for j in range(3):
                a.block([xx,-50.+j*43.66,3.233],[3.741,39.59,5.366],TILE,.613)
                for k in range(3):a.stud([xx,-59.+j*43.66+k*6.566,6.113],.718,.788,EDGE)
            line=[[xx,54.,5.],[xx,63.,8.],[xx*.71,67.,8.],[xx*.54,60.,9.],[xx*.411,43.,15.]]
            a.hose(line,1.774,BLACK)
            a.hose(np.array(line)+[s*2.,1.1,4.348],.721,TRIM,STEEL)
        a.block([.0,h*.5-1.471,17.889],[w*.617,.711,7.94],ICE,.311,LIGHT)
        if trim and x>0:
            # On the end locker the rails point toward the aisle. Move
            # both feet with the hips and turn the wrist display outwards.
            with a.frame([.0,.0,2.172],mat3(y=-24.6)):
                suits(a,(-1.2,h*(-.5)+84.87*scale,17.421),scale,trim=True)
        else:
            suits(a,(.0,h*(-.5)+84.87*scale,17.421),scale,trim=trim)
def computer(a,x,y,z,factor=1.):
    with a.frame([x,y,z],key='08   Screen recess',scale=factor):
        a.block([0.,0.,.0],[54.,103.,1.878],WALL,.852)
        a.block([.0,8.,1.5],[47.,74.,2.518],DEAD,1.184,GASKET)
        a.tv(-2.956,26.41,6.265,25.029,12.829,'four',13.,1.115)
        a.tv(.0,6.212,5.216,35.628,19.815,'main',7.,.941)
        a.recess((.0,-12.078,3.72),39.28,8.41,1.19)
        for j in range(4):
            c=17.-9.16*j
            a.block([c,-12.139,5.2],[8.161,4.387,2.178],BODY,.577,STEEL)
            a.tag('indicator',[c,-12.139,6.334],7.391,3.41,.852)
        for j in range(2):
            for k in range(5):
                a.lamp([8.+j*1.162,-11.11-k*1.087,6.43],RUBY if k!=3 else ICE,.249)
        for s in (-1.,1.):
            a.block([s*22.5,.0,5.01],[3.091,65.27,10.368],TRIM,1.047)
            a.block([s*22.5,12.34,10.217],[2.147,42.381,1.112],DARK,.453)
            for y0 in np.arange(-22.,34.1,8.8):a.screw([s*22.5,y0,10.767],.337)
            a.block([s*11.,-28.1,3.171],[20.872,18.31,5.51],TRIM,.892)
            a.vent((s*11.,-28.,5.564),17.298,13.775,7)
        a.block([.0,-19.083,9.183],[42.,1.98,14.886],DARK,.762,STEEL,mat3(8.))
        a.tag('cap',[.0,-17.824,9.531],38.772,9.372,1.04,R=mat3(-82.))
        for k in (-1.,1.):
            a.block([19.923*k,-17.873,8.821],[1.44,3.109,13.868],WALL,.516,STEEL,mat3(8.))
def pipes(a,x,y,z,h,w=10.,controls=True):
    with a.frame((x,y,z),key='10   Service ducts'):
        a.block((0.,0.,0.),(w,h+1.393,6.279),DEAD,.726)
        for i in (-1.,0.,1.):
            x=i*w*.286
            a.stud([x,.0,3.411],w*.126,h,TRIM if i==0 else EDGE,STEEL,(.0,1.,.0),17)
            for j in np.arange(-.378,.379,.306):
                a.stud([x,h*j,3.411],w*.141,1.91,WALL,STEEL,(.0,1.,.0),13)
                a.stud([x,h*j-.819,3.411],w*.16,.448,DARK,STEEL,(.0,1.,.0),13)
        for j in (-1.,1.):
            a.block([.0,j*h*.39,3.081],[w+2.,10.826,9.961],BODY,1.008,STEEL)
            a.block([.0,j*h*.39,8.091],[w-.417,7.267,1.277],WALL,.376)
            for i in range(3):a.stud([(i-1)*2.48,j*h*.39,8.883],.817,.659,DARK)
        if controls:
            a.block([0.,0.,3.366],[w+1.,32.,13.829],WALL,1.36)
            a.tag('outlet',[0.,.0,10.354],w,21.,1.186)
            a.switch(.0,11.,10.528,.883)
            a.stud([.0,-8.14,11.22],3.157,2.312,DEAD)
            a.stud([.0,-8.14,12.477],2.889,1.411,BLACK,SHINY)
def shell(a,x,y,z,width,height,panels=9):
    with a.frame([x,y,z],key='01   Composite shell'):
        a.block((.0,.0,-2.73),(width,height,4.114),DEAD,.52,GASKET)
        w=width/panels
        for i in range(panels):
            x=-.5*width+(i+.5)*w
            a.block((x,0.,.0),(w-.416,height-1.276,1.667),TILE if i%2 else WALL,.438)
            for s in (-1.,1.):
                a.block([x,s*height*.36,1.088],[w-1.244,height*.26,2.411],TRIM,.568,STEEL)
                for n in (-1.,1.):
                    a.screw((x+n*(w*.5-2.),s*height*.45,2.356),.329)
            a.hose([[x-w*.5,-height*.5,1.179],[x-w*.5,height*.5,1.179]],.297,EDGE,STEEL,0)
        for side in (-1.,1.):
            a.block((0.,side*height*.47,2.881),(width,6.421,11.768),WALL,1.531)
            a.block((0.,side*height*.47,8.729),(width,3.852,2.718),BODY,1.014,STEEL)
            a.block((0.,side*height*.465,10.319),(width,.826,.723),DARK,.315,GASKET)

"""Transfer deck, blast pit, access ramps and service road, in car metres.
Constructed from measured abscissae in the moving wide shot. Fine railwork
and concealed surfaces complete the spatial silhouette from the other side.
"""
import math,sys
from yard import Builder,rot,pi,cos,sin,np,unit,gain,shift,PATH
from quay_labels import label,plaque,make as signs

Z=-2.056
GUTTER='606566'
LINE='E5E4DE'
YELLOW='D5AA60'
def slab(a,x0,x1,y0,y1,z=Z,c='8C908B',kind=24,h=.417):
    a.box(((x1+x0)/2,(y1+y0)/2,z-h*.5),(x1-x0,y1-y0,h),c,kind)
def stripe(a,p,q,w,c=LINE,raiseby=.0):
    # Marking on actual asphalt. Keep the upper face off the slab.
    a.girder((*p,Z+.006+raiseby),(*q,Z+.006+raiseby),w,c,.003,29)
def arrow(a,x,y,size=1.,up=-1):
    a.frame((x,y,Z+.01),0 if up>0 else 180)
    a.box((0.,-.352*size,0.),(.179*size,1.21*size,.004),LINE,29)
    a.polygon([(-.36*size,.16*size,.003),(.36*size,.16*size,.003),(0.,1.1*size,.003)],LINE,29)
    a.frame()
def wall(a,p,q,h=.291,w=.143,fence=.0,c='DADAD0',m=1.63,z=Z,low=False,shine=True):
    p=np.array((*p,z));q=np.array((*q,z))
    dx=q-p
    length=np.linalg.norm(dx)
    direction=unit(dx)
    normal=np.cross(direction,[.0,.0,1.])
    a.girder(p+[0,0,h*.27],q+[0,0,h*.27],w*1.34,c,h*.54)
    a.girder(p+[0,0,h*.73],q+[0,0,h*.73],w,c,h*.54)
    count=max(1,int(length/m+.5))
    brace=[0,0,h]
    for j,P in enumerate(np.linspace(p,q,count+1)):
        # Expansion joint, bolt plate and raised reflector.
        if j>0 and j<count:
            a.girder(P,P+[0,0,h+.003],.013,'6C706E',w*1.036,up=normal)
        if shine and j%2==0:
            a.girder(P+.56*w*normal+[0,0,h*.714],P-.56*w*normal+[0,0,h*.714],.048,'yellow',.071)
    if fence<=.0:return
    for j,P in enumerate(np.linspace(p,q,count+1)):
        a.box(P+[0.,0.,h+.034],(.102,.098,.066),'metal',21)
        a.box(P+[0.,0.,h+fence*.5],(.043,.048,fence+.03),'brushed',21)
        a.box(P+[0.,0.,h+fence],(.056,.064,.03),'fog')
        if j%3==0:a.box(P+[0,0,h+fence*.166],(.053,.055,.12),'ochre')
    for j in (.033,.951,1.):
        L=np.array([0.,0.,h+fence*j])
        a.girder(p+L,q+L,.027,'brushed',.031,21)
    if low:return
    U=np.array([0.,0.,h+.035])
    V=np.array([0.,0.,h+fence-.016])
    u=length*24.
    v=fence*23.
    a.polygon([p+U,q+U,q+V,p+V],'6C7978',25,[(0.,0.),(u,0.),(u,v),(0.,v)])
def steps(a,p,q,span=.625,n=11,cover=False):
    p=np.array(p);q=np.array(q);axis=unit((q-p)*[1,1,0])
    side=np.cross(axis,[0.,0.,1.])
    w=np.linalg.norm(q-p)
    space=np.linalg.norm((q-p)[:2])/n
    dz=(q[2]-p[2])/n
    for j in range(n):
        v=p+(q-p)*(j+.5)/n
        a.girder(v-side*span*.5,v+side*span*.5,space*1.037,'shell' if j not in (0,n-1) else 'cream',.042)
        if cover:a.girder(v+axis*space*.44-side*span*.5,v+axis*space*.44+side*span*.5,.031,'brushed',dz)
        a.girder(v-axis*space*.464-side*span*.496+[0.,0.,.019],v-axis*space*.464+side*span*.496+[0.,0.,.019],.029,'chalk',.023)
    for s in (-1,1):
        A=p+side*span*.511*s;B=q+side*span*.511*s
        a.girder(A,B,.052,'fog',.128,up=side)
        a.guard(A,B,h=.338,r=.012,c='brushed',bar='cream',step=.527,m=2)
def steel_post(a,p,z0,z1,r=.129,c='brushed'):
    x,y=p
    a.box((x,y,(z0+z1)/2),(r*1.261,r*.772,z1-z0),c)
    a.box((x,y,z0+.223*r),(r*1.731,r*1.733,r*.446),'beam')
    for k in (-1,1):
        a.box((x,y+r*k*.493,(z0+z1)/2),(r*1.364,r*.133,z1-z0),'metal')
def lamp(a,x,y,height=1.913,r=.021,faces=2,z=Z):
    top=z+height
    a.pipe((x,y,z),(x,y,top),r,'brushed',21,7)
    a.pipe((x,y,z),(x,y,z+.27),r*1.507,'beam',21,8)
    a.box((x,y,z+.042),(r*5.,r*5.,.087),'fog')
    a.box((x,y,top-.02),(.342,.087,.054),'fog')
    if faces:
        for s in (-1,1):
            a.box((x+s*.128,y,top+.011),(.155,.079,.083),'metal',21)
            a.box((x+s*.128,y-.041,top+.018),(.132,.027,.043),'light',23)
            a.box((x+s*.128,y,top-.03),(.121,.061,.022),'shell',23)

def fixed(a):
    # Deck is assembled around the open lift well; a full-width slab
    # through the parked cabin would clip the heat shield at ground level.
    slab(a,-114.,114.,-139.,-16.08)
    slab(a,-131.,131.,16.08,119.)
    for s in (-1,1):
        lo,hi=sorted([s*21.64,s*114.])
        for a0,a1 in [(-16.08,-8.042),(8.042,16.08)]:slab(a,lo,hi,a0,a1)
        lo,hi=sorted([s*30.94,s*114.])
        slab(a,lo,hi,-8.042,8.042)
        lo,hi=sorted([s*21.64,s*31.])
        slab(a,lo,hi,-8.24,8.24,-16.59,'121919',38,1.)
        # Inner shell of the blast trench. It also closes the underside.
        a.box((s*30.997,0.,-9.57),(.51,16.89,14.361),'beam',35)
        for sd in (-1,1):
            a.box((s*21.879,sd*12.064,-9.57),(.51,8.071,14.361),'beam',35)
            a.box((s*26.388,sd*8.288,-9.57),(9.394,.511,14.361),'beam',35)
            a.box((s*21.934,sd*12.064,Z+.017),(.492,8.,.071),'brace',21)
        a.box((0.,s*16.339,-9.431),(43.439,.51,14.22),'metal',35)
        a.box((0.,s*16.311,Z+.01),(43.387,.452,.056),'beam',21)
        for x in np.linspace(-20.,20.,21):
            a.box((x,s*16.397,Z+.048),(.592,.441,.051),'ochre' if int(x)%4 else 'black')
            a.box((x,s*15.942,-6.758),(.21,.28,8.46),'metal')
        for z in (-3.147,-5.213,-8.3,-13.221):
            for sd in (-1,1):a.box((s*21.545,sd*12.064,z),(.261,8.,.271),'brushed',21)
            a.box((0.,s*15.985,z),(42.981,.186,.198),'beam',21)
    slab(a,-22.,22.,-16.1,16.1,-16.59,'121919',38,1.)
    for x in np.arange(-20.1,20.3,2.01):
        a.box((x,0.,-13.389),(.46,32.22,.792),'beam')
    for s in (-1,1):
        for j in (-1,1):wall(a,(s*22.09,j*8.344),(s*22.09,j*15.1),.21,.227,.56)
        wall(a,(s*22.11,16.742),(s*22.11,49.03),.23,.156,.64)
        for k in range(6):
            y=18.54+k*5.445
            lamp(a,s*22.27,y,height=2.4)
    wall(a,(-19.2,16.83),(19.2,16.83),.221,.176,.614)
    for x in (-17.61,-12.24,12.24,17.61):
        for y in (16.957,-17.172):
            lamp(a,x,y,1.938)
    # Painted radial markings visible from high above the port.
    for r in (94.,101.3):
        for j in range(168):
            t=j*2.*pi/168
            u=(j+1)*2.*pi/168
            stripe(a,(r*cos(t),r*sin(t)),(r*cos(u),r*sin(u)),.154,'ECEADF' if r>100. else 'CEAE68')
    return a

def signal(a,x,y,w=1.027,h=1.3,c='C3',turn=0,base=Z+.169):
    a.frame((x,y,base+h*.5),turn)
    a.box((0.,0.,0.),(w+.039,.064,h+.051),'brace',21)
    label(a,c,(0.,-.035,0.),w,h)
    plaque(a,c,(0.,.035,0.),(-w,0.,0.),(0.,0.,h))
    a.frame()
def roadbridge(a):
    # Vanishing-point survey recovered -39.1 for both sign supports.
    x0,x1=-3.106,7.91
    y=-39.18;z=.768
    mid=(x1+x0)*.5;w=x1-x0
    for x in (x0,x1):
        steel_post(a,(x,y),Z,z+.141,.205,'beam')
        a.box((x,y,Z+.116),(.397,.443,.232),'575D5A')
        a.box((x,y,Z+.372),(.272,.247,.106),'C0A15B')
        for s in (-1,1):
            a.box((x+s*.123,y,z-.126),(.093,.361,.717),'dark')
            for dz in (-.16,.06,.21):
                a.box((x+s*.122,y-.203,z+dz),(.046,.021,.054),'metal')
    for height in (z-.28,z+.214):
        a.box((mid,y,height),(w,.429,.083),'beam',21)
        a.box((mid,y-.204,height+.027),(w,.06,.086),'214454')
    a.box((mid,y,z-.023),(w,.168,.433),'334852')
    for j in range(28):
        x=x0+.15+j*(w-.297)/27
        a.box((x,y-.094,z-.028),(.062,.036,.405),'4A5A5B')
        a.box((x,y+.124,z-.028),(.043,.044,.406),'brushed')
        if j%7==0:
            a.box((x,y-.218,z+.184),(.191,.103,.072),'metal')
            a.box((x,y-.234,z+.157),(.106,.045,.026),'light',23)
    for s in (-1,1):
        x=x0+.31 if s<0 else x1-.31
        a.truss((x,y-.163,z-.201),(x+.91*(-s),y-.163,z-.204),(0.,0.,.34),4,.036,'fog','metal')
        signal(a,x-s*.498,y-.21,.376,.39,'arrow',base=z-.224)
        signal(a,x-s*1.317,y-.16,1.115,.39,'panel',base=z-.227)
        a.girder((x,y,Z+1.66),(x-s*.846,y,z-.286),.098,'beam')
def hut(a,x,y,w=.906,dx=.914,z=Z,tall=1.047,dark=False):
    wall='4E5659' if dark else 'CED0C6'
    a.box((x,y,z+tall*.5),(w,dx,tall),wall,27)
    a.box((x,y,z+tall+.017),(w+.138,dx+.113,.082),'cream')
    a.box((x,y,z+.061),(w+.12,dx+.064,.126),'metal')
    for s in (-1,1):
        a.box((x+w*s*.497,y,z+tall*.63),(.048,dx*.686,tall*.321),'glass',22)
        a.box((x,y+dx*.499*s,z+tall*.622),(w*.831,.042,tall*.363),'glass',22)
        for r in (-1,1):
            a.box((x+s*w*.482,y+r*dx*.478,z+tall*.5),(.077,.081,tall),'brace',21)
    a.box((x-w*.155,y-dx*.50,z+tall*.489),(w*.446,.041,tall*.907),'navy')
    a.box((x-w*.155,y-dx*.527,z+tall*.643),(w*.312,.035,tall*.409),'0E1F26',22)
    a.box((x-w*.17,y-dx*.528,z+tall+.101),(w*.321,.148,.1),'brushed',21)
    a.box((x+w*.177,y-.31*dx,z+tall*.57),(.21,.121,.073),'black')
def walkway(a,side,depart=False):
    # The two aircraft-style bridges are used by a different lane
    # configuration for the evacuation and the cleared launch.
    x=(6.062*side if depart else (-5.79 if side<0 else 9.49))
    y=-20.643
    top=.731 if not depart else .504
    sill=top-1.119
    p=np.array([x,y+.344,sill])
    q=np.array([6.117*side,-13.734,.246])
    axis=unit((q-p)*[1.,1.,0.])
    rel=np.cross(axis,[0.,0.,1.])
    length=np.linalg.norm(q-p)
    a.girder(p,q,1.021,'brushed',.143)
    a.girder(p+[0.,0.,.842],q+[0.,0.,.842],1.129,'shell',.129)
    a.girder(p+[0.,0.,.912],q+[0.,0.,.912],.821,'fog',.024)
    for s in (-1,1):
        A=p+rel*.501*s;B=q+rel*.501*s
        a.girder(A+[0.,0.,.415],B+[0.,0.,.415],.061,'293739',.806)
        A+=rel*.059*s;B+=rel*.059*s
        a.truss(A,B,(0.,0.,.873),8,.054,'brushed','fog',flip=int(s<0))
        a.girder(A+[0.,0.,.788],B+[0.,0.,.788],.043,'cream')
        a.girder(A-[0.,0.,.052],B-[0.,0.,.052],.041,'ochre')
    for j,t in enumerate(np.linspace(.0,1.,13)):
        c=p+t*(q-p)
        a.girder(c+rel*.52+[0.,0.,.929],c-rel*.52+[0.,0.,.929],.025,'fog' if j%4 else 'shell')
    for j in range(5):
        v=q-axis*(j*.053)
        a.girder(v-rel*.616+[0.,0.,.456],v+rel*.616+[0.,0.,.456],.039,'rubber' if j%2 else 'fog',1.104)
    # Bridge carriage, landing, switch cabinet and independent flight of stairs.
    a.box((x,y,sill-.103),(1.756,1.693,.252),'brushed',21)
    a.box((x,y,top-.049),(1.883,1.481,.104),'cream')
    a.box((x,y+.12,top+.06),(.57,.487,.128),'fog')
    a.box((x+.18,y-.184,top+.085),(.134,.283,.175),'shell')
    a.box((x,y+.15,sill+.523),(1.51,.633,1.146),'shell',26)
    a.box((x,y-.186,sill+.569),(1.378,.037,.828),'24333A',22)
    a.box((x+.34*side,y-.228,sill+.486),(.435,.092,.937),'black')
    a.box((x-.23*side,y-.281,sill+.228),(.492,.062,.483),'D1D5C8',26)
    for s in (-1,1):
        a.box((x+s*.781,y-.016,sill+.573),(.089,1.42,1.142),'cream')
        a.box((x+s*.827,y,sill+.558),(.032,1.016,.6),'navy',22)
        a.box((x+s*.824,y,sill+.798),(.049,.069,1.534),'fog')
        for ln in (-1,1):
            steel_post(a,(x+s*.681,y+ln*.668),Z,sill-.175,.092)
            a.pipe((x+s*.73,y+ln*.733,Z+.163),(x+s*.73,y+ln*.733,Z+.218),.084,'rust',20,8)
    a.box((x-side*.521,y,top+.388),(.044,.052,.769),'brushed')
    a.box((x-side*.521,y,top+.824),(.071,.064,.127),'cream')
    a.box((x-side*.521,y,top+.899),(.059,.067,.056),'red',34)
    a.box((x,y-.723,sill-.031),(1.646,.254,.09),'shell')
    steps(a,(x+.028,y-3.128,Z+.02),(x+.028,y-.801,sill),span=.69,n=13)
    steps(a,(x+1.983*side,y-1.923,Z+.017),(x+side*.868,y+.092,sill-.103),span=.542,n=11)
    a.guard((x-.763*side,y-.818,sill),(x-.359*side,y-.818,sill),.391)
    a.guard((x+.42*side,y-.818,sill),(x+.773*side,y-.818,sill),.389)
    a.girder((x-side*.821,y-.82,sill+.333),(x-side*.821,y+.64,sill+.333),.038,'shell')
    a.box((x,y-.951,Z+.303),(.273,.399,.617),'metal')
    a.box((x,y,Z+.186),(.668,.818,.37),'beam')
    for j in (-1,1):
        a.pipe((x+j*.41,y-.612,Z+.153),(x+j*.516,y-.612,Z+.153),.178,'rubber',28,12)
    lamp(a,x+1.197*side,y+.069,2.972)
    return x,y

def connector(a,side,busy):
    # The pair of bright hydraulic shoes seen between the gangway
    # and the outer corner castings. Pins, telescoping rams, cable eyes
    # and both cheeks of each yoke have their own physical depth.
    center=12.819 if side<0 else 13.036
    a.frame((side*center,-16.521,Z))
    color='7C8884' if side<0 else 'D2D2BE'
    a.box((.0,.0,.273),(2.126,1.287,.571),'beam',21)
    a.box((.0,-.061,.637),(1.852,1.137,.228),'metal',21)
    a.box((.0,-.151,.841),(1.189,.841,.377),'dark',35)
    for j in (-1,1):
        for m in (-1,1):
            a.pipe((j*.927,m*.509,.543),(j*.927,m*.509,.656),.071,'brushed',21,8)
        a.box((j*.714,.08,.831),(.31,.833,.652),color)
        a.box((j*.769,-.349,.848),(.068,.098,.508),'metal',21)
    base=np.array([.0,-.023,1.237])
    elbow=np.array([.0,.492,3.482 if busy else 1.947])
    head=np.array([.0,1.614 if busy else 1.803,4.077 if busy else 2.708])
    for j,C in enumerate([base,elbow,head]):
        span=(.917,.728,.638)[j]
        a.pipe(C-[span,.0,.0],C+[span,.0,.0],.337 if j<2 else .302,'beam',21,16)
        a.pipe(C-[span+.063,.0,.0],C+[span+.063,.0,.0],.243,'brushed',21,12)
        a.pipe(C-[span+.08,.0,.0],C+[span+.08,.0,.0],.171,'roof',21,11)
        for sideX in (-1,1):
            x=sideX*(span-.093)
            a.box(C+[x,.0,.0],(.183,.581,.581),color,21)
            a.pipe(C+[x,-.298,.0],C+[x,-.347,.0],.098,'shell',21,8)
    for s in (-1,1):
        l=base+[.549*s,.264,.0];h=elbow+[.529*s,.31,.0]
        a.girder(l,h,.224,'beam',.321)
        a.girder(h,head+[.529*s,.0,.079],.223,color,.286)
        for f in (-1,1):
            p=base+[s*(.374+.143*f),-.269,-.343]
            q=elbow+[s*(.374+.143*f),-.224,.026]
            a.pipe(p,q,.071,'D8DEDA',21,12)
            a.pipe(p,p*.49+q*.51,.143,'metal',21,10)
            a.pipe(.54*p+.46*q,.454*p+.546*q,.158,'brushed',21,10)
            a.pipe(p*.918+q*.082,p*.961+q*.039,.167,'beam',21,11)
            a.pipe(q*.914+p*.086,q,.123,'metal',21,8)
        a.line([base+[s*.887,.0,.0],base+[s*.934,.461,.33],
            (l+h)*.5+[s*.163,.363,.0],h+[s*.29,.11,.0],head+[s*.474,.01,.413]],.044,'rubber')
        a.box(elbow+[s*.478,.107,.246],(.266,.72,.662),color)
    a.box(elbow+[.0,.141,.481],(1.347,.789,.721),color,27)
    a.box(elbow+[.0,-.289,.422],(.951,.156,.441),'dark',35)
    a.box(elbow+[.0,-.386,.513],(.712,.124,.259),'metal',36)
    a.box(elbow+[.0,.193,.85],(1.431,.91,.124),'brushed',21)
    a.box(head+[.0,.0,.047],(1.331,.685,.826),color,21)
    for s in (-1,1):
        a.box(elbow+[s*.471,-.177,1.07],(.237,.527,.408),color)
        a.girder(elbow+[.446*s,-.204,1.237],head+[s*.414,.491,.272],.157,'brace',.173)
        a.pipe(elbow+[s*.445,-.341,1.072],elbow+[s*.445,-.477,1.072],.096,'light',23,9)
        a.line([elbow+[s*.483,.091,1.18],elbow+[s*.316,.166,1.356],
                elbow+[.0,.122,1.344]],.036,'brushed',21)
        a.girder(base+[.487*s,-.546,.312],base+[-.487*s,-.546,.609],.043,'metal')
    a.box(elbow+[.0,.091,1.114],(.593,.486,.317),'beam',35)
    a.box(elbow+[.0,.136,1.352],(.603,.407,.081),'fog',21)
    for x in np.arange(-.5,.54,.19):a.pipe((x,-.586,.71),(x,-.753,.728),.049,'shell',21,7)
    a.frame()
def lanes(a,busy):
    if busy:
        from terminal import watch
        watch(a,-1)
    if not busy:
        # Low shed with open switchback ramp and radio masts on
        # the launch side, where public access has been removed.
        x=-18.721;y=-26.143
        a.box((x,y,Z+.647),(1.35,1.47,1.317),'8C999B',27)
        a.box((x,y,Z+1.432),(1.57,1.672,.21),'brushed',21)
        a.box((x,y,Z+1.591),(1.846,1.82,.084),'cream')
        steps(a,(x+1.24,y-1.39,Z+.011),(x+1.24,y+.51,Z+1.264),.548,12)
        a.box((x+.862,y+.766,Z+1.211),(1.363,.64,.134),'metal')
        a.guard((x+.182,y+1.079,Z+1.291),(x+1.474,y+1.079,Z+1.291),h=.383,r=.019)
        for j in (-1,1):
            steel_post(a,(x-.531*j,y-.762),Z,Z+1.621,.074)
            a.box((x,y+.773*j,Z+1.127),(.984,.076,.466),'glass',22)
            a.box((x+.46*j,y-.782,Z+.607),(.166,.014,.977),'brace')
            a.box((-.0+8.176*j,-16.917,Z+.794),(1.428,.917,1.653),'889797',27)
            a.box((8.176*j,-16.917,Z+1.625),(1.559,1.121,.119),'fog')
            a.box((8.183*j,-17.386,Z+.899),(1.06,.058,1.135),'brace',35)
            a.box((8.183*j,-17.469,Z+.497),(.472,.203,.544),'metal')
            a.pipe((j*9.56,-17.19,Z+.334),(j*9.56,-17.19,Z+1.239),.218,'brushed',21)
            a.pipe((j*9.56,-17.19,Z+1.22),(j*9.56,-17.19,Z+1.33),.264,'brace',21)
            lamp(a,10.791*j,-22.997,2.871)
            lamp(a,16.281*j,-19.917,3.232,.036)
            for i in range(7):
                a.box((j*(11.247+i*.846),-18.393,Z+.136),(.788,.254,.274),'8C9291' if i%2 else 'brushed')
            # The short relief port alongside the fore channel.
            a.box((3.39*j,-15.993,Z+.169),(.52,.41,.389),'brace',21)
            a.pipe((3.39*j,-16.146,Z+.238),(3.39*j,-16.264,Z+.461),.093,'brushed',21)
        # Lowered service doors behind the well at departure.
        a.box((.0,37.374,12.333),(35.17,2.093,29.776),'beam',27)
        a.box((.0,36.236,6.361),(16.822,1.613,17.831),'navy',35)
        for j in (-1,1):
            for x in (6.74,8.013,12.71,14.317,15.36):
                a.box((j*x,35.504,6.38),(.327,.432,17.863),'metal')
            a.box((j*10.644,35.469,6.37),(3.664,.819,17.513),'brace',27)
        for z in (1.15,6.47,11.56,14.46):
            a.box((.0,35.166,z),(34.57,.677,.431),'roof')
    first=-3.528 if busy else -3.922
    second=7.475 if busy else 3.922
    f0=-9.243 if busy else -9.713
    f1=13.837 if busy else 9.713
    mid=.5*(first+second)
    if busy:
        stripe(a,(mid,-16.13),(mid,-83.),.071,YELLOW)
        stripe(a,(mid+.19,-16.13),(mid+.19,-83.),.071,YELLOW)
    else:
        for s in (-1,1):
            for j in (2.631,2.942):
                a.box((j*s,-24.991,Z+.016),(.085,17.52,.046),'beam',21)
                a.box((j*s,-24.991,Z+.047),(.038,17.52,.027),'brushed',21)
            for y in (-17.282,-20.873,-26.374,-31.92):
                a.box((2.837*s,y,Z+.037),(.541,.164,.078),'brace',21)
    for x,s in [(first,1),(second,-1)]:
        v=x+.443*s
        stripe(a,(v,-16.13),(v,-74.17),.056)
        for y in np.arange(-18.,-68.,-2.415):
            stripe(a,(v+s*1.697,y),(v+s*1.697,y-1.14),.056,YELLOW)
        wall(a,(x,-16.126),(x,-37.72),.263,.164,.731 if busy else .477,'D6D6CC',m=1.614,low=not busy)
        wall(a,(x,-39.639),(x,-45.836),.218,.147,.587 if busy else .332,'D6D6CC',low=not busy)
        wall(a,(x,-46.),(x,-73.),.217,.134,.39,'CBCBBC',low=True)
        for j,y in enumerate([-21.59,-27.817,-31.53,-35.27,-43.061,-46.827]):
            a.box((x,y,Z+.132),(.257,.291,.263),'brushed')
            if not j%2:lamp(a,x-.156*s,y,1.841)
        if busy:
            a.box((x-s*.307,-24.431,Z+.243),(.417,.691,.486),'fog',27)
            a.box((x-s*.33,-24.431,Z+.513),(.47,.708,.079),'cream')
            a.box((x-s*.279,-22.186,Z+.321),(.4,.811,.619),'shell',27)
            signal(a,x-s*.127,-26.031,.873,1.087,'C3',-90)
            signal(a,x-s*.112,-18.643,.872,.944,'C3',-90)
            signal(a,x-s*.112,-36.041,.872,.944,'C3',90)
        for yy in [-17.453,-41.996,-44.356,-54.116,-64.76]:
            a.box((x+s*.288,yy,Z+.023),(.263,.231,.046),'brushed',21)
    stripe(a,(first,-41.42),(second,-41.42),.146)
    stripe(a,(first,-42.731),(second,-42.731),.075)
    for j in range(10):
        t=first+(second-first)*(j+.5)*.1
        stripe(a,(t,-41.412),(t,-42.726),.121)
    for x,s,g in [(f0,-1,first),(f1,1,second)]:
        wall(a,(x,-18.103),(x,-52.41),.173,.12,.927 if busy else .512,'B8BEB9',m=1.62,low=not busy)
        wall(a,(x,-18.103),(s*21.88,-18.103),.208,.198,.72,'B3B5AF',m=2.161)
        for y in np.arange(-20.,-53.,-5.48):
            lamp(a,x+.175*s,y,1.674)
        hut(a,x-.633*s,-22.426,.819,.942,.0+Z,1.049)
        for y in (-24.,-31.,-39.,-46.):
            a.box((x-.113*s,y,Z+.14),(.249,.474,.278),'fog')
        a.box((x-.411*s,-19.812,Z+.281),(.54,1.369,.558),'metal')
        a.box((x-.423*s,-19.812,Z+.577),(.571,1.367,.031),'shell')
        stripe(a,(x+.631*s,-18.91),(x+.631*s,-71.891),.072)
        stripe(a,(x+.653*s,-18.901),(s*28.192,-18.901),.073)
        stripe(a,(x+.732*s,-19.474),(s*27.953,-19.474),.067)
        for j in range(8):
            f=x+s*(j+1)*2.7
            stripe(a,(f,-19.495),(f,-27.74),.081)
            stripe(a,(f,-26.18),(f+s*.37,-26.811),.032)
        arrow(a,x+s*1.016,-23.755,1.21,-1)
        wall(a,(x+1.697*s,-19.49),(x+1.697*s,-27.17),.157,.17)
        wall(a,(x+1.691*s,-27.217),(x+1.691*s,-35.44),.149,.161,.334,low=True)
        for i in range(15):
            x0=x+s*(1.91+i*.368)
            stripe(a,(x0,-19.66),(x0+s*.641,-20.997),.143)
        stripe(a,(x+2.01*s,-21.112),(x+7.586*s,-21.112),.113)
        for y in (-21.627,-28.669,-30.993,-44.91,-53.5,-57.016):
            stripe(a,(x+s*1.71,y),(x+s*49.,y),.061)
    if busy:
        roadbridge(a)
        for x,y0 in ((-3.915,-20.36),(7.473,-20.383),(-9.28,-19.1),(13.99,-21.0)):
            signal(a,x,y0,.748,1.031,'C3',13)
    for s in (-1,1):
        connector(a,s,busy)
        x,y=walkway(a,s,not busy)
        # Freight posts and light cabinets on each side of the well.
        a.box((s*8.682,-17.464,Z+.483),(1.499,.746,.978),'fog',27)
        label(a,'unit',(s*8.682,-17.841,Z+.479),1.047,.343)
        a.box((s*8.682,-17.464,Z+1.017),(1.593,.836,.099),'shell')
        for j in (-1,1):
            a.box((s*8.68+j*.652,-17.875,Z+.491),(.037,.043,.944),'brace')
        steel_post(a,(s*7.507,-17.892),Z,Z+.719)
        for y in [-17.35,-22.92,-24.487]:
            a.box((x-1.416*s,y,Z+.127),(.247,.439,.255),'brushed')
    return a

STAGES={'rustica':fixed,'busy':lambda a:lanes(a,True),'clear':lambda a:lanes(a,False)}
def build(selected):
    for key in selected or STAGES:STAGES[key](Builder(388)).save(key)
if __name__=='__main__':build(sys.argv[1:])

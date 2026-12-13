"""Freight yard: elevated transfer, glazed watch post and service stairs.
Positions from the #15 camera solve. Complete backs for all four quarters.
"""
from yard import Builder,rot,pi,cos,sin,np,unit,gain,shift
from apron import Z,lamp,steel_post,wall,steps,signal,hut,arrow,stripe
from quay_labels import plaque,label
from math import sqrt

def passage(a,side):
    # Cargo elevator and operator booth on the corner of the transfer.
    a.frame((side*28.196,-26.973,Z),-21.37 if side>0 else 201.37)
    a.box((0.,0.,3.913),(2.83,1.957,7.863),'EDECE1',27)
    for sideX in (-1,1):
        for j in range(16):
            a.box(((j-7.5)*.152,sideX*.985,4.176),(.056,.041,3.85),'C8C7B9')
        a.box((.0,sideX*1.16,7.029),(2.784,.092,.528),'0A1011',22)
        for x in (-1.298,-.44,.44,1.298):
            a.box((x,sideX*1.222,7.029),(.061,.072,.729),'brushed')
    a.box((0.,0.,8.067),(3.114,2.218,.246),'port')
    a.box((0.,0.,6.912),(2.982,2.11,1.258),'navy',22)
    a.box((0.,0.,.618),(3.211,2.18,1.232),'brace')
    for j in (-1,1):
        a.box((0.,1.077*j,6.927),(2.83,.101,.687),'151E23',22)
        a.box((0.,1.062*j,7.639),(2.944,.211,.342),'cream')
        a.box((0.,1.089*j,6.229),(2.948,.241,.447),'shell')
        for x in (-1.39,-.469,.469,1.39):
            a.box((x,1.146*j,6.966),(.083,.124,1.145),'metal',21)
        a.box((j*1.47,.0,3.833),(.113,1.971,7.865),'metal',27)
        for z in (1.13,3.116,5.287):
            a.box((0.,.989*j,z),(2.89,.162,.141),'metal')
            a.box((1.491*j,.0,z),(.133,2.11,.172),'beam')
        for r in (-1,1):
            a.box((1.479*j,1.049*r,3.956),(.153,.174,7.932),'beam',21)
            a.box((1.449*j,r*1.148,4.263),(.127,.062,7.361),'brushed')
        a.box((.0,j*1.027,.907),(1.019,.116,1.681),'beam',35)
        a.box((.0,j*1.106,.937),(.884,.044,1.383),'brace')
        a.box((.0,j*1.119,1.177),(.658,.051,.432),'glass',22)
        a.box((.0,j*1.163,1.819),(.667,.076,.064),'light',23)
        a.box((j*1.36,.0,8.31),(.168,.22,.267),'metal')
        a.pipe((j*1.36,.0,8.36),(j*1.36,.0,8.57),.079,'red',34)
        a.girder((-1.502,j*.811,5.841),(-2.91,j*.831,3.266),.138,'cream',.15)
    label(a,'west',(.0,-1.089,5.621),1.607,.533)
    a.box((-.1,.013,8.25),(.843,.56,.178),'brushed',21)
    a.box((-.134,-.098,8.374),(.357,.182,.113),'light',23)
    a.pipe((.514,-.33,8.1),(.514,-.33,9.219),.021,'beam',21)
    # Two real flights, an intermediate landing and a service door.
    a.box((-2.848,-.097,3.147),(2.953,1.779,.243),'brace')
    for j in (-1,1):
        steel_post(a,(-3.873,.644*j),.0,3.261,.173)
        a.girder((-3.873,.639*j,2.477),(-2.643,.639*j,3.113),.099,'metal')
    a.guard((-4.316,-.979,3.283),(-1.351,-.979,3.283),.527,.021)
    a.guard((-4.316,-.979,3.283),(-4.316,.75,3.283),.527,.021)
    steps(a,(-3.387,4.491,.0),(-3.387,.711,3.256),.897,29)
    steps(a,(-2.171,.531,3.256),(-2.171,2.538,5.09),.876,18)
    a.box((-1.571,2.884,5.017),(2.276,.918,.177),'metal')
    a.box((-.617,1.668,5.018),(.96,1.65,.177),'metal')
    a.guard((-2.694,3.336,5.106),(-.144,3.336,5.106),.431,.021)
    a.guard((-.144,3.336,5.106),(-.144,1.01,5.106),.431,.021)
    a.girder((-2.304,2.839,5.017),(-1.304,.76,3.681),.187,'metal')
    # An elevated two-way strip continuing all the way to the next buildings.
    a.frame(a.pt((1.488,.0,.0))-np.array((1.488,.0,.0))@rot(-50.071 if side>0 else 230.071),-50.071 if side>0 else 230.071)
    end=51.7
    a.box(((1.531+end)/2,.0,4.932),(end-1.531,2.242,.274),'7C8280',24)
    bays=np.linspace(1.481,end,10)
    for j in (-1,1):
        a.girder((1.488,j*1.136,4.794),(end,j*1.136,4.794),.209,'beam',.42)
        a.girder((1.488,j*1.192,4.621),(end,j*1.192,4.621),.236,'metal',.084)
        a.girder((1.488,j*1.228,5.053),(end,j*1.228,5.053),.312,'fog',.163)
        a.guard((1.512,j*1.201,5.097),(end,j*1.201,5.097),.588,.022,'brushed','cream',.863,3)
        for t in np.arange(1.64,end,2.739):
            a.box((t,j*1.104,5.334),(1.171,.102,.457),'plank' if t%7<3 else 'shell')
        for i,x in enumerate(bays):
            if i==0:continue
            steel_post(a,(x,j*1.044),.0,4.78,.286,'brace')
            a.box((x,j*1.064,.285),(.514,.573,.63),'fog')
            for h in (-1,1):
                a.girder((x+h*1.846,j*1.088,4.788),(x,j*1.078,3.14),.216,'brace',.244)
            if j>0:a.box((x,.0,4.603),(.361,2.599,.324),'metal')
        a.box((.5*end,.569*j,5.075),(end-3.108,.051,.007),'cream',29)
    for x in bays[1::2]:
        a.box((x,.0,.129),(.865,2.968,.278),'brushed')
        a.box((x,-1.371,5.488),(.107,.167,.091),'light',23)
    a.frame()

def scaffold(a,s):
    # Vertical service stair behind the transfer; a second tier is
    # staggered in depth so the stairways separate on the moving camera.
    a.frame((s*50.27,-21.173,Z),-27.391 if s>0 else 207.391)
    for j in (-1,1):
        a.girder((j*7.737,1.921,.0),(j*4.181,1.921,32.732),2.449,'beam',1.629)
        a.girder((j*7.893,.728,.0),(j*4.346,.728,32.732),.479,'plank',1.471)
        a.girder((j*9.121,1.527,.0),(j*12.173,1.527,44.43),1.498,'brushed',1.114)
        a.truss((j*7.866,-.714,.0),(j*6.119,-.714,34.64),(0.,8.18,0.),8,.333,'brushed','brace',double=True)
        a.box((j*7.132,.0,.38),(3.898,3.29,.76),'brushed',24)
        a.truss((-7.272,j*1.496+2.129,1.627),(-4.26,j*1.496+2.129,35.981),(14.395,0.,0.),6,.399,'beam','brace')
    for k in range(7):
        z=.189+3.43*k;d=(-1)**k
        y=-1.87 if k%2 else -2.82
        for x in (-4.771,4.771):
            a.box((x,-2.28,z-.077),(1.849,2.711,.164),'beam')
            a.guard((x-.921,-3.61,z),(x+.921,-3.61,z),.44,.026,step=.69)
            a.guard((x+x*.187,-3.61,z),(x+x*.187,-.93,z),.444,.026,step=.775)
            a.girder((x,-3.529,z-.114),(x,.72,z-1.039 if k else z+.037),.133,'brace')
        x=d*3.908
        for j in (-1,1):
            A=np.asarray((-x,y+j*.442,z));B=np.asarray((x,y+j*.442,z+3.43))
            a.girder(A,B,.096,'brushed',.211)
            a.guard(A,B,.446,.017,'brushed','yellow',.812,3)
        a.girder((-x,y,z),(x,y,z+3.43),.828,'metal',.141,35)
        if k<5:
            for t in np.linspace(.013,.98,27):
                a.box((-x+2*x*t,y,z+t*3.43+.101),(.284,.824,.072),'fog',21)
        if k%2==0:
            a.box((0.,-.102,z-.094),(15.464,1.623,.203),'brushed')
            a.guard((-7.148,-.956,z),(7.264,-.956,z),.402,.022,step=1.07)
    for x in (-10.25,10.25):
        a.box((x,3.6,8.037),(4.21,3.147,15.968),'brace',27)
        a.box((x,2.19,8.109),(2.179,.519,15.53),'beam',35)
        for j in range(4):
            a.box((x,1.836,1.218+4.404*j),(3.21,.361,1.74),'brushed',27)
        a.box((x,2.341,14.336),(5.06,5.142,.613),'brushed')
        a.guard((x-2.47,-.154,14.649),(x+2.47,-.154,14.649),.51,.031,step=1.102)
    a.frame()

def freight(a,s):
    # Air and water service platforms. Stay out of the car's sweep.
    a.frame()
    for y in (-8.871,8.813):
        for x in (22.539,24.734):
            steel_post(a,(x*s,y),Z,2.751,.161)
        a.box((s*23.619,y,2.699),(3.146,1.057,.211),'brace')
        a.guard((s*22.052,y-.483,2.834),(s*25.206,y-.483,2.834),.526,.024)
        a.guard((s*22.052,y+.483,2.834),(s*25.206,y+.483,2.834),.526,.024)
        a.box((s*23.674,y,3.141),(1.13,.536,.616),'brushed',27)
        for z in (.277,1.502,2.696):
            a.girder((s*22.53,y-.117,z),(s*28.775,y-.117,z),.253,'metal')
        a.girder((s*22.55,y,2.635),(s*25.564,y,.5),.25,'metal')
        a.pipe((s*22.347,y,2.759),(s*22.347,y,4.808),.075,'fog',21)
        a.pipe((s*22.347,y,4.733),(s*22.347,y,4.98),.073,'red',34,10)
    for x,y in ((24.586,-15.392),(23.752,17.031),(24.107,31.164)):
        a.box((x*s,y,Z+.631),(2.82,1.971,1.398),'plank',27)
        a.box((x*s,y,Z+1.368),(2.97,2.104,.168),'shell')
        label(a,'sector',(x*s,y-1.003,Z+.863),1.306,.372)
        for j in (-1,1):
            steel_post(a,(x*s+j*1.312,y-.885),Z,Z+1.43,.13)
    return a
def watch(a,s):
    # Unmanned maintenance cabins and a stepped roof on the shoulder.
    a.frame((s*20.521,-26.434,Z))
    a.box((.0,.0,.779),(3.081,3.016,1.524),'778984',27)
    a.box((.0,.0,1.577),(3.416,3.323,.181),'beam')
    a.box((.0,.0,1.74),(3.263,2.948,.172),'cream')
    a.box((.0,.0,2.729),(3.042,2.501,1.866),'84948D',27)
    a.box((.0,.0,3.663),(3.367,3.177,.178),'cream')
    for sign in (-1,1):
        a.box((.0,sign*1.347,3.014),(2.867,.124,.607),'glass',22)
        a.box((sign*1.511,.0,3.014),(.092,2.319,.606),'glass',22)
        for j in (-1,1):
            steel_post(a,(1.477*j,sign*1.379),.0,3.691,.114)
            a.box((j*.471,sign*1.421,3.031),(.046,.034,.742),'brushed')
        a.box((sign*1.136,-1.554,.74),(.106,.047,1.311),'metal')
    a.box((.0,-1.577,.754),(1.012,.123,1.418),'beam',35)
    a.box((.0,-1.652,1.022),(.747,.056,.421),'navy',22)
    a.box((2.061,.899,1.685),(1.114,1.461,.143),'brace')
    steps(a,(2.014,-1.667,.0),(2.014,.878,1.741),.717,16)
    a.guard((2.614,.382,1.766),(2.614,1.489,1.766))
    a.guard((2.609,1.49,1.766),(1.644,1.49,1.766))
    a.pipe((.89,-.84,3.738),(.89,-.84,5.284),.041,'metal',21)
    a.box((.89,-.84,5.31),(.083,.276,.151),'fog')
    # The access landing continues round the visible corner. Rails, steps,
    # louvers and the cooling circuit cast their own moving shadows.
    a.box((1.839,-.361,1.679),(.569,3.956,.136),'metal')
    for x in (-1.612,1.612):
        a.guard((x,-1.582,1.724),(x,1.582,1.724),.428,.017,'metal','ochre',.683)
        a.box((x,.04,2.11),(.145,1.983,.594),'beam',36)
        for j in range(5):a.box((x*1.036,.04,1.897+j*.098),(.082,1.966,.043),'brushed')
        a.pipe((x,-1.446,1.43),(x,-1.446,3.691),.061,'metal',21)
        a.box((x,-1.406,3.851),(.089,.1,.153),'red',34)
    a.guard((-1.717,-1.602,1.729),(1.758,-1.602,1.729),.468,.017,'metal','ochre',.792)
    steps(a,(2.621,-3.302,.0),(2.621,-.584,1.739),.616,14)
    a.box((2.398,-.499,1.71),(.96,.744,.081),'metal')
    a.guard((2.944,-.871,1.773),(2.944,.063,1.773),.386,.018)
    a.pipe((-1.104,.74,3.721),(-1.104,.74,4.866),.036,'metal',21)
    a.line([(-1.104,.74,4.71),(-.221,.7,4.649),(.89,-.84,4.921)],.008,'dark',21)
    for i in range(9):
        a.box(((i-4)*.151,-1.694,1.202),(.109,.046,.242),'brushed')
    label(a,'panel',(.0,-1.684,2.23),2.114,.461)
    a.frame()


def cargo(a,x,y,theta=0.,length=3.34,h=1.041,w=1.115,c='C5C6BD',z=Z,rich=True):
    a.frame((x,y,z),theta)
    a.box((0.,0.,.49*h),(w*.986,length,.964*h),c,27)
    a.box((0.,0.,.982*h),(w*1.016,length+.022,.039),gain(c,1.129))
    for s in (-1,1):
        for j in (-1,1):
            a.box((s*w*.484,j*length*.489,.5*h),(.059,.059,h),gain(c,.868),21)
        a.box((s*w*.496,.0,.042),(.045,length,.082),'metal')
        a.box((s*w*.496,.0,h-.048),(.045,length,.076),gain(c,.934))
        if rich:
            a.box((0.,length*.501*s,h*.49),(w*.894,.019,.819*h),gain(c,.912))
            for i in (-1,1):
                for tx in (.06,.39):
                    a.box((w*i*tx,length*.502*s,.48*h),(.025,.037,h*.922),'metal',21)
                a.box((w*i*.234,length*.504*s,h*.275),(.207,.04,.029),'brushed')
    if rich:
        # Upper tie-downs and protective folds over the cargo lids.
        # The uneven ridges on the sunlit fabric stay with the container.
        if length>1.73:
            for j in range(9):
                t=(j-4.)/9.
                h1=h+.039+.029*sin(x*2.31+j*5.21)
                h2=h+.049+.024*cos(y*1.76+j*4.12)
                a.polygon([(-.494*w,length*(t-.054),h+.017),(.256*w,length*(t-.023),h1),
                           (.21*w,length*(t+.033),h2),(-.494*w,length*(t+.054),h+.017)],gain(c,.921+.117*(j%2)),26)
                a.polygon([(.256*w,length*(t-.023),h1),(.494*w,length*(t+.044),h+.017),
                           (.494*w,length*(t+.076),h+.017),(.21*w,length*(t+.033),h2)],gain(c,.957),26)
            for t in (-.31,.31):
                a.girder((-.5*w,length*t,h+.063),(.5*w,length*t,h+.063),.028,'metal',.018)
                for s in (-1,1):a.girder((s*w*.503,length*t,.79*h),(s*w*.503,length*t,h+.063),.026,'metal')
        for u in (-1,1):
            plaque(a,'unit',(w*.511*u,.882-.9,.657*h),(.0,.823*u,.0),(.0,0.,.251))
        label(a,'warning',(w*.219,-length*.505,h*.619),.249,.083)
    a.frame()
def switchback(a):
    # Two bearings observed on shot 15 constrain the changing parallax of
    # the visible stairs. Extend the floors above the captured field.
    a.frame((34.472,-26.831,4.727),-53.66)
    for j in range(10):
        z=j*2.172;d=(-1)**j
        left=-2.891-.331*j;right=1.996-.331*j
        y=-.212 if j%2 else -.974
        start=right if d>0 else left
        end=(left if d>0 else right)-.331
        # Intermediate openwork deck, toe rail and riser plates.
        for k,x in [(-1,left-.584),(1,right+.584)]:
            a.box((x,-.55,z-.073),(1.3,2.163,.16),'909384',21)
            a.box((x,-1.628,z-.104),(1.292,.112,.221),'ADA890',21)
            a.guard((x-.639,-1.641,z),(x+.639,-1.641,z),.38,.023,'B9AB85','yellow',.42,3)
            a.guard((x+.606*k,-1.654,z),(x+.606*k,.489,z),.383,.021,'AFA783','yellow',.519,3)
            a.girder((x,-1.512,z-.112),(x,.817,z-.827),.155,'beam',.144)
            a.girder((x,-1.331,z-.189),(x,1.46,z-.124),.112,'brace',.168)
        for dy in (-.352,.352):
            u=(start,y+dy,z);v=(end,y+dy,z+2.172)
            a.girder(u,v,.104,'878D80',.173)
            a.guard(u,v,.398,.021,'C9B785','yellow',.521,3)
        a.girder((start,y,z-.106),(end,y,z+2.064),.713,'metal',.084)
        for t in np.linspace(.02,.98,19):
            a.box((start+(end-start)*t,y,z+2.172*t+.04),(.264,.786,.063),'C6BEA1' if j%2 else 'brushed',21)
        if j<8:
            a.pipe((left-1.26,1.214,z-.11),(left-1.593,1.214,z+2.085),.061,'metal',21,6)
    for b in (2.585,3.591):
        a.girder((b+.91,1.625,-.429),(b-2.97,1.625,23.063),.445,'BFBFB0',1.211)
        a.girder((b+.69,.912,-.429),(b-3.19,.912,23.036),.326,'beam',.313)
        a.girder((b+1.312,.738,-.429),(b-2.572,.738,23.036),.219,'shell',.185)
    for j in range(4):
        z=j*5.923;dx=3.66-.964*j
        a.box((dx,.114,z-.141),(2.974,1.889,.362),'D4CEBA',21)
        a.box((dx,.13,z+.393),(2.234,1.298,.714),'beam',27)
        for u in (-.881,.881):
            a.box((u+dx,-.722,z+.251),(.174,.147,.786),'cream')
        a.guard((dx-1.452,-.831,z+.042),(dx+1.452,-.831,z+.042),.382,.026,'fog','brushed',.53)
        if j%2:a.box((dx,-.862,z+.526),(.89,.081,.078),'light',23)
    # Lower landing is reached from the existing cargo transfer.
    a.truss((-5.32,-.132,-.42),(3.822,-.132,-.42),(.0,.0,.44),9,.119,'beam','metal')
    a.guard((-5.336,-.368,.034),(2.292,-.368,.034),.584,.028,'brushed','yellow',.779)
    for x in (-6.31,-4.897):
        a.girder((x,.867,-.27),(x-1.212,.867,22.32),.362,'brace',.632)
    a.frame()
    # Distant diagonal tie and bank of inspection levels on the face of
    # the landing tower. The narrow service catwalk casts real shadows.
    for j in range(5):
        z=4.58+j*4.26
        a.box((26.39,-16.38,z),(1.72,13.743,.227),'646E6F')
        a.box((25.47,-16.35,z+.072),(.127,13.803,.21),'B2A087')
        a.guard((25.342,-23.09,z+.107),(25.342,-9.677,z+.107),.58,.022,'brushed','ochre',.972,3)
        a.truss((26.02,-22.99,z-.534),(26.02,-9.972,z-.534),(0.,.0,.47),12,.113,'beam','metal')
        for y in (-22.51,-17.88,-13.742,-10.46):
            a.box((26.56,y,z-.594),(2.181,.308,1.081),'brace')
            a.box((25.381,y,z-.483),(.323,.621,.599),'metal')
            if j%2:a.box((25.209,y,z-.486),(.053,.379,.138),'light',23)
    for t in (-23.51,-21.672):
        a.truss((25.276,t,-1.6),(25.276,t,27.4),(1.26,.0,.0),11,.192,'brace','metal',double=True)
        a.truss((25.276,t,-1.6),(25.276,t,27.4),(.0,1.546,.0),13,.18,'brushed','metal')
        for u in (-.27,.0,.32):a.pipe((25.092+u,t-.21,-1.61),(25.092+u,t-.21,27.9),.094,'brushed',21,7)
    for y in (-8.949,-7.77,-6.213,-5.947,-5.591):
        a.box((26.496,y,14.1),(.632,.314,30.16),'metal')
        a.box((26.105,y,14.386),(.271,.179,30.13),'shell')
        for z in (6.228,8.863,11.284,13.697):
            a.box((25.986,y,z),(.554,.384,.221),'beam',21)
    a.box((25.81,-9.946,6.333),(2.114,3.491,.316),'brace')
    a.guard((24.724,-11.72,6.532),(24.724,-8.157,6.532),.59,.019,'metal','brushed',.446,3)
    for x in (24.79,26.79):
        a.girder((x,-11.47,6.331),(x,-10.751,1.097),.246,'beam')
        a.girder((x,-8.353,6.242),(x,-10.751,1.097),.181,'brace')
def storage(a):
    for s in (-1,1):
        passage(a,s)
        scaffold(a,s)
        freight(a,s)
    for x,y in [(-14.08,-33.729),(-11.289,-33.82),(-12.505,-39.112),(-17.884,-37.76),
                (-14.26,-48.421),(17.316,-35.1),(19.517,-32.747),(17.61,-41.163),
                (17.235,-45.216),(19.113,-45.846),(15.745,-39.99),(15.718,-52.062),(18.079,-56.173)]:
        cargo(a,x,y,a.rng.uniform(-2.25,2.25),a.rng.uniform(3.2,4.13))
    for x in (-19.132,-17.925,-16.844,-15.783):
        cargo(a,x,-30.427,.0,.79,.623,.927,'A8865E' if abs(x)>17.6 else '86755C')
    for x in (-17.928,-16.809):
        for z in (.17,.457):
            a.pipe((x-.53,-30.843,Z+z),(x+.544,-30.843,Z+z),.157,'brushed',21)
    for x,y,w in [(22.382,-33.582,1.106),(19.14,-40.015,.686),(38.994,-29.961,1.761),(-23.665,-20.288,1.24),(-21.122,-39.458,1.499)]:
        hut(a,x,y,w,w*1.356,Z,.843*w)
    for s in (-1,1):
        # Loading spurs, pedestrian crossings, markings visible from above.
        x=20.212*s
        for y in [-35.724,-42.61,-45.75,-56.36]:
            stripe(a,(x,y),(72.*s,y),.176)
            stripe(a,(x,y+.274),(72.*s,y+.274),.047)
        for t in (20.692,23.776,26.132,35.36,45.659,52.261):
            stripe(a,(s*t,-31.012),(s*t,-59.783),.071)
            arrow(a,s*(t+1.453),-41.424,1.02,-s)
        for i in range(10):
            x=(21.162+i*.49)*s
            stripe(a,(x,-36.932),(x,-35.891),.157)
        for x,y in [(16.788,-19.64),(25.33,-34.793),(31.924,-40.1),(22.663,-48.399),(36.617,-46.233),
                    (16.712,-27.173),(34.166,-27.88),(38.831,-31.121)]:
            lamp(a,s*x,y,a.rng.uniform(1.987,3.169),r=.0311)
        for y in (-21.62,-40.45):
            wall(a,(s*45.292,y),(s*65.131,y),.24,.218,.641,m=2.221)
        for row in range(5):
            for i in range(6):
                x=s*(43.71+i*2.86)
                y=-29.81-row*4.776
                if row==2 or a.rng.random()<.271:continue
                c=a.rng.choice(['9DA7A1','8D978F','BAAE91','A49477','A9B3B1','B4C1BC','857664'])
                cargo(a,x,y,.0,3.43,.927,1.248,c,rich=False)
                if a.rng.random()<.29:
                    cargo(a,x,y,.0,3.43,.927,1.248,gain(c,1.131),Z+.931,rich=False)
        for x in (44.86,58.48,68.981):
            for y in (-34.,-55.):lamp(a,x*s,y,4.14,.048)
        # Paired warning colours on a concrete island.
        for i in range(13):
            x=s*(17.52+i*.471)
            a.box((x,-38.412,Z+.11),(.478,.461,.217),'ochre' if i%2 else 'beam')
        for j in range(4):
            hut(a,s*(25.427+j*2.451),-53.19,1.387,2.229,Z,1.177)
    switchback(a)
    boundary(a)
    return a

def boundary(a):
    # Main overflow lane. A row of loading bays, bollards, cargo and
    # sanitary lines on the warm side of the tower. Keep the exit clear.
    a.frame()
    for i,(x,y,w,l,h) in enumerate([(17.44,-25.213,1.02,2.978,1.14),(19.377,-25.499,1.347,2.312,.89),
        (20.431,-30.04,1.061,2.9,.834),(22.288,-30.34,1.187,3.217,1.06),
        (24.106,-30.631,.907,3.207,.962),(30.33,-34.211,1.162,3.481,.837),
        (37.041,-33.771,.913,2.76,.911),(39.04,-34.137,1.14,3.17,.719),
        (-12.96,-33.217,.902,3.366,.642),(-15.826,-34.126,.942,3.627,.741)]):
        cargo(a,x,y,.419*sin(i),l,h,w,['AAAFA3','B6B9B1','818881','CDCBBF','A79F8F'][i%5])
    for j in range(7):
        x=16.58+j*1.631
        a.box((x,-28.123,Z+.171),(1.479,.298,.337),'metal',21)
        for u in (-.516,.0,.516):
            a.box((x+u,-28.28,Z+.189),(.227,.042,.274),'ochre' if j%3 else 'cream')
        a.pipe((x-.572,-28.119,Z+.336),(x-.572,-28.119,Z+.652),.038,'brushed',21)
    for y in (-25.709,-27.193,-28.681,-30.643):
        a.box((-10.921,y,Z+.079),(.672,1.261,.147),'fog',21)
        for v in (-.256,.256):
            a.pipe((-10.921,y+v,Z+.02),(-10.921,y+v,Z+.727),.038,'brace',21)
            a.pipe((-10.921,y+v,Z+.527),(-10.921,y+v,Z+.597),.042,'ochre',21)
    for i in range(4):
        x=-16.021-i*.964
        label(a,'warning',(x,-30.86,Z+.316),.411,.174)
        a.box((x,-30.852,Z+.107),(.731,.041,.18),'brace',36)
    for x in (17.832,24.709,29.801,40.123,-17.872):
        y=-22.826 if x<25. else -27.951
        lamp(a,x,y,2.067,.023)
        a.box((x,y,Z+.267),(.173,.227,.525),'brace',27)
        a.box((x,y-.129,Z+.361),(.14,.038,.131),'ochre')
    for i in range(9):
        x=19.52+1.27*i
        a.box((x,-20.486,Z+.097),(1.234,.156,.194),'8A8F85',21)
        for u in (-.497,.0,.497):
            a.pipe((x+u,-20.486,Z+.209),(x+u,-20.486,Z+.41),.029,'metal',21)
    # Cable trays and pumps on the near end of the departure apron.
    for side in (-1,1):
        for i in range(9):
            x=side*(10.4+i*.731)
            a.box((x,-18.264,Z+.132),(.68,.157,.193),'beam')
            a.box((x,-18.352,Z+.26),(.629,.038,.087),'brushed')
            a.box((x,-18.246,Z+.349),(.038,.103,.472),'metal')
            a.pipe((x-.385,-18.311,Z+.571),(x+.385,-18.311,Z+.571),.018,'metal',21,6)
        for i in (0,1,2):
            z=Z+.133+i*.193
            a.line([(side*15.641,-18.79,z),(side*13.231,-18.79,z),(side*12.941,-18.578,z),
                    (side*11.437,-18.578,z),(side*11.277,-18.383,z)],.046,'brushed',21)
        for j in range(4):
            x=side*(11.5+j*1.912)
            a.box((x,-18.713,Z+.336),(.059,.429,.639),'beam',21)
        for j in range(3):
            x=side*(15.816+j*.53)
            a.box((x,-17.671,Z+.311),(.447,.731,.62),'brace',27)
            a.pipe((x,-17.731,Z+.63),(x,-17.731,Z+.766),.106,'metal',21,8)
            a.box((x,-17.671,Z+.861),(.352,.547,.261),'brushed')
            a.box((x,-17.948,Z+.83),(.214,.079,.083),'light',23)
            a.box((x,-17.992,Z+.47),(.176,.047,.069),'ochre')
            a.line([(x,-17.731,Z+.611),(x-.071,-17.862,Z+.767),(x-.319,-17.69,Z+.953),
                    (x-.319,-17.269,Z+.638)],.029,'metal',21)
def distant(a):
    # Repeated modules on the service perimeter. Exposed volumes in all
    # directions, with the central approach kept clear of the film lenses.
    for j in range(14):
        angle=360.*j/14.-6.
        x,y,z=np.array([.0,117.,Z])@rot(angle)
        if abs(x)<41. and y<.0:continue
        if x>60. and -52.<y< -1.:continue
        a.frame((x,y,z),angle)
        height=a.rng.uniform(3.513,10.71)
        a.box((.0,.0,.5*height),(36.,14.,height),'7C8C8C',27)
        a.box((0.,.0,height+.232),(36.79,14.517,.471),'fog',35)
        a.box((0.,-7.226,height*.787),(36.164,.532,height*.126),'navy',22)
        for i in range(9):
            x=(i-4)*4.
            if i%3:
                a.box((x,-7.134,height*.308),(3.741,.13,height*.59),'beam',35)
                a.box((x,-7.195,height*.619),(3.861,.45,.191),'fog')
            a.box((x-2.,-7.116,height*.489),(.324,.727,height*.971),'brace')
            if i%2:
                a.box((x,-7.411,height*.824),(1.012,.311,.154),'light',23)
                a.box((x,.0,height+.842),(1.97,6.648,1.286),'metal',27)
        a.box((.0,1.49,height+.725),(31.812,1.38,.842),'brace',21)
        for r in (-1,1):
            a.box((r*13.241,11.81,height*.64),(3.732,4.62,height*1.41),'beam',27)
            a.box((r*13.241,11.81,height*1.38),(4.237,5.18,.463),'metal')
            a.pipe((r*13.241,11.81,height*1.39),(r*13.241,11.81,height*2.191),.168,'metal',21,6)
            a.box((r*13.241,11.81,height*2.191),(.436,.328,.345),'red',34)
        a.frame()
    for s in (-1,1):
        for j,(x,y,h,w) in enumerate([(81.221,-11.,48.,9.),(96.,-35.,24.,16.),(74.,32.,28.52,11.612),
                                    (44.881,54.646,48.421,15.072),(61.76,24.17,23.,26.),(46.402,78.22,35.,11.)]):
            a.frame((x*s,y,Z),0 if j%2 else -s*13.71)
            a.box((.0,0.,h*.48),(w,w*.87,h),'8F9693',27)
            for t in (-1,1):
                a.box((w*.471*t,-w*.416,.49*h),(w*.196,w*.182,h*1.08),'metal')
                a.box((w*.5*t,.0,h*.499),(w*.09,w*.328,h*1.01),'roof',35)
                a.girder((w*.674*t,-w*.396,.0),(w*.32*t,-w*.492,h*.789),w*.146,'brace',w*.119)
                a.pipe((w*.308*t,-w*.483,.0),(w*.308*t,-w*.483,h*1.124),w*.055,'shell',21)
            a.box((.0,.0,h*.992),(w*1.337,w*1.218,h*.091),'beam',35)
            for q in (.212,.456,.73):
                a.box((.0,.0,h*q),(w*1.236,w*1.157,h*.033),'metal')
                a.box((.0,-w*.441,h*(q-.078)),(w*.831,w*.102,h*.081),'roof',22)
                a.box((.0,-w*.621,h*(q+.011)),(w*1.12,w*.142,h*.022),'fog')
            a.frame()
        for x in (23.741,55.999,90.24):
            a.truss((s*x,77.013,.0),(s*x,77.013,28.78),(s*4.,.0,.0),7,.337,'beam','brace',double=True)
        for d in (-1,1):
            a.truss((s*23.74,77.+d*1.688,21.01),(s*93.,77.+d*1.688,21.01),(0.,0.,2.911),17,.338,'beam','metal')
        for j in range(3):
            a.pipe((s*24.,76.+1.24*j,22.411),(s*94.,76.+1.24*j,22.411),.576,'brushed',21)
        # Four short cable tie-offs on the periphery.
        for x in (63.3,69.45,76.7,81.97):
            a.pipe((s*x,-28.,Z),(s*x,-28.,6.87),1.946,'beam',27,14)
            for z in (Z+.68,4.713,6.96):
                a.pipe((s*x,-28.,z),(s*x,-28.,z+.922),2.062,'metal',21,14)
    return a
def build(selected=()):
    for name,fn in [('service',storage),('horizon',distant)]:
        if not selected or name in selected:fn(Builder(743)).save(name)
if __name__=='__main__':
    import sys
    build(sys.argv[1:])

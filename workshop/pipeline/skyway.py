"""Two separate bridges seen as the launch camera cranes back. Real
clearance around the 42 metre moving cabin, not a mesh across its path.
"""
from yard import Builder,rot,pi,cos,sin,np,unit,gain,shift
from apron import Z,lamp,steel_post
from quay_labels import plaque,label
EAST=np.array((1.,.0,.0))
NORTH=np.array((.0,1.,.0))
UP=np.array((.0,.0,1.))
def great(t,dz=0.,dy=0.):
    # Radius of the great chord was surveyed with the high camera looking up.
    x=(72.06+dz)*sin(t)
    z=184.6+(76.7+dz)*cos(t)+6.073*sin(t)**2
    return np.array([x,-32.58+dy,z])

def small(t,dz=0.,dy=0.):
    return np.array([t*36.,-22.28+dy,96.22-5.18*t*t+dz])

def arch(a,high):
    P=great if high else small
    count=52 if high else 21
    half=pi*.461 if high else 1.
    chord=3.023 if high else 2.19
    depth=2.429 if high else 1.514
    w=.361 if high else .189
    grid=np.linspace(-half,half,count+1)
    for j,(t,u) in enumerate(zip(grid,grid[1:])):
        angle=(t+u)*.5
        dark=gain('beam',a.rng.uniform(.794,1.109))
        color=gain('metal',a.rng.uniform(.771,1.106))
        warm='metal' if j%7 else 'ochre'
        for s in (-1,1):
            L=P(t,s*depth,-chord);R=P(t,s*depth,chord)
            endL=P(u,s*depth,-chord);endR=P(u,s*depth,chord)
            a.girder(L,endL,w,dark,h=w*.867)
            a.girder(R,endR,w*.976,'beam',h=w*.81)
            a.girder(L,R,w*.784,color)
            if j%2:
                a.girder(L,endR,w*.601,dark)
                a.girder(P(t,-depth,s*chord),P(u,depth,s*chord),w*.724,dark)
            else:
                a.girder(R,endL,w*.646,'metal')
                a.girder(P(t,depth,s*chord),P(u,-depth,s*chord),w*.724,dark)
            a.girder(P(t,-depth,s*chord),P(t,depth,s*chord),w*.791,'beam')
            a.girder(P(t,s*depth*.948,s*chord*.62),P(u,s*depth*.948,s*chord*.62),w*.269,'brushed')
            if j%4==1 or j%4==2:
                a.girder(P(t,0.,s*chord*.975),P(angle,-depth,s*chord),w*.379,'brace')
                a.girder(P(t,0.,s*chord*.975),P(angle,depth,s*chord),w*.349,'brace')
            if high and j%3==2:
                a.girder(P(t,s*depth,-chord),P(u,s*depth,-chord),w*1.04,color,w*1.103)
                a.girder(P(t,-s*depth,s*chord),P(t,s*depth,s*chord),w*1.108,'brushed')
        a.girder(P(t,-depth),P(u,-depth),w*.581,'metal')
        a.girder(P(t,-depth,1.61),P(u,-depth,1.61),w*.381,'ochre')
        if j%3==0 or j%7==2:
            a.girder(P(t,-depth),P(t,depth),w*.761,'beam')
            a.girder(P(t,0.,chord),P(t,-depth),w*.432,color)
            a.girder(P(t,-depth),P(t,0.,-chord),w*.382,color)
            a.pipe(P(t,.0,-chord),P(t,.0,-chord*1.044),w*.638,'light',23,6)
        if j%4==0 and high:
            a.polygon([P(t,-.81*depth,-chord*.61),P(u,-.81*depth,-chord*.61),
                       P(u,-.81*depth,.0),P(t,-.81*depth,.0)],warm)
        if high:
            # Secondary continuous chords. The diagonal webs alternate
            # between the exposed front flange and the inboard brace.
            for f in (-1.,1.):
                p=P(t,depth*f,-chord)
                q=P(u,depth*f,-chord)
                a.girder(p-.431*NORTH,q-.431*NORTH,.138,'metal')
                a.girder(P(t,f*depth,chord*.834),P(u,f*depth,chord*.834),.109,'brushed')
                a.girder(P(t,f*depth,-chord),P(angle,f*depth,.66*chord),.168,dark)
                a.girder(P(u,f*depth,-chord),P(angle,f*depth,.66*chord),.157,dark)
                if j%2==0:a.girder(p-NORTH*.52,p+NORTH*.477,.309,'brushed')
            if j%3==0:
                a.girder(P(t,0.,-.53*chord),P(u,0.,-.53*chord),.66,'beam',.861)
                a.pipe(P(t,-depth,-chord),P(t,depth,-chord),.231,'brace',21,7)
        if not high:
            # Suspended cable trays and the triangular lower bracing.
            c=P(t,-depth)
            anchor=c-[0.,0.,7.76]
            if j%4==0:
                a.girder(c+NORTH*chord,anchor,w*1.27,'beam')
                a.girder(c-NORTH*chord,anchor,w*1.27,'beam')
                a.box(anchor,(.64,.517,.432),'brushed')
            q=P(u,-depth)
            a.girder(c-[0.,0.,5.374],q-[0.,0.,5.374],.128,'beam')
            if j%4==0:
                a.box(c,[.674,1.173,.581],'dark')
                a.girder(c+NORTH*chord,anchor-[0.,.0,1.69],.17,'metal')
                a.girder(c-NORTH*chord,anchor-[.0,.0,1.69],.177,'beam')
            if j%2:
                a.pipe(c,q,.221,'beam',21)
                a.girder(c-NORTH*chord,q+NORTH*chord,.349,'beam')
            if j%2:
                a.girder(c-[0.,0.,5.39],q+NORTH*chord,.081,'metal')
            else:a.girder(c-NORTH*chord,q-[0.,0.,5.39],.091,'metal')
            if j%4==0:
                a.girder(c-[.0,.0,2.74],q-[0.,0.,2.74],.274,'beam')
                a.girder(c-[.0,.0,2.877],q-[0.,0.,2.877],.118,'brushed')
    for side in (-1,1):
        if not high:
            a.frame((side*37.343,-22.28,89.78))
            for s in (-1,1):
                a.box((.0,s*3.02,-.6),(6.766,1.393,7.322),'shell')
                a.box((side*.5,s*3.87,-.467),(4.914,.391,4.298),'fog',27)
                a.pipe((0.,s*3.5,.87),(.0,s*4.431,.87),1.24,'metal',21,14)
                a.girder((side*1.7,s*3.1,.24),(-side*3.7,s*3.1,-4.99),1.461,'cream',1.41)
                a.girder((side*1.8,s*3.1,-7.23),(-side*3.711,s*3.1,-4.98),1.461,'cream',1.44)
            a.box((.0,.0,-5.1),(8.1,7.12,4.882),'fog',35)
            a.box((.0,.0,-7.6),(8.223,7.018,2.734),'brace')
            for j in (-1,1):
                a.girder((side*1.6,j*2.81,-.9),(-side*3.28,j*2.81,2.87),1.16,'metal')
                a.girder((side*1.722,j*2.218,1.27),(-side*3.91,j*2.218,4.21),1.073,'brace')
                for u in (-3.726,-1.89,1.431):
                    a.pipe((side*u,j*4.1,-2.4),(side*u,j*4.1,2.19),.329,'metal',21,9)
                a.girder((-side*5.77,j*3.12,1.345),(-side*3.14,j*3.01,.9),.53,'brushed')
            a.box((side*4.,.0,-.7),(1.912,8.122,13.73),'cream')
            a.pipe((side*4.,-.0,3.3),(side*4.,.0,5.1),.181,'red',34,8)
            a.frame()
            continue
        x=side*76.7
        # Outrigger pinned to a second cable saddle. The exposed cranks
        # and platforms are fully modelled across their backs.
        for z,y in ((244.8,-28.),(198.2,-28.),(189.9,-28.)):
            highPoint=z>241.
            a.pipe((x,y,z-1.37),(x,y,z+1.27),3.821 if highPoint else 3.143,'fog',21,16)
            a.pipe((x,y,z+.13),(x,y,z+.76),3.917 if highPoint else 3.41,'cream',21,16)
            if z<199. and z>196.:continue
            v=np.array((side*54.2,-33.,z-(3.2 if highPoint else 18.1)))
            for s in (-1,1):
                a.girder((x,y+s*1.88,z),v+[.0,s*1.24,.0],1.126,'shell',1.132)
                a.girder((x,y+s*1.88,z-.173),v+[.0,s*1.24,-1.56],.439,'brace',.417)
                if not highPoint:
                    a.girder((x,y+s*1.88,z),v+[.0,s*1.24,-12.7],.521,'metal')
                a.girder((side*68.,y+s*1.88,z),v+[0.,-s*1.24,.0],.294,'beam')
            for t in (.342,.763):
                p=np.array((x,y,z))*(1.-t)+v*t
                a.girder(p+[.0,-2.06,.0],p+[.0,2.06,.0],.53,'brushed')
        ints=[P(side*t,-depth) for t in [.731,.94,1.18]]
        shoulder=np.array((side*42.1,-30.75,207.6))
        knee=np.array((side*40.8,-28.91,166.1))
        foot=np.array((side*41.44,-28.41,163.3))
        a.girder(ints[0],shoulder,1.147,'brace',2.09)
        a.girder(shoulder,knee,1.453,'beam',2.26)
        a.girder(knee,foot,1.264,'brace',1.35)
        a.girder(ints[0],ints[2],.918,'brushed',1.042)
        a.girder(ints[2],np.array((side*59.,-30.,171.)),.564,'metal',.681)
        a.pipe(shoulder-NORTH*2.73,shoulder+NORTH*3.62,1.66,'shell',21,12)
        for j in range(3):
            vec=np.array((side*(68.88-3.*j),-34.,164.7))
            a.girder(vec,ints[j],.179,'metal')
            a.girder(vec+NORTH*8.,ints[j],.149,'beam')
            a.girder(vec,NORTH*3.+ints[j],.136,'metal')
        # Inboard service walkway, open outriggers and transverse bracing.
        a.truss(shoulder+[.0,.0,-1.11],ints[2]+[0.,0.,-1.11],UP*2.19,6,.271,'beam','brushed',double=True)
        a.girder(shoulder+[.0,2.44,.0],knee+[.0,2.44,.0],.336,'metal')
        a.girder(shoulder-[.0,1.47,.0],knee-[.0,1.47,.0],.166,'brushed')
        a.girder(shoulder,ints[1],.328,'metal')
        for i in range(7):
            level=shoulder+(knee-shoulder)*((i+.2)/7.)
            a.girder(level-NORTH*1.64,level+NORTH*2.66,.266,'brushed')
        for i in range(2):
            end=P(side*(.445+.111*i),depth,-chord)
            start=P(side*(.594+.108*i),depth+4.357,-chord+1.77)
            a.girder(start,end,1.02,'beam',.89)
            a.girder(P(side*(.594+.108*i),depth,-chord+1.77),start,.425,'metal')
            a.girder(P(side*(.594+.108*i),-depth,-chord+1.77),end,.519,'metal')
        # Boiler bands; the cross arm continues down into the station.
        for j,rx in enumerate([63.29,67.371,69.243,76.7]):
            r=(1.613,.862,1.192,2.16)[j]
            x=rx*side
            for z in (121.37,145.74,161.78,193.75,200.23,236.63,243.551):
                a.pipe((x,-28.,z-.617),(x,-28.,z+.836),r,'brushed',21,12)
                a.pipe((x,-28.,z-.458),(x,-28.,z+.234),r*1.119,'beam',21,12)
        for rx in [57.3,59.85,65.4,71.78]:
            a.pipe((side*rx,-35.67,113.),(side*rx,-35.67,247.),.103,'brushed',21,8)
            a.girder((side*rx,-35.67,245.),(side*76.,-28.,244.87),.291,'brushed',.39)
        a.girder((side*44.96,-21.41,171.),(side*61.421,-28.796,206.43),.448,'metal',.581)
        a.girder((side*44.96,-21.41,171.),(side*71.69,-28.796,183.61),.356,'metal',.539)
        a.girder((side*61.421,-28.796,206.43),(side*74.76,-28.796,199.612),1.047,'metal')
        a.girder((side*74.716,-30.062,104.627),(side*76.7,-28.,132.911),2.244,'beam',3.221)
        for f in (-1,1):
            a.girder((side*76.7,-28.+f*1.766,121.3),(side*60.36,-27.+f*2.122,160.68),.736,'metal',1.572)
            a.girder((side*76.7,-28.+f*1.766,121.3),(side*67.17,-27.+f*1.321,168.68),.448,'brace',.721)
            a.girder((side*62.71,-28.+f*1.021,178.846),(side*78.221,-27.+f*1.079,151.922),.489,'metal')
        # Outer pylon equipment pod at the cross arms.
        a.frame((side*61.278,-26.206,159.362),basis=np.diag([.91,.552,.866])@rot(-side*25.821))
        a.box((0.,0.,0.),(32.71,24.185,24.34),'roof',27)
        # Rounded tips and a maintenance platform wrap all the way around
        # the lower motor casing.
        for t in (-1,1):
            a.box((side*5.,t*12.467,1.069),(17.36,3.902,21.976),'beam',27)
            for q in range(6):
                x=side*(q*3.045-2.37)
                a.box((x,t*14.641,1.061),(.469,.416,21.68),'metal')
            a.pipe((-side*15.94,t*10.981,-11.86),(-side*15.94,t*10.981,12.027),1.894,'beam',21,12)
            a.box((-side*10.773,t*12.69,-1.13),(9.955,.483,20.72),'dark',27)
        a.guard((-side*17.284,-12.897,13.46),(-side*17.284,12.897,13.46),1.417,.099,step=1.717)
        a.box((-side*16.756,.0,-.107),(.671,21.571,23.463),'beam',27)
        for j in (-1,1):
            a.box((-side*17.167,5.383*j,.61),(.393,10.143,20.183),'roof',36)
            a.box((-side*17.391,10.366*j,.61),(.396,.572,21.012),'brace',21)
        a.box((.0,.0,-12.046),(32.72,24.278,.657),'beam',36)
        for q in range(5):
            a.box((0.,(q-2)*4.342,-12.358),(32.891,.636,.681),'beam',21)
        for z in (-10.83,-8.73,9.13,11.87):
            a.box((0.,0.,z),(33.965,25.779,.856),'beam')
            a.box((0.,0.,z+.411),(33.677,25.891,.171),'brushed')
        a.box((0.,0.,12.932),(34.47,26.32,.739),'metal')
        for j in range(-4,5):
            a.box((3.62*j,-12.338,0.),(.619,.724,21.393),'metal',21)
            a.box((3.62*j,4.142,-12.46),(.42,16.801,.48),'metal')
        for s in (-1,1):
            a.truss((-15.,11.861*s,-9.512),(15.,11.861*s,-9.512),(0.,0.,18.552),4,.619,'metal','beam',double=True)
            a.guard((-16.42,12.67*s,13.32),(16.42,12.67*s,13.32),1.333,.076,'brushed','ochre',2.84)
            a.guard((16.42*s,-12.67,13.32),(16.42*s,12.67,13.32),1.333,.076,'brushed','ochre',2.84)
        a.frame()
    return a


def build():
    a=Builder(794)
    arch(a,True)
    arch(a,False)
    a.save('arch')
if __name__=='__main__':build()

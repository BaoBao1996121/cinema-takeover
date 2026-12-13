"""Surveyed overhead spans and outriggers. Independent of the camera."""
from yard import Builder,rot,pi,cos,sin,np,unit,gain

def circle(angle,r,z):
    return np.array([r*cos(angle),r*sin(angle),z])

def crown():
    a=Builder()
    count=96
    radii=(139.3,146.)
    for i in range(count):
        t=i*2*pi/count
        u=(i+1)*2*pi/count
        L0=circle(t,139.3,-4.1)
        R0=circle(t,146.,-4.1)
        L1=circle(u,139.3,-4.1)
        R1=circle(u,146.,-4.1)
        UP=np.array([0.,0.,8.2])
        tint=gain('metal',a.rng.uniform(.85,1.18))
        for j,(P,Q) in enumerate(((L0,L1),(R0,R1))):
            a.girder(P,Q,.98,'brushed',1.11)
            a.girder(P+UP,Q+UP,.96,'metal',1.06)
            a.girder(P,P+UP,.61,'beam')
            a.girder(P,Q+UP,.61,tint)
            a.girder(Q,P+UP,.46,'beam')
        a.girder(L0,R0,.572,'metal')
        a.girder(L0,R1,.532,'beam')
        a.girder(L0+UP,R1+UP,.703,'beam')
        a.girder(L1+UP,R0+UP,.777,'metal')
        a.girder(L0-.243*UP,R0-.243*UP,.473,'metal')
        if i%4!=3:
            a.polygon([L0,R0,R1,L1],'beam' if i%3 else 'metal',25)
            a.polygon([L0+UP,R0+UP,R1+UP,L1+UP],'fog')
        a.girder(L0+[0,0,6.21],L1+[0,0,6.21],.227,'ochre')
        a.girder(R0+[0,0,1.38],R1+[0,0,1.38],.433,'cream')
        a.girder(R0+[0,0,5.41],R1+[0,0,5.41],.34,'blue')
        if i%4!=0 and i%4!=3:
            mid=.5*(L0+L1)
            a.girder(mid,L0+.28*(L1-L0),.29,'light',mat=23)
        if i%4:continue
        # Catwalks, lift collars, rails, articulated outer maintenance arms.
        a.frame(circle(t,142.7,0),i*360/count)
        major=i%12==0
        a.box((.3,0,0),(8.17,6.87,9.49),'brace')
        a.box((-2.611,.0,0),(3.61,4.71,9.91),'blue')
        a.box((0,-3.367,0),(8.04,.524,7.14),'fog')
        for s in (-1,1):
            a.box((.33,0,4.86*s),(8.97,7.86,.732),'shell')
            a.box((3.85,s*3.28,0.),(1.3,.83,11.17),'brushed')
        for s in (-1,1):
            a.girder((1.5,s*2.5,-2.68),(8.26,s*2.5,3.7),.661,'metal')
            a.girder((1.5,s*2.5,2.68),(8.26,s*2.5,-3.7),.661,'metal')
            a.girder((7.48,s*2.5,-3.6),(7.48,s*2.5,3.6),.571,'ochre')
        a.box((6.6,0,-2.41),(4.54,7.112,1.661),'beam')
        extent=25.84 if major else 19.1
        for y in (-1.475,1.475):
            a.truss((5.88,y,-3.63),(extent,y,-3.63),(0.,0.,2.83),4,.474,'metal','brushed')
            a.girder((5.,y,3.59),(extent-2.31,y,-1.188),.413,'beam')
        a.box((extent,.0,-2.48),(2.418,4.617,3.534),'fog')
        a.box((extent+1.36,.0,-2.96),(.581,4.83,2.447),'beam')
        a.box((extent,.0,-4.366),(1.817,2.63,.42),'red',34)
        if major:
            a.box((-5.72,.0,.0),(4.822,20.77,7.05),'beam')
            a.box((1.84,.0,-5.61),(17.772,21.36,1.433),'brushed')
            for d in (-7.277,7.277):
                a.pipe((.3,d,-12.24),(.3,d,11.37),3.056,'dark',20,14)
                a.pipe((.3,d,-8.86),(.3,d,8.96),3.637,'metal',20,14)
                for z in (-9.28,9.28):a.pipe((.3,d,z-.37),(.3,d,z+.37),3.24,'fog',20,14)
                a.truss((6.1,d,-5.33),(22.66,d,1.72),(0,0,4.304),3,.496,'beam','metal',double=True)
            a.girder((23.,-7.95,1.611),(23.,7.95,1.611),1.087,'fog')
        a.frame()
    return a

def collector():
    # Two concentric inspection walks on the braking level. Leave a clear
    # bore so that the cabin, its trailing shoes and the return ropes pass.
    a=Builder(817)
    for i in range(48):
        t=i*2*pi/48;u=(i+1)*2*pi/48
        for r,h in [(62.7,26.6),(96.8,18.2)]:
            color=gain('brace',.89+.08*cos(i*7.))
            for f in (-1,1):
                p=circle(t,r+f*2.312,h)
                q=circle(u,r+f*2.312,h)
                a.girder(p,q,1.37,color)
                a.girder(p+(.0,.0,4.64),q+(.0,.0,4.64),1.28,'brushed')
                a.girder(p,p+(.0,.0,4.64),.793,'beam')
                a.girder(p,q+(.0,.0,4.64),.77,'metal')
                a.girder(p,circle(t,r-f*2.312,h),1.116,'beam')
            a.polygon([circle(t,r-2.,h),circle(u,r-2.,h),circle(u,r+2.,h),circle(t,r+2.,h)],color)
            if i%2==0:
                a.frame(circle(t,r,h+2.26),i*360/48.)
                a.box((.0,.0,.0),(6.926,5.487,8.201),'beam',27)
                a.box((.0,.0,-3.117),(7.627,5.722,1.07),'brushed')
                a.box((.0,.0,-4.267),(4.251,3.439,.712),'metal',21)
                if i%4==0:a.box((.0,.0,-4.62),(2.131,.813,.184),'light',23)
                a.frame()
        if i%2:continue
        a.truss(circle(t,62.7,24.4),circle(t,141.6,1.3),(.0,.0,7.78),7,1.092,'metal','beam',double=True)
        a.girder(circle(t,95.9,17.),circle(t+.261799,140.,4.),.781,'brace')
        a.girder(circle(t,95.9,17.),circle(t-.261799,140.,4.),.763,'metal')
        if i%4==0:
            p=circle(t,61.1,25.7)
            a.pipe(p-[0.,0.,12.],p+[0.,0.,16.],1.318,'beam',21,10)
            a.pipe(p-[0.,0.,8.],p+[0.,0.,11.],2.729,'metal',21,10)
            a.girder(p-[0.,0.,8.],circle(t,94.,19.),.731,'brushed')
    return a

def make():
    crown().save('crown')
    collector().save('collector')
if __name__=='__main__':make()

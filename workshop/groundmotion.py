"""Analytic ground crew animation. Local forward is +Y. All poses use the movie clock."""
from math import sin,cos,tau,pi,exp,hypot,sqrt
from functools import lru_cache
import numpy as np
from kit import Kit
import gpu as gl
coal=(.032,.038,.037)
brass=(.34,.285,.104)
silver=(.33,.36,.32)
strap=(.076,.081,.066)
yellow=(.62,.36,.044)
linen=(.53,.55,.47)
palette=[linen,(.42,.459,.42),(.41,.44,.375),(.505,.535,.512),(.084,.12,.147),(.201,.233,.18),(.42,.49,.438),(.44,.42,.31)]
def smooth(x):
    x=min(1.,max(0.,x))
    return x*x*(3.-2.*x)
def window(t,a,b,w):
    return smooth((t-a)/w)*(1.-smooth((t-b)/w))

@lru_cache(maxsize=24)
def template(kind,lev):
    from meshbank import archive
    stored=archive().get(f"worker{kind}_{lev}")
    if stored is not None:return stored
    # Separate eased sections for reflected workwear, cap, boots and skin.
    chunks=[]
    cloth=palette[kind]
    skin=[(.29,.153,.088),(.37,.19,.112),(.24,.125,.076),(.33,.201,.117)][kind%4]
    dark=tuple(x*.62 for x in cloth)
    def part():
        nonlocal b
        chunks.append(b.arrays())
        b=Kit()
    b=Kit()
    def block(x,y,z,w,l,h,c,m=74):
        b.box(0,x,z,w,l,h,c,m,t=y)
    def shape(P,color,m=73,x=0.,y=0.,r=0.,num=0,face=False):
        n=num or [5,8,13][lev]
        cs=np.cos(np.arange(n)*tau/n);sn=np.sin(np.arange(n)*tau/n)
        V=[]
        for i,(z,w,h,*dy) in enumerate(P):
            offset=dy[0] if dy else 0.
            crease=1.+r*np.sin(np.arange(n)*3.3+i*3.14+kind*.05)
            V.append(np.stack((cs*w*crease+x,sn*h*crease+y+offset,np.full(n,z)),axis=1))
        V=np.asarray(V)
        if face:
            xx,yy,zz=V.transpose(2,0,1)
            def falloff(x,z,w,h):return np.exp(-((np.abs(xx)-x)/w)**2-((zz-z)/h)**2)
            yy+=np.clip(yy*12.,0.,1.)*(.008*falloff(.045,-.033,.024,.023)-.004*falloff(.036,-.003,.022,.011)+.004*falloff(.032,.011,.031,.015)-.002*falloff(.032,-.066,.01,.017)+.005*falloff(.014,-.072,.014,.016))
        N=np.cross(np.roll(V,-1,axis=1)-np.roll(V,1,axis=1),np.gradient(V,axis=0))
        if face:
            for _ in range(2):
                N[1:-1]=(N[1:-1]*3+N[2:]+N[:-2]+np.roll(N[1:-1],1,1)+np.roll(N[1:-1],-1,1))/7
        N/=np.maximum(1.e-6,np.linalg.norm(N,axis=2,keepdims=True))
        for i in range(1,len(P)):
            for j in range(n):
                ids=[i-1,i-1,i,i];js=[j-1,j,j,j-1]
                b.quad(V[ids,js],color,m,N[ids,js],[(j/n,P[i-1][0]),((j+1)/n,P[i-1][0]),((j+1)/n,P[i][0]),(j/n,P[i][0])])
    # Hip line to shoulder. Soft silhouettes at the shoulder cap and a gathered belt.
    chest=.235-.009*(kind%4)
    mid=[(.105,.17,.13),(.143,.165,.127),(.166,.179,.133),(.215,.162,.119)]
    shirt=[(-.093,.175,.134),(-.027,.198,.149),(.014,.186,.142)]+(mid if lev else [(.19,.17,.132)])+[(.36,chest,.145),(.456,chest,.121),(.513,.143,.096),(.532,.05,.065)]
    shape(shirt,cloth,r=.038)
    shape([(.441,.108,.082),(.502,.091,.079),(.552,.061,.067,.014),(.591,.059,.062,.023),(.655,.068,.068,.031)],skin,75)
    if lev:
        # Collar facing, stitched roll and the raised neck seam.
        shape([(.484,.12,.103),(.529,.108,.098),(.547,.099,.092),(.555,.082,.077)],dark,73,r=.016)
        shape([(.534,.107,.096),(.54,.105,.095)],cloth,73)
    shape([(.451,.118,.097),(.51,.11,.101),(.553,.096,.089)],dark,r=.021)
    if lev:
        shape([(.026,.194,.149),(.063,.194,.149)],strap,74)
        block(0,.154,.049,.079,.016,.041,silver)
        for s in (-1.,1.):
            block(s*.168,-.052,-.006,.062,.112,.117,strap)
            # Sloped chest flaps follow the shirt instead of boxy projecting pouches.
            b.beam((s*.036,.145,.353),(s*.14,.112,.374),.009,dark,73,.012)
            b.beam((s*.036,.143,.36),(s*.14,.111,.381),.014,cloth,73,.021)
            b.beam((s*.04,.141,.286),(s*.044,.144,.36),.003,dark,73,.004)

            b.beam((s*.043,.134,.402),(s*.127,.113,.404),.009,strap,74,.019)
            b.beam((s*.051,.139,.402),(s*.12,.12,.404),.005,silver,74,.004)
            b.beam((s*.09,-.021,.51),(s*.203,-.028,.466),.048,dark,73,.009)
            b.beam((s*.097,.023,.513),(s*.031,.141,.396),.029,dark,73,.012)
            if kind in (4,5,7):
                col=yellow if kind==7 else strap
                b.beam((s*.143,.137,.126),(s*.171,.107,.457),.059,col,73,.034)
                b.beam((s*.143,-.14,.11),(s*.17,-.10,.484),.065,col,73,.03)
                block(0,-.146,.273,.314,.102,.281,col,73)
                block(0,-.201,.34,.253,.013,.035,silver)
        block(0,.139,.23,.013,.015,.336,dark)
        if lev==2:
            for j in range(6):
                block(0,.152,.131+j*.047,.007,.009,.007,coal)
            for s in [-1.,1.]:
                b.beam((s*.08,-.115,.471),(s*.15,-.143,.328),.007,dark)
    part()
    # Sculpt cheek planes, jaw, nose and eye sockets from a neutral head section.
    if lev==2:
        rings=[(-.122,.014,.018,.068),(-.117,.034,.037,.059),(-.11,.044,.05,.052),
               (-.1,.052,.06,.041),(-.094,.059,.068,.031),(-.087,.064,.075,.027),
               (-.077,.069,.082,.023),(-.068,.071,.087,.019),(-.059,.073,.091,.014),
               (-.049,.076,.095,.010),(-.039,.078,.098,.007),(-.031,.079,.099,.006),
               (-.021,.081,.099,.005),(-.012,.081,.099,.004),(.001,.081,.102,.002),
               (.012,.081,.106,.002),(.023,.083,.105),(.055,.085,.105),(.089,.075,.083),(.099,.021,.034)]
        shape(rings,skin,75,num=40,face=True)
    else:
        shape([(-.118,.028,.036,.058),(-.108,.048,.059,.046),(-.091,.059,.075,.026),(-.076,.069,.091,.014),(-.038,.08,.099,.005),(.023,.083,.105),(.084,.071,.078),(.097,.028,.033)],skin,75)
    if lev:
        # Model the nose bridge and tip down to the nostril shadows.
        lip=tuple(x*y for x,y in zip(skin,(.87,.63,.73)))
        shade=tuple(x*.36 for x in skin)
        hair=(.011,.009,.007)
        shape([(-.058,.003,.004,.109),(-.055,.009,.011,.111),(-.049,.014,.019,.112),(-.043,.012,.022,.111),(-.036,.011,.019,.109),(-.018,.01,.015,.105),(.009,.011,.011,.104)],skin,75,num=10)
        shape([(-.086,.009,.004),(-.081,.017,.005),(-.077,.022,.006),(-.074,.025,.007),(-.07,.019,.005),(-.068,.009,.004)],lip,75,y=.106,num=12)
        shape([(-.079,.003,.002),(-.077,.017,.003),(-.074,.024,.003),(-.072,.017,.001)],shade,75,y=.111,num=12)
        shape([(-.088,.059,.035),(-.071,.071,.058),(-.015,.084,.077),(.039,.086,.089)],hair,74,y=-.032)
        for side in [-1,1]:
            def local(rings,x,y,col,m=75,num=8):
                shape(rings,col,m,x=x*side,y=y,num=num)
            local([(-.055,.004,.004),(-.049,.008,.011),(-.04,.004,.005)],.012,.112,skin)
            local([(-.055,.004,.002),(-.053,.005,.004),(-.05,.003,.003)],.011,.118,shade)
            local([(-.054,.004,.008),(-.044,.01,.014),(-.015,.014,.021),(.006,.014,.018),(.013,.005,.01)],.084,-.007,skin)
            local([(-.033,.002,.007),(-.01,.006,.009),(.013,.009,.018),(.043,.008,.019)],.08,.028,hair,74)
            local([(-.045,.007,.013),(-.036,.014,.018),(-.007,.014,.019),(.002,.008,.011)],.096,-.008,coal,74)
            local([(-.034,.007,.01),(-.027,.01,.012),(-.011,.008,.012)],.103,-.009,strap,74)
            if kind not in (1,6):b.beam((side*.093,-.004,.002),(side*.075,.084,.001),.008,hair,74,.008)
            if kind not in (1,6):b.beam((side*.078,.068,.009),(side*.071,.093,.009),.011,strap,74,.009)
            if lev==2:
                for j in range(3):
                    b.beam((side*.109,-.013,-.018-.003*j),(side*.109,-.004,-.018-.003*j),.001,silver)
                b.beam((.105*side,-.011,-.032),(.084*side,-.065,-.087),.003,coal)
            if kind in (1,6):
                # Eyebrows follow the supraorbital ridge. Tear lines sit inside the lower lid.
                for A,B in [((.014,.111,.007),(.042,.103,.013)),((.042,.103,.013),(.058,.089,.009))]:
                    b.beam((side*A[0],*A[1:]),(side*B[0],*B[1:]),.004,hair,74,.006)
                local([(-.009,.008,.004),(-.005,.017,.007),(-.001,.018,.007),(.004,.011,.004)],.034,.096,(.27,.215,.175))
                local([(-.009,.002,.001),(-.004,.006,.003),(.002,.006,.003),(.004,.002,.002)],.032,.105,(.023,.014,.008),74)
                b.beam((side*.018,.104,-.002),(side*.04,.103,.002),.0025,hair)
                b.beam((side*.04,.103,.002),(side*.055,.09,-.001),.0025,hair)
                b.beam((side*.032,.105,-.002),(side*.034,.105,-.001),.0025,(.81,.77,.68))
                continue
            # A curved wraparound lens with a bevelled rim and temple hinge.
            def visor(u,w):
                dx=(u-.5)*2
                X=.009+.067*u
                Y=.125-.039*u*u+.0037*(1.-w*w)
                Z=.001+.003*u+w*(.022-.006*abs(dx)**4)-.005*(1.-w)
                return (X*side,Y,Z)
            for j in range(8):
                u=j*.125;v=u+.125
                for lo,hi in [(-1,-.36),(-.36,.51),(.51,1)]:
                    pts=[visor(u,lo),visor(v,lo),visor(v,hi),visor(u,hi)]
                    ns=[(side*.811*x,1.,y*.34-.16) for x,y in [(u,lo),(v,lo),(v,hi),(u,hi)]]
                    b.quad(pts,(.166,.079,.021) if kind==4 else (.013,.017,.015),76,ns,[(u,lo),(v,lo),(v,hi),(u,hi)])
                b.beam(visor(u,-1),visor(v,-1),.0026,hair,74)
                b.beam(visor(u,1),visor(v,1),.0045,hair,74)
            b.beam(visor(1.,-.96),visor(1.,1.),.005,coal)
        if kind not in (1,6):b.beam((-.015,.126,.009),(.015,.126,.009),.004,coal,74,.006)
        if kind in (2,3,6,7):
            # Dust respirators, folded fabric edges and elastic ear loops.
            fit=(.21,.28,.32) if kind==3 else dark if kind!=7 else strap
            shape([(-.125,.031,.039,.061),(-.111,.055,.055,.057),(-.084,.072,.078,.049),(-.078,.074,.076,.049),(-.066,.077,.082,.049),(-.057,.078,.079,.05),(-.042,.077,.081,.052),(-.031,.072,.073,.06)],fit,73)
            for side in [-1.,1.]:
                for z in [-.092,-.043]:
                    b.beam((side*.067,.069,z),(side*.089,-.017,.005),.004,fit)
            b.beam((-.046,.119,-.037),(0,.139,-.027),.006,strap)
            b.beam((.046,.119,-.037),(0,.139,-.027),.006,strap)

    if kind in (1,6):
        shape([(.025,.087,.102,-.003),(.042,.091,.111),(.070,.093,.109),(.093,.085,.099),(.111,.069,.083),(.123,.041,.06),(.129,.004,.008)],coal,74,r=.032,num=38 if lev==2 else 14)
        if lev==2:
            # Broken hairline and irregular locks along the temples.
            for j in range(52):
                a=tau*j/52.
                tip=.028+.019*sin(a*3.1)+.008*sin(a*14.)-.023*abs(cos(a))
                root=(.086*cos(a),.108*sin(a),.061+.004*cos(j*.49))
                end=(.088*cos(a-.034),.105*sin(a-.034),tip)
                b.beam(root,end,.011+.003*sin(j*4.),(.017,.013,.009),74,.0041)
    elif kind==4:
        # A low-profile ramp headset with a moulded crown, damping seal and visor.
        shell=(.182,.206,.199)
        trim=(.046,.052,.051)
        size=24 if lev==2 else 14 if lev else 8
        shape([(.014,.095,.117,-.009),(.023,.104,.125,-.007),(.048,.102,.127,-.008),
               (.083,.096,.122,-.01),(.112,.08,.104,-.014),(.133,.058,.078,-.016),
               (.145,.031,.043,-.017),(.149,.001,.001,-.017)],shell,74,num=size)
        shape([(.009,.09,.113,-.007),(.012,.101,.128,-.007),(.023,.105,.128,-.007),(.028,.104,.125,-.007)],trim,74,num=size)
        if lev:
            shape([(.018,.089,.073,.08),(.023,.095,.077,.079),(.029,.09,.073,.075)],trim,74,num=18)
            shape([(.023,.094,.076,.079),(.028,.092,.076,.078)],shell,74,num=18)
            block(0,.119,.053,.06,.007,.024,trim)
            block(0,.123,.055,.047,.002,.008,(.69,.61,.326))
            for side in (-1,1):
                # Ear cup with a recessed centre, sprung yoke and a chin strap.
                shape([(-.077,.007,.019),(-.068,.023,.036),(-.046,.029,.048),
                       (.009,.029,.046),(.028,.021,.028),(.032,.003,.009)],trim,74,x=.099*side,y=-.006)
                shape([(-.064,.006,.021),(-.049,.017,.037),(-.008,.017,.038),
                       (.008,.013,.033),(.017,.003,.018)],(.385,.182,.033),74,x=.119*side,y=-.007)
                block(side*.136,-.008,-.025,.005,.056,.035,coal)
                for j in range(3):block(side*.139,-.01,-.015-.009*j,.003,.034,.003,silver)
                for front in (-1,1):
                    b.beam((side*.102,.023*front,.045),(side*.137,.031*front,-.019),.005,trim)
                b.beam((side*.093,.015,-.026),(side*.051,.054,-.116),.014,strap,74,.011)
                b.beam((side*.051,.054,-.116),(0,.075,-.126),.014,strap,74,.011)
                b.beam((side*.084,.047,.077),(side*.087,-.058,.079),.012,(.66,.65,.54),74,.011)
            b.beam((-.131,.014,-.035),(-.097,.107,-.068),.005,coal)
            b.beam((-.097,.107,-.068),(-.038,.143,-.074),.005,coal)
            shape([(-.087,.009,.006),(-.083,.017,.01),(-.068,.017,.01),(-.064,.009,.006)],trim,74,x=-.032,y=.145)
    elif kind==5:
        # Composite crown, rear dial, retention webbing and a narrow brow band.
        shape([(-.028,.098,.095,-.047),(-.01,.113,.116,-.028),(.019,.116,.14,-.018),
               (.05,.112,.135,-.014),(.092,.103,.128,-.015),(.124,.078,.105,-.018),
               (.145,.05,.076,-.013),(.157,.003,.003)],cloth,74,num=22 if lev else 8)
        shape([(-.032,.101,.091,-.052),(-.023,.106,.094,-.049),(-.012,.112,.11,-.03)],strap,74)
        shape([(.009,.115,.143,-.014),(.017,.117,.144,-.014)],coal,74)
        if lev:
            block(0,-.147,.012,.089,.016,.023,coal)
            for side in (-1,1):
                shape([(-.069,.009,.014),(-.053,.021,.03),(-.013,.023,.038),(.011,.019,.036),(.022,.008,.017)],coal,74,x=side*.102,y=-.012)
                block(side*.122,-.01,-.024,.008,.047,.045,strap)
                block(side*.113,.012,.042,.007,.079,.019,dark)
                b.beam((side*.092,.017,-.012),(side*.045,.05,-.112),.012,strap)
                b.beam((side*.045,.05,-.112),(0,.073,-.122),.012,strap)
                b.beam((side*.075,.085,.066),(side*.091,.038,.074),.009,silver,74,.011)
    else:
        shape([(.024,.093,.115),(.035,.096,.114),(.058,.094,.115),(.087,.096,.112),(.099,.089,.106),(.111,.064,.078),(.116,.004,.006)],cloth,73,r=.016)
        shape([(.02,.092,.075),(.026,.093,.077)],dark,73,y=.101)
        if lev:
            shape([(.026,.094,.115),(.033,.094,.115)],dark,73)
            for i in [-1.,1.]:
                b.beam((i*.08,.056,.038),(i*.075,.07,.093),.003,dark)
                b.beam((i*.065,.153,.026),(i*.026,.175,.026),.002,cloth)
                block(i*.095,.007,.066,.006,.009,.01,strap)
        if lev:block(0,.114,.065,.049,.009,.024,strap)
    part()
    for s in (-1,1):
        # Arm segment runs along local -Z.
        shape([(-.354,.002,.002),(-.343,.038,.037),(-.323,.058,.058),(-.293,.073,.073),(-.257,.064,.065),(-.231,.077,.078),(-.219,.069,.067),(-.204,.076,.079),(-.145,.076,.08),(-.062,.087,.09),(.019,.079,.082),(.048,.064,.064),(.068,.038,.047),(.079,.002,.002)],cloth,r=.081)
        if lev:
            block(s*.067,.001,-.144,.023,.109,.101,dark,73)
            for j,c in enumerate(((.45,.085,.026),(.029,.11,.19),(.68,.72,.66))):
                block(s*.084,.001,-.124+j*.019,.007,.072,.019,c)
            b.beam((s*.079,-.059,-.021),(s*.078,-.056,-.227),.005,dark)
        part()
        # Rounded elbow gusset bridges the two rigid sleeve sections at full flex.
        shape([(-.091,.052,.054),(-.072,.068,.072),(-.036,.076,.077),
               (.002,.073,.073),(.03,.064,.064),(.055,.038,.039),(.063,.002,.003)],cloth,r=.036)
        sleeve=skin if kind in (1,7) else cloth
        shape([(-.258,.041,.04),(-.219,.053,.055),(-.198,.049,.051),(-.18,.057,.06),(-.168,.051,.054),(-.12,.062,.067),(-.046,.069,.071),(.011,.052,.057)],sleeve,75 if sleeve==skin else 73,r=.052)
        if lev:shape([(-.126,.075,.073),(-.108,.07,.077),(-.072,.076,.08),(-.048,.069,.076)],dark,73,r=.054)
        hand=coal if kind in (4,5) else skin
        shape([(-.333,.026,.013),(-.318,.041,.023),(-.302,.043,.026),(-.28,.039,.028),(-.251,.035,.033)],hand,74 if kind in (4,5) else 75)
        if lev and kind in (4,5):
            shape([(-.319,.034,.013),(-.308,.04,.016),(-.292,.035,.017),(-.284,.029,.012)],strap,74,y=-.014)
            for j in range(4):block((j-1.5)*.017,-.027,-.312,.013,.009,.018,coal)
        if lev:
            shape([(-.27,.045,.046),(-.238,.045,.047)],strap,74)
            shape([(-.334,.004,.007,.012),(-.321,.011,.013,.007),(-.305,.013,.014),(-.287,.009,.011,-.006)],hand,75,x=-s*.034,y=.016,num=7)
        if not lev:shape([(-.378,.029,.016,.016),(-.315,.04,.017)],hand,75)
        for j in range(4 if lev else 0):
            r=(.0108,.0104,.0095,.0086)[j]
            z=(-.379,-.384,-.377,-.365)[j]
            x=(j-1.5)*.019*s
            shape([(z,.004,.005,.026),(z+.008,r*.82,r*.81,.021),(z+.016,r*.87,r*.92,.012),(z+.031,r,r,.005),(-.321,r*1.06,r*1.1),(-.31,r*.97,r*.97)],hand,75,x=x,num=7 if lev==2 else 4)
            if lev==2:shape([(z+.003,.003,.002,.018),(z+.009,.006,.003,.013),(z+.015,.005,.003,.004)],tuple(v*1.27 for v in hand),75,x=x,num=5)
        part()
        shape([(-.463,.074,.08),(-.393,.086,.086),(-.335,.077,.078),(-.159,.099,.103),(-.087,.097,.104),(.041,.093,.095)],cloth,r=.059)
        if lev:
            block(.089*s,0,-.19,.032,.137,.164,dark,73)
            block(.11*s,.001,-.146,.016,.15,.034,cloth,73)
        part()
        shape([(-.35,.078,.083),(-.301,.078,.073),(-.261,.069,.063),(-.181,.073,.074),(-.082,.083,.077),(.032,.07,.068)],cloth,r=.085)
        shape([(-.448,.059,.058),(-.28,.069,.067)],strap,74)
        if lev:shape([(-.322,.079,.076),(-.302,.072,.077),(-.27,.078,.076)],dark,r=.06)
        part()
        shape([(-.075,.062,.139,.046),(-.056,.064,.143,.045),(-.008,.064,.123,.031),(.052,.056,.068,-.007)],coal,74)
        if lev:
            block(0,.048,-.075,.118,.237,.019,strap)
            for j in range(3):
                block(0,.082-.016*j,.012+.016*j,.085,.012,.011,dark)
        part()
    return chunks

def axis(pitch,yaw=0.,lean=0.):
    c,s=cos(pitch),sin(pitch);a,b=cos(yaw),sin(yaw);v,w=cos(lean),sin(lean)
    return np.array(((a*v,-b*c+a*w*s,b*s+a*w*c),(b*v,a*c+b*w*s,-a*s+b*w*c),(-w,v*s,v*c)),'f')
def segment(p,q,length):
    dx,dy,dz=p[0]-q[0],p[1]-q[1],p[2]-q[2]
    m=max(.0001,hypot(dy,dz));l=hypot(dx,m)
    return np.array(((m/l,0,dx/length),(-dx*dy/(m*l),dz/m,dy/length),(-dx*dz/(m*l),-dy/m,dz/length)),'f')
def keypose(t,index,moving,dist,brace,watch):
    phase=t*2.31+.873*index
    scale=.96+.069*(.5+.5*sin(index*2.477))
    stride=1.93+.19*sin(3.51*index)
    cycle=dist/stride+.375*index
    step=tau*cycle
    heel=sin(2*step-.48)
    z=.862-.275*brace-moving*(.059+.036*heel)+.006*sin(phase)
    lean=.097+.57*brace+.239*moving+.037*sin(phase)+.048*moving*cos(2*step)
    twist=.18*moving*cos(step+.12)+.12*sin(.62*phase)+.235*brace*(-1)**index
    shoulder=.034*sin(phase*1.73)+.065*moving*sin(step-.44)+.169*brace*(-1)**index
    if index==34:
        shoulder-=.31*brace
        twist-=.76*brace
        lean+=.22*brace
        z-=.088*brace
    hip=np.array((.014*sin(phase)+.039*moving*cos(step),-.094*brace,z),'f')
    R=axis(-lean,twist,shoulder)
    joints=[(hip,R)]
    glance=watch*(-1 if index%2 else 1)
    if index==38:glance+=.77*window(t,1292.96,1293.485,.227)
    if index==32:glance*=.68*sin(2.32*(t-1291.52)+.46)
    head=hip+R@np.array((0.,.036,.674),'f')
    joints.append((head,axis(.093+.181*watch-.356*brace-.246*moving+.063*sin(phase*.65),.92*glance+.31*sin(.77*phase)+.05*cos(phase*2.21),shoulder*.62)))
    for s in (-1,1):
        p=(cycle+(.5 if s<0 else 0.))%1.
        arm=sin(tau*(p-.17))*.98*moving-.084-.043*sin(phase)*s
        sh=hip+R@np.array((s*.188,.01+.034*moving*cos(tau*p),.439+.014*sin(tau*p+.36)*moving+.008*s*sin(phase)),'f')
        shield=brace*(.62+.38*(s*(-1)**index>0))
        if index==34:shield=brace*(.27 if s>0 else 1.)
        beta=arm*(1.-shield)+1.42*shield+.116*sin(1.46*phase+s)+.146*s*watch
        if index==32 and s==1:beta+=1.19*window(t,1291.46,1292.193,.266)+.50*window(t,1296.62,1297.6,.47)
        elbow=sh+np.array((s*(.056+.122*shield),.288*sin(beta),-.288*cos(beta)),'f')
        bend=beta+.36+.89*moving+.16*sin(phase)+.66*shield+.169*(1.+s)*watch
        hand=elbow+np.array((-s*(.052+.169*shield),.286*sin(bend),-.286*cos(bend)),'f')
        joints.extend(((sh,segment(sh,elbow,.298)),(elbow,segment(elbow,hand,.287))))
        u=max(0.,(p-.329)/.671)
        height=sin(pi*u)
        y=(.1645-p)*stride/scale if p<.329 else -(.1645*stride/scale)*cos(pi*u)-.221*sin(tau*u)
        leg=hip+np.array((s*.093,0.,0.),'f')
        ankle=np.array((s*(.127+.051*brace),moving*y+(1.-moving)*s*(.084+.112*brace),.086+moving*(.276*height*height+.085*max(0.,sin(tau*u)))),'f')
        length=hypot(ankle[1]-hip[1],z-ankle[2]);h=sqrt(max(0.,.426**2-.25*length*length))/max(length,.001)
        knee=(ankle+leg)*.5+np.array((s*.022,(z-ankle[2])*h,(ankle[1]-hip[1])*h),'f')
        joints.extend(((leg,segment(leg,knee,.426)),(knee,segment(knee,ankle,.426)),(ankle,axis(moving*(-.896*height*(1.-u)+.129*sin(tau*u)),-.11*s))))
    return scale,joints

def pose_for(i,dt):
    delay=.52+.29*sin(i*2.74)+.19*(i%4)+.4*cos(i*.33)
    delay+=.51*(i%5==2)
    if i in (42,43,44):delay=.278+.064*(i%3)
    if i==37:delay=-.14
    if i==41:delay=.51
    if i in (38,39,40):delay=.27+.12*(i%3)
    start=dt-delay
    boost=.54+.064*(i%6)
    v=2.5+.67*(.5+.5*sin(2.27*i))+.73*(i%4==0)
    w=min(1.,max(0.,start/boost))
    dist=(max(0.,start-boost)+.5*boost*min(1.,max(0.,start/boost))**2)*v
    brace=window(start,-.44,-.15,.32)+window(dt,2.486+.076*(i%4),2.96+.2*(i%3),.27)*.81
    glance=window(start,-2.34,-.26,.4)+window(start,1.2+.27*(i%8),1.65+.27*(i%8),.38)
    if i in (32,33,34):
        w=0.;dist=0.
        brace=.72*window(dt,.07,.78,.32)+.96*window(dt,2.013+.084*(i%3),4.36,.42)+.34*window(dt,5.29,6.51,.47)
        glance=.76*window(dt,-2.92,.23,.56)+window(dt,1.09,2.83,.34)+.87*window(dt,4.81,7.1,.58)
    return w,dist,min(1.,brace),min(1.,glance)

def throw(a,draw,t,z,eye,idx,x,y,yaw,dt,kind=None):
    d=hypot(x-eye[0],y-463.-eye[1])
    if d>119:return
    lev=2 if d<7.2 else 1 if d<14.3 else 0
    if kind is None:kind=idx%8
    key=(idx,81,lev)
    if key not in a.actors:
        from rig import Actor
        data=template(kind,lev)
        if kind==4 and idx!=38:
            # Uniform colours are fixed per character. Bake once, leave the shared template intact.
            data=[raw.copy() for raw in data]
            for j,chunk in enumerate(data):
                dye=chunk[:,6:9]
                dye[chunk[:,9]==73]*=(.83,1.09,.91) if idx%3 else (1.28,1.16,.86)
                if j==1:
                    paint=(chunk[:,9]==74)&(dye[:,0]>.18)&(dye[:,0]<.19)
                    dye[paint]=(.48,.44,.315) if idx%3 else (.095,.134,.164)
        a.actors[key]=Actor(data)
    if a.last.get(key)!=t:
        scale,joints=keypose(t,idx,*pose_for(idx,dt))
        actor=a.actors[key]
        offsets,matrices=zip(*joints)
        actor.pose(matrices,np.array(offsets)*scale,scale)
        if lev==2:
            blink=max(0.,1.-abs(((t-1293.244+.027*(idx-38)+1.26)%2.52)-1.26)/.069)
            actor.face=(blink,.0038+.0036*sin(12.*t+idx),.0019*sin(6.8*t+idx),1.)
            def bend(j):return .5-.5*float(matrices[j-1][:,2]@matrices[j][:,2])
            actor.glove=(bend(3),bend(8),.16*sin(t*5.1+idx),0.)
        a.last[key]=t
    draw(a.actors[key],(x,y-463,z+.005),yaw)

def evacuation(a,draw,t,z,eye,dt):
    # Actors leave from both sides. Keep clear of the stationary tow trucks.
    for i in range(32):
        row=i//8;k=i%8
        move,progress,brace,watch=pose_for(i,dt)
        side=1 if row in (0,2) else -1
        x=-27.6+7.28*k+3.13*sin(i*2.18)+.47*row+side*progress
        y=(-59.21,-62.74,-65.44,-67.89)[row]+.434*sin(i*2.142)+.267*sin(progress*.26+i)
        if row<2:
            by=sum(exp(-.11*(x-j)**2) for j in (-51.,-.13,17.))
            y+=(2.47 if row==0 else -1.41)*by
        if abs(x)>73:continue
        facing=-side*pi*.5+(1.-move)*(.71*sin(i*1.931)+.21*watch)+.06*sin(t*3.7+i)
        throw(a,draw,t,z,eye,i,x,y,facing,dt)
    # Different arrival cues for the foreman, spotter and mechanic beside the cart.
    turn=smooth((dt+.51)/.65)
    slip=window(dt,1.52,4.3,.83)
    throw(a,draw,t,z,eye,32,2.14-.44*turn+.27*slip,-61.11-.79*turn-.36*slip,2.28+1.77*turn-1.19*window(dt,5.17,6.8,.64),dt,0)
    throw(a,draw,t,z,eye,33,-2.36,-61.51,2.97-1.47*turn+.47*sin(dt*1.22),dt,4)
    throw(a,draw,t,z,eye,34,4.279+.34*slip,-60.41-.64*slip,3.17+.81*turn+.41*slip-.61*window(dt,2.17,5.34,.49),dt,2)
    for i,xx,yy,ang,k in [(35,24.8,-64.25,1.54,0),(36,18.93,-62.571,1.592,1),(37,26.7,-65.864,1.42,2),(38,8.79,-66.52,2.93,4),(39,7.12,-65.89,2.825,3),(40,6.27,-66.2,2.85,0),(41,4.86,-63.56,2.63,0),(42,9.33,-66.24,3.07,3),(43,9.6,-65.7,3.22,2),(44,4.81,-63.73,3.67,7)]:
        _,dist,_,_=pose_for(i,dt)
        throw(a,draw,t,z,eye,i,xx-dist*sin(ang),yy+dist*cos(ang),ang,dt,k)

def shader(source):
    code=r"""
    if(mat>=73. && mat<=76.){
        float sunlit=shade(n);
        float wash=sat(.35+n.z*.52-.17*n.y);
        // Rest coordinates keep the fabric weave pinned to the moving sleeves.
        vec3 rest=vec3(cos(uv.x*6.2831853)*.104,sin(uv.x*6.2831853)*.104,uv.y);
        float grain=n3(rest*87.);
        float cloth=fb((rest.xz+.37*rest.yz)*vec2(76.,89.));
        float stone=floor(n3(floor(rest*82.)*.263)*5.)*.2;
        vec3 direct=vec3(.76,.722,.62)*lit*sunlit;
        vec3 soft=mix(vec3(.18,.195,.146),vec3(.48,.564,.562),wash);
        vec3 dye=color;
        if(mat==73.){
            float fleck=.56+.755*stone+.39*(cloth-.45);
            float wrinkle=sin(rest.z*176.+5.*n3(rest*23.));
            dye*=mix(.86,fleck+.088*wrinkle,1.-smoothstep(4.,22.,depth));
        }
        if(mat==75.){soft+=vec3(.094,.059,.052);dye*=.91+.12*grain;}
        c=dye*(direct+soft)*(.88+.22*grain);
        if(mat==75.){
            float beard=(1.-smoothstep(-.073,-.046,uv.y))*smoothstep(-.13,-.1,uv.y);
            float brim=1.-smoothstep(-.06,.012,uv.y);
            c*=.86+.11*wash+.16*sunlit*lit;
            c*=mix(.85,1.,brim)*mix(1.,.72+.25*grain,beard);
            c=mix(c,color*vec3(.655,.544,.504),.24);
            float subsurface=.58*smoothstep(-.48,.18,dot(n,sun))+.42*sat(n.z+.4);
            c*=vec3(1.,.947,.91)*(.84+.26*subsurface);
            c+=color*vec3(.132,.048,.033)*pow(1.-sat(dot(n,v)),2.7);
        }
        if(mat==74. && color.r<.033){
            float locks=.63*n3(loc*223.)+.37*n3(loc*vec3(189.,208.,29.));
            c*=.72+.54*locks;
            c+=vec3(.071,.058,.041)*sq(locks)*pow(1.-sat(dot(n,v)),1.74);
        }
        if(mat==75.){
            c+=vec3(.031,.016,.011)*pow(max(0.,dot(reflect(-v,n),sun)),17.)*sunlit;
        }
        if(mat==73.)c*=.79+.20*wash+.11*smoothstep(.02,.29,abs(loc.x));
        if(mat==76.){
            vec3 r=reflect(-v,n);
            float sky=smoothstep(-.05,.21,r.z);
            float slit=exp(-abs(r.z-.087)*73.);
            c=vec3(.003,.006,.007)+vec3(.037,.061,.064)*sky+.09*pow(fres,3.);
            c+=vec3(.31,.32,.28)*slit*(.32+.68*step(.24,fract(r.x*6.)));
            if(color.r>.1){
                c=c*vec3(1.19,.72,.44)+color*(.129+.079*wash);
                c+=vec3(.061,.038,.017)*smoothstep(.42,.93,uv.y);
            }
            c+=vec3(1.,.85,.75)*pow(sat(dot(r,sun)),71.);
        }
        c+=(eventGlow(fx0)+eventGlow(fx1)+eventGlow(fx2)+eventGlow(fx3))*(.046+.35*c);
        c+=vec3(.081,.095,.092)*pow(fres,3.3)*wash;
    }
    """
    return source.replace("result=vec4(c,depth);",code+"\n    result=vec4(c,depth);")

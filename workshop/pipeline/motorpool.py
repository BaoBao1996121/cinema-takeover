"""Small service vehicles for terminal 02. Local forward is -Y.
Wheel pivots are separate joints and retain the same rest space as the body.
Every body/door/wheel is visible from either side, including behind the booth.
"""
from yard import PATH,Builder,rot,pi,cos,sin,np,unit,gain,shift
from quay_labels import plaque,label
PAINT=40
BAND=41
ALLOY=42
GLASS=43
TYRE=44
LIGHT=46
AXIS=np.array((1.,0.,0.))
def wheels(a,axles,radius,gauge,wide,detail=True):
    for j,y in enumerate(axles):
        joint=(j+1)*100
        R=radius
        for s in (-1,1):
            x=s*gauge*.5
            p=np.array([x,y,R])
            outward=s*AXIS
            color=TYRE+joint
            a.pipe(p-outward*.5*wide,p+outward*.49*wide,R,'rubber',color,16)
            a.pipe(p+outward*.36*wide,p+outward*.55*wide,R*.937,'242729',color,16,r2=R*.841)
            a.pipe(p+outward*.49*wide,p+outward*.61*wide,R*.59,'3E4344',joint+42,12,r2=R*.512)
            a.pipe(p+outward*.56*wide,p+outward*.692*wide,R*.426,'94968C',joint+42,12,r2=R*.383)
            a.pipe(p+outward*.68*wide,p+outward*.793*wide,R*.234,'beam',joint+42,10)
            if detail:
                for t in np.arange(6)*pi/3:
                    pt=p+[.0,R*cos(t)*.304,R*sin(t)*.304]
                    a.pipe(pt+outward*.685*wide,pt+outward*.742*wide,R*.061,'brushed',joint+42,5)
                    gr=np.array([.0,R*cos(t)*.747,R*sin(t)*.747])
                    b=np.array([.0,-R*sin(t),R*cos(t)])
                    a.girder(p+gr+outward*.547*wide-b*.05,p+gr+outward*.556*wide+b*.05,R*.086,'roof',R*.063,TYRE+joint)
            a.pipe((-x,y,R),(x,y,R),R*.34,'beam',TYRE,7) if s==1 else None
            a.box((x*.91,y,R*2.11),(wide*1.72,R*2.46,R*.162),'metal',ALLOY)
            for sign in (-1,1):
                a.girder((x*.966,y+R*1.449*sign,R*1.569),(x*.966,y+R*1.129*sign,R*2.104),wide*1.43,'beam',R*.166,ALLOY)
def chassis(a,width,l,r):
    a.box((0.,0.,r+.032),(.576*width,l*.935,.139),'rubber',TYRE)
    a.box((0.,0.,r*2.067),(.882*width,l*.986,.118),'metal',ALLOY)
    for s in (-1,1):
        a.box((.324*s*width,.0,r+.005),(.041,l*.902,.131),'dark',ALLOY)
        a.box((0.,.493*l*s,1.41*r),(1.024*width,.063,.101),'beam',TYRE)
        for p in (-1,1):
            a.box((p*.369*width,.513*l*s,1.45*r),(.082,.023,.031),'ochre' if s>0 else 'light',23 if s<0 else ALLOY)
def cab(a,y,w,ys,z,t,roof=True,tilt=.114,rig=True):
    # Wrapped windshield, inset grille, door seams and exterior mirrors.
    top=z+t;lo=z+t*.362;hi=top-.061
    a.box((.0,y,z+.194*t),(w,ys,.407*t),'fog',PAINT)
    a.box((.0,y+.5*tilt,z+t*.635),(w*.888,ys-tilt-.039,t*.568),'0B1920',GLASS)
    a.box((.0,y+tilt*.378,top-.042),(w*1.026,ys-tilt+.074,.091),'cream',PAINT)
    front=y-.5*ys
    a.polygon([(-w*.46,front-.008,lo),(w*.46,front-.008,lo),(w*.46,front+tilt,hi),(-w*.46,front+tilt,hi)],'15313B',GLASS)
    a.box((.0,front-.018,z+.191*t),(w*.512,.043,t*.319),'111B1C',TYRE)
    for i in range(4):
        a.box((.0,front-.041,z+t*(.072+.066*i)),(w*.461,.014,.014),'brace',ALLOY)
    a.box((.0,front-.054,z+.171*t),(.058,.014,.067),'fog',ALLOY)
    for side in (-1,1):
        e=w*.463*side
        a.polygon([(e,front,lo),(e,front+ys,lo),(e,front+ys,hi),(e,front+tilt,hi)],'233740',GLASS)
        a.girder((e,front,lo),(e,front+tilt,hi),.047,'fog',.037,PAINT)
        a.box((e,front+ys-.021,(hi+lo)*.5),(.059,.06,hi-lo+.036),'fog',PAINT)
        a.box((e,front+ys*.724,(hi+lo)*.5),(.024,.017,hi-lo+.033),'metal',ALLOY)
        a.box((side*.502*w,y,z+t*.254),(.019,ys*.842,t*.251),'93988B',PAINT)
        a.box((side*.531*w,y+.241*ys,lo-.032),(.024,.109,.02),'rubber',TYRE)
        a.box((side*.506*w,y,lo),(.026,ys-.017,.033),'roof',TYRE)
        a.box((e*.824,front-.027,z+t*.213),(w*.161,.041,.082),'chalk',GLASS)
        a.box((e*.837,front-.048,z+t*.236),(w*.094,.014,.029),'light',LIGHT)
        a.box((e*.866,front-.039,z+t*.113),(w*.074,.029,.031),'ochre',ALLOY)
        a.girder((side*.16*w,front-.027,lo+.031),(side*.362*w,front+tilt*.18-.037,lo+.098),.011,'beam',.01,TYRE)
        if rig:
            a.girder((side*w*.482,front+.13,lo),(side*w*.587,front+.146,lo+.105),.014,'beam',.014,TYRE)
            a.box((side*w*.592,front+.148,lo+.13),(.061,.047,.081),'beam',TYRE)
            a.box((side*w*.592,front+.174,lo+.13),(.051,.008,.069),'brushed',ALLOY)
        if roof:a.box((.319*side*w,y,top+.019),(.024,ys*.636,.019),'beam',ALLOY)
    if roof:
        a.box((.0,y-.111,top+.043),(.382,.136,.066),'beam',TYRE)
        for h in (-1,1):
            a.box((h*.128,y-.108,top+.086),(.091,.08,.049),'ochre',ALLOY)
def trailer(a,y,w,l,z,h,closed=True):
    a.box((.0,y,z+.047),(w,l,.094),'brace',ALLOY)
    if closed:
        a.box((.0,y,z+.5*h),(w*.951,l-.034,h-.036),'888879',41)
        a.box((.0,y,z+h-.042),(.988*w,l,.103),'919384',41)
        for i in range(6):
            Y=y-l*.443+i*.886*l/5.
            a.box((.0,Y,z+h+.007),(.984*w,.026,.016),'metal',ALLOY)
    for j in (-1,1):
        a.box((.0,y+j*.489*l,z+.173),(w,.044,.289),'metal',PAINT)
        a.box((w*.487*j,y,z+.196),(.044,l,.254),'metal',PAINT)
        for z0 in (.076,.299):
            a.box((w*.515*j,y,z+z0),(.031,l+.021,.026),'metal',ALLOY)
        for t in np.linspace(-.472,.472,max(4,int(1+l/.32))):
            a.box((w*.506*j,y+t*l,z+.191),(.026,.049,.279),'brace',ALLOY)
            if closed:a.box((w*.487*j,y+t*l,z+.49*h),(.019,.041,.947*h),'beam',TYRE)
        for x in (-.416,.416):
            a.box((w*x,y+j*.509*l,z+.089),(.093,.023,.049),'red',42)
        if closed:
            a.box((.0,y+j*l*.489,z+.57*h),(w*.881,.026,h*.684),'606455',41)
            a.box((.0,y+j*l*.497,z+.609*h),(.046,.017,.673*h),'metal',ALLOY)
def boxtruck(a,big=False):
    w=.949 if big else .836
    L=3.117 if big else 2.127
    R=.204 if big else .181
    ys=[-1.042,.639,1.134] if big else [-.68,.623]
    chassis(a,w,L,R)
    wheels(a,ys,R,w*.886,.161)
    front=-L/2+.38
    cab(a,front,w*.99,.728,R*2.11,.635)
    length=L-.844
    trailer(a,.41,w,length,R*2.11,.807 if big else .774,not big)
    if big:
        a.box((.0,.461,.612),(.76,2.123,.222),'606059',41)
        for i in range(5):
            a.box((.0,i*.412-.378,.737),(.711,.379,.076),'797463',41)
    for s in (-1,1):
        a.box((s*w*.395,.0,R*1.256),(.158,.411,.151),'7A7B72',ALLOY)
        a.box((s*w*.38,ys[-1]+R*1.172,R*.797),(.233,.041,.264),'dark',TYRE)
        plaque(a,'truck',(s*.513*w,front+.017,.552),(.0,s*.274,.0),(.0,0.,.101),45)
    return ys,R

def utility(a,van=False):
    ys=[-.58,.598];w=.773 if not van else .809
    R=.149
    chassis(a,w,1.749,R)
    wheels(a,ys,R,w*.875,.131)
    if van:
        cab(a,-.413,w,.821,.318,.603,False,.114)
        a.box((0.,.408,.594),(w,1.012,.63),'plank',PAINT)
        a.box((0.,.431,.916),(w*1.02,1.07,.042),'shell',PAINT)
        for s in (-1,1):
            a.box((.5*s*w,.416,.697),(.022,.744,.191),'navy',GLASS)
            a.box((.515*s*w,.416,.697),(.019,.034,.221),'fog',PAINT)
            a.box((s*.208,.929,.693),(.305,.029,.194),'glass',GLASS)
            a.box((s*.351,.943,.417),(.037,.031,.152),'red',42)
        label(a,'truck',(.0,-.836,.469),.247,.102,45)
    else:
        cab(a,-.141,w,.761,.311,.526,True,.097)
        a.box((.0,-.654,.391),(w*.941,.477,.22),'fog',PAINT)
        for s in (-1,1):
            a.pipe((s*.242,-.906,.408),(s*.242,-.93,.408),.054,'chalk',43,9)
            a.box((s*.272,-.881,.349),(.083,.048,.053),'light',46)
        a.box((.0,-.906,.397),(.329,.042,.15),'roof',TYRE)
        for i in range(-3,4):a.box((i*.047,-.929,.405),(.02,.008,.138),'metal',ALLOY)
        trailer(a,.544,w,.648,.312,.172,False)
        for s in (-1,1):
            a.girder((s*.306,.601,.631),(s*.306,.204,.807),.037,'brushed',.031,ALLOY)
        a.box((.0,.612,.489),(.491,.342,.207),'beam',41)
    return ys,R
def fork(a):
    ys=[-.286,.369];r=.153
    wheels(a,ys,r,.597,.128)
    chassis(a,.661,1.089,r)
    a.box((.0,.12,.384),(.691,.861,.243),'shell',PAINT)
    a.box((.0,.412,.56),(.643,.276,.283),'brushed',PAINT)
    a.box((.0,.553,.504),(.48,.021,.151),'beam',TYRE)
    for i in range(-2,3):a.box((.0,.568,.504+i*.025),(.443,.017,.012),'metal',42)
    a.box((.0,.11,.631),(.269,.328,.141),'rubber',TYRE)
    a.box((.0,.212,.676),(.299,.101,.358),'dark',TYRE)
    a.box((.0,-.04,.928),(.654,.728,.072),'metal',ALLOY)
    for s in (-1,1):
        for j in (-1,1):
            a.girder((.281*s,-.04+j*.351,.448),(.292*s,-.04+j*.318,.931),.038,'beam',.043,TYRE)
        x=.233*s
        a.box((x,-.526,.61),(.062,.064,1.147),'dark',TYRE)
        a.box((.781*x,-.564,.636),(.066,.043,1.039),'metal',ALLOY)
        a.box((.707*x,-.64,.299),(.046,.091,.498),'beam',TYRE)
        a.box((.707*x,-.839,.118),(.071,.581,.039),'beam',ALLOY)
        a.pipe((.407*x,-.548,.198),(.407*x,-.548,.86),.027,'brushed',ALLOY)
        a.box((.271*s,-.342,.966),(.077,.041,.049),'light',LIGHT)
    for z in (.143,.584,.779,1.158):a.box((.0,-.547,z),(.518,.081,.057),'dark',TYRE)
    # Driver under the cage; the perspective never needs an exposed face.
    a.box((.0,.032,.671),(.193,.162,.219),'4F5653',51)
    a.pipe((.0,.036,.786),(.0,.036,.843),.058,'946554',51,9)
    a.pipe((.0,.036,.842),(.0,.035,.879),.077,'yellow',51,9,r2=.054)
    for s in (-1,1):
        a.pipe((s*.113,.021,.749),(s*.076,-.191,.653),.038,'5E6561',51)
        a.pipe((s*.066,-.072,.551),(s*.075,-.195,.408),.045,'beam',51)
    return ys,r
def tug(a):
    ys=[-.663,.59];w=.962;r=.179
    chassis(a,w,1.827,r);wheels(a,ys,r,.827,.169)
    a.box((.0,-.212,.349),(w,1.381,.288),'shell',PAINT)
    a.box((.0,-.701,.498),(.731,.283,.183),'metal',TYRE)
    a.box((.0,-.654,.574),(.693,.169,.148),'beam',TYRE)
    cab(a,.396,w,.877,.394,.643,False,.067)
    a.box((.0,.826,.771),(.811,.052,.263),'glass',43)
    a.box((.0,.833,.501),(.591,.079,.197),'metal',42)
    plaque(a,'truck',(.0,.876,.511),(-.41,0.,0.),(.0,.0,.146),45)
    for s in (-1,1):
        a.box((s*.47,-.621,.486),(.051,.467,.061),'red',42)
        a.box((s*.361,.877,.517),(.169,.044,.109),'red',42)
        a.pipe((s*.3,.376,1.027),(s*.3,.376,1.147),.056,'ochre',42,8)
    return ys,r
def build():
    import json
    models={}
    for key,fn in [('box',boxtruck),('truck',lambda a:boxtruck(a,True)),('van',lambda a:utility(a,True)),
                   ('pickup',utility),('fork',fork),('tug',tug)]:
        a=Builder(834)
        axle,r=fn(a)
        models[key]=dict(axle=axle,radius=r)
        a.save('road_'+key)
    (PATH/'wheels.json').write_text(json.dumps(models,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':build()

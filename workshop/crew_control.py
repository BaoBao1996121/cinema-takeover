"""Control tower, engineering desks, three screens and ground lens assignments."""
from math import sin,cos,pi,tau
from random import Random
from PIL import Image,ImageDraw
import numpy as np
from kit import gun,coal,grey,silver,ivory,orange
ink=(.012,.018,.018);trim=(.073,.087,.082);alloy=(.21,.222,.215)
brass=(.51,.298,.099);leather=(.028,.026,.025)

def art(tex,font):
    rng=Random(8889)
    white=(219,225,210);aqua=(112,167,160);dim=(43,69,66);mute=(24,45,42)
    for i,(txt,tint) in enumerate([('CABIN  /  LINK  INTERRUPTED',(149,33,23)),('LOCAL  /  CONNECTED',(16,112,78))]):
        strip=Image.new('RGB',(442,25),tint)
        g=ImageDraw.Draw(strip)
        g.text((221,11),txt,font=font(18,1),fill=white,anchor='mm')
        tex.paste(strip,(22+465*i,2322))
    keys=Image.new('RGB',(680,105),(0,0,0))
    letter=ImageDraw.Draw(keys)
    rows=['ESC F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 DEL END PG 7 8 9 +',
          'TAB 1 2 3 4 5 6 7 8 9 0 - = CLR UP SYS 4 5 6 -',
          'CAP Q W E R T Y U I O P [ ] INS DN AUX 1 2 3 .',
          'SH A S D F G H J K L : > RET SET CTRL ALT 0 + / OK',
          'FN Z X C V B N M < > ? | ALT L R FN P1 P2 P3 GO']
    for j,row in enumerate(rows):
        for i,ch in enumerate(row.split()):
            letter.text((17+34*i,j*21+10),ch,font=font(15 if len(ch)<3 else 11,1),fill=white,anchor='mm')
    tex.paste(keys,(950,2298))
    for k in range(3):
        tile=Image.new('RGB',(680,272),(13,25,26))
        d=ImageDraw.Draw(tile)
        def label(x,y,s,n=9,c=white,f=0):
            d.text((x,y),s,font=font(n,f),anchor='lm',fill=c)
        def panel(x,y,w,h,title):
            d.rectangle((x,y,x+w,y+h),outline=dim,width=1)
            d.rectangle((x,y,x+w,y+10),fill=(54,79,76))
            label(x+4,y+5,title,8)
            for a in range(3):d.rectangle((x+w-16+a*5,y+3,x+w-14+a*5,y+6),fill=white)
        label(8,9,('ASCENT OPERATIONS   /   CABIN ARRAY       SEV 01 - 09','STATION   /   ORBITAL MONITOR','GLOBAL   /   WEATHER PROJECTION')[k],12,white,1)
        label(475,9,'SEV  •  EQUATOR        UTC  06:47:31',9,aqua)
        for i in range(28):d.rectangle((9+i*24,17,28+i*24,18),fill=dim if i%7 else white)
        if k==0:
            for i in range(9):
                x=8+i*74
                panel(x,22,70,167,'SEV  %02d'%(i+1))
                for q in (-1,1):
                    d.line((x+35+q*11,36,x+35+q*11,158),fill=aqua)
                    d.line((x+35+q*8,37,x+35+q*8,160),fill=dim)
                for j in range(32):d.line((x+50,37+j*4,x+53+3*(j%5==0),37+j*4),fill=aqua)
                y=64+i%4*13
                d.rectangle((x+15,y-7,x+55,y+7),fill=dim,outline=white,width=1)
                d.rectangle((x+19,y-5,x+51,y+5),fill=(15,27,27))
                label(x+28,y,'%02d'%(i+1),10)
                for z in (169,180):label(x+5,z,'%04d  %04d'%(rng.randrange(9988),rng.randrange(1234)),10)
            panel(8,192,662,71,'VIBRATION / MONITOR')
            for q in range(32):
                x=13+q*20
                d.line((x,205,x,258),fill=mute)
            for j in range(4):
                d.line([(x,213+j*12+sin(x*.05)*5+rng.gauss(0,1.7)) for x in range(12,666)],fill=(white,aqua,(199,123,85),dim)[j])
        elif k==1:
            panel(130,21,416,243,'ORBITAL DYNAMICS   /   LOCAL')
            for radius in [18,36,52,72,90,104,108]:
                d.ellipse((340-radius,144-radius,340+radius,144+radius),outline=aqua if radius==108 else dim)
            for j in range(72):
                u=j*tau/72;t=cos(u);v=sin(u)
                r=20 if j%6==0 else 104
                d.line((340+t*r,144+v*r,340+t*110,144+v*110),fill=dim if r==20 else aqua)
            for q in range(3):
                for j in range(87):
                    x=rng.gauss((393,285,421)[q],34);y=rng.gauss((116,166,165)[q],16)
                    color=((160,223,182),(236,86,63),white)[q]
                    d.ellipse((x-1,y-1,x+1,y+1),fill=color)
                    if j%8==0:label(x+3,y,'Q-%03d'%j,7,color)
            for x in (8,551):
                panel(x,21,118,243,'TLM / REGISTER')
                for j in range(19):
                    y=38+j*12
                    label(x+3,y,'%02d  %-4s  %05d'%(j,rng.choice(['SYNC','LINK','AUTH','LOOP','WAIT']),rng.randrange(4909)),9,aqua if j%4 else white)
                    d.line((x+83,y,x+rng.randrange(87,116),y),fill=white if j%6 else (211,147,95),width=3)
        else:
            for i in range(4):
                x=7+333*(i%2);y=21+123*(i//2)
                panel(x,y,327,119,('VIS / EQUATOR','IR / BAND 02','PORT / CAPE','LAND / SEA')[i])
                r=np.random.default_rng(597+i);a=np.zeros((108,326))
                for m in (2,5,9,21,48):
                    field=Image.fromarray(r.normal(size=(m,m*3)).astype('f'))
                    a+=np.asarray(field.resize((326,108),Image.Resampling.BICUBIC))*(1/m)**.3
                pal=np.array([(11,37,48),(24,61,79),(70,113,102),(116,143,112),(172,181,137),(219,141,63),(201,68,51),(241,234,188)],'uint8')
                tile.paste(Image.fromarray(pal[np.clip(((a+1.03)*2.9).astype(int),0,7)]),(x+1,y+11))
                for j in range(10):d.line((x+16+j*32,y+11,x+16+j*32,y+118),fill=(83,113,121))
                for j in range(4):d.line((x+1,y+21+29*j,x+326,y+21+29*j),fill=(83,113,121))
                d.ellipse((x+141,y+43,x+189,y+91),outline=white)
                label(x+191,y+66,'BASE 01',10)
        tex.paste(tile,(10+k*696,3806))

def panel(b,k,x,y,z,w,h):
    u=(11+k*696)/4096;v=3807/4096;U=u+678/4096;V=v+270/4096
    b.quad([(x-w/2,y,z+h/2),(x+w/2,y,z+h/2),(x+w/2,y,z-h/2),(x-w/2,y,z-h/2)],(1,1,1),51+k,uv=[(u,v),(U,v),(U,V),(u,V)])

def model(b,cable,sticker):
    def box(x,y,z,w,d,h,c,m=5):b.box(0,x,z,w,d,h,c,m,t=y)
    def post(a,d,r,c,m=5):b.beam(a,d,r,c,m)
    rng=Random(224)
    # Ground site only. The shared mesh omits this support when mounted in orbit.
    box(0,0,-41.1,10.,10.,81.6,trim,59)
    box(0,0,-.52,21.,14.8,.58,ink,59)
    box(0,0,5.76,21.,14.8,.67,trim,59)
    for side in (-1,1):
        for y in (-4.65,4.65):
            post((4.91*side,y,-10),(9.71*side,y,-.5),.87,alloy,59)
        for j in range(12):
            box(0,side*5.1,-6.-6.48*j,10.27,.14,.33,alloy,59)
    # Front canopy. Four actual displays hanging in double rails below a cable duct.
    box(0,5.79,3.955,7.83,.44,1.062,ink)
    for side in (-1,1):
        box(0,5.52,3.967+side*.497,7.85,.11,.077,alloy)
        box(0,5.495,3.967+side*.475,7.8,.12,.018,silver)
        for x in (1.84,3.64):
            box(side*x,5.71,4.62,.109,.27,.89,trim)
            box(side*x,5.553,4.65,.063,.047,.85,grey)
        for k in range(3):
            cable(b,(3.38*side,5.83,4.39),((3.17-.17*k)*side,5.8,5.14),(.49*side,.19,.025),.047,ink)
    for j,k in enumerate((0,2,1,2)):
        x=-2.865+1.91*j
        box(x,5.528,3.965,1.904,.137,.934,trim)
        box(x,5.459,3.965,1.85,.048,.887,ink)
        if j==1:sticker(b,1,x,5.428,3.966,1.804,.841)
        else:panel(b,k,x,5.428,3.966,1.804,.841)
        for q in range(6):
            box(x-.851+.077*q,5.415,3.516,.053,.01,.012,(.26,.52,.39) if q==1 else alloy,3 if q==1 else 5)
    # Tension braces, cable runs, cap screws, window trim and pressure gasket.
    for x in (-9.7,-6.82,-3.99,3.99,6.82,9.7):
        sign=1 if x>0 else -1
        for side in (-1,1):
            post((x+side*.153,6.47,.68),(x-.34*sign+side*.153,6.47,5.),.07,ink)
            post((x+side*.104,6.405,.68),(x-.34*sign+side*.104,6.405,5.),.034,alloy)
            for j in range(10):
                z=.92+j*.388
                u=x-sign*.076*(z-.62)+side*.111
                box(u,6.375,z,.04,.038,.04,trim)
                box(u,6.35,z,.026,.017,.026,silver)
        for z in (1.26,3.25,4.52):
            u=x-sign*.076*(z-.62)
            box(u,6.429,z,.484,.26,.226,ink)
            box(u,6.285,z,.43,.089,.186,alloy)
            box(u,6.237,z,.379,.033,.104,trim)
            if z<2:sticker(b,8,u,6.217,z,.276,.09,4.5)
    lowPanels=len(b.boxes)
    for sign in (-1,1):
        for k in range(2):
            x=sign*(1.975+1.572*k)
            box(x,6.16,.835,1.53,.568,.091,trim)
            box(x,6.29,1.08,.087,.08,.53,alloy)
            box(x,6.22,1.375,1.19,.141,.537,ink)
            panel(b,(k+(sign>0))%3,x,6.141,1.378,1.131,.457)
            for j in range(12):
                box(x-.519+j*.094,5.976,.905,.078,.103,.047,grey if j%4 else brass)
    for i in range(lowPanels,len(b.boxes)):
        o,u,v,w,c=b.boxes[i]
        b.boxes[i]=(o,u,v,w,(*c[:3],58))
    # Console-mounted rotary encoders, rocker and guarded switches with legends.
    for side in (-1,1):
        for y in (-2.16,2.07):
            for j in range(3):
                x=side*(3.+1.96*j)
                for z in (.985,1.57):
                    box(x,y+.078,z,1.78,.028,.018,alloy)
                    for m in (-1,1):
                        box(x+.88*m,y+.053,z,.022,.016,.022,silver)
                for m in (-1,1):
                    u=x+m*.879
                    box(u,y+.057,1.281,.032,.051,.562,trim)
                    for n in range(7):
                        box(u,y+.026,1.074+n*.065,.018,.019,.033,alloy if n else brass)
                    box(x+m*.908,y-.224,1.162,.083,.643,.055,trim)
                    post((x+m*.906,y-.49,.98),(x+m*.906,y-.19,1.155),.044,alloy)
                    box(x+.89*m,y+.575,1.254,.057,.066,.626,trim)
                for n in range(13):
                    box(x-.556+n*.093,y+.561,1.462,.033,.049,.104,ink)
                box(x,y+.585,1.263,.518,.038,.234,ink)
                sticker(b,8,x,y+.607,1.26,.437,.178,4.5,-1.)
                box(x,y-.582,.891,1.871,.032,.042,trim)
                for n in range(6):
                    box(x-.71+.271*n,y-.603,.888,.086,.016,.021,brass if n==3 else silver)
                for n in range(4):
                    u=x-.624+n*.131
                    box(u,y-.083,1.017,.107,.098,.032,ink)
                    box(u,y-.083,1.043,.076,.071,.036,(.103,.218,.176) if n!=1 else (.62,.235,.039),3)
                    box(u,y-.083,1.062,.032,.012,.003,ivory)
                if side==1:
                    # Densely marked telemetry boards in the command row.
                    panel(b,(j+(1 if y>0 else 0))%3,x,y+.084,1.263,1.742,.611)
                for n in (0,1,2):
                    a=x+.229+.136*n
                    for z,r,c in [(1.032,.041,ink),(1.054,.034,grey)]:
                        for q in range(10):
                            p=q*tau/10
                            X=a+r*cos(p);Y=y-.088+r*sin(p)
                            post((X,Y,z-.018),(X,Y,z+.017),.023,c)
                    box(a,y-.088,1.070,.059,.059,.005,trim)
                    box(a,y-.065,1.074,.006,.022,.005,ivory)
                # Indented equipment tray, status bar and grip.
                box(x,y-.483,.495,1.222,.03,.219,ink)
                box(x,y-.504,.494,1.164,.023,.184,trim)
                for n in range(11):box(x-.49+n*.031,y-.519,.49,.011,.008,.092,ink)
                box(x+.32,y-.532,.494,.248,.056,.066,grey)
                box(x+.32,y-.559,.494,.177,.036,.042,ink)
                for n in range(4):box(x-.12+.048*n,y-.52,.49,.022,.017,.024,(.1,.63,.39) if n<3 else ink,3)
    # Stationary chairs. Real side bolsters and perforated shell trim.
    for x,y in [(-6.95,-3.1),(3.02,-3.11),(6.95,-3.1),(-3.02,1.06),(4.93,1.13),(-6.93,1.12),(6.93,1.12)]:
        box(x,y-.353,1.242,.407,.123,.242,leather,54)
        for s in (-1,1):
            u=x+s*.207
            post((u,y-.203,.422),(u,y-.314,1.188),.086,leather,54)
            box(x+s*.144,y-.418,.78,.044,.039,.55,alloy)
            box(u,y-.351,1.211,.067,.143,.238,trim)
            box(u,y-.423,1.211,.042,.029,.111,ink)
            box(x+s*.254,y,.719,.081,.429,.039,leather,54)
            box(x+s*.259,y,.534,.041,.097,.358,alloy)
            box(x+.182*s,y,.143,.051,.453,.066,trim)
            box(x+.182*s,y,.213,.046,.27,.052,silver)
            for n in range(5):
                box(x+s*.21,y-.446,1.171+.031*n,.041,.008,.011,alloy)
        box(x,y-.436,.867,.231,.028,.123,trim)
        sticker(b,7,x,y-.455,.865,.201,.087,4.5)
        for n in range(7):box(x,y-.204-.012*n,.599+.08*n,.335,.062,.069,leather,54)


def framing(t,k,a):
    import world as W
    origin=W.V(85.,-572.,82.-W.altitude(t)*1000.)
    def cam(eye,target,f):return W.look(origin+W.V(*eye),origin+W.V(*target),f)
    bob=.021*sin(a*2.47+k)
    if k in (22,33):
        return cam((-2.84+bob,3.17+.42*(k==33),3.58),(-2.88,5.44,3.95),964 if k==32 else 807)
    if k in (35,355,443):
        return cam((1.037-.12*a,2.126+bob,1.741),(.69,4.88,1.648),876)
    if k in (95,175,354,442):
        return cam((.29+.135*a,-4.15+1.08*(k==95),2.05+.46*(k==175)),(-.37,6.,2.09),621 if k==95 else 477)
    if k in (239,241):
        return cam((.42-.064*a,-1.05+.018*a,2.78 if k==239 else 1.56),(-.027,5.87,3.4 if k==239 else 2.36),753 if k==239 else 574)
    if k in (93,94,247,248,251,325,338,342,356):
        slot={93:0,94:2,247:1,248:1,251:1,325:0,338:2,342:1,356:0}[k]
        if slot==1:
            dx={247:.342,248:-.055,251:.02,342:-.414}[k]
            return cam((4.96+dx+bob,-2.794,1.302+.377*(k==248)+.083*(k==342)),(4.96,-2.076,1.268),466 if k==251 else 413)
        if k==325:
            return cam((3.009+.11*sin(.53*a),-2.873+.03*sin(.74*a),1.355),(3.,-2.08,1.263),458)
        if k==356:
            return cam((3.083+bob,-2.702,1.312),(3.,-2.076,1.291),465)
        x=3+1.96*slot
        return cam((x+.18*sin(k)+bob,-3.38-bob,1.457+.44*(k==248)),(x,-2.06,1.261),820 if k==251 else 690)
    if k==32:return cam((-2.921,4.283,3.921),(-2.856,5.444,3.96),786)
    if k==240:return cam((1.077,-3.13+bob,1.711),(4.99,-3.11,1.333),907)
    if k==242:return cam((5.69,-2.64,1.451+bob),(4.99,-3.164,1.48),669)
    if k==243:return cam((4.36,-2.584,1.33+bob),(4.93,-2.51,1.023),871)
    if k==246:return cam((2.32,-.91,2.129+bob),(4.73,-2.99,1.454),701)
    if k==249:return cam((5.32,-2.39,1.86+bob),(4.927,-3.061,1.36),712)
    if k==337:return cam((-.55,-5.31,1.54+bob),(-4.83,-4.38,1.854),562)
    if k==339:return cam((4.329,-2.343,1.263+bob),(4.978,-2.89,1.111),687)
    if k==357:return cam((.37,-3.948,1.78+bob),(5.054,-2.028,1.46),663)
    if k in (96,441):
        return cam((3.9+bob,-2.765+.028*a,1.627),(4.934,-3,1.399 if k!=441 else .985),686)
    if k==250:return cam((4.72,-3.74+bob,1.15),(3.193,-2.17,1.071),712)
    if k==21:return cam((1.47+bob,4.71,1.591),(.81,3.94,1.512),1038)
    if k==34:return cam((-.19+bob,4.38,1.441),(.84,3.912,1.485),915)
    if k==97:
        return cam((2.08,-3.72+bob,1.36),(3.12,-2.46,1.075),546)
    return cam((1.63+bob,4.74,1.574),(.85,3.92,1.43),577+12.*sin(a))

def shader(code):
    return code.replace('if(interior>.5 && abs(pos.y+195.)<8.){','''if(interior>.5 && (abs(pos.y+195.)<8.||abs(pos.y+572.)<8.)){
        bool baseDeck=pos.y< -500.;
        if(!baseDeck&&(mat>=58.||(mat>=51.&&mat<=53.&&loc.y>6.1)))discard;
    ''').replace('float age9=time-1677.7083333;','float age9=baseDeck?time-(time>1700.?2034.65:1349.84):time-1677.7083333;').replace('if(mat==1.){','''if(mat>=51.&&mat<54.){
        vec3 data=texture(livery,uv).rgb;
        vec2 tile=(uv*4096.-vec2(10.+696.*(mat-51.),3806.))/vec2(680.,272.);
        vec2 delta=(tile-vec2(.5,.529))*vec2(2.5,1.);
        if(mat==52.&&length(delta)<.386){
            float angle=3.141593+atan(delta.y,delta.x);
            float sweep=fract(angle*.15915494-time*.219);
            data+=vec3(.24,.71,.37)*exp(-12.5*sweep);
        }
        if(mat==51.){
            float warning=smoothstep(1222.,1222.23,time)*(1.-smoothstep(1226.,1227.,time));
            warning=max(warning,smoothstep(1680.14,1680.32,time)*(1.-smoothstep(1766.,1767.,time)));
            float restored=smoothstep(1764.,1764.25,time)*(1.-smoothstep(1773.,1774.,time));
            float width=max(warning,restored);
            vec2 cursor=(tile-vec2(.5,.464))/vec2(.65,.092)+.5;
            if(abs(cursor.y-.5)<.5&&abs(cursor.x-.5)<.5*width){
                vec2 marker=(vec2(23.+465.*step(.01,restored),2323.)+cursor*vec2(440.,23.))/4096.;
                data=textureLod(livery,marker,0.).rgb;
            }
        }
        c=pow(data,vec3(2.1))*.95+vec3(.002,.004,.005);
        c+=vec3(.023,.037,.037)*pow(fres,2.)+vec3(.013,.016,.013)*max(R.z,0.);
    }else if(mat==1.){''').replace('float fabric=mat==5.5?1.:0.;','float fabric=(mat==5.5||mat==54.||mat==5.65)?1.:0.;').replace('c=color*illumination*max(.18,shadow)*floorAO*noiseFactor;', '''vec2 lampPos=abs(fract((loc.xy+vec2(0.,6.25))/vec2(2.04,2.24))-.5);
        float beamMask=1.-smoothstep(.04,.15,abs(fract((loc.x+1.984)/3.97)-.5));
        float natural=(baseDeck?1.32:.16)*exp(-max(0.,6.4-loc.y)*.122)*(1.-.79*beamMask);
        if(baseDeck){
            vec3 sunlit=normalize(vec3(-.52,.75,.304));
            vec3 screen=loc+sunlit*(6.49-loc.y)/sunlit.y;
            float pillar=abs(fract(screen.x/3.77)-.5);
            float breakUp=smoothstep(.041,.075,pillar)*(1.-smoothstep(4.31,4.8,screen.z));
            illumination*=vec3(.66,.61,.53);
            illumination+=vec3(1.,.839,.612)*sat(dot(sunlit,n))*breakUp*.43;
            illumination+=vec3(.08,.113,.097)*(.3+rim*rim)*pow(fres,1.4);
        }
        illumination+=vec3(.86,1.,.91)*natural*(.08+.76*rim+.32*top);
        float occl=1.-.83*exp(-abs(loc.z)*2.3)*smoothstep(1.73,2.4,gx);
        float tread=abs(abs(loc.y+.045)-2.115);
        occl*=1.-.55*exp(-abs(tread-.55)*5.-abs(loc.z-.73)*3.)*smoothstep(2.,2.6,gx);
        float display=smoothstep(1.88,2.46,gx)*exp(-abs(tread-.43)*3.8-abs(loc.z-1.34)*4.3);
        illumination+=vec3(.13,.43,.39)*display*sat(dot(n,vec3(0.,.86,.51)));
        c=color*illumination*max(.18,shadow)*floorAO*noiseFactor*occl;
        vec3 reflectedLamp=loc+R*((4.825-loc.z)/max(.01,R.z));
        vec2 cellLamp=abs(fract((reflectedLamp.xy+vec2(0.,6.25))/vec2(2.04,2.24))-.5);
        float strip=(1.-smoothstep(.015,.081,cellLamp.y))*(1.-smoothstep(.31,.39,cellLamp.x))*smoothstep(.03,.23,R.z);
        c+=bulb*(.03+.032*metallic)*strip*(.35+fres)*occl;
        c+=accent*natural*.136*pow(sat(dot(R,pane)),14.)*(.52+fres);
        if(baseDeck)c+=vec3(.008,.013,.011)*(1.-exp(-depth*.053));
        if(mat==54.)c*=.75+.26*(surfaceNoise+.5);
        if(n.z>.95&&loc.z>.997&&loc.z<1.014&&gx>2.&&gx<7.83){
            vec2 keypos=vec2(gx,loc.y)-vec2(3.,-2.16);
            keypos.x=mod(keypos.x+.98,1.96)-.98;
            keypos.y=mod(keypos.y+.85,4.23)-.85;
            if(abs(keypos.x)<.825&&keypos.y<-.145){
                vec2 pitch=vec2(.071,.062);
                vec2 offset=(keypos-vec2(-.736,-.457))/pitch;
                vec2 index=floor(offset+.5);
                vec2 delta=(offset-index)*vec2(1.39,1.46);
                if(loc.x<0.){index.x=19.-index.x;delta.x=-delta.x;}
                if(max(abs(delta.x),abs(delta.y))<.48&&index.x>=0.&&index.x<20.&&index.y>=0.&&index.y<5.){
                    vec2 at=vec2(950.,2298.)+vec2(34.,21.)*(vec2(index.x,4.-index.y)+.5+vec2(delta.x,-delta.y));
                    c+=textureLod(livery,at/4096.,1.).rgb*.43*(1.-smoothstep(.002,.014,length(fwidth(loc.xy))));
                }
            }
        }''')

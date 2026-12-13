"""SEV-02 set dressing in the moving cabin coordinate system."""
from math import cos,pi,sin
import numpy as np
from kit import Kit,gun,grey
import crew

DARK=(.026,.031,.035)
ARMOUR=(.259,.237,.199)
POWDER=(.413,.412,.383)
LINEN=(.425,.41,.381)
STRAP=(.051,.059,.06)
NICKEL=(.426,.384,.323)
SEAL=(.016,.019,.022)
LAMP=(1.97,1.47,.92)

def _softrect(x,z,w,h,r):
    # Rounded rectangular edge, ordered about the seat in the XZ plane.
    p=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(4):
            a=(i+j/3.)*pi/2
            p.append((x+u*(w*.5-r)+r*cos(a),z+v*(h*.5-r)+r*sin(a)))
    return p

def _rim(b,x,y,z,w,h,thickness,r,dep,c,m=67):
    out=_softrect(x,z,w,h,r)
    inside=_softrect(x,z,w-thickness*2,h-thickness*2,r-thickness)
    outer=_softrect(x,z,w+.013,h+.013,r+.006)
    sets=[(outer,y+dep),(outer,y+.014),(out,y),(inside,y),(inside,y+dep)]
    for j in range(1,len(sets)):
        low,a=sets[j-1];high,d=sets[j]
        front=c if j!=1 else np.array(c)*.52
        for i in range(len(low)):
            def pt(p,y):return p[0],y,p[1]
            b.quad([pt(low[i-1],a),pt(low[i],a),pt(high[i],d),pt(high[i-1],d)],front,m)

def _seat(b,B,x,y):
    # The open top handhold is visible from the aisle and in the long reverse shot.
    _rim(b,x,y-.581,-.884,.77,.527,.069,.119,.171,ARMOUR)
    _rim(b,x,y-.588,-.884,.688,.445,.023,.078,.154,STRAP)
    B(x,y-.589,-.703,.27,.018,.053,POWDER,67)
    crew.sticker(b,8,x,y-.599,-.703,.253,.051,4.5)
    B(x,y-.317,-1.412,.61,.285,.73,DARK,67)
    B(x,y-.195,-1.156,.43,.149,.265,STRAP,67)
    _rim(b,x,y-.624,-1.316,.563,.366,.035,.054,.073,NICKEL)
    for side in (-1,1):
        X=x+.355*side
        B(X,y-.351,-1.329,.124,.344,.693,STRAP,67)
        B(X,y-.539,-1.326,.065,.071,.646,ARMOUR,67)
        b.beam((X,y-.503,-.991),(X+.096*side,y-.328,-1.641),.078,ARMOUR,67,.089)
        b.beam((X,y-.211,-1.061),(X,y+.061,-1.952),.102,DARK,67,.108)
        for j in range(4):
            B(X,y-.579,-1.157-j*.083,.051,.034,.049,SEAL,67)
            B(X,y-.601,-1.157-j*.083,.033,.013,.024,NICKEL,67)
        for j in range(2):
            B(x+side*.215,y-.584,-1.762+j*.066,.116,.103,.049,gun,67)
            B(x+side*.215,y-.642,-1.762+j*.066,.093,.027,.034,STRAP,67)
        crew._cable(b,(X,y-.48,-1.489),(x+side*.214,y-.331,-2.281),
                    (.083*side,-.24,.0),.03,SEAL,67)
        B(x+side*.426,y+.162,-1.759,.134,.416,.073,DARK,67)
    B(x,y-.498,-1.694,.492,.118,.192,gun,67)
    for j in range(6):
        B(x-.145+j*.058,y-.564,-1.697,.033,.018,.134,SEAL,67)

def _tank():
    b=Kit()
    b.shape([(.003,-.354),(.056,-.354,gun,67),(.084,-.339,POWDER,67),(.097,-.294,LINEN,67),
             (.097,.206,LINEN,67),(.088,.249,POWDER,67),(.044,.282,POWDER,67),
             (.044,.304,gun,67),(.064,.323,NICKEL,67),(.044,.337,grey,67),(.002,.337,DARK,67)],12)
    for j in (-.224,.157):b.ring(.099,j,.016,.042,DARK,67,12)
    b.ring(.098,-.137,.004,.014,ARMOUR,67,12)
    a=b.arrays()
    for k in (0,3):
        a[:,k+1:k+3]=a[:,[k+2,k+1]]*np.array([-1,1])
    return a

def _supply(b,B,x,y,z,w,d,h):
    # Padded cargo bales, broad nylon straps and narrow protective net underneath.
    B(x,y,z,w,d,h,LINEN,68)
    for i in range(7):
        xx=x+w*(i-3)/6.
        B(xx,y,z+h*.5+.011,.019,d+.045,.019,STRAP,67)
        B(xx,y-.5*d-.011,z,.019,.019,h+.03,STRAP,67)
    for i in range(6):
        B(x,y-.5*d-.021,z+(i-2.5)*h/5,w+.04,.016,.016,STRAP,67)
        B(x,y+(i-2.5)*d/5,z+.5*h+.022,w+.035,.019,.017,STRAP,67)
    for s in (-1,1):
        B(x+s*w*.329,y-.5*d-.032,z,.049,.028,h+.069,DARK,67)
        B(x+s*w*.329,y,z+.5*h+.032,.049,d+.079,.028,DARK,67)
        B(x+s*w*.329,y-.5*d-.053,z+.099,.073,.033,.11,NICKEL,67)
        B(x+s*w*.329,y-.5*d-.072,z+.099,.044,.014,.079,SEAL,67)
        for j in range(5):
            B(x+s*(w*.5+.012),y,z+h*(j-2)/4,.016,d,.013,STRAP,67)
    crew.sticker(b,8,x,y-d*.5-.042,z-.116,.263,.084,4.5)

def _side(B,s):
    # Recessed side-access hatches break the repeated ventilation bays.
    def slab(y,z,u,w,h,d,c,m=67):
        B(s*(5.153-u),y,z,d,w,h,c,m)
    slab(-.055,-.152,.012,3.637,4.252,.298,SEAL)
    for k in (-1,1):
        y=-.055+.819*k
        slab(y,-.414,.195,1.619,3.128,.088,ARMOUR)
        slab(y,-.414,.253,1.499,2.991,.042,grey)
        slab(y,-.414,.282,1.354,2.84,.041,POWDER)
        for j in (-1,1):
            slab(y+.659*j,-.396,.313,.043,2.8,.033,STRAP)
            slab(y+.597*j,-.396,.312,.019,2.8,.02,NICKEL)
        for j in range(3):
            z=.412-j*.734
            slab(y+.674*k,z,.352,.173,.173,.086,gun)
            slab(y+.674*k,z,.406,.099,.071,.044,NICKEL)
        for j in range(6):slab(y-.308*k,-1.462+.051*j,.327,.409,.024,.033,gun)
        slab(y,.934,.322,.991,.187,.056,SEAL)
        slab(y,.945,.352,.816,.077,.017,(1.24,1.049,.819),3)
        slab(y+.274*k,-.08,.339,.268,.477,.095,gun)
        slab(y+.274*k,-.08,.398,.198,.354,.041,DARK)
        slab(y+.274*k,-.08,.437,.071,.226,.063,NICKEL)
        slab(y,1.617,.238,1.576,.782,.151,LINEN,68)
        slab(y,1.277,.314,1.59,.089,.046,gun)
        slab(y-.397*k,1.667,.356,.164,.191,.107,SEAL)
    for j in range(9):slab(-1.511+j*.369,1.14,.33,.274,.068,.024,DARK)
    slab(-.055,-.373,.336,.111,3.12,.071,gun)
    for j in (-1,1):
        slab(-.055+1.721*j,-.042,.279,.132,3.969,.148,gun)
        slab(-.055+1.721*j,-.042,.357,.047,3.964,.051,ARMOUR)
    for y in (-6.647,-4.689,-2.797,2.852,4.772,6.692):
        slab(y,1.508,-.03,1.666,.793,.182,LINEN,68)
        for j in (-1,1):
            slab(y+j*.706,1.508,.078,.049,.795,.039,STRAP)
            slab(y+j*.706,1.721,.101,.118,.076,.021,NICKEL)

def dressing():
    b=Kit()
    def B(x,y,z,w,d,h,c,m=67):b.box(0,x,z,w,d,h,c,m,t=y)
    for y in (-3.84,-5.898,-7.956,-10.014):
        for x in (-3.161,-1.86,1.86,3.161):_seat(b,B,x,y)
    _rim(b,0,2.293,.041,5.374,2.504,.122,.29,.495,DARK)
    _rim(b,0,2.248,.041,5.247,2.369,.052,.224,.088,NICKEL)
    for j in (-1,1):
        # Retain only the end clamps at the broken observation panel.
        for z in (-.983,1.051):
            B(j*1.166,2.391,z,.031,.129,.167,SEAL)
            B(j*1.166,2.305,z,.012,.048,.163,NICKEL)
        _side(B,j)
        # The sidestow pallet sits in front of the partition, out of the doorway.
        x=3.906*j
        for k in range(2):
            _supply(b,B,x,.797,-2.119+.767*k,1.129,.926,.683)
        B(x,.802,-2.546,1.295,1.074,.154,gun)
        B(x,.802,-1.742,1.196,1.016,.055,ARMOUR)
        # Sleeved floor gutter, photoluminescent insert and warm step light.
        for k in range(8):
            y=-9.928+1.481*k
            B(j*.765,y,-2.641,.099,1.473,.026,STRAP)
            B(j*.765,y,-2.623,.039,1.365,.013,(1.12,.49,.197),3)
            for n in (-1,1):B(j*.765,y+n*.695,-2.612,.11,.054,.027,gun)
        # Warm operating lights directly under the cargo pallet and behind the screen.
        B(j*1.446,7.776,-.467,.891,.19,.229,gun)
        B(j*1.446,7.669,-.503,.561,.057,.061,LAMP,3)
        B(j*1.423,7.724,-.103,.168,.179,.749,gun)
        for k in (-1,1):
            x=j*(2.616+.127*k)
            B(x,7.957,-1.271,.083,.133,2.513,gun)
            B(x,7.875,-1.271,.037,.044,2.552,NICKEL)
        for k in range(2):
            # Leave clear space at 6.3m for the passing crew member.
            _supply(b,B,j*(1.33+k*.843),7.472,-1.206+.147*k,.762,.552,.678+.071*k)
            B(j*(1.33+k*.843),7.472,-1.987+.062*k,.757,.546,.869+.107*k,gun)
            for n in (-1,1):
                B(j*(1.33+k*.843)+n*.325,7.187,-1.987+.062*k,.059,.052,.83+.103*k,NICKEL)
        for y in (-5.55,-8.63):
            B(j*4.77,y,-1.622,.398,1.537,.318,STRAP)
            for n in range(6):
                B(j*4.558,y+.211*(n-2.5),-1.606,.046,.147,.239,grey)
                B(j*4.514,y+.211*(n-2.5),-1.61,.041,.117,.071,SEAL)
        for k in range(12):
            B(j*(.25+.131*k),7.993,.023,.082,.043,.087,NICKEL if k%2 else DARK)
        B(j*2.18,9.874,.419,.983,.724,.861,grey,67)
        for k in range(4):
            B(j*(1.886+.197*k),9.48,.416,.047,.073,.866,gun)
            B(j*(1.886+.197*k),9.475,.522,.083,.112,.092,NICKEL)
    # Two independently sealed leaves under the rear tasklight. Use real
    # relief for the locks and shadow gaps, including views along the aisle.
    for side in (-1,1):
        x=1.114*side
        B(x,-11.052,-.729,2.166,.062,3.313,gun)
        B(x,-11.006,-.729,1.991,.043,3.187,SEAL)
        for i in range(3):
            z=-1.746+i*1.024
            B(x,-10.967,z,1.947,.057,.996,ARMOUR)
            B(x,-10.921,z,1.786,.044,.866,gun)
            B(x,-10.889,z,1.631,.022,.755,grey)
            for j in (-1,1):
                B(x+j*.872,-10.886,z,.068,.029,.699,NICKEL)
                for a in (-1,1):
                    B(x+j*.871,-10.848,z+a*.283,.11,.053,.077,STRAP)
                    B(x+j*.871,-10.811,z+a*.283,.059,.033,.043,NICKEL)
            if i==1:
                B(x-.538*side,-10.855,z,.294,.092,.474,STRAP)
                B(x-.538*side,-10.786,z,.224,.049,.391,SEAL)
                B(x-.538*side,-10.735,z,.078,.069,.391,NICKEL)
            else:
                for j in range(7):
                    B(x,-10.865,z+(j-3)*.067,1.23,.019,.028,DARK)
        B(side*2.322,-11.044,-.663,.181,.221,3.835,ARMOUR)
        B(side*2.322,-10.906,-.663,.127,.081,3.631,STRAP)
        B(side*2.322,-10.841,-.663,.038,.056,3.017,NICKEL)
        B(side*2.691,-11.04,-.383,.49,.291,1.131,gun)
        B(side*2.691,-10.876,-.383,.434,.078,1.011,SEAL)
        B(side*2.691,-10.832,.0,.332,.028,.139,(.207,.478,.546),3)
        for j in range(4):
            B(side*2.691,-10.811,-.762+.137*j,.258,.091,.076,ARMOUR)
            B(side*2.691,-10.737,-.762+.137*j,.146,.081,.048,NICKEL)
    tank=_tank()
    tanks=[]
    for j in range(10):
        x=-1.262+j*.254
        for k in range(2):
            t=tank.copy();t[:,:3]+=(x,9.818,.422+k*.224)
            tanks.append(t)
        B(x,9.161,.401,.183,.174,.069,gun)
        B(x,9.066,.406,.084,.041,.029,NICKEL)
    B(-.117,9.815,.302,2.685,.873,.049,gun)
    for side in (-1,1):
        B(-.117+1.336*side,9.812,.507,.061,.855,.451,gun)
        B(-.117,9.814+side*.197,.79,2.713,.071,.062,STRAP)
    return np.vstack([b.arrays(),*tanks])


def shader():
    # Restrict this treatment to the moving pressure car. Curtain colours are
    # computed from incident lights, not a frame colour correction lookup.
    return r"""
    if (interior>.5 && abs(pos.y+103.)<12. && abs(pos.x)<5.9) {
        vec3 p=pos+vec3(0.,103.,0.);
        float x=abs(p.x);
        float fight=smoothstep(1891.,1895.,time)*(1.-smoothstep(1918.6,1921.6,time));
        float dim=smoothstep(1918.6,1921.6,time);
        float aft=smoothstep(2.65,4.96,p.y);
        float blackout=smoothstep(1896.3,1897.2,time)*(1.-smoothstep(1900.14,1900.38,time));
        float cold=smoothstep(1668.,1673.,time)*(1.-smoothstep(1681.,1687.,time));
        float golden=(1.-cold)*fight;
        float up=1.-smoothstep(1.21,3.21,p.z);
        float fork=exp(-sq((p.y-2.68)*1.6))*exp(-sq((x-3.26)*.61));
        vec3 bounce=mix(vec3(.75,.74,.681),vec3(.475,.527,.576),dim);
        vec3 practical=vec3(1.,.66,.35);
        float bayLamp=exp(-sq((x-1.426)*1.414)-sq((p.y-7.52)*.672)-sq((p.z+.428)*.92));
        bool hardware=mat==67.||mat==68.;
        if(mat==3.){
            if(p.z>1.7)c*=mix(.71,.13,dim)*mix(1.,.239,fight);
            if(p.z>1.21 && abs(p.y)>10.7)c*=.36;
            if(p.z>1.21 && p.y< -10.7)c*=.19;
            if(p.z< -2.565 && x<1.)c*=mix(.4,1.3,dim);
        }else if(mat==67.||mat==68.||mat==47.||mat==5.||mat==0.){
            vec2 field=abs(n.z)>.6?p.xy:abs(n.x)>.6?p.yz:p.xz;
            float mottle=.48*n2(field*3.21)+.36*n2(field*9.22)+.16*n2(field*44.);
            vec3 lamp1=normalize(vec3(.62*sign(p.x),.16,.79));
            vec3 lamp2=normalize(vec3(-.44,-.796,.441));
            vec3 rw=reflect(-v,n);
            float rim=pow(fres,3.3);
            float edge=pow(sat(dot(rw,lamp2)),21.);
            float gear=pow(sat(dot(rw,lamp1)),38.);
            float tint=.714+.501*mottle;
            if (hardware) {
                float facing=.19+.56*sat(dot(n,lamp1))+.29*sat(dot(n,lamp2));
                float strips=pow(abs(n.y),4.)*(.63+.37*cos(p.x*2.06));
                c=color*tint*(facing+.08*strips)*mix(vec3(1.13,.91,.74),vec3(.658,.852,.961),aft);
                c+=vec3(1.,.87,.682)*(.325*gear+.21*edge+.044*rim);
                if(mat==67.){
                    float scruff=pow(n2(field*vec2(3.7,41.)+mottle*.26),6.);
                    float ridge=pow(n2(field*vec2(11.,68.)+mottle*.72),5.);
                    c+=vec3(.093,.072,.053)*(.53*scruff+.447*ridge);
                }
                if (mat==68.) {
                    vec2 wrinkled=field*vec2(3.411,3.798)+.041*vec2(n2(field*2.),mottle);
                    vec2 grid=abs(fract(wrinkled)-.5);
                    float hem=1.-smoothstep(.007,.074,min(grid.x,grid.y));
                    float fold=exp(-sq(min(grid.x,grid.y)*7.))*(.5-.5*cos(mottle*47.));
                    float shadow=pow(n2(field*vec2(22.,2.)),5.);
                    c*=1.07-.44*hem-.279*fold-.27*shadow;
                }
            }
            // Floor equipment, display bays and door sill occlude the indirect component.
            float floorGate=1.-smoothstep(-2.641,-2.15,p.z);
            float divider=smoothstep(1.55,2.44,p.y)*(1.-smoothstep(2.9,3.57,p.y));
            float seatRow=exp(-sq((x-2.462)*.949))*smoothstep(2.84,4.01,-p.y);
            float walkway=exp(-sq((x-.763)*8.3));
            float seatFloor=exp(-sq((x-1.247)*5.61))*smoothstep(2.84,3.7,-p.y);
            float panel=exp(-sq((p.z+.47)*.642)-sq(p.y*.57)-sq((x-4.94)*2.));
            float kick=exp(-sq((p.z+2.377)*1.873)-sq((x-3.84)*1.632)-sq((p.y-.73)*1.61));
            float shade=(1.-.47*fork)*(1.-.43*divider*floorGate)*(1.-.38*seatFloor*floorGate)
                        *(1.-.56*kick)*(1.-.48*seatRow)*(1.-.24*smoothstep(4.16,5.43,x));
            float keyhole=exp(-sq((x-1.736)*.998)-sq((p.y-5.87)*.83)-sq((p.z-.043)*.644));
            float upper=exp(-sq((p.y-.197)*.814)-sq((p.z-2.17)*1.52));
            float lift=.23+up*.79;
            c*=shade*(.86+.38*mottle);
            c+=lift*color*practical*(.24*panel+.123*upper+.421*keyhole*fight+bayLamp*.457);
            c+=walkway*floorGate*vec3(.042,.023,.009);
            c+=practical*(gear*.024+edge*.021+rim*.018);
            if (floorGate>.51 && n.z>.61) {
                float grating=.92+.08*cos(110.*field.x);
                float scour=pow(n2(field*vec2(97.,9.24)),6.);
                float lit=pow(sat(dot(rw,normalize(vec3(.078,.965,.234)))),24.);
                c*=grating*(1.03-.189*scour);
                c+=vec3(.063,.055,.038)*lit*(.477+mottle);
            }
        }
        if(mat!=3. && mat!=6.5 && mat!=5.83){
            float darkPlate=1.-smoothstep(.019,.232,lum(c));
            float action=exp(-sq((p.y+.928)*.478)-sq((p.z-.976)*.542));
            float front=1.-aft;
            float worklight=exp(-sq((p.y-.719)*.83)-sq((p.z-1.621)*1.03)-sq((x-2.55)*1.3));
            vec3 warm=vec3(1.32,.835,.47);
            vec3 gel=mix(bounce,warm,golden);
            float level=mix(.83,.57,front*fight);
            level*=1.-.42*blackout;
            level*=1.-dim*.14;
            level*=1.-.23*smoothstep(1.673,3.234,p.z);
            c*=mix(gel,vec3(.96,.966,.977),cold)*mix(level,.853,cold);
            c*=1.-.247*darkPlate*(1.-.57*dim);
            if(hardware)c*=1.-cold*.48;
            if(mat==68.)c*=1.-aft*.67;
            c+=golden*(color+.044)*practical*(.123*worklight+.28*action*pow(sat(dot(n,normalize(vec3(-.66,.47,.625)))),2.));
            if(mat>=41. && mat<=46.)c*=1.+.37*action*golden;
            if(mat==69.){
                float petal=.19+.75*sat(dot(n,normalize(vec3(-.41,.38,.79))));
                c=petal*color+vec3(.064,.017,.011)*pow(fres,2.);
            }
            if(dim>.0){
                float ramp=exp(-sq((p.y-6.469)*.266)-sq((x-1.163)*.798));
                c+=color*vec3(.263,.279,.288)*dim*ramp*sat(n.z*.84+.159);
                float cone=exp(-sq((p.y+1.588)*.619)-sq(p.x*.61)-sq((p.z+2.32)*.764));
                c+=color*vec3(.256,.302,.321)*dim*cone*(.14+.84*sat(n.z));
                float rimLED=pow(sat(dot(n,normalize(vec3(-.83,.44,.327)))),3.);
                c+=vec3(.097,.126,.146)*dim*cone*rimLED;
            }
            if (golden>.0) {
                float beam=exp(-sq((p.x+.245)*.926)-sq((p.y+2.28)*.556)-sq((p.z-.16)*1.1));
                vec3 key=normalize(vec3(-.572,-.67,.536));
                c+=vec3(.331,.282,.19)*color*golden*beam*(.224+1.45*sat(dot(n,key)));
                c*=1.-.22*golden*exp(-sq((p.y-1.779)*.62)-sq((p.z-1.832)*.49));
            }
        }
    }
    """


class Petals:
    """The loose roses leave the bouquet in one burst, settle and stop rotating."""
    def __init__(self,n=297):
        rng=np.random.default_rng(22718)
        q=self.q=rng.random((n,12),dtype='f')
        # Rolled lip, narrow heel and offset centreline. Each petal is curved, not emissive.
        profile=np.array([(-.66,.13,.16),(-.41,.58,.23),(.06,.68,.28),(.46,.53,.35),(.64,.21,.49)],'f')
        p=np.empty((n,5,3,3),'f')
        p[:,:,:,0]=profile[None,:,0,None]
        p[:,:,:,1]=profile[None,:,1,None]*np.array([-1,0,1])[None,None,:]
        p[:,:,:,1]+=(q[:,1]-.55)[:,None,None]*.22
        p[:,:,:,2]=profile[None,:,2,None]*np.array([.91,.14,1])[None,None,:]
        p[:,1:4,1,2]=0.
        p*= (.017+.034*q[:,0,None,None,None])
        p[:,4,1,0]*=.791
        quads=np.stack([p[:,:-1,:-1],p[:,:-1,1:],p[:,1:,1:],p[:,1:,:-1]],axis=3)
        x=quads[:,:,:,[0,1,2,0,2,3]].reshape(n,-1,3,3)
        v=np.zeros((n,x.shape[1],3,12),'f')
        norm=np.cross(x[:,:,1]-x[:,:,0],x[:,:,2]-x[:,:,0])
        norm/=np.maximum(1.e-8,np.linalg.norm(norm,axis=2,keepdims=True))
        v[:,:,:,:3]=x;v[:,:,:,3:6]=norm[:,:,None,:]
        v[:,:,:,6:9]=np.array([.682,.014,.019])*(.25+q[:,5,None,None,None]*.69)
        v[:,:,:,9]=69.
        self.base=v[:,:,:,:6].copy().reshape(n,-1,3)
        self.v=v.reshape(n,-1,12)
        self.rest=None
        birth=1901.45+q[:,7]*2.04
        v=np.clip((birth-1900.93)/4.16,0.,1.)
        lift=v*v*(3.-2.*v)
        self.release=(1.849+lift*(-1.659+.41*np.sin(birth*.51)-.681),
                      -3.515+lift*(-.041+.64*np.sin(birth*.272)),
                      -1.514+lift*(2.016+.314*np.sin(birth*.355)-.623)+.108)
    def sample(self,t):
        if t>1923. and self.rest is not None:return self.rest
        q=self.q
        elapsed=np.clip(t-1901.45-q[:,7]*2.04,0.,24.)
        lift=1.-np.exp(-elapsed*.386)
        fall=np.clip((t-1919.36-.62*q[:,6])/(1.99+.49*q[:,8]),0.,1.)
        dt=elapsed*(1.-fall)+19.4*fall
        lift=lift*(1.-fall)+fall
        # The launch points follow the hand bouquet up and into the aisle.
        x=self.release[0]*(1.-lift)+(q[:,1]-.51)*3.86*lift
        y=self.release[1]*(1.-lift)+lift*(-3.55+(q[:,2]-.574)*6.75)
        z=self.release[2]*(1.-lift)+lift*(3.18*q[:,4]-1.33)
        osc=(1.-fall)*np.sin(dt*1.975+q[:,5]*5.26)*lift
        x+=.186*osc;y+=.294*osc;z+=.247*osc
        h=-2.643+.003*q[:,9]
        h+=.061*((np.abs(np.abs(x)-.765)<.065)|(np.abs(np.abs(x)-1.027)<.077))
        z=z+(h-z)*fall**2
        center=np.stack([x,y,z],axis=1)
        spin=q[:,2]*6.28+dt*(q[:,4]+.28)*2.85
        tilt=(1.-fall)*(dt*(q[:,3]+.49)*3.04+q[:,11]*6.28)
        c,s,r,e=np.cos(spin),np.sin(spin),np.cos(tilt),np.sin(tilt)
        rot=np.stack([c,s,s*0,-s*r,c*r,e,s*e,-c*e,r],axis=1).reshape(-1,3,3)
        self.v[:,:,:6]=(self.base@rot).reshape(len(q),-1,6)
        self.v[:,:,:3]+=center[:,None,:]
        self.v[elapsed<=0,:,:3]=0.
        out=self.v.reshape(-1,12)
        if t>1923.:self.rest=out.copy()
        return out

"""Procedural pressure garments, contact padding and pressure-bay fittings.
All thread, seam and wear coordinates live on their respective rigid bodies.
"""
from math import sin,cos,pi
import numpy as np
from kit import Kit,gun,silver,grey,coal,orange
import crew
from functools import lru_cache
INK=(.017,.022,.027)
BRASS=(.49,.314,.152)
RUBBER=(.045,.049,.052)
WHITE=(.66,.69,.68)
CLOTH=[(.146,.142,.134),(.862,.883,.897),(.33,.318,.243)]

def strip(x,y,z,base,mat,u=None,v=None,open_edge=False):
    """Bake tangents to the actual creases rather than assigning a faceted cylinder normal."""
    p=np.stack(np.broadcast_arrays(x,y,z),axis=2)
    along=np.gradient(p,axis=0)
    across=np.gradient(p,axis=1)
    if not open_edge:across[:,0]=across[:,-1]=p[:,1]-p[:,-2]
    n=np.cross(across,along)
    n/=np.maximum(1.e-9,np.linalg.norm(n,axis=2,keepdims=True))
    a=np.empty((*p.shape[:2],12),'f')
    a[:,:,:3]=p;a[:,:,3:6]=n;a[:,:,6:9]=base;a[:,:,9]=mat
    a[:,:,10]=p[:,:,0] if u is None else u
    a[:,:,11]=p[:,:,2] if v is None else v
    q=np.stack((a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]),axis=2)
    return np.ascontiguousarray(q[:,:,[0,1,2,0,2,3]].reshape(-1,12))

def skin(profile,c,m,N=20,x0=0.,y0=0.):
    z,x,y=np.array(profile).T[:,:,None]
    a=np.linspace(0.,2*pi,N+1)[None,:]
    return strip(x0+x*np.cos(a),y0+y*np.sin(a),z,c,m,.1*a,z)

def ripples(k,part,side):
    # The insulated underlayers run beneath the hard components. Shorter tension
    # folds stack near the bend while longer diagonal creases link shoulder to cuff.
    keys=[
        [(-.085,.015),(-.058,.157),(.045,.185),(.122,.18),(.178,.168),(.224,.174),(.32,.195),(.416,.223),(.476,.219),(.542,.151),(.58,.094)],
        [(-.08,.015),(-.061,.056),(-.032,.085),(.014,.099),(.069,.094),(.168,.08),(.219,.079),(.298,.068),(.334,.044),(.351,.009)],
        [(-.052,.009),(-.025,.052),(.012,.068),(.081,.075),(.142,.066),(.178,.063),(.216,.06),(.238,.042)],
        [(-.059,.008),(-.019,.088),(.081,.105),(.16,.098),(.24,.091),(.35,.082),(.413,.078),(.469,.018)],
        [(-.057,.014),(-.028,.065),(.012,.081),(.086,.077),(.154,.087),(.217,.079),(.283,.072),(.316,.068)]]
    lengths,r=np.array(keys[part]).T
    a=np.linspace(0.,2*pi,(33 if part==0 else 17))[None,:]
    q=np.linspace(lengths[0],lengths[-1],(41 if part==0 else 24))[:,None]
    radius=np.interp(q,lengths,r)
    phase=k*1.83+part*.82+side*.416
    z=q+.004*np.sin(3*a+phase+11*q)
    folds=4.15*np.sin(a+phase+q*13.)+1.46*np.sin(3*a-4*q)+.65*np.sin(4*a-8*q+phase)
    w=q*113.+folds
    pressure=(.38+.62*np.sin(a+q*7.+phase)**2)*np.clip((radius-.03)/.041,0.,1.)
    creases=pressure*(.0048*np.sin(w)-.0021*np.sin(2*w+.53)+.0037*np.sin(24*q+3*a+phase))
    ridges=(.76+.22*np.cos(w+.75)+.12*np.sin(w*1.61))*.96
    # Secondary folds double back into the compression side of the joint.
    tuck=(.5+.5*np.cos(a+phase+q*4.))**4
    accordion=pressure*tuck*(.0067*np.sin(w*1.43)-.0035*np.cos(w*.69))
    s=radius+creases+accordion
    base=np.array(CLOTH[k])[None,None,:]*(.31+.73*ridges[...,None]+22.*accordion[...,None])
    if not part:
        s*=1.+.017*np.cos(a*4)
    return strip(s*np.cos(a),s*np.sin(a)*(.66 if part==0 else 1.),z,base,41+k,(.17 if not part else .08)*a,z)

def visor(k):
    b=Kit()
    # Laminated pressure dome, black gasket, titanium lip and a flush support strut.
    shell=(.509,.521,.517) if k==0 else (.779,.748,.654) if k==1 else (.462,.432,.366)
    a=np.linspace(0.,2*pi,37)[None,:]
    p=np.linspace(-1.561,1.562,21)[:,None]
    out=[strip(.151*np.cos(p)*np.cos(a),.171*np.cos(p)*np.sin(a)-.005,.159*np.sin(p),shell,44,.16*a,.16*p)]
    az=np.linspace(-1.318,1.318,37)[None,:]
    for lo,hi,m,c,r in [(-.566,.511,44,INK,1.),(-.531,.477,45,gun,1.009),(-.483,.442,44,INK,1.019),(-.449,.409,46,INK,1.028)]:
        ang=az*(1. if lo<-.55 else .977 if m==45 else .955 if m==44 else .913)
        alt=np.linspace(lo,hi,(12 if m==46 else 3))[:,None]*(1.-.17*ang**2)
        nx=np.cos(alt)*np.sin(ang)
        ny=np.cos(alt)*np.cos(ang)
        out.append(strip(.161*r*nx,.188*r*ny+.008,.187*r*np.sin(alt)-.003,c,m,ang,alt,True))
    for s in (-1,1):
        crew._earcap(b,s,BRASS)
        for j in range(9):
            ang=j*2*pi/9.
            b.box(0,s*.169,.045*sin(ang)-.013,.008,.005,.006,INK,44,t=.045*cos(ang))
        b.box(0,s*.171,-.013,.013,.046,.036,INK,44)
        for z in (-.021,-.013,-.005):b.box(0,s*.179,z,.004,.031,.004,grey,45)
        for j in range(4):
            b.box(0,s*.072,-.038-j*.012,.058,.018,.005,gun,44,t=-.136)
        for y in (-.089,-.108):
            b.beam((s*.102,y,.08),(s*.136,.026,.068),.013,grey,45,.009)
        for j in range(5):
            b.box(0,s*(.07+.013*j),.078,.008,.012,.011,INK,44,t=.149-.011*j)
    for j in range(5):
        # Raised transverse visor hinge and check lamps on the back of the dome.
        y=-.162+.008*j
        z=.048+.014*j
        b.box(0,0,z,.091,.017,.009,gun,45,t=y)
    for z in (-.1,.103):
        b.box(0,0,z,.124,.034,.032,gun,45,t=.148)
        b.box(0,0,z,.103,.012,.026,INK,44,t=.17)
        if z>0:b.box(0,0,z,.084,.007,.008,(1.32,1.61,1.75),3,t=.178)
        else:
            for j in range(7):b.box(0,(j-3)*.014,z,.004,.008,.025,silver,45,t=.179)
    for j in range(3):
        b.box(0,0,.012-.021*j,.093,.017,.015,INK,44,t=-.171)
        b.box(0,-.023,.012-.021*j,.029,.006,.003,(.33,.97,.78) if j==1 else orange,3,t=-.183)
    for z in (.033,.049,-.077):
        phi=np.linspace(pi*.914,pi*2.086,22)[None,:]
        t=np.array([z-.002,z+.002])[:,None]
        r=np.sqrt(1.-(t/.159)**2)
        out.append(strip(.153*r*np.cos(phi),.173*r*np.sin(phi)-.005,t,BRASS if z==.049 else INK,45,.16*phi,t,True))
    out.append(b.arrays())
    dome=np.vstack(out)
    dome[:,:3]*=(.872,.886,.938)
    dome[:,2]-=.017
    dome[:,3:6]/=(.872,.886,.938)
    dome[:,3:6]/=np.maximum(.001,np.linalg.norm(dome[:,3:6],axis=1,keepdims=True))
    return dome

@lru_cache(maxsize=2)
def glove(s):
    out=[skin([(.218,.049,.05),(.232,.057,.051),(.248,.042,.047),(.265,.037,.046),(.287,.034,.052),(.311,.026,.05),(.323,.015,.043)],RUBBER,44,14)]
    b=Kit()
    for j in range(4):
        # Segmented padding over the metacarpals and gathers at the wrist.
        y=(j-1.5)*.022
        x=s*(.034-abs(y)*.25)
        b.box(0,x,.29,.013,.019,.033,grey,45,t=y)
        for h in (.283,.292):
            b.box(0,x+s*.007,h,.003,.017,.003,INK,44,t=y)
    for j in range(3):
        b.ring(.051-j*.002,.234+j*.006,.003,.006,RUBBER if j%2 else BRASS,45,15)
    out.append(b.arrays())
    for j in range(4):
        t=np.linspace(0.,1.,7)[:,None]
        a=np.linspace(0.,2*pi,9)[None,:]
        radius=.013*(.92+.08*np.cos(16*t))*np.sqrt(np.minimum(1.,(1.-t)*4.))
        h=(.053,.074,.088,.078)[j]
        x=s*(.012-.009*t-.048*t*t+radius*np.cos(a))
        y=(j-1.5)*(.023+.003*t)+radius*np.sin(a)
        z=.302+t*h+np.cos(a)*radius*t*.85
        out.append(strip(x,y,z,RUBBER,44,.015*a,t*h))
    t=np.linspace(.0,1.,6)[:,None]
    a=np.linspace(.0,2*pi,9)[None,:]
    r=.018*np.sqrt(np.minimum(1.,(1.-t)*3.))
    out.append(strip(s*(-.007-.048*t+np.cos(a)*r),.03+.037*np.sin(2.43*t)+np.sin(a)*r,.256+.065*t,RUBBER,44))
    return np.vstack(out)

def piece(i,k,src):
    part=(k-2)%5 if k>=2 else -1
    if k==1:return visor(i)
    if part==4:
        # Compression soles, tread cuts, ankle cuff and alternating fabric eye stays.
        b=Kit()
        for j in range(6):
            y=-.068+j*.042
            for sign in (-1,1):
                b.beam((sign*.008,y,-.075),(sign*.064,y+.014,-.075),.021,INK,44,.009)
        b.ring(.066,.082,.012,.033,BRASS,45,14)
        b.ring(.066,.111,.008,.029,INK,44,14)
        return np.vstack((src,b.arrays()))
    s=-1 if k<7 else 1
    # Retain chest modules and webbing along with cuff electronics. Remove the
    # original flat sleeve panels so elbow folds do not clip through each other.
    tri=src.reshape(-1,3,12)
    c=tri[:,:,:3].mean(1)
    mask=~np.isin(tri[:,0,9],np.array([5.5,5.57],dtype='f'))
    if part==1:mask&=(c[:,2]<.239)
    old=tri[mask].reshape(-1,12).copy()
    old[old[:,9]==5.,9]=45
    out=[old,ripples(i,part+1,s)]
    b=Kit()
    if part==1:

        for j in range(3):b.ring(.062,.209+j*.013,.006,.009,BRASS if j==1 else grey,45,18)

    if part==0:
        for z in (.118,.13):b.ring(.091,z,.014,.008,INK if z==.13 else BRASS,45,20)
    if part==2:
        # Outer thigh tool wallet retained by a loop. Stitch bands follow the leg.
        b.box(0,s*.088,.195,.051,.124,.168,CLOTH[i],44)
        b.box(0,s*.114,.191,.019,.116,.117,gun,45)
        b.box(0,s*.118,.149,.031,.135,.06,CLOTH[i],44)
        b.box(0,s*.139,.182,.008,.033,.076,RUBBER,44)
        b.box(0,s*.145,.189,.009,.041,.022,BRASS,45)
    if part==3:
        b.box(0,0,.034,.098,.046,.106,gun,45,t=-.072)
        b.box(0,0,.034,.073,.017,.084,RUBBER,44,t=-.094)
        for j in range(3):b.box(0,0,.006+j*.025,.056,.008,.009,grey,45,t=-.106)
        b.ring(.083,.093,.016,.019,RUBBER,44,16)
    if k==0:
        for j in range(3):b.ring(.138,.544+j*.012,.012,.01,BRASS if j==1 else gun,45,26)
        # Tether clips and locking jaws along each side of the chest.
        for side in (-1,1):
            for j in range(7):
                b.box(0,side*.154,.184+j*.033,.043,.023,.018,INK if j%3 else grey,45,t=.14)
                b.box(0,side*.153,.185+j*.033,.027,.011,.007,silver,45,t=.154)
            for y in (-.234,.166):
                for j in range(4):b.box(0,side*.098,.405+j*.013,.019,.017,.006,gun,45,t=y)
            for j in range(4):
                b.box(0,side*.025,.468+j*.012,.042,.016,.007,INK,45,t=.143)
            crew._cable(b,(side*.134,.144,.35),(side*.141,.12,.14),(side*.053,.079,-.061),.008,RUBBER)
            crew._cable(b,(side*.144,.146,.459),(side*.156,-.159,.558),(side*.03,-.011,.105),.014,gun)
    out.append(b.arrays())
    # The moving hand is the final contiguous submesh of each forearm.
    if part==1:out.append(glove(s))
    return np.vstack(out)


@lru_cache(maxsize=2)
def _knuckles(s):
    g=glove(s)
    thumb=len(g)-5*8*6
    start=thumb-4*6*8*6
    span=slice(start,thumb)
    # Finger roots share a hinge, the second row follows each finger's length.
    knuckle=np.repeat(np.array([.326,.336,.342,.337],dtype='f'),6*8*6)
    spread=np.repeat(np.array([-.018,-.006,.003,.019],dtype='f'),6*8*6)
    curl=np.repeat(np.array([1.18,1.07,.969,.79],dtype='f'),6*8*6)
    return span,knuckle,spread,curl


def flex(arm,s,grip,pitch,twist):
    """Local distal and proximal hinges. Rebuild from rest even after a seek."""
    g=glove(s)
    hand=arm[-len(g):]
    span,knuckle,spread,curl=_knuckles(s)
    f=hand[span]
    def bend(a,x0,z0,angle):
        co,si=np.cos(angle),np.sin(angle)
        x=a[:,0]-x0
        z=a[:,2]-z0
        a[:,0]=x0+x*co+z*si
        a[:,2]=z0+z*co-x*si
        nx=a[:,3].copy()
        a[:,3]=nx*co+a[:,5]*si
        a[:,5]=a[:,5]*co-nx*si
    # Skin across the second knuckle to avoid a gap at full flexion.
    w=np.clip((f[:,2]-knuckle+.004)*90.,0.,1.)
    f[:,1]+=spread*(1.-grip)*np.clip((f[:,2]-.303)*16.,0.,1.)
    # Relaxed hands extend the index first. The little and ring fingers
    # retain a bend in the middle joint even when the palm is fully opened.
    finger=np.clip(grip+(.97-grip)*(.82*(curl-.79)-.025),0.,1.)
    bend(f,0.,knuckle,s*(.36-.923*finger)*curl*w)
    bend(f,s*.012,.302,s*(.28-.86*finger)*curl)
    thumb=hand[span.stop:]
    bend(thumb,-s*.007,.256,s*(.216-.681*grip))
    thumb[:,1]-=.022*grip*np.clip((thumb[:,2]-.256)*19.,0.,1.)
    bend(hand,0.,.233,s*pitch)
    c,d=cos(twist),sin(twist)
    for j in (0,3):
        x=hand[:,j].copy()
        hand[:,j]=c*x-d*hand[:,j+1]
        hand[:,j+1]=d*x+c*hand[:,j+1]


def shader():
    return r"""
    if(interior>.5 && mat>=41. && mat<=49. && abs(pos.y+103.)<12.){
        vec3 L=pos+vec3(0.,103.,0.);
        vec3 rw=reflect(-v,n);
        vec3 key=normalize(vec3(-.613,-.57,.69));
        vec3 stripLight=normalize(vec3(.74,.76,.48));
        float glow=exp(-sq((time-1900.51)*2.1));
        float warning=smoothstep(1897.3,1898.7,time)*(1.-smoothstep(1916.,1920.,time))*smoothstep(.22,.9,sin((time-1900.)*7.5));
        float direct=sat(dot(n,key));
        float back=sat(dot(n,stripLight));
        vec3 k=mix(vec3(1.17,.811,.518),vec3(.78,.96,1.18),smoothstep(3.9,5.6,L.y));
        vec3 fill=vec3(.22,.367,.475);
        vec3 a=vec3(.096,.123,.139)+k*(direct*.586+.37*glow)+back*fill;
        a+=vec3(.37,.042,.004)*warning*sat(dot(n,normalize(vec3(.16,-.93,.31))));
        float rim=pow(fres,3.1);
        if(mat<44.){
            vec2 st=uv*vec2(198.,221.);
            float fade=1.-smoothstep(.29,1.9,max(fwidth(st.x),fwidth(st.y)));
            vec2 weave=sin(st*6.2831);
            float cloth=.784+.163*n2(st*.27)+.187*n2(st*2.6)+.107*fade*weave.x*weave.y;
            vec2 seam=abs(fract(uv*vec2(3.97887,5.8))-.5);
            float cord=(1.-smoothstep(.003,.014,seam.x))*(.85+.15*cos(st.y*8.));
            float thread=1.-smoothstep(.001,.004,abs(seam.x-.018));
            float stitches=smoothstep(.32,.63,.5+.5*cos(st.y*5.8));
            cloth*=1.-.55*cord+thread*(.08+.25*stitches)*fade;
            // Macro wear follows the UVs through the arm rotations.
            cloth*=.902+.182*n2(uv*vec2(42.,18.));
            float sheen=pow(sat(dot(normalize(v+key),n)),18.);
            if(mat==43.){
                vec2 p=floor(uv*125.)*.161;
                float blot=n2(p*.95)+.74*n2(p*3.43);
                cloth*=mix(.62,1.36,smoothstep(.781,1.22,blot));
            }
            c=color*cloth*a+vec3(.17,.191,.207)*rim*(.22+direct+.47*back)+.042*k*sheen*(.72+fade*.41);
            if(mat==42.) c+=vec3(.068,.119,.151)*(.7+.8*back);
            if(mat==41.) c*=vec3(.831,.903,.994);
        }else{
            float rough=.67+.265*n2(uv*445.)+.13*n3(L*137.);
            vec3 roof=L+rw*(3.08-L.z)/max(.025,rw.z);
            float bar=smoothstep(.012,.26,rw.z)*(1.-smoothstep(.07,.239,abs(abs(roof.x)-2.92)));
            bar*=smoothstep(.06,.13,abs(fract(roof.y/1.92)-.5));
            float band=pow(sat(dot(rw,key)),mat==45.?61.:23.);
            float wall=pow(sat(dot(rw,stripLight)),39.);
            c=color*a*rough+(.07+.33*float(mat==45.))*(band*k+wall*fill+bar*k)+fill*rim*.23;
            if(mat==46.){
                // Curved glass reflects the front display bank and ceiling rows in parallax.
                vec3 hit=L+rw*((2.1-L.y)/max(.025,rw.y));
                float station=smoothstep(.05,.32,rw.y)*(1.-smoothstep(.23,.32,abs(hit.z-1.19)))
                    *(1.-smoothstep(.28,.38,abs(fract(hit.x/1.68+.5)-.5)))*(1.-smoothstep(2.19,2.39,abs(hit.x)));
                float leds=(.36+.64*n2(floor(hit.xy*vec2(17.,47.))))*(.75+.25*sin(hit.z*72.));
                vec2 edge=abs(uv);float lip=smoothstep(.85,1.2,edge.x)+smoothstep(.297,.463,edge.y);
                float scratch=pow(n2(uv*vec2(219.,22.)),7.);
                float highlight=pow(sat(dot(rw,key)),220.);
                c=mix(vec3(.001,.006,.009),vec3(.018,.052,.068),sat(rw.z*.74+.32));
                c+=k*(.119*band+1.48*highlight+bar*1.49)+fill*(wall+.71*station*leds);
                c+=vec3(.109,.139,.161)*(.32+rim*3.)*(.32+.7*lip);
                c+=.203*vec3(.287,.48,.63)*scratch*(.52+rw.z*.4);
                c+=vec3(.37,.039,.008)*warning*pow(sat(rw.x),6.);
                // Secondary window catch and tight grazing reflection on the visor seal.
                vec3 wallHit=L+rw*((-5.11-L.y)/min(-.02,rw.y));
                float crossbar=smoothstep(.16,.35,-rw.y)*(1.-smoothstep(.036,.15,abs(wallHit.z-.82)));
                crossbar*=1.-smoothstep(.37,.44,abs(fract(wallHit.x/1.41)-.5));
                c+=crossbar*vec3(.86,1.04,1.18)+vec3(.27,.36,.46)*pow(fres,5.3);
                c+=vec3(.88,.38,.102)*(.029+.73*glow)*pow(sat(dot(rw,normalize(vec3(-1.42,2.27,.15)-L))),16.);
                c*=rough;
            }
        }
    }
    """


def cabin(b,B):
    """Wall liners, coolant feeds, tie-rail mounts, clamped conduits and control stacks."""
    steel=(.24,.256,.246)
    amber=(1.76,.58,.091)
    aqua=(.18,.93,.91)
    for bay in range(-5,5):
        y=1.92*(bay+.5)
        for side in (-1,1):
            # Diagonal tie rails support the dark overhead electronics pallets.
            x=side*4.59
            B(x,y,2.344,.38,1.732,.294,INK,47)
            B(x-side*.203,y,2.351,.036,1.654,.237,steel,47)
            for j in range(3):
                B(x-side*.229,y+(j-1)*.538,2.341,.022,.493,.193,RUBBER,47)
                for h in (-1,1):
                    B(x-side*.244,y+(j-1)*.538,2.329+.067*h,.017,.406,.019,BRASS,47)
            for j in range(4):
                offset=1.947+j*.084
                B(x-side*.057,y,offset,.074,1.903,.069,(grey,INK,BRASS,steel)[j],47)
                B(x-side*.057,y+.711,offset,.091,.125,.081,gun,47)
            for h in (.501,-.443):
                b.beam((x-.091*side,y+h,1.92),(side*4.1,y+h,2.668),.059,gun,47,.107)
                B(side*4.344,y+h,2.246,.057,.144,.137,BRASS,47)
                B(side*4.313,y+h,2.24,.012,.06,.054,INK,47)
            # A recessed service panel with latch rail and four pull tabs.
            x=side*5.322
            B(x,y+.274,.128,.11,.893,1.272,INK,47)
            B(x-side*.057,y+.274,.128,.023,.856,1.224,steel,47)
            B(x-side*.079,y+.274,.128,.028,.791,1.148,gun,47)
            B(x-side*.107,y+.449,.457,.036,.241,.212,RUBBER,47)
            for j in range(6):
                B(x-side*.133,y+.432,.397+.025*j,.017,.152,.009,BRASS if j==1 else grey,47)
            for h in (-1,1):
                B(x-side*.085,y+.274+.36*h,.113,.035,.036,1.057,coal,47)
                B(x-side*.124,y+.28,-.339,.042,.494,.047,BRASS,47)
                for k in (-1,1):
                    B(x-side*.115,y+.274+.312*h,.117+.454*k,.042,.053,.113,INK,47)
                    B(x-side*.144,y+.274+.312*h,.117+.454*k,.024,.038,.062,silver,47)
            for j in range(3):
                B(x-side*.143,y+.376+j*.058,.302,.017,.037,.015,amber if bay%4==1 else aqua,3)
            # Suspended hose with insulated black inner sleeve.
            if abs(bay)<4:
                for j in range(3):
                    crew._cable(b,(side*(4.54+j*.079),y-.776,1.976),(side*(4.93+j*.079),y+.704,1.93),
                        (-side*(.018+.061*j),.16,-(.199+.151*j)),.043,(INK,gun,BRASS)[j])
            # Individual LED diffuser blades and heat shields.
            for h in (-1,1):
                B(side*2.91+h*.192,y,3.124,.028,1.45,.123,grey,47)
                B(side*2.91,y+h*.74,3.098,.351,.053,.077,grey,47)
            for j in range(8):
                B(side*2.91,y+(j-3.5)*.173,3.087,.303,.008,.017,BRASS if j%4==1 else coal,47)
            # Seat and cargo rail details, lighted node every second section.
            B(side*1.024,y,-2.627,.11,1.911,.035,coal,47)
            B(side*1.024,y,-2.601,.065,1.907,.021,grey,47)
            for j in range(9):
                B(side*1.024,y+(j-4)*.198,-2.588,.042,.115,.012,RUBBER,47)
            B(side*5.17,y,-1.874,.288,1.791,.263,steel,47)
            for j in range(3):
                B(side*5.019,y+(j-1)*.534,-1.874,.027,.492,.208,coal,47)
                B(side*4.992,y+(j-1)*.534,-1.823,.036,.434,.017,BRASS,47)
    # Numbered utility boxes and bundled protected cables behind the movement corridor.
    for side in (-1,1):
        for x in (1.26,2.17,3.96):
            z=2.375 if x<3.9 else 1.914
            y=2.187 if x<3.9 else 2.143
            B(x*side,y,z,.579,.462,.553,INK,47)
            B(x*side,y-.242,z,.52,.045,.518,steel,47)
            B(x*side,y-.27,z,.447,.024,.38,coal,47)
            for j in range(9):
                B(x*side,y-.289,z+(j-4)*.034,.382,.021,.018,grey if j%4 else BRASS,47)
            for j in range(4):
                B((x+.211)*side,y-.292,z+.064*j-.166,.024,.009,.027,amber if j==1 else gun,3)
                crew._cable(b,((x+.051*j)*side,y-.181,z+.23),((x+.19+.036*j)*side,y+.094,3.263),
                    (side*.128,-.198,.053),.023,INK if j%3 else BRASS)
            crew.sticker(b,8,x*side,y-.311,z+.195,.198,.074,4.5)
        # Grab handle by the screen. Bright standoffs read against the dark bulkhead.
        for z in (1.58,-1.34):
            B(2.714*side,2.064,z,.098,.418,.126,BRASS,47)
        B(2.714*side,1.897,.123,.049,.051,2.902,steel,47)
        for j in range(7):
            B(2.714*side,1.897,-1.091+.393*j,.074,.074,.091,INK,47)
        for x in (-1.68,0.,1.68):
            B(x+side*.617,1.977,1.192,.041,.051,.601,INK,47)
            for j in range(7):
                B(x+side*.618,1.937,.946+j*.053,.029,.037,.032,BRASS if j==2 else grey,47)
                B(x+side*.618,1.914,.946+j*.053,.017,.008,.006,aqua if j==3 else coal,3)

def fasteners(b,B):
    # A separate pair of slide catches, corner keepers and warning stripe on each face.
    for s in (-1,1):
        for side in (-1,1):
            for j in (-1,1):
                B(.771*s,.356*side,.381*j,.093,.165,.152,INK,47)
                B(.82*s,.356*side,.381*j,.023,.125,.103,grey,47)
                B(.834*s,.356*side,.381*j,.018,.081,.064,BRASS,47)
                B(.848*s,.356*side,.381*j,.012,.041,.046,INK,47)
        for x in (-.589,.589):
            B(x,s*.582,.293,.154,.062,.227,INK,47)
            B(x,s*.623,.298,.117,.022,.186,grey,47)
            B(x,s*.647,.296,.092,.031,.121,RUBBER,47)
            B(x,s*.668,.287,.069,.018,.057,BRASS,47)
            B(x,s*.677,.339,.068,.015,.022,silver,47)
        for h in (-1,1):
            B(.206*h,.048,.575,.281,.846,.072,grey,47)
            B(.206*h,.048,.618,.233,.758,.027,INK,47)
            for j in range(7):
                B(.206*h,-.25+.1*j,.635,.201,.06,.019,gun,47)
            B(.433*h,s*.574,-.172,.084,.068,.129,coal,47)
        for j in range(14):
            b.beam((-.36+j*.054,.584*s,-.062),(-.326+j*.054,.584*s,-.011),.023,orange if j%4 else BRASS,47,.013)

def treatment():
    return r"""
    if(interior>.5 && abs(pos.y+103.)<12. && (mat==47.||mat==0.||mat==5.)){
        // Physical units. Panel pitch stays stable when dollying from one end of the car.
        vec3 L=pos+vec3(0.,103.,0.);
        vec2 uvwall=abs(n.z)>.65?L.xy:(abs(n.x)>.65?L.yz:L.xz);
        vec2 til=uvwall*vec2(1.037,1.69);
        vec2 cell=fract(til+.047);
        vec2 edge=min(cell,1.-cell);
        float pad=min(edge.x,edge.y);
        float seam=1.-smoothstep(.002,.006,pad);
        float bevel=smoothstep(.003,.009,pad)*(1.-smoothstep(.009,.016,pad));
        vec2 bolt=edge-vec2(.025,.039);
        float rivet=1.-smoothstep(.006,.011,length(bolt));
        float mask=1.-smoothstep(.9,2.4,abs(L.x)*.27+abs(L.y)*.14);
        float dust=n2(uvwall*81.)*.14+n2(uvwall*15.)*.29+n2(uvwall*3.6)*.43;
        float gain=.632+.421*dust+.159*n2(floor(til)*13.);
        float vein=pow(n2(uvwall*vec2(132.,11.)),6.);
        float abrasion=bevel*(.2+.4*dust)+.072*vein;
        float visible=1.-smoothstep(.006,.025,length(fwidth(uvwall)));
        vec3 key=normalize(vec3(-.65,-.43,.61));
        vec3 sky=vec3(.56,.848,.95);
        float cold=exp(-sq((L.x-1.37)*.44)-sq((L.y-2.27)*.44));
        float stripe=pow(sat(dot(reflect(-v,n),key)),38.);
        float top=pow(sat(n.z),6.);
        if(mat==47.){
            c=color*(vec3(.057,.085,.103)+vec3(.704,.526,.367)*sat(dot(n,key)) +.033*top);
            c+=sky*(.116*pow(fres,4.)+.21*stripe);
            c*=.81+.47*dust;
        }else{
            float grime=.42+.58*smoothstep(.015,.17,pad);
            float off=1.-mask*.34;
            float wet=pow(fres,4.)*n2(uvwall*2.19);
            c*=gain*(1.-visible*off*(.48*seam+.71*rivet+.31*(1.-grime)));
            c+=sky*(.028*wet+.079*stripe+.023*abrasion*visible);
        }
        c+=sky*cold*color*.147*sat(-n.y);
    }
    """

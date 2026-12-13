"""Secondary structure of SEV cable cars, modelled in the car's local frame.

Everything is geometry, including the bellows, radiator blades and deck furniture.
The authored glass, cargo door, pod serials and paintwork stay on the primary hull.
Distances in metres. Each quad remains a consecutive pair of triangles.
"""
from functools import lru_cache
from math import sin,cos,pi
import numpy as np
from kit import Kit,patch,coal,gun,grey,silver,circles

porcelain=(.61,.625,.575)
aluminium=(.405,.428,.424)
slate=(.17,.197,.202)
black=(.017,.026,.032)
brass=(.53,.308,.137)
oxide=(.435,.089,.026)
amber=(2.45,.53,.036)
cool=(1.42,2.05,2.22)

class Face(Kit):
    """Model on a tangent plane. +d goes towards the viewer."""
    def __init__(self,axes='xyz',flip=1):
        super().__init__()
        self.axes=axes
        self.flip=flip

    def mesh(self):
        a=self.arrays()
        for i in (0,3):
            a[:,i+2]*=self.flip
            a[:,i:i+3]=a[:,[i+self.axes.index(c) for c in 'xyz']]
        return a

    def bar(self,u,v,d,w,h,t,c,m=0):
        self.box(0,u,d,w,h,t,c,m,t=v)

    def skin(self,u,v,d,w,h,c,m=0):
        self.quad([(u+i*w*.5,v+j*h*.5,d) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],c,m,(0.,0.,1.))

    def decal(self,u,v,d,w,h,name,g=1.):
        patch(self,name,[(u+i*w*.5,v+j*h*.5,d) for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))],g)

    def cover(self,u,v,d,w,h,t,cut,c,edge=None,bevel=None):
        # Octagonal stamped lid. d is the outermost face of the lid.
        bevel=bevel or min(.55*cut,.48*t,.083)
        def contour(z,s):
            x=w*.5-s
            y=h*.5-s
            k=cut-s*.54
            return [(u+a,v+b,z) for a,b in (
                (-x+k,-y),(x-k,-y),(x,-y+k),(x,y-k),
                (x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k))]
        base=contour(d-t,0)
        rim=contour(d-bevel,0)
        lid=contour(d,bevel)
        for i in range(8):
            j=i-1
            self.quad((base[j],base[i],rim[i],rim[j]),edge or gun)
            self.quad((rim[j],rim[i],lid[i],lid[j]),c,5)
        for i in (1,3,5):
            self.quad((lid[0],*lid[i:i+3]),c,0,(0.,0.,1.))

    def lathe(self,u,v,steps,n=12):
        """Turn a profile from a list of (d, radius, colour[, material]) stations."""
        a=circles(n,pi/n)
        cs=np.cos(a);sn=np.sin(a)
        d0,r0=steps[0][:2]
        def row(d,r):
            return np.column_stack((u+r*cs,v+r*sn,np.full(n,d)))
        prev=row(d0,r0)
        for d,r,c,*m in steps[1:]:
            p=row(d,r)
            inv=1./max(1.e-6,np.hypot(d-d0,r-r0))
            nx=(d-d0)*inv
            nz=(r0-r)*inv
            normals=np.column_stack((nx*cs,nx*sn,np.full(n,nz)))
            for i in range(n):
                l=normals[i-1];q=normals[i]
                self.quad((prev[i-1],prev[i],p[i],p[i-1]),c,*m,normal=(l,q,q,l))
            prev=p;d0=d;r0=r

    def grille(self,u,v,d,w,h,n,base=black,blade=slate):
        self.bar(u,v,d-.045,w,h,.09,base)
        pitch=(h-.052)/n
        for i in range(n):
            y=v+h*.5-.04-pitch*i
            self.quad(((u-w*.47,y,d+.005),(u+w*.47,y,d+.005),
                       (u+w*.47,y-pitch*.52,d+.071),(u-w*.47,y-pitch*.52,d+.071)),blade,5)
        for s in (-1,1):
            self.bar(u+w*.487*s,v,d+.024,.036,h,.078,grey)

    def pipe(self,points,w,c):
        for p,q in zip(points,points[1:]):
            self.beam(p,q,w,c)

def truck():
    """One bogie. Two tether guides and the two plumes sit on different centres."""
    t=Face()
    f=Face('xzy')
    s=Face('yzx')
    b=Face('xyz',-1)
    # Guide-roller carriage and two sleeved bearing cups on the roof.
    t.cover(13,14.05,5.575,3.68,2.76,.624,.42,slate)
    for u in (12.11,13.94):
        t.lathe(u,13.98,[(5.56,.813),(5.73,.813,gun),(5.81,.725,aluminium),
                      (5.81,.608,grey),(5.97,.551,slate),(6.05,.493,silver,5),
                      (6.05,.332,gun),(5.55,.332,black)],12)
        b.lathe(u,13.98,[(4.,.771),(4.47,.771,gun),(4.59,.655,grey),
                      (4.96,.631,slate),(5.07,.45,aluminium,5),(5.07,.314,coal)],12)
        for j in (-1,1):
            t.bar(u+.434*j,14.91,5.641,.187,.401,.151,gun)
            t.bar(u+.434*j,15.01,5.73,.11,.117,.035,silver,5)
        for z in (3.38,4.26,4.89):
            f.bar(u,z,15.56,1.09,.087,.117,aluminium)
        # Plated damper inside the deep C-shaped opening in the painted arm.
        f.bar(u,-.58,14.85,.69,4.55,.51,coal)
        t.lathe(u,15.223,[(-3.18,.263),(-1.82,.263,slate),(-1.71,.214,grey),
                          (-1.71,.147,silver),(.62,.147,aluminium,5),(.69,.242,grey),
                          (1.87,.242,gun)],8)
        for z in (-2.8,-1.84,.78,1.57):
            f.bar(u,z,15.31,.52,.103,.41,slate)
        f.pipe([(u-.23,1.76,15.19),(u-.409,1.31,15.22),(u-.409,-2.11,15.22),
                (u-.23,-2.56,15.15)],.067,brass if u<13 else grey)
    f.cover(13.017,-.577,15.514,.674,4.872,.87,.159,slate)
    f.grille(13.024,-.24,15.557,.44,1.819,11)
    for z in (-2.43,1.49):
        f.bar(13.01,z,15.58,.465,.196,.08,aluminium)
    for z in (-2.59,1.14):
        f.lathe(15.45,z,[(16.122,.362),(16.413,.362,gun),(16.475,.297,aluminium),
                         (16.475,.135,grey),(16.333,.135,black)],10)
    for z in (-3.217,3.244):
        f.bar(13.674,z,16.622,4.33,.072,.114,gun)
        for u in (11.97,13.58,15.153):
            f.bar(u,z,16.67,.201,.132,.127,aluminium)
    # Cast alloy cowl and thick inset louvres. Keep the asset's end plates clear.
    t.cover(17.603,14.045,4.183,3.159,4.912,.49,.505,aluminium,gun,.118)
    t.cover(17.603,14.045,4.222,2.66,4.43,.094,.369,gun)
    t.grille(17.594,13.951,4.269,2.304,3.066,13)
    for i in (-1,1):
        t.bar(17.6+i*.72,13.952,4.326,.078,3.19,.069,silver)
        t.bar(17.588,14.05+1.84*i,4.29,1.89,.195,.13,slate)
        t.bar(17.586,14.05+1.84*i,4.368,.441,.066,.032,aluminium,5)
    s.cover(14.04,-.293,19.58,5.28,7.393,.467,.462,slate)
    s.cover(14.04,-.184,19.761,4.784,6.51,.245,.266,porcelain,grey)
    s.decal(14.045,.994,19.771,4.456,3.44,'wall',.93)
    # Two slide bolts, a lifting handle and low-pressure return tubes on
    # the outboard panel break up its broad, otherwise featureless outline.
    s.cover(14.03,1.714,19.866,3.47,1.323,.114,.14,aluminium)
    s.decal(14.03,1.709,19.877,3.282,1.098,'arm',.79)
    s.cover(14.04,.528,19.862,.734,.736,.104,.109,grey)
    s.grille(14.04,.528,19.889,.563,.491,5)
    for j in (-1,1):
        s.bar(14.04+j*1.135,.545,19.819,1.128,.227,.123,coal)
        s.bar(14.04+j*1.135,.541,19.91,.615,.123,.091,aluminium)
        s.bar(14.04+j*1.97,1.033,19.861,.121,2.694,.164,slate)
        for v in (-.097,1.053,2.2):
            s.bar(14.04+j*1.97,v,19.947,.214,.123,.131,silver)
    for k in range(2):
        z=-.17-k*.159
        s.pipe([(12.38,z-.217,19.768),(12.58,z,19.918),
                (15.53,z,19.918),(15.73,z-.217,19.768)],.078,grey if k else brass)
    s.cover(14.054,-1.919,19.847,4.11,2.01,.134,.201,gun)
    for i in (-1,1):
        s.grille(14.054+i*.96,-1.924,19.901,1.758,1.63,10)
        s.bar(14.04+i*2.485,.092,19.622,.092,5.742,.106,aluminium)
        s.bar(14.04+i*2.266,-3.56,19.63,.172,.279,.123,amber,3)
        s.bar(14.04+i*2.074,3.176,19.638,.451,.141,.12,gun)
    # Service lock on face towards the nearest bogie.
    si=Face('xzy',-1)
    si.cover(17.607,.011,-11.26,3.03,6.21,.22,.222,slate)
    si.decal(17.607,.18,-11.25,2.69,5.56,'tech',.85)
    # A diagonal pair of gussets is visible only from the lateral side.
    si.cover(13.373,-.277,-10.237,2.873,5.943,.384,.266,slate)
    si.decal(13.385,-.201,-10.222,2.415,5.343,'mechanics',.935)
    for i in (-1,1):
        si.bar(17.607+i*1.21,-.073,-11.16,.137,5.54,.22,grey)
        si.bar(13.373+i*1.235,-.229,-10.21,.125,5.111,.251,grey)
        si.beam((14.52,-.24+i*2.118,-10.06),(12.302,-.24,-10.06),.198,grey)
        si.beam((14.81,-.22+i*2.53,-10.68),(16.16,-.22+i*2.53,-11.68),.293,slate)
    si.grille(17.61,-1.847,-11.197,2.173,1.882,9)
    si.decal(17.61,1.947,-11.225,2.129,1.093,'arm',.791)
    for u in (15.86,18.03):
        b.lathe(u,14.,[(4.545,1.),(4.73,.96,gun),(4.881,.792,grey),
                         (4.885,.711,slate),(4.977,.672,brass,5),(4.978,.56,coal),
                         (4.831,.466,(4.5,1.6,.41),3)],14)
        for a in circles(8,pi/8):
            x=u+cos(a)*.879;y=14.+sin(a)*.879
            b.beam((x,y,4.616),(u+cos(a)*.77,14.+sin(a)*.77,4.937),.089,slate)
        for j in (-1,1):
            b.bar(u,14+j*1.503,4.682,1.78,.316,.219,gun)
            b.skin(u,14+j*1.503,4.797,1.22,.074,brass)
    return np.vstack([a.mesh() for a in (t,f,s,si,b)])

def flank():
    s=Face('yzx')
    # Thick curved fairing between the running board and the deck.
    for j in (-1,1):
        s.bar(0,2.21 if j>0 else -2.56,11.809,20.902,.177,.235,slate)
        s.bar(0,2.105 if j>0 else -2.391,11.899,20.87,.052,.087,aluminium,5)
    for i in range(5):
        u=(i-2)*4.24
        s.cover(u,-.158,11.966,4.154,4.199,.357,.286,gun)
        s.cover(u,-.31,12.027,3.925,3.027,.107,.192,aluminium if i%2 else grey)
        s.bar(u,1.578,12.028,3.733,.498,.168,porcelain)
        s.decal(u,1.584,12.117,3.6,.348,'strip',.99)
        s.bar(u,-2.027,12.009,3.478,.151,.168,gun)
        for j in (-1,1):
            s.bar(u+j*1.753,-.375,12.067,.123,2.469,.153,silver)
            for v in (-1.35,.513):
                s.bar(u+j*1.753,v,12.154,.231,.218,.152,gun)
                s.skin(u+j*1.753,v,12.234,.101,.066,aluminium)
        if i in (0,4):
            s.grille(u,-.31,12.098,3.184,2.549,14,blade=grey)
            for j in (-1,1):
                s.bar(u+j*.631,-.31,12.147,.069,2.538,.076,aluminium)
        elif i in (1,3):
            s.decal(u,-.311,12.037,3.203,2.787,'sidewall',.95)
            s.bar(u,-1.393,12.073,2.975,.13,.092,gun)
            s.skin(u-1.083,-1.394,12.125,.641,.044,amber,3)
            s.bar(u+.902,-.94,12.073,.73,.524,.091,grey)
            s.grille(u+.902,-.94,12.157,.609,.368,4)
        else:
            s.cover(0,-.256,12.149,2.823,2.848,.135,.286,slate)
            s.cover(0,-.237,12.234,2.525,2.566,.11,.217,porcelain)
            s.decal(0,-.238,12.243,2.211,2.215,'hatch',1.13)
            s.bar(0,1.327,12.138,1.042,.224,.225,coal)
            s.skin(0,1.337,12.257,.859,.078,cool,3)
            for j in (-1,1):
                s.bar(1.337*j,-.219,12.217,.071,1.59,.071,gun)
                for k in (-1,1):
                    s.bar(1.337*j,-.219+k*.782,12.16,.117,.104,.185,slate)
        # Rolled joint, keyed into the roof overhang.
        bend=[(2.253,11.863),(2.932,11.457),(3.924,10.727),(5.103,9.915)]
        for k in range(3):
            v,d=bend[k];V,D=bend[k+1]
            s.quad([(u-2.092,v,d),(u+2.092,v,d),(u+2.092,V,D),(u-2.092,V,D)],
                   (grey,aluminium,slate)[k])
        s.pipe([(u-2.06,v,d) for v,d in bend],.077,slate)
        for j in range(3):
            v=3.173+j*.157
            d=11.314-j*.115
            s.bar(u,v,d,2.314,.081,.084,gun)
        # Belly skin follows the taper. Bright joint and a sill clamp at each seam.
        s.quad([(u-2.083,-3.16,11.51),(u+2.083,-3.16,11.51),
                (u+1.853,-7.478,9.947),(u-1.853,-7.478,9.947)],slate if i%2 else gun)
        s.beam((u-2.074,-3.157,11.545),(u-1.814,-7.413,9.993),.101,grey)
        s.bar(u,-2.785,11.699,1.285,.349,.318,gun)
        s.bar(u,-2.774,11.884,.779,.132,.149,grey)
    # Paired cooling return pipes under the sill with aluminium saddle clips.
    for j,col in enumerate((slate,brass)):
        v=-3.338-j*.24
        d=11.544-j*.078
        s.pipe([(-10.278,v-.475,d-.714),(-9.48,v,d),(9.48,v,d),(10.278,v-.475,d-.714)],.143,col)
    for i in range(10):
        s.bar((i-4.5)*2.11,-3.47,11.455,.135,.584,.468,grey)
    return s.mesh()

def deck():
    d=Face()
    # Ribbed thermal blankets held down by transverse battens. Alternating
    # smooth and recessed panels give the roof separate scales of detail.
    for i in range(11):
        y=(i-5)*2.06
        d.cover(4.655,y,5.585,4.659,1.925,.137,.146,grey if i%4 else gun)
        if i in (0,4,5,6,10):
            d.grille(4.669,y,5.622,4.277,1.578,8)
            for j in (-1,1):
                d.bar(4.655+.919*j,y,5.686,.072,1.69,.064,grey)
        else:
            for j in (-1,1):
                x=4.651+j*1.119
                d.bar(x,y,5.62,2.171,1.655,.081,aluminium)
                for k in (-1,1):
                    d.bar(x+.775*k,y-.613,5.692,.225,.119,.068,gun)
                d.skin(x,y+.58,5.669,1.58,.061,slate)
        d.bar(7.914,y,5.644,.92,.276,.195,slate)
        d.bar(7.928,y,5.756,.521,.142,.069,silver,5)
        d.bar(2.021,y,5.583,.565,.145,.167,grey)
        d.bar(9.047,y,5.153,1.247,1.942,.236,grey)
        d.skin(9.064,y,5.279,.667,1.564,gun)
    for x,w,c in ((1.83,.116,aluminium),(2.136,.107,gun),(7.433,.119,gun),(8.29,.127,brass)):
        d.pipe([(x,-12.27,5.164),(x,-11.69,5.552),(x,11.69,5.552),(x,12.27,5.164)],w,c)
    for j in (-1,1):
        y=12.633*j
        d.cover(4.63,y,5.483,5.434,1.842,.433,.299,slate)
        d.decal(4.63,y,5.491,4.71,1.511,'tech',.83)
        for k in (-1,1):
            d.bar(4.63+k*2.208,y,5.552,.215,1.785,.174,aluminium)
        for i in range(4):
            d.bar(2.996+i*.992,y,5.512,.077,1.551,.106,gun)
    return d.mesh()

def keel():
    """Quarter of the capture frame. Perforated walkway and central bearing."""
    b=Face('xyz',-1)
    for x in np.linspace(3.608,10.594,11):
        b.bar(x,0.,8.931,.047,4.955,.118,slate)
    for j in (-1,1):
        b.bar(7.144,j*2.398,9.022,7.185,.089,.172,aluminium)
        b.bar(7.144,j*.772,8.975,7.185,.079,.124,gun)
        b.bar(7.144,j*2.744,9.391,7.176,.067,.097,gun)
        for k in range(6):
            x=4.013+k*1.092
            b.bar(x,j*2.738,9.424,.212,.402,.156,slate)
            b.skin(x,j*2.738,9.509,.121,.149,aluminium,5)
        b.pipe([(3.838,j*4.013,8.809),(4.66,j*4.317,9.096),
                (9.913,j*4.317,9.096),(10.41,j*3.793,8.921)],.162,grey)
    # The underside lies in shade. A restrained strip of service lamps lights
    # the lifting points and keeps the cross readable in long shots.
    b.cover(10.829,0.,9.147,.747,5.574,.684,.22,slate)
    for i in range(8):
        v=(i-3.5)*.674
        b.bar(10.838,v,9.316,.418,.316,.218,grey)
        b.skin(10.838,v,9.435,.201,.111,amber if i in (1,6) else gun,3 if i in (1,6) else 0)
    # A curved cable bundle turns towards the outer support.
    for i in range(3):
        p=.26*i
        b.pipe([(4.25+p,7.953,8.01),(5.441+p,8.271,8.432),
                (7.421+p,8.271,8.432),(8.92+p,6.65,8.132),
                (8.92+p,4.3,7.803)],.168,(grey,gun,brass)[i])
    for j in range(4):
        a=(j+.5)*pi/8
        b.box(a,3.532,9.51,.526,.295,.169,aluminium)
        b.box(a,3.532,9.614,.172,.15,.071,gun)
    return b.mesh()


def ends(number):
    a=Face('xzy',-1)
    r=Face('xzy')
    # Sockets along the top, and a skirt across the exposed gap at the brow.
    for j in range(3):
        x=3.165+1.519*j
        a.bar(x,4.703,15.699,1.396,.347,.364,grey)
        a.bar(x,4.741,15.89,1.104,.101,.093,gun)
    a.bar(9.671,3.203,15.989,.215,.167,.127,coal)
    a.skin(9.67,3.205,16.061,.117,.099,amber,3)
    if number==9:
        # Keep the centre of the cargo door clear all the way to the sill.
        for j in range(4):
            x=7.2+.65*j
            for z in (-2.13,3.41):
                a.cover(x,z,17.535,.552,.456,.276,.079,slate)
                a.bar(x,z,17.588,.293,.126,.114,aluminium)
            a.bar(x,.666,17.415,.093,4.757,.061,slate)
    else:
        a.bar(4.294,1.239,15.964,.135,1.072,.17,slate)
        a.bar(4.294,1.109,16.068,.181,.239,.065,grey)
        a.bar(4.294,1.109,16.127,.117,.038,.064,amber,3)
        a.bar(3.936,1.227,16.047,.071,1.274,.103,grey)
        a.bar(2.017,.581,16.028,3.82,.047,.101,aluminium)
        for j in range(4):
            a.bar(4.272,-.478-j*.424,15.705,.738,.062,.182,grey)
    for j in range(4):
        x=2.097+1.832*j
        r.cover(x,.018,15.795,1.686,4.252,.312,.207,slate)
        if j==0:
            r.grille(x,.24,15.864,1.382,3.169,14)
        else:
            r.decal(x,.147,15.804,1.438,3.361,'tech' if j==3 else 'dark',.977)
            for z in (-1.723,1.757):
                r.bar(x,z,15.875,1.283,.131,.176,aluminium)
            r.bar(x,-.277,15.857,1.27,.083,.139,gun)
    r.bar(.995,.01,16.121,.146,4.513,.218,grey)
    return np.vstack((a.mesh(),r.mesh()))

def skirt():
    """Underside of the pressure bulkhead, fitted to the tapered lower hull."""
    f=Face('xzy')
    # h is distance down the angled surface, d is stand-off from that surface.
    def p(x,h,d=0):
        return (x,-4.011-h*.909-d*.415,14.95-h*.415+d*.909)
    for k in range(4):
        x=k*1.857
        L=x+.04
        R=x+1.808
        patch(f,'under',[p(L,.064),p(R,.064),p(R-.13,3.914),p(L-.054,3.914)],.652)
        f.beam(p(L,.017,.125),p(L-.057,3.982,.125),.133,grey)
        f.beam(p(L,.631,.173),p(R,.631,.173),.097,slate)
        f.beam(p(L,3.121,.113),p(R-.106,3.121,.113),.119,slate)
        if k in (1,2):
            for j in range(8):
                h=1.047+j*.234
                f.beam(p(L+.161,h,.148),p(R-.19,h,.148),.105,grey)
        else:
            for j in (-.392,.392):
                f.beam(p(x+.947+j,.865,.163),p(x+.826+j,2.916,.163),.065,grey)
    for j in range(2):
        h=3.42+j*.211
        f.beam(p(0,h,.142),p(7.127,h,.142),.124,gun if j else aluminium)
    for x in (.411,2.039,5.419,6.968):
        f.beam(p(x,3.188,.186),p(x,3.841,.186),.15,slate)
    # Stiffeners taper into the lower corner cheek.
    for j in range(4):
        x=7.23+.744*j
        f.beam((x,-3.204,15.385-j*.997),(x-.621,-7.487,13.459-j*.997),.226,slate)
    return f.mesh()

def reflected(a,x,y):
    b=a.copy()
    b[:,0]*=x;b[:,1]*=y;b[:,3]*=x;b[:,4]*=y
    if x*y<0:
        # Keep winding consistent under a change of handedness.
        b=b.reshape(-1,3,12)[:,::-1,:].reshape(-1,12)
    return b

@lru_cache(None)
def structure():
    pod=np.vstack((truck(),skirt()))
    body=np.vstack((flank(),deck()))
    base=keel()
    parts=[]
    for x in (-1,1):
        parts.append(reflected(body,x,1))
        for y in (-1,1):
            parts.append(reflected(pod,x,y))
    for _ in range(4):
        parts.append(base)
        b=base.copy()
        for i in (0,3):
            b[:,i]=-base[:,i+1];b[:,i+1]=base[:,i]
        base=b
    core=Face('xyz',-1)
    core.lathe(0,0,[(9.286,1.172),(9.757,1.112,gun),(9.844,.953,silver),
                    (9.844,.676,slate),(9.396,.613,black),(9.396,.009,coal)],24)
    for r in (2.048,3.049):
        core.ring(r,9.439,.126,.144,grey,n=32)
    parts.append(core.mesh())
    return np.vstack(parts)

def upgrade(v,number):
    """Preserve authored UVs, including cargo livery, and return an independent mesh."""
    from car_hardware import combined,secondary,sill,cabin_ports,guide_serials
    end=ends(number)
    out=np.ascontiguousarray(np.vstack((v,structure(),end,reflected(end,-1,1),combined(),secondary(),sill() if number==9 else cabin_ports())),dtype=np.float32)
    # Mirrors swap the orientation of the side facing, including the serial.
    # Reverse only the texture coordinates of the north-facing plates.
    raw=out[:len(v)].reshape(-1,6,12)
    for j in np.flatnonzero((abs(raw[:,0,1]-16.66)<.001)&(raw[:,0,9]>=4.)&(abs(raw[:,0,0])>15.8)):
        uv=raw[j,:,10]
        uv[:]=uv.min()+uv.max()-uv
    out[out[:,9]==0.,9]=30.
    if number==9:
        out=np.vstack((out,guide_serials()))
        # The two door decals supplied by face9 share a plane. Butt their
        # edges together to avoid interference while maintaining texel scale.
        faces=out[:len(v)].reshape(-1,6,12)
        rows=np.flatnonzero((faces[:,0,9]==6)&(abs(faces[:,0,1]+16.55)<.001))
        if len(rows)==2:
            door,tint=sorted((faces[i] for i in rows),key=lambda p:-np.ptp(p[:,0]))
            seam=tint[:,0].max()
            left=door[:,0].min()
            if door[:,0].max()>seam>left and abs(tint[:,0].min()-left)<.001:
                mask=door[:,0]==left
                door[mask,0]=seam
                door[mask,10]=tint[:,10].max()
                tint[tint[:,2]==tint[:,2].max(),2]=door[:,2].max()
    return out

def shader(source):
    """Multi-scale relief, edge wear and baked inspection marks on SEV surfaces."""
    tag='    result=vec4(c,depth);'
    if tag not in source:raise ValueError('SEV surface hook changed')
    prefix=r"""
float sevLine(float u,float width) {
    float w=max(.0001,fwidth(u));
    float l=abs(fract(u+.5)-.5);
    return (1.-smoothstep(width-.47*w,width+.47*w,l))*min(1.,2.*width/w)*(1.-smoothstep(.67,1.,w));
}
float sevBox(vec2 p,vec2 size,float radius){
    vec2 q=abs(p)-size+radius;
    return length(max(q,vec2(0.)))+min(max(q.x,q.y),0.)-radius;
}
float sevGrid(vec2 p,float width){
    return max(sevLine(p.x,width),sevLine(p.y,width));
}
"""
    chunk=r"""
    if(mat==6. && uv.y>.686){
        vec2 plate=loc.xz;
        vec2 square=plate*vec2(1.32,2.39)+vec2(.73,-.13);
        float lip=sevGrid(square,.013);
        float weave=sevGrid(square*vec2(10.,6.),.060);
        float wear=n2(plate*vec2(129.,56.));
        float joint=sevGrid(square+vec2(.016,.038),.021);
        float stain=n2(floor(square)+vec2(18.,8.));
        float edgeShadow=smoothstep(1.4,1.64,plate.y+.193*plate.x);
        float closeUp=1.-smoothstep(8.,16.,depth);
        c*=vec3(1.01,1.,.96)*(.87+.19*stain+.11*wear-.37*lip-.17*weave+.097*joint);
        c*=1.-closeUp*.51*(1.-edgeShadow);
        // Pale ceramic scattering in the sunlit centre panel keeps the fine
        // stencilling legible across the shadows of the lift cables.
        vec3 ink=texture(livery,uv).rgb;
        float sunward=1.-smoothstep(2.39,5.51,abs(plate.x-.37));
        c+=pow(ink,vec3(2.91))*vec3(.305,.294,.274)*sunward*(.79+.21*wear);
        c+=vec3(.0045)*joint;
    }
    if(mat>=30. && mat<=34.){
        vec2 field=abs(norm.z)>.68?loc.xy:(abs(norm.x)>.65?loc.yz:loc.xz);
        vec2 plate=field*vec2(1.06,1.72)+vec2(.17,.28);
        float cutIn=sevGrid(plate,.012);
        float wear=sevGrid(plate+vec2(.014,.025),.013);
        float rib=sevLine(plate.x*9.,.077);
        float dirt=n2(field*vec2(29.,1.17));
        float grains=n2(field*236.);
        float relief=fb(field*vec2(8.,2.));
        float grit=.78+.31*dirt+.18*relief+.23*(grains-.47);
        float hi=sat(dot(reflect(-v,n),sun));
        float horizon=pow(sat(1.-abs(reflect(-v,n).z+.18)),7.);
        float shine=.12*pow(hi,18.)+.17*pow(hi,93.)+.08*pow(fres,2.5)*horizon;
        c*=grit*(.99-.21*cutIn+.09*wear-.07*rib);
        c+=vec3(.85,.951,1.)*(shine*(.49+.63*relief)+.008*wear);
        if(loc.z < -4.) c+=color*vec3(.042,.068,.08)*grit;
        if(abs(loc.x)>15.35 && loc.z < -3.4)
            c+=vec3(.14,.04,.008)*sat((-3.4-loc.z)*.77)*sat(-n.z);
        if(mat==34. && abs(loc.x)>20.1){
            vec2 st=(uv-.5)*vec2(3.822,4.021);
            vec2 mark=st-vec2(0.,.257);
            mark.x=abs(mark.x)-.746;
            float hole=sevBox(mark,vec2(.351,.639),.107);
            if(st.x>0.)hole=sevBox(mark-vec2(0.,.359),vec2(.344,.279),.091);
            float sd=max(sevBox(mark,vec2(.632,.95),.237),-hole);
            if(st.x>0.){
                float slot=sevBox(mark+vec2(.247,.524),vec2(.604,.121),.048);
                sd=max(sd,-slot);
            }
            float feather=max(.004,fwidth(sd)*.72);
            float paint=1.-smoothstep(-feather,feather,sd);
            float flakes=smoothstep(.126,.36,.69*grains+.31*dirt);
            vec3 bone=vec3(.813,.781,.677);
            float incident=.132+.579*lit+.115*fres;
            c*=.73+.12*relief;
            c+=bone*(paint*flakes*incident+.013*grains);
            float bead=sevLine(st.y*12.3,.061);
            c*=.93-.12*bead;
            c+=vec3(.027,.024,.022)*sevLine(st.y*12.3+.174,.052);
        }else if(mat==34.){
            float ember=smoothstep(.62,.915,n3(loc*.435)*.67+.33*n3(loc*6.87));
            float age=max(0.,time-1677.70833);
            c*=.81+.2*grains;
            c+=vec3(2.31,.392,.039)*ember*exp(-.367*age)*(.78+.24*sin(34.*age+loc.x*5.));
        }
        if(mat==31.){
            vec2 k=uv-.5;
            float r=length(k);
            float h=step(.28,max(max(abs(k.x),abs(dot(k,vec2(.5,.866)))),abs(dot(k,vec2(-.5,.866)))));
            c*=.56+.39*h+.12*step(.38,r);
            c+=vec3(.17)*exp(-sq((r-.345)*33.));
            c*=1.-.76*float(r<.144);
        }
        if(mat==32.){
            float edges=min(min(uv.x,uv.y),min(1.-uv.x,1.-uv.y));
            float black=step(.43,fract((uv.x+uv.y*.18)*6.));
            c*=mix(.11,1.,black*step(.075,edges));
        }
        if(mat==33.){
            vec2 st=uv*vec2(3.,7.);
            float bands=sevGrid(st,.025);
            float seam=sevLine(st.y*5.,.105);
            float panels=n2(floor(st)+vec2(39.,32.));
            c*=.64+.66*panels-.45*bands-.11*seam;
            c+=vec3(.025)*step(.7,panels)*bands;
            if(abs(loc.x)>19.5 && loc.z>1.)c+=vec3(.048,.051,.043)*(.68+.36*panels);
        }
        if(abs(loc.y)>16.91 && abs(loc.x)>6.8 && abs(loc.x)<9.5){
            float smudge=fb(loc.xz*vec2(13.,4.));
            c*=.92+.19*smudge;
            c+=vec3(.042,.037,.029)*smoothstep(.42,.68,smudge)*lit;
        }
    }
"""
    return prefix+source.replace(tag,chunk+tag,1)

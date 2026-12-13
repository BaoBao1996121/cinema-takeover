"""Moving observation aircraft. +Y is forward, the eye point is the local origin.
The canopy and collimator are intersected analytically in the world shader.
"""
import math
from math import sin,cos
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from kit import Kit, unit, gun, coal, grey, silver
from world import V, look, air, smooth
import gpu as gl

def pose(t):
    if not 1997.<t<2026.:return
    u=t-2010.65
    pt=V(158.-27.*u,-236.+10.*u,118.-18.*u-1.8*u*u)
    d=unit(V(-.935+.029*u,.36+.055*u,-.575-.071*u))
    x=unit(np.cross(d,V(0.,0.,1.)))
    q=np.cross(x,d)
    bank=-.068+.13*sin(u*1.05)
    return pt,np.column_stack((x*cos(bank)+q*sin(bank),d,q*cos(bank)-x*sin(bank)))
def camera(t):
    pos,ax=pose(t)
    u=t-2010.65
    nod=.013+.022*sin(u*2.25)+.002*sin(u*21.)
    pivot=V(.014*sin(u*1.23),.01*sin(u*1.15),.003*cos(u*18.))
    d=unit(V(.014*cos(u*1.76),1.,nod))
    x=unit(np.cross(d,V(0.,0.,1.)))
    return pos+ax@pivot,ax@d,ax@x,ax@np.cross(x,d),593.
def instruments():
    im=Image.new('RGB',(1024,512));a=ImageDraw.Draw(im)
    green=(127,243,150);pale=(195,255,182)
    font=ImageFont.truetype('consola.ttf',14);small=ImageFont.truetype('consola.ttf',11)
    for i in range(-10,11):
        x=512+21*i;h=12 if i%5==0 else 7 if i%2==0 else 4
        a.line((x,98,x,98-h),green,width=2)
        if i%5==0:a.text((x,68),str(180+i),pale,font,anchor='mm')
    a.line((302,99,722,99),fill=(84,137,97));a.line([(504,112),(512,103),(520,112)],pale,2)
    for j,head in enumerate(['ALT','TEMP']):
        x=226+j*571
        a.text((x,167),head,pale,font,anchor='mm')
        for i in range(18):
            y=191+10*i
            a.line((x,y,x+(9 if i%4 else 21)*(1-2*j),y),green,width=1)
            if not i%4:a.text((x-16+32*j,y),str(i+8),pale,small,anchor='mm')
        a.rectangle((x-43,251,x+43,277),fill=(1,5,2),outline=green,width=2)
        a.text((x,264),['9.85 KM','-47 C'][j],pale,font,anchor='mm')
    for i in range(-2,3):
        x=512;y=273+i*52
        for sign in [-1,1]:
            a.line([(x+30*sign,y),(x+86*sign,y),(x+86*sign,y-6)],green,width=2)
            a.text((x+106*sign,y),str(10-i*5),pale,small,anchor='mm')
    return np.ascontiguousarray(np.array(im)[::-1])
def geometry(airframe):
    # Cut an opening into the existing exterior, then fit an actual bay and sills.
    tri=airframe.reshape(-1,3,12)
    x,y,z=tri[:,:,:3].mean(1).T
    remove=(tri[:,0,9]==62)|((x>.59)&(x<4.6)&(abs(y)<.71)&(z>.66))
    shell=tri[~remove].reshape(-1,12).copy()
    for base in (0,3):
        xyz=shell[:,base:base+3]
        xyz[:]=np.column_stack((-xyz[:,1],xyz[:,0],xyz[:,2]))
    shell[:,:3]-=V(0.,2.1,1.39)
    b=Kit()
    def box(x,y,z,w,l,h,c,m=5):b.box(0,x,z,w,l,h,c,m,t=y)
    dark=(.036,.042,.043);rubber=(.017,.021,.023)
    for s in (-1,1):
        box(.471*s,.14,-.579,.178,2.56,.43,dark)
        box(.41*s,.145,-.321,.104,2.28,.034,gun)
        for j in range(18):
            y=-.77+.103*j
            box(.47*s,y,-.351,.126,.086,.025,coal)
            for k in range(3):
                box(s*(.422+.043*k),y,-.329,.017,.025,.023,silver if (j+k)%5 else (.27,.24,.16))
        for layer in range(3):
            path=[(.605*s,-1.21,-.048),(.65*s,-.26,-.081),(.608*s,.79,-.178),(.462*s,1.68,-.435),(.292*s,2.,-.486)]
            for a,c in zip(path,path[1:]):
                dz=V(0,0,-layer*.046)
                b.beam(a+dz,c+dz,.046 if layer else .052,[gun,rubber,grey][layer])
        for y in (-1.14,):
            points=[(s*(.63 if y<0 else .432)*cos(a),y+.032*cos(a),(.54 if y<0 else .219)*sin(a)-(.087 if y<0 else .21)) for a in np.linspace(0,1.571,25)]
            for a,c in zip(points,points[1:]):b.beam(a,c,.059 if y<0 else .024,dark)
        box(.297*s,.642,-.325,.044,.078,.197,gun)
        for j in range(5):
            box(.295*s,.592,-.235-.036*j,.017,.033,.013,grey if j else (1.45,.68,.076),5 if j else 3)
        b.beam((s*.304,.642,-.208),(s*.269,.704,-.128),.005,gun)
    # Coaming, two recessed displays, push-buttons and seat.
    box(0,1.17,-.587,.896,.818,.414,coal)
    box(0,.85,-.345,.853,.295,.039,dark)
    box(0,.642,-.496,.75,.223,.334,rubber)
    box(0,.742,-.313,.506,.316,.083,rubber)
    for s in [-1,1]:
        box(.186*s,.504,-.507,.284,.069,.236,grey)
        box(.186*s,.46,-.507,.264,.039,.216,(.013,.028,.032),3)
        for j in range(7):
            box(.186*s+(j-3)*.033,.435,-.65,.021,.02,.016,gun)
            box(.186*s,.437,-.422-.025*j,.195-.018*(j%4),.004,.002,(.078,.52,.37),3)
    box(0,-.42,-.42,.62,.225,1.09,coal)
    box(0,-.24,-.32,.52,.175,.84,dark)
    box(0,-.33,.044,.364,.174,.239,gun)
    box(0,.06,-.84,.52,1.26,.112,grey)
    return np.ascontiguousarray(np.vstack([shell,b.arrays()]),dtype='f')

class Deck:
    def __init__(self,airframe):
        self.raw=geometry(airframe)
        self.vertices=self.raw.copy();self.mesh=gl.Mesh(self.vertices)
        self.glass=gl.Tex(1024,512,32849,data=instruments(),mip=True)
        self.tick=None
    def draw(self,draw,t,eye,uniforms):
        location=pose(t)
        uniforms.update(flightGlass=self.glass,onDeck=0.)
        if location is None:return
        p,ax=location
        if self.tick!=t:
            self.vertices[:,:3]=self.raw[:,:3]@ax.T
            self.vertices[:,3:6]=self.raw[:,3:6]@ax.T
            self.mesh.radius=None
            gl.BindBuffer(34962,self.mesh.buf)
            gl.BufferData(34962,self.vertices.nbytes,gl.pointer(self.vertices),35040)
            self.tick=t
        draw(self.mesh,p)
        if np.linalg.norm(eye-p)<110.:
            uniforms.update(onDeck=1.,deckO=ax.T@(eye-p),deckR=ax[:,0],deckD=ax[:,1],deckZ=ax[:,2])

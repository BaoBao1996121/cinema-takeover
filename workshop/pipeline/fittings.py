"""Metric interior kit. Units: centimetres, Y up, +Z out of a panel."""
from pathlib import Path
import math,json
import numpy as np
from craftwear import Outfit,color,vector,mat3,unit,xp,TAU,spl,lerp,smooth
from cabin_print import uv,ROOT
from contextlib import contextmanager
STEEL=60;PAINT=61;GASKET=62;CLOTH=63;SHINY=64;LAMP=65
SWATCH=66;DISPLAY=67;PORT=68;PAD=69;SILK=70;VISOR=71;LIGHT=72;DECK=73
SILVER=(154,163,156);CHROME=(188,195,182);EDGE=(117,129,127);DEAD=(45,51,55)
BONE=(163,169,161);HOSE=(37,40,43);BODY=(93,108,111);WALL=(67,77,82);TILE=(73,86,92)
TRIM=(84,94,96);DARK=(28,32,37);BLACK=(15,17,20);RUST=(132,46,31);ORANGE=(208,98,46)
RUBY=(242,46,33);BLUE=(74,185,220);ICE=(169,216,246);MILK=(235,241,225)
I3=np.eye(3)
class Stage(Outfit):
    def __init__(self):
        super().__init__()
        self.code='Set'
    @contextmanager
    def frame(self,c=(0.,0.,0.),rot=I3,key=None,scale=1.):
        start=len(self.groups)
        old=self.code
        if key:self.code=key
        yield self
        u=np.asarray(c)
        if np.allclose(rot,I3) and np.allclose(u,0.) and np.allclose(scale,1.):
            self.code=old;return
        for name,v,faces in self.groups[start:]:
            v[:,:3]=(v[:,:3]*scale)@rot.T+u
            v[:,3:6]=unit((v[:,3:6]/scale)@rot.T)
        self.code=old
    def emit(self,path):
        ROOT.mkdir(exist_ok=True,parents=True)
        self.save(ROOT/(path+'.npz'))
        return {k:int(sum(len(f) for t,v,f in self.groups if k==t)) for k in sorted({k for k,v,f in self.groups})}
    def block(self,p,size,c=BODY,r=.363,m=PAINT,R=I3,k=3):
        self.box(self.code,p,size,r,color(c),m,R,k)
    def stud(self,p,r=1.,length=1.,c=SILVER,m=STEEL,n=(0.,0.,1.),segments=19):
        self.disk(self.code,p,r,length,color(c),m,n,segments)
    def ball(self,p,rad,c=BONE,m=PAINT,R=I3,sx=25,sy=15):
        self.ellipsoid(self.code,p,rad,m,color(c),R,sx,sy)
    def hose(self,line,r,c=DEAD,m=GASKET,num=19,segments=8):
        if num>0:line=spl(line,np.linspace(.0,1.,num),arc=True)
        self.seam(self.code,line,r,color(c),m,segments)
    def screw(self,p,r=.25,n=(0.,0.,1.)):
        v=np.asarray(p);N=unit(n)
        self.stud(v,r,.653*r,SILVER,STEEL,n,11)
        self.stud(v+.366*r*N,r*.52,.144*r,BLACK,GASKET,n,7)
    def tag(self,label,p,w,h,tint=1.,R=I3,m=SWATCH,taper=.0):
        t,q=np.meshgrid(np.linspace(.0,1.,13 if taper else 2),np.linspace(.0,1.,9 if taper else 2))
        v=vector((t-.5)*w,(.5-q)*h,taper*np.sin(t*np.pi)*np.sin(q*np.pi))
        self.surface(self.code,v@R.T+p,m,(tint,)*3 if np.isscalar(tint) else tint,
                     np.stack([t,q],axis=-1) if m==PORT else uv(label,t,q))
    def label(self,p,w=3.1,h=1.6,R=I3):
        self.tag('badge',p,w,h,1.245,R)
    def rim(self,p,w,h,d,r,c=EDGE,rad=.619,m=STEEL,R=I3):
        rx=w*.5;ry=h*.5
        curve=[]
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(7):
                a=(i+j/6.)*np.pi*.5
                curve.append([sx*(rx-r)+r*math.cos(a),sy*(ry-r)+r*math.sin(a),0.])
        curve=np.asarray(curve+[curve[0]])@R.T+p
        self.tube(self.code,curve,rad,d,color(c),m,9,.68,R[:,2])
    def recess(self,p,w,h,r=1.39,face=DEAD,pared=TRIM):
        x,y,z=p
        self.block(p,(w+1.,h+1.,1.45),pared,r,PAINT,k=4)
        self.block((x,y,z+.414),(w,h,.817),BLACK,r,GASKET,k=4)
        self.block((x,y,z+.689),(w-1.063,h-.934,.479),face,r,PAINT,k=4)
    def lamp(self,p,kind=ICE,r=.37,facing=(0.,0.,1.)):
        n=unit(facing)
        self.stud(p,r*1.56,r,DEAD,STEEL,n,14)
        self.stud(p+n*r*.466,r*1.18,r*.389,EDGE,STEEL,n,12)
        self.ball(p+n*r*.716,[r,r,r],kind,LAMP,sx=11,sy=7)
    def vent(self,p,w,h,n,c=TRIM):
        self.recess(p,w,h,.719)
        x,y,z=p
        for j in range(n):
            self.block((x,y+(j-(n-1)*.5)*(h-1.1)/n,z+1.043),(w-1.144,(h-1.54)/n*.445,.53),c,.082,STEEL,mat3(-21.),2)
    def strap(self,path,r1=1.7,r2=.095,c=DEAD,axis=(1.,0.,0.),num=26,m=CLOTH):
        self.tube(self.code,spl(path,np.linspace(.0,1.,num),True),r1,r2,color(c),m,9,.317,axis,True)
    def tv(self,x,y,z,w,h,key='main',tilt=0.,luminance=1.):
        with self.frame([x,y,z],mat3(tilt),key='06   Cabin displays'):
            self.block([0.,0.,-1.476],[w+5.82,h+6.,5.],WALL,1.3,STEEL,k=4)
            self.block([0.,0.,.722],[w+4.08,h+3.93,2.39],DEAD,.878,GASKET)
            self.block([0.,0.,1.776],[w+1.51,h+1.61,.739],BLACK,.331,SHINY)
            self.rim([0.,0.,2.119],w+.385,h+.527,.146,.457,DARK,.117,STEEL)
            self.tag(key,[0.,0.,2.161],w,h,luminance,m=DISPLAY)
            for k in (-1,1):
                for j in (-1,1):self.screw([k*(w*.5+.98),j*(h*.5+1.),1.911],.218)
            for j,c in enumerate((DEAD,ORANGE,ORANGE,ICE)):
                self.block([w*.5-4.516+j*1.19,-h*.5-.911,1.904],[.811,.246,.242],c,.063,LAMP if j==3 else PAINT,k=2)
    def switch(self,cx,cy,z,scale=1.):
        with self.frame([cx,cy,z],key='11   Status lights',scale=scale):
            self.block([0.,0.,-.441],[12.73,19.56,2.34],DARK,.82,STEEL)
            self.block([0.,0.,.106],[11.33,18.95,2.41],EDGE,.813,PAINT)
            self.block([0.,-.414,1.326],[9.53,.441,.198],DARK,.046,GASKET)
            for side in (-1,1):
                self.screw((side*4.68,8.518,1.293),.255)
                self.screw((side*4.68,-8.518,1.293),.255)
                for j in range(3):
                    self.lamp(((j-1)*2.825,4.64*side,1.331),ICE if side>0 else RUBY,.581)
            self.stud([0.,.414,1.497],2.097,.79,DEAD)
            self.stud([0.,.414,1.959],1.78,1.194,RUST,SHINY)
            self.stud([0.,.414,2.54],1.56,.124,(189,107,84),SHINY)
            self.tag('plate',[.0,-7.017,1.336],4.463,1.379)
    def window(self,x,y,z,w,h,frame=4.27):
        with self.frame([x,y,z],key='07   Pressure windows'):
            self.block((0.,0.,-1.33),(w+frame*2.,h+frame*2.,3.8),TILE,4.76,STEEL,k=6)
            self.block((0.,0.,.34),(w+4.841,h+4.841,2.681),DARK,1.176,GASKET,k=5)
            self.rim((0.,0.,1.053),w+1.31,h+1.31,.597,4.76,BLACK,.755,GASKET)
            self.rim((0.,0.,2.247),w+3.58,h+3.58,.455,6.28,SILVER,.421,STEEL)
            self.rim((0.,0.,1.182),w+6.28,h+6.28,.779,6.28,TRIM,.573,PAINT)
            self.tag('white',(0.,0.,1.704),w,h,1.,m=PORT,taper=.09)
            for s in (-1.,1.):
                for t in np.linspace(-.424,.424,7):
                    self.screw([t*w,s*(.5*h+3.77),.733],.443)
                for t in (-.344,.344):self.screw([s*(.5*w+3.77),t*h,.733],.443)

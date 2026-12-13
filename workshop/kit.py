"""Procedural model kit. World units are metres, +Z points up the tether."""
import math
from math import cos,sin,tau,pi,sqrt
import random
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import os
from pathlib import Path

coal=(.037,.052,.065)
gun=(.105,.14,.165)
grey=(.245,.27,.295)
silver=(.53,.54,.525)
white=(.84,.84,.77)
ivory=(.73,.755,.73)
rust=(.69,.102,.027)
orange=(.96,.195,.035)
yellow=(1.,.49,.044)
ice=(2.65,6.3,10.)
warm=(14.,5.75,1.4)
red=(15.,.15,.04)
def circles(n,zero=0):
    return [zero+tau*i/n for i in range(n)]
def pos(a,r,z,t=0):
    return (r*cos(a)-t*sin(a),r*sin(a)+t*cos(a),z)
def unit(v):return v/max(np.linalg.norm(v),1.e-8)
class Kit:
    def __init__(self):
        self.v=[];self.boxes=[]
    def quad(self,points,color,m=0,normal=None,uv=None):
        p=np.array(points)
        if normal is None:normal=unit(np.cross(p[1]-p[0],p[2]-p[0]))
        if np.ndim(normal)==1:normal=[normal]*4
        uv=uv if uv is not None else ((0,0),(1,0),(1,1),(0,1))
        v=[(*p[i],*normal[i],*color,m,*uv[i]) for i in range(4)]
        self.v.extend([v[i] for i in (0,1,2,0,2,3)])
    def box(self,a,r,z,dr,dt,dz,c,m=0,t=0):
        self.boxes.append((pos(a,r,z,t),pos(a,dr*.5,0),pos(a,0,0,dt*.5),(0,0,dz*.5),(*c,m)))
    def beam(self,p,q,w,c,m=0,h=None):
        x,y,z=q[0]-p[0],q[1]-p[1],q[2]-p[2]
        l=sqrt(x*x+y*y+z*z); k=sqrt(x*x+y*y)
        if k==0:u=(w*.5,0,0);v=(0,(h or w)*.5,0)
        else:
            u=(-w*.5*y/k,w*.5*x/k,0)
            f=(h or w)*.5/l;v=(-f*x*z/k,-f*y*z/k,f*k)
        self.boxes.append(((p[0]+x*.5,p[1]+y*.5,p[2]+z*.5),u,v,(x*.5,y*.5,z*.5),(*c,m)))
    def band(self,r,z,R,Z,c,m=0,n=64,smooth=True,start=0,span=tau):
        a=np.linspace(start,start+span,n+1);cs=np.cos(a);sn=np.sin(a)
        p=np.array([cs*r,sn*r,cs*0+z]).T
        q=np.array([cs*R,sn*R,cs*0+Z]).T
        norm=np.array([cs*(Z-z),sn*(Z-z),cs*0+(r-R)]).T/max(1e-6,math.hypot(R-r,Z-z))
        for i in range(n):
            j=i+1
            self.quad([p[i],p[j],q[j],q[i]],c,m,[norm[i],norm[j],norm[j],norm[i]] if smooth else None)
    def ring(self,r,z,w,h,c,m=0,n=64):
        lo=z-h/2;hi=z+h/2;l=r-w/2;b=r+w/2
        self.band(b,lo,b,hi,c,m,n)
        self.band(l,hi,l,lo,c,m,n)
        self.band(b,hi,l,hi,c,m,n)
        self.band(l,lo,b,lo,c,m,n)
    def shape(self,stages,n=64):
        for j in range(1,len(stages)):
            r,z=stages[j-1][:2];R,Z,c,*m=stages[j]
            self.band(r,z,R,Z,c,*m,n=n)
    def arrays(self):
        # Pack entire groups of structural beams in one vectorised operation.
        raw=np.asarray(self.v,dtype='f').reshape(-1,12);self.v=[]
        if not self.boxes:return raw
        out=np.empty((len(self.boxes),36,12),dtype='f')
        for j in range(0,len(self.boxes),4096):
            rec=self.boxes[j:j+4096]
            o,u,v,w,k=[np.asarray(a,dtype='f') for a in zip(*rec)]
            x=out[j:j+len(rec)]
            x[:,:,6:10]=k[:,None,:];x[:,:,10:]=0.
            ctr=0
            for axis,b,d in [(u,v,w),(v,w,u),(w,u,v)]:
                normal=axis/np.maximum(1.e-7,np.linalg.norm(axis,axis=1)[:,None])
                for s in (-1,1):
                    y=x[:,ctr:ctr+6,:];ctr+=6
                    y[:,:,:3]=(o+axis*s)[:,None,:]+b[:,None,:]*np.array([-1,1,1,-1,1,-1],'f')[None,:,None]+d[:,None,:]*np.array([-1,-1,1,-1,1,1],'f')[None,:,None]
                    y[:,:,3:6]=normal[:,None,:]*s
        return np.vstack((raw,out.reshape(-1,12)))
import json
tiles=json.loads((Path(__file__).with_name('panels.json')).read_text())
def patch(b,name,points,gain=1,flip=False):
    a,v,w,h=tiles[name]
    x=(a+1)/4096;X=(a+w-1)/4096;y=(v+1)/4096;Y=(v+h-1)/4096
    if flip:x,X=X,x
    b.quad(points,(gain,)*3,4,uv=((x,y),(X,y),(X,Y),(x,Y)))
def hull(b,x,y,z,X,Y,Z,c,cut=.16):
    # 8-sided faceted pressure shell
    def row(x,y,z):
        return np.array([(x*a,y*d,z) for a,d in [(-1+cut,-1),(1-cut,-1),(1,-1+cut),(1,1-cut),(1-cut,1),(-1+cut,1),(-1,1-cut),(-1,-1+cut)]])
    a=row(x,y,z);d=row(X,Y,Z)
    for i in range(8):b.quad([a[i-1],a[i],d[i],d[i-1]],c)
def cabin():
    rng=random.Random(302)
    b=Kit();B=b.box;E=b.beam
    hull(b,10.7,15,-3,10.7,15,3.9,grey)
    hull(b,10.7,15,3.9,9.9,14,5.05,silver)
    B(0,0,4.76,17.5,27.6,.58,gun)
    hull(b,9.8,13.2,-7.7,11.5,15.3,-3.1,coal,.28)
    hull(b,11.5,15.3,-3.1,10.7,15,-2.5,gun)
    B(0,0,-6.86,17.5,23.4,1.75,coal)
    # thermal insulation, pressure locks, recessed decks. Coordinates from rectified elevation.
    def panel(s,l,t,r,d,y=-16,dep=.09,gain=1.,flip=False):
        x=(l-680)/36.8;X=(r-680)/36.8;z=(230-t)/36.8;Z=(230-d)/36.8
        B(0,(x+X)/2,(z+Z)/2,X-x,dep,z-Z,gun,t=y+dep*.5)
        patch(b,s,[(x,y-.003,z),(X,y-.003,z),(X,y-.003,Z),(x,y-.003,Z)],gain,flip)
    panel('roof',385,57,975,121,-15.27,.39)
    panel('nose',480,97,880,164,-15.95,.79)
    panel('corner',329,51,443,118,-15.82,.9)
    panel('corner',918,51,1031,100,-15.82,.9,1,True)
    panel('flag',363,116,488,162,-15.95,1.1)
    panel('right',872,99,997,162,-15.95,1.1)
    panel('hatch',345,160,382.6,209,-16.025,.81)
    panel('rescue',382.6,162,501,207,-16.,.9)
    panel('door',501,163,536,211,-15.85,1.)
    panel('glass',536,162,824,208,-16.,1.1)
    panel('lock',824,163,859,211,-15.85,1.)
    panel('rescue',859,162,977.4,207,-16.,.9,.95,True)
    panel('end',977.4,160,1015,209,-16.025,.81)
    panel('crest',536,236,824,307,-15.55,1.1)
    panel('left',381,235,497,306,-15.52,1.1)
    panel('sev',387,239,491,278,-15.54)
    panel('base',861,235,980,305,-15.52,1.)
    panel('steps',383,217,501,236,-15.49,.72)
    panel('sill',371,305,989,330,-16.,1.2)
    panel('shade',407,330,953,380,-15.31,.55,.74)
    for s in (-1,1):
        def ax(px):return s*(680-px)/36.8
        def az(z):return (230-z)/36.8
        def p(u,z,y):return (ax(u),y,az(z))
        def slab(asset,l,t,r,d,y,Y,g=1):
            patch(b,asset,[p(l,t,y),p(r,t,y),p(r,d,Y),p(l,d,Y)],g)
        for l,t,r,d,y,Y,asset,g in [(345,209,501,218,-16,-15.59,'strip',.8),(536,208,680,227,-16,-15.64,'strip',.98),(320,96,365,162,-15.85,-15.96,'corner',.84),(441,52,483,98,-15.8,-16,'corner',1),(335,330,402,352,-16,-15,'rim',.55)]:
            slab(asset,l,t,r,d,y,Y,g)
        patch(b,'edge',[p(264,118,-14.72),p(345,158,-16.01),p(345,213,-16.01),p(264,220,-14.72)])
        patch(b,'sidewall',[p(264,220,-14.72),p(345,213,-16.01),p(345,305,-15.63),p(264,305,-14.72)])
        patch(b,'corner',[p(301,62,-14.91),p(329,51,-15.85),p(365,162,-15.98),p(264,118,-14.72)],.47)
        patch(b,'corner',[p(321,51,-15.86),p(441,52,-15.86),p(483,102,-15.96),p(321,99,-15.96)])
        patch(b,'corner',[p(320,96,-15.98),p(365,97,-15.98),p(368,162,-15.98),p(345,162,-15.98)])
        panel('edge',min(320,381) if s<0 else 979,215,381 if s<0 else 1040,305,-15.51,.63)
        for i in (221,289,304):
            E(p(378,i,-15.93),p(534,i,-15.93),.042,grey if i!=304 else silver)
        for u in (383,495,536,565):
            E(p(u,224,-15.67),p(u,307,-15.67),.045,grey)
        B(0,ax(518),az(260),.86,1.,2.63,coal,t=-14.8)
        B(0,ax(534),az(151),.19,.34,.58,gun,t=-16.1)
        B(0,ax(534),az(151),.09,.04,.09,silver,t=-16.29)
        B(0,ax(570),az(314),.77,.6,1.13,gun,t=-15.89)
        slab('tab',555,293,585,329,-16.22,-16.22)
        slab('numbers',350,375,434,412,-14.4,-13.5,.82)
        for i in range(8):
            x=s*(9.42+.05*(i%2))
            B(0,x,-4.48,.27,1.1,.18,gun,t=-10+2.7*i)
        for z in (-4.4,-4.9,-5.45,-6.17):
            E((s*7,-14.3,z),(s*10.,-10,z),.18,gun)
        for i in range(3):
            E(p(319+i*3,96,-16.08),p(383+i*3,160,-16.08),.034,silver if i==0 else grey)
        E(p(381,159,-16.082),p(500,159,-16.082),.037,grey)
        for i in range(5):
            B(0,ax(350),az(222+17*i),.91,.09,.032,gun,t=-15.68)
        E(p(365,231,-15.73),p(365,293,-15.73),.05,coal)
        slab('corner',365,99,495,116,-15.96,-15.96)
    # Lateral service ducts, four cable bogies and hot throats
    for s in (-1,1):
        B(0,s*10.4,-.1,2.,24.,5.94,gun)
        for i in range(24):
            B(0,s*11.07,-.42,.4,.88,4.8,rng.choice((gun,grey,coal)),t=i-11.5)
        for side in (-1,1):
            cx=s*17.; cy=side*14.
            def block(u,y,z,w,l,h,col,m=0):
                B(0,s*u,z,w,l,h,col,m,t=side*y)
            def tile(name,l,r,t,d,y,Y=None,g=1.,flip=False):
                if Y==None:Y=y
                patch(b,name,[(s*l,side*y,t),(s*r,side*Y,t),(s*r,side*Y,d),(s*l,side*y,d)],g,flip)
            block(12.4,12.45,-.25,5.,4.2,6.2,gun)
            tile('mechanics',14.92,10.46,1.68,-3.1,14.59,g=.93)
            for u in (15.9,19.31):
                E((s*u,side*16.64,3.37),(s*u,side*16.64,-3.46),.06,silver if s<0 else gun)
            for j in range(5):
                block(17.62,14.09,3.43+.076*j,3.3-.11*j,5.1-.1*j,.082,gun if j%2 else grey)
            E((s*19.28,side*16.59,3.37),(s*19.28,side*11.48,3.37),.11,silver)
            block(17.6,14.,-.26,3.32,5.25,7.25,silver if s<0 else grey)
            block(17.6,13.86,3.52,3.1,4.93,.49,grey)
            block(15.41,14.1,2.59,7.7,4.9,1.13,grey)
            block(15.19,14.1,-3.57,8.14,4.94,1.09,grey)
            block(16.95,14.17,-4.21,4.79,4.88,.78,coal)
            gain=1. if s<0 else .28
            tile('engine',19.26,15.91,3.31,-3.34,16.66,g=gain,flip=s>0)
            tile('arm',15.95,11.49,3.16,2.01,16.63,16.6,gain)
            tile('toe',19.26,13.19,-3.31,-4.13,16.65,g=gain)
            tile('dark',15.91,15.22,2.,-3.22,16.62,14.62)
            tile('edge',19.26,19.39,3.37,-4.05,16.61,12.06,g=1.45)
            for z in (1.14,-2.59):
                block(15.54,15.42,z,1.26,1.23,.92,coal)
                for j in (-.31,0,.31):block(15.49,15.55,z+j,1.46,1.22,.101,grey)
                E((s*15.45,side*15.54,z),(s*15.45,side*16.41,z),.25,silver)
            for u in (12.2,13.2,14.35):
                block(u,15.12,-1,.091,.27,4.11,coal)
                for z in (-2.77,-.23,1.67):block(u,15.29,z,.24,.25,.26,gun)
            for u in (15.86,18.03):
                block(u,14,-4.56,2.,2.8,.29,coal)
                block(u,14,-4.74,1.27,1.35,.16,(3.65,1.47,.57),3)
                E((s*u,side*15.4,-4.48),(s*12.17,side*12.38,-5.48),.12,silver)
            for u in (12.11,13.94):
                E((s*u,side*14.76,-5.1),(s*u,side*14.76,5.27),.39,grey)
                for k in range(4):block(u,14.76,3.2+.51*k,1.25,1.49,.39,gun if k in(0,3) else grey)
            E((s*16.1,side*16.31,3.23),(s*12.25,side*15.61,4.73),.25,silver)
            for i in range(9):block(19.29,12.15+i*.49,-.44,.22,.36,6.58,rng.choice((grey,gun,silver)))
    # Lower cruciform docking mechanism and replaceable grating
    for a in circles(4):
        B(a,7.1,-8.28,7.85,6.31,1.07,coal)
        for j in (-1,1):
            B(a,7.11,-9.02,7.51,.49,.68,grey,t=j*2.73)
            B(a,7.28,-8.83,6.79,1.,.39,gun,t=j*3.29)
            for i in range(6):
                u=4.01+i*1.1
                E(pos(a,u,-9.13,j*3.),pos(a,u+1.1,-9.13,j*4.07),.093,grey)
                E(pos(a,u,-9.13,j*4.07),pos(a,u+1.1,-9.13,j*3.),.11,grey)
                B(a,u,-9.16,.34,.5,.33,silver,t=j*2.73)
            B(a,7.,-9.17,7.01,.17,.19,gun,t=j*4.08)
        patch(b,'net',[pos(a,u,-8.87,v) for u,v in [(10.91,-2.6),(10.91,2.6),(3.31,2.6),(3.31,-2.6)]],1.35)
        B(a,10.85,-8.72,.37,5.8,.65,gun)
        for i in range(8):
            B(a,10.83,-9.11,.32,.31,.38,grey,t=(i-3.5)*.68)
        E(pos(a,3,-8,4),pos(a,7,-7.1,8),.42,grey)
        for _ in range(72):
            B(a,rng.uniform(3,8),-7.67,rng.uniform(.3,1.29),rng.uniform(.24,.99),rng.uniform(.4,1.7),rng.choice([gun,coal,grey]),t=rng.uniform(4.,8.3))
    b.ring(3.53,-9.17,.52,.6,grey,n=16)
    b.ring(2.4,-9.19,.22,.5,gun,n=16)
    b.ring(1.3,-9.41,.19,.41,grey,n=16)
    for a in circles(16):B(a,2.33,-9.31,2.13,.18,.25,gun)
    return b.arrays()
def station(full=True):
    b=Kit();E=b.beam;B=b.box;R=b.ring
    rng=random.Random(1087)
    # Radial compression hoop, latticed braces and six cable saddles
    for r,z,w,h,c in [(98,1,3,4,gun),(100,-2,1.5,1.5,grey),(106,-3,1,1,silver),(109,0,2,3,gun),(108,4,1.2,1,grey),(97,4,.9,.8,grey),(96,-1,.4,.41,silver)]:
        R(r,z,w,h,c,n=96)
    if full:
        R(19,0,5,12,gun)
        R(17,-6,4,1.2,grey)
        R(13,-7,3,2,gun)
        R(7,-8,4,1.6,grey)
        R(4,-9,3,.5,coal)
        for a in circles(24):
            B(a,12,-8.3,12,2.8,1.6,grey if rng.random()<.72 else gun)
            B(a,21.46,1.,2.6,3,11,silver)
    for i,a in enumerate(circles(96)):
        q=a+tau/96
        for r,z in [(106,-3),(108,4)]:
            E(pos(a,r,z),pos(q,97,z),.54,grey)
            E(pos(a,r,z),pos(a,97,z),.41,silver)
        E(pos(a,109,2),pos(q,106,-3),.55,grey)
        B(a,99,-3.1,3.8,5.9,1.2,rng.choice([gun,grey,silver]))
        B(a,97,-4.,1.6,4,.5,gun)
        if i%4==0:
            B(a,100,-4.2,.39,1.5,.49,(.46,.86,1.2),3)
            B(a,110,0,6.1,1.2,8,grey)
        if i%8==0:
            for j in (-1,1):
                E(pos(a,108,1,2*j),pos(a,124,14,2*j),1.21,grey)
            B(a,123,13.,5.9,7,3.,gun)
            B(a,124,13.,3.,9,1.1,silver)
            B(a,117,7.,6.,6,2.,grey)
    def truss(p,q,side,d,n):
        p=np.array(p);q=np.array(q)
        def joint(i,s,z):return p+(q-p)*i/n+np.array([side[0]*s*d,side[1]*s*d,z*d])
        for s in (-1,1):
            for z in (-1,1):E(joint(0,s,z),joint(n,s,z),d*.32,grey)
            for j in range(n):
                E(joint(j,s,(-1)**j),joint(j+1,s,-(-1)**j),d*.22,silver)
                E(joint(j,(-1)**j,s),joint(j+1,-(-1)**j,s),d*.19,silver)
                if j%2==0:E(joint(j,s,1),joint(j,s,-1),d*.27,grey)
    for i,a in enumerate(circles(6,pi/6)):
        if full and i%2==0:
            truss(pos(a,15,0),pos(a,96,0),(-sin(a),cos(a)),3.3,14)
            truss(pos(a,46,1),pos(a+pi/3,93,1),(-cos(a),-sin(a)),1.32,13)
            truss(pos(a,46,1),pos(a-pi/3,93,1),(-cos(a),-sin(a)),1.32,13)
        for j in (-1,1):
            B(a,104,0,21,8,14,gun,t=j*12)
            B(a,104,-7.3,19,6.4,.9,grey,t=j*12)
            for k in range(5):
                B(a,96+k*4,-7.92,1.33,5,.7,silver if k==2 else gun,t=j*12)
            E(pos(a,90,0,20*j),pos(a,123,0,11*j),1.8,silver)
            E(pos(a,90,0,20*j),pos(a,97,-6,11*j),1.6,grey)
            for _ in range(22):
                B(a,rng.uniform(95,115),rng.uniform(-6,7),rng.uniform(1,4),rng.uniform(1,4),rng.uniform(1,7),rng.choice([coal,gun,grey,silver]),t=j*rng.uniform(9,14))
        for z in (-8,8):
            B(a,117,z,6,33,1.5,grey)
            B(a,118,z,3,29,2.,gun)
            B(a,119,z,1,20,2.2,(1.1,1.4,1.6),3)
        for k in (-1,1):
            E(pos(a,116,-8,k*16),pos(a,116,8,k*16),2,grey)
    v=b.arrays();v[v[:,9]==0,9]=5;return v

def cables(outer=False):
    b=Kit()
    def wire(x,y,r,g):
        for i in range(8):
            a=i*pi/4;q=a+pi/4
            p=lambda t,z:(x+r*cos(t),y+r*sin(t),z)
            n=lambda t:(cos(t),sin(t),0)
            b.quad([p(a,-5500),p(q,-5500),p(q,7800),p(a,7800)],(g,)*3,2,[n(a),n(q),n(q),n(a)])
    if outer==2:
        for j in (-18.7,-17.4,-14,-12,-7.8,-6.9,-6.,-4.,-.8,0.,.8,4.,6.,6.9,7.8,12.,14.,17.4,18.7):
            wire(j,0,.28 if abs(j)!=12 else 1.53,.64 if abs(j)!=12 else .31)
    elif not outer:
        for x in (-1,1):
            for y in (-1,1):
                for j in (-.41,0,.41):wire(x*(12.12+j),y*13.98,.148,1.0)
                wire(x*13.89,y*13.98,.185,.65)
                wire(x*12.12,y*12.03,.132,.51)
    else:
        for a in circles(6,pi/6):
            for j in (-15,-12,-9,-7.5,-4,4,7,9,13,15):
                wire(*pos(a,103,0,j)[:2],.43 if abs(j)!=9 else 1.75,.83 if abs(j)!=9 else .39)
            for j in (-6,-2,2,6):wire(*pos(a,85,0,j)[:2],.25,.94)
    return b.arrays()

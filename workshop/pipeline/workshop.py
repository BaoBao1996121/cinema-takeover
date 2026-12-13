"""Small mesh authoring toolkit. Explicit edges at UV seams, normals facing outwards."""
import math
import numpy as np
from collections import OrderedDict
from book import quadrant,ink
from math import sin,cos,pi
# sRGB reference colours, metalness, roughness, optical treatment
FINISH={
 'paint':('D6D4C9',.22,.45,0),'bone':('E5E1D5',.17,.48,0),'grey':('AAA99F',.3,.56,0),
 'ash':('84857F',.42,.53,0),'alum':('B9B9AD',.66,.36,0),'rim':('B7B2A1',.53,.44,0),
 'gun':('484F50',.58,.43,0),'steel':('687074',.76,.31,0),'case':('32383A',.27,.58,0),
 'shadow':('181E20',.23,.61,0),'tile':('222629',.31,.56,0),'film':('FFFFFF',.14,.56,1),
 'ceramic':('FFFFFF',.16,.59,2),'mesh':('FFFFFF',.47,.42,3),'coat':('FFFFFF',.17,.53,4),
 'black':('10171C',.1,.54,0),'bronze':('847764',.69,.48,0),'brace':('5B5247',.32,.51,0),
 'seal':('66403A',.27,.6,0),'safety':('BD8A36',.37,.52,0),'ruby':('A23121',.22,.4,5),
 'bore':('161616',.12,.68,0),'amber':('FFE0A7',.06,.26,6),'port':('41413F',.61,.2,7),
 'rimhot':('F4EBDC',.24,.4,8),'ring':('929088',.64,.28,0),'plate':('DAD3BD',.23,.41,0)}
def unit(x):return np.asarray(x)/max(np.linalg.norm(x),1e-8)
def roundrect(x,y,a,b,r,n=4):
    out=[]
    for i,(s,t) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(n+1):
            th=(i+j/n)*.5*pi
            out.append((x+s*(a/2-r)+r*cos(th),y+t*(b/2-r)+r*sin(th)))
    return out
def octagon(x,y,bx,by):
    return [(-x+bx,-y),(x-bx,-y),(x,-y+by),(x,y-by),(x-bx,y),(-x+bx,y),(-x,y-by),(-x,-y+by)]
def mix(a,b,t):return np.asarray(a)*(1-t)+np.asarray(b)*t
class Build:
    def __init__(self,name):
        self.name=name;self.groups=OrderedDict()
        self.part('Hull')
    def part(self,name,bevel=0):
        if name not in self.groups:self.groups[name]=[bevel,[],[],[],[],{}]
        self.edge,self.v,self.f,self.material,self.uv,self.cache=self.groups[name]
    def polygon(self,points,m,out=None,uv=None):
        assert m in FINISH,m
        if out is not None:
            p=np.asarray(points)
            n=np.cross(p[1]-p[0],p[2]-p[0])
            if np.dot(n,out)<0:
                points=points[::-1]
                if uv is not None:uv=uv[::-1]
        indices=[]
        for pt in points:
            key=tuple(round(float(n),6) for n in pt)
            ix=self.cache.get(key)
            if ix is None:
                ix=len(self.v);self.cache[key]=ix;self.v.append(key)
            indices.append(ix)
        if len(set(indices))!=len(indices):raise ValueError(('degenerate',indices,points))
        self.f.append(tuple(indices));self.material.append(m)
        self.uv.extend(uv if uv is not None else [(0.,0.)]*len(indices))
    def photo(self,points,which,corners=None,out=None,finish='film',n=1):
        uv=quadrant(which,corners) if corners is not None else ink(which)
        if n==1:return self.polygon(points,finish,out,uv)
        def at(p,x,y):return mix(mix(p[0],p[1],x),mix(p[3],p[2],x),y)
        for i in range(n):
            for j in range(n):
                verts=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
                quad=lambda ps:[at(ps,x/n,y/n) for x,y in verts]
                self.polygon(quad(points),finish,out,quad(uv))
    def section(self,loops,m,ends=True):
        n=len(loops[0])
        if ends:self.polygon(loops[0][::-1],m if isinstance(m,str) else m[0])
        for i,(a,b) in enumerate(zip(loops,loops[1:])):
            assert len(b)==n
            for j in range(n):
                self.polygon([a[j-1],a[j],b[j],b[j-1]],m if isinstance(m,str) else m[i])
        if ends:self.polygon(loops[-1],m if isinstance(m,str) else m[-1])
    def box(self,p,dim,m,rot=None):
        center=np.array(p,float)
        half=np.asarray(dim)*.5
        mat=np.eye(3) if rot is None else np.asarray(rot)
        assert np.prod(half)>0
        vec=np.array([(-1,-1),(1,-1),(1,1),(-1,1)])
        self.section([center+(np.c_[vec,np.full(4,z)]*half)@mat for z in (-1,1)],m)
    def bar(self,a,b,width,m,h=None):
        a,b=np.array(a),np.array(b)
        v=unit(b-a)
        r=unit(np.cross([0.,0.,1.] if abs(v[2])<.96 else [0.,1.,0.],v))
        q=np.cross(v,r)
        self.box((a+b)*.5,[width,h or width,np.linalg.norm(b-a)],m,[r,q,v])
    def prism(self,low,high,m):
        lower=np.asarray(low);upper=np.asarray(high)
        dir=upper.mean(0)-lower.mean(0)
        if np.dot(np.cross(lower[1]-lower[0],lower[2]-lower[0]),dir)<0:lower=lower[::-1];upper=upper[::-1]
        self.section([lower,upper],m)
    def cylinder(self,a,b,r,m,n=12,r2=None,cap=True):
        a,b=np.array(a),np.array(b)
        d=unit(b-a)
        x=unit(np.cross([0.,1.,0.] if abs(d[2])>.82 else [0.,0.,1.],d))
        y=np.cross(d,x)
        axis=np.arange(n)*(2*pi/n)
        vec=x*np.cos(axis)[:,None]+y*np.sin(axis)[:,None]
        self.section([a+vec*r,b+vec*(r if r2 is None else r2)],m,cap)
    def tube(self,x,y,levels,n=16):
        th=np.arange(n)*2*pi/n
        return self.section([np.array([x+r*np.cos(th),y+r*np.sin(th),np.full(n,z)]).T for z,r,*m in levels],[step[2] for step in levels[1:]],False)
    def rounded(self,p,dim,r,m,axis=2,n=4):
        x,y,z=p;w,d,h=dim
        if axis==2:
            pts=roundrect(x,y,w,d,r,n)
            self.section([[(u,v,k) for u,v in pts] for k in (z-h/2,z+h/2)],m)
        elif axis==1:
            pts=roundrect(x,z,w,h,r,n)
            self.section([[(u,k,v) for u,v in pts] for k in (y+d/2,y-d/2)],m)
        else:
            pts=roundrect(y,z,d,h,r,n)
            self.section([[(k,u,v) for u,v in pts] for k in (x-w/2,x+w/2)],m)
    def report(self):
        for label,(_,v,f,m,uv,cache) in self.groups.items():
            if f:assert sum(map(len,f))==len(uv) and len(f)==len(m)
        print(self.name,'groups',len(self.groups),'vertices',sum(len(q[1]) for q in self.groups.values()),'faces',sum(len(q[2]) for q in self.groups.values()),flush=True)

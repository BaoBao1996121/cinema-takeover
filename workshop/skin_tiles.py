"""Small double-buffered RGBA textures, indexed by source time alone."""
from pathlib import Path
import io,struct
import numpy as np
from PIL import Image
import gpu as g
g.gl('TexSubImage2D',None,g.U,g.I,g.I,g.I,g.I,g.I,g.U,g.U,g.P)
class Tiles:
    def __init__(self,path,detail=False):
        self.detail=detail
        self.lids=None
        self.data=path.read_bytes()
        magic,self.size,count=struct.unpack_from('<8sII',self.data)
        if magic!=b'RHSKIN01' or self.size>1024 or count>65536:raise ValueError('skin format')
        self.rows={}
        for i in range(count):
            n,p,L=struct.unpack_from('<IQQ',self.data,16+i*20)
            j,a=struct.unpack_from('<II',self.data,p)
            if j+a+8!=L or p+L>len(self.data) or n in self.rows:raise ValueError('skin index')
            self.rows[n]=(p+8,p+8+j,p+L)
        self.exposure={}
        lights=path.with_name('relight.npz')
        if not detail and path.with_name('aperture.rhs').is_file():
            self.lids=Tiles(path.with_name('aperture.rhs'),True)
            with np.load(path.with_name('aperture.npz')) as extent:
                self.edges=dict(zip(map(int,extent['frame']),extent['width']))
                self.views=dict(zip(map(int,extent['frame']),extent['sight'])) if 'sight' in extent else {}
            if self.lids.rows.keys()!=self.rows.keys() or self.edges.keys()!=self.rows.keys():
                raise ValueError('mismatched performance and photometry clocks')
        if not detail and lights.is_file():
            with np.load(lights) as tracks:
                if 'frame' in tracks:
                    self.exposure=dict(zip(map(int,tracks['frame']),tracks['color']/255.))
                else:
                    self.exposure=dict(zip(self.rows,np.concatenate([tracks[k] for k in tracks.files])/255.))
        self.reader=None
        self.fill=(0.,0.,0.)
        self.sight=None
        self.tex=[g.Tex(self.size,self.size,32856,mip=True) for _ in range(2)]
        self.tags=[None,None]
        self.cursor=0.;self.available=False;self.on=True
    def decode(self,n):
        l,m,h=self.rows[n]
        tile=Image.open(io.BytesIO(self.data[l:m]))
        alpha=Image.open(io.BytesIO(self.data[m:h]))
        if tile.size!=alpha.size or tile.size!=(self.size,self.size):raise ValueError(n)
        tile.putalpha(alpha)
        return np.ascontiguousarray(tile)
    def upload(self,i,n):
        p=self.reader(self,n) if self.reader else self.decode(n)
        g.ActiveTexture(33984)
        g.BindTexture(g.T2,self.tex[i].tex)
        g.TexSubImage2D(g.T2,0,0,0,self.size,self.size,g.RGBA,g.U8,g.pointer(p))
        g.GenerateMipmap(g.T2)
        self.tags[i]=n
    def set(self,t,last,pair=None):
        n=int(t);h=min(n+1,last);u=t-n
        if pair is not None:n,h,u=pair
        if h not in self.rows:h=n
        if n not in self.rows or not self.on:
            self.available=False;return
        if self.tags[1]==n or (self.tags[0]==h and h!=n):
            self.tags.reverse();self.tex.reverse()
        if self.tags[0]!=n:self.upload(0,n)
        if h!=n and self.tags[1]!=h:self.upload(1,h)
        self.available=True;self.cursor=u if h!=n else 0.
        if self.lids:
            self.lids.set(t,last,pair)
            self.span=self.edges[n]+(self.edges[h]-self.edges[n])*self.cursor
            if self.views:self.sight=self.views[n]+(self.views[h]-self.views[n])*self.cursor
        if self.exposure:
            self.fill=self.exposure[n]+(self.exposure[h]-self.exposure[n])*self.cursor
    def bind(self):
        if not self.available or not self.on:return {'skinOn':0.,'apertureOn':0.,'fillLight':(0.,0.,0.)}
        textures=dict(tile0=self.tex[0],tile1=self.tex[1],tilePhase=self.cursor,skinOn=1.,fillLight=self.fill,apertureOn=0.)
        if self.lids and self.lids.on:
            textures.update(open0=self.lids.tex[0],open1=self.lids.tex[1],lipSpan=self.span,apertureOn=1.)
        return textures

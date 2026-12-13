"""Progressive, mesh-attached costume and hair observations."""
import json
import numpy as np
from portrait import ROOT
import gpu as g
def ear_anchors(head):
    # Mean pinna anchors of the flight vest wearer in head space.
    l=head@[-8.024,.243,-4.502,1.]
    r=head@[7.911,.597,-4.268,1.]
    return l[:3],r[:3]

class Textile:
    def __init__(self,i):
        with np.load(ROOT/'asset'/'cabin'/('tailor%02d.npz'%i)) as data:
            a=data['color'];m=data['support'];self.meta=json.loads(str(data['meta']))
        if a.shape!=m.shape or a.shape[2]!=4 or len(self.meta)>6:raise ValueError('malformed garment book')
        h,w=a.shape[:2]
        self.i=i
        self.book=g.Tex(w,h,32856,data=np.ascontiguousarray(a),mip=True)
        g.BindTexture(g.T2,self.book.tex);g.TexParameteri(g.T2,34046,4)
        self.visibility=g.Tex(w,h,32856,data=np.ascontiguousarray(m),near=True)
        self.fixed=dict(clothBook=self.book,clothMask=self.visibility,sampleCount=len(self.meta))
        for j,d in enumerate(self.meta):
            x,y,r,b=d['rect']
            u,v,_,_=d['crop'];s=d['scale']
            tag='[%d]'%j
            self.fixed['gRect'+tag]=(x/w,y/h,r/w,b/h)
            self.fixed['gPlace'+tag]=((x-u)/w,(y-v)/h,1920.*s/w,692.*s/h)
            self.fixed['gPosture'+tag]=d['posture']
            rest=np.linalg.solve(np.asarray(d['base']),np.asarray(d['head']))
            self.fixed['anchorL'+tag],self.fixed['anchorR'+tag]=ear_anchors(rest)
            for key in ('base','chair','head'):
                matrix=np.float64(d[key])
                self.fixed[key+'Map'+tag]=matrix
    def uniforms(self,scene,q):
        d=self.fixed.copy()
        for j,m in enumerate(self.meta):
            n=m['n']
            same=q['arm']==m['pose']
            u=1. if same else 0.
            if self.i==3 and q['arm']=='raise':u=1.-q['fraction']
            if self.i==2 and q['arm']=='point':u=q['fraction'] if same else .0
            # Directional support is estimated on the surface, independently
            # of the shot. The only temporal parameters are articulated pose
            # and the passing light measured in the cabin.
            bright=n==30156
            gain=(1. if n!=30156 else .714) if not hasattr(scene,'window') else (
                .124+.876*scene.beam if bright else 1.-.718*scene.beam if n==30069 else 1.)
            d['gBlend[%d]'%j]=(m['quality']*gain,u,float(bright),n)
        return d

"""Upload skeletons once per pose instead of rebuilding all character geometry.
Both the camera and all shadow projections consume the same palette.
"""
import numpy as np
import gpu as g

def locations(shader):
    if not hasattr(shader,'bonevars'):
        shader.bonevars=[g.GetUniformLocation(shader.p,x) for x in
                         (b'bones[0]',b'bodyScale',b'faceMotion',b'gloveMotion')]
    return shader.bonevars

class Rigid(g.Mesh):
    """Rotate in object space before applying placement and heading."""
    def __init__(self,vertices):
        super().__init__(vertices)
        self.palette=np.zeros((3,4),dtype='f')
        self.radius+=float(np.linalg.norm(self.centre))
        self.centre=(0.,0.,0.)
    def pose(self,basis,fill=0.):
        self.palette[:,:3]=basis
        self.palette[0,3]=fill
    def apply(self,shader):
        b,s,_,_=locations(shader)
        g.Uniform4fv(b,3,g.pointer(self.palette))
        g.Uniform1f(s,-1.)

class Actor(g.Mesh):
    def __init__(self, parts):
        assert len(parts)==12
        super().__init__(np.vstack(parts))
        ids=np.repeat(np.arange(1,13,dtype='f'),[len(p) for p in parts])
        self.joints=g.ident(g.GenBuffers)
        g.BindBuffer(34962,self.joints)
        g.BufferData(34962,ids.nbytes,g.pointer(ids),35044)
        g.VertexAttribPointer(5,1,g.FLOAT,0,4,0);g.EnableVertexAttribArray(5)
        self.palette=np.empty((12,3,4),dtype='f')
        self.face=self.glove=(0.,0.,0.,0.)
        self.scale=1.
        self.radius=3.
        self.centre=(0.,0.,1.)
    def pose(self,matrices,offsets,scale):
        self.palette[:,:,:3]=matrices
        self.palette[:,:,3]=offsets
        self.scale=float(scale)
    def apply(self,shader):
        b,s,f,h=locations(shader)
        g.Uniform4fv(b,36,g.pointer(self.palette))
        g.Uniform1f(s,self.scale)
        g.Uniform4f(f,*self.face);g.Uniform4f(h,*self.glove)

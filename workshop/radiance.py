"""Omnidirectional shadow atlas for one dominant event, evaluated at exposure time.
The axes and the normalized depth convention match radiance.glsl. No frame history.
"""
import math
import numpy as np
import gpu as gl
import world as W

N=512
NEAR=.36
FAR=350.

def light(t,events):
    # These are radiating parts of the set, below the broken bay or on the
    # exposed inner rim. Keep the primary emitter out of the enclosed cabin.
    a=t-1677.70833333333
    if -.082<a<4.7:
        rise=W.smooth((a+.082)/.066)
        p=W.P9+W.V(4.+6.5*W.smooth((a+.02)/.82),-5.-10*W.smooth(a/.64),-8.2-7.*W.smooth(a/.64))
        return p,rise*(.73+1.82*math.exp(-max(a,0.)*6.))*math.exp(-.63*max(0.,a))
    if 2032.8<t<2041.3:
        a=t-2032.8
        return W.V(-19.+5.9*a,-16.+1.4*a,W.ring_z(t)-14.-1.8*a),.8*W.smooth(a/.36)*(1.-W.smooth((a-4.)/4.5))
    if events:
        e=min(events,key=lambda e:e[3])
        if e[3]<2.7 and e[1]<-350.:
            return np.array(e[:3])+W.V(0,0,2),.83*math.exp(-e[3]*.86)
    return None

class FireAtlas:
    def __init__(self):
        self.buffer=gl.Target(3*N,2*N,False,True)
        self.faces=[]
        for side in range(2):
            for i in range(3):
                vp=np.zeros((4,4),np.float32)
                vp[0,(i+1)%3]=1.
                vp[1,(i+2)%3]=1.
                vp[3,i]=1.-side*2
                vp[2,i]=vp[3,i]*(FAR+NEAR)/(FAR-NEAR)
                vp[2,3]=-2.*NEAR*FAR/(FAR-NEAR)
                self.faces.append(vp)
    def render(self,t,events,eye,bounds,shader,render_meshes):
        uniforms=dict(emberDepth=self.buffer.depth,emitter=(0.,0.,0.,0.))
        value=light(t,events)
        if value is None:return uniforms
        p,energy=value
        if energy<.001 or np.linalg.norm(p-eye)>900.:return uniforms
        uniforms['emitter']=(*p,energy)
        self.buffer.use()
        gl.Clear(256)
        # All six projections use the same rigid body pose. Small flying chips
        # are sub-pixel here and don't cast a full opaque shadow.
        mask=np.array([m[4]==0. and (abs(m[1][2]-p[2])<480. or m[0].n>45000) for m in bounds.stack])
        for face,basis in enumerate(self.faces):
            gl.Viewport((face%3)*N,(face//3)*N,N,N)
            vp=basis.copy()
            vp[:,3]-=basis[:,:3]@p
            shader.bind(VP=vp)
            render_meshes(shader,bounds.select(vp,mask))
        return uniforms

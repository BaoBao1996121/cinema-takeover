"""Reconcile independent solves at consecutive dialogue edits.

The edit is a change of lens, not a world reset. Poses on the observed side
of an edit are preserved. On the unobserved side transfer a short endpoint
tangent, easing back into its staged performance in seat coordinates. This
works on raw samples, so backward scrubbing and random access agree.
"""
import numpy as np
from cutlist import Edit
from acting import rotation

def angular(r):
    v=np.array([r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1]])
    mag=np.linalg.norm(v)
    if mag<1e-10:return v*.5
    return v*(np.arctan2(mag,np.trace(r)-1.)/mag)

def bounded(v,s):
    return v*min(1.,s/(np.linalg.norm(v)+1.e-10))

def spherical(a,b,t):
    R=a[:3,:3]
    return rotation(t*angular(b[:3,:3]@R.T))@R

def point(A):return A[:3,3]+A[:3,:3]@np.array([0.,-1.64,-1.33])

class Link:
    def __init__(self,curr,inner,origin,sign,length):
        self.q=curr
        self.origin=origin
        self.sign=sign
        self.length=length
        self.scale=curr['scale']
        self.p=curr['head']
        self.w=bounded(angular(curr['head'][:3,:3]@inner['head'][:3,:3].T),.064)
        self.v=bounded(point(curr['head'])-point(inner['head']),.478)
        self.rv=bounded(curr['root'][:3,3]-inner['root'][:3,3],.32)

    def apply(self,q,n):
        t=(n-self.origin)*self.sign
        if t<0. or t>=self.length:return
        u=t/self.length
        weight=(1.-u)**2*(1.+2.*u)
        # End the short tangent smoothly without extrapolating indefinitely.
        dt=2.2*np.tanh(t/2.2)
        anchor=self.q
        rot=rotation(self.w*dt)@self.p[:3,:3]
        m=q['head'].copy()
        pivot=point(m)*(1.-weight)+(point(self.p)+self.v*dt)*weight
        m[:3,:3]=rotation(weight*angular(rot@m[:3,:3].T))@m[:3,:3]
        m[:3,3]=pivot-m[:3,:3]@np.array([0.,-1.64,-1.33])
        q['head']=m
        root=q['root'].copy()
        root[:3,:3]=spherical(root/self.scale,anchor['root']/self.scale,weight)*self.scale
        root[:3,3]+=(anchor['root'][:3,3]+self.rv*dt-root[:3,3])*weight
        q['root']=root
        q['morph']=q['morph']+weight*(anchor['morph']-q['morph'])
        # A calibrated prop already has a single trajectory across the
        # entire edit. Only blend the independent pose channels.
        if q['arm']==anchor['arm'] and not q.get('has_prop'):
            q['motion']=q['motion']+weight*(anchor['motion']-q['motion'])
        if q.get('surface') is None:
            q['surface']=(int(q['source']),int(anchor['source']),weight)
            look=q['look']+weight*(anchor['look']-q['look'])
            q['look']=look/np.linalg.norm(look)

class Passage:
    def __init__(self,stage):
        self.ends={}
        cues=Edit('inside').rails
        edges={}
        for a,b in zip(cues,cues[1:]):
            if a.end!=b.start:continue
            for c,n in ((a,a.end-2),(a,a.end-1),(b,b.start),(b,b.start+1)):
                edges[n]=stage.frame(c.shot,n).marks
            for i in stage.seats:
                v=a.end-1
                early,late=edges[v][i],edges[v+1][i]
                raw0=early['kind']=='captured'
                raw1=late['kind']=='captured'
                if raw0==raw1:continue
                c,n,d=(b,v,1) if raw0 else (a,v+1,-1)
                main=edges[n][i]
                span={1:10.,2:17.,3:10.,4:18.}[i]
                span=min(span,(c.length+1)*.5)
                self.ends.setdefault((c.shot,i),[]).append(Link(main,edges[n-d][i],n,d,span))
    def reconcile(self,k,n,marks):
        for i,q in marks.items():
            links=self.ends.get((k,i),())
            if i==1 and len(links)==2:
                # The previous and next takes are already in the same facial
                # atlas, so blend local detail continuously over this gap.
                a,b=links
                x=np.clip((n-a.origin)/(b.origin-a.origin),0.,1.)
                x=x*x*(3.-2.*x)
                q['surface']=(int(a.q['source']),int(b.q['source']),float(x))
                v=a.q['look']+x*(b.q['look']-a.q['look'])
                q['look']=v/np.linalg.norm(v)
            for link in links:link.apply(q,n)

class ExposureField:
    """Join physical lights and local grades without averaging screen images.

    A measured film station keeps its own exposure throughout the shot.
    An observer who has remained at one point sees continuous transport
    across the edit, including at the previous station. Input is a function
    of the eye in the cabin and source time, never of playback history.
    """
    def __init__(self,flow,lights):
        self.links={}
        self.eyes={}
        self.lights=lights
        self.suns={}
        cues=Edit('inside').rails
        for c in cues:
            k=c.shot
            self.eyes[k]=flow.frame(k,c.start).film()[0][0]
            d=(-.867,.291,-.451) if k in (39,44,46) else (-.914,.307,.311) if k in (43,45) else (-.731,.527,.442)
            self.suns[k]=np.array(d)/np.linalg.norm(d)
        for a,b in zip(cues,cues[1:]):
            if a.end!=b.start:continue
            for c,d,i in [(a,b,0),(b,a,-1)]:
                entry=self.links.setdefault(c.shot,[])
                entry.append((a.end-.5,d.shot,i))

    @staticmethod
    def ramp(x):
        return 1. if x>=1. else x*x*(3.-2.*x)

    def set(self,scene,eye):
        k,n=scene.k,scene.n
        vec=scene.local_light
        sun=self.suns[k]
        mix=0.
        other=k
        end=0
        for centre,j,idx in self.links.get(k,()):
            t=abs(n-centre)
            if t>=7.5:continue
            u=self.ramp(np.linalg.norm(eye-self.eyes[k])/158.)
            if u<1.e-7:break
            v=self.ramp(np.linalg.norm(eye-self.eyes[j])/158.)
            mix=float((1.-self.ramp(t/7.5))*u/(u+v))
            other=j
            end=idx
            vec=vec+(self.lights[j][idx,1:]-vec)*mix
            sun=sun+(self.suns[j]-sun)*mix
            sun=sun/np.linalg.norm(sun)
            break
        scene.join=(float(other),mix)
        scene.light_end=end
        scene.sun=sun
        scene.window,scene.beam,scene.skylight,scene.edge,scene.bounce,scene.fog=map(float,vec)
        scene.lamp=(scene.beam,scene.edge,scene.bounce,scene.fog)

"""World blocking for the cabin. The camera rides the same clock as the actors.

Positions are centimetres. Only the camera is changed by exploration. Missing
reverse-angle performance stays explicitly marked as a choreographed bridge.
"""
from pathlib import Path
import json,math
import numpy as np
from acting import Take,rotation,view as original_view
from portrait import ASSETS,ROOT,orbit
from cutlist import SHOTS,CABIN
from crosscut import Passage
def normalize(v):
    return v/max(1.e-9,np.linalg.norm(v))
def progress(a,b,x):
    u=min(1.,max(0.,(x-a)/(b-a)))
    return u*u*(3.-2.*u)
def ease(a,b,t):return a+(b-a)*t
def rot(angles):
    x,y,z=np.radians(angles)
    a,b,c=np.cos([x,y,z]);d,e,f=np.sin([x,y,z])
    return np.array([[c,-f,0.],[f,c,0.],[.0,.0,1.]])@np.array([[1.,0.,0.],[0.,a,-d],[0.,d,a]])@np.array([[b,0.,e],[0.,1.,0.],[-e,0.,b]])
def matrix(R=None,P=None):
    q=np.eye(4)
    if R is not None:q[:3,:3]=R
    if P is not None:q[:3,3]=P
    return q
def chain(a,pt):return a[:3,:3]@pt+a[:3,3]
def interp_rotation(A,B,t):
    if t<=.00001:return A.copy()
    if t>=.99999:return B.copy()
    R=B@A.T
    q=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])
    mag=np.linalg.norm(q)
    if mag<1e-8:return A.copy()
    return rotation(q*(math.atan2(mag,np.trace(R)-1.)*t/mag))@A
def basis(q):
    _,d,r,u,f=orbit(q[0],q[1],1.,(0.,0.,0.),1000.)
    t=math.radians(q[2])
    co,si=math.cos(t),math.sin(t)
    return np.stack([r*co+u*si,u*co-r*si,-d])
def project(q,x):
    t=basis(q)@x
    return q[5:]+t[:2]*[q[4],-q[4]]/(1.-t[2]/q[3])
def points(nodes,n):
    if n<=nodes[0][0]:return np.array(nodes[0][1:],float)
    for i,key in enumerate(nodes[1:]):
        if key[0]>=n:
            u=progress(nodes[i][0],key[0],n)
            return ease(np.array(nodes[i][1:],float),np.array(key[1:],float),u)
    return np.array(nodes[-1][1:],float)
class StageMarks:
    def __init__(self,guides=True,continuous=True):
        self.reverse={}
        self.buds=None
        if guides:
            curve=ROOT/'asset'/'cabin'/'flowers.npz'
            if curve.exists():
                with np.load(curve) as f:self.buds=(f['clock'],f['height'])
        if guides:
            case=json.loads((ROOT/'evidence'/'receiver.json').read_text('utf-8-sig'))
            for k,v in case['shots'].items():
                self.reverse[int(k)]=np.asarray([i['delta'] for i in v['frames']])
        d=json.loads((ROOT/'evidence'/'cabin.json').read_text('utf-8-sig'))
        self.seats={int(k):np.array(s,dtype=float) for k,s in d['seats'].items()}
        self.lenses={int(k):q for k,q in d['cameras'].items()}
        self.takes={i:Take(ASSETS.with_name(f'crew{i:02d}')) for i in self.seats}
        self.base={39:29791,42:29995,43:30069,44:30079,45:30149,46:30195}
        self.before={i:None for i in self.seats}
        self.joins=None
        if guides and continuous:self.joins=Passage(self)
    def frame(self,k,n):
        k=int(k)
        self.k=k;self.n=n
        if not SHOTS[k]['frame']<=n<SHOTS[k]['end']:raise ValueError('shot clock disagreement')
        fig=self.lenses[k]
        primary=fig['primary']
        self.primary=primary
        self.pivot=self.seats[primary]
        c=np.array(fig['camera'],float)
        t=self.takes[primary]
        ref=self.base[k]-t.info[k][0]
        t.at(n)
        c[5:]+=t.cam[5:]-t.tracks['cams'+str(k)][ref,5:]
        self.camera=c
        self.axes=basis(c)
        self.marks={}
        for i in self.seats:self.marks[i]=self.performer(i,k,n)
        if self.buds is not None:self.marks[1]['has_prop']=True
        if self.joins:self.joins.reconcile(k,n,self.marks)
        return self
    def film(self,aspect=1920./692.):
        r,u,w=self.axes
        c=self.camera
        offset=(c[5:]-[960.,346.])*[1./960.,-aspect/960.]
        return (self.pivot+w*c[3],-w,r,u,c[3]*c[4]/1.92),offset
    def body(self,i,k,n):
        pos=self.seats[i].copy()
        size=1.;tilt=np.zeros(3);shift=np.zeros(3)
        if i==3:
            size=1.071
            shift=np.array([-2.061,3.12,.366])
            tilt=np.array([-2.17,2.57,-5.634 if k==39 else -1.73])
            if k==39:shift[0]-=.688
        elif i==4:
            size=1.047
            shift=np.array([-.106,5.287,1.213])
            tilt=np.array([.0,2.1,.25])
        elif i==2:
            size=1.017
            if k==39:
                shift=np.array([.973,2.941,2.3]);tilt=np.array([-3.87,-4.293,3.551])
            else:
                amp=progress(30109,30139,n)
                shift=ease(np.array([-1.26,1.09,2.1]),np.array([-.6,1.53,2.3]),amp)
                tilt=ease(np.array([-2.,-2.,-.671]),np.array([-.9,2.34,1.6]),amp)
        if i!=1 or k in (39,43,45):
            wave=math.sin(n*.079+i*2.742)
            shift[1]+=.117*wave
            tilt[0]+=.214*wave
        root=matrix(rot(tilt)*size,pos+shift)
        bolster=np.zeros(3)
        if i==3:bolster[:]=[-1.393,.873,.0]
        if i==4:bolster[:]=[.0,.221,-.926]
        if i==2:bolster[:]=[.0,.43,-.78]
        chair=matrix(P=pos+bolster)
        return root,chair,size
    def bridge(self,i,k,n):
        t=self.takes[i]
        if k in t.clips:
            t.at(n)
            return n,t.model.copy(),t.values.copy(),'captured'
        # Keep time flowing outside a camera's field of view. Only connect
        # a take's recorded endpoints. Do not fit hidden arcs as observations.
        if i==1:
            a,b=(30036,30079) if k==43 else (30141,30167)
            u=progress(a,b,n)
            A,f=t.at(a);B,g=t.at(b)
            R=interp_rotation(A[:3,:3],B[:3,:3],u)
            m=matrix(R,ease(A[:3,3],B[:3,3],u))
            params=ease(f,g,u)
            turn=points([(30036,2.,15.,0.),(30050,.5,25.,.28),(30072,1.,22.,-.8),(30079,-2.,14.,-.8)],n) if k==43 else np.array([.4,10.,-.6])
            R=rot(turn)@m[:3,:3]
            pivot=np.array([.0,1.1,-3.2])
            m[:3,3]+=(m[:3,:3]-R)@pivot+np.array([1.271,-.466,1.783])
            m[:3,:3]=R
            if k==43:
                params[:2]=np.maximum(params[:2],.793*math.exp(-((n-30058.)/1.91)**2))
                params[4]*=.317
            return float(a if u<.5 else b),m,params,'joined'
        if i==2:
            if k==42:
                src=30037.
                q,params=t.at(src);q=q.copy();params=params.copy()
                q[:3,:3]=rot((1.,2.48*math.sin(n*.134),.312))@q[:3,:3]
                params[4]*=.275
            elif k==44:
                u=progress(30110,30140,n)
                A,f=t.at(30078);B,g=t.at(30142)
                q=matrix(interp_rotation(A[:3,:3],B[:3,:3],u),ease(A[:3,3],B[:3,3],u))
                params=ease(f,g,u)
                src=30078. if u<.5 else 30142.
                params[4]=.048+.172*progress(30126,30139,n)
                extra=points([(30079,1.3,-13.,.8),(30099,2.9,-13.3,.6),(30131,2.7,-15.6,-.41),(30142,1.,-11.,-.54)],n)
                R=rot(extra)@q[:3,:3]
                q[:3,3]+=(q[:3,:3]-R)@np.array([0.,.68,.112])+[-1.917,3.631,.863]
                q[:3,:3]=R
            else:
                src=30166.
                A,f=t.at(src)
                q=A.copy();params=f.copy()
                extra=points([(30166,0.,-31.,0.),(30184,2.,-34.,1.2),(30196,2.73,-26.,-1.25),(30203,3.9,-3.,-4.),(30209,5.8,32.,-6.)],n)
                q[:3,:3]=rot(extra)@A[:3,:3]
                NB=np.array([0.,-2.98,-.932])
                q[:3,3]=A[:3,3]+(A[:3,:3]-q[:3,:3])@NB+[-1.916,2.666,-.147]
                params[4]=.068+.085*math.sin(n*.43)**2
                params[:2]=np.minimum(params[:2],.29)
            # Use the right-side skin observation for this cut. Expression,
            # head and arm timing above are independent of the skin sample.
            if k in (44,46):src=31477.
            return src,q,params,'joined'
        if i==3:
            # Angles recover the visible broad head turn in the reverse cut.
            turns=[(29995,7.,-1.,-3.,.17),(30048,1.,22.,.61,.19),(30079,1.,37.,-3.,.48),
                   (30086,4.,23.,-4.,.31),(30100,2.,-39.,1.,.21),(30117,-2.2,-30.,1.,.263),
                   (30131,3.,1.27,-1.,.36),(30142,0.,-1.,-2.,.21),(30167,1.,-.6,-.7,.148),
                   (30187,1.5,-7.,1.,.095),(30202,2.,-12.6,1.1,.25),(30209,1.,-23.,-2.,.581)]
            x,y,z,gape=points(turns,n)
            src=30312.
            _,v=t.at(src)
            v=v.copy();v[4]=gape
            v[:2]=.083+.919*max(math.exp(-((n-k0)/1.927)**2) for k0 in (30091.,30139.,30204.))
            v[2:4]=(.166*math.sin(n*.129),-.028)
            R=rot([x,y,z])
            pivot=np.array([0.,-7.,-4.048])
            return src,matrix(R,pivot-R@pivot+[.313,.0,-3.212]),v,'staged'
        src=30278.
        A,v=t.at(src)
        q=A.copy()
        q[:3,:3]=rot((math.sin(n*.038),3.3*math.sin(n*.099),1.4*math.sin(n*.081)))@A[:3,:3]
        return src,q,v.copy(),'staged'
    def align(self,i,t,root,size,m):
        # Keep the observed location of the eyes as the film camera changes.
        # Convert the old per-role pose to the common seat and lens frame.
        c=t.cam.copy()
        c[3]=1./c[3]
        scale_root=root[:3,:3]/size
        A=scale_root.T@self.axes.T@basis(c)
        new=m.copy()
        new[:3,:3]=A@m[:3,:3]
        anchor=np.array([0.,1.09,2.66])
        local=chain(m,anchor)
        pixel=project(c,local)
        ref=self.camera
        q=self.axes@(chain(root,local)-self.pivot)
        q[:2]=(pixel-ref[5:])*(1.-q[2]/ref[3])/[ref[4],-ref[4]]
        wp=self.pivot+self.axes.T@q
        new[:3,3]=scale_root.T@(wp-root[:3,3])/size-new[:3,:3]@anchor
        # Bound correction where a distant low-resolution background face
        # lacks enough evidence to justify moving it outside the collar.
        base=np.array([0.,-6.98,-4.132])
        jump=chain(new,base)-base
        d=np.linalg.norm(jump)
        if d>4.47:new[:3,3]-=(1.-4.47/d)*jump
        return new
    @staticmethod
    def lift_time(keys,n):
        if n<=keys[0][0]:return float(keys[0][1])
        for a,b in zip(keys,keys[1:]):
            if n<=b[0]:return float(ease(a[1],b[1],(n-a[0])/(b[0]-a[0])))
        return float(keys[-1][1])
    def gesture(self,i,k,n):
        arm='';fraction=1.
        motion=np.zeros(3)
        if i==1:
            if k==39:
                motion[0]=self.lift_time([(29791,1.),(29795,.968),(29798,.61),(29802,.304),(29806,.0)],n)
                motion[1]=self.lift_time([(29791,.43),(29799,.36),(29805,-.27),(29820,.23),(29844,.713),(29867,.31),(29898,.18),(29919,-.18)],n)
            else:
                motion[1]=self.lift_time([(29995,-6.54),(30030,-6.92),(30068,-6.646),(30079,-3.38),
                    (30089,-.76),(30114,-.714),(30134,-.55),(30143,-2.92),(30161,-3.459),
                    (30167,-1.898),(30172,-.704),(30191,-.38),(30209,-.511)],n)+.081*math.sin(n*.281)
            if self.buds is not None:motion[1]=np.interp(n,*self.buds)
        if i==2 and k!=39:
            arm='held'
            if n>=30125:
                arm='point'
                fraction=self.lift_time([(30125,.0),(30127,.071),(30130,.273),(30132,.516),(30134,.672),
                      (30135,.776),(30136,.867),(30137,.934),(30138,.977),(30139,.993),(30140,1.)],n)
                motion[2]=self.lift_time([(30125,.0),(30135,.86),(30137,1.05),(30139,.533),(30142,.0),
                                  (30153,-.071),(30166,.442),(30169,.993),(30176,1.222),(30190,1.291),(30209,1.124)],n)
            else:motion[0]=.081*math.sin(n*.313)
        if i==3 and n>=30198:
            arm='raise'
            fraction=self.lift_time([(30198,.0),(30200,.026),(30202,.239),(30204,.598),(30206,.827),(30209,1.)],n)
        return arm,fraction,motion
    def performer(self,i,k,n):
        t=self.takes[i]
        root,chair,size=self.body(i,k,n)
        source,m,w,kind=self.bridge(i,k,n)
        direct=(kind=='captured')
        t.at(source)
        if direct:m=self.align(i,t,root,size,m)
        if i==2 and k in self.reverse:
            # A visible earpiece anchors the previously unobserved side
            # of the turn. The face performance itself is still a bridge.
            vals=self.reverse[k]
            slot=min(len(vals)-1,max(0.,n-SHOTS[k]['frame']))
            j=int(slot);v=ease(vals[j],vals[min(len(vals)-1,j+1)],slot-j)
            base=np.array([0.,-6.98,-4.132])
            R=rot(v[:3])@m[:3,:3]
            M=matrix(R,(m[:3,:3]-R)@base+m[:3,3]+v[3:])
            travel=chain(M,base)-base
            # Assign the larger lean to the torso so the neck stays in
            # the pressure collar even on the deepest turn away.
            lean=travel*np.array([.496,.289,.649])
            diff=travel-lean;mag=float(np.linalg.norm(diff))
            if mag>4.42:lean+=diff*(1.-4.42/mag)
            root[:3,3]+=root[:3,:3]@lean
            M[:3,3]-=lean
            m=M
        if i==4:
            # Preserve the world-space head while distributing its lean
            # through the shoulders. A forward-tipped helmet liner should
            # meet the neck below the ear rather than run across the jaw.
            pivot=np.array([.0,-6.44,-4.884])
            reach=chain(m,pivot)-pivot
            lean=np.array([.56,-2.12,-1.417])+reach*np.array([.37,.53,.378])
            root[:3,3]+=root[:3,:3]@lean
            m=m.copy()
            m[:3,3]-=lean
        arm,fraction,motion=self.gesture(i,k,n)
        ref=original_view(t.cam)[0]
        look=normalize((ref-t.model[:3,3])@t.model[:3,:3])
        return dict(id=i,folder=f'crew{i:02d}',head=m,root=root,chair=chair,scale=size,morph=w,
                    source=source,kind=kind,arm=arm,fraction=fraction,motion=motion,last=t.info[t.current][1]-1,look=look,light=1.)
def check():
    from cutlist import Edit
    flow=StageMarks()
    hi={i:0 for i in flow.takes};tip={};prev={}
    for cue in Edit('inside').rails:
        k=cue.shot
        for n in range(cue.start,cue.end):
            flow.frame(k,n)
            for i,q in flow.marks.items():
                h=q['head']
                assert np.isfinite(h).all() and np.isfinite(q['morph']).all()
                assert abs(np.linalg.det(h[:3,:3])-1.)<.0002
                neck=chain(h,np.array([0.,-6.98,-4.132]))
                hi[i]=max(hi[i],np.linalg.norm(neck-[0.,-6.98,-4.132]))
                if n>cue.start:
                    r=h[:3,:3]@prev[i][:3,:3].T
                    a=np.degrees(np.arccos(np.clip((np.trace(r)-1.)*.5,-1.,1.)))
                    tip[i]=max(tip.get(i,(0,0)),(round(float(a),2),n))
                prev[i]=h
    print('Four-seat playback, maximum one-frame turn (deg/frame), max collar travel cm')
    print(tip,{i:round(float(v),2) for i,v in hi.items()})
if __name__=='__main__':check()

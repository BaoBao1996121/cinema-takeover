"""Reversible, seek-safe motion on the transfer deck.
The 75 frames use a common clock, with the camera solve removed from the
screen observations before estimating a velocity in deck coordinates.
"""
from pathlib import Path
import json, math
import numpy as np
from numpy import sin,cos,pi
FOLDER=Path(__file__).resolve().parent/'asset'/'pier'
ROAD=-2.047
def hsv(s):return np.frombuffer(bytes.fromhex(s),np.uint8).astype('f')/190.
def motion_time(n):return float(np.clip((n-28381.)/24.,0.,74./24.))

# Units in the surveyed car frame. North is positive Y and model front is
# negative Y. The cab axes run from the camera-facing end toward the load.
def paths():
    cars=[]
    def add(model,x,y,speed,bearing,size,paint,goods='E2DED2',both=False):
        cars.append([model,x,y,speed,bearing,size,paint,goods,both])
    add('box',-15.096,-26.221,.0,1.74,1.023,'838470','919685')
    add('box',-12.772,-27.631,.0,-2.1,.974,'888578','838878')
    add('fork',-6.743,-27.057,1.971,-.432,1.042,'C4CABD')
    add('fork',-.327,-21.834,1.299,1.078,.993,'E7E5DA')
    add('fork',-.94,-27.34,1.573,.652,1.012,'BFC1B8')
    add('tug',2.659,-29.561,1.338,1.143,.81,'B4B8B4')
    add('pickup',2.627,-24.461,1.474,2.389,.969,'CFD1C5')
    add('pickup',1.202,-36.731,1.067,-1.027,.96,'C1BFB7')
    add('tug',3.313,-41.583,-1.061,180.426,1.088,'B6BED0')
    add('van',9.646,-46.015,.052,11.403,1.03,'B4B9B2')
    add('truck',28.714,-29.376,.663,58.147,1.032,'968C77','908675')
    add('pickup',32.672,-30.61,.0,78.8,1.064,'B64330','8F392D')
    add('fork',22.137,-24.63,.0,-123.9,1.04,'BABFB9')
    add('pickup',23.061,-40.014,.0,84.,1.12,'D5DACF')
    add('pickup',24.86,-37.601,.202,89.,1.094,'C1C7BD')
    add('pickup',23.96,-22.795,.0,72.14,.933,'828D85')
    add('van',27.71,-36.18,.0,-88.6,1.022,'C2C4B4')
    add('truck',26.849,-34.46,.0,93.,1.033,'A8A89F','74766E')
    add('box',-24.219,-17.612,.0,-84.,.9,'8A8D81')
    # Further service equipment is visible looking back from the lift.
    rng=np.random.default_rng(43405)
    for s in (-1,1):
        for j in range(6):
            x=s*(34.02+j*1.539)
            y=-20.3-j*1.13
            if x>0. and y> -25.:continue
            add(rng.choice(['van','fork','box','pickup']),x,y,.0,-s*20.,rng.uniform(.89,1.126),
                rng.choice(['D3D4C6','A8A895','CACBC3','899693']))
        for j in range(4):
            x=(14.17+j*3.476)*s
            y=23.16+rng.uniform(-1.76,1.798)
            if 21.<abs(x)<26.:continue
            add(rng.choice(['pickup','box']),x,y,.0,177.,rng.uniform(.954,1.137),
                rng.choice(['D3D4C6','8F8C75','958672']),both=True)
        for j in range(7):
            x=s*(20.461+j*4.829)
            if s==1 and j>=4:continue
            y=-49.19-j%2*1.605
            add(rng.choice(['van','tug','truck','box']),x,y,.0,rng.uniform(-94.,-78.)*s,rng.uniform(.914,1.081),'BFC2BB',both=True)
        for j in range(6):
            x=s*(1.842+j*1.781)
            if j in (1,3):continue
            y=-58.933-j%2*4.61
            add(rng.choice(['pickup','van','box']),x,y,rng.uniform(1.121,1.562),rng.uniform(-3.93,3.319),
                rng.uniform(.92,1.04),'B1B6AC')
    return cars

def people():
    rng=np.random.default_rng(67427)
    cast=[]
    def place(x,y,speed,angle=.0,kind=None,scale=None):
        if kind is None:kind=int(rng.choice([0,1,2,2,2,2]))
        if scale is None:scale=rng.uniform(.911,1.078)
        hue=rng.choice(['94A9AF','C4BBAC','788780','9EA195','7D959F','ACAFA9','889AAC','BCC6C1','B6AF9E','658090'])
        leg=rng.choice(['B7ADB0','94989E','BEBCC0','ADB7BA','B99F8A','D1C8B0','868985'])
        cast.append(['walk%d'%kind,x,y,speed,angle,scale,hue,leg,False])
    for pin in [
        (-12.661,-31.762,1.77,.546),(-9.94,-27.834,1.827,-.391),(-9.78,-24.623,1.711,-.423),
        (-9.971,-31.88,1.845,1.73),(-7.877,-28.16,1.819,-.497),(-6.433,-30.84,1.761,1.911),
        (-7.833,-31.531,1.442,-.2),(-8.12,-33.167,1.61,3.188),(-5.401,-31.91,2.141,1.12),
        (-7.61,-36.172,1.807,-.253),(-5.586,-38.51,1.82,.332),
        (-6.975,-19.479,1.661,-.849),(-16.411,-25.367,.997,-.841),
        (4.58,-37.291,1.291,4.277),(12.608,-36.114,.201,179.1,0),
        (12.026,-39.375,1.443,5.238),(10.013,-42.211,1.676,-1.328),
        (10.123,-39.07,1.58,2.319),(11.266,-36.449,1.6,4.94),(10.1,-28.5,.0,69.23,0),
        (-18.449,-23.69,.756,-1.74,0),(-17.842,-22.662,.0,-71.12,0),(-16.377,-20.982,1.441,-3.2),
        (-12.398,-20.911,.571,32.274,0),(-14.397,-22.72,.24,21.81,2),
        (-11.592,-25.66,1.077,.54,1),(-11.648,-22.96,1.242,-2.51),
        (-5.233,-24.844,1.513,1.016),(-5.11,-28.361,1.893,-2.218),
        (-7.291,-24.94,1.681,-5.209),(-7.876,-22.73,1.627,-1.673),
        (-4.561,-28.316,1.451,-1.847),(-5.167,-26.796,1.518,-3.223),
        (-8.433,-35.421,1.261,1.124),(-6.433,-38.707,1.496,-2.903),
        (-6.447,-42.175,1.27,.0),(-6.861,-50.451,1.461,3.781),
        (11.686,-25.622,1.716,2.191),(11.136,-24.23,1.648,-.639),(9.947,-26.751,1.224,-4.773),
        (8.798,-23.987,1.581,1.87),(8.667,-30.917,1.718,.886),(12.149,-32.855,1.712,-1.438),
        (10.341,-34.914,1.68,4.78),(10.746,-33.318,1.417,2.341),
        (11.077,-32.114,1.247,2.013),(12.344,-45.111,1.884,1.205),
        (12.421,-30.123,1.891,3.881),(11.681,-30.478,1.745,1.144),
        (11.621,-39.687,1.634,2.421),(9.777,-31.634,1.11,-3.131),
        (-2.713,-21.616,.21,99.41,0),(-2.367,-19.491,.302,-11.78,0),
        (5.843,-24.63,.0,84.4,0),(5.622,-25.319,.12,-24.3,0),
        (7.036,-33.171,.34,-33.37,0),(4.868,-18.881,.84,44.17,2),
        (5.442,-35.876,1.324,-.813),(6.708,-36.143,1.539,1.341),
        (14.71,-24.616,1.781,-.849),(14.786,-30.416,1.511,-.716),
        (16.561,-21.69,.476,88.421,0),(18.921,-25.108,.171,-38.4,0),
        (20.393,-31.926,.32,-84.,1),(22.589,-27.544,.0,58.7,0),
        (25.512,-29.93,.322,-67.44,0),(19.638,-40.621,1.281,-1.361,1),
        (20.427,-36.237,1.122,3.98),(24.219,-42.321,.61,-41.37,0),
        (-17.374,-34.478,1.524,11.33,2),(-15.773,-34.625,.298,-1.633,0),
        (-10.163,-37.759,1.602,1.5),(-14.607,-41.47,1.632,-2.668),(-16.773,-42.61,1.147,2.173)]:
        place(*pin)
    return cast

def xRot(a):
    a=np.atleast_1d(a)
    O=np.zeros((len(a),3,3),'f')
    s=sin(a);c=cos(a)
    O[:,0,0]=1;O[:,1,1]=O[:,2,2]=c;O[:,2,1]=s;O[:,1,2]=-s
    return O
def zRot(a):
    a=np.atleast_1d(a)
    O=np.zeros((len(a),3,3),'f')
    s=sin(a);c=cos(a)
    O[:,2,2]=1;O[:,0,0]=O[:,1,1]=c;O[:,1,0]=s;O[:,0,1]=-s
    return O
def vec(x=0.,y=0.,z=0.):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def rot(M,V):
    return np.einsum('...ij,...j->...i',M,V)
def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)
def pack(R,T,basis,origin,pivot):
    B=R@basis
    A=np.empty(B.shape[:-1]+(4,),'f')
    A[:,:,:3]=B
    A[:,:,3]=T+rot(R,origin)-rot(B,pivot)
    return A

class Fleet:
    """One small pose packet per model type / instance, indexed in GLSL."""
    def __init__(self,adjust=True):
        self.spec=json.loads((FOLDER/'wheels.json').read_text('utf8'))
        self.all=paths()+people()
        if adjust:
            tuning=json.loads((FOLDER/'road_offsets.json').read_text('utf8'))
            if len(self.all)!=tuning['count']:raise ValueError('Rerun the apron audit after changing crowd size')
            for word,(dx,dy) in tuning['offsets'].items():
                path=self.all[int(word)]
                path[1]+=dx;path[2]+=dy
        self.indices={}
        for i,path in enumerate(self.all):self.indices.setdefault(path[0],[]).append(i)
        data=np.array([p[1:6] for p in self.all],'f')
        self.starts=data[:,:2]
        self.rate=data[:,2]
        self.R=zRot(np.radians(data[:,3]))
        self.size=data[:,4]
        self.velocity=-self.R[:,:2,1]*self.rate[:,None]
        self.R*=self.size[:,None,None]
        self.color=np.array([[*hsv(v[6]),1.] for v in self.all],'f')
        self.extra=np.array([[*hsv(v[7]),1.] for v in self.all],'f')
        self.both=np.array([v[8] for v in self.all])
        self.seed=np.random.default_rng(471).random((len(self.all),4),dtype=np.float32)
    def centers(self,n):return self.starts+self.velocity*motion_time(n)
    def act(self,R,T,v,S,time,seed):
        # Compute contact phase from travelled distance. During stance
        # local ankle motion cancels root speed; knee solved in the
        # sagittal plane. All phase offsets are per performer.
        phase=seed[:,0]
        speed=v/S
        run=smooth((speed-.674)/.692)
        move=smooth(speed/.37)
        freq=np.minimum(3.08,(.64+.684*speed+.24*seed[:,1]))*move
        freq=np.where(speed>.001,np.maximum(.37,freq),0.)
        stride=speed/np.maximum(.37,freq)
        t=(freq*time+phase)%1.
        support=.496-.204*run
        stop=2*pi*(t-support*.5)
        breathe=sin(4.671*time+6.02*seed[:,3])
        h=.317-.013*run-(.003+.012*run)*cos(2.*stop)*move+.0019*breathe
        # Additional head clearance for planted ankles is handled at the
        # pelvis, ensuring that legs do not lengthen.
        parts=[None]*12
        pose=[]
        for i,s in enumerate((-1,1)):
            stamp=(t+.5*i)%1.
            flight=np.maximum(.0,(stamp-support)/(1.-support))
            swing=sin(pi*flight)
            x=s*.038
            ankleY=(stamp-.5*support-smooth(flight))*stride
            ankleY+=.046*run*swing*sin(2.*pi*flight)
            ankleZ=.043+move*swing*(.029+.059*run+.044*run*(1.-flight))
            d=.147+.119
            shift=np.maximum(.0,np.sqrt(np.maximum(.0,d*d-ankleY*ankleY)))
            h=np.minimum(h,ankleZ+shift)
            pose.append((i,s,x,ankleY,ankleZ,swing,flight))
        root=vec(.008*move*cos(stop),.0,h)
        lean=.03+.154*run+.016*breathe
        turn=-sin(stop)*move
        body=zRot(.116*turn)@xRot(lean)
        parts[0]=pack(R,T,body,root,(.0,.0,.314))
        neck=root+rot(body,(0.,.0,.215))
        look=-.144*turn+.21*sin((time*.77+seed[:,3])*2.24+phase*6.28)
        head=zRot(look)@xRot(.068+.044*run+.027*breathe)
        parts[1]=pack(R,T,head,neck,(.0,.0,.529))
        for i,s,x,Y,Z,swing,flight in pose:
            group=2+i*5
            hip=root+np.array((x,.0,.0))
            ankle=vec(x,Y,Z)
            delta=ankle-hip
            D=np.linalg.norm(delta[:,1:],axis=1).clip(.02,.266)
            proj=(.147**2-.119**2+D*D)/(2.*D)
            bent=np.sqrt(np.maximum(.0,.147**2-proj**2))
            knee=hip+delta*(proj/D)[:,None]+vec(.0,delta[:,2],-delta[:,1])*(bent/D)[:,None]
            Q=xRot(np.arctan2(knee[:,1]-hip[:,1],hip[:,2]-knee[:,2]))
            B=xRot(np.arctan2(Y-knee[:,1],knee[:,2]-Z))
            A=xRot(move*(.289+.676*run)*swing*(1.-1.156*flight))
            parts[group]=pack(R,T,Q,hip,(x,0.,.314))
            parts[group+1]=pack(R,T,B,knee,(x,0.,.167))
            parts[group+2]=pack(R,T,A,ankle,(x,0.,.048))
            arm=-s*turn*(.282+.636*run)+.114+.223*run
            fore=arm-(.338+.993*run+.067*breathe)
            shoulder=root+rot(body,(.085*s,0.,.161))
            upper=xRot(arm)
            elbow=shoulder+rot(upper,(.0,.0,-.104))
            parts[group+3]=pack(R,T,upper,shoulder,(s*.085,.0,.475))
            parts[group+4]=pack(R,T,xRot(fore),elbow,(s*.085,.0,.371))
        return parts
    def matrix(self,k,n):
        allX=self.centers(n)
        t=motion_time(n)
        arrays=[];batches=[]
        offset=0
        for model,indices in self.indices.items():
            ids=np.asarray(indices)
            if k!=15:ids=ids[self.both[ids]]
            if not len(ids):continue
            R=self.R[ids];speed=self.rate[ids];S=self.size[ids]
            T=np.column_stack([allX[ids],np.full(len(ids),ROAD,'f')])
            if model.startswith('walk'):
                bones=self.act(R,T,speed,S,t,self.seed[ids])
            else:
                d=self.spec[model]
                spin=xRot(t*speed/(S*d['radius']))
                bones=[np.concatenate([R,T[:,:,None]],axis=2)]
                for y in d['axle']:
                    x=(.0,y,d['radius'])
                    bones.append(pack(R,T,spin,x,x))
            block=np.concatenate([self.color[ids,None],self.extra[ids,None],*bones],axis=1)
            batches.append((model,len(ids),offset,block.shape[1]))
            offset+=len(ids)*block.shape[1]
            arrays.append(block.reshape(-1,4))
        return batches,np.ascontiguousarray(np.concatenate(arrays),'f')

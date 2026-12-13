"""Fitted character head. Reference photographs are offline texture sources.
Runtime assets contain only a static surface atlas and an indexed mesh,
not a live camera, 3D projection cache or a stack of alternate views.
"""
import sys,os,math,json
from pathlib import Path
from functools import lru_cache
import cv2,numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial.transform import Rotation
from facial import STUDIO,ART,crop,mat,project,read_template,TRAIN,TEST
from proof import BASE
from cast_profile import ASSETS,ACTOR,LOOK,CAPTURE_HOME
ASSETS.mkdir(parents=True,exist_ok=True)
SURVEY=np.load(ART/'fit.npz')
V=SURVEY['vertices'].copy()
T=SURVEY['faces'].copy()
TAU=np.pi*2
RIM=np.array([10,109,67,103,54,21,162,127,234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,323,454,356,389,251,284,332,297,338])
def clamp(x):return np.clip(x,0.,1.)
def smooth(a,b,x):
    t=clamp((x-a)/(b-a))
    return t*t*(3.-2.*t)
def unit(x):
    x=np.asarray(x)
    return x/np.maximum(1.e-8,np.linalg.norm(x,axis=-1,keepdims=True))
@lru_cache(None)
def photo(n):
    if n not in TRAIN:raise RuntimeError('Validation frame cordoned off')
    return cv2.cvtColor(crop(n),cv2.COLOR_BGR2RGB)
@lru_cache(None)
def landmark(n):
    if n not in TRAIN:raise RuntimeError('Validation frame cordoned off')
    return np.load(ART/f'land{n}.npz')['points'][:468,:2]
def pose(n):
    if n not in TRAIN:raise RuntimeError('Validation frame cordoned off')
    return SURVEY[f'p{n}']
def sample(n,coords):
    mx=np.ascontiguousarray(coords[:,:,0],np.float32)
    my=np.ascontiguousarray(coords[:,:,1],np.float32)
    return cv2.remap(photo(n),mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')
def uv_source():
    lines=(CAPTURE_HOME/'base.obj').read_text().splitlines()
    uv=np.asarray([r.split()[1:] for r in lines if r.startswith('vt ')],float)
    uv[:,1]=1.-uv[:,1]
    ids=np.array([[int(t.split('/')[1])-1 for t in x.split()[1:]] for x in lines if x.startswith('f ')],np.int32)
    mapped=uv.copy()
    mapped[T.reshape(-1)]=uv[ids.reshape(-1)]
    return mapped
def raster(vertices,triangles,width,height):
    buffer=np.zeros((height,width,3),'f')
    tid=np.full((height,width),-1,np.int32)
    for i,ids in enumerate(triangles):
        p=vertices[ids]
        x,y=np.maximum(0,np.floor(p.min(axis=0)).astype(int))
        X,Y=np.minimum([width,height],np.ceil(p.max(axis=0)).astype(int)+1)
        if X<=x or Y<=y:continue
        E=(p[1:]-p[0])
        if abs(np.linalg.det(E))<1.e-8:continue
        grid=np.mgrid[y:Y,x:X][::-1].transpose(1,2,0)
        loc=(grid-p[0])@np.linalg.inv(E)
        uvw=np.concatenate([1.-loc.sum(axis=2,keepdims=True),loc],axis=-1)
        mask=uvw.min(axis=2)>-1.e-6
        buffer[y:Y,x:X][mask]=uvw[mask]
        tid[y:Y,x:X][mask]=i
    return tid,buffer
@lru_cache(None)
def undertone():
    if ACTOR=='crew01':return np.ones(3)
    from identity import median_colour
    centre=np.median(np.stack([median_colour(n) for n in LOOK['views']]),axis=0)
    value=np.clip(centre/np.float64([99.,72.,57.]),.264,1.168)
    return .834*value+.166*np.median(value)
def extension(pos):
    """Diffuse base for skin continuing past the photo boundary."""
    x,y,z=np.moveaxis(np.asarray(pos),-1,0)
    a=smooth(-8.,-.7,y)
    l=smooth(4.1,-5.6,x)
    b=smooth(-5.6,.36,z)
    k=smooth(1.9,6.4,y)
    v=(.107+.114*a+.081*b+(.053+.129*b)*l+.050*k)
    v*=.73+.27*smooth(-10.,-6.31,y)
    v*=1.-.087*smooth(7.66,10.2,y)
    v+=.045*l*smooth(-6.1,-2.1,z)*smooth(-7.,-2.4,y)
    return np.stack([v,v*(.69+.105*v),v*(.526+.198*v)],axis=-1)*undertone()
def skin(width=1024):
    if ACTOR!='crew01':
        from identity import neutral
        return neutral(width)
    uv=uv_source()
    table,weights=raster(uv*width-.5,T,width,width)
    margin=distance_transform_edt(table>=0)
    yy,xx=distance_transform_edt(table<0,return_distances=False,return_indices=True)
    table=table[yy,xx]
    weights=weights[yy,xx]
    rgb=np.empty((width,width,3),'f')
    for i in range(0,width,160):
        g=slice(i,i+160)
        def interp(points):return np.sum(np.float32(points)[T[table[g]]]*weights[g,:,:,None],axis=2)
        pos=interp(V)
        x,y,z=pos.transpose(2,0,1)
        def tex(n):return sample(n,interp(landmark(n)))
        # Prioritise a single, sharp expression for both eyes and the mouth.
        base=tex(29995)
        side=tex(30033)
        far=tex(30195)
        near=tex(30079)
        w=smooth(4.95,7.21,-x)*smooth(3.,-.52,z)
        c=base+(side*np.array([1.05,1.024,1.022])-base)*w[...,None]*.37
        # Favour the corresponding cheek in the opposite three-quarter view.
        w=smooth(3.76,6.66,x)*smooth(5.5,1.28,z)
        w*=(1.-smooth(-2.,-6.,y))*(1.-smooth(1.,2.7,y))
        c+=(near*[.946,1.,1.026]-c)*w[...,None]*.43
        coords=interp(landmark(30195))
        sx,sy=coords.transpose(2,0,1)
        # The microphone and zip overlap the mandibular arch. Nearer the
        # ear the silhouette in the reference includes hardware, not skin.
        clean=smooth(453.,415.,sx)
        clean=np.maximum(clean,smooth(572.,598.,sy))
        w=smooth(2.14,5.26,x)*smooth(2.3,.18,y)*clean
        w*=smooth(-8.35,-6.21,y)
        c+=(far*[.879,.903,.919]-c)*w[...,None]*.892
        fallback=extension(pos)*255.
        fade=1.-smooth(0.,34.,margin[g])
        fade=np.maximum(fade,smooth(5.3,7.63,x)*smooth(3.,.62,z)*(.29+.71*(1.-clean)))
        fade=np.maximum(fade,smooth(5.54,7.73,y)*smooth(1.,6.,z)*.835)
        fade=np.maximum(fade,(1.-smooth(21.,66.,c[:,:,0]))*smooth(4.42,6.61,x)*smooth(4.,1.,z))
        # Spread the edge colour across a real-space transition instead of
        # a fixed number of UV pixels at a highly foreshortened temple.
        border=smooth(1.832,-2.778,z)*smooth(3.88,6.281,-x)
        border=np.maximum(border,.875*smooth(5.81,7.84,-x)*smooth(-1.19,-4.161,y))
        c+=(fallback-c)*np.maximum(fade,border)[...,None]
        rgb[g]=c
    return (np.clip(rgb,0,255)+.5).astype('u1'),uv

def normals(v,f):
    n=np.zeros_like(v,dtype=float)
    delta=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for a in f.T:np.add.at(n,a,delta)
    return unit(n)
def grid(nx,ny,flip=False):
    v=np.arange(nx*ny).reshape(ny,nx)
    tri=np.stack([v[:-1,:-1],v[:-1,1:],v[1:,1:],v[1:,1:],v[1:,:-1],v[:-1,:-1]],axis=2).reshape(-1,3)
    return tri[:,::-1] if flip else tri
def refine(V,F,UV,passes=1,relax=.29):
    V,F,UV=V.copy(),F.copy(),UV.copy()
    for _ in range(passes):
        edges,lookup,counts=np.unique(np.sort(F[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0,return_inverse=True,return_counts=True)
        a,b,c=F.T
        d,e,f=(len(V)+lookup).reshape(-1,3).T
        V=np.vstack([V,V[edges].mean(1)])
        UV=np.vstack([UV,UV[edges].mean(1)])
        F=np.vstack([np.c_[a,d,f],np.c_[b,e,d],np.c_[c,f,e],np.c_[d,e,f]])
        near=np.zeros_like(V)
        m=np.zeros(len(V))
        for r,j in ((0,1),(1,2),(2,0)):
            np.add.at(near,F[:,r],V[F[:,j]])
            np.add.at(m,F[:,r],1.)
        mm=relax*np.ones(len(V))
        mm[np.unique(edges[counts==1])]=0
        mm[len(m)-len(edges)+np.where(counts==1)[0]]=0
        V+=(near/np.maximum(1.,m[:,None])-V)*mm[:,None]
    return V,F,UV

class Actor:
    def __init__(self):
        self.groups=[]
        self.rng=np.random.default_rng(724819)
    def add(self,key,v,f,role,tint=(1.,1.,1.),uv=None,n=None):
        v=np.asarray(v).reshape(-1,3)
        f=np.asarray(f,np.int32).reshape(-1,3)
        if uv is None:uv=np.zeros((len(v),2))
        if n is None:n=normals(v,f)
        n=np.asarray(n).reshape(-1,3)
        tint=np.broadcast_to(np.asarray(tint),v.shape)
        uv=np.asarray(uv).reshape(-1,2)
        a=np.column_stack((v,n,tint,np.full(len(v),role),uv)).astype('f')
        assert np.isfinite(a).all(),key
        self.groups.append((key,a,f))
    def surface(self,key,pp,role,tint=(1.,1.,1.),uv=None,n=None,flip=False,wrap=False):
        pp=np.asarray(pp)
        ny,nx=pp.shape[:2]
        f=grid(nx,ny,flip)
        if n is None and wrap:
            n=normals(pp.reshape(-1,3),f).reshape(ny,nx,3)
            n[:,0]=n[:,-1]=unit(n[:,0]+n[:,-1])
        self.add(key,pp,f,role,tint,uv,n)
    def ellipsoid(self,key,center,radii,role,tint,rot=None,sx=36,sy=24):
        u,t=np.meshgrid(np.linspace(0,TAU,sx),np.linspace(-1.5707,1.5707,sy))
        d=np.stack([np.sin(u)*np.cos(t),np.sin(t),np.cos(u)*np.cos(t)],axis=-1)
        n=unit(d/np.asarray(radii));d=d*np.asarray(radii)
        if rot is not None:d=d@rot.T;n=n@rot.T
        self.surface(key,d+center,role,tint,n=n)
    def pipe(self,key,line,radius,role,tint,sides=9):
        p=np.array(line)
        h=unit(np.gradient(p,axis=0))
        v=np.eye(3)[np.argmin(np.abs(h[0]))]
        r=unit(np.cross(h,v))
        up=unit(np.cross(r,h))
        phi=np.linspace(0.,TAU,sides)
        n=r[:,None,:]*np.cos(phi)[None,:,None]+up[:,None,:]*np.sin(phi)[None,:,None]
        self.surface(key,p[:,None,:]+n*np.broadcast_to(radius,len(p))[:,None,None],role,tint,n=n)
    def save(self,path):
        offset=0;verts=[];faces=[];keys={};start=0
        for key,v,f in self.groups:
            verts.append(v);faces.append(f+offset)
            offset+=len(v)
            keys.setdefault(key,[]).append([start,len(f)])
            start+=len(f)
        vertices=np.concatenate(verts)
        triangles=np.concatenate(faces)
        np.savez_compressed(path,vertices=vertices,triangles=triangles,keys=json.dumps(keys,ensure_ascii=False))
        print(path,len(vertices),len(triangles),'triangles',flush=True)


def cranial(a,uv):
    # Carry the aligned MediaPipe topology into the head model. The smooth
    # skin vertices remain independent from the baked albedo coordinates.
    v,tri,uv0=refine(V,T,uv,2,.251)
    uv0=uv0*.5
    a.add('01  Face',v,tri,20,uv=uv0)
    from cervical import build
    build(a,V)
    # Lay the entire pinna over the mastoid. Each ear is one continuous
    # folded sheet: the helix turns around into a hidden rear attachment.
    for sign in (-1.,1.):auricle(a,sign)
def auricle(a,sign):
    # Landmarks follow the photographed ear from the top down the posterior
    # edge to the lobe. A shallow forward tilt keeps the root inside the face.
    outer=np.array([
      [8.54,3.26,-5.78],[8.928,3.041,-6.433],[9.054,2.19,-6.851],
      [9.023,.771,-6.817],[8.892,-.512,-6.456],[8.54,-1.553,-5.685],
      [8.277,-2.089,-4.775],[7.557,-2.194,-3.922],[6.759,-2.079,-2.753],
      [7.145,-1.172,-2.167],[7.246,.04,-2.229],[7.33,1.573,-2.581],
      [7.996,2.746,-4.059],[8.54,3.26,-5.78]])
    j,r=np.meshgrid(np.linspace(0.,13.,137),np.linspace(.00015,1.,47))
    ref=CubicSpline(np.arange(len(outer)),outer,bc_type='periodic')(j)
    x0,y0,z0=7.914,.106,-4.33
    X,Y,Z=np.moveaxis(ref,2,0)
    y=y0+(Y-y0)*r
    z=z0+(Z-z0)*r
    h=(1.-smooth(5.37,7.94,j))+smooth(10.58,12.817,j)
    anti=(1.-smooth(5.6,7.27,j))+smooth(11.6,12.71,j)
    def oval(yc,zc,ys,zs):
        return np.exp(-((y-yc)/ys)**2-((z-zc)/zs)**2)
    def ridge(ys,zs,rs):
        b=CubicSpline(np.arange(len(ys)),np.c_[ys,zs,rs])(np.linspace(0.,len(ys)-1,55))
        field=np.zeros_like(r)
        for vy,vz,ra in b:field=np.maximum(field,oval(vy,vz,max(ra,.01),max(ra,.01)))
        return field
    # Paired ridges split above the concha, with the front lip of the canal
    # rising into a small tragus. The lower 1/3 rounds off into the lobe.
    x=x0+(X-x0)*r**1.142
    x+=.227*smooth(.13,.78,r)*(1.-smooth(.72,.961,r))
    x+=.291*oval(-1.582,-4.292,.693,1.024)
    x-=.267*anti*np.exp(-((r-.665)/.093)**2)
    x+=.331*h*np.exp(-((r-.883)/.086)**2)
    x+=.245*ridge([-1.143,-.832,-.042,.818,1.518,1.856],
                   [-4.61,-5.167,-5.612,-5.797,-5.76,-5.342],[.313,.322,.346,.315,.246,.102])
    x+=.247*ridge([.764,1.074,1.239,1.519],[-5.602,-5.152,-4.677,-4.363],[.272,.282,.24,.135])
    x+=.329*ridge([1.522,1.063,.601,.391],[-3.237,-3.911,-4.338,-4.972],[.221,.281,.252,.114])
    x+=.719*oval(-.261,-3.471,.552,.373)+.19*oval(-1.022,-4.224,.314,.401)
    x-=.159*oval(-.181,-4.086,.357,.347)
    x-=.26*oval(-1.968,-3.634,.496,.617)
    # Lower slack and rounded outer edge. Do not sample the dark image
    # outside the real lobe or the headset. Both ears use homologous points.
    x+=.255*(1.-h)*smooth(.09,.673,r)*(1.-smooth(.754,1.,r))
    x-=.096*h*smooth(.949,1.,r)
    skin=np.stack([x,y,z],axis=-1)
    last=skin[-1]
    back=[]
    for f,off in [(1.004,.077),(.998,.171),(.971,.286),(.921,.388),(.766,.551),(.611,.926),(.54,1.376),(.46,2.27),(.07,2.61)]:
        layer=last.copy()
        layer[:,0]=x0+(last[:,0]-x0)*f-off
        layer[:,1]=y0+(last[:,1]-y0)*f
        layer[:,2]=z0+(last[:,2]-z0)*f
        back.append(layer)
    pts=np.concatenate([skin,np.array(back)])
    # Round and bury the bottom of the lobe as it meets the jaw. Both
    # auricles share the same profile, independent of the receiver.
    tail=smooth(-.857,-2.23,pts[:,:,1])
    pts[:,:,0]-=tail*(.179+.304*smooth(-5.73,-2.821,pts[:,:,2]))
    pts[:,:,1]+=tail*(.105+.252*smooth(-4.79,-2.976,pts[:,:,2]))
    pts[:,:,2]+=.337*tail*smooth(-3.7,-6.24,pts[:,:,2])
    # A manually checked ear can be declared in the profile. Otherwise
    # select the strongest observed lateral view for the current side.
    view=LOOK.get('ear')
    if view is None:view=max(LOOK['views'],key=lambda n:mat(pose(n))[2,0]*sign)
    direction=-1. if LOOK.get('ear') else sign
    camera=pose(view)
    m=project(camera,pts*[direction,1.,1.])
    tx,ty=m.transpose(2,0,1)
    # Sampling tapers before the photographed hair and background; the
    # return and the joint use a matching skin colour with no second ear.
    reference=sample(view,m)/255.
    xx,yy,zz=pts.transpose(2,0,1).copy()
    strength=smooth(.076,.174,reference[:,:,0]-reference[:,:,2])*.74
    strength+=.132*smooth(.087,.256,reference[:,:,0])
    strength*=smooth(-2.149,-3.772,zz)*smooth(-2.246,-1.357,yy)
    if LOOK.get('ear'):
        strength*=smooth(472.,514.,ty)*smooth(681.,636.,ty)
    else:
        h,w=photo(view).shape[:2]
        clearance=np.minimum(np.minimum(tx,w-tx),np.minimum(ty,h-ty))
        strength*=smooth(.19,.65,mat(camera)[2,0]*sign)*smooth(2.,16.,clearance)*.691
        strength*=smooth(.717,.37,reference.mean(2))
    strength*=smooth(7.626,8.201,xx)
    strength[len(skin):]=0.
    strength[len(skin)-4:len(skin)]*=np.array([.864,.691,.388,.164])[:,None]
    fold=np.maximum(0.,np.clip(xx-7.52,0.,1.869))
    tone=(.774+.256*fold)*(.93+.094*smooth(-.668,2.285,yy))
    tint=(np.array([.403,.258,.196]) if sign<0 else np.array([.323,.197,.149]))*tone[...,None]
    if sign>0:
        reference*=np.array([.821,.769,.773])
        pts[:,:,1]+=.354
        pts[:,:,2]=-.84+(pts[:,:,2]+.84)*.936
        pts[:,:,0]-=.113
    tint=tint*undertone()
    pigment=tint+(reference-tint)*strength[...,None]
    pts[:,:,0]*=sign
    margin=np.minimum(smooth(-2.244,-3.511,zz),smooth(7.266,8.055,xx))
    margin*=smooth(-2.5,-1.41,yy)+.087*(1.-smooth(-2.5,-1.41,yy))
    pigment=extension(pts)+(pigment-extension(pts))*margin[...,None]
    coords=np.stack([margin,clamp(fold/1.6)],axis=2)
    a.surface('04  Ears',pts,26 if sign<0 else 27,pigment.reshape(-1,3),uv=coords,wrap=True,flip=sign<0)
def device(a):
    def block(c,d,angle,role,tint):
        # Rounded shell with a narrow machined edge running around the rim.
        x,y,z=c;dx,dy,dz=d
        r=min(.19,.47*min(dy,dz))
        outline=[]
        for i,(sy,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for k in range(5):
                q=(i+k/4)*np.pi*.5
                outline.append([(dy/2-r)*sy+r*np.cos(q),(dz/2-r)*sz+r*np.sin(q)])
        tmp=np.array(outline+[outline[0]])
        p=np.stack([np.column_stack([np.full(len(tmp),xx),tmp*scale]) for xx,scale in
                      [(-dx*.5,.002),(-dx*.5,.951),(-dx*.39,1.),(dx*.37,1.),(.5*dx,.959),(.5*dx,.001)]])
        rot=Rotation.from_euler('x',angle).as_matrix()
        a.surface('05  Earpiece',p@rot.T+c,role,tint,wrap=True)
    a.ellipsoid('05  Earpiece',[8.806,.021,-4.645],[.611,1.217,.936],22,(.051,.052,.049))
    block((9.108,.37,-4.131),(.782,4.065,1.588),-.318,22,(.039,.045,.051))
    block((9.497,.375,-4.091),(.202,3.74,1.295),-.318,22,(.466,.498,.483))
    # The boom angles down toward +Z and joins the casing below the ear.
    block((9.042,-1.633,-2.161),(.64,5.376,.868),-1.184,22,(.038,.041,.044))
    block((9.104,-1.616,-2.193),(.436,4.9,1.113),-1.184,22,(.053,.056,.063))
    block((9.373,-1.634,-2.197),(.052,4.004,.349),-1.184,22,(.118,.106,.103))
    block((9.057,-2.53,.057),(.64,.77,.922),-1.184,22,(.049,.052,.056))
    for i in range(4):
        a.ellipsoid('05  Earpiece',[9.387,-2.621+.052*i,.256-.132*i],[.045,.041,.041],22,(.009,.012,.015),sx=10,sy=8)
    a.ellipsoid('05  Earpiece',[9.379,-1.043,-4.324],[.037,.079,.077],22,(.393,.075,.045),sx=10,sy=8)
    for key,m,_ in a.groups:
        if key=='05  Earpiece':
            m[:,0]-=.283+.279*np.maximum(0.,m[:,2]+3.53)
            m[:,1]+=.522+.065*m[:,2]
            m[:,2]-=.344
            # The receiver sits clear of the posterior helix.
            m[:,2]+=.304*smooth(-3.3,-4.6,m[:,2])
            m[:,0]+=.064
            m[:,1]+=.261+.065*smooth(-2.,-5.,m[:,2])
            m[:,2]+=.559
            if LOOK['cut']=='short-part':
                m[:,0]+=.194*smooth(.064,-3.5,m[:,2])-.019
                m[:,1]+=.133
                m[:,2]+=.734*smooth(.0,-3.8,m[:,2])
            if 'receiver' in LOOK:
                fit=LOOK['receiver']
                origin=np.array([9.15,.91,-3.55])
                R=Rotation.from_euler('x',fit['tilt']+.318).as_matrix()
                arm=np.maximum(0.,m[:,2]+2.973)
                m[:,2]-=arm*(1.-fit['length'])
                m[:,1]+=arm*.289*(1.-fit['length'])
                m[:,:3]=(m[:,:3]-origin)@R.T+origin+(0.,fit['low'],fit['forward'])
                m[:,3:6]=m[:,3:6]@R.T
def brim(theta):
    # theta is azimuth around +Y from the brow. The hairline is asymmetric.
    deg=(np.degrees(theta)+180)%360-180
    if LOOK['cut']=='coils':
        a=np.abs(deg)
        line=PchipInterpolator([0.,11.,20.,26.,32.,38.,44.,52.,60.,66.,73.,81.,91.,98.,106.,119.,138.,162.,180.],
             [8.713,8.854,8.781,8.16,7.3,6.11,5.41,4.78,3.24,2.193,1.789,3.195,3.783,2.473,.648,-2.377,-4.01,-4.58,-4.92])(a)
        line+=1.89*smooth(88.,46.,a)*smooth(5.,42.,a)+.131*smooth(131.,64.,a)
        line+=1.113*np.exp(-((a-63.)/17.4)**2)
        line-=.051*smooth(27.,8.,a)
        return line+.116*np.sin(theta*37.9)+.198*np.sin(theta*5.73)
    if LOOK['cut']=='crop':
        a=np.abs(deg)
        line=PchipInterpolator([0,8,16,23,29,36,43,50,56,61,66,71,77,86,92,101,107,119,138,160,180],
             [8.76,8.95,8.76,8.5,8.64,8.29,7.57,6.45,5.01,3.06,1.89,1.49,2.25,3.48,3.06,1.25,-.87,-3.61,-4.75,-5.14,-5.23])(a)
        return line+.087*np.sin(theta*19.)+.043*np.sin(theta*63.)+.162*np.sin(theta*5.32)
    dx=np.array([-180,-154,-126,-109,-97,-87,-80,-74,-68,-63,-56,-46,-36,-27,-21,-16,-10,-5,0,7,11,18,22,28,31,35,38,46,52,58,65,71,76,81,87,99,112,130,142,165,180])
    h=np.array([-5.41,-5.41,-4.2,-1.97,.3,2.35,2.94,2.86,1.75,.85,3.86,5.54,6.63,6.87,7.81,8.974,9.806,9.431,8.54,7.825,8.35,7.01,7.363,7.17,6.323,6.89,6.57,5.211,4.2,3.67,1.33,1.91,2.73,2.852,2.43,-.901,-2.7,-4.4,-5.47,-5.4,-5.41])
    level=PchipInterpolator(dx,h)(deg)+np.sin(theta*21.)*.132+np.sin(theta*43.)*.171
    # Clippers follow a curve round the ear; the nape continues below it.
    az=np.abs(deg)
    opening=3.43-((az-91.8)/6.22)**2
    # A clear swept split, broken into small unequal locks at the temple.
    part=np.exp(-((deg+6.49)/6.056)**2)
    right=np.exp(-((deg-28.97)/9.79)**2)
    level+=1.243*smooth(54.,19.8,az)+.619*part+.667*right
    return np.maximum(level,opening)+.039*np.sin(theta*49.)
def scalp(az,t,offset=0.):
    y0=5.046
    mid=-5.393
    if LOOK['cut']=='short-part':
        from parted import scalp as tapered
        return tapered(az,t,offset)
    low=brim(az)
    if LOOK['cut']=='coils':
        y0=4.49
        a=np.arcsin(np.clip((low-y0)/11.32,-.998,.998))
        b=a+(1.57062-a)*t
        mm=smooth(.0,.194,t)
        coarseness=.089*np.cos(23.1*az+17.8*t)+.117*np.cos(17.*az-6.8*t)
        ripple=(.55*mm+coarseness)*np.cos(b)
        x=(8.875+ripple+offset+.41*mm)*np.cos(b)*np.sin(az)
        z=mid+(11.401+ripple+offset+.38*mm)*np.cos(b)*np.cos(az)
        y=y0+(11.43+ripple+offset)*np.sin(b)
        return np.stack([x,y,z],axis=-1)
    if LOOK['cut']=='crop':
        y0=4.34
        a=np.arcsin(np.clip((low-y0)/10.78,-.998,.998))
        b=a+(1.57062-a)*t
        top=smooth(.036,.86,t)
        ripple=.031*np.sin(az*9.+4.*b)+.023*np.cos(29.*az+5.*b)+.021*np.cos(14.*az-4.*b)
        x=(8.876+ripple+offset+.414*top)*np.cos(b)*np.sin(az)
        z=mid+(10.976+ripple+offset+.239*top)*np.cos(b)*np.cos(az)
        y=y0+(10.78+offset+ripple)*np.sin(b)
        y+=.333*smooth(4.537,10.613,y)*smooth(-6.6,.41,z)
        z+=.256*smooth(7.62,9.347,y)*smooth(1.4,4.74,z)
        return np.stack([x,y,z],axis=-1)
    a=np.arcsin(np.clip((low-y0)/11.892,-.99,.99))
    b=a+(1.57069-a)*t
    y=y0+11.892*np.sin(b)
    taper=.88+.12*smooth(-4.,4.,y)
    w=9.722*taper
    d=12.104-.726*smooth(5.,15.,y)
    # A shallow part begins on the left of the crown and runs towards the forehead.
    ripple=.059*np.cos(12.*az+3.*b)+.063*np.sin(16.*az-2.*b)+.041*np.cos(24.*az-6.*b)
    side=-.326*smooth(.4,1.,t)
    x=(w+ripple+offset)*np.cos(b)*np.sin(az)+side
    z=mid+(d+ripple+offset)*np.cos(b)*np.cos(az)
    y+=(offset+ripple)*np.sin(b)
    # Shallow uneven crown and parted fringe, with long locks curling across
    # the near temple. The two lobes are not mirrored.
    y+=.62*np.exp(-((x+4.3)/3.24)**2)*smooth(7.,16.,y)
    y+=.32*np.exp(-((x-3.1)/3.65)**2)*smooth(8.,16.,y)
    z+=.19*np.exp(-((y-10.3)/2.61)**2)*smooth(-1.6,4.1,z)
    swept=x+1.65-.216*smooth(.0,-7.,z)
    y-=.751*np.exp(-(swept/.497)**2)*smooth(8.,15.,y)*smooth(-7.,.1,z)
    y-=.529*smooth(10.978,16.326,y)
    x*=1.+.074*smooth(5.318,12.113,y)
    return np.stack([x,y,z],axis=-1)


HAIR={
29995:[(251,430),(259,368),(274,277),(324,190),(395,107),(470,89),(539,95),(618,58),(694,72),(785,121),(855,205),(889,342),(886,445),(851,536),(833,394),(801,371),(789,412),(760,363),(741,392),(723,345),(683,374),(659,297),(625,252),(572,338),(562,329),(505,382),(451,395),(416,438),(348,531),(329,482),(276,414)],
30033:[(166,456),(185,318),(256,220),(364,143),(404,115),(474,99),(551,54),(675,53),(768,142),(842,252),(845,397),(814,360),(786,395),(741,355),(694,284),(634,384),(600,383),(546,457),(499,463),(420,539),(389,574),(362,514),(307,485),(264,515),(256,668),(201,615)],
30195:[(231,245),(312,172),(385,124),(458,101),(545,111),(644,160),(699,257),(722,364),(709,453),(688,563),(608,604),(583,555),(621,511),(621,445),(592,412),(536,417),(503,469),(461,419),(411,384),(373,323),(337,319),(278,261),(269,305)],
30079:[(262,352),(267,278),(311,186),(367,154),(416,140),(484,100),(570,117),(640,166),(711,307),(712,370),(663,376),(651,419),(610,332),(583,304),(547,310),(522,297),(478,323),(431,300),(362,241),(346,282),(321,312),(284,392)]}
def hairmap(w=1536,h=988):
    masks={}
    if ACTOR!='crew01':
        from identity import hair_masks
        masks=hair_masks()
    for n,poly in (HAIR.items() if ACTOR=='crew01' else []):
        m=np.zeros(photo(n).shape[:2],np.uint8)
        cv2.fillPoly(m,[np.array(poly,np.int32)],1)
        masks[n]=cv2.distanceTransform(m,cv2.DIST_L2,3)
    rgb=np.empty((h,w,3),np.uint8)
    rng=np.random.default_rng(413)
    table=rng.normal(0,1,8192)
    for j in range(0,h,112):
        sl=slice(j,j+112)
        uv,t=np.meshgrid((np.arange(w)+.5)/w,(np.arange(j,min(h,j+112))+.5)/h)
        az=TAU*(uv-.5)
        p=scalp(az,t)
        n0=unit((p-[0,5.2,-6.])/[95.,127.,129.])
        x,y,z=p.transpose(2,0,1)
        # Curved directional grain fills unseen locks. It is a scalp-space
        # quantity and therefore has the same phase in all rendered views.
        a=uv+.023*np.sin(az*3.+t*3.)+.029*t-.011*np.sin(az*5.+t*1.6)
        def grain(k):
            q=a*k
            idx=np.mod(np.floor(q).astype(int),8191)
            return table[idx]+(table[idx+1]-table[idx])*np.mod(q,1.)
        pat=grain(485)*2.51+grain(1623)*3.98+grain(66)*1.28+rng.normal(.0,1.3,x.shape)
        val=17.+11.*smooth(1.,16.,y)+pat
        val+=20.*smooth(7.,16.7,y)*(.54-.38*n0[:,:,0])
        val+=6.*np.abs(n0[:,:,0])*smooth(-6.,2.,y)
        base=val[...,None]*np.array([1.,.971,.952])
        total=np.full(x.shape,.114)
        pix=base*total[...,None]
        for n,mask in masks.items():
            params=pose(n)
            look=unit(mat(params)[2]/params[6]-p)
            angle=np.maximum(0.,np.sum(look*n0,axis=-1))
            coords=project(params,p)
            weight=cv2.remap(mask,coords.astype('f'),None,cv2.INTER_LINEAR)
            weight=smooth(.0,19.,weight)*angle**4
            if n==29995:weight*=1.95
            if n==30195:weight*=1.3
            c=sample(n,coords)
            c=np.minimum(c,np.array([114.,107.,99.]))
            pix+=weight[...,None]*c
            total+=weight
        shade=pix/total[...,None]+pat[...,None]*.418
        # Red-brown highlights can leak from the forehead into the hair,
        # especially where two views meet. Reject only this mask boundary.
        r=smooth(4.,16.,shade[...,0]-shade[...,2])*smooth(.71,.02,t)
        shade+=r[...,None]*(base*.77-shade)*.96
        rgb[sl]=np.clip(shade+1.,5.,165.).astype('u1')
    return rgb
def hair(a):
    u,t=np.meshgrid(np.linspace(0,1,197),np.linspace(0.,1.,73))
    theta=(u-.5)*TAU
    p=scalp(theta,t)
    tex=np.stack([(248+u*1531)/2048.,(1041+t*982)/2048.],axis=2)
    # Turn the outer rim towards the skull so the part is solid from below.
    edge=p[0]
    lo=edge.copy()
    lo[:,[0,2]]=lo[:,[0,2]]*.839+np.array([0.,-5.6])*.161
    lo[:,1]-=.049
    bottom=lo.copy()
    bottom[:,1]+=1.45
    a.surface('06  Cut hair',np.concatenate([bottom[None],lo[None],p]),23,
              uv=np.concatenate([tex[:1],tex[:1],tex]),wrap=True)
    rng=a.rng
    if LOOK['cut']=='coils':
        from grooms import knots
        knots(a)
        return
    if LOOK['cut']=='crop':
        from grooms import hairline
        hairline(a)
    # Tapered, swept fibres. Fine transitional strands soften the hairline at
    # the temple and crown, with thicker overlapping locks at the fringe.
    for ix,count in enumerate((4410,2660,1588)):
        m=10
        start=rng.uniform(-np.pi,np.pi,(count,1))
        t=rng.uniform(-.005,.65,(count,1)) if ix==0 else rng.uniform(-.085,.026,(count,1))
        u=np.linspace(.0,1.,m)[None,:]
        pitch=rng.uniform(.18,.49,(count,1))
        if ix==2:
            start=rng.uniform(-1.19,1.19,(count,1))
            pitch=rng.uniform(.13,.286,(count,1))
        short=LOOK['cut']=='crop'
        if short:
            pitch*=.285
            if ix:t=t*.263+.003
        tt=np.clip(t+u*pitch,-.074,.956)
        slope=np.clip(start+.149,-1.,1.)*rng.uniform(.189,.576,(count,1))
        slope*=1-smooth(2.3,3.14,abs(start))
        theta=start-slope*(u**1.67)+rng.normal(0,.033,(count,1))*np.sin(u*3.14)
        if short:
            theta=start+(theta-start)*.42+.0175*u+.019*np.sin(7.7*u+start*43.36)
        aa=rng.uniform(.016,.202,(count,1))*(np.sin(np.pi*u)**.73)
        if ix:aa+=rng.uniform(-.012,.198,(count,1))
        else:aa+=rng.uniform(-.041,.146,(count,1))
        rr=rng.uniform(.014,.035 if ix<2 else .071,(count,1))*(.06+np.sin(u*2.233))
        if short:
            aa*=.569
            rr*=.661
        h=scalp(theta,tt,aa)
        if ix and not short:
            # Softer, irregular hairline at the temples, no square end cap.
            base=smooth(.152,-.081,tt)
            clear=np.exp(-((np.abs(theta)-1.627)/.176)**2)
            grouping=.738+.237*np.sin(19.*theta+.73)+.126*np.cos(41.*theta)
            h[:,:,1]-=base*base*rng.uniform(.35,1.44,(count,1))*grouping*(1.-.78*clear)
            h[:,:,0]+=base*.306*np.sin(theta*4.76+.917)*smooth(1.12,.061,np.abs(theta))
            h[:,:,1]+=.846*base*clear
            h[:,:,0]*=1.-.037*base
            h[:,:,2]-=.487*base
        base_normal=unit(h-[0,5.13,-5.6])
        side=unit(np.cross(base_normal,np.gradient(h,axis=1)))
        g=np.stack([h-rr[...,None]*side,h+rr[...,None]*side],axis=2)
        n=np.stack([base_normal-side*.45,base_normal+side*.45],axis=2)
        coord=np.stack([(248+np.mod(theta/TAU+.5,1)*1531)/2048.,(1041+clamp(tt)*982)/2048.],axis=2)
        rgb=rng.uniform(.49,1.25,(count,1,1,1))*np.ones_like(g)
        idx=grid(2,m)[None,:,:]+np.arange(count)[:,None,None]*(m*2)
        a.add('07  Hair locks',g,idx,24,rgb.reshape(-1,3),np.repeat(coord,2,axis=1),unit(n))
def bake():
    work=ASSETS/'portrait.png'
    uv=uv_source()
    if '--quick' not in sys.argv or not work.exists():
        sheet=np.zeros((2048,2048,3),np.uint8)
        sheet[:1024,:1024],uv=skin()
        # Ears are vertex-coloured in the sculpt, with a controlled margin.
        sheet[1038:2026,246:1782]=hairmap()
        cv2.imwrite(str(work),sheet[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,5])
    a=Actor()
    cranial(a,uv)
    if LOOK.get('gear_side',1):
        device(a)
        if LOOK.get('gear_side')==-1:
            for name,vertices,faces in a.groups:
                if name=='05  Earpiece':
                    vertices[:,[0,3]]*=-1.
                    faces[:,[1,2]]=faces[:,[2,1]]
    if LOOK['cut']=='crop':
        from shear import style
        style(a)
    elif LOOK['cut']=='short-part':
        from parted import style
        style(a)
    else:hair(a)
    a.save(ASSETS/'head.npz')
    print('source',TRAIN,'held out',TEST)
if __name__=='__main__':bake()

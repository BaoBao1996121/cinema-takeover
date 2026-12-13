"""Aerial traffic and effects. Position, intake glow, wakes and free-floating
debris are functions of the same absolute film time, including during a rewind.
Axes in the mesh: X forward, Y port, Z up. Distances in metres.
"""
import math
from math import cos, sin, pi, tau
import numpy as np
from kit import Kit, circles, coal, grey, gun, ivory, silver, unit
import world as W
V=W.V
import gpu as gl
from airfall import Fall, crisis
import craft_skin
shader=craft_skin.shader

def body(b,rings,paint,cy=0,n=20,m=5,smooth=True):
    """Rings in x, width, height, z. Account for slope along the shell."""
    if n>10 and m in (60,62):
        rings=craft_skin.curved(rings)
        if type(paint) is not tuple:paint=[col for col in paint for _ in range(2)]
    theta=np.arange(n+1)*tau/n
    c=np.cos(theta);s=np.sin(theta)
    p=np.array([np.column_stack((x+c*0,cy+w*c,z+h*s)) for x,w,h,z in rings])
    tangent=np.gradient(p,axis=0)
    normal=np.cross(np.stack([np.array([c*0,-w*s,h*c]).T for x,w,h,z in rings]),tangent)
    normal/=np.maximum(1.e-8,np.linalg.norm(normal,axis=-1,keepdims=True))
    for i in range(len(rings)-1):
        for j in range(n):
            k=np.array([i,i,i+1,i+1]);l=np.array([j,j+1,j+1,j])
            b.quad(p[k,l],paint if type(paint) is tuple else paint[i],m,normal[k,l] if smooth else None)

def airframe(detail=True):
    """Original swept lifting body with trim panels, glazing and radial turbine fillets."""
    b=Kit();E=b.beam
    alloy=(.44,.481,.498); belly=(.24,.29,.32); ink=(.042,.058,.068)
    halo=(1.91,1.52,.87)
    body(b,[(-6.91,.003,.005,-.02),(-6.84,.22,.17,-.02),(-5.9,.72,.54,.05),(-4.2,1.21,.81,.065),(-.9,1.61,.962,.109),(1.4,1.208,.86,.16),(3.52,.87,.68,.21),(4.9,.693,.512,.22),(5.63,.522,.422,.19),(7.27,.244,.209,.176),(8.2,.017,.011,.16)],
         [coal,gun,grey,belly,alloy,alloy,alloy,grey,(.39,.422,.431),grey],n=28 if detail else 10,m=60)
    # Long cockpit fairing, framing and dark blue-grey photochromic glass.
    body(b,[(-1.77,.19,.09,.942),(.07,.552,.364,.996),(1.17,.686,.57,.999),(2.81,.634,.558,.863),(3.89,.465,.316,.788),(4.62,.105,.048,.707)],
         [belly,alloy,grey,gun,alloy],n=16 if detail else 6,m=60)
    body(b,[(.52,.505,.181,1.22),(1.09,.632,.443,1.18),(2.09,.663,.602,1.091),(3.18,.59,.511,.977),(4.03,.447,.337,.82),(4.5,.035,.08,.75)],
         (.01,.029,.039),n=32 if detail else 10,m=62)
    if detail:
        for x,y,z,h in [(1.16,.652,1.17,.477),(3.18,.60,.971,.532)]:
            pts=[(x-.06*sin(a),y*cos(a),z+h*sin(a)) for a in np.linspace(0,pi,16)]
            for p,q in zip(pts,pts[1:]):E(p,q,.037,gun)
        E((-.124,0,1.357),(-1.77,0,1.041),.082,grey,64)
        E((-.124,0,1.362),(.56,0,1.417),.063,silver,64)
    # Faceted airfoil panels, leading edge strips and aft control surfaces.
    wing=[(1.1,3.3,-5.93,.13,.34),(2.1,1.85,-5.96,.142,.26),(4.3,-1.62,-5.19,.064,.14),(6.76,-4.43,-5.18,-.07,.073)]
    for side in (-1,1):
        def panel(rows):
            offsets=[0.,.048,.33,.704,.76,.962,1.]
            thickness=[.06,.42,1.,.756,.668,.225,.068]
            for (y0,l0,r0,z0,h0),(y1,l1,r1,z1,h1) in zip(rows,rows[1:]):
                def edge(u,k):
                    return (l0+(r0-l0)*u,y0*side,z0+h0*k),(l1+(r1-l1)*u,y1*side,z1+h1*k)
                for i in range(len(offsets)-1):
                    for sg in (-1.,1.):
                        a,c=edge(offsets[i],thickness[i]*sg)
                        e,f=edge(offsets[i+1],thickness[i+1]*sg)
                        b.quad([a,c,f,e],(silver,alloy,alloy,gun,grey,gun)[i] if sg>0. else belly,61)
                    if detail and i in [1,3,4]:E(*edge(offsets[i],thickness[i]*1.03),.017,gun)
                if detail:
                    E(*edge(.0,0),.039,silver)
                    E(*edge(1.,0),.033,gun)
                    E((l1,y1*side,z1),(r1,y1*side,z1),.042,grey)
        panel(wing)
        panel([(.82,-4.7,-7.,.056,.13),(3.86,-6.53,-7.86,-.264,.047)])
        pts=[(-3.19,side*.984,.386),(-5.9,side*2.05,2.637),(-6.89,side*2.059,2.593),(-6.87,side*1.187,.267)]
        b.quad(pts,grey,63)
        if detail:
            for j in range(4):E(pts[j],pts[j-1],.083,alloy if j!=3 else gun)
            for j in range(2):
                E((-5.77+j*.218,side*(1.628-.053*j),1.764-.15*j),(-6.89,side*(1.722-.065*j),1.714-.15*j),.096,ivory if j else (.521,.18,.056))
            E((-5.18,side*1.22,.619),(-6.58,side*2.,2.56),.052,gun)

            for i in range(5):
                E((-1.2+i*.11,side*1.18,.89),(-1.28+i*.11,side*1.52,.53),.043,gun)
            for x in (-4.61,-4.18,-3.75):E((x,side*2.45,.32),(x-.22,side*3.86,.214),.029,grey)
            E((-.51,side*1.3,.614),(-3.91,side*4.31,.164),.038,silver)
            E((-4.87,side*6.76,-.074),(-4.39,side*6.76,-.074),.09,((2.2,.064,.019) if side<0 else (.08,1.66,.83)),3)
        # Engine casing, dark vanes and glowing recessed annular exhaust mouths.
        y=1.122*side
        body(b,[(-7.126,.442,.438,-.068),(-6.91,.52,.51,-.068),(-6.05,.65,.643,-.062),(-5.32,.653,.633,-.049),(-4.98,.709,.679,-.05),(-2.9,.824,.79,-.054),(.69,.658,.599,-.053),(1.17,.57,.552,-.034),(1.19,.052,.052,-.024)],
             [gun,grey,gun,ink,grey,alloy,grey,ink],y,n=24 if detail else 8,m=65)
        body(b,[(-7.15,.423,.423,-.068),(-7.154,.312,.31,-.068),(-7.12,.13,.13,-.068),(-7.14,.002,.002,-.068)],[(3.15,1.34,.49),halo,(4.6,2.5,1.)],y,n=18 if detail else 6,m=3)
        if detail:
            for i,a in enumerate(circles(20)):
                point=lambda x,r:(x,y+cos(a)*r,-.068+sin(a)*r)
                E(point(-7.18,.44),point(-6.13,.65),.037,ink if i%2 else gun)
                E(point(-7.18,.44),point(-7.219,.379),.041,grey)
            E((-6.,y+.68*side,-.06),(-3.37,y+.81*side,-.062),.042,coal)
            E((-4.23,y+.742*side,-.071),(-2.83,y+.826*side,-.077),.074,silver)
            craft_skin.extra(b,side,y)
    return craft_skin.finish(b.arrays())

def skimmer():
    b=Kit()
    for s in (-1,1):
        b.quad([(3.7,0,.52),(-2.,4.7*s,.0),(-3.,4.7*s,.0),(-2.,0.,.3)],grey)
        b.quad([(3.7,0,.52),(-2.,4.7*s,.0),(-3.,4.7*s,.0),(-1.,0.,-.59)],gun)
        b.quad([(-3.,4.7*s,.0),(-1.,0.,-.59),(-2.,0.,.3),(-2.,1.7*s,.17)],gun)
        b.quad([(-2.,.58*s,.3),(-2.6,1.5*s,1.6),(-2.22,1.4*s,1.68),(-.52,.57*s,.4)],grey)
    body(b,[(-2.39,.43,.4,.15),(.08,1.,.82,0.),(3.75,.114,.1,.51)],gun,n=6)
    b.box(0,-2.45,.15,.15,.65,.53,(2.37,1.07,.41),3)
    return b.arrays()

# Motion in metres, authored in the elevator frame. The exterior cutaway can
# be revisited directly at any time without simulating earlier trajectory steps.
def camera(t):
    if t<=1284.:return W.camera_view(t,1)
    idx=14 if 1996.0<t<2021.0 else 0
    tp=min(t,2010.04) if idx==14 else t
    centre,yaw=W.air(tp,idx)
    forward=V(cos(yaw),sin(yaw),0.)
    side=V(-sin(yaw),cos(yaw),0.)
    phase=t-1532.
    if idx==14:
        ahead=W.smooth((t-2008.3)/1.92)
        distance=W.smooth((t-2009.95)/2.3)
        drift=W.smooth((t-2010.55)/10.45)
        eye=centre+side*(29.+22.*ahead+38.*distance-93.*drift)-forward*(7.+26*ahead+17.*distance+75.*drift)+V(0,0,5.+9.*ahead+27.*drift)
        return W.look(eye,centre+forward*4+V(0,0,-41.*drift),594.)
    # A drifting chase rig periodically swings out to reveal the transfer ring
    # in front of the fleet, then arcs back past the engines.
    arc=.51+.78*cos(phase*.324)
    crest=W.smooth((arc-.27)/1.02)
    sweep=.5+.5*cos(.496*phase)
    radius=24.+2.4*sin(phase*.322)-8.*crest*sweep
    height=5.2+1.6*cos(phase*.585)+crest*(26.*sweep-10.8)
    eye=centre-radius*(forward*cos(arc)+side*sin(arc))+V(0,0,height)
    target=centre+forward*3.8+V(0,0,.54+.6*cos(phase*.42))
    e,d,r,q,f=W.look(eye,target,581.+48.*cos(phase*.31))
    bank=.145+.112*sin(phase*.5)
    return e,d,r*cos(bank)+q*sin(bank),q*cos(bank)-r*sin(bank),f

_VS="""layout(location=0) in vec3 origin;
layout(location=1) in vec3 target;
layout(location=2) in vec3 tint;
layout(location=3) in float width;
layout(location=4) in vec2 response;
uniform vec3 eye, camx, camy;
uniform mat4 viewP;
out vec3 worldpos,light;
out vec2 param;
flat out vec2 curve;
void main() {
    float u=float((gl_VertexID==1)||(gl_VertexID==2)||(gl_VertexID==4));
    float v=float((gl_VertexID==2)||(gl_VertexID==4)||(gl_VertexID==5))*2.-1.;
    vec3 p=mix(origin,target,u);
    if(response.y>0.5){
        p=origin+width*(camx*(u*2.-1.)+camy*v);
    }else{
        vec3 normal=normalize(cross(target-origin,eye-p));
        p+=width*v*normal+(u-.5)*normalize(target-origin)*width*.38;
    }
    gl_Position=viewP*vec4(p,1.);
    worldpos=p;light=tint;curve=response;param=vec2(u*2.-1.,v);
}"""
_FS="""in vec3 worldpos,light;
in vec2 param;
flat in vec2 curve;
out vec4 result;
uniform sampler2D surfaceTex;
uniform sampler3D vol;
uniform vec3 eye;
uniform float clockTime;
void main(){
    float front=texelFetch(surfaceTex,ivec2(gl_FragCoord.xy),0).a;
    float z=length(worldpos-eye);
    if(front>0.&&front<z-.16)discard;
    float falloff=smoothstep(.19,2.1,z)*(1.-smoothstep(1450.,3190.,z));
    float alpha=curve.x*falloff;
    vec3 col=light;
    float kind=curve.y;
    if(kind>.5&&kind<1.5){
        float r=dot(param,param);
        alpha*=.18*exp(-r*5.)+.74*exp(-r*43.);
    }else if(kind>2.5){
        // A fragment trail comprises overlapping turbulent eddies. Sample in
        // world coordinates so each wisp stays fixed through a camera cut.
        vec3 p=(worldpos+vec3(-.9,.56,-2.31)*(clockTime-2009.))*.67;
        float f=textureLod(vol,p/128.,0.).r*.52+textureLod(vol,p/41.,0.).r*.28+
                textureLod(vol,p/14.,0.).r*.14+textureLod(vol,p/4.4,0.).r*.06;
        float r=length(param);
        float body=1.-r+1.4*(f-.52);
        alpha*=smoothstep(.01,.91,body)*(1.-smoothstep(.66,1.,r));
        float hot=smoothstep(.16,.9,body)*(curve.y-3.);
        col=light*(.41+1.57*f)+vec3(5.1,1.8,.47)*hot*hot;
    }else if(kind<-.5){
        alpha*=(.29*exp(-param.y*param.y*4.)+.71*exp(-param.y*param.y*46.))*(1.-param.x*param.x);
    }else{
        float r=kind>1.5?length(param):abs(param.y);
        vec3 p=(worldpos+clockTime*vec3(-.35,.27,-.66))*.63;
        float f=textureLod(vol,p/128.,0.).r*.44+textureLod(vol,p*.003,0.).r*.36+
                textureLod(vol,p*.014,0.).r*.2;
        float d=max(0.,.87-.85*r+(.49-f)*.57);
        if(kind>1.5)d*=(1.-smoothstep(.76,1.,r));
        alpha*=d*d*1.06;
        col*=.77+.42*f;
    }
    if(alpha<.0003)discard;
    result=vec4(col,clamp(alpha,0.,1.));
}"""

def _orientation(bank,pitch):
    c,s=cos(bank),sin(bank)
    m=np.array([[1,0,0],[0,c,-s],[0,s,c]],np.float32)
    c,s=cos(pitch),sin(pitch)
    return np.array([[c,0,-s],[0,1,0],[s,0,c]],np.float32)@m

def _rotate(v,bank,pitch):
    # Bake the static low-detail variants. Moving bodies upload only the basis.
    m=_orientation(bank,pitch).T.copy()
    out=v.copy()
    out[:,:3]=v[:,:3]@m
    out[:,3:6]=v[:,3:6]@m
    return out

def upload(mesh,a):
    mesh.radius=None
    gl.BindBuffer(34962,mesh.buf)
    gl.BufferData(34962,a.nbytes,gl.pointer(a),35040)
    mesh.n=len(a)

def velocity_basis(t,i):
    p,a=W.air(t,i)
    v,_=W.air(t+.036,i)
    u,_=W.air(t-.036,i)
    d=unit(v-u)
    g=V(-sin(a),cos(a),0.)
    turn=np.dot((v+u-p*2),g)/.001296
    bank=-.56*math.atan(turn/16.)+.056*sin(i*.7+t*.95)
    if i==14:
        bank+=1.95*W.smooth((t-2008.51)/.82)*(1.-W.smooth((t-2009.51)/.64))
    pitch=math.asin(max(-1.,min(1.,d[2])))
    b=g*cos(bank)+np.cross(d,g)*sin(bank)
    return p,a,d,b,bank,pitch

def _wake(t):
    """The centreline powers both wingmen and their historically advected wakes."""
    times=np.atleast_1d(t).astype(float)[None,:]
    i=np.arange(21,dtype=float)[:,None];j=i%7
    clock=times-np.where(i<7,1677.68,np.where(i<14,1532.,2010.))
    omega=tau/(16.5+i%4*2.2)
    turn=(clock-1.4*np.floor(j/3))*omega
    sign=np.where((i<7)|(i>13),1.,-1.)
    pace=84.+j*7.
    x=sign*pace*np.sin(turn)/omega+72.-j*23.
    y=-146.+j*20.+23*np.sin(turn+i*.57)+pace*.72*(1.-np.cos(turn))/omega
    z=29.+(j%3-1)*24.+np.sin(turn)/omega*(3.1+j*2.6)+6*np.sin(2.*turn+i)
    y+=np.where((i>=7)&(i<14),175.,np.where(i>13,-80.,0.))
    z+=np.where((i>=7)&(i<14),-36.,np.where(i>13,56.,0.))
    return np.stack((x,y,z),axis=-1)

def _pursue(t):
    p,a,d,b,bank,pitch=velocity_basis(t,0)
    return p,a,d,b,bank,pitch,np.cross(d,b)

class Squadron:
    def __init__(self):
        self.hi=airframe()
        self.fall=Fall(self.hi)
        from rig import Rigid
        self.hero=Rigid(self.hi)
        self.hero2=Rigid(self.hi)
        lite=airframe(False)
        self.local=[gl.Mesh(_rotate(lite,a,.088*sin(a))) for a in np.linspace(-.62,.62,9)]
        self.skims=[gl.Mesh(_rotate(skimmer(),a,.045*sin(a))) for a in (-.56,-.29,.1,.39)]
        self.sparks=gl.Mesh(np.zeros((1,12),np.float32))
        self.fx=gl.Shader(_VS,_FS)
        if not hasattr(gl,'VertexAttribDivisor'):gl.gl('VertexAttribDivisor',None,gl.U,gl.U)
        if not hasattr(gl,'DrawArraysInstanced'):gl.gl('DrawArraysInstanced',None,gl.U,gl.I,gl.I,gl.I)
        gl.BindVertexArray(self.sparks.va)
        for j in range(5):gl.VertexAttribDivisor(j,1)
        gl.BindVertexArray(gl.empty)
        rng=np.random.default_rng(227)
        self.traces=np.zeros((42000,12),np.float32)
        self.n=0
        self.boards=np.arange(18)[None,:]
        self.late=rng.uniform(-1.,1.,(370,6))
    def plume(self,origin,target,color,width,alpha,kind):
        p=np.asarray(origin);s=p.shape[:-1]
        n=int(p.size//3)
        if self.n+n>len(self.traces):return
        q=self.traces[self.n:self.n+n].reshape((*s,12))
        q[...,:3]=origin;q[...,3:6]=target;q[...,6:9]=color
        q[...,9]=width;q[...,10]=alpha;q[...,11]=kind
        self.n+=n
    def group(self,draw,t):
        # Two trailing wings and a loose wake visible in the chase camera.
        p,a,d,b,bank,pitch,u=_pursue(t)
        # Maintain separation from the rising carriages, including the attached lights and wakes.
        p=p+V(0,0,51.*W.smooth((t-1675.7)/1.18)*(1.-W.smooth((t-1678.6)/1.35)))
        phase=t-1532.
        travel=1.0 if t>1450. else .57
        for i in range(12):
            s=(-1 if i%2 else 1);j=i//2
            h=p+d*(51+j*28+5*cos(phase*.65+i))+b*(s*(22.+j*14+4*sin(phase*.75+i)))+u*(6.+j*3.4+7*sin(phase*.53+i))
            draw(self.local[int(np.clip(round(4.+bank*6),0,8))],h,a+.036*sin(t*.6+i))
            for k in (-1,1):
                nozzle=h-d*7.1+b*(k*1.12)
                self.plume(nozzle,nozzle,(4.,1.57,.44),1.22,.69,1.)
            if j<3 and travel>.7:
                self.plume(h-d*9,h-d*(33.+12*sin(phase*.71+i)),(.74,.84,.87),.76,.071,0)
    def distant(self,draw,t):
        # Large, broken formations move on several crossing arcs. No tie to camera.
        count=10 if 1485.<t<1720. or 1987.<t<2043. else 5
        i=np.arange(count,dtype=float)[:,None];j=self.boards
        angle=(i*.017+np.where(i%2,-.194,.157))*(t-1559.)+i*4.23+((j-8.)*.061)
        delta=j%3
        rad=399.+i*73.+delta*51.+24*np.sin(j*4.7+.46*t)
        x=rad*np.cos(angle);y=rad*np.sin(angle)
        z=np.cos(angle*3.+i)*39.+(i%4-1.5)*65.+23*np.sin(t*.66+j*5.+i)
        a=angle+np.where(i%2,-pi*.5,pi*.5)
        pts=np.stack((x,y,z),axis=-1)
        v=np.stack((np.cos(a),np.sin(a),.12*np.cos(3.*angle+i)),axis=-1)
        for idx,(o,rot) in enumerate(zip(pts.reshape(-1,3),a.ravel())):
            draw(self.skims[(idx//18)%4],o,rot)
        k=slice(None,None,4)
        start=pts[:,k]-v[:,k]*3.
        self.plume(start,start,(3.,1.4,.45),2.6,.64,1.)
        self.plume(start,start-v[:,k]*71,(.66,.78,.84),.94,.2,0)
    def debris(self,t,centre,age,mag):
        if age<0 or age>12:return
        fly=abs(t-age-2010.04)<.04
        seeds=self.late[::7] if fly else self.late
        v=seeds[:,:3]
        v=v/np.maximum(1.e-4,np.linalg.norm(v,axis=-1,keepdims=True))*(seeds[:,3:4]*.47+.75)*mag
        elapsed=age-.36*(seeds[:,4:5]+1.)
        def at(dt):return centre+v*(.12+np.log1p(np.maximum(0.,dt)*.85)*1.2)-np.square(dt)*V(0,0,4.81)
        p=at(elapsed)
        a=(1.-np.clip((elapsed-1.-seeds[:,5:6]*.5)/4,0.,1.))*(elapsed>0)
        # Fluttering incandescent chips: contrast a heavy slow tail with fast short sparks.
        phase=seeds[:,0:1]*34.+seeds[:,5:6]*13.
        flicker=(.28+.72*np.square(np.sin(phase+elapsed*(19.+8.*seeds[:,2:3]))))
        orbital=abs(t-age-1677.68)<.03
        bright=(.20 if fly else .84 if orbital else .44)*flicker
        a*=bright*(.3+.64*np.square(.56+seeds[:,4:5]))
        duration=(.024+.097*np.square(.55+seeds[:,3:4]))*(.91 if orbital else .64)
        widths=.12*mag/53.*(.55+np.square(.62+seeds[:,5]))
        self.plume(p,at(elapsed-duration),(7.,1.98,.46),widths,a[:,0]*.97,-1.)
        self.plume(p,p,(3.7,.95,.26),.46*mag/53.,a[:,0],1.)
        ns=8 if fly else 21
        dt=elapsed[:ns]-np.linspace(0.,3.,25)[None,:]
        m=dt>0.
        u=centre+v[:ns,None,:]*(.12+np.log1p(np.maximum(0.,dt)*.85)*1.2)[...,None]-np.square(dt[...,None])*V(0,0,4.81)
        fade=m*(.34*np.maximum(0.,1.-np.arange(25)[None,:]/25.)**.62)
        diam=(2.+np.arange(25)[None,:]*.261)*mag/44.
        self.plume(u,u,(.079,.081,.088),diam,fade,2.)
        self.plume(u[:,:-1],u[:,1:],(.064,.071,.08),diam[:,:-1]*.56,fade[:,1:]*.72,0.)
    def rainout(self,t):
        # Preserve distinct birth times, sizes and trajectories on a reverse seek.
        u=t-2009.25
        lag=np.linspace(0.,2.15,128)[None,:]
        seed=self.late[:16,:]
        p=V(-88.,-157.,57.)+seed[:,:3]*V(13.,17.,21.)
        p[:,2]-=17.
        p[5:,0]+=23.
        p[:5]=[(-84.,-278.,46.),(-84.,-234.,31.),(-115.,-243.,42.),
               (-130.,-104.,39.),(-156.,-212.,38.)]
        v=seed[:,3:]*V(7.,15.,13.)-V(0.,0.,18.)
        v[:3]=[(-3.,-3.,-22.),(-5.,-5.,-24.),(-9.,-1.,-13.)]
        dt=u-lag
        base=p[:,None,:]+v[:,None,:]*dt[...,None]-V(0.,0.,2.4)*dt[...,None]**2
        phase=dt*19.+seed[:,3:4]*14.
        wobble=np.stack([np.cos(phase),np.sin(phase*.71),np.sin(phase*.92)],axis=2)
        scale=.87+(seed[:,1:2]+1.)*.38
        width=scale*(1.54+lag*1.41)*(.88+.16*np.cos(phase*.62))
        cloud=base+wobble*(.16*width[...,None])+V(1.51,.81,2.8)*lag[...,None]
        strength=W.smooth((u+1.81)/.68)*(1.-W.smooth((u-1.28)/2.4))
        density=.76*strength*np.clip((dt+2.4)*1.4,0.,1.)*(1.-lag/2.16)**.58
        hot=np.exp(-(lag*(2.7+seed[:,1:2]*1.4))**2)*(1.+.27*np.cos(phase))
        self.plume(cloud,cloud,(.031,.033,.036),width,density,3.+hot)
        self.plume(base[:,0],base[:,0],(4.,1.01,.174),scale[:,0]*2.96,strength*.83,1.)
    def draw(self,draw,t):
        # Poses, debris and wakes depend on world time only. During a free
        # orbit reuse them, while composite() still sorts by the current eye.
        if getattr(self,'pose_time',None)!=t:
            import rupture
            self.pose_items=[]
            self._build(lambda *args:self.pose_items.append(args),t)
            rupture.wakes(self,t)
            self.pose_time=t
        for item in self.pose_items:draw(*item)
    def _build(self,draw,t):
        self.n=0
        if not (1284.<t<=2045.):return
        if 1684.<t<1713.:self.fall.draw(self,draw,t)
        if 2007.44<t<2012.93:self.rainout(t)
        weather=(1.-W.smooth((W.altitude(t)-24.)/54.))*(1.-W.smooth((t-2029.6)/2.8))
        if weather>.01:
            self.distant(draw,t)
            self.group(draw,t)
        for i in range(21):
            if i==14 and t>=2010.04:continue
            p,a,d,b,bank,pitch=velocity_basis(t,i)
            if i in (0,14):
                mesh=self.hero if i==0 else self.hero2
                fill=0.
                if i==14 and 2008.<t<2010.05:
                    # The broken cloud cover catches the underside just before the pass.
                    fill=W.smooth((t-2008.12)/.39)*(1.-W.smooth((t-2009.51)/.46))
                mesh.pose(_orientation(bank,pitch),fill)
            else:
                mesh=self.local[max(0,min(8,round(4+bank*6.)))]
            draw(mesh,p,a)
            offset=np.cross(d,b)*.063
            for side in (-1.,1.):
                nozzle=p-d*7.15+b*(side*1.122)-offset
                self.plume(nozzle,nozzle,(3.6,1.61,.63),1.47,.63,1.)
                self.plume(nozzle,nozzle-d*(2.26+.43*sin(i+t*17)),(2.58,.94,.38),.67,.48,-1.)
        times=np.linspace(.076,2.72,74)
        trails=_wake(t-times)
        r=(times[:-1]**.7+.17)[None,:]
        density=.18+.22*W.smooth((t-1529.)/14.)*(1.-W.smooth((t-1649.)/14.))
        alpha=density*(1.-times[:-1]/2.72)**1.1
        alpha=np.repeat(alpha[None,:],21,axis=0)
        alpha[14]*=(t-times[:-1]<2010.04)
        alpha[1::2]*=.3
        self.plume(trails[:,:-1],trails[:,1:],(.74,.846,.893),r*1.21,alpha,0.)
        self.traces[:self.n,10]*=weather
        for tt,c,mag in ((1350.12,V(-13,-145,11),44.),(1638.5,V(-114,45,-75),48.),(1677.68,W.P9,65.),(2010.04,W.air(2010.04,14)[0],66.)):
            self.debris(t,c,t-tt,mag)
        if t>2032.:
            for tt,c,mag in ((2032.8,V(-53,-18,-14),92.),(2033.48,V(38,-47,-8),83.),(2033.91,V(43,39,-9),109.),(2035.66,V(-29,37,0),89.)):
                self.debris(t,c+V(0,0,W.ring_z(t)),t-tt,mag)
    def composite(self,stage,t,eye,vp,r,q):
        if not self.n:return
        buf=self.traces[:self.n]
        dist=((buf[:,:3]-eye)**2).sum(axis=-1)
        ids=np.argsort(-dist)
        upload(self.sparks,np.ascontiguousarray(buf[ids]))
        stage.hdr.use()
        gl.Enable(3042);gl.BlendFunc(770,771)
        self.fx.bind(eye=eye,viewP=vp,camx=r,camy=q,clockTime=t,vol=stage.noise,surfaceTex=stage.geo.col)
        gl.BindVertexArray(self.sparks.va)
        gl.DrawArraysInstanced(4,0,6,self.n)
        if 1684.<t<1713.:self.fall.composite(stage,t,eye,vp,r,q)
        gl.Disable(3042);gl.BlendFunc(1,1)

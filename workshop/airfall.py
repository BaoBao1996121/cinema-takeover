"""Free-camera aftermath of the 09 loss. Source frames 40486–40945.
All geometry, fragmentation and the volume below run on absolute film time.
"""
from math import sin, cos, exp
import numpy as np
import world as W
import gpu as gl
from film import full
from kit import Kit, unit, coal, grey, silver
V = W.V


def centre(t):
    a = t - 1689.
    return V(146.+7.1*a+.47*a*a, -69.-3.4*a-.1*a*a, -403.-68.*a-3.86*a*a)


def pose(t):
    a=t-1689.
    roll=.52+.54*sin(.66*a)+.18*a
    pitch=.31+.48*cos(.53*a)-.16*a
    return rotate(roll,pitch,-.17+.31*sin(a*.82)+.142*a)


def rotate(a,b,c):
    x,y,z=cos(a),cos(b),cos(c)
    s,r,v=sin(a),sin(b),sin(c)
    return np.array(((z*y,z*r*s-v*x,z*r*x+v*s),
                     (v*y,v*r*s+z*x,v*r*x-z*s),(-r,y*s,y*x)),np.float32)


def crisis(t,k,elapsed):
    """Camera placement only. Free flight sees exactly the same state."""
    p=centre(t)
    a=elapsed
    if k==284:
        x=W.smooth(a/.99)
        eye=V(8.-19.*x,-28.-14.*x,22.+21.*x)
        aim=V(-13.+10.*x,-6.,1.)
        roll=.25-.45*x; f=617.
    elif k==287:
        x=W.smooth(a/.68)
        eye=V(-10.+3.*x,-28.+11.*x,-67.+49.*x)
        aim=V(-1.,-4.,-9.+12.*x)
        roll=-.25-.21*x; f=648.
    elif k==288:
        x=W.smooth(a/1.25)
        eye=V(-10.+54.*x,-8.+32.*x,45.+135.*x)
        aim=V(15.*x,-8.+22.*x,21.+88.*x)
        eye+=V(27.,-22.,6.)*(1.-W.smooth(a))
        roll=.19+.44*x; f=469.
    elif k==294:
        x=W.smooth(a/1.64)
        eye=pose(t)@V(11.-34.*x,-33.-23.*x,17.+33.*x)
        aim=pose(t)@V(-3.,-2.,6.+4*x)
        roll=1.93-.24*x; f=580.
    else:
        x=W.smooth(a/3.41)
        eye=V(-38.-72.*x,-57.-50.*x,53.+233.*x)
        aim=V(5.*x,0.,13.-38.*x)
        roll=.67-.91*x; f=567.
    e,d,r,q,f=W.look(p+eye,p+aim,f)
    return e,d,r*cos(roll)+q*sin(roll),q*cos(roll)-r*sin(roll),f


SMOKE="""in vec2 tc;
out vec4 result;
uniform sampler2D surfaceTex;
uniform sampler3D volume;
uniform vec3 eyeOffset,forward,camr,camu,axis;
uniform float sec,blast,gain,quality;
float noise3(vec3 p){return textureLod(volume,p/128.,0.).r;}
void main(){
    vec3 d=normalize(forward+camr*(2.*tc.x-1.)+camu*(2.*tc.y-1.));
    float depth=texelFetch(surfaceTex,ivec2(gl_FragCoord.xy),0).a;
    if(depth<=0.)depth=3200.;
    vec3 b=eyeOffset-axis*80.;
    float mid=-dot(d,b);
    float h=113.*113.-dot(b,b)+mid*mid;
    if(h<=0.)discard;
    float first=max(.04,mid-sqrt(h)),last=min(depth,mid+sqrt(h));
    if(first>=last)discard;
    float rand=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    float t=first+rand*.61;
    float tr=1.;
    float speed=sec*5.;
    vec3 rgb=vec3(0.);
    float hotRadius=9.82+blast*11.;
    for(int i=0;i<106;i++){
        if(t>=last||tr<.007)break;
        vec3 p=eyeOffset+d*t;
        float a=dot(p,axis);
        float u=max(0.,a);
        vec3 lateral=p-u*axis;
        lateral.xy+=u*.047*sin(vec2(1.2,2.9)+u*vec2(.103,.092)-1.4*sec);
        float radius=hotRadius+.108*u;
        float dist=length(lateral);
        float outside=dist-radius*1.45;
        if(outside>1.){t+=max(.8,outside*.7);continue;}
        if(a>182.){t+=max(.84,(a-182.)*.73);continue;}
        vec3 q=(p-axis*2.4*speed)*.213+14.;
        vec3 roll=vec3(noise3(q+49.),noise3(q*.77+25.),noise3(q*.71-9.))-.5;
        q+=roll*.83;
        float cloud=noise3(q),soot=noise3(q*2.17-21.),fines=noise3(q*5.01+9.);
        float turbulent=.56*cloud+.29*soot+.15*fines;
        float shape=1.-dist/radius+1.53*(turbulent-.52);
        float dt=max(.67,u*.026)/quality;
        if(shape>-.14){
            float grain=noise3(q*10.34+55.);
            float w=shape+.145*(grain-.5);
            float density=smoothstep(-.05,.19,w)*(1.-smoothstep(106.,182.,a));
            float heat=smoothstep(.25,1.14,.347+(turbulent-.55)*3.47+
                          .16*grain+.14*blast-.025*u+.64*(soot-.46)+.55*(fines-.5)+.41*(cloud-.54));
            float hot=heat*heat;
            float glow=pow(heat,6.);
            vec3 ember=vec3(1.26,.119,.016)*hot+vec3(2.54,.86,.175)*glow;
            vec3 smoke=mix(vec3(.004,.006,.008),vec3(.137,.149,.15),clamp(.56-w*.87+.37*(soot-.7)-.026*lateral.y,0.,1.));
            float opacity=1.-exp(-dt*density*(.34+.48*hot));
            rgb+=(smoke+ember)*tr*opacity;
            tr*=1.-opacity;
        }
        t+=dt;
    }
    if(tr>.999)discard;
    result=vec4(rgb/max(.001,1.-tr),gain*(1.-tr));
}"""


def burn(t):
    return exp(-((t-1689.36)/.49)**2)+.46*exp(-((t-1702.24)/.64)**2)


def source(t):
    return centre(t)+pose(t)@V(-4.,-5.,4.)+V(0,0,2.)


def transform(v,R):
    z=v.copy()
    z[:,:3]=v[:,:3]@R.T
    z[:,3:6]=v[:,3:6]@R.T
    return z


def panel_bits():
    rng=np.random.default_rng(8038)
    b=Kit()
    for i in range(5):
        x,y,z=rng.normal(size=3)*.42
        b.box(i*.41,x,z,.86,.51,.094,(grey,silver,coal)[i%3],t=y)
    b.beam((-.93,.72,-.39),(.46,-.12,.34),.076,silver)
    return b.arrays()


class Fall:
    def __init__(self,aircraft):
        self.fx=gl.Shader(full,SMOKE)
        self.air=aircraft
        self.fly=gl.Mesh(self.air)
        self.hull=[]
        rng=np.random.default_rng(42861)
        deck=Kit()
        for y in (-10.,-5.,0.,5.,10.):
            for x in (-6.,-2.,2.,6.):
                deck.box(0,x,5.15,3.86,4.81,.23,grey,t=y)
                for dx in (-1.7,1.7):
                    deck.box(0,x+dx,5.32,.12,4.6,.19,silver,t=y)
                if (int(x+y)%4)<2:
                    for j in range(9):
                        deck.box(0,x,5.31,2.76,.28,.131,coal,t=y-1.72+j*.43)
        tri=np.concatenate((W.car9(),deck.arrays())).reshape(-1,3,12)
        x,y,z=tri[:,:,:3].mean(axis=1).T
        # Separate the two outer machinery bays and the roof fascia.
        group=np.select([x>11.4,x< -11.4,(y>11.)&(z>-.3)],[1,2,3],0)
        for g in range(4):
            src=tri[group==g].reshape(-1,12).copy()
            pivot=src[:,:3].mean(axis=0)
            src[:,:3]-=pivot
            src[:,6:9]*=.8 if g==0 else .53
            self.hull.append((src,pivot,gl.Mesh(src)))
        self.fields=rng.normal(size=(297,8))
        self.pieces=[gl.Mesh(transform(panel_bits(),rotate(*v))) for v in self.fields[:7,:3]]
        self.fire=rng.normal(size=(151,5))

    def draw(self,s,draw,t):
        from flight import upload
        p=centre(t)
        R=pose(t)
        for j,(a,pivot,mesh) in enumerate(self.hull):
            age=max(0.,t-(1689.16,1689.21,1702.02,1689.41)[j])
            q=p+R@pivot
            mat=R
            if j:
                drift=np.log1p(age)*[0.,24.,43.,37.][j]
                q+=drift*V(*[(0,0,0),(1.,.09,-.31),(-.76,-.92,.46),(.21,.96,-.34)][j])
                mat=R@rotate(.96*age,-1.3*age,.34*age*j)
                if age>0:self.trail(s,q,t,2.8,age,j)
            upload(mesh,transform(a,mat));draw(mesh,q)
        for at in [1689.12,1701.91]:
            age=t-at
            if -.22<age<6.:
                self.scatter(s,draw,p,t,age)
        self.sparks(s,source(t),t)
        for i in range(7):
            self.trail(s,p+V((45.+i*5.)*cos(i*3.36+t*.26),(49.+i*5.)*sin(i*5.7+t*.12),89.*sin(t*.67+i*6.71)),
                       t,1.45+i*.23,4.,i)
        # A banking airframe crosses the foreground before dropping out of view.
        for at,base,direction in [(1689.1,V(-26.,-21.,-17.),V(105.,13.,15.)),
                                  (1704.26,V(-61.,-48.,116.),V(83.,-88.,-74.))]:
            a=t-at
            if abs(a)<4:
                place=p+base+direction*a+V(0,0,-8.*a*a)
                speed=unit(direction+V(0,0,-16.*a))
                mat=rotate(.71+1.44*a,-np.arcsin(speed[2]),np.arctan2(speed[1],speed[0]))
                upload(self.fly,transform(self.air,mat))
                draw(self.fly,place)
                for sign in (-1,1):
                    pt=place+mat@V(-7.12,sign*1.12,0)
                    s.plume(pt,pt-speed*3.7,(5.,1.61,.31),.97,.82,-1.)
                    s.plume(pt,pt-speed*52.,(.76,.86,.89),.58,.37,0.)

    def trail(self,s,p,t,r,age,i):
        u=np.linspace(.0,min(age,1.56),44)
        axis=V(-14.+5.*sin(i),2.+9.*cos(i),74.+i*6.)
        q=p+u[:,None]*axis
        q[:,0]+=u*1.86*np.sin(7.*u+t+i)
        q[:,1]+=u*1.69*np.cos(9.*u+1.65*t+i)
        w=r*(.81+1.93*u)
        fade=.76*(1.-u/1.58)
        s.plume(q,q,(.03,.03,.033),w,fade,2.)
        s.plume(q[:-1],q[1:],(.026,.032,.038),w[:-1],fade[:-1]*.66,0.)
        s.plume(q[:6],q[:6],(3.2,.63,.093),w[:6]*1.47,np.linspace(.94,.09,6),1.)
        s.plume(p,p+axis*.18,(5.,1.8,.25),r*1.46,.86,-1.)

    def scatter(self,s,draw,p,t,dt):
        a=self.fields
        u=np.maximum(0.,dt-.23*np.abs(a[:,5]))
        q=p+a[:,:3]*(4.+np.log1p(u[:,None])*39.)+V(0,0,6.)*u[:,None]
        for i,pt in enumerate(q[:114]):
            if u[i]>0.:draw(self.pieces[i%7],pt,t*a[i,4]*2.47)
        w=.22+.15*np.abs(a[:,6])
        s.plume(q,q+a[:,:3]*1.7,(2.9,1.13,.14),w*.76,1.*(u>0)*np.exp(-u*.7),-1.)

    def sparks(self,s,p,t):
        a=self.fire
        u=(np.abs(a[:,3])*.84+t*1.72)%1.
        p=p+a[:,:3]*(4.+u[:,None]*6.4)+V(0,0,49.)*u[:,None]
        s.plume(p,p+a[:,:3]*.21+V(-.1,.08,1.32),(4.3,1.2,.23),.054+.038*np.abs(a[:,4]),(1.-u)**1.5,-1.)

    def composite(self,stage,t,eye,vp,r,q):
        direction=vp[3,:3]
        self.fx.draw(stage.hdr,eyeOffset=eye-source(t),axis=unit(centre(t-1.)-centre(t)),
                     forward=direction, camr=r/np.linalg.norm(vp[0,:3]),camu=q/np.linalg.norm(vp[1,:3]),
                     sec=t-1689.,blast=burn(t),gain=W.smooth((t-1684.)/2.)*W.smooth((1713.-t)/3.),
                     quality=np.clip(stage.quality,.79,1.35),volume=stage.noise,surfaceTex=stage.geo.col)

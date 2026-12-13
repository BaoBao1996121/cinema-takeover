"""UV-authored panels, fictional markings and an analytic transparent canopy.
The vertex payload stores unbanked coordinates, so the paint stays fixed in a replay.
"""
from math import pi,tau,sin,cos
import numpy as np
from kit import Kit,gun,coal,grey,silver,ivory

def curved(rings):
    """Monotone cubic half-steps preserve small lip and neckline extrema."""
    p=np.asarray(rings,float)
    d=np.diff(p,axis=0)
    v=d/np.maximum(1.e-5,d[:,:1])
    slope=np.zeros_like(p)
    slope[0]=v[0];slope[-1]=v[-1]
    a,b=v[:-1],v[1:]
    slope[1:-1]=np.where(a*b>0,np.sign(a)*2*abs(a*b)/(abs(a+b)+1.e-10),0)
    q=np.empty((2*len(p)-1,4))
    q[::2]=p
    q[1::2]=.5*(p[:-1]+p[1:])+.125*d[:,:1]*(slope[:-1]-slope[1:])
    return q

def extra(b,side,y):
    # Tapered fairing around the forward lip, with a recessed dark throat.
    def ring(x,r,a):
        return np.array((x,y+r*cos(a),-.034+r*sin(a)))
    for i in range(24):
        a=i*tau/24;d=tau/24
        def panel(x,r,X,R,c,m=64):
            b.quad([ring(x,r,a),ring(x,r,a+d),ring(X,R,a+d),ring(X,R,a)],c,m)
        panel(1.07,.611,1.29,.547,grey)
        panel(1.29,.547,1.31,.487,silver)
        panel(1.31,.487,1.22,.449,(.051,.071,.072))
        panel(1.22,.449,1.208,.005,(.01,.016,.017))
        # Stepped relief around each rear nacelle. Overlapping tiles rather than flat rings.
        def pt(x,r,delta):
            return (x,y+r*cos(a+d*delta),-.068+r*sin(a+d*delta))
        for X,x,R,r,color in [(-6.05,-6.44,.669,.639,(.305,.317,.303)),(-6.44,-7.19,.639,.493,(.153,.183,.202)),(-7.19,-7.34,.493,.458,(.326,.37,.385)),(-7.34,-7.34,.458,.395,gun),(-7.34,-7.24,.395,.328,(.16,.081,.049))]:
            b.quad([pt(X,R,.04),pt(X,R,.96),pt(x,r,.927),pt(x,r,.073)],tuple(c*(.89+.11*(i%3)) for c in color),64)
        b.quad([pt(-7.24,.328,0),pt(-7.24,.328,1),pt(-7.24,.166,1),pt(-7.24,.166,0)],(1.7,.57,.16),3)
    E=b.beam
    # Canopy rubber seal and a continuous brushed-metal sill.
    rail=[(.26,.424,1.21),(.54,.53,1.25),(1.09,.643,1.167),(2.09,.665,1.092),(3.18,.607,.985),(4.03,.46,.82),(4.49,.081,.755)]
    for (x,Y,Z),(a,t,v) in zip(rail,rail[1:]):
        E((x,side*Y,Z),(a,side*t,v),.048,coal,64,.112)
        E((x,side*(Y+.021),Z+.044),(a,side*(t+.021),v+.044),.021,silver,64,.017)
        E((x,side*Y,Z-.074),(a,side*t,v-.074),.043,gun,64,.035)
    for j in range(3):
        x=1.33+.488*j
        E((x,side*.689,1.083-.048*j),(x+.23,side*.69,1.062-.048*j),.033,grey,64,.061)
    # Shoulder fillet ties the upper surfaces into the side shells.
    for j in range(2):
        strip=[(3.76,.802,.318),(2.59,1.017,.482),(1.33,1.283,.607),(.18,1.472,.663),(-1.1,1.604,.633),(-3.4,1.84,.503)]
        def point(i,t):
            x,y1,z=strip[i]
            return x,side*(y1-.261+.32*t),z+.062-.214*t**1.9
        for i in range(len(strip)-1):
            b.quad([point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)],(.34,.391,.421) if j==0 else (.217,.261,.271),61)
    # Aircraft-side rear collars.
    for j in range(3):
        x=-5.25-j*.293
        for i in range(13):
            a=.095+i*.234
            E((x,y+.66*cos(a),-.06+.644*sin(a)),(x,y+.66*cos(a+.234),-.06+.644*sin(a+.234)),.022,grey if j!=2 else gun,64)
    # Fairings over the larger hinge joints.
    for x1,y1,z1 in ((-4.45,3.06,.307),(-4.97,4.73,.126),(-5.04,5.94,.021)):
        E((x1+.47,y1*side,z1),(x1-.51,y1*side,z1-.067),.122,grey,64,.059)
        E((x1+.29,y1*side,z1+.033),(x1-.23,y1*side,z1+.008),.032,silver,64,.017)

def finish(v):
    glass=v[:,9]==62
    v[glass,6:9]=v[glass,:3]
    # Orthographic panel layouts for the wing, stabilizer and central fuselage.
    for mat,axis in ((60,1),(61,1),(63,2),(65,1)):
        rows=v[:,9]==mat
        v[rows,10]=v[rows,0]
        v[rows,11]=v[rows,axis]
    v[v[:,9]==63.,10]*=-np.sign(v[v[:,9]==63.,1])
    # Radial body coordinates computed per triangle without a discontinuity at the seam.
    for mat in (60,65):
        m=v[:,9]==mat
        q=v[m]
        x,y,z=q[:,:3].T
        if mat==60:
            z=z-np.interp(x,[-7,-4,1.4,4.9,8.2],[0,.065,.16,.22,.16])
        else:
            y=y-1.122*np.sign(y);z=z+.058
        a=np.arctan2(z,y).reshape(-1,3)
        a=a[:,:1]+(a-a[:,:1]+pi)%tau-pi
        v[m,11]=a.reshape(-1)
    return v

_GLSL=r"""
float cfBox(vec2 p,vec2 b,float px){
    vec2 d=abs(p)-b;
    return 1.-smoothstep(-px,px,max(d.x,d.y));
}
float cfLine(vec2 p,vec2 a,vec2 b,float radius,float px){
    vec2 d=b-a;
    float t=clamp(dot(p-a,d)/dot(d,d),0.,1.);
    return 1.-smoothstep(radius-px,radius+px,length(p-(a+t*d)));
}
float cfCode(vec2 p,float px){
    float disk=abs(length((p+vec2(.15,0.))*vec2(1.28,1.))-.133);
    float k=1.-smoothstep(.027-px,.027+px,disk);
    k=max(k,cfLine(p,vec2(.043,.13),vec2(.255,.13),.027,px));
    return max(k,cfLine(p,vec2(.255,.13),vec2(.094,-.139),.027,px));
}
float cfEgg(vec3 p,vec3 d,vec3 o,vec3 r){
    vec3 a=(p-o)/r,b=d/r;
    float c=dot(a,b),s=dot(b,b);
    float h=c*c-(dot(a,a)-1.)*s;
    return h<0.?100.:(-c-sqrt(h))/s;
}
vec3 cfGlass(vec3 p,vec3 n,vec3 v,vec3 localP){
    // The same screen-space triangle differentials give two bases, before
    // and after rigid motion. Transform the viewing direction into cabin space.
    vec3 tx=normalize(dFdx(p)),tz=normalize(cross(tx,dFdy(p)));
    vec3 ux=normalize(dFdx(localP)),uz=normalize(cross(ux,dFdy(localP)));
    vec3 ray=mat3(ux,cross(uz,ux),uz)*transpose(mat3(tx,cross(tz,tx),tz))*(-v);
    vec3 helmet=vec3(2.224,.0,1.359);
    float head=cfEgg(localP,ray,helmet,vec3(.223,.206,.232));
    float visor=cfEgg(localP,ray,helmet+vec3(.111,0.,.002),vec3(.184,.215,.121));
    float seat=cfEgg(localP,ray,vec3(1.825,0.,1.243),vec3(.204,.347,.334));
    float suit=cfEgg(localP,ray,vec3(2.08,0.,.993),vec3(.324,.356,.246));
    float panel=cfEgg(localP,ray,vec3(3.286,0.,.965),vec3(.502,.46,.267));
    float ear=min(cfEgg(localP,ray,helmet+vec3(-.015,.184,-.034),vec3(.098,.045,.101)),
                  cfEgg(localP,ray,helmet+vec3(-.015,-.184,-.034),vec3(.098,.045,.101)));
    float collar=cfEgg(localP,ray,helmet+vec3(.156,.0,-.137),vec3(.15,.132,.124));
    float t=min(min(ear,collar),min(min(head,visor),min(min(seat,suit),panel)));
    vec3 body=vec3(.006,.015,.019);
    vec3 h=localP+ray*t;
    if(t<3.&&h.z>.923){
        float key=.34+.66*smoothstep(1.03,1.52,h.z);
        if(t==head){
            vec3 hn=normalize(h-helmet);
            body=vec3(.114,.126,.115)*key*(.42+.58*sat(.5+hn.z*.88-hn.y*.7));
            body*=1.-.61*smoothstep(.86,.91,sin(h.y*24.));
        }else if(t==ear){
            float k=length((h-helmet).xz+vec2(.015,.034));
            body=vec3(.074,.093,.098)*(.33+.56*smoothstep(.016,.053,k)+.85*exp(-sq((k-.077)*115.)));
        }else if(t==collar)body=vec3(.019,.029,.027)*(.7+.3*cos(h.x*194.));
        else if(t==visor)body=vec3(.009,.018,.019)+vec3(.115,.266,.168)*exp(-sq((h.z-1.382-h.y*.106)*94.))*sat(.65+h.x-2.11);
        else if(t==seat)body=vec3(.027,.046,.049)*(.86+.14*cos(h.z*89.));
        else if(t==suit)body=vec3(.034,.052,.048)*(.66+.34*sat(cos(h.y*54.+h.x*15.)));
        else body=vec3(.008,.014,.018)+vec3(.027,.076,.065)*step(.97,sin(h.y*56.))*step(h.x,3.08);
    }
    vec3 r=reflect(-v,n);
    float fres=pow(1.-sat(dot(v,n)),3.1);
    float clouds=smoothstep(.43,.76,fb(r.xy*9.+r.z*4.));
    float earth=.25+.61*smoothstep(-.14,.16,r.z);
    vec3 reflected=mix(vec3(.17,.211,.236),vec3(.451,.655,.76),earth);
    reflected=mix(reflected,vec3(.86,.91,.957),clouds*.77);
    float glint=sat(dot(r,sun));
    float tint=.5+.5*cos((r.x+r.z*.62)*6.67);
    vec3 trans=mix(vec3(.91,.824,.635),vec3(.465,.725,.901),tint);
    vec3 col=body*.81+reflected*trans*(.036+.43*fres)+vec3(.003,.009,.012);
    col+=vec3(.31,.414,.43)*(.26+.74*fres)*exp(-sq((r.z-.06)*17.));
    col+=vec3(1.,.84,.59)*(.46*pow(glint,31.)+7.1*pow(glint,940.));
    return col;
}
vec3 cfPaint(vec3 base,vec2 uv0,float id,vec3 n,vec3 v,float lit,float fres,float depth){
    vec2 p=uv0;
    if(id==60.||id==65.)p.y=(asin(sin(uv0.y)))*(id==60.?1.03:.7);
    if(id==61.)p.y=abs(p.y);
    float scale=max(.00045,max(length(dFdx(p)),length(dFdy(p))));
    float px=min(scale*.66,.096);
    float close=1.-smoothstep(.035,.22,scale);
    float roughness=.5;
    float mark=0.;
    vec3 paint=base;
    if(id!=64.){
        vec2 chart=p;
        if(id==61.)chart.x+=.672*p.y;
        vec2 pitch=id==61.?vec2(1.48,.873):vec2(1.166,.476);
        vec2 cell=floor(chart/pitch);
        float pattern=hsh(cell);
        vec2 f=fract(chart/pitch);
        vec2 a=min(f,1.-f)*pitch;
        float seam=min(a.x,a.y);
        float edge=(1.-smoothstep(.006-px,.006+px,seam))*close;
        float reedge=(1.-smoothstep(.004-px,.004+px,abs(seam-.015)))*close;
        float rivet=length(vec2(seam-.031,abs(fract((a.x>a.y?chart.x:chart.y)*10.)-.5)*.10));
        float pins=(1.-smoothstep(.008-px,.008+px,rivet))*(1.-smoothstep(.012,.037,scale));
        vec2 plate=abs(f-.5)*pitch;
        float joint=max(plate.x-.22,plate.y-.112);
        float hatch=(1.-smoothstep(.006-px,.006+px,abs(joint)))*step(.74,pattern)*close;
        float soiling=fb(p*vec2(1.51,25.));
        float grime=fb(p*7.3);
        float metal=.768+.282*pattern+.199*(grime-.5)+.36*(soiling-.5);
        paint*=metal*(1.-.62*edge)*(1.+.158*reedge)*(1.-.71*pins)*(1.-.65*hatch);
        roughness=.22+.31*grime+.206*pattern;
        if(id==61.){
            vec2 q=p-vec2(-3.52,3.41);
            q.y+=.238*q.x;
            mark=cfCode(vec2(-q.y*sign(uv0.y),q.x)*.746,px)*.73;
            float band=cfBox(vec2(p.x+3.65+.89*(p.y-5.4),p.y-5.4),vec2(.55,.068),px);
            float trim=cfBox(vec2(p.x+3.65+.89*(p.y-5.4),p.y-5.523),vec2(.55,.024),px);
            paint=mix(paint,vec3(.51,.111,.036),band*.78);
            paint=mix(paint,vec3(.829,.82,.694),trim*.72);
            vec2 strip=vec2(p.x+.49*(p.y-2.1)+2.485,p.y-2.165);
            float black=cfBox(strip,vec2(.811,.138),px)*smoothstep(-.26,.17,sin(strip.x*37.))*close;
            paint*=1.-black*.83;
            paint*=1.-.36*(1.-smoothstep(1.57,2.28,p.y));
        }
        if(id==63.){
            vec2 v0=vec2(p.x-sign(p.x)*5.858,p.y-.96);
            mark=cfCode(v0*.69,px)*.86;
            float red=cfBox(abs(p)-vec2(6.361,2.29),vec2(.55,.079),px);
            paint=mix(paint,vec3(.695,.153,.055),red*.89);
        }
        if(id==60.){
            vec2 s=p-vec2(3.78,.20);
            float plate=cfBox(s,vec2(.443,.142),px);
            paint=mix(paint,vec3(.057,.078,.089),plate*.77);
            mark=cfCode(vec2(-sign(cos(uv0.y))*s.x-.053,s.y)*1.48,px*1.48)*plate;
            paint=mix(paint,vec3(.59,.66,.677),mark*.8);
            mark=0.;
            float chevron=cfLine(p,vec2(5.164,.136),vec2(4.728,.247),.027,px);
            chevron=max(chevron,cfLine(p,vec2(5.164,.136),vec2(4.728,.023),.027,px));
            paint=mix(paint,vec3(.738,.235,.042),chevron*.9);
            float belly=1.-smoothstep(-.95,-.28,p.y);
            paint*=1.-belly*.18;
        }
        paint=mix(paint,vec3(.044,.065,.071),mark);
    }
    vec3 refl=reflect(-v,n);
    float sunDot=sat(dot(refl,sun));
    vec3 key=vec3(1.,.942,.803)*lit*1.03;
    vec3 bounce=vec3(.131,.175,.209)+vec3(.069,.101,.127)*max(.0,n.z);
    float specular=(.051+.214*pow(fres,3.2))*pow(sunDot,21.+64.*(1.-roughness));
    vec3 metal=paint*(key+bounce)+vec3(.934,.853,.719)*specular;
    metal+=vec3(.064,.085,.103)*(.32+sq(fres))*(.42+.58*sat(refl.z*.87+.42));
    // Dissimilar access panels interrupted by narrow seals, drains and service lips.
    // Use unbanked coordinates so seams stay locked while the ship rolls.
    if(depth<88. && (id==60.||id==61.||id==65.)){
        vec2 st=vec2(p.x,(id==61.?p.y:uv0.y*.82));
        st.x+=id==61.?abs(p.y)*.61:.16*sin(st.y*1.91);
        float band=floor(st.x*.66);
        vec2 coord=vec2(st.x*.66,st.y*1.41+band*.23);
        vec2 box=fract(coord);
        float sw=max(.0007,scale*.66);
        float gap=min(min(box.x,1.-box.x),min(box.y,1.-box.y));
        float joint=(1.-smoothstep(.002,.014+sw,gap))*sat(.056/sw);
        float damage=.65*n2(st*vec2(2.9,18.))+.35*n2(st*vec2(.94,51.));
        vec2 hatch=vec2(st.x+1.23,abs(st.y)-1.12);
        float oval=length(hatch*vec2(.73,4.2));
        float lip=(1.-smoothstep(.03,.089+sw,abs(oval-1.)))*close;
        float panel=hsh(floor(coord)+54.);
        float drip=exp(-box.x*7.4)*(.25+.75*damage);
        float panelValue=.78+.42*panel-.52*joint+.42*(damage-.5)-.27*drip;
        metal*=mix(1.,clamp(panelValue-.61*lip,.11,1.22),1.-smoothstep(31.,88.,depth));
        if(time>2008.&&time<2011.6){
            vec3 bounceDir=normalize(vec3(-88.,-157.,57.)-pos);
            float rim=sat(dot(bounceDir,reflect(-v,n)));
            float warm=smoothstep(2008.,2008.61,time)*(1.-smoothstep(2009.52,2010.87,time));
            float flicker=.73+.27*n3(vec3(st*.21,time*4.));
            metal+=vec3(.99,.34,.102)*warm*flicker*
                (.026+.108*sat(dot(n,bounceDir))+.27*pow(rim,12.)+.091*fres*fres);
        }
    }
    return metal;
}
"""

def shader(source):
    key="if(mat==4.||mat==6.)"
    if key not in source:raise RuntimeError('missing craft material hook')
    branch="""if(mat==62.){
        c=cfGlass(pos,n,v,color)*mix(.71,1.,shade(n));
        c+=(eventGlow(fx0)+eventGlow(fx1)+eventGlow(fx2)+eventGlow(fx3))*(.075+c);
        result=vec4(c,depth);
        return;
    }
    else if(mat>=60.&&mat<=65.){c=cfPaint(color,uv,mat,n,v,lit,fres,depth);}
    else """
    return source.replace('void main(){',_GLSL+'\nvoid main(){',1).replace(key,branch+key,1)

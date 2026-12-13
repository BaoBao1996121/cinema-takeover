"""Architecture and equipment for the launch port. Metres above apron surface."""
from math import pi,cos,sin,tau
import random
import numpy as np
from kit import Kit,gun,grey,silver,white,coal,orange,ivory,rust

ink=(.032,.038,.039)
rubber=(.009,.012,.012)
plaster=(.51,.495,.421)
ochre=(.875,.428,.058)
paint=(.72,.707,.611)
steel=(.235,.252,.247)
glass=(.022,.065,.074)
greyblue=(.098,.149,.147)
cold=(.84,1.4,1.48)
light=(1.45,1.34,.97)

def make(b,m=25):
    return lambda x,y,z,w,d,h,c,k=m:b.box(0,x,z,w,d,h,c,k,t=y)

def shader(source):
    # Use depth-aware surface LOD so the fine markings fade on the aerial approach.
    code=r"""
    if(mat>=24. && mat<=28.){
        vec2 p=(abs(n.z)>.72?loc.xy:(abs(n.x)>.7?loc.yz:loc.xz));
        float portLO=1.-smoothstep(21.,147.,depth);
        float micro=n2(p*38.)-.5;
        float salt=n2(p*3.64)*.42+n2(p*.83)*.58-.5;
        float broad=fb(p*.173);
        float vis=shade(n);
        vec3 groundLight=mix(vec3(.37,.46,.47),vec3(1.03,1.01,.94),vis);
        vec3 reflected=reflect(-v,n);
        vec3 ambient=vec3(.067,.085,.093)*(1.+n.z*.39);
        vec3 sheen=vec3(.14,.18,.185)*pow(fres,3.);
        vec3 albedo=color;
        vec3 extra=vec3(0.);
        if(mat==24.){
            // Beam shadows and differential ageing on the precast slabs.  Reproject the
            // lighting into metres so the surface survives a change in camera position.
            vec2 panel=p/vec2(7.23,7.24)+.5;
            vec2 st=fract(panel);
            vec2 seam=min(st,1.-st);
            float joint=1.-smoothstep(.001,.005,min(seam.x,seam.y));
            float wear=fb(p*vec2(1.43,.57));
            float wheel=0.;
            for(int i=-1;i<=1;i++){
                float lane=p.y+63.+float(i)*3.+1.76*sin(p.x*.052+.815*float(i)+1.);
                float band=abs(abs(lane)-.95);
                wheel+=exp(-sq(band*3.7))*(.35+.65*wear);
            }
            float runoff=exp(-sq((abs(p.y+63.)-5.1)*4.));
            float drains=step(.35,fract(p.x*8.4))*runoff;
            float dotted=1.-smoothstep(.001,.005,length(seam-vec2(.04)));
            float row=mod(p.x+73.5,17.)-8.5;
            float interiorBay=1.-smoothstep(29.,39.,abs(p.y));
            float west=1.-smoothstep(69.,78.,abs(p.x));
            vec2 d=vec2(row*.34,(p.y+49.)*.21);
            vec2 e=vec2((row-2.2)*.34,(p.y+78.)*.21);
            float occlusion=exp(-dot(d,d))+exp(-dot(e,e));
            if(abs(p.x-3.)<8.5||abs(p.x+31.)<8.5&&time>=1479.63&&time<1501.)
                occlusion-=exp(-dot(d,d));
            // Oil residue near service stands, skid marks turning onto the vehicle lane.
            vec2 bay=vec2(mod(p.x+26.5,53.)-26.5,mod(p.y,14.)-7.);
            float housing=exp(-sq((abs(bay.x)-8.)*.64)-sq(bay.y*.39));
            float wing=exp(-sq((abs(abs(bay.x)-8.)-3.11)*.96)-sq((bay.y+.27)*1.65));
            float tire=exp(-sq((abs(abs(bay.x)-8.)-1.39)*9.))*(.4+.6*wear);
            float soot=exp(-sq((abs(p.y+63.)-15.6)*.32)-sq((abs(row)-1.71)*.84));
            float stain=smoothstep(.47,.74,broad*.55+wear*.45+salt*.44);
            float arc=length(vec2(row+5.,abs(p.y+63.)-7.));
            float skid=exp(-sq((abs(arc-5.49)-.974)*3.24))*step(row,-.37)*step(abs(p.y+63.),7.);
            float soil=fb(p*vec2(.24,.094));
            float floorGrid=(.88+.22*soil+.235*(hsh(floor(panel)+37.)-.5));
            float wearEdge=1.-smoothstep(.0,.045,min(seam.x,seam.y));
            float pits=smoothstep(.82,.975,micro+.5)*portLO;
            float grain=portLO*(.18*micro-.24*pits);
            float jetLane=1.-smoothstep(5.61,6.14,abs(p.y+63.));
            albedo*=vec3(1.086,1.016,.856)*(.74+.47*broad+.37*salt+grain)*floorGrid;
            albedo*=1.-min(.77,.25*wheel+.31*runoff+.52*drains+.48*portLO*joint+.61*dotted+.21*skid*wear+.14*wearEdge*(.5+soil));
            albedo*=1.-(.19+.066*wear)*jetLane;
            albedo*=1.-.53*occlusion-.42*soot*stain;
            // The emergency vehicles are above the slab, in the same apron reference frame.
            float vehicleAO=0.;
            const vec3 fleet[9]=vec3[9](
                vec3(11.61,-41.85,.247),vec3(3.01,-41.17,-1.169),vec3(-28.92,-84.18,2.84),
                vec3(-7.,-54.42,0.),vec3(46.74,-54.93,3.14159265),vec3(-19.21,-71.53,.07),
                vec3(17.,-58.86,-.19),vec3(-51.,-63.,0.),vec3(-.13,-61.,0.));
            for(int j=0;j<9;j++){
                vec2 delta=p-fleet[j].xy;
                if(dot(delta,delta)>48.) continue;
                float a=fleet[j].z;
                vec2 local=mat2(cos(a),-sin(a),sin(a),cos(a))*delta;
                bool van=j<3;
                if(j>=6){
                    vec2 footprint=max(abs(local)-vec2(1.,1.91),0.);
                    vec2 wheelGap=abs(local)-vec2(1.156,1.365);
                    float under=.81*exp(-dot(footprint,footprint)*4.4);
                    float hub=exp(-dot(wheelGap,wheelGap)*11.);
                    vehicleAO=max(vehicleAO,max(under,hub+.15*under));
                    continue;
                }
                vec2 bounds=van?vec2(2.42,.84):vec2(4.31,1.14);
                vec2 sdf=max(abs(local)-bounds,0.);
                float floorAO=.78*exp(-dot(sdf,sdf)*3.86);
                vec4 axle=van?vec4(1.975,-1.924,1.975,-1.924):vec4(-3.62,-1.9,1.,3.72);
                vec4 gap=abs(local.x-axle);
                float dx=min(min(gap.x,gap.y),min(gap.z,gap.w));
                vec2 trace=vec2(dx,abs(local.y)-(van?.985:1.33));
                float imprint=exp(-dot(trace,trace)*10.);
                vehicleAO=max(vehicleAO,max(floorAO,.99*imprint+.22*floorAO));
            }
            vehicleAO=min(vehicleAO,.96);
            albedo*=1.-vehicleAO;
            albedo*=1.-west*interiorBay*(.58*housing+.39*wing+.26*tire);
            float side=smoothstep(13.2,20.,abs(bay.x));
            float flank=(1.-smoothstep(25.,38.,abs(p.y)))*side;
            albedo*=1.-.44*flank;
            float flash=smoothstep(1290.,1292.,time)*(1.-smoothstep(1299.,1305.,time));
            float scar0=length((p-vec2(-11.,-50.))*vec2(1.,.87));
            float scar1=length((p-vec2(12.,-52.))*vec2(.84,1.));
            float mark=1.-smoothstep(1.8,7.6,min(scar0,scar1+max(0.,1293.94-time)*36.)+3.12*salt);
            albedo*=1.-.78*mark*smoothstep(1290.82,1291.59,time);
            float damp=smoothstep(.38,.86,.47*broad+.53*wear+salt*.73);
            float gloss=.36+.78*damp+.22*wear;
            sheen*=.125+.34*damp;
            extra+=vec3(.177,.158,.119)*gloss*pow(sat(dot(sun,reflected)),37.)*vis;
            // Reflections of the high clerestory, dirty, softened by trowel marks.
            if(interiorBay>.04&&reflected.z>.042){
                vec2 ceiling=p+reflected.xy*(13.6/reflected.z)+vec2(salt,.36*micro)*1.7;
                float barX=mod(ceiling.x+26.5,53.)-26.5;
                float band=abs(abs(barX)-10.);
                float lightstrip=exp(-sq((mod(ceiling.y+4.5,9.)-4.5)*1.44))*exp(-sq(band*.36));
                float beyond=exp(-sq((abs(ceiling.y)-38.)*.066));
                extra+=vec3(.101,.119,.127)*(.44+.56*damp)*interiorBay*(lightstrip*.36+beyond*.24);
            }
            extra+=exp(-abs(p.y+62.7)*.42)*vec3(.034,.015,.005)*flash*sat(sin((time-1292.)*2.61));
            float daylight=smoothstep(1288.,1292.,time)*(1.-smoothstep(1301.,1310.,time));
            vec3 skyFill=mix(vec3(.09,.115,.111),vec3(.44,.447,.386),daylight);
            ambient+=skyFill*(1.-.92*interiorBay)*(.78+.52*soil);
            ambient+=vec3(.046,.063,.053)*interiorBay*(1.-side);
            sheen*=1.-vehicleAO;
            extra*=1.-vehicleAO;

        } else if(mat==28.) {
            // Coated optics, retaining dark glass even against the lit apron.
            ambient*=.24;
            float edge=pow(sat(dot(reflected,normalize(vec3(-.24,-.94,.52)))),78.);
            extra=vec3(.041,.063,.077)*edge;
            sheen*=.021;
        } else if(mat==26.25){
            // Convex laminated windscreen. Roof trusses and apron luminaires
            // reflect above a darker, recessed cabin with dashboard and seats.
            vec2 g=uv-.5;
            vec2 rear=g+vec2(dot(v,vec3(n.y,-n.x,0.)),v.z)*.253;
            float depthEdge=max(abs(g.x),abs(g.y));
            float rim=smoothstep(.423,.471,depthEdge);
            float frit=smoothstep(.396,.443,depthEdge);
            float seat=1.-smoothstep(.116,.133,max(abs(abs(rear.x)-.256),abs(rear.y+.067)*.73));
            float headrest=1.-smoothstep(.065,.081,length(vec2(abs(rear.x)-.256,.77*(rear.y-.124))));
            float dash=1.-smoothstep(-.312,-.258,rear.y);
            vec3 R=normalize(reflected+vec3(n.y,-n.x,0.)*.223*g.x+vec3(0.,0.,.233)*g.y);
            vec2 roof=R.xy/max(.19,R.z+.35)+pos.xy*.041;
            vec2 bars=abs(fract(roof*vec2(4.,6.))-.5);
            float truss=smoothstep(.395,.472,max(bars.x,bars.y));
            float strip=(1.-smoothstep(.26,.39,bars.x))*(1.-smoothstep(.04,.13,bars.y));
            float grazing=pow(fres,2.);
            float skylight=smoothstep(.06,.89,R.z+.3*g.y);
            vec3 reflectedSky=mix(vec3(.026,.049,.065),vec3(.24,.36,.38),skylight);
            float grime=smoothstep(.33,.51,depthEdge)*(.36+.64*n2(uv*48.));
            albedo=vec3(.009,.018,.024);
            sheen*=.062;
            extra=vec3(.024,.072,.079)*(.79+.56*rear.y)*(1.-.73*max(seat,headrest))*(1.-.66*dash);
            extra+=reflectedSky*(.085+.74*grazing+.24*skylight)*(1.-.81*truss);
            extra+=vec3(.81,.94,.89)*strip*(.127+.36*grazing)*skylight;
            extra+=vec3(.169,.13,.082)*grime*.23;
            extra*=1.-.79*rim-.078*frit;
            extra+=vec3(.75,.89,1.)*pow(sat(dot(R,sun)),238.);
        } else if(mat==26.5){
            // Two recessed projectors, an amber indicator and a ribbed light guide.
            vec2 q=uv*vec2(2.,1.)-vec2(1.,.5);
            float cell=length(vec2(abs(q.x)-.387,q.y-.058));
            float optic=1.-smoothstep(.244,.292,cell);
            float chrome=1.-smoothstep(.012,.047,abs(cell-.287));
            float core=exp(-sq(6.14*cell));
            float led=1.-smoothstep(.034,.06,abs(q.y+.353));
            float marker=smoothstep(.799,.846,abs(q.x));
            float lensRib=.86+.14*cos(uv.x*128.);
            albedo=vec3(.027,.036,.039);
            sheen*=.3;
            extra=vec3(.124,.15,.17)*chrome+vec3(.115,.18,.207)*optic;
            extra+=vec3(1.41,1.57,1.49)*(core*3.3+.74*led)*lensRib;
            extra+=vec3(1.76,.418,.059)*marker*(.63+.33*sin(q.y*49.));
        } else if(mat==26.){
            // Tinted laminated glass with sky, apron and roof grid reflections.
            float tint=sat(.44+reflected.z*.79);
            float ribs=smoothstep(.952,.982,abs(sin(reflected.x*32.+reflected.z*10.)));
            vec3 env=mix(vec3(.02,.029,.028),vec3(.36,.50,.52),tint);
            extra+=env*(.22+.51*pow(fres,2.1))*(1.-.52*ribs);
            extra+=vec3(.55,.68,.74)*pow(sat(dot(sun,reflected)),93.);
        } else if(mat==27.) {
            float jut=fract(p.x*4.);
            float line=smoothstep(.08,.45,jut)*(1.-smoothstep(.62,.95,jut));
            float groove=1.-smoothstep(.0,.017,abs(fract(p.x*.49)-.5));
            float stain=fb(p*vec2(2.2,.16));
            albedo*=(.81+.17*line-.35*groove)*(.45+.92*stain+.28*salt+.124*micro*portLO);
            albedo*=.53+.47*smoothstep(.1,3.8,loc.z);
            float tile=smoothstep(.42,.51,abs(fract(p.y*.44)-.5));
            albedo*=1.-.22*tile;
            sheen*=.36;
        } else {
            float patina=fb(p*vec2(3.9,.95));
            float bracket=smoothstep(.479,.5,abs(fract(p.x*1.78)-.5));
            float mark=max(bracket,smoothstep(.485,.5,abs(fract(p.y*1.6)-.5)));
            albedo*=.89+.43*salt+.31*micro*portLO+.26*(patina-.5)-.15*mark*portLO;
            float polish=pow(sat(dot(reflected,sun)),38.);
            extra+=vec3(.14,.143,.124)*polish*(.57+patina);
            sheen*=.32;
        }
        c=albedo*(ambient+groundLight*(.123+.73*lit))+extra+sheen;
        if(abs(pos.x+8.)<.51 && abs(pos.y+473.11)<.32 && loc.z<1.16){
            c*=.48;
            if(time>1146.77 && time<1151.1)
                c+=vec3(.033,.0003,.0001)*exp(-151.*dot(pos.xy-vec2(-7.792,-473.221),pos.xy-vec2(-7.792,-473.221)));
        }
        if(mat==25.||mat==27.){
            c+=vec3(.058,.046,.026)*albedo*(.46+.51*vis);
            float dampLight=pow(1.-sat(dot(n,v)),4.)*.33;
            c+=dampLight*albedo*vec3(.12,.121,.093);
        }
        c+=(eventGlow(fx0)+eventGlow(fx1)+eventGlow(fx2)+eventGlow(fx3))*(.062+.66*c);
    }
    """
    return source.replace('result=vec4(c,depth);',code+'\n    result=vec4(c,depth);')

def tire(b,x,y,z,r,w):
    # Wheel axis along X. Profile includes sidewall bulge, two tread grooves and recessed hub.
    q=Kit();s=1 if x>0 else -1
    q.shape([(0,-w),(r*.8,-w,rubber,25),(.98*r,-w*.79,rubber,25),
             (r,-w*.39,rubber,25),(r,-w*.09,ink,25),(r*.96,0,rubber,25),
             (r,w*.071,ink,25),(r,w*.67,rubber,25),(.93*r,w*.88,rubber,25),
             (.77*r,w,rubber,25),(.64*r,w*.99,ink,25),(.62*r,w,steel,25),
             (.53*r,w,grey,25),(.49*r,w*.77,ink,25),(.23*r,w*.91,silver,25),
             (.2*r,w,grey,25),(0,w,ink,25)],n=20)
    v=q.arrays()
    v[:,:3]=v[:,[2,0,1]]*(s,1,s)+(x,y,z)
    v[:,3:6]=v[:,[5,3,4]]*(s,1,s)
    b.v.extend(v)
    B=make(b)
    for i in range(8):
        a=i*pi*.25
        B(x+s*w*.96,y+.345*r*cos(a),z+.345*r*sin(a),.045,.031,.031,ivory)

def tractor():
    import crew
    b=Kit();B=make(b);E=b.beam
    B(0,0,.476,2.28,4.18,.44,ink)
    B(0,0,.839,2.35,4.06,.43,ochre)
    B(0,.87,1.153,2.11,2.08,.48,plaster)
    B(0,.922,1.785,2.052,1.96,.797,glass,26)
    # Laminated cab glass under a projecting weather seal and roof bar.
    for d in (-1,1):
        yi=1.92 if d>0 else -.074
        pts=[(-.994,1.433),(.994,1.433),(.994,2.135),(-.994,2.135)]
        if d>0:pts.reverse()
        b.quad([(x,yi,z) for x,z in pts],glass,26.25)
        B(0,yi,1.412,2.076,.068,.062,gun)
        B(0,yi,2.133,2.099,.097,.062,rubber)
        for side in (-1,1):
            E((side*.123,yi+.051*d,1.493),(side*.713,yi+.051*d,1.637),.028,rubber,25)
            E((side*.296,yi+.053*d,1.569),(side*.852,yi+.053*d,1.68),.018,steel,25)
        flank=[(.02,1.423),(1.87,1.423),(1.87,2.123),(.02,2.123)]
        if d<0:flank.reverse()
        b.quad([(d*1.033,y,z) for y,z in flank],glass,26.25)
        B(1.059*d,.409,1.159,.09,.228,.069,ink)
        B(1.049*d,.359,1.796,.052,.054,.766,gun)
        B(1.056*d,1.79,1.19,.061,.046,.368,rubber)
    B(0,.949,2.203,2.19,2.06,.097,steel)
    B(0,.949,2.274,2.24,2.08,.088,paint)
    B(0,-.11,1.754,.069,.076,.78,silver)
    B(0,1.917,1.754,.069,.076,.78,silver)
    B(0,-2.107,.677,2.17,.15,.515,steel)
    B(0,-2.267,.437,2.38,.161,.194,ink)
    B(0,-2.403,.425,.55,.276,.137,plaster)
    B(0,-2.48,.46,.131,.156,.21,gun)
    B(0,-2.203,.759,1.02,.063,.251,ink)
    crew.sticker(b,7,0,-2.244,.754,.864,.23,6)
    B(0,-.999,1.036,2.079,1.78,.082,gun)
    for j in range(17):B(0,-1.84+j*.098,1.081,1.74,.048,.039,ink)
    for s in [-1,1]:
        B(s*1.01,.92,1.36,.12,1.96,.083,grey)
        for k in [-.062,.917,1.919]:
            B(s*1.003,k,1.768,.082,.083,.957,steel)
        for y in [-1.37,1.36]:
            tire(b,s*1.156,y,.443,.445,.195)
            B(s*1.182,y,.941,.58,1.04,.118,steel)
            for d in [-1,1]:
                E((1.37*s,y+d*.432,.939),(1.37*s,y+d*.61,.66),.08,steel,25)
        B(s*1.189,0,.635,.176,1.107,.686,greyblue)
        B(s*1.3,0,.44,.172,.77,.062,steel)
        B(s*1.132,-.308,1.001,.238,1.37,.15,grey)
        B(s*1.062,.707,1.201,.1,.37,.066,ink)
        E((s*1.05,1.62,2.11),(s*1.353,1.87,2.113),.053,gun,25)
        B(s*1.352,1.88,1.952,.164,.097,.33,ink)
        B(s*1.352,1.941,1.952,.136,.026,.27,glass,26)
        B(s*.84,1.77,2.377,.42,.243,.122,ink)
        B(s*.84,1.77,2.46,.32,.208,.109,(2.51,.94,.079),3)
        B(s*.85,-2.177,.732,.53,.142,.265,ink)
        for j in range(4):
            B(s*(.69+j*.103),-2.256,.76,.082,.037,.123,(2.4,.65,.176) if j==3 else cold,3)
        for j in range(8):
            B(s*(.65+.059*j),-2.257,.62,.028,.021,.077,silver)
        E((.9*s,-1.91,1.12),(.9*s,-.34,1.12),.037,grey,25)
        for k in range(6):
            B(s*1.185,-.85+k*.215,.896,.03,.157,.043,paint)
        for j in (-1,1):E((s*.64,-.115,1.46),(s*(.64+j*.27),-.12,1.739),.023,ink,25)
    return b.arrays()


def annex(b):
    # Opposite bays, plus an extra long open deck for the oblique view down the apron.
    B=make(b);E=b.beam;rng=random.Random(786)
    for sign in (-1,1):
        x=sign*157.
        B(x,-58.,-3.1,160.,66.,3.69,gun)
        B(x,-58.,-.675,160.,65.,1.35,(.211,.206,.181),24)
        B(x,-63,.01,161,.184,.017,ochre)
        for k in range(12):
            for dx in (-6,6):B(x-72+12*k,-63+dx,.02,8.7,.115,.017,paint)
    for i in range(-4,5):
        x=52*i
        for s in (-1,1):
            y=-67+30*s
            if abs(i)<2 and s>0:continue
            B(x,y-s*18,-1.21,52.,36.,.65,steel)
            B(x,y+s*19.,9.4,51.98,38.,18.6,greyblue,27)
            B(x,y+s*19.,19.,52.,38.3,.7,steel)
            B(x,y-.343*s,16.92,52.1,1.51,3.041,plaster,27)
            B(x,y-1.23*s,15.29,52.,.48,.27,gun)
            B(x,y-1.45*s,18.16,52.,.48,.21,silver)
            B(x,y-1.56*s,14.87,35.,.42,.152,cold,3)
            if s<0 and i%3==0:
                B(x,y-.116,7.6,39.6,.66,14.9,grey,27)
                for j in range(12):
                    B(x-18.37+j*3.35,y-.49,7.55,.17,.28,14.9,ink)
                for j in range(3):
                    B(x-16.7+j*16.63,y-.56,6.,4.,.27,5.44,steel,27)
                    B(x-16.7+j*16.63,y-.75,7.78,3.4,.26,1.1,glass,26)
            else:
                for k in range(14):
                    B(x-18.7+k*2.87,y-s*.294,12.9,2.66,.747,3.107,glass,26)
                    B(x-18.7+k*2.87,y-s*.394,5.2,2.72,.956,10.44,grey if i%3 else plaster,27)
            for d in (-1,1):
                X=x+22.62*d
                B(X,y-.792*s,7.6,5.86,1.62,15.23,plaster,27)
                B(X,y-1.66*s,1.09,5.71,.274,2.12,gun)
                for j in range(3):
                    B(X-1.79+j*1.79,y-1.607*s,8.482,.725,.52,13.86,steel,27)
                B(X,y-1.965*s,11.43,4.86,.19,.428,ink)
                B(X,y-2.033*s,11.38,3.9,.21,.128,cold,3)
                B(X,y-1.718*s,18.77,.108,.139,2.293,steel)
                B(X,y-1.744*s,19.923,.16,.19,.21,(3.24,.241,.086),3)
                B(X,y+s*7,20.431,4.83,9.,2.43,plaster,27)
                for j in range(10):
                    B(X,y+s*(4+j*.68),21.74,4.36,.413,.245,ink)
            for k in range(3):
                X=x+rng.uniform(-22,22);Y=y-s*rng.uniform(2.36,5.3)
                if abs(X)>130:continue
                for j in range(4):
                    h=rng.uniform(1.12,2.22)
                    B(X+j*1.28,Y,.5*h,1.25,2.,h,rng.choice((greyblue,steel,grey,plaster)),27)
                    B(X+j*1.28,Y,1.1,1.28,2.04,.182,gun)
                    for d in (-1,1):B(X+j*1.28+d*.47,Y,.5*h,.055,2.067,h+.021,ochre)
    # Internal ceiling, utility runs and side rails on the visible central bay.
    for sign in (-1,1):
        for j in range(7):
            x=(4.1+j*2.73)*sign
            B(x,0,18.939-.131*abs(x),.134,72.,.273,gun)
            B(x,0,18.807-.131*abs(x),.352,72.,.064,silver)
        for j in range(8):
            y=-31.5+j*9.
            E((1.61*sign,y,13.609),(7.76*sign,y+9.,13.609),.143,grey,25)
            E((7.76*sign,y,13.609),(1.61*sign,y+9.,13.609),.143,grey,25)
            E((8.11*sign,y,13.673),(15.28*sign,y+9.,13.673),.091,silver,25)
            if sign<0 or j!=3:
                B(20.242*sign,y,6.82,.29,.26,6.21,gun)
                B(20.242*sign,y,4.162,.57,.57,.234,steel)
            for k in range(6):
                B(sign*20.967,y+1.494*k,8.525,.154,.113,1.492,ochre)
        for k in range(3):
            B(sign*(20.53+k*.324),0,7.423,.252,72.,.246,(steel,gun,ochre)[k])
            B(sign*20.967,0,8.214+k*.433,.081,72.,.062,ochre)
        B(sign*20.967,0,7.721,2.09,72.,.29,gun)
    for x in (-53,0,53):
        for d in (-1,1):
            X=x+21.114*d
            B(X,-37.18,7.51,.241,.25,14.86,steel)
            B(X,-37.37,9.62,.196,.17,9.14,ochre)
            B(X,-37.43,9.82,.084,.28,4.67,ink)
            for k in range(7):
                B(X,-37.455,4.46+k*1.626,.49,.25,.12,silver)
            for k in range(4):
                B(X-.756+k*.5,-37.833,3.34,.384,.192,.168,light,3)

def equipment(b):
    B=make(b);E=b.beam
    rng=random.Random(8826)
    for j in range(25):
        x=-61.5+(j%13)*9.7
        y=(-40.41 if j<13 else -83.87)+rng.uniform(-1.045,1.045)
        if -19<x<16 and y>-46:continue
        B(x,y,.424,1.931,1.144,.414,steel)
        B(x-.026,y,.892,1.724,1.028,.589,rng.choice((greyblue,plaster,grey,gun)))
        B(x+.416,y,1.339,.811,.898,.614,plaster,27)
        B(x+.416,y,1.658,.879,.927,.078,gun)
        B(x-.677,y,1.187,.276,.685,.083,ochre)
        for d in (-1,1):
            for side in (-1,1):
                B(x+d*.673,y+side*.448,.212,.288,.144,.376,ink)
                B(x+d*.726,y+side*.514,.61,.123,.075,.227,cold if d==1 else (2.,.042,.032),3)
            for k in range(6):B(x-.568+k*.127,y+d*.531,.886,.046,.052,.334,ink)
            E((x+.831,y+d*.41,.53),(x+1.416,y,.363),.057,steel,25)
        # A loose cable curls across the tarmac.
        if j%3==0:
            p=(x-.781,y,.691)
            for i in range(15):
                q=(x-1.427-i*.175,y+.68*sin(i*.52),.058 if i==0 else .027)
                E(p,q,.041,ink,25);p=q
    for x,y in [(-12,-14),(-4.11,-12.21),(-13.,-5.),(11.,-14.),(-3.,-1),(-8.,13.),(13.,3.),(3.,16.)]:
        # Wheeled drawers beside the rescue carriers.
        B(x,y,.586,.93,.658,.844,ink)
        B(x,y,1.057,.972,.707,.078,silver)
        for k in range(7):
            B(x,y-.342,.251+.109*k,.859,.052,.084,greyblue)
            B(x,y-.387,.287+.109*k,.629,.043,.026,silver)
        for d in (-1,1):
            for s in (-1,1):B(x+d*.363,y+s*.224,.096,.142,.081,.182,ink)
        p=(x+.427,y+.28,.187)
        for k in range(16):
            q=(x+.544+.141*k,y+.38*sin(.38*k),.027)
            E(p,q,.037,ink,25);p=q

def capsule(b):
    # Rim trim, window seals, tie-down handles, skin fasteners and thermal vents.
    B=make(b);E=b.beam
    for d in (-1,1):
        B(d*1.091,-2.426,1.929,.094,.124,.579,silver)
        E((d*1.242,-2.471,1.553),(d*1.029,-2.775,1.62),.078,steel,25)
        E((d*1.011,-2.792,2.092),(d*1.182,-2.364,2.329),.099,steel,25)
        E((d*1.015,-2.782,1.629),(d*.409,-2.81,1.932),.021,ink,25)
        B(d*.992,-2.781,1.572,.438,.089,.064,ink)
        B(d*.925,-2.798,1.629,.17,.081,.076,grey)
        B(d*.885,-2.725,1.079,.554,.095,.111,gun)
        B(d*.858,-2.721,.966,.623,.071,.047,ochre)
        B(d*1.088,-2.657,1.354,.379,.05,.22,ink)
        for j in range(11):
            B(d*(.157+.081*j),-2.812,2.133,.038,.036,.037,grey)
            B(d*.646,-2.802,.96+.019*j,.199,.057,.014,coal)
        for j in range(4):
            y=-1.682+j*.972
            B(d*1.335,y,1.505,.097,.058,.58,paint)
            B(d*1.431,y+.192,1.329,.099,.272,.073,gun)
            B(d*1.49,y+.178,1.357,.113,.182,.046,grey)
            B(d*1.459,y+.416,1.024,.086,.734,.354,greyblue)
            for k in range(5):B(d*1.51,y+.432,.878+.067*k,.041,.614,.042,steel)
        for u in range(26):
            a=tau*u/26
            B(d*3.11+1.469*cos(a),-.633,1.92+1.469*sin(a),.067,.049,.064,ink)
        B(d*3.11,-.651,1.92,.389,.12,.309,ink)
    for j in range(15):B(-.589+j*.084,-2.798,2.291,.053,.054,.112,steel)

def skyline(b):
    """High and low layers behind the logistics terminals. Coordinates in port space."""
    rng=random.Random(6341);B=make(b);E=b.beam
    window=(.08,.127,.146)
    for block in range(105):
        dist=rng.uniform(-3490.,3490.)
        y=rng.uniform(1960.,3070.)
        level=rng.uniform(87.,190.)+rng.uniform(0.,213.)*abs(sin(.0019*dist))**4
        width=rng.uniform(38.,81.); length=rng.uniform(47.,92.)
        base=rng.choice((steel,plaster,grey,gun,coal))
        B(dist,y,level*.5,width,length,level,base,27)
        B(dist,y,level,width+1.,length+1.,4.,gun)
        B(dist,y,level+7,width*.5,length*.6,15.,steel)
        n=int(level//14)
        for j in range(6,n):B(dist,y,j*14.,width+1.4,length+1.4,7.,window,26)
        if level>191:
            ph=rng.uniform(18.,46.)
            B(dist+5,y,level+13.+ph*.5,1.6,1.6,ph,grey)
            B(dist+5,y,level+13.+ph,2.1,2.1,1.31,(4.21,.046,.012),3)
    # Coastal fractionation plant with pipe bridge and silos.
    for s in [-1,1]:
        for bank in [-1,1]:
            for j in range(8):
                x=s*(271.+j*28.);y=1019.+bank*41.;h=rng.uniform(32.,73.)
                for k in range(2):
                    r=9.8-k*1.4;z=h+6.*k
                    B(x,y,z*.5,r*2,r*2,z,plaster,27)
                    B(x,y,z,r*2+1,r*2+1,2.,gun)
                    B(x,y,z+1.3,r*2,r*2,.78,rust)
                B(x-3.,y,18.,1.31,75.,1.41,silver)
                B(x-2.,y,17.,2.71,71.,1.28,gun)
                B(x,y,23.,28.,1.84,3.,grey)
                if j%2==0:
                    E((x-13.,y-8.,37.),(x+12.,y-13.,68.),1.6,steel,25)
                    B(x+11.,y-13.,46.,3.,3.,71.,rust)
                    for i in range(4):B(x+11.,y-13.,38.+12*i,3.11,3.11,4.98,paint)

def balcony(b,levels):
    # Wind shelters, louvered bays, front walkways, diagonal ribs and tension hardware.
    B=make(b);E=b.beam
    Z=34+levels*26
    for k in range(levels):
        z=34+26*k
        x=180+26*((Z-z)/(Z-34))**2
        X=180+26*((Z-z-26)/(Z-34))**2
        for side in [-1,1]:
            y=19.8*side
            B(x+4.46,y,z+1.543,4.09,22.,.64,gun)
            B(x+5.9,y,z+1.956,1.,22.,.42,ochre)
            B(x+5.95,y,z+3.21,.24,22.,.263,silver)
            for j in [-10,-5,0,5,10]:B(x+5.99,y+j,z+2.642,.21,.224,1.52,steel)
            E((x+1.2,side*11.7,z),(X+1.24,side*11.7,z+26),1.24,plaster,25)
            E((x+1.2,side*29.7,z),(X+1.24,side*29.7,z+26),1.24,steel,25)
            E((x+3.7,side*29.72,z),(X+3.7,side*29.72,z+26),.582,ochre,25)
            if k%2:
                B(x-6.8,y,z+9.1,5.3,13.4,13.8,greyblue,27)
                for j in range(7):B(x-4.,y,z+4.1+1.534*j,.7,12.52,.54,steel)
            else:
                B(x-7.1,y,z+7.752,6.6,15.6,11.7,ink,27)
                B(x-3.76,y,z+10.,.42,15.23,2.28,glass,26)
                B(x-3.71,y,z+11.5,.62,15.67,.67,silver)
            if k%4==0:
                B(x+2.2,y,z+6.39,1.16,4.8,3.734,grey)
                B(x+2.888,y,z+6.524,.35,3.7,.34,cold,3)
    for j in [-1,1]:
        for i in range(3):
            a=13.56+j*4.38+i*2.24
            E((188.,j*a,Z-1),(242.,j*(71.+i*4),17.),.32,ink,25)
            E((242.,j*(71.+i*4),17.),(239.03,j*(68.+i*4),31.+i),1.1,silver,25)
            B(242.,j*(71.+i*4),15.,6.34,3.84,8.56,gun)
        for l in range(5):
            B(168.22+l*4.3,j*18.42,Z+13.,2.78,10.1,2.1,grey,27)

# Every stencil is a thin painted strip in the same local space as its carrier.
# Labels survive re-framing, perspective changes, replay and depth picking.
_STROKES={
    "U":"060110304146","E":"46060040 0343","G":"460600404323",
    "S":"460603434000","R":"00063645443303 2340","M":"0006234640",
    "N":"00064046","A":"00163640 1343","L":"060040","D":"00063645413000",
    "B":"00063645443303 3342413000","C":"46060040","I":"0646 2620 0040",
    "0":"103041453616050110","1":"042620 0040","2":"061636454433010040","3":"06464313434000",
    "4":"060343 4640","5":"460603434000","6":"460600404303","7":"064610",
    "8":"0006464000 0343","9":"43460603434000","-":"0333"
}
def stencil(b,txt,x,y,z,h,clr=ink,axis="front"):
    size=h/6.;wide=.15*h
    span=(len(txt)-1)*3+2
    for i,g in enumerate(txt):
        for line in _STROKES.get(g,"").split():
            for j in range(0,len(line)-2,2):
                a,c,r,s=[int(v) for v in line[j:j+4]]
                dx,dz=r-a,s-c
                l=max(1.,(dx*dx+dz*dz)**.5)
                nx,nz=-dz/l*.5*wide,dx/l*.5*wide
                def pt(a,c,side,end):
                    u=x+(i*6+a-span)*size+side*nx+end*nz*.67
                    v=(c-3)*size+side*nz-end*nx*.67
                    return (u,y,z+v) if axis=='front' else (u,y+v,z)
                b.quad([pt(a,c,-1,-1),pt(r,s,-1,1),pt(r,s,1,1),pt(a,c,1,-1)],clr,25)
def workshop(b):
    # Pressed alloy fascia, sliding doors and stencilled apron addresses.
    B=make(b);E=b.beam
    for i,x in enumerate((-53,0,53)):
        B(x,-37.61,15.11,46.1,.33,3.35,(.765,.718,.601),27)
        B(x,-37.73,16.91,46.53,.41,.29,greyblue)
        B(x,-37.75,13.59,46.55,.34,.32,steel)
        B(x,-37.63,14.12,46.2,.36,.12,steel)
        for k in range(-10,11):
            B(x+2.215*k,-37.791,15.4,.025,.037,2.65,steel)
        stencil(b,"UEG S-R05"+str(i+1)+"M01E",x+6.3,-37.83,15.42,.91,ink)
        for side in (-1,1):
            u=x+20.78*side
            B(u,-37.77,10.32,3.78,.53,6.,greyblue,27)
            B(u,-38.058,10.38,2.42,.081,3.3,ink)
            stencil(b,str(i+1),u,-38.11,10.38,2.16,ivory)
            for k in [-1,1]:
                B(u+1.241*k,-38.106,10.38,.074,.05,3.37,plaster)
                B(u,-38.106,10.38+1.68*k,2.56,.05,.074,plaster)
            for k in range(3):
                B(u+side*(1.91+k*.27),-37.256,7.21,.16,.17,12.13,steel)
            for h in (2.67,6.17,7.43):
                B(u,-37.59,h,3.55,.46,.085,ink)
            B(u,-37.23,3.78,.84,.59,.94,gun,27)
            B(u,-37.615,3.78,.24,.19,.38,(2.3,.64,.083),3)
            for k in range(5):
                z=14.55+k*.388
                B(x+side*19.11,-37.889,z,3.65,.082,.264,ink)
                B(x+side*19.11,-37.955,z+.056,3.68,.118,.066,grey)
        # Partially closed sliding leaves in the outer two bays.
        if i!=1:
            side=(-1 if i==0 else 1)
            for j in range(3 if i==0 else 4):
                u=x+side*(17.-j*4.04)
                y=-36.984-.144*j
                B(u,y,6.54,4.06,.31,13.12,(.407,.396,.361),27)
                B(u,y-.179,.57,4.01,.12,1.22,ink)
                B(u,y-.188,9.5,3.62,.12,1.16,glass,26)
                B(u-1.93,y-.19,6.54,.18,.22,13.12,gun)
                B(u+1.93,y-.19,6.54,.13,.22,13.12,gun)
                B(u,y-.237,2.57,3.98,.116,.14,ochre)
    # End bulkheads, mobile access bridge and tower lights. This deck is
    # attached to the long quays so the lane does not terminate over water.
    for sign in (-1,1):
        x=sign*296.
        B(x,-66,-6.,124.,143.,11.92,steel)
        B(x,-66,-.174,124.,143.,.351,(.25,.245,.226),24)
        for k in (-1,1):
            B(x,-64+43*k,6.5,92.,31.,13.,plaster,27)
            B(x,-64+43*k,13.44,93.,32.1,.94,gun)
            B(x,-64+27.3*k,9.,92.1,.5,1.94,glass,26)
            B(x,-64+26.8*k,10.33,92.3,1.57,.38,steel)
            for j in range(9):
                B(x-40.+10*j,-64+26.85*k,6.34,.83,1.,12.74,steel)
            u=x-sign*36.
            B(u,-64+23*k,10.63,1.14,1.14,21.,silver)
            B(u,-64+23*k,21.25,2.12,10.14,.62,gun)
            for l in (-3,-1,1,3):
                B(u-sign*.91,-64+23*k+l,20.81,.51,1.75,.51,cold,3)
        B(x,-64,12.81,5.1,57.,1.,grey)
        B(x,-64,13.37,5.27,57.,.14,ochre)
        for k in (-2.45,2.45):
            for h in (13.7,14.4):B(x+k,-64,h,.12,57.,.11,gun)
            for j in range(-7,8):B(x+k,-64+3.47*j,13.95,.12,.12,1.11,gun)
            for j in range(-5,5):
                E((x+k,-64+5.41*j,12.21),(x+k,-64+5.41*j+5.41,10.34),.29,steel)
            B(x+k,-64,10.33,.36,57.,.38,steel)
    # Bay 2 rostrum and overhead maintenance crane, below the lattice.
    for side in [-1,1]:
        for z in [10.38,11.02,11.34]:
            B(side*19.63,0,z,.21,71.9,.19,rust)
        for j in range(9):
            y=-32+8*j
            B(side*19.59,y,9.26,.43,.31,4.11,steel)
            E((side*19.59,y,10.78),(side*21.93,y,8.24),.32,gun,25)
            B(side*19.47,y,9.84,.31,1.13,.21,light,3)
    for y in [-18.70,18.44]:
        B(0,y,12.34,39.24,1.22,.75,rust)
        B(0,y+.4,11.93,39.26,.39,.21,gun)
        B(0,y-.4,11.93,39.26,.39,.21,gun)
        B(0,y,12.817,39.34,1.33,.18,ochre)
        B(0,y-1.062,12.15,39.57,.983,.116,steel)
        B(0,y-1.481,13.,39.61,.079,.092,ochre)
        for k in range(-9,10):
            B(2.17*k,y-1.484,12.63,.069,.086,.86,ochre)
        B(-10,y,11.75,2.71,2.24,.774,greyblue)
        for k in (-1,1):
            B(-10+k*.59,y,10.21,.046,.045,2.75,rubber)
        B(-10,y,8.91,1.44,.51,.58,ochre)
        for k in range(5):
            E((-10.64+k*.27,y-.273,8.71),(-10.51+k*.27,y-.273,9.11),.111,ink,25)
    # Painted floor strip and maintenance gates by the parked craft.
    for s in (-1,1):
        x=13.74*s
        B(x,0,.012,1.17,68.8,.016,(.83,.253,.034),25)
        for i in [-1,1]:B(x+.657*i,0,.012,.06,68.9,.019,paint,25)
        for j in range(-2,3):
            for i in range(10):
                y=j*14.-2.6+.55*i
                E((x-.47,y,.027),(x+.46,y+.247,.027),.12,ink,25,h=.008)
        for j in [-3,-1,1,3]:
            stencil(b,'0'+str(5+j),s*11.21,j*7-3.76,.033,.52,paint,"ground")
    for j in range(9):
        u=-65+j*17.
        if j%4!=0:stencil(b,'A0'+str(j+1),u,-56.53,.049,.67,paint,'ground')
        for side in (-1,1):
            x=u+side*2.52
            B(x,-56.08,.028,1.78,.12,.022,ochre)
            B(x,-55.38,.027,.13,1.4,.022,ochre)
    for x in (-63.,38.,89.,-124.):
        for j in range(12):B(x,-68.+j*.89,.029,3.5,.313,.024,paint)
    # Weathered concrete and expansion panels on the visible facade.
    for j in range(12):
        B(24.57,-37.462,.78+1.96*j,3.39,.983,1.95,(.568,.525,.447),27)
        for s in [-1,1]:
            B(24.57+1.546*s,-38.03,.81+1.96*j,.17,.28,1.954,steel)
    B(24.57,-37.47,23.471,3.85,1.118,.23,gun)
    B(24.57,-37.47,23.65,3.71,1.036,.15,silver)
    for j in range(6):
        B(23.7+.24*j,-38.037,16.72,.116,.18,5.14,steel)
    B(24.57,-38.06,9.133,.422,.123,.599,steel)
    B(24.57,-38.16,9.169,.38,.14,.246,paint)
    B(24.57,-38.51,9.17,.097,.688,.095,plaster)
    E((24.57,-38.42,9.14),(24.57,-38.18,8.958),.062,plaster,25)
    q=Kit()
    q.shape([(0.,-.275),(.147,-.255,steel,25),(.213,-.178,plaster,25),
             (.218,.027,plaster,25),(.236,.052,grey,25),(.262,.06,paint,25),
             (.26,.098,steel,25),(.25,.107,paint,25),(.187,.288,plaster,25),
             (.084,.34,paint,25),(.084,.417,plaster,25),(0.,.42,plaster,25)],n=34)
    q.ring(.26,.057,.025,.027,silver,25,n=34)
    cam=q.arrays()
    cam[:,:3]+=(24.57,-38.779,8.785)
    b.v.extend(cam)
    for s in [-1,1]:
        for u in (-1,1):
            B(24.57+.153*s,-38.155,9.132+.245*u,.032,.06,.032,silver)
        B(24.57+.134*s,-38.954,8.698,.046,.044,.158,rubber)
    B(24.57,-38.977,8.702,.178,.052,.165,ink)
    B(24.57,-38.162,8.96,.027,.026,.048,(4.,.022,.013),3)

def windscreen(b,x,z,X,Z,w):
    """Front lower and upper edges, in vehicle coordinates."""
    def pt(u,v,off=.0):
        return (x+(X-x)*v+off,w*(u-.5),z+(Z-z)*v)
    b.quad([pt(u,v) for u,v in ((0,0),(1,0),(1,1),(0,1))],glass,26.25)
    for p,q in [((0,0),(1,0)),((0,1),(1,1)),((0,0),(0,1)),((1,0),(1,1))]:
        b.beam(pt(*p),pt(*q),.046,rubber,25)
    for i in (0.,.476):
        b.beam(pt(i+.077,.052,.037),pt(i+.282,.194,.039),.031,ink,25)
        b.beam(pt(i+.113,.156,.044),pt(i+.471,.235,.044),.022,rubber,25)
        b.beam(pt(i+.102,.15,.055),pt(i+.262,.185,.055),.009,steel,25)
    b.beam(pt(.015,.038,.022),pt(.985,.038,.022),.029,steel,25)

def projectors(b,x,y,z,w,h):
    B=make(b)
    B(x-.061,y,z,.124,w+.084,h+.091,ink)
    B(x-.007,y,z,.034,w+.034,h+.036,steel)
    b.quad([(x+.014,y+w*u,z+h*v) for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],ink,26.5)

def rescue(wheel):
    """Apron medical shuttle with a separate glazed cab and composite canopy."""
    b=Kit();B=make(b);E=b.beam
    body=(.649,.645,.581)
    B(0,0,.465,5.36,1.914,.491,ink)
    B(-.25,0,.894,5.24,2.18,.93,body)
    B(-.941,0,1.75,3.927,2.15,1.32,body)
    B(-.94,0,2.39,3.964,2.22,.146,steel)
    B(-.94,0,2.547,3.902,2.174,.214,paint)
    B(-.91,0,2.686,2.808,1.922,.111,body)
    B(1.509,0,1.73,1.13,2.09,1.15,glass,26)
    B(1.466,0,2.272,1.36,2.169,.156,body)
    B(1.46,0,2.392,.492,1.94,.097,steel)
    B(1.453,0,2.49,.404,1.02,.121,cold,3)
    B(2.382,0,.94,.701,2.176,.733,body)
    E((2.018,0,2.238),(2.66,0,1.262),1.995,glass,26,h=.094)
    windscreen(b,2.71,1.298,2.094,2.216,1.988)
    B(2.711,0,1.258,.137,2.164,.118,steel)
    B(2.75,0,1.178,.085,2.131,.057,ink)
    B(2.846,0,.51,.14,2.126,.218,steel)
    B(2.994,0,.506,.049,.54,.142,ink)
    B(3.022,0,.51,.015,.416,.075,plaster)
    for j in range(10):
        B(2.912,(j-4.5)*.121,.817,.028,.019,.383,ink)
    B(2.799,0,.789,.173,2.157,.548,ink)
    B(2.87,0,.495,.227,2.199,.223,steel)
    B(-2.964,0,.498,.268,2.169,.182,gun)
    B(-2.956,0,1.518,.083,.056,1.967,ink)
    for k in range(5):B(2.895,0,.664+k*.065,.044,1.222,.024,silver)
    for s in (-1,1):
        projectors(b,2.933,.846*s,.924,.364,.185)
        B(2.984,.865*s,.479,.035,.308,.064,rubber)
        B(3.006,.853*s,.479,.021,.172,.034,ochre)
        B(2.053,s*1.042,1.782,.056,.044,.953,rubber)
        B(1.028,s*1.125,1.798,.045,.044,.936,steel)
        B(1.426,s*1.051,1.806,.038,.027,.974,ink)
        B(1.841,1.365*s,1.63,.039,.181,.295,glass,26)
        B(1.949,s*1.476,1.537,.097,.023,.044,ochre)
        for k in range(6):
            B(-2.64+.61*k,s*1.092,2.227,.42,.044,.063,ochre)
            B(-2.64+.61*k,s*1.113,.71,.029,.024,.028,steel)
        B(-2.699,1.101*s,1.741,.126,.042,.633,rust)
        B(-2.699,1.102*s,1.741,.58,.042,.148,rust)
        for k in range(5):
            B(1.669,s*(.111+.178*k),2.485,.063,.052,.176,steel)
        B(1.456,.75*s,2.485,.418,.467,.185,(2.1,.028,.011),3)
        B(1.694,1.072*s,1.04,1.621,.085,.686,body)
        B(1.62,1.117*s,1.212,.331,.045,.092,ink)
        B(.989,1.067*s,1.511,.123,.102,1.539,body)
        B(1.219,1.111*s,.503,.531,.199,.113,steel)
        B(-.249,1.104*s,.926,5.294,.038,.221,rust)
        B(-1.632,1.088*s,1.844,.089,.047,.992,greyblue)
        B(-2.974,.518*s,1.861,.132,.903,.675,glass,26)
        B(-2.961,.975*s,1.084,.148,.174,.597,(1.5,.041,.026),3)
        E((2.044,1.02*s,2.266),(2.639,1.02*s,1.296),.096,body,25)
        E((1.706,.995*s,1.529),(1.923,1.38*s,1.462),.047,ink,25)
        B(1.927,1.348*s,1.639,.148,.227,.385,ink)
        for x in (1.975,-1.924):
            wheel(b,x,s*.985,.39,.387,.183)
            # Two bevels on either end of the stamped fender.
            B(x,1.145*s,.831,.576,.153,.091,ink)
            B(x,1.155*s,.875,.589,.155,.032,steel)
            for d in (-1,1):
                E((x+d*.268,1.147*s,.83),(x+d*.466,1.147*s,.587),.149,ink,25,.084)
                B(x+d*.456,1.144*s,.526,.084,.15,.142,ink)
        # Laminated side window with sloping quarterlight, recessed seat and gasket.
        poly=[(1.103,1.413),(2.502,1.413),(2.018,2.18),(1.103,2.18)]
        if s>0:poly.reverse()
        b.quad([(x,1.077*s,z) for x,z in poly],glass,26.25)
        for (x,z),(X,Z) in zip(poly,poly[1:]+poly[:1]):
            E((x,1.086*s,z),(X,1.086*s,Z),.042,ink,25)
        B(1.973,1.098*s,1.781,.042,.047,.765,rubber)
        B(1.27,1.134*s,1.202,.225,.052,.067,gun)
        B(1.301,1.164*s,1.212,.174,.025,.025,silver)
        B(.22,1.157*s,.398,2.236,.226,.082,ink)
        B(.216,1.224*s,.425,2.22,.124,.054,steel)
        # Recessed sliding patient door with rail, rub strip and recessed latch.
        for edge in (-1.574,.859):
            B(edge,1.104*s,1.401,.028,.051,1.792,greyblue)
        B(-.361,1.113*s,2.069,2.403,.086,.041,steel)
        B(-.361,1.129*s,2.036,2.403,.043,.022,gun)
        B(-.362,1.121*s,.607,2.324,.065,.085,greyblue)
        B(.652,1.106*s,1.393,.111,.076,.306,ink)
        B(.666,1.15*s,1.395,.026,.041,.226,silver)
        B(-.984,1.112*s,1.316,.772,.084,.323,steel)
        for j in range(4):
            B(-.984,1.159*s,1.206+j*.071,.726,.041,.032,gun)
        for x in (-2.781,-1.294,.418,2.609):
            B(x,1.143*s,.696,.144,.051,.057,ochre,3)
        for x in (-2.591,.719):
            B(x,.994*s,2.602,.464,.225,.131,ink)
            B(x,1.117*s,2.612,.387,.052,.079,(1.46,.032,.01),3)
    stencil(b,'AMBULANCE',-.394,-1.107,1.75,.245,greyblue)
    return b.arrays()
def shell(b):
    # Continuous elliptical pressure fairing. Longitudinal seams follow the
    # changing section instead of projecting a flat decal over the nose.
    B=make(b);E=b.beam
    sections=[(-2.873,.813,1.529,.487),(-2.67,1.322,1.625,.642),(-2.21,1.522,1.65,.806),
              (-1.45,1.637,1.64,.946),(-.57,1.637,1.627,1.006),(.42,1.579,1.61,.93),
              (1.65,1.383,1.569,.88),(2.21,1.172,1.571,.711),(2.474,.686,1.573,.489)]
    def at(j,a):
        y,w,z,h=sections[j]
        return (w*cos(a),y,z+h*sin(a))
    def normal(j,a):
        y,w,z,h=sections[j]
        p=np.subtract(at(min(j+1,len(sections)-1),a),at(max(j-1,0),a))
        n=np.cross(p,(-w*sin(a),0,h*cos(a)))
        return n/np.linalg.norm(n)
    for j in range(len(sections)-1):
        for k in range(28):
            a=tau*k/28.;c=a+tau/28.
            args=((j,a),(j+1,a),(j+1,c),(j,c))
            window=(j in (2,3,4,5) and k in (0,1,12,13))
            b.quad([at(*p) for p in args],ink if window else paint if k!=19 else steel,28 if window else 25,[normal(*p) for p in args])
            if window:
                if j in (2,4):E(at(j,a),at(j,c),.052,steel,25)
                if k in (0,12):E(at(j,a),at(j+1,a),.044,steel,25)
            if j in (1,3,5,6,7):E(at(j,a),at(j,c),.013,steel,25)
    for s in (-1,1):
        # Stub aerofoils, recessed cooling slots and service grab handles.
        E((s*1.16,-1.32,1.42),(s*2.62,-1.82,1.34),.961,plaster,25,h=.138)
        E((s*1.33,-1.91,1.31),(s*2.6,-2.31,1.25),.061,steel,25)
        E((s*1.39,-.79,1.32),(s*2.7,-1.34,1.23),.039,steel,25)
        for i in [-1,1]:
            B(s*2.475,-1.816+.284*i,1.422,.121,.122,.058,ink)
        E((s*2.475,-2.094,1.459),(s*2.475,-1.527,1.459),.035,gun,25)
        for k in range(11):B(s*.973,.42+k*.068,2.322,.27,.037,.053,ink)
        B(s*.803,-1.037,2.454,.393,.894,.086,ink)
        for k in range(10):B(s*.803,-1.421+.083*k,2.505,.372,.029,.021,greyblue)
        B(s*.696,1.629,2.334,.082,1.219,.089,plaster)
        B(s*.696,1.784,2.399,.068,.451,.054,greyblue)
        for j in range(3):B(s*(1.47+.22*j),1.57,1.818,.127,.26,.051,ink)
    stencil(b,'UEG',-1.91,-1.695,1.529,.226,ink,'ground')
    stencil(b,'UEG',1.91,-1.695,1.529,.226,ink,'ground')
    B(0,0,2.51,.799,2.809,.211,plaster)
    for j in range(11):B(0,.106*j+.007,2.622,.405,.062,.016,gun)

def impeller(q,s):
    # Swept vanes with a dished hub; visible in a low angle shot.
    q.shape([(0.,.393),(.12,.39,gun,25),(.18,.369,steel,25),(.239,.347,ink,25),
             (.278,.298,ink,25),(.284,.241,grey,25),(.299,.121,rubber,25)],n=26)
    for j in range(7):
        phase=tau*j/7.+s*.13
        def point(u,v):
            a=phase+s*(.26*u*u+v*(.31-.167*u))
            r=.214+1.134*u
            return (r*cos(a),r*sin(a),.103+(u-.5)*.13+v*.135*(1.-.56*u))
        for i in range(7):
            u=i/7;w=(i+1)/7
            for a,c,col in ((-.5,.35,ink),(.35,.5,greyblue)):
                q.quad([point(u,a),point(w,a),point(w,c),point(u,c)],col,25)
            q.beam(point(u,-.5),point(w,-.5),.026,rubber,25)
    for j in range(16):
        a=tau*j/16.
        q.box(a,.216,.363,.034,.039,.042,steel,25)


def service_lamp(b,on):
    q=Kit()
    if on:
        q.shape([(0.,.023),(.0069,.023,(8.,1.32,.749),3),(.014,.019,(1.9,.006,.001),3),
                 (.019,.012,(.615,.007,.004),3),(.028,.009,(.16,.001,.001),3)],n=28)
    else:
        q.shape([(0.,.022),(.021,.011,(.152,.006,.003),25),(.027,.008,ink,25),
                 (.037,.006,steel,25),(.044,.002,grey,25),(.044,-.011,gun,25)],n=28)
    v=q.arrays()
    v[:,:3]=v[:,[0,2,1]]*(1,-1,1)+(.208,-3.196,.772)
    v[:,3:6]=v[:,[3,5,4]]*(1,-1,1)
    b.v.extend(v)

def service_pod(b):
    B=make(b);E=b.beam
    B(0,-3.042,.86,.745,.208,.394,steel)
    B(0,-3.15,.85,.709,.064,.375,ink)
    B(.089,-3.135,.82,.414,.072,.242,rubber)
    B(-.241,-3.182,.865,.18,.049,.288,steel)
    B(-.241,-3.206,.865,.164,.018,.272,rubber)
    B(-.241,-3.217,.904,.138,.005,.156,(.059,.119,.132),28)
    for j in range(9):
        B(-.242+j%3*.004,-3.222,.96-j*.013,.077+(j%4)*.011,.003,.002,ink)
    for x in (-.379,.369,-.104):
        B(x,-3.138,.857,.044,.176,.387,grey)
    for s in (-1,1):
        B(0,-3.103,.85+s*.196,.792,.229,.028,steel)
        B(s*.411,-3.026,.845,.082,.197,.295,greyblue)
        for j in (-1,1):B(s*.346,-3.192,.852+j*.142,.019,.019,.021,silver)
        E((s*.382,-3.105,.747),(s*.36,-3.199,.697),.021,steel,25)
    B(.102,-3.208,1.012,.372,.065,.023,gun)
    B(.108,-3.232,1.024,.391,.044,.018,steel)
    B(.301,-3.215,.897,.018,.066,.252,steel)
    B(-.111,-3.237,1.011,.079,.013,.047,plaster)
    B(-.111,-3.245,1.021,.073,.005,.014,(.182,.011,.003))
    for k in range(3):B(-.111,-3.245,1.007-.006*k,.051,.006,.002,ink)
    service_lamp(b,False)

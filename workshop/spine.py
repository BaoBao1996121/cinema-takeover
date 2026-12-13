"""Real geometry for the guideway, suspended service decks and the transfer carriage.
Materials 35-39 add filtered mill seams, embossed fittings and braided wire.
All distances are metres. Keep each quad contiguous for tracking and the fracture pass.
"""
from math import pi,cos,sin,tau
import random
import numpy as np
from kit import Kit,circles,pos,coal,silver,grey,gun

enamel=(.59,.61,.57)
alloy=(.36,.397,.392)
shadow=(.044,.057,.061)
steel=(.144,.17,.175)
copper=(.382,.182,.074)
amber=(4.5,1.25,.27)
guide=(1.38,2.51,2.78)

def _merge(mesh,b):
    v=b.arrays()
    return np.ascontiguousarray(np.vstack([mesh,v]),dtype=np.float32)


def enhance_rail(mesh):
    """Long cables: real perimeter filaments. Small fittings follow the ship-relative z in the shader."""
    base=mesh.copy()
    b=Kit()
    outer=np.max(abs(mesh[:,0]))>50.
    base[:,9]=38
    # Use the cable azimuth in texture coordinates without introducing a winding seam.
    base[:,10:12]=base[:,3:5]
    if outer:
        # Move both complete strands past the two side walls of the passenger deck.
        go=(np.abs(np.abs(base[:,0])-4.)<.46) & (np.abs(base[:,1]+103.)<.46)
        base[go,0]+=np.sign(base[go,0])*2.12
        for a in circles(6,pi/6):
            for s in (-1.,1.):
                for t,r,w in [(9.0,105.15,.285),(9.0,100.91,.24),(3.81,85.61,.082)]:
                    b.box(a,r,1150.,w,w*1.67,13300.,steel,39,t=t*s)
    else:
        for x in (-1.,1.):
            for y in (-1.,1.):
                for dx in (-.44,.44):
                    b.box(0,x*(12.12+dx),1150.,.095,.155,13300.,alloy,39,t=y*14.28)
                b.box(0,x*13.88,1150.,.115,.12,13300.,shadow,39,t=y*13.61)
    return _merge(base,b)


def enhance_ring(mesh,high):
    b=Kit();B=b.box;E=b.beam
    base=mesh.copy()
    base[base[:,9]!=3,9]=35
    # Retain the existing compression truss, cover its outside with articulated
    # panels. Gaps expose the ladder deck, conduit loops and light strips.
    rng=random.Random(963)
    n=120;step=tau/n
    for i,a in enumerate(circles(n)):
        if i%20 in (0,1,19):
            B(a,142.,-.32,4.77,7.43,8.75,steel,35)
            B(a,144.65,.8,1.04,7.06,5.89,alloy if i%20==0 else grey,35)
            B(a,145.27,1.11,.29,4.1,1.63,shadow,36)
            B(a,145.44,1.52,.088,3.62,.192,guide,3)
        elif i%10 in (4,5,6) or (high and rng.random()>.71):
            B(a,141.05,1.96,.82,7.27,4.54,alloy if i%5 else enamel,35)
            B(a,141.62,.815,.385,6.36,.68,steel,36)
        if high:
            B(a,142.,-4.66,4.99,7.18,.43,steel if i%8 in (0,1) else alloy,35)
            E(pos(a,141.83,3.98),pos(a+step,141.83,3.98),.38,steel,35)
            if i%2==0:
                E(pos(a,141.9,4.22),pos(a,143.8,-4.45),.34,gun,35)
                B(a,142.,-4.93,2.21,5.12,.27,shadow,36)
                B(a,143.36,-5.11,.17,2.8,.17,amber if i%4==0 else guide,3)
        elif i%10==0:
            B(a,142.,-4.74,2.1,4.,.45,guide,3)
    # Heavy service galleries on either side of the main suspension arms.
    for i,a in enumerate(circles(6)):
        B(a,115.,3.27,18.,8.08,.61,grey,35)
        B(a,131.,3.18,14.32,5.22,.85,steel,35)
        for s in (-1.,1.):
            E(pos(a,120.7,-4.,s*4),pos(a+s*.11,140.,-4.),1.2,alloy,35)
            E(pos(a,120.7,4.,s*4),pos(a+s*.11,140.,4.),1.2,steel,35)
            B(a,120.6,-.45,6.21,2.11,9.17,alloy,35,t=s*6.23)
            B(a,120.1,1.11,4.83,.13,3.38,shadow,36,t=s*7.34)
            B(a,102.,-4.49,34.7,.62,.61,alloy,35,t=s*4.72)
            if not high:continue
            for z,h,c in [(-3.29,.25,copper),(-3.89,.48,steel),(-4.71,.18,alloy)]:
                E(pos(a,64.,z,s*4.92),pos(a,116.,z,s*4.92),h,c,35)
            B(a,91.,4.19,48.7,.13,.12,alloy,35,t=s*4.88)
            for j in range(10):
                B(a,69.+4.88*j,3.65,.11,.13,1.23,grey,35,t=s*4.88)
            for j in range(3):
                B(a,122.-j*1.78,1.18,.16,.13,3.36,grey,35,t=s*7.43)
                B(a,120.8,3.27,.25,.24,.14,amber if not j else guide,3,t=s*(6.02+j*.36))
            for j in range(5):
                B(a,129.+1.86*j,3.55,1.73,1.7,.25,alloy,35,t=s*1.41)
            B(a,120.2,-4.18,7.,2.84,.5,grey,35,t=s*6.38)
            B(a,120.2,-4.76,5.61,2.17,.74,steel,36,t=s*6.38)
            B(a,120.2,-5.16,3.8,.168,.11,guide,3,t=s*6.38)
        if high:
            B(a,88.,-4.55,47.,3.43,.82,steel,36)
            for j in range(7):
                B(a,68.+6.5*j,-5.17,1.21,10.7,.64,grey,35)
                B(a,68.+6.5*j,-5.62,.211,3.12,.19,guide,3)
    return _merge(base,b)


def enhance_hub(mesh):
    """Open machinery well and interrupted decks surrounding six shafts."""
    b=Kit();R=b.ring;E=b.beam;B=b.box
    # Keep the centre open. Its cap and support lattice are one suspended
    # mechanism (made in fallout.py), not twelve slices of a sealed disk.
    faces=mesh.reshape(-1,6,12)
    distance=np.linalg.norm(faces[:,:,:2],axis=2)
    base=faces[distance.min(axis=1)>33.].copy().reshape(-1,12)
    # Most apparent orange in the film is fire showing through grey rubble,
    # not self-lit apartment blocks. Keep sparse hot strips below the decks.
    old=base[:,9]==3
    base[old,6:9]=(.096,.052,.023)
    old_face=(np.linalg.norm(base[:,:2],axis=1)<36.) & (base[:,2]<-16.)
    base[old_face,6:9]*=.27
    base[:,9]=37
    rng=random.Random(2287)
    # central cap and broad, offset maintenance raceways
    for r,z,w,h,c in [
        (34.65,-17.4,1.18,1.45,steel),(34.29,-9.4,1.14,1.4,alloy),
        (35.7,-12.6,.68,1.2,shadow),(36.3,-22.5,1.73,3.36,shadow),(39.7,-22.6,4.9,4.9,grey),
        (42.9,-21.75,1.31,5.57,steel),(44.7,-23.3,.8,2.83,silver),
        (52.,-17.65,12.75,3.,shadow),(59.5,-18.82,1.15,4.1,grey),
        (62.2,-18.47,1.07,4.87,steel),(66.19,-16.66,5.4,5.74,steel),
        (69.7,-15.4,1.49,6.72,silver),(73.1,-12.2,1.81,6.12,gun),
        (130.,-8.2,6.8,5.21,steel),(135.63,-6.27,2.41,6.42,alloy),
        (139.,-6.46,.94,5.22,shadow)]:
        R(r,z,w,h,c,37,n=48 if r<12 else 96)
    for i,a in enumerate(circles(60)):
        # Open-backed flanges on the inner circular brake track.
        E(pos(a,34.54,-17.4),pos(a,34.56,-9.5),.55,steel,35)
        E(pos(a,34.76,-9.36),pos(a+tau/60,34.78,-17.4),.28,alloy,35)
        if i%4==2:
            B(a,34.,-12.1,.53,1.2,4.1,gun,35)
            B(a,33.7,-11.9,.21,.29,2.43,amber,3)
        if i%20 not in (2,3,17,18,19):
            B(a,39.86,-25.12,6.27,4.05,2.36,alloy if i%5==0 else enamel,35)
            B(a,37.3,-25.42,1.19,3.74,2.33,grey,36)
            B(a,42.14,-25.68,.57,4.17,1.61,steel,35)
            if i%2==0:B(a,41.07,-26.78,.29,2.64,.63,alloy,35)
            if i%4==0:B(a,37.59,-26.86,.45,1.51,.45,guide,3)
        if i%3==0:
            B(a,53.,-21.14,6.4,.24,1.88,grey,35)
            B(a,56.,-22.13,2.7,.31,.22,amber,3)
    # Layered joint faces on both sides of each sector. The bent conduit,
    # fractured sheet edges and exposed ribs part with their host sections.
    for i,a in enumerate(circles(12)):
        for side in (-1.,1.):
            for j in range(8):
                r=38.+12.3*j
                z=-20.+j*1.78
                if j>3 and i%2:continue
                shift=side*rng.uniform(.55,.95)
                B(a,r,z+2.2,10.36,.49,4.3,gun,35,t=shift)
                E(pos(a,r-4.7,z,shift),pos(a,r+4.7,z+3.5,shift),.49,alloy,35)
                for g in range(3):
                    x=r+rng.uniform(-4.8,4.8)
                    h=rng.uniform(1.7,5.9)
                    E(pos(a,x,z+1,shift),pos(a,x+rng.uniform(-1.5,2.),z-h,shift*.36),rng.uniform(.15,.38),copper if g==0 else alloy,35)
                P=[pos(a,r-5,z,shift),pos(a,r+5,z,shift),
                   pos(a,r+3.1,z-rng.uniform(.5,4.1),shift*.8),pos(a,r-4.8,z-rng.uniform(.7,3.),shift+side*.29)]
                b.quad(P,grey,35)
    for a in circles(3,.31):
        B(a,37.13,-22.04,7.21,8.42,5.18,steel,35)
        B(a,37.13,-24.71,7.85,5.26,.55,grey,36)
        for s in (-1.,1.):
            B(a,35.6,-15.,3.47,.91,14.49,gun,35,t=s*3.2)
            B(a,34.2,-14.,.72,.77,8.49,silver,35,t=s*3.21)
    # Six machinery sectors separated by open slots over each moving car.
    for i,a in enumerate(circles(108)):
        wedge=min(i%18,18-i%18)
        B(a,65.95,-20.37,5.9,3.71,rng.uniform(2.05,4.2),alloy if i%6 else grey,35)
        B(a,63.22,-22.21,1.26,3.44,1.63,shadow,36)
        if i%3==1:
            B(a,69.,-19.27,.68,2.42,.48,amber,3)
        B(a,132.13,-10.1,10.6,7.53,3.62,rng.choice([gun,steel,shadow,grey]),35)
        B(a,129.,-11.86,.69,6.72,.94,alloy,35)
        if wedge>5:
            if wedge==6:
                E(pos(a,72.,-12.),pos(a,119.,-7.),2.41,alloy,35)
                E(pos(a,70.,-9.),pos(a,123.,-4.),1.13,steel,35)
            continue
        E(pos(a,67.,-14.1),pos(a,130.,-9.4),2.21,gun,35,3.76)
        E(pos(a,64.,-4.),pos(a,129.,-3.),1.6,alloy,35,2.5)
        for k in range(6):
            r=77.78+8.8*k
            z=rng.uniform(-15.7,-8.4)
            w=.054*r
            greybox=rng.choice([shadow,gun,steel,grey,alloy])
            B(a,r,z*0.5,8.51,w,-z,greybox,35)
            B(a,r,z-.85,7.02,w*.74,2.23,rng.choice([steel,alloy,shadow,grey]),36 if k%3==0 else 35)
            if rng.random()<.65:
                B(a,r-1.7,z-2.,3.1,rng.uniform(.85,2.01),rng.uniform(.88,5.03),rng.choice([shadow,grey,steel]),35)
            if rng.random()<.37:B(a,r+2.52,z-2.13,.52,w*.71,.75,amber,3)
            if k<5:
                # Dorsal tracks, recessed fan housings and offset radiator banks.
                H=rng.uniform(.7,4.21)
                B(a,r,.5*H,7.56,w*.85,H,steel,36)
                B(a,r-.48,H,5.72,w*.67,.48,rng.choice([grey,gun,alloy]),35)
                if k%2==0:B(a,r-1.13,H+.41,1.46,w*.42,.61,shadow,36)
                if k==3:
                    B(a,r+.48,H+.32,1.73,w*.46,.59,steel,35)
                    B(a,r+.48,H+.72,.21,w*.36,.21,guide,3)
            if i%2==0:
                E(pos(a,r-4.,z-2.,w*.32),pos(a,r+4.,z-2.73,w*.29),.39,alloy,35)
        if wedge==5 or i%3==0:
            E(pos(a,72.,-18.72),pos(a,129.,-13.),1.9,steel,35)
            E(pos(a,72.,-19.7),pos(a,129.,-14.),.42,alloy,35)
            for j in range(6):
                B(a,78.+j*9.55,-19.17+j*.91,.57,3.42,1.85,grey,35)
    # Broken arc service lanes on either side of the hot band.
    for i,a in enumerate(circles(144)):
        inn=72.+rng.uniform(-.7,.7)
        B(a,inn,-19.31,rng.uniform(2.5,5.5),2.9,rng.uniform(.77,3.2),rng.choice([steel,alloy,grey]),35)
        B(a,68.14,-22.48,1.97,2.5,.67,grey,36)
        if i%3==0:B(a,68.,-22.92,1.24,.21,.34,amber,3)
        if i%24 in (10,11,12,13,14):continue
        for j in range(3):
            r=rng.uniform(77.,107.)
            z=rng.uniform(-21.,-14.)
            B(a,r,z,1.22,2.67,rng.uniform(2.,6.),rng.choice([steel,gun,alloy]),35)
            if j==0:
                E(pos(a,r,z),pos(a+.019,r+3.7,z-2.31),.41,enamel,35)
    return _merge(base,b)


def shader(surface_source):
    needle='if(mat==4.||mat==6.){'
    code=r"""
    if(mat==82.){
        float pit=.52*n3(loc*1.27)+.48*n3(loc*3.9);
        float ox=n3(loc*vec3(.21,.052,.17));
        float wear=smoothstep(.22,.76,ox*.64+pit*.36);
        float rim=1.-smoothstep(.09,.22,abs(fract(loc.x*.216+loc.z*.042)-.5));
        c=color*vec3(.156,.197,.212)*(.69+wear*.58+.22*pit);
        c*=.97+.11*rim;
        c+=color*lit*(.46+.21*pit)+vec3(.076,.094,.104)*fres*fres;
    }else if(mat==81.){
        // Hot edges cool independently of the neighbouring carbonised skin.
        float age=max(0.,time-2030.-uv.y);
        float edge=sat(uv.x)*exp(-.54*age)*smoothstep(.0,.29,age);
        float spec=pow(sat(dot(reflect(-v,n),sun)),45.);
        c=color*(.098+lit*.95)*(.86+.28*rough)+vec3(.63,.71,.81)*spec;
        c+=vec3(.021,.045,.059)*fres*fres+vec3(3.9,.57,.085)*edge*edge;
    }else if(mat==38.||mat==39.){
        if(time>2030.1){
            // A broken strand retracts away from its individual failure level.
            // The curved free ends are explicit moving meshes in Fallout.
            float where=hsh(floor(pos.xy*.58));
            float pulled=max(0.,time-2030.1-.76*where);
            float dz=pos.z-stationZ+6.5*(where-.5);
            if(dz<1. && -dz<pulled*(235.+112.*where))discard;
            if(dz>0. && dz<pulled*(43.+61.*where))discard;
        }
        // A continuous glass-fibre sleeve over the guide filaments. Derivative-
        // limited braid and collar detail do not turn into a moving zebra pattern.
        float bore=dot(n,normalize(vec3(v.xy,.00001)));
        vec2 strand=mat==38.?normalize(uv+vec2(.00001)):n.xy;
        float angle=atan(strand.y,strand.x);
        float travel=loc.z+22.5*(time-1677.68);
        float bearing=dot(n.xy,vec2(-v.y,v.x))/max(.001,length(v.xy));
        float edge=pow(1.-sat(bore),3.);
        float hw=min(1.,fwidth(bearing));
        float phase=9.*angle+5.72*travel;
        float twist=.82+.18*cos(phase)*(1.-smoothstep(.47,3.45,fwidth(phase)));
        float flange=abs(fract((travel+.63)/27.4)-.5)*27.4;
        float clipBand=(1.-smoothstep(.25,.29,flange))*(1.-smoothstep(.13,.76,fwidth(travel)));
        float bright=exp(-sq((bearing-.5)/(.17+.24*hw)))+.48*exp(-sq((bearing+.69)/(.079+.24*hw)));
        float reflection=bright*(.058+.17*lit)*twist+.04*edge;
        c=vec3(.72,.86,.93)*(.006+.009*lit+reflection+.03*clipBand);
        c*=mat==38.?.55+.24*color.r:.73;
        c+=vec3(.066,.033,.008)*clipBand*sat(lit+.13);
        c*=mix(.6,1.,shade(n));
        c+=(eventGlow(fx0)+eventGlow(fx1)+eventGlow(fx2)+eventGlow(fx3))*(.021+c*.52);
        result=vec4(c,depth);return;
    }else if(mat>=35.&&mat<=37.){
        vec3 axis=abs(n);
        vec2 plate=axis.z>.6?loc.xy:(axis.x>axis.y?loc.yz:loc.xz);
        float pitch=mat==37.?1.13:.694;
        vec2 map=plate*vec2(.855,1.69)*pitch;
        float cell=hsh(floor(map));
        vec2 p=abs(fract(map)-.5);
        vec2 px=min(vec2(.51),max(vec2(.004),fwidth(map)));
        vec2 seam=smoothstep(.478-px*.55,.491+px*.43,p);
        float cut=max(seam.x,seam.y);
        float visible=1.-smoothstep(.14,.51,max(px.x,px.y));
        float rivet=1.-smoothstep(.011,.033+dot(px,vec2(.2)),length(p-vec2(.415,.387)));
        float damp=.57*n3(loc*.43)+.43*n3(loc*vec3(.38,.38,2.4));
        float steel=(.92+.57*(damp-.5)+.27*(rough-.5));
        steel*=1.+visible*(.18*(cell-.5)-cut*.69+.56*rivet);
        if(mat==36.){
            float phase=plate.y*46.8+plate.x*.2;
            steel*=.61+.38*sin(phase)*(1.-smoothstep(.95,3.1,fwidth(phase)));
        }
        float spec=pow(sat(dot(reflect(-v,n),sun)),62.);
        vec3 shine=vec3(.012,.016,.018)+vec3(.053,.090,.097)*pow(fres,2.2);
        float AO=mat==37.?.70:.94;
        float diffuse=.091+.83*lit+.023*max(0.,-n.z);
        c=AO*(color*steel*vec3(.97,1.,1.01)*diffuse+shine+vec3(.34,.35,.35)*spec*(1.-.49*damp));
        float machineR=length(loc.xy);
        float recess=smoothstep(9.,14.,-loc.z);
        float pale=smoothstep(.3,.53,color.r)*recess*(1.-smoothstep(47.,66.,machineR));
        c+=pale*vec3(.31,.343,.356)*steel*(.38+.78*abs(n.z))*(.55+.45*rough);
        c+=vec3(.49,.31,.23)*exp(-sq((machineR-4.41)*1.46))*recess;
        if(time>2030.8 && abs(pos.z-stationZ)<100.){
            float fireAge=time-2030.8;
            float charField=.61*n3(loc*.053)+.39*n3(loc*.113);
            float scorched=smoothstep(.36,.67,charField)*smoothstep(.0,3.,fireAge);
            c*=1.-.67*scorched;
            float pulse=.72+.28*sin(16.*time+loc.y*.37);
            float heat=smoothstep(.54,.76,.61*charField+.39*n3(loc*.47+time*.44));
            float rGlow=max(exp(-sq((machineR-38.)*.13)),exp(-sq((machineR-107.)*.045)));
            c+=vec3(2.6,.501,.041)*heat*heat*rGlow*pulse*smoothstep(0.,1.4,fireAge);
        }
        if(recess>.0&&time>2031.){
            float radius=length(loc.xy);
            float field=.66*n3(loc*.036)+.34*n3(loc*.088);
            float fire=exp(-sq((radius-87.)*.044))*recess*smoothstep(2030.8,2033.9,time);
            fire*=.044+2.87*smoothstep(.47,.68,field);
            float soot=smoothstep(.27,.74,field);
            c*=1.-.59*soot*smoothstep(2031.,2034.65,time);
            // Cold earthlight on exposed ceramic insulation.
            c+=vec3(.21,.246,.253)*smoothstep(.20,.44,color.r)*(.45+.55*abs(n.z))
                *smoothstep(.0,.84,1.-soot)*(1.-smoothstep(33.,54.,radius));
            float heat=n3(loc*.13+vec3(.0,.0,time*1.6));
            float hotEdge=.46*heat+.54*n3(loc*.42+vec3(.0,.0,time*2.5));
            c+=vec3(1.,.188,.022)*fire*(.022+.19*heat+5.7*smoothstep(.52,.87,hotEdge)*smoothstep(.42,.75,heat));
        }
        if(uv.x < -72. && time>2036.49){
            // Scorch follows the tumbling drive head, including the web plates.
            float blast=smoothstep(2036.49,2037.06,time);
            float warp=n3(loc*.47+7.);
            float blister=n3(loc*1.91+warp*1.73);
            float grit=n3(loc*9.37);
            float field=.49*warp+.27*blister+.17*grit+.07*damp;
            float charred=smoothstep(.29,.64,field);
            float recessAO=.28+.62*smoothstep(-14.5,-8.2,loc.z);
            float contact=1.-smoothstep(.05,.48,abs(machineR-6.27));
            vec3 burnt=c*(.14+.72*(1.-charred))*recessAO*(1.-.63*contact);
            float chip=smoothstep(.71,.89,grit)*smoothstep(.39,.78,blister);
            burnt+=vec3(.13,.137,.134)*chip*sat(.24+lit);
            float seamLine=exp(-sq((field-.632)*31.));
            float ember=smoothstep(.55,.81,n3(loc*.38+4.3))*sat(1.8*blister-.57);
            burnt+=vec3(.92,.157,.022)*seamLine*ember*(.77+.23*sin(time*14.+loc.x));
            c=mix(c,burnt,blast);
        }
    }else """
    return 'uniform float stationZ;\n'+surface_source.replace(needle,code+needle,1)

def collapse_view(t):
    """The photographed reverse angle starts on source frame 48883."""
    from world import V,look,ring_z,smooth
    z=ring_z(t)
    u=t-48883/24.
    if u<0.:
        a=max(-.55,u+4.1)
        eye=V(8.6-1.25*a,-15.+1.35*a,z-422.+26.*a+5.15*a*a)
        target=V(-4.+1.21*a,.8,z-18.)
        # The camera first clears a tumbling cover on the near right.
        slide=62.*(1.-smooth((a+.31)/2.37))*V(.855,-.514,0.)
        eye+=slide
        target+=slide
        roll=1.21-.035*a
        focal=545.+18.*a
    else:
        # Descend across the trestle before lifting past the broken ring.
        # Use a continuous transversal dolly in the station frame. The head
        # and its three trusses keep falling independently underneath it.
        skim=smooth(u/1.86)
        lift=smooth((u-1.84)/2.61)
        sweep=smooth((u-.25)/3.08)
        eye=V(17.4+2.8*skim+5.1*lift,-18.+10.9*u,z+11.-25.6*skim+76.*lift)
        target=V(4.+12.*skim-23.*lift,4.8+5.4*u,z-29.-9.*lift)
        roll=-.19-.84*sweep+.46*lift
        focal=473.-78.*skim+64.*lift
    e,d,r,q,f=look(eye,target,focal)
    r,q=r*cos(roll)+q*sin(roll),q*cos(roll)-r*sin(roll)
    # Ease past a tumbling panel in camera-right coordinates. Moving the
    # dolly leaves the falling object intact when a spectator takes over.
    clearance=smooth((u-1.06)/.65)*(1.-smooth((u-1.93)/.65))
    e=e-1.75*clearance*r
    return e,d,r,q,f

"""Locate film shots and map to the independently running space, port and cabin sets.
The source time API uses seconds. Edit intervals are half-open absolute 24 fps frame counts.
"""
import json,math
from pathlib import Path
from bisect import bisect_right
import numpy as np
from world import look,V,altitude,START,END,P9,P2,BRIDGE,camera_view,director,ring_z
FILE=Path(__file__).with_name('shots.json')
shots=json.loads(FILE.read_text(encoding='utf-8-sig')) if FILE.is_file() else [dict(frame=27360,end=49080,type='other',label='空间电梯')]
begins=[x['frame'] for x in shots]
def index(t):
    return max(0,min(len(shots)-1,bisect_right(begins,int(t*24+1.e-5))-1))
def hop(t,direction):
    k=index(t)
    j=min(len(shots)-1,max(0,k+direction))
    return begins[j]/24
def classify(t):
    k=index(t)
    x=shots[k];typ=x['type']
    if k in (276,278,279,280,281):return 'hero'
    if k==277:return 'inside'
    if k==282:return 'console'
    if k in (284,287,288,294,295):return 'falling'
    if k in (9,11,13,451):return 'inside'
    if k==318:return 'plate'
    if k in (344,346,347):return 'flare'
    if k in (62,63,64,67,68,167,172,176,353) or (k in (166,168,169,244,245,340,341,343) and typ!='inside'):return 'ground'
    # Physical incidents trump a cut away to the adjacent location.
    if 27965./24<=t<=1172.4:return 'climb'
    if 1349.2<t<1354.15:return 'quay'
    if 1665.53<t<1670.96 or 1673.03<t<1675.38 or 1677.10<t<1679.9:return 'hero'
    if k in (437,438):return 'pass'
    if 2032.7<t<2041.6:return 'break'
    if 2041.6<=t:return 'quay'
    if 1917.9<=t<1920.5 or 1989.5<t<1991.7:return 'climb'
    if typ in ('inside','bridge','port','climb','fleet','ground','space','station'):return typ
    if typ=='impact':
        if t<1400:return 'quay'
        if 1670<t<1685:return 'hero'
        if t<1700 or 1999<t<2028:return 'fleet'
        if 1850<t<2000:return 'inside'
        return 'station'
    if t<1165.8:return 'port'
    if t<1300:return 'bridge'
    if t<1490:return 'ground'
    if t<1690:return 'fleet'
    if t<1810:return 'space'
    if t<2000:return 'inside'
    return 'station'
def framing(t):
    import gantry
    pose=gantry.framing(t)
    if pose is not None:return pose
    import port,flight
    k=index(t);typ=classify(t);a=t-begins[k]/24.
    phase=(k*2.397+.034*a)
    ground=-altitude(t)*1000.
    if typ=='console':
        import status_screen
        return status_screen.camera(t)
    if typ=='falling':return flight.crisis(t,k,a)
    if typ=='plate':return camera_view(t,15)
    if typ=='flare':
        target,route={344:(1819.31,8),346:(1824.33,16),347:(1826.13,10)}[k]
        pt,heading=__import__('world').air(target,route)
        offs={344:V(-35,-71+11*a,14),346:V(19,43,83-10*a),347:V(32+7*a,-38.,-15)}[k]
        return look(pt+offs,pt+V(0,0,4),557.)
    if typ in ('hero','break'):return director(t)
    if typ=='pass':
        if k==437:
            # A free-flying observation camera crosses the path of the banked ship.
            # Track the drifting smoke, so the leading fuselage sweeps past the lens.
            u=a-.75
            eye=V(29.+5.*u,-193.5-2.*u,66.6-3.*u)
            axis=V(-1.,-.075+.174*u,-.141-.045*u)
            roll=.19+.29*u
            e,d,r,q,f=look(eye,eye+axis,591.)
            c,s=math.cos(roll),math.sin(roll)
            return e,d,c*r+s*q,c*q-s*r,f
        return __import__('flightdeck').camera(t)
    if typ=='quay':
        return getattr(port,'crisis_camera',port.quay_camera)(t,ground)
    if typ in ('port','ground'):
        if hasattr(port,'framing'):return port.framing(t,ground,k,a)
        if k%3==0:
            angle=phase
            return look(V(math.sin(angle)*483.,math.cos(angle)*483.,ground+231.+74*math.cos(phase)),V(0,0,ground+129),555.)
        return [port.camera,port.quay_camera][k%2](t,ground)
    if typ=='inside':
        import cargo
        return cargo.framing(t,k,a) if hasattr(cargo,'framing') else cargo.camera(t)
    if typ=='bridge':
        import crew
        if hasattr(crew,'framing'):return crew.framing(t,k,a)
        if k%3==0:return camera_view(t,14)
        shift=.89*math.sin(phase)
        return look(BRIDGE+V(shift,-5.57+.15*math.sin(.21*a),1.72),BRIDGE+V(.1,5.,1.85),475.+53*math.cos(phase))
    if typ=='climb':
        if 27965./24<=t<=1172.4:return director(t)
        if 1917.9<=t<1920.5 or 1989.5<t<1991.7:return look(P2+V(-17.,-29.,-70.),P2+V(6,0,11),462.)
        return camera_view(t,[7,2,8,15][k%4])
    if typ=='fleet':
        if k in (60,256):
            pt,angle=__import__('world').air(t,0)
            front=V(math.cos(angle),math.sin(angle),0);side=V(-front[1],front[0],0)
            if k==256:return look(pt+front*3.3-side*8.7+V(0,0,3.3),pt+front*2.+V(0,0,.78),588.)
            return look(pt-front*(35.-2*a)+side*10.+V(0,0,3.),pt,550.)
        if k%3==1:
            pt,heading=__import__('world').air(t,0)
            return look(pt+V(26*math.sin(heading)-11*math.cos(heading),-26*math.cos(heading)-11*math.sin(heading),5.),pt,580)
        return flight.camera(t)
    if typ=='station':
        return look(V(132.*math.cos(phase),161.*math.sin(phase),-180),V(12,0,41),532.)
    if typ=='space':
        return look(V(280.*math.cos(phase),280.*math.sin(phase),72.),V(0,0,7),534.)
    return director(t)

# Duration, source in, playback speed, view. Duration is in real time.
REEL=[
 (4.0,1141.,1.,11),(3.,1163.75,1.,12),(4.,1166.8,1.,7),
 (3.,1291.96,1.,10),(4.,1530.1,1.,5),(3.5,1644.,.8,8),
 (2.7,1673.4,.8,10),(3.,1675.25,1.,10),(6.,1678.25,0.,17),
 (3.5,1678.25,.68,4),(3.,1678.25,.60,18),
 (4.,1900.32,1.,10),(3.,1701.2,.77,10),(6.5,2032.24,.8,19),(3.,2041.1,1.,16)]
DURATION=sum(x[0] for x in REEL)
def sample(u):
    u=min(max(0.,u),DURATION-.00001)
    for i,(length,start,speed,mode) in enumerate(REEL):
        if u>=length:u-=length;continue
        t=start+u*speed
        p=u/length
        key=p*p*(3.-2.*p)
        if mode==17:
            theta=-.919-2.32*key
            eye=P9+V(76.41*math.cos(theta),76.41*math.sin(theta),-17.+33.*key)
            pose=look(eye,P9,562.)
        elif mode==11:
            a=-2.22+.092*u
            pose=look(V((820.-76*u)*math.cos(a),(820.-76*u)*math.sin(a),371-54*u),V(0.,0.,103.),608.)
        elif mode==13 and u>1.81:
            pose=camera_view(1911.8+u-1.81,13)
            t=1911.8+u-1.81
        elif mode==12 and u<1.39:
            t=1343.42+u*.6
            pose=camera_view(t,10)
        elif mode==18:pose=camera_view(t,17)
        elif mode==19:pose=__import__('world').collapse_view(t)
        elif mode==4:
            if u>2.04:
                t=1679.95+(u-2.04)*.68
                pose=camera_view(t,10)
            else:pose=camera_view(t,4)
        elif mode==7:pose=__import__('world').ascent(t)
        else:pose=camera_view(t,mode)
        return t,pose,i,speed

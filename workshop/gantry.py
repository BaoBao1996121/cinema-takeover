"""Measured camera rigs. Film time is absolute. The native gate is 1920 x 804
with a 1920 x 692 central picture. Geometry stays in metres in a moving frame.
No Blender or offline solver dependency during playback.
"""
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np
ROOT=Path(__file__).resolve().parent
CENTRE=np.array([0.,-103.,0.])
def camera(parameters, origin=CENTRE):
    az,el,roll=np.radians(parameters[:3])
    D,h,v,f=parameters[3:]
    d=np.array([-math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)])
    r=np.array([math.cos(az),math.sin(az),0.])
    u=np.cross(r,d)
    r,u=r*math.cos(roll)+u*math.sin(roll),u*math.cos(roll)-r*math.sin(roll)
    e=origin-D*(d+(h-960)*r/(f*1.92)-(v-402)*u/(f*1.92))
    return e,d,r,u,f
def relative(cam,origin=CENTRE):
    return (cam[0]-origin,*cam[1:])
@lru_cache(None)
def read_track(n):
    spec=json.loads((ROOT/'evidence'/('cam%d.json'%n)).read_text('utf8'))
    a,b=spec['interval']
    return a,np.array([spec['frames'][str(k)] for k in range(a,b)],dtype='f8')
def params(x,track=10):
    start,v=read_track(track)
    q=min(len(v)-1.,max(0.,x-start))
    i=int(q)
    return v[i] if i+1==len(v) else v[i]+(v[i+1]-v[i])*(q-i)
def shot(t):
    k=int(t*24+1.e-6)
    if 28045<=k<28127:return 10
    return 0
def framing(t):
    n=shot(t)
    if n:return camera(params(t*24,n))
def rail_height(t):
    s=max(0.,t-1165.15)
    return 65.+(13.1*s*s if s<7. else 13.1*49.+183.4*(s-7.))

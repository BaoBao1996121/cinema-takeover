"""The pan from the car's roof to its underframe passes the horizon in
two source frames. Avoid pose flips when the silhouette is blurred.
Centres use the active 960 x 346 survey gate. Position and velocity of
the car are shared, the camera has inertia and may miss its target.
"""
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.spatial.transform import Rotation
from solve_lift import match,project

# Tilt, pan, roll are given a physical pivot. Interpolating azimuth
# independently on either side of a vertical FOV would create a spin.
def sight(eye,centre,f,roll):
    length=np.linalg.norm(eye)
    d0=-eye/length
    r0=np.cross(d0,[0.,0.,1.]);r0/=np.linalg.norm(r0)
    u0=np.cross(r0,d0)
    roll=np.radians(roll)
    r0,u0=r0*np.cos(roll)+u0*np.sin(roll),u0*np.cos(roll)-r0*np.sin(roll)
    h,v=centre
    x=(h-480.)/(.96*f);y=(173.-v)/(.96*f)
    side=x*r0+y*u0
    axis=np.cross(d0,side)
    scale=max(np.linalg.norm(axis),1.e-10)
    shift=Rotation.from_rotvec(-axis*np.arctan(scale)/scale)
    d,r,u=shift.apply([d0,r0,u0])
    az=np.arctan2(-d[0],d[1])
    el=np.arcsin(np.clip(d[2],-1.,1.))
    base=np.array([np.cos(az),np.sin(az),0.])
    gamma=np.arctan2(r@np.cross(base,d),r@base)
    return np.array([np.degrees(az),np.degrees(el),np.degrees(gamma),-eye@d,h*2,v*2+56.,f])

def eye_at(n):
    t=n-28319.
    # In the co-moving frame Z of the camera decreases as the car rises.
    z=-26.755*(t+.106)-.106*t*t
    angle=np.radians(22.83)
    return np.array([np.sin(angle)*58.73,-np.cos(angle)*58.73,z])
# Motion visible along the cable axis. Marks near the head and tail
# have little leverage over depth. Use a common accelerated traverse.
ROLL=np.array([[28297,11.7],[28308,3.4],[28312,1.04],[28316,.35],[28321,-.19],[28330,-.55],[28380,-.4]])
CENTER=np.array([[28297,478.,169.],[28308,480.,177.],[28312,483,178],[28315,486,163],
                [28316,490,152],[28317,491,126],[28318,486,85],[28319,477,55],
                [28320,476,52],[28321,479,86],[28322,480,113],[28323,479,135],
                [28324,479,144],[28327,477,157],[28330,477,165],[28335,475,167],
                [28345,474,168],[28380,472,168]])
def rail(data,landmarks,start,end):
    rol=PchipInterpolator(ROLL[:,0],ROLL[:,1])
    cx=PchipInterpolator(CENTER[:,0],CENTER[:,1:],axis=0)
    lens=903.
    keys=sorted(data)
    fitted=[]
    for n in keys:
        _,obs=data[n]
        xyz=np.array([match(k,landmarks) for k in obs])
        px=np.array(list(obs.values()))
        e=eye_at(n)
        base=cx(n)
        t=n-28319
        softness=24. if abs(t)<3 else 7.4
        def cost(v):
            q=sight(e+v[3:6],base+v[:2],lens,rol(n)+v[2])
            residual=project(q,xyz)-px
            return np.r_[v/[6.,16.,.96,1.3,1.6,2.7+abs(t)*.62],(residual/softness).ravel()]
        v=least_squares(cost,np.zeros(6),loss='soft_l1',f_scale=1.43,x_scale='jac',max_nfev=40).x
        fitted.append(v)
    fitted=np.array(fitted)
    # Stabilise the physical pivot over the very brief near pass. These
    # blurred knots must not turn into a metre-scale lateral camera jerk.
    fitted[:,2:5]=gaussian_filter1d(fitted[:,2:5],1.22,axis=0,mode='nearest')
    correction=CubicSpline(keys,fitted,bc_type='natural')
    def pose(n):
        v=correction(n)
        return sight(eye_at(n)+v[3:6],cx(n)+v[:2],lens,rol(n)+v[2])
    return np.array([pose(n) for n in range(start,end)])

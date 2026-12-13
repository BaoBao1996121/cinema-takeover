"""Dock camera bundle. Recover orientation with parallel beams and
the vanishing direction of the supply lanes. Depth of free features is
triangulated jointly with the camera motion. Deck datum in car units.
"""
import numpy as np,cv2
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline
from solve_lift import camera,match,project
from plumb import segments

# All coordinates on 960 x 346. Fixed points, in order of the three
# survey frames. z = None means an elevated point of unknown height.
DECK=-2.056
CONTROL=[
 [(564,252),(521,262),(474,268),None],   # sign bridge near end
 [(751,218),(745,229),(735,234),None],   # sign bridge far end
 [(748,275),(738,293),(722,306),DECK],
 [(350,232),(342,239),(336,240),DECK],   # left boarding steps foot
 [(538,166),(551,172),(563,174),None],
 [(761,101),(791,105),(822,104),None],   # booth roof
 [(302,228),(289,233),(279,231),None],
 [(341,184),(338,189),(337,189),None],
 [(255,226),(249,228),(248,224),None],
 [(830,170),(867,179),(905,184),None],
 [(488,144),(501,148),(515,147),None],
 [(298,140),(305,143),(315,141),None],
 [(240,200),(242,201),(247,198),None],
 [(430,191),(439,195),(449,195),None],
 [(260,280),(238,282),(215,278),DECK],
 [(159,83),(179,86),(204,84),None],
]
def ground(q,x,y,z=DECK,index=2):
    e,d,r,u,f=camera(q)
    v=d+(x-480.)*r/(f*.96)+(173.-y)*u/(f*.96)
    return e+v*((z-e[index])/v[index])
def directions(angles):
    _,d,r,u,f=camera([*angles[:3],54.,960.,402.,angles[3]])
    return np.stack([r,-u,d/(f*1.92)],axis=1)
def axes(image,prior):
    lines=segments(image)
    if lines is None:return prior
    p,N,L=lines
    def error(y):
        U=directions(y)
        delta=U[:,None,:2]-p[None,:,:]*U[:,None,2:]
        return (N*delta).sum(2)/np.maximum(1.e-7,np.linalg.norm(delta,axis=2))
    w=np.minimum(L/103.,3.7)**.67
    axis=np.argmin(abs(error(prior)),axis=0)
    col=np.arange(len(w))
    q=prior.copy()
    for step in (.039,.022,.009,.004,.002):
        good=np.abs(error(q)[axis,col])<5.*step
        def fun(y):
            return np.r_[(y-prior)/[3.,1.66,.96,72.],(error(y)[axis,col]*w/step)[good]]
        q=least_squares(fun,q,loss='cauchy',x_scale='jac',max_nfev=24).x
    return q

def rail(data,landmarks,frames,verbose=False):
    knots=sorted(data)
    priors=[[-30.3,-8.37,.24,554.],[-26.,-8.18,.28,554.],[-21.4,-8.42,.3,554.]]
    start=np.array([[*q[:3],D,X,Y,q[3]] for q,(D,X,Y) in zip(priors,[(53.54,674.,373.),(53.82,708.,377.),(54.58,745.,373.)])])
    fit=np.array([axes(frames[n-knots[0]],np.array(p)) for n,p in zip(knots,priors)])
    start[:,[0,1,2,6]]=np.array(priors)*.38+fit*.62
    prior=start.copy()
    x0=np.array([1./np.linalg.norm(ground(start[0],*p[0],z=p[3] if p[3] is not None else 1.)-camera(start[0])[0]) for p in CONTROL])
    pixels=np.array([p[:3] for p in CONTROL])
    survey=[]
    for n in knots:
        ties=data[n][1]
        X=np.array([match(k,landmarks) for k in ties])
        Y=np.array(list(ties.values()))
        W=np.array([3.8 if k in ('sealR','sealL','badge') else 8.9 if k in ('pinL','pinR','codeL','codeR') else 23. for k in ties])
        survey.append((X,Y,W))
    def unpack(v):
        a=v[:21].reshape((3,7))
        depth=v[21:].clip(.001)
        e,d,r,u,f=camera(a[0])
        x,y=pixels[:,0].T
        rays=d+np.outer(x-480.,r)/(.96*f)+np.outer(173.-y,u)/(.96*f)
        P=e+rays/(np.linalg.norm(rays,axis=1)*depth)[:,None]
        return a,P
    def cost(v):
        qs,P=unpack(v)
        loss=[(qs-prior)/[.44,.268,.157,2.5,25.,19.,10.]]
        loss.append(np.diff(qs[:,6])/.91)
        for j,(q,(X,Y,W)) in enumerate(zip(qs,survey)):
            loss.append((project(q,X)-Y)/W[:,None])
            if j:loss.append(((project(q,P)-[0.,56.])/2.-pixels[:,j])/[1.15,1.29])
        loss.append(np.array([(p[2]-obs[3])/.37 for p,obs in zip(P,CONTROL) if obs[3] is not None]))
        loss.append(np.array([(P[0,2]-P[1,2])/.115,(P[1,1]-P[0,1])/.44,
                              (P[2,0]-P[1,0])/.26,(P[2,1]-P[1,1])/.26]))
        loss.append((v[21:]-x0)/.031)
        return np.concatenate([np.ravel(e) for e in loss])
    solution=least_squares(cost,np.r_[start.ravel(),x0],loss='soft_l1',f_scale=1.55,x_scale='jac',max_nfev=62)
    q,P=unpack(solution.x)
    if verbose:
        print('manhattan',fit.round(3))
        print('camera',q.round(2))
        print('eyes',np.stack([camera(y)[0] for y in q]).round(2))
        print('landmarks',P.round(2))
    return CubicSpline(knots,q)(np.arange(knots[0],knots[-1]+1))

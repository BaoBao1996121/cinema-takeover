"""One measured four-seat arrangement, solved against the three cabin angles.

Coordinates and uncertainty in this file are authored, not estimated depth.
All pins refer to empty hardware or character centres on the 1920x692 gate.
The output is independent of the face-fitting and texture pipeline.
"""
import numpy as np
from scipy.optimize import least_squares
from pathlib import Path
import json
from proof import BASE
SEAT={1:[0.,0.,0.],2:[104.495,.013,-.18],3:[-75.672,-.79,-.37],4:[-179.95,-.79,-.34]}
# azimuth, elevation, roll, distance, px per cm at pivot, x and y of pivot.
PRIORS={
39:([-.138,3.,.066,1132.,6.234,871.91,217.5],[1.6,2.,.21,137.,.054,2.3,2.5]),
42:([-17.75,6.16,1.415,591.6,15.7946,802.87,305.21],[1.,1.,.2,72.,.125,4.,5.]),
43:([-67.1,2.78,1.,298.,11.938,1253.,291.],[5.,3.,.65,123.,.285,13.,17.]),
46:([68.,.1,-.24,242.,11.31,805.,315.8],[3.4,2.,.5,117.,.32,10.,12.])}
# k -> (seat, point relative to this seat, gate x,y, uncertainty in pixels).
front=[]
for item in ((1,872,126,242),(2,1514,124,240),(3,404,132,248)):
    i,x,y,z=item
    for s in (-1,1):
        front.extend([(i,[s*19.34,14.,-18.8],x+s*119,y,3.1),
                      (i,[s*19.34,-4.71,-18.8],x+s*119,z,3.6)])
front.extend([(1,[-31.57,-7.95,-15.25],678,260,4.1),(1,[31.57,-7.95,-15.25],1063,260,4.1),
              (1,[23.014,-19.83,13.11],1023,347,4.7),(3,[0.,-26.,18.9],357,397,25.),
              (2,[0.,-26.,18.9],1594,389,26.),(1,[0.,-26.,18.9],871,387,6.3)])
cam42=[(1,[-19.34,14.,-18.74],447,61,9),(1,[19.34,14.,-18.74],1015,64,9),
       (1,[-19.34,-4.7,-18.74],447,350,12),(1,[19.34,-4.7,-18.74],1012,348,12),
       (1,[-31.54,-7.73,-15.2],228,395,8.6),(1,[31.54,-7.73,-15.2],1159,389,8.6),
       (1,[-23.41,-8.15,1.1],448,431,10.),(1,[23.41,-8.15,1.1],1137,426,10.)]
cam43=[(2,[-19.34,14.,-18.74],939,132,11.),(2,[-19.34,-4.71,-18.8],942,350,10.),
       (2,[-31.62,-7.73,-15.2],824,400,10.),(2,[-23.51,-8.06,-15.02],931,395,14.),
       (2,[-23.412,-8.158,.59],1101,403,11.),(2,[-23.2,-23.326,16.557],1294,557,21.),
       (2,[0.,-26.,18.91],1453,593,20.),(2,[-6.2,0.,-.832],1200,289,18.),
       (1,[3.,2.61,-3.94],504,241,30.),(1,[14.,-16.,28.38],886,631,68.),
       (1,[-19.34,14.,-19.8],76,81,41.)]
cam46=[(1,[19.34,14.,-18.74],1083,138,12.),(1,[19.34,-4.71,-18.74],1066,367,12.),
       (1,[19.34,14.,-25.4],1148,126,13.),(1,[31.62,-7.73,-15.2],1264,417,9.),
       (1,[23.51,-8.06,-15.02],1172,412,11.),(1,[23.41,-8.158,.59],937,417,13.),
       (1,[23.23,-21.,16.53],757,579,14.),(1,[.0,-12.5,29.12],500,468,29.),
       (2,[-5.,1.,-1.99],1674,229,36.),(2,[-.9,2.,-9.2],1740,199,68.),
       (3,[-4.,1.43,-2.832],584,242,22.),(4,[.5,2.,-5.],328,242,23.)]
PINS={39:front,42:cam42,43:cam43,46:cam46}
def basis(cam):
    az,el,bank=np.radians(cam[:3])
    v=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)])
    r=np.array([np.cos(az),0.,-np.sin(az)])
    u=np.cross(v,r)
    return np.array([r*np.cos(bank)+u*np.sin(bank),-r*np.sin(bank)+u*np.cos(bank),v])
def projected(cam,v):
    q=np.asarray(v)@basis(cam).T
    return cam[5:]+q[...,:2]*[cam[4],-cam[4]]/(1.-q[...,2:3]/cam[3])
def survey(k,pins):
    main=2 if k==43 else 1
    pivot=SEAT[main]
    xyz=np.array([np.array(p)+SEAT[i] for i,p,_,_,_ in pins])-pivot
    obs=np.array([[x,y] for _,_,x,y,_ in pins])
    sigma=np.array([s for *_,s in pins])
    prior,typ=PRIORS[k]
    def err(q):
        residual=projected(q,xyz)-obs
        return np.r_[((q-prior)/typ).ravel(),(residual/sigma[:,None]).ravel()]
    fit=least_squares(err,prior,loss='soft_l1',f_scale=1.62,x_scale='jac',bounds=([-88.,-16.,-7.,135.,3.,0.,30.],[88.,16.,7.,1550.,22.,1920.,650.]))
    pred=projected(fit.x,xyz)
    diff=np.linalg.norm(pred-obs,axis=1)
    print(k,fit.x.round(2),'mean/p90',round(float(diff.mean()),2),round(float(np.percentile(diff,90)),2))
    if k in [43,46]:print(' xy',np.int32(np.round(pred)).tolist())
    return dict(primary=main,camera=fit.x.tolist(),count=len(diff),mean_px=float(diff.mean()),p90_px=float(np.percentile(diff,90)),
                marks=[dict(point=t.tolist(),reference=o.tolist(),estimate=e.tolist(),sigma=s) for t,o,e,s in zip(xyz,obs,pred,sigma)])
def main():
    cams={k:survey(k,b) for k,b in PINS.items()}
    for j,k,dx,dy,scale in [(44,46,-1.24,-43.50,1.012),(45,43,-15.3,15.18,.987)]:
        c=np.array(cams[k]['camera'])
        c[5:]+=[dx,dy];c[4]*=scale
        cams[j]=dict(primary=cams[k]['primary'],camera=c.tolist(),copied_from=k)
    out={'unit':'centimetres, right handed Y up +Z towards the front of the occupants',
         'sensors':'approximate active gate, 1920x692 px. Pins participate in fit, not held out.',
         'seats':SEAT,'cameras':cams}
    (BASE/'evidence'/'cabin.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

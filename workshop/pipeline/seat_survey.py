"""Three-camera seating block. Survey points in the 1920 × 692 gate.
The head is allowed to articulate independently of the static chair and suit.
Coordinates are approximate centimetres, as for the facial rig.
"""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from pathlib import Path
import sys,json
from proof import BASE
from facial import ART,CASES,mat,pose
N=[29791,29995,30195]
F=np.load(ART/'fit.npz')
survey={
# xyz initial, per-axis sigma, image L/R tuples in each reference.
'pad_top':([19.75,14.0,-17.8],[1.35,2.,1.9],[(753,126,991,126),(447,61,1015,64),(0,0,1063,141)]),
'pad_bottom':([19.75,-5.55,-17.6],[1.35,1.,1.9],[(753,242,991,242),(447,350,1012,348),(0,0,1063,367)]),
'pad_rear':([19.84,14.,-25.35],[1.4,2.,2.7],[(752,123,991,123),(405,45,969,45),(0,0,1148,126)]),
'outer_pin':([31.5,-7.66,-14.8],[1.6,.8,2.5],[(680,261,1061,261),(228,395,1159,389),(0,0,1264,417)]),
'grip_pin':([24.,-7.65,-14.73],[1.,.8,2.5],[(721,258,1019,258),(368,391,1032,381),(0,0,1172,412)]),
'grip_kink':([23.5,-8.1,1.],[1.,1.3,3.5],[(727,269,1016,269),(448,431,1137,426),(0,0,937,417)]),
'grip_knee':([23.5,-21.,16.5],[1.,1.,3.4],[(727,354,1016,354),(494,666,1208,658),(0,0,754,573)]),
'suit_rise':([12.,1.1,-10.4],[1.6,2.,5.],[(799,202,0,0),(574,276,0,0),(0,0,962,298)]),
'throat':([0,-11.4,3.8],[.1,1.8,2.7],[(0,0,0,0),(826,516,0,0),(779,449,0,0)]),
'suit_wing':([16.77,-10.5,3.5],[2.1,2.4,4.],[(764,281,980,281),(557,473,1078,473),(0,0,944,467)]),
'plate':([13.4,-14.7,7.2],[2.,2.2,4.],[(0,0,968,305),(0,0,1050,528),(0,0,830,486)]),
'roses':([0,-12.,28.],[.5,3.6,7.6],[(0,0,0,0),(0,0,0,0),(0,0,0,0)])}
initial=np.array([[.1,2.,0.,.0038,6.33,871,211],[-17.,.32,-.65,.0057,16.7,803,313],[55.,1.4,0.,.0044,11.71,797,314]])
sigma=np.array([[4.,6.,1.,.002, .28,8,8],[9.,6.,1.,.0035,.94,13,16],[11.,6.,2.,.0035,.81,16,15]])
def basis(cam):
    az,el,bank=np.radians(cam[:3])
    v=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)])
    r=np.array([np.cos(az),0.,-np.sin(az)])
    u=np.cross(v,r)
    return np.array([r*np.cos(bank)+u*np.sin(bank),-r*np.sin(bank)+u*np.cos(bank),v])
def projected(cam,v):
    q=np.asarray(v)@basis(cam).T
    return cam[5:]+q[...,:2]*[cam[4],-cam[4]]/(1.-q[...,2:3]*cam[3])
def block():
    pp=np.array([x[0] for x in survey.values()])
    sig=np.array([x[1] for x in survey.values()])
    obs=np.array([x[2] for x in survey.values()]).reshape(len(pp),3,2,2).transpose(1,0,2,3)
    def fit(x,details=False):
        cams=x[:21].reshape(-1,7)
        pts=x[21:].reshape(-1,3)
        extra=np.r_[(pts[0,[0,2]]-pts[1,[0,2]])/.12,(pts[0,:2]-pts[2,:2])/.12,(pts[3,1:]-pts[4,1:])/.22,
                       (pts[4,0]-pts[5,0])/.3,(pts[5,0]-pts[6,0])/.27]
        errs=[((cams-initial)/sigma).ravel(),((pts-pp)/sig).ravel(),extra]
        for i,cam in enumerate(cams):
            xy=projected(cam,pts[:,None,:]*np.array([[-1,1,1],[1,1,1]]))
            err=xy-obs[i]
            dif=err[obs[i,:,:,0]>0]
            if details:print(N[i],'fit ME (px)',np.linalg.norm(dif,axis=1).mean().round(2),'cam',cam.round(4))
            errs.append((dif/(2.9 if i==0 else 7.6)).ravel())
        return np.concatenate(errs)
    x=np.r_[initial.ravel(),pp.ravel()]
    res=least_squares(fit,x,x_scale='jac',loss='soft_l1',f_scale=1.25,max_nfev=200)
    fit(res.x,True)
    for key,v in zip(survey,res.x[21:].reshape(-1,3)):print(key,v.round(2))
    return res.x[:21].reshape(-1,7),res.x[21:].reshape(-1,3)
def head_pose(n,cam):
    x=F['p'+str(n)]
    ax,ay,w=CASES[n]
    px=np.array([4*(ax-.5*w),max(0,min(692-w*4,4*(ay-w*.5)))])+x[4:6]/2
    # Independent translation is needed for each posture. Keep the head
    # scale fixed, and weight the expected location of the upper neck.
    def err(v):
        R=Rotation.from_rotvec(v[:3]).as_matrix()
        est=projected(cam,F['vertices']@R.T+v[3:])
        land=np.load(ART/f'land{n}.npz')['points'][:468,:2]/2
        gap=(est-land-(px-x[4:6]*.5))/cam[4]
        return np.r_[gap.ravel(),np.tile((R@[0,-7.15,-4.12]+v[3:]-[0.,-7.15,-4.12])*[.093,.091,.144],120)]
    M=basis(cam).T@mat(x)
    t=np.r_[Rotation.from_matrix(M).as_rotvec(),0.,0.,0.]
    res=least_squares(err,t,x_scale='jac',loss='soft_l1',f_scale=.22)
    R=Rotation.from_rotvec(res.x[:3])
    print(n,'rot xyz',R.as_euler('xyz',degrees=True).round(2),'trans',res.x[3:].round(3),'neck', (R.apply([0,-7.15,-4.12])+res.x[3:]).round(2),'fit error',np.linalg.norm(err(res.x)[:936].reshape(-1,2),axis=1).mean().round(3))
    M=np.eye(4);M[:3,:3]=R.as_matrix();M[:3,3]=res.x[3:]
    return M
def calibrated():
    from cast_profile import TRACKS
    result={'calibration':{'method':'Anchor pose plus estimated camera angle and distance. Subject to monocular ambiguity.'}}
    for k,recipe in TRACKS.items():
        n=recipe['anchor']
        # Solve translation around the base of the neck at the anchor. The
        # fitted rest shape remains frozen. Profile angles and distance are
        # camera priors, not a measured film-camera transform.
        if 'fixed' in recipe:
            c=np.float64(recipe['fixed'])
        else:
            x=F['p'+str(n)]
            c=np.float64([*recipe['angles'],1./recipe['distance'],x[3]*.5,0.,0.])
            ax,ay,w=CASES[n]
            projected_origin=np.array([4*(ax-.5*w),max(0,min(692-w*4,4*(ay-w*.5)))])+x[4:6]/2
            pivot=np.array([0.,-6.98,-4.132])
            R=basis(c).T@mat(x)
            t=basis(c)@(pivot-R@pivot)
            c[5:]=projected_origin-t[:2]*[c[4],-c[4]]
            c[4]*=(1.-t[2]*c[3])
        M=head_pose(n,c)
        result[str(n)]={'camera':c.tolist(),'basis':basis(c).tolist(),'head':M.tolist()}
    return result
def surveyed():
    cameras,pts=block()
    result={'calibration':{key:v.tolist() for key,v in zip(survey,pts)}}
    for n,cam in zip(N,cameras):
        M=head_pose(n,cam)
        result[str(n)]={'camera':cam.tolist(),'basis':basis(cam).tolist(),'head':M.tolist()}
    return result
if __name__=='__main__':
    from cast_profile import TRACKS,evidence
    result=surveyed() if any('seat' in x for x in TRACKS.values()) else calibrated()
    evidence('camera').write_text(json.dumps(result,indent=2)+'\n')

"""Fit a metric proxy against surveyed landmarks. Focal unit is pixels per 1,000 px gate.
The film-absolute clock uses 24 frames per second. All observations on a 1920x804 gate.
This is offline analysis, not a per-frame camera dependency.
"""
from __future__ import annotations
import numpy as np
import os,sys,math,json
from pathlib import Path
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d
from threadpoolctl import threadpool_limits
from proof import BASE,CACHE
ROOT=BASE/'evidence'
ROOT.mkdir(exist_ok=True,parents=True)
def camera(x):
    az,el,roll=np.radians(x[:3])
    D,h,v,f=x[3:]
    d=np.array([-np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)])
    r=np.array([np.cos(az),np.sin(az),0])
    u=np.cross(r,d)
    r,u=r*np.cos(roll)+u*np.sin(roll),u*np.cos(roll)-r*np.sin(roll)
    e=-D*(d+(h-960)*r/(f*1.92)-(v-402)*u/(f*1.92))
    return e,d,r,u,f
def project(x,p):
    e,d,r,u,f=camera(x)
    q=np.asarray(p)-e
    return (q@np.stack([r,-u]).T)/(q@d)[...,None]*f*1.92+[960,402]
# Half-extents of the local lift. Left and right use the same dimensions.
# The starting scale uses the pre-existing 38.5 m wide proxy; metric scale is an assumption.
stock={
 'badge':(0,-15.56,-1.05),
 'seal':(17.6,-16.66,2.2),
 'ledge':(19.26,-16.65,-4.13),
 'outer':(19.26,-16.66,3.31),
 'window':(3.91,-16,1.225),
 'roof':(8.02,-15.27,4.71),
 'sill':(8.4,-16,-2.64),
 'lamp':(8.61,-16.,1.34),
 'cap':(13,-14.02,6.15),
 'jet':(18.03,-14,-4.75),
 'jetI':(15.86,-14,-4.75),
 'rear':(18.03,14,-4.75),
 'rearI':(15.86,14,-4.75),
 'cross':(0,-10.8,-9.35),
 'wing':(4.55,-10.8,-9.35),
 'side':(12.4,-2.7,-9.35),
 'sideB':(12.4,2.7,-9.35),
 'tail':(0,10.8,-9.35),
 'heart':(0,0,-9.45),
 'botmark':(8.1,-8.85,-7.55),
 'deck':(0,0,5.45)
}
def pts(pairs):
    result={}
    for name,ls in pairs.items():
        if ls is None:continue
        if len(ls)==2:result[name]=ls
        else:
            assert len(ls)==4
            if ls[0]!=None:result[name+'L']=ls[:2]
            if ls[2]!=None:result[name+'R']=ls[2:]
    return result
def match(name,values):
    if name[-1] in ('L','R'):
        p=np.array(values[name[:-1]],float)
        if name[-1]=='L':p[0]*=-1
        return p
    return values[name]
# Hand observations are independent between frames. No images are composited in this fit.
marks={
 28045:pts(dict(jet=[862,330,1077,360], jetI=[874,334,1066,366],rear=[846,455,1049,492],rearI=[858,458,1038,491],
                cross=[966,362],heart=[958,418],tail=[951,471],side=[878,394,1031,414],sideB=[876,420,1027,445],
                botmarkR=[1015,380],lamp=[920,318,1019,333],outer=[857,302,1080,331])),
 28052:pts(dict(jet=[811,330,1097,325],jetI=[828,335,1081,330],rear=[817,496,1090,491],rearI=[834,497,1074,496],
                cross=[956,354],heart=[955,422],tail=[953,490],side=[854,404,1051,403],sideB=[858,445,1046,443],
                botmarkR=[1021,362],lamp=[889,298,1019,298],outer=[808,288,1100,283],window=[923,299,985,298])),
 28068:pts(dict(seal=[666,277,1148,163],outer=[651,265,1168,145],jet=[648,356,1173,240],jetI=[682,363,1142,268],
                rear=[775,577,1221,492],rearI=[796,575,1205,485],cross=[915,372],wing=[843,387,986,357],
                heart=[954,475],tail=[981,565],side=[778,484,1129,427],sideB=[798,524,1134,469],
                botmarkR=[1041,341],lamp=[787,260,1017,206],window=[841,245,961,220],badge=[898,253],sill=[782,298,1018,238])),
 28077:pts(dict(seal=[581,269,1201,120],outer=[561,251,1226,87],jet=[565,383,1233,237],jetI=[607,388,1198,260],
                rear=[760,581,1292,499],rearI=[793,578,1262,505],cross=[893,409],wing=[804,428,984,395],
                heart=[958,501],tail=[1006,589],side=[740,525,1165,448],sideB=[761,562,1172,502],
                botmarkR=[1053,363],lamp=[728,249,1022,176],window=[797,232,946,198],badge=[872,247],sill=[726,296,1021,232])),
 28085:pts(dict(seal=[536,270,1230,110],ledge=[480,380,1286,217],outer=[506,248,1258,72],window=[780,232,932,203],
                badge=[856,255],sill=[697,311,1020,249],jet=[525,405,1271,262],jetI=[565,411,1222,285],rearR=[1324,502],
                cross=[884,445],wing=[785,463,984,431],sideL=[719,551],sideBR=[1190,507],heart=[953,527],tail=[1016,599],
                lamp=[696,248,1029,179],botmarkR=[1066,389],cap=[668,214,1157,95])),
 28099:pts(dict(seal=[480,272,1266,129],ledge=[425,400,1329,283],outer=[452,247,1306,77],window=[744,247,926,212],
                badge=[836,278],sill=[656,342,1020,290],jet=[476,423,1305,314],jetI=[523,433,1254,337],rearR=[1357,491],
                cross=[876,494],wing=[763,503,979,481],sideL=[700,558],sideBR=[1197,531],heart=[950,545],tail=[996,586],
                lamp=[656,262,1030,195],botmarkR=[1075,427],cap=[625,191,1187,76])),
 28119:pts(dict(seal=[435,281,1297,166],ledge=[389,429,1356,365],outer=[403,249,1347,117],window=[722,264,909,242],
                badge=[816,310],roof=[642,218,1020,157],sill=[624,373,1019,338],jet=[444,446,1336,384],
                jetI=[498,447,1278,393],rearR=[1385,482],cross=[861,548],wing=[741,547,978,533],
                sideL=[690,561],sideBR=[1221,542],lamp=[620,278,1030,229],cap=[590,178,1204,76])),
 28126:pts(dict(seal=[429,284,1301,176],ledge=[383,433,1367,374],outer=[397,250,1350,123],window=[715,268,909,246],
                badge=[814,316],roof=[646,214,1019,156],sill=[623,376,1018,344],jet=[440,449,1337,397],
                jetI=[490,450,1278,407],rearR=[1386,476],cross=[858,551],wing=[740,550,976,541],sideL=[686,562],
                sideBR=[1224,550],lamp=[615,278,1028,233],cap=[586,176,1204,77])),
}
init={
 28045:[-5,64,4,219,960,398,680],28052:[1,62,0,166,952,396,680],
 28068:[12,46,0,102,948,380,680],28077:[16,35,-1,83,964,381,680],
 28085:[18,26,-1,74,964,384,680],28099:[20,17,-1,66,965,376,680],28119:[21,10,0,63,968,367,680],28126:[21,10,0,62,957,364,665]}
def solve(marks,init,prior=stock):
    obs=list(marks)
    coords=np.array([prior[k] for k in prior],dtype=float)
    rng=np.repeat(np.array([[.48,.7,.57]]),len(coords),axis=0)
    rng[coords[:,0]==0,0]=1e-4
    rng[list(prior).index('outer'),0]=.025
    rng[list(prior).index('window'),0]=.10
    rng[list(prior).index('jet'),0]=.18
    rng[list(prior).index('side')]=[1.1,1.2,.48]
    rng[list(prior).index('sideB')]=[1.1,1.2,.48]
    def unpack(x):
        return x[:len(obs)*7].reshape(len(obs),7),dict(zip(prior,(coords+x[len(obs)*7:].reshape(-1,3)*rng)))
    def residual(x):
        cameras,values=unpack(x)
        out=[]
        for n,c in zip(obs,cameras):
            v=marks[n]
            p=np.array([match(k,values) for k in v])
            out.extend(((project(c,p)-np.array(list(v.values())))/4).ravel())
        out.extend(x[len(obs)*7:])
        out.extend((cameras[:,6]-680.)/60.)
        out.extend(np.diff(cameras[:,6])/9.)
        for a,b in [('jet','jetI'),('rear','rearI'),('wing','cross'),('ledge','outer')]:
            out.extend((values[a][1:]-values[b][1:])/(np.array([.05,.05]) if a!='ledge' else [.05,500.]))
        for a,b in [('jet','rear'),('jetI','rearI'),('cross','tail'),('side','sideB')]:
            out.extend((values[a]-values[b]*[1,-1,1])/.07)
        return out
    start=np.r_[np.array([init[k] for k in obs]).ravel(),np.zeros(coords.size)]
    with threadpool_limits(limits=1):
        res=least_squares(residual,start,loss='soft_l1',f_scale=1.5,x_scale='jac',max_nfev=80,ftol=1e-7)
    poses,landmarks=unpack(res.x)
    print('fit',res.nfev,round(res.cost,3))
    for n,c in zip(obs,poses):
        v=marks[n]
        err=np.linalg.norm(project(c,[match(k,landmarks) for k in v])-np.array(list(v.values())),axis=1)
        print(n,c.round(2),'mean',round(err.mean(),1),'median',round(np.median(err),1),'high:',[(k,round(float(t),1)) for k,t in zip(v,err) if t>10])
    return dict(zip(obs,poses)),landmarks
if __name__=='__main__':
    cameras,landmarks=solve(marks,init)
    print('shape prior vs fit')
    for k,p in landmarks.items():print(k,*p.round(3))
    result={'landmarks':landmarks,'key_poses':cameras,'measurements':marks}
    (ROOT/'lift07.json').write_text(json.dumps(result,default=lambda x:x.tolist(),indent=1),'utf8')

"""Height of the topmost seated trouser surface in the rider's cm frame."""
import numpy as np

def heightmap(path,grid=12):
    with np.load(path) as src:
        vertices=src['vertices'][:,:3]
        triangles=vertices[src['triangles']]
    triangles=triangles[(triangles[:,:,1].max(1)>-66)&(triangles[:,:,2].max(1)>-4.)]
    height=np.full((62*grid,64*grid),-200.,'f')
    for t in range(0,len(triangles),1024):
        trip=triangles[t:t+1024]
        xx=(trip[:,:,0]+32)*grid
        zz=(trip[:,:,2]+4)*grid
        x0=np.ceil(xx.min(1)).astype('i').clip(0,height.shape[1]-1)
        z0=np.ceil(zz.min(1)).astype('i').clip(0,height.shape[0]-1)
        nx=(np.floor(xx.max(1)).astype('i').clip(0,height.shape[1]-1)-x0+1).clip(0)
        nz=(np.floor(zz.max(1)).astype('i').clip(0,height.shape[0]-1)-z0+1).clip(0)
        count=nx*nz
        aux=np.repeat(np.arange(len(trip)),count)
        if len(aux)==0:continue
        seq=np.arange(len(aux))-(count.cumsum()-count)[aux]
        x=x0[aux]+seq%nx[aux]
        z=z0[aux]+seq//nx[aux]
        ha=xx[:,1]-xx[:,0]
        va=zz[:,1]-zz[:,0]
        hb=xx[:,2]-xx[:,0]
        vb=zz[:,2]-zz[:,0]
        det=ha*vb-hb*va
        inv=np.divide(1,det,out=np.full_like(det,np.nan),where=np.abs(det)>1.e-6)[aux]
        dx=x-xx[aux,0]
        dz=z-zz[aux,0]
        a=(dx*vb[aux]-dz*hb[aux])*inv
        b=(dz*ha[aux]-dx*va[aux])*inv
        good=(a>=0)&(b>=0)&(a+b<=1)
        y=trip[:,0,1]
        alt=y[aux]+(trip[:,1,1]-y)[aux]*a+(trip[:,2,1]-y)[aux]*b
        np.maximum.at(height,(z[good],x[good]),alt[good])
    def distance(points):
        X,Y,Z=points.T
        x=np.int32(np.rint((X+32)*grid))
        z=np.int32(np.rint((Z+4)*grid))
        good=(x>=0)&(x<height.shape[1])&(z>=0)&(z<height.shape[0])
        return Y[good]-height[z[good],x[good]]
    return distance

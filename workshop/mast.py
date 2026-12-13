"""Vertical guide groups. Project measurements into world XY once, then keep
them in that location as the user changes direction, lens or elevation.
"""
import numpy as np
def cables():
    tubes=[]
    def wire(x,y,r,color=0,n=10):
        tubes.append((x,y,r,n,color))
    for x in (-13.83,13.83):
        for y in (-10.085,10.085):
            wire(x,y,.278,1,20)
            wire(x+.45,y-.046,.071,3)
            wire(x-.431,y+.146,.039,3)
    # The large left bundle is at a much greater range than the four bores.
    # Percentage weights below are world-space radii, independent of resolution.
    for x,y,r,t in [(-361,201,4.86,0),(-383,236,1.61,0),(-371,248,4.77,0),
                    (-365,251,1.17,1),(-355,253,3.04,0),(-340,283,3.21,0),
                    (-357,245,.57,3),(-368,242,.41,3),(-390,209,1.05,2),
                    (-368,220,.46,2),(-373,226,.42,1),(-290,297,.45,3),
                    (-290,303,.68,2),(-242,269,1.12,0),(-210,240,.21,2)]:
        wire(x,y,r,t,18)
    for s in (-1,1):
        wire(13.83*s-2.,-10.085,.036,3)
        wire(13.83*s+2.,10.085,.061,2)
        wire(13.83*s+2.3,10.085,.022,2)
        wire(13.83*s+6.4,26,.086,3)
        for k in range(8):
            wire(s*(108.6+k*3.17),181.+k,1.01 if k%3==0 else .144,k%3)
        for x in [123,128,144,153,168,173]:
            wire(s*(x+153.),-12.,(3 if x%4==0 else .56),x%4)
    for x,y,r,k in [(28.6,83,.77,0),(29.7,83,.31,0),(27.6,83,.078,3),
                    (44,81,.069,2),(46.2,81,.12,2),(53.1,84,.114,3),(54.7,84,.25,1),
                    (-23.2,161,.091,2),(-23.8,161,.04,2),(-87.5,91,.48,0),
                    (-91.3,91,.12,2),(-80.5,91,.08,2),(-48.9,32,.066,3)]:
        wire(x,y,r,k)
    return build(tubes)
def build(tubes):
    data=[]
    colors=[(.173,.232,.263),(.387,.407,.403),(.438,.45,.458),(.284,.20,.183)]
    for x,y,r,n,m in tubes:
        v=np.zeros((2,n+1,12),dtype='f')
        uv=2*np.pi*np.arange(n+1)/n
        v[:,:,3:5]=np.c_[np.cos(uv),np.sin(uv)]
        v[:,:,:2]=[x,y]+v[:,:,3:5]*r
        v[:,:,2]=np.array([-8100.,10800.])[:,None]
        v[:,:,6:9]=colors[m]
        v[:,:,9]=10
        v[:,:,10]=r
        v[:,:,11]=np.arange(n+1)/n
        data.append(np.stack([v[0,:-1],v[0,1:],v[1,1:],v[0,:-1],v[1,1:],v[1,:-1]],1).reshape(-1,12))
    return np.concatenate(data)

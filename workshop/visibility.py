"""Conservative visibility for the eye and each shadow projection independently.
Animated buffers with unknown bounds always pass. Never cull shadow casters by
the eye frustum. The original order of the draw list is preserved.
"""
import math
import numpy as np

class Bounds:
    def __init__(self,stack):
        self.stack=stack
        boxes=[]
        for obj,p,a,_,age,R in stack:
            if age!=0. or obj.radius is None:
                boxes.append((0.,0.,0.,1.e10))
                continue
            x,y,z=obj.centre
            if R is not None:
                x,y,z=R@obj.centre
            elif a:
                c=math.cos(a);s=math.sin(a)
                x,y=c*x-s*y,s*x+c*y
            boxes.append((p[0]+x,p[1]+y,p[2]+z,obj.radius))
        boxes=np.asarray(boxes,dtype=np.float64).reshape(-1,4)
        self.xyz=boxes[:,:3].copy()
        self.radius=boxes[:,3:]+.35
    def select(self,project,mask=None):
        p=project[3]
        planes=np.vstack((p+project[:3],p-project[:3]))
        distance=self.xyz@planes[:,:3].T+planes[:,3]
        inside=(distance>=-self.radius*np.linalg.norm(planes[:,:3],axis=1)).all(axis=1)
        if mask is not None:inside&=mask
        return [self.stack[i] for i in np.flatnonzero(inside)]

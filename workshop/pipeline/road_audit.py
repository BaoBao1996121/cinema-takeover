"""Batch collision check: swept oriented vehicle and torso envelopes at
every edit frame, against each other and a raster of the actual deck.
The optional previews report closest clearance, not a claim about fingers,
airborne shoe tips or wheel treads.
"""
from pathlib import Path
import numpy as np, cv2
from convoy import Fleet,ROAD,FOLDER
ZONE=np.array([-60.,-70.])
PPM=36
def world(names,height):
    board=np.zeros((104*PPM,120*PPM),'u1')
    for key in names:
        with np.load(FOLDER/(key+'.npz')) as data:
            a=data['verts'].reshape(-1,3,12)
        pts=a[:,:,:3]
        lo=pts.min(axis=1);hi=pts.max(axis=1)
        mask=(hi[:,2]>ROAD+.066)&(lo[:,2]<ROAD+height)&(a[:,0,9]!=29)&(a[:,0,9]!=24)&(hi[:,1]>ZONE[1])&(lo[:,1]<34.)
        pix=np.rint((pts[mask,:,:2]-ZONE)*PPM).astype('i')
        # A vertical wall can project to a single line so rasterize edges as well.
        for p in pix:cv2.fillConvexPoly(board,p,255)
    return board

def extents(f):
    bounds={}
    for key in f.indices:
        a=np.load(FOLDER/('road_'+key+'.npz'))['verts'][:,:2]
        if key.startswith('walk'):
            center=np.array([0.,-.039])
            size=np.array([.116,.124])
        else:
            center=.5*(a.min(0)+a.max(0))
            size=.5*(a.max(0)-a.min(0))
        bounds[key]=(center,size)
    C,B=np.array([bounds[p[0]] for p in f.all]).transpose(1,0,2)
    U=f.R[:,:2,:2].transpose(0,2,1)/f.size[:,None,None]
    X=U*B[:,:,None]*f.size[:,None,None]
    delta=np.einsum('nij,nj->ni',f.R[:,:2,:2],C)
    return delta,U,X

def audit(f,full=True,log=True):
    delta,U,X=extents(f)
    starts=f.starts+delta
    half=np.linalg.norm(X,axis=2)
    widths=np.einsum('ijk,nmk->injm',U,X)
    rad=np.abs(widths).sum(3)+half[:,None,:]
    T=np.arange(75)/24.
    P=starts[None,:,:]+T[:,None,None]*f.velocity
    diff=P[:,:,None,:]-P[:,None,:,:]
    span=np.abs(np.einsum('tijl,ikl->tijk',diff,U))-rad[None,:,:,:]
    gap=span.max(3)
    gap=np.maximum(gap,gap.transpose(0,2,1))
    minimum=gap.min(0)
    pairs={}
    for i,j in zip(*np.where(np.triu(minimum<.007,1))):
        t=int(gap[:,i,j].argmin())
        pairs[(int(i),int(j))]=[t,round(float(minimum[i,j]),4)]
        if log:print('pair',i,f.all[i][:5],j,f.all[j][:5],pairs[(i,j)])
    walls={}
    if full:
        for pedestrian in (False,True):
            selected=np.array([p[0].startswith('walk')==pedestrian for p in f.all])
            for name,mask in [('busy',selected),('clear',selected & f.both)]:
                if not mask.any():continue
                height=.624 if pedestrian else 1.231
                board=world(['rustica','service','horizon','dock','tower',name],height)
                for i in np.where(mask)[0]:
                    # Convex hull of start and end covers the continuous
                    # translation (the heading is fixed within the shot).
                    sweep=P[[0,-1],i][:,None,:]+np.array([[1,1],[-1,1],[-1,-1],[1,-1]])@X[i]
                    poly=cv2.convexHull(np.rint((sweep.reshape(-1,2)-ZONE)*PPM).astype('i'))
                    x,y,w,h=cv2.boundingRect(poly)
                    core=np.zeros((h,w),'u1')
                    cv2.fillConvexPoly(core,poly-np.int32((x,y)),255)
                    if x<0 or y<0 or y+h>len(board) or x+w>board.shape[1]:continue
                    overlap=np.column_stack(np.where(core & board[y:y+h,x:x+w]))
                    if not len(overlap):continue
                    pts=ZONE+(overlap[:,::-1]+[x,y])/PPM
                    walls[i,name]=(pts.min(0).round(2).tolist(),pts.max(0).round(2).tolist(),len(pts))
                    if log:print('object',i,name,f.all[i][:5],walls[i,name])
    return pairs,walls


def relocate(f):
    # Search at sub-footstep resolution. Moving the start by a small
    # translation preserves both the recovered speed and the walk cycle.
    delta,U,X=extents(f)
    grid=np.mgrid[-62:63,-62:63].reshape(2,-1).T*.127
    order=np.argsort(np.sum(grid**2,axis=1),kind='stable')
    grid=grid[order]
    T=np.arange(75)[:,None]/24.
    halves=np.linalg.norm(X,axis=2)
    widths=np.einsum('ijk,nmk->injm',U,X)
    envelope=np.abs(widths).sum(3)+halves[:,None,:]
    decks={}
    for key in ['busy','clear']:
        for foot in ([False,True] if key=='busy' else [False]):
            decks[key,foot]=world(['rustica','service','horizon','dock','tower',key],.659 if foot else 1.286)
    settled=[]
    offsets={}
    for i,p in enumerate(f.all):
        foot=p[0].startswith('walk')
        start=f.starts[i]+delta[i]
        span=T*f.velocity[i]
        hull=start+span[[0,-1],None,:]+np.array([[1,1],[-1,1],[-1,-1],[1,-1]])@X[i]
        poly=cv2.convexHull(np.rint((hull.reshape(-1,2)-ZONE)*PPM).astype('i'))
        x,y,w,h=cv2.boundingRect(poly)
        core=np.zeros((h+4,w+4),'u1')
        cv2.fillConvexPoly(core,poly-np.int32((x-2,y-2)),255)
        core=cv2.dilate(core,np.ones((5,5),'u1'))
        keys=['busy','clear'] if f.both[i] else ['busy']
        previous=np.asarray(settled,int)
        prev=(f.starts+delta)[previous][None]+T[:,None]*f.velocity[previous]
        def clear(dx,dy):
            x0=x+int(round(dx*PPM))-2
            y0=y+int(round(dy*PPM))-2
            if x0<0 or y0<0 or x0+w+4>120*PPM or y0+h+4>104*PPM:return False
            for name in keys:
                if np.any(core & decks[name,foot][y0:y0+h+4,x0:x0+w+4]):return False
            if not len(previous):return True
            dist=prev-(start+[dx,dy]+span)[:,None]
            e1=np.abs(np.einsum('tnj,kj->tnk',dist,U[i]))-envelope[i,previous]
            e2=np.abs(np.einsum('tnj,nkj->tnk',dist,U[previous]))-envelope[previous,i]
            return np.all(np.maximum(e1.max(2),e2.max(2))>.096)
        for v in grid:
            if clear(*v):
                if np.linalg.norm(v)>1.e-6:
                    f.starts[i]+=v
                    offsets[int(i)]=np.round(v,3).tolist()
                break
        else:raise ValueError(('No adjacent safe staging zone',i,p))
        settled.append(i)
    return offsets
def feet(f):
    # Under the sole the middle .030 of the step has a stable ground
    # height. Test the full landed interval excluding the swing transition.
    samples=[];clearance=[];shanks=[]
    previous={}
    for n in range(28381,28456):
        batches,M=f.matrix(15,n)
        for name,count,offset,stride in batches:
            if not name.startswith('walk'):continue
            ids=np.array(f.indices[name])
            matrix=M[offset:offset+count*stride].reshape(count,stride,4)
            bones=matrix[:,2:].reshape(count,12,3,4)
            for j,sign in enumerate((-1,1)):
                x=sign*.038
                foot=bones[:,4+j*5]
                ankle=foot@[x,.0,.048,1.]
                knee=bones[:,3+j*5]@[x,.0,.167,1.]
                shanks.extend(abs(np.linalg.norm(ankle-knee,axis=-1)-.119*f.size[ids]))
                bottom=foot@[x,-.02,.001,1.]
                toe=foot@[x,-.067,.001,1.]
                clearance.extend(np.minimum(toe[:,2],bottom[:,2])+2.056)
                touch=(bottom[:,2]<-2.046)&(np.abs(foot[:,2,1])<.0001)
                key=(name,j)
                if key in previous:
                    pt,mask=previous[key]
                    keep=mask&touch
                    samples.extend(np.linalg.norm(bottom[keep,:2]-pt[keep,:2],axis=1))
                previous[key]=bottom,touch
    print('poses',len(shanks),'peak shank error (mm)',round(1000*max(shanks),4),
          'planted pairs',len(samples),'peak slip (mm/frame)',round(max(samples)*1000,4),
          'minimum toe clearance (mm)',round(min(clearance)*1000,4))
    if max(samples)>.001 or min(clearance)<-.001 or max(shanks)>.0025:
        raise RuntimeError('Step audit failed')
if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser()
    p.add_argument('--fix',action='store_true')
    opt=p.parse_args()
    if opt.fix:
        f=Fleet(adjust=False)
        before=audit(f,log=False)
        offsets=relocate(f)
        print('initial flags',list(map(len,before)),'offsets',offsets)
        clean=audit(f)
        if any(clean):raise RuntimeError('Review the unresolved instances before publication')
        (FOLDER/'road_offsets.json').write_text(json.dumps({'count':len(f.all),'offsets':offsets},indent=2)+'\n',encoding='utf8')
    f=Fleet()
    pairs,walls=audit(f)
    print(len(f.all),'instances,',len(pairs),'pair flags,',len(walls),'deck flags')
    if pairs or walls:raise SystemExit(1)
    feet(f)

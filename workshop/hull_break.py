"""SEV-09 pressure compartments, in original object coordinates.

Only the separated version uses these meshes. The tracked contact, shadow
pass and shaded pass all consume the same 12 meshes. Each output pair of
triangles has six vertices even for polygons cut through a single corner.
"""
from functools import lru_cache
import numpy as np
from kit import coal,gun,grey,silver
from carriage import Face,slate,aluminium,black,brass,reflected

# Lines of separation run between the guide trucks and adjacent pressure
# bays. The asymmetric fore split follows the rebate beside the service door.
Y=9.416
X=9.784
FORE=-3.054
MID=.186
CROSS=-.172

def clip(faces,axis,x):
    """Clip only straddling faces. Preserve the texture and normal interpolants.

    Some original quads have reversed winding on each of the two triangles.
    Clipping their triangles separately keeps both windings and the original
    diagonal, including on non-planar decals.
    """
    ax=faces[:,:,axis]
    lo=ax.max(1)<=x
    hi=(ax.min(1)>=x)&~lo
    cross=faces[~(lo|hi)].reshape(-1,3,12)
    def half(sign,whole):
        if not len(cross):return whole
        vals=(cross[:,:,axis]-x)*sign
        # Classify triangles by the number of retained vertices. Order each
        # partial triangle so the lone point always comes first.
        ins=vals>=0.
        count=ins.sum(1)
        groups=[whole]
        def pair(q):
            # Bisect the longest edge to avoid collapsing a thin triangle.
            e=q[:,[2,0,1],:3]-q[:,[1,2,0],:3]
            root=(e*e).sum(axis=2).argmax(1)
            a,b,c=(q[np.arange(len(q)),(root+k)%3] for k in range(3))
            m=(b+c)*.5
            return np.stack((a,b,m,a,m,c),axis=1)
        if np.any(count==3):groups.append(pair(cross[count==3]))
        for n in (1,2):
            rows=np.flatnonzero(count==n)
            if not len(rows):continue
            i0=np.argmin(ins[rows],axis=1) if n==2 else np.argmax(ins[rows],axis=1)
            a,b,c=(cross[rows,(i0+k)%3] for k in range(3))
            def meet(v):
                s=((x-a[:,axis])/(v[:,axis]-a[:,axis]))[:,None]
                out=a+(v-a)*s
                out[:,axis]=x
                return out
            p=meet(b)
            q=meet(c)
            if n==1:groups.append(pair(np.stack((a,p,q),axis=1)))
            else:groups.append(np.stack((p,b,c,p,c,q),axis=1))
        # A sub-micrometre sliver can collapse to a single float32 point.
        # Regroup its surviving triangle into a pair without disturbing UVs.
        if len(groups)==1:return whole
        cut=np.concatenate(groups[1:],axis=0)
        tris=cut.reshape(-1,3,12)
        a,b,c=tris[:,:,:3].transpose(1,0,2)
        valid=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.e-8
        mask=valid.reshape(-1,2).all(1)
        single=tris[valid&~np.repeat(mask,2)]
        return np.concatenate((whole,cut[mask],pair(single)),axis=0)
    return half(-1,faces[lo]),half(1,faces[hi])

def partition(vertices):
    f=vertices.reshape(-1,6,12)
    a,m=clip(f,1,-Y)
    m,b=clip(m,1,Y)
    p=[None]*12
    p[1],front=clip(a,0,-X)
    front,p[4]=clip(front,0,X)
    p[2],p[3]=clip(front,0,FORE)
    p[10],back=clip(b,0,-X)
    back,p[7]=clip(back,0,X)
    p[9],p[8]=clip(back,0,MID)
    left,right=clip(m,0,MID)
    p[0],p[11]=clip(left,1,CROSS)
    p[5],p[6]=clip(right,1,CROSS)
    return [a.reshape(-1,12) for a in p]

def section(width,height,seed,scale):
    """A torn double skin backed by corrugated webbing and a service trunk.

    Local u runs along the exposed edge, v is up, d points out of the piece.
    Each break has its own fold directions, exposed insulation and hanging
    lengths. Mesh positions do not depend on time or camera.
    """
    f=Face()
    rng=np.random.default_rng(seed)
    rand=rng.uniform
    w=width*.5;h=height*.5
    zinc=(.39,.392,.355)
    scorched=(.065,.052,.041)
    insulator=(.185,.119,.073)
    # Back wall, inner flanges and staggered ribs in the cavity.
    f.bar(0,0,-.28,width,height,.24,black,34)
    f.bar(0,0,-.16,width*.975,height*.977,.08,coal,34)
    for sign in (-1,1):
        f.bar(sign*(w-.168),0,-.107,.236,height,.257,slate,34)
        f.bar(sign*(w-.14),0,.029,.114,height-.21,.059,grey,30)
        f.bar(0,sign*(h-.18),-.081,width,.306,.292,gun,34)
        f.bar(0,sign*(h-.09),.078,width,.052,.071,zinc,30)
    bays=max(2,round(width/1.65))
    l=(width-.5)/bays
    for i in range(bays):
        x=-w+.25+l*(i+.5)
        f.bar(x,0,-.112,l-.092,height-.72,.119,(gun,coal,scorched)[i%3],33)
        if i:
            f.bar(x-l*.5,0,-.033,.121,height-.43,.24,slate,34)
            f.bar(x-l*.5,0,.106,.227,height-.471,.071,zinc if i%3 else grey,34)
        for k in (-1,1):
            z=k*(h-.365)
            f.bar(x,z,.101,l-.085,.193,.144,slate,34)
            f.skin(x+.334*l,z,.181,.103,.102,zinc,31)
        if i%2:
            z=.485
            f.bar(x,z,-.024,l*.76,h*.66,.146,grey,34)
            f.bar(x,z,.043,l*.65,h*.565,.102,gun,34)
            f.skin(x,z,.098,l*.59,h*.525,slate,33)
        else:
            f.beam((x-.43*l,.36-h,.037),(x+.41*l,h-.42,.064),.099,slate,34,h=.093)
    # Ruptured conduit, with separately bent strands grouped into a loom.
    side=(-1)**seed
    z0=-h*.41
    for i in range(4):
        z=z0+.111*i
        d=.208+.026*(i%2)
        last=.24*w+.051*i
        f.pipe([(-w+.105,z,d),(-.47*w,z,d),(-.22*w,z+.4,d),
            (last,z+.4,d),(last+.236,z+.29,d+.16*scale),
            (last+rand(.23,.69),z+rand(-.55,.22),d+rand(.32,.96)*scale)],.087,(brass,slate,black,aluminium)[i])
        f.pipe([(w-.103,z-.18,d),(.69*w,z-.18,d),(.57*w,z-.224,d+.155),
            (.56*w,z-rand(.34,.84),d+rand(.14,.59)*scale)],.075,(brass,coal,grey,black)[i])
    for x in (-.78*w,-.43*w,.738*w):
        z=z0+.167-(.18 if x>0 else 0)
        f.bar(x,z,.193,.083,.587,.269,gun,34)
        f.bar(x,z,.316,.164,.497,.066,zinc,30)
    # Creased sheets. Offset inner and outer tiers expose the core edge.
    # The crease noise varies slowly along the root and quickly at the tear.
    for s in (-1,1):
        n=max(9,int(width/.285))
        base=np.linspace(-w,w,n+1)
        burst=rand(-.5,.5)*w
        bend=rand(.3,.89)*scale
        grain=rand(-.4,.42,n+1)
        line=np.exp(-((base-burst)/1.49)**2)
        heel=(h-.075)
        depth=rand(.22,.57,n+1)+line*(.66+.34*grain)*scale
        ridge=s*(heel-depth*.46)
        lip=s*(heel-depth)
        apex=(.13+line*bend+grain*.21)*(.89+.22*side*s)
        root=np.stack((base,np.full_like(base,heel*s),np.full_like(base,-.29)),1)
        fold=np.stack((base+.027*grain,ridge,.133+.096*grain),1)
        torn=np.stack((base+.187*grain,lip,.159+apex),1)
        underside=torn-(0,0,.042)
        for j in range(n):
            k=j+1
            f.quad((root[j],root[k],fold[k],fold[j]),insulator if j%5==1 else gun,34)
            f.quad((fold[j],fold[k],torn[k],torn[j]),zinc if j%7==1 else grey,34)
            f.quad((torn[j],torn[k],underside[k],underside[j]),aluminium,30)
            if j%5==2:
                t=torn[j]
                f.beam(t,t+(.19*side,-.42*s,rand(.37,.92)*scale),.103,gun,34,h=.062)
    m=f.mesh()
    m[m[:,9]==0.,9]=34.
    return m

def broken_link():
    """A sheared section of the cross slide still retained by the guide shoe."""
    k=Face("yzx")
    t=Face()
    # The lower diagonal of the shell used to terminate in an open triangle.
    # A flanged return closes this cut and encloses its trussed contact point.
    k.cover(10.935,-4.91,11.379,2.969,4.913,1.704,.44,gun,coal,.245)
    k.cover(10.952,-5.417,11.528,2.676,3.419,.304,.274,aluminium,slate)
    k.bar(10.971,-5.843,11.627,2.35,1.344,.259,slate,30)
    k.grille(11.429,-5.824,11.793,.927,1.158,8)
    k.skin(10.41,-5.787,11.762,.735,1.006,grey,33)
    k.bar(10.975,-4.047,11.624,2.411,.234,.431,slate,34)
    k.beam((11.901,-4.53,11.315),(12.969,-3.977,15.51),.374,grey,34,h=.481)
    for y in (10.09,11.842):
        k.bar(y,-5.11,11.658,.171,4.119,.246,gun,34)
        for z in (-6.75,-6.02,-4.96):
            k.skin(y,z,11.798,.136,.136,silver,31)
    # Inner hollow box member. Its free end has a missing corner, paired
    # exposed runners and a loose folded cable, rather than a perfect cut.
    k.cover(8.633,1.753,13.564,3.831,3.67,3.214,.433,gun,slate,.169)
    k.cover(8.636,1.798,13.674,3.48,3.29,.181,.292,slate,gun)
    k.bar(5.904,1.787,11.682,3.58,2.041,2.017,gun,34)
    k.cover(5.929,1.794,12.733,3.304,1.716,.312,.201,grey,slate)
    k.grille(5.749,1.736,12.759,2.717,1.313,11)
    k.cover(8.594,1.791,13.71,3.221,2.598,.074,.12,grey,slate)
    k.skin(8.662,1.874,13.727,2.869,1.829,gun,33)
    for s in (-1,1):
        k.bar(6.225,1.767+s*1.19,11.691,4.668,.414,2.149,slate,30)
        k.bar(6.288,1.767+s*1.19,12.786,4.467,.14,.127,silver,30)
        k.bar(4.236,1.73+s*.69,12.852,.373,.416,.149,gun,30)
        k.skin(4.237,1.73+s*.69,12.934,.331,.337,aluminium,31)
        k.bar(4.091,1.733+s*.956,11.746,.292,.871,1.813,black,34)
        for i in range(3):
            k.bar(3.907,1.742+s*.917,11.075+i*.626,.152,.698,.331,slate,34)
        k.beam((9.719,-.336,12.441+s*.68),(6.396,.564,11.63+s*.682),.265,grey,34)
    for j in range(3):
        x=11.27+j*.319
        t.pipe([(x,7.1,2.89),(x,5.51,3.39),(x,3.66,3.428),
            (x+.14*j,3.227,2.924),(x+(.49-.21*j),3.096,1.12-.233*j)],.122,(gun,brass,black)[j])
    for y in (7.791,9.414):
        for z in (.741,2.854):
            k.lathe(y,z,[(13.481,.303),(13.707,.233,gun,34),(13.777,.182,aluminium,30),
                       (13.783,.123,grey,30),(13.845,.007,gun,34)],8)
    m=np.vstack((k.mesh(),t.mesh()))
    m[m[:,9]==0.,9]=34.
    return m

@lru_cache(None)
def interiors():
    buckets=[[] for _ in range(12)]
    def add(i,axis,sign,level,begin,end,bottom,top,scale=1.):
        sheet=section(end-begin,top-bottom,i*13+3*axis+int(sign)+15,scale)
        a=sheet.copy()
        for j in (0,3):
            a[:,axis+j]=sheet[:,j+2]*sign
            a[:,1-axis+j]=sheet[:,j]
            a[:,j+2]=sheet[:,j+1]
        a[:,axis]+=level
        a[:,1-axis]+=(begin+end)*.5
        a[:,2]+=(bottom+top)*.5
        buckets[i].append(a)
    link=broken_link()
    for sx in (-1,1):
        for sy in (-1,1):
            pod={(-1,-1):1,(1,-1):4,(-1,1):10,(1,1):7}[sx,sy]
            end={(-1,-1):2,(1,-1):3,(-1,1):9,(1,1):8}[sx,sy]
            side={(-1,-1):0,(1,-1):5,(-1,1):11,(1,1):6}[sx,sy]
            seam=FORE if sy<0 else MID
            def bounds(a,b):return min(a,b),max(a,b)
            buckets[pod].append(reflected(link,sx,sy))
            add(pod,0,-sx,sx*X,*bounds(sy*Y,sy*14.93),-3.38,3.47,1.64)
            add(pod,1,-sy,sy*Y,*bounds(sx*X,sx*14.98),-3.427,3.01,1.15)
            add(end,1,-sy,sy*Y,*bounds(seam,sx*X),-7.63,4.95)
            add(end,0,-sx,seam,*bounds(sy*Y,sy*14.38),-6.63,4.72)
            add(end,0,sx,sx*X,*bounds(sy*Y,sy*13.17),-3.46,3.81,.62)
            add(side,1,sy,sy*Y,*bounds(MID,sx*10.635),-7.527,4.79)
            add(side,0,-sx,MID,*bounds(CROSS,sy*Y),-7.617,4.92)
            add(side,1,-sy,CROSS,*bounds(MID,sx*10.83),-7.67,4.85)
    return [np.vstack(parts) for parts in buckets]

def buckled_end():
    """Folded service rail and split skin running down the serial-bearing end."""
    from kit import Kit
    k=Kit()
    rng=np.random.default_rng(9057)
    for seam in range(3):
        bottom=-3.87 if seam!=1 else .78
        count=(16,9,7)[seam]
        y0=(-15.95,-12.38,-13.41)[seam]
        x0=19.98
        last=None
        for i in range(count+1):
            z=bottom+.283*i
            y=y0+.23*np.sin(i*.82)+rng.uniform(-.14,.14)
            f=.18+.54*abs(np.sin(i*.52+seam))
            line=[(x0,y,z),(x0+.11+.54*f,y-.17*f,z+.16*f),
                  (x0+.085,y-.44*f,z+.171),(x0-.43,y-.584*f,z)]
            if last:
                for j,col in enumerate((slate,aluminium,black)):
                    k.quad([last[j],line[j],line[j+1],last[j+1]],col,30)
                k.beam(last[0],line[0],.037,brass,31)
            last=line
    for j in range(11):
        y,z=-16.3+rng.uniform(0.,4.3),rng.uniform(-4.12,-3.55)
        a=(19.55,y,z)
        b=(20.16,y+.08,z-.52)
        c=(20.06+rng.uniform(-.11,.86),y+rng.uniform(-.37,.43),z-rng.uniform(.92,2.05))
        k.beam(a,b,.083,slate,30,.16)
        k.beam(b,c,.061,brass if j%3 else black,34)
        if j%3==0:
            k.quad([a,b,c,(19.84,y-.61,z-.62)],slate,30)
    return k.arrays()

def split(vertices):
    chunks=[np.ascontiguousarray(np.vstack((skin,core)),dtype=np.float32)
            for skin,core in zip(partition(vertices),interiors())]
    end=chunks[4]=np.vstack((chunks[4],buckled_end()))
    x,y,z=end[:,:3].T
    bend=np.clip((x-16.6)*.29,0.,1.)*np.clip((y+15.)*.36,0.,1.)
    # A deformed anchor mesh is shared by picking, shadows and shading.
    x+=bend*(.064*z-.06+.049*np.sin(4.71*z+1.37*y))
    z+=bend*(.07*(y+14.)-.18)
    return chunks

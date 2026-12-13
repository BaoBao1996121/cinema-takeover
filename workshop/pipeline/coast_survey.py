"""Reconstruct the bay's terrain constraint and the broken low cloud deck.
The visible coast is sighted in the 3D frame. Heights, reclaimed waterfront
outside the sightlines, and sub-pixel vegetation are art-directed fill.
"""
from pathlib import Path
import numpy as np,cv2,math,sys,time
import weather as W,airspace as A
from vault import Vault
N=2560
SIZE=5184.
WATER=-9.4
DECK=971.
RADIUS=1680.
def project_down(k,n,x,y,z=WATER):
    e,d,r,u,f=A.film(k,n)
    e=e+np.array([0,0,A.height(k,n)])
    w=d+r*((x-480.)/(f*.96))+u*((173.-y)/(f*.96))
    return (e+w*((z-e[2])/w[2]))[:2]
def phase(x,lo,hi):
    u=np.clip((x-lo)/(hi-lo),0.,1.)
    return u*u*(3.-2.*u)
def write(folder,name,a):
    folder.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(str(folder/(name+'.png')),a[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,5]):raise OSError(name)
def mapgrid(side,n):
    r=np.arange(n,dtype='f')+.5
    u=side*(r/n-.5)
    return np.meshgrid(u,u)
def noise2d(x,y,rng):
    n=len(x)
    def fn(scale):
        small=rng.uniform(-1.,1.,(scale,scale)).astype('f')
        return cv2.resize(small,(n,n),interpolation=cv2.INTER_CUBIC)
    return fn
def terrain(folder):
    rng=np.random.default_rng(27891)
    x,y=mapgrid(SIZE,N)
    # The first headland has cross-checks in the moving camera.
    cape=np.array([project_down(14,28297,*p) for p in
        ((213,-10),(221,0),(228,19),(236,27),(253,33),(264,47),(272,53),(284,67),
         (292,70),(295,83),(295,90),(286,98),(294,124),(315,165),(336,195))])
    check=np.array([project_down(14,28310,*p) for p in ((279,217),(288,233))])
    print('Cape, inferred metres. Repeat observations offset',np.linalg.norm(check-cape[[8,10]],axis=1).round(2))
    # Land below the cape. All other points complete the island and breakwater.
    coast=np.vstack(([
        [-2831.,1103.],[-2451.,948.],[-2182.,518.],[-2060.,648.],[-1850.,570.],
        [-1559.,311.],[-1466.,198.],[-1370.,371.],[-1231.,401.],[-1152.,341.]],cape,
        [[-375.,-95.],[-336.,-98.],[-308.,-124.],[-263.,-142.],[-170.,-134.],
        [-42.,-84.],[69.,-122.],[246.,-45.],[311.,-71.],[407.,-54.],[559.,27.],
        [608.,86.],[628.,126.],[693.,158.],[735.,217.],[746.,307.],[884.,283.],
        [911.,145.],[1256.,264.],[1437.,324.],[1544.,476.],[1725.,433.],
        [1946.,251.],[2185.,238.],[2223.,303.],[2356.,500.],[2573.,389.],
        [2822.,531.],[2822.,-2822.],[-2822.,-2822.]]))
    geom=np.zeros((N,N),'u1')
    poly=np.round(N*(coast/SIZE+.5)).astype('i')
    cv2.fillPoly(geom,[poly],1)
    gap=(cv2.distanceTransform(geom,cv2.DIST_L2,5)-cv2.distanceTransform(1-geom,cv2.DIST_L2,5))*(SIZE/N)
    noise=noise2d(x,y,rng)
    ripples=noise(1618)
    earth=noise(431)
    arch=noise(43)
    slope=.513*noise(73)+.219*noise(116)+.153*noise(231)+.083*noise(460)+.045*ripples
    gap+=slope*(12.17+38.67*phase(-x,872.,1780.))+ripples*2.317+noise(702)*3.887
    margin=phase(gap,-13.,145.)
    ridge=phase(gap,43.,835.)
    shoulder=.7*arch+.31*noise(14)
    rock=phase(.46*slope+.395*earth+.43*ripples,.078,.571)
    amplitude=.682+.696*shoulder+.148*slope
    high=gap*.263/(1.+np.maximum(gap,0.)*.039)
    high+=margin*(9.7+9.2*arch+8.4*slope+1.86*earth)
    high+=ridge*(9.42+52.92*amplitude*amplitude+9.24*slope)
    high+=ripples*.9*margin
    high=np.minimum(96.,high)
    high=np.where(gap<.0,high,high*phase(gap,-1.,7.))
    forest=phase(gap,3.,28.)*(1.-rock*.618)
    forest*=np.clip(.671+.24*arch+.194*noise(98)+.186*earth+.436*ripples,0.,1.)
    high+=forest*2.623
    # The road on the low coastal plain joins the pad from the west bank.
    road_y=-109.+.092*x+32.*np.sin(x*.0093)+17.*np.sin(x*.019)
    road_y=np.minimum(road_y,-177.-.048*abs(x))
    road=np.abs(y-road_y)
    roadmask=1.-phase(road,4.3,6.17)
    high=high*(1.-.965*roadmask)+roadmask*8.91
    forest*=1.-roadmask
    radius=np.hypot(x,y-26.)
    fill=1.-phase(radius,178.,213.)
    old=high
    ring=phase(gap,2.,41.)
    high=old*(1.-fill)+fill*7.14
    forest*=1.-fill
    shade=np.clip(.53+.064*noise(84)+.281*earth+.403*ripples+.032*shoulder,0.,1.)
    shade=shade*(1.-roadmask)+.213*roadmask
    # Store the height relative to the tide (0.5 m per unit), biomass and
    # rocks. Surface normals, foam and specular water are view-dependent.
    out=cv2.merge((np.clip(2.*high+55.,0.,255.),forest*255.,shade*255.))
    write(folder,'inlet',np.round(out).astype('u1'))
    print('Tidal terrain',out.shape,'world width',SIZE)


DECKVIEWS={
 28297:([[315,0,610,0,524,130,555,185,696,90,960,68,960,272,684,266,562,285,518,234,399,256],
          [346,295,571,294,579,346,337,346]],1.),
 28301:([[302,0,599,0,545,124,559,174,960,64,960,286,655,296,497,278,414,255],
          [330,292,597,292,603,346,334,346]],.68),
 28305:([[260,0,607,0,536,92,569,177,960,62,960,274,647,329,537,316,398,277],
          [315,278,627,278,647,346,313,346]],.531),
 28310:([[170,0,613,0,572,106,590,201,691,218,960,54,960,309,786,346,425,346],
          [265,282,643,282,643,346,267,346]],.293)}
def survey_deck(folder):
    size=2432
    x,y=mapgrid(RADIUS*2.,size)
    v=Vault()
    # A thin measurement near the middle of the bank. The shader fits a
    # discontinuous 3D density field around these integrated measurements.
    weight=np.zeros_like(x);depth=np.zeros_like(x)
    try:
        for n,(blocks,q) in DECKVIEWS.items():
            a=v.decode(n)[0]
            mask=np.ones((692,1920),'u1')
            for poly in blocks:
                cv2.fillPoly(mask,[np.asarray(poly,'i').reshape(-1,2)*2],0)
            mask[:6]=0;mask[-6:]=0;mask[:,:6]=0;mask[:,-6:]=0
            lum=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
            bad=(lum>243)|(lum<58)
            mask[cv2.dilate(bad.astype('u1'),np.ones((9,9),'u1'))!=0]=0
            w=cv2.distanceTransform(mask,cv2.DIST_L2,5)
            w=phase(w,1.,57.)*q
            # Remove terrain glints; no land pixels enter the colour asset.
            heavy=cv2.GaussianBlur(lum.astype('f'),(9,9),2.1)
            l=heavy*.734+lum*.266
            value=np.clip((l-91.)*(1./125.),.0,1.)
            value*=.917+.039*np.clip((a[:,:,0].astype('f')-a[:,:,2].astype('f'))*.12,0.,1.)
            e,d,r,u,f=A.film(14,n)
            e=e+[0,0,A.height(14,n)]
            dot=lambda V:(x-float(e[0]))*float(V[0])+(y-float(e[1]))*float(V[1])+float((DECK-e[2])*V[2])
            z=dot(d)
            X=(959.5+dot(r)*float(f*1.92)/z).astype('f')
            Y=(345.5-dot(u)*float(f*1.92)/z).astype('f')
            m=cv2.remap(w,X,Y,cv2.INTER_LINEAR)
            val=cv2.remap(value,X,Y,cv2.INTER_LINEAR)
            blend=m*np.clip(1.-weight,.0,1.)
            weight+=blend
            depth+=blend*val
    finally:v.close()
    depth=depth/np.maximum(.00001,weight)
    prior=np.clip(depth,0.,1.)
    # Unobserved water between banks is fairly empty, the platform left
    # centre is mostly concealed by the rising part of the cloud.
    fill=np.zeros_like(x)+.217
    for x0,y0,s,t,k in ((-40,72,187,212,.494),(410,660,210,194,.201),(-587,-250,274,162,.2),
                      (-911,-511,388,296,.178),(-737,232,293,216,.2),(610,655,161,284,.354),
                      (135,478,177,210,-.268),(296,370,113,167,-.179),(-452,-90,136,170,-.214)):
        fill+=k*np.exp(-np.square((x-x0)/s)-np.square((y-y0)/t))
    fill=np.clip(fill,0.,1.)
    for d in (58,25,9):
        u=cv2.resize(prior*weight,(size//d,size//d),interpolation=cv2.INTER_AREA)
        q=cv2.resize(weight,(size//d,size//d),interpolation=cv2.INTER_AREA)
        h=cv2.GaussianBlur(q,(7,7),1.36)
        b=cv2.GaussianBlur(u,(7,7),1.36)/np.maximum(h,.001)
        strength=cv2.resize(phase(h,.046,.64),(size,size))*min(.873,13./d)
        fill+=strength*(cv2.resize(b,(size,size))-fill)
    coverage=phase(weight,.0,.61)
    volume=coverage*prior+(1.-coverage)*fill
    signed=cv2.distanceTransform((weight<.05).astype('u1'),cv2.DIST_L2,5)
    salience=1.-phase(signed,57.,433.)
    stack=cv2.merge((volume,coverage,salience))
    write(folder,'marine',np.round(stack*255.).astype('u1'))
    print('Low deck',stack.shape,'integrated columns measured %.2f%%'%(100*(weight>.25).mean()))
if __name__=='__main__':
    cv2.setNumThreads(4)
    start=time.monotonic()
    if 'deck' not in sys.argv:terrain(W.FOLDER)
    if 'land' not in sys.argv:survey_deck(W.FOLDER)
    print('Reconstructed bay in %.3f s'%(time.monotonic()-start))

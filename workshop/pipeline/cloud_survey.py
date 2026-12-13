"""Measure the silhouette and diffuse transmission of high cloud cover.

The asset is three scalar fields, in angular world coordinates, not RGB.
Each source key is a negative matte of structures and other foreground.
The chart can be regenerated with the surveyed cameras, no GPU or network.
"""
import os,sys,time
from pathlib import Path
import cv2
import numpy as np
import airspace as A
from vault import Vault
import weather as W
# Coordinates measured on half of the active 1920x692 aperture, top to bottom.
# Frame, confidence, excluded foreground polygons. Sparse aperture boundaries
# complement conservative luminance and chroma rejection. Never sample actors.
SKY={
 8:[
 (27965,1.,[
 [0,163,416,0,542,0,932,346,825,346,528,66,669,346,387,346,413,139,314,346,110,346,0,344],
 [304,346,392,130,432,55,532,0,697,346]]),
 (27969,.49,[
 [0,130,414,0,559,0,937,346,630,346,398,346,423,130,303,346,0,346]]),
 (27978,.738,[
 [0,104,398,0,553,0,957,346,547,346,392,346,410,243,360,206,308,346,265,346,371,112,118,346,0,346]]),
 (27982,.68,[
 [0,63,300,0,310,0,0,313],[0,315,363,0,423,0,105,346,0,346],
 [272,346,342,134,400,0,580,0,960,325,960,346]]),
 (27988,.62,[
 [0,0,223,0,0,239],[0,316,288,0,338,0,113,346,0,346],
 [251,346,303,151,335,120,340,0,960,0,960,346]])],
 10:[
 (28045,1.,[
 [0,239,308,0,395,0,131,346,0,346],[363,0,563,0,541,95,522,104,421,99],
 [424,87,536,64,615,220,556,248,558,346,517,346,500,224,474,216,448,346,390,346,422,164],
 [495,179,617,165,584,260,518,259],
 [506,0,598,0,889,346,661,346,600,170],[581,82,640,199,684,346,620,280]]),
 (28053,.627,[
 [0,289,322,0,396,0,210,346,0,346],[355,0,578,0,550,70,431,60],
 [362,117,547,54,584,346,473,346,476,258,415,258,384,346,310,346],
 [560,183,708,188,706,346,643,346],[540,0,685,0,960,222,960,346,875,346]]),
 (28057,.863,[
 [0,319,323,0,389,0,171,346,0,346],[366,91,417,0,536,0,583,230,571,346,523,346,496,240,449,242,406,346,318,346],
 [529,0,594,0,772,346,584,346,603,198],[612,0,792,0,960,132,960,288],
 [600,186,768,154,778,297,616,335]]),
 (28068,.71,[
 [0,0,364,0,292,346,0,346],[284,80,422,0,672,0,694,346,250,346],
 [671,0,960,0,960,346,816,346],[659,112,855,89,855,330,658,337]]),
 (28079,.611,[
 [0,0,382,0,643,0,698,346,0,346],[665,0,749,0,814,298,698,343],
 [803,0,960,0,960,219,881,195]]),
 (28093,.65,[
 [0,0,715,0,773,346,0,346],[753,0,770,0,813,346,787,346],
 [829,0,852,0,872,346,851,346]]),
 (28125,1.,[
 [0,0,306,0,301,74,465,45,526,38,563,0,734,0,761,346,551,346,558,276,325,278,266,346,0,346],
 [365,0,391,0,394,65,365,71],[428,0,451,0,451,57,419,60],
 [789,0,802,0,835,346,814,346],[835,0,851,0,885,346,861,346]])],
 12:[
 (28221,.78,[[0,0,780,0,839,346,0,346]]),
 (28235,.79,[[0,0,664,0,879,346,0,346],[797,0,960,0,960,346,943,346]]),
 (28244,.86,[[61,346,192,0,698,0,824,346],[734,0,769,0,917,346,885,346]]),
 (28250,.62,[[67,346,271,0,741,0,840,346]]),
 (28256,1.,[[121,346,308,0,854,0,793,167,837,346]])],
 14:[
 (28380,1.,[
 [320,346,448,150,481,134,510,139,960,256,960,346,875,346,598,232,717,346],
 [535,140,960,258,960,295,531,177]]),
 (28336,.977,[
 [262,346,444,75,481,47,511,61,960,176,960,346,869,346,556,128,797,346],
 [636,346,442,195,393,346]]),
 (28331,.667,[
 [193,346,397,0,590,0,960,113,960,346,786,346,544,115,630,346]]),
 (28329,.462,[
 [116,346,379,0,724,0,960,94,960,293,521,60,654,346]])]
}
SIZES={8:(1904,2608),10:(2776,2196),12:(1712,3072),14:(2672,2240)}
def border_mask(n,exclude):
    b=np.ones((692,1920),'u1')
    for poly in exclude:
        p=np.asarray(poly,'i').reshape((-1,2))*2
        cv2.fillPoly(b,[p],0)
    return b
def local_sky(rgb,k,n,exclude):
    valid=border_mask(n,exclude)
    sky=rgb.astype('f')
    r,g,b=cv2.split(sky)
    reject=(r>g+17)|(r<87)|(b<128)|((b>g+27)&(g<170))|(b<g-21)
    # Flat white highlights on metal or cable fringing are poor evidence.
    val=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    edges=cv2.morphologyEx(val,cv2.MORPH_GRADIENT,np.ones((3,3),'u1'))
    marked=np.maximum(reject.astype('u1'),(edges>71).astype('u1'))
    valid[cv2.dilate(marked,np.ones((15,15),'u1'))>0]=0
    # Remove long straight lines, including the low-contrast, out-of-focus ones.
    for mask in [cv2.Canny(val,33,70,L2gradient=True)*valid]:
        lines=cv2.HoughLinesP(mask,1,np.pi/720,62,minLineLength=86,maxLineGap=14)
        if lines is None:continue
        for x,y,u,v in lines[:,0]:
            cv2.line(valid,(x,y),(u,v),0,19)
    # Defocused cables in the background have subtler but coherent edges.
    small=cv2.resize(val,(960,346),interpolation=cv2.INTER_AREA)
    edge=cv2.Canny(small,14,32,L2gradient=True)
    h=cv2.HoughLinesP(edge*valid[::2,::2],1,np.pi/480,41,minLineLength=69,maxLineGap=18)
    if h is not None:
        for x,y,u,v in h[:,0]:cv2.line(valid,(x*2,y*2),(u*2,v*2),0,26)
    valid=cv2.erode(valid,np.ones((9,9),'u1'))
    valid[:2]=0;valid[-2:]=0;valid[:,:2]=0;valid[:,-2:]=0
    confidence=np.clip(cv2.distanceTransform(valid,cv2.DIST_L2,3)*(1./35.),0.,1.)
    # Leave the foreground cutouts completely empty for neighbouring views.
    return cv2.cvtColor(sky,cv2.COLOR_RGB2GRAY),r-b,confidence
def rays(k,x,y,w,h):
    v=W.optics(k)
    low,high,slant,radius=v['cloudRig']
    z=high-(high-low)*((y+.5)/h)
    a=slant*((x+.5)*2./w-1.)
    X=np.array(v['cloudEast'][:2],'f');Y=np.array(v['cloudNorth'][:2],'f')
    inv=1./np.sqrt(1.+a*a)
    c=np.cos(z);s=np.sin(z)
    return (a*X[0]+c*Y[0])*inv,(a*X[1]+c*Y[1])*inv,inv*s
def sun_term(k,dx,dy,dz):
    eye=W.optics(k)
    right=eye['cloudEast']
    x=dx*float(right[0])+dy*float(right[1])
    # Match the broad directional tint of the clear sky in each setup.
    shift={8:.27,10:.18,12:.22,14:.20}[k]
    key={8:1.41,10:1.06,12:1.79,14:1.04}[k]
    end=np.clip((shift-x)*key,0.,1.)
    return end**1.44
def add_key(canvas,k,n,confidence,exclude,v):
    sky=v.decode(n)[0][:,:,::-1]
    lum,chroma,good=local_sky(sky,k,n,exclude)
    c=W.optics(k)
    h,w=canvas.shape[:2]
    e,d,r,u,f=A.film(k,n)
    e=e+[0.,0.,A.height(k,n)]-c['cloudPivot']
    rad=c['cloudRig'][3]
    D=d.astype('f');R=r.astype('f');U=u.astype('f')
    base=np.array(W.CHART[k][-2],'f');tint=np.array(W.CHART[k][-1],'f')
    light=np.array([.299,.587,.114],'f')
    for first in range(0,h,264):
        top=canvas[first:first+264]
        x=np.arange(w,dtype='f')[None,:];y=np.arange(first,first+len(top),dtype='f')[:,None]
        a,b,z=rays(k,x,y,w,h)
        tx=a-float(e[0]/rad);ty=b-float(e[1]/rad);tz=z-float(e[2]/rad)
        dot=lambda V:V[0]*tx+V[1]*ty+V[2]*tz
        p=dot(D)
        F=(1.92*f)/np.maximum(.01,p)
        X=959.5+F*dot(R);Y=345.5-F*dot(U)
        ok=(p>.35)&(X>=0.)&(Y>=0.)&(X<1919)&(Y<691)
        if not ok.any():continue
        rect=cv2.boundingRect(ok.view('u1'))
        i0,j0,cw,ch=rect
        take=np.s_[j0:j0+ch,i0:i0+cw]
        mapX=X[take].astype('f',copy=False)
        mapY=Y[take].astype('f',copy=False)
        remap=lambda q:cv2.remap(q,mapX,mapY,cv2.INTER_LINEAR)
        alpha=remap(good)*confidence
        delta=remap(chroma)
        level=remap(lum)
        sky_key=sun_term(k,a[take],b[take],z[take])
        clear=base@light+sky_key*(tint@light)
        chroma0=base[0]-base[2]+sky_key*(tint[0]-tint[2])
        green=(level-clear)
        smoke=np.clip((delta-chroma0)/np.maximum(16.,6.-chroma0),0.,1.)
        bright=np.clip((green-2.)/np.maximum(34.,222.-clear),0.,1.)
        cloud=np.clip((.475*smoke+.601*bright-.043)*1.115,0.,1.)
        cloud=np.maximum(cloud,np.clip((green-3.)/(256.-clear),0.,1.))
        mix=np.clip(.409+.52*cloud,0.,1.)
        shade=np.clip((clear+green/np.maximum(.145,cloud))*.76+(.24*225.),116.,255.)
        # The weight determines what can be extrapolated into a gap.
        view=top[take]
        priority=alpha*(.396+mix*.24+confidence**3*.579)
        priority*=np.clip(1.-view[:,:,2]*.913,.0,1.)
        view[:,:,0]+=cloud*priority
        view[:,:,1]+=shade*cloud*priority
        view[:,:,2]+=priority
def bake(k,v,folder):
    width,height=SIZES[k]
    canvas=np.zeros((height,width,3),'f')
    for n,q,exclude in sorted(SKY[k],key=lambda a:-a[1]):add_key(canvas,k,n,q,exclude,v)
    # Take out linear, bright streaks with small aperture. Real cumulus is
    # two-dimensional. Limit the width in tangent texels and only the tails.
    # Push-pull over scales, respecting both the sampling extent and the
    # distance to real observations. This fills thin scratches, not a sky.
    seed=canvas[:,:,2].copy()
    q=canvas[:,:,0]/np.maximum(.001,seed)
    smoothed=cv2.GaussianBlur(q,(11,11),2.25)
    field=np.maximum(q,0.)
    rank=cv2.morphologyEx(smoothed,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))
    lim=1.-.916*np.clip((smoothed-rank-.044)*8.,0.,1.)*np.clip((.298-rank)*4.,0.,1.)
    canvas[:,:,:2]*=lim[:,:,None]
    span=cv2.distanceTransform((seed<.05).astype('u1'),cv2.DIST_L2,5)
    def blur(arr,dia):
        q=cv2.resize(arr,(max(2,width//dia),max(2,height//dia)),interpolation=cv2.INTER_AREA)
        q=cv2.GaussianBlur(q,(5,5),1.02)
        return cv2.resize(q,(width,height),interpolation=cv2.INTER_LINEAR)
    orig=canvas.copy()
    for scale in (3,9,23,56,102,211):
        add=blur(orig,scale)
        missing=np.clip(1.-canvas[:,:,2]*1.76,0.,1.)
        canvas+=add*missing[:,:,None]
    cake=np.clip(canvas[:,:,0]/np.maximum(.0001,canvas[:,:,2]),0.,1.)
    light=canvas[:,:,1]/np.maximum(.0001,canvas[:,:,0])
    bright=np.clip((light-116.)/139.,0.,1.)
    bright=np.where(cake<.046,.72,bright)
    # Preserve centre detail. In extrapolated strips pull neighbouring
    # samples across and retain the gradient towards the procedural layer.
    confidence=np.exp(-np.square(span/161.))
    measured=np.clip(seed*2.8,.0,1.)
    for dia,foot in ((7,16.),(18,55.),(50,116.)):
        mid=blur(cake,dia)
        patch=np.clip(span/foot-.095,0.,1.)*.524
        cake=cake*(1.-patch)+mid*patch
    # A soft confidence channel is also used for within-volume erosion.
    confidence*=.814+.186*cv2.GaussianBlur(measured,(21,21),4.76)
    x,y=np.meshgrid(np.arange(width,dtype='f')+.5,np.arange(height,dtype='f')+.5)
    margin=np.minimum(np.minimum(x,width-x),np.minimum(y,height-y))
    confidence*=np.clip(margin/74.,0.,1.)*np.clip(canvas[:,:,2]*86.,0.,1.)
    conf=np.clip((confidence-.01)*1.021,0.,1.)
    atm=np.round(cv2.merge((cake,bright,conf))*255.).astype('u1')
    print('chart',k,atm.shape,'measured %.1f%%'%(100*(seed>.05).mean()),'usable %.1f%%'%(100*(conf>.5).mean()),flush=True)
    folder.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(str(folder/('high%02d.png'%k)),atm[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,4]):raise OSError(k)
if __name__=='__main__':
    started=time.perf_counter()
    cv2.setNumThreads(5);cv2.setRNGSeed(1006)
    source=Vault()
    try:
        for k in list(map(int,sys.argv[1:])) or SKY:bake(k,source,W.FOLDER)
    finally:source.close()
    print('Cloud survey %.2fs'%(time.perf_counter()-started))

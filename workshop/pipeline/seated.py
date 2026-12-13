"""Shaped and layered seated pressure suit. Cuffs, utility belt, pressure
fittings, gaiters and a grip built as separate parts of the same seated rig.
"""
from craftwear import *
from cast_profile import LOOK
def loft(a,name,guide,col=SHELL,role=SOFT,axis=(1.,0.,0.),power=.887,amount=.35,ny=71,nx=53):
    rows=np.asarray(guide)
    t=np.linspace(0.,1.,ny)
    data=spl(rows,t,arc=True)
    shape=data[:,:3];width=data[:,3];deep=data[:,4]
    right,up=passing(shape,axis,True)
    u=np.linspace(0.,TAU,nx)
    ang=np.broadcast_to(u,(ny,nx))
    p=t[:,None]
    wrinkles=.54*np.sin(6.*ang-15.*p+2.18*np.sin(23.*p))
    wrinkles+=.231*np.cos(11.*ang+14.*p+2.*np.sin(33.*p))
    wrinkles+=.427*np.sin(51.*p+1.18*np.sin(4.*ang-3.*p)+.85*np.cos(3.*ang+2.*p))
    wrinkles+=.353*np.sin(23.*p-3.*ang+1.293*np.sin(7.*p+ang))
    wrinkles+=.09*np.sin(91.*p+2.8*np.sin(ang*2.-10.*p))
    folds=.243*np.sin(8.*ang+79.*p+2.71*np.sin(3.*ang+15.*p))
    folds+=.146*np.sin(18.*ang+27.*p+2.374*np.cos(13.*ang-32.*p))
    folds+=.193*np.sin(4.*ang+36.*p+2.351*np.sin(21.*p-2.1*ang))
    q=amount*(wrinkles+folds)*(.3+.83*np.sin(np.pi*p)**.69)
    radius=width[:,None]+q;side=deep[:,None]+q
    normal=unit(xp(np.cos(u),power)[None,:,None]*right[:,None,:]+xp(np.sin(u),power)[None,:,None]*up[:,None,:])
    line=shape[:,None,:]+(xp(np.cos(u),power)*radius)[:,:,None]*right[:,None,:]+(xp(np.sin(u),power)*side)[:,:,None]*up[:,None,:]
    a.surface(name,line,role,col,wrap=True)
    return line,normal,shape
def band(a,label,line,n,i0,i1,col,r=.08,m=RIB):
    patch=line[i0:i1+1]+n[i0:i1+1]*r
    a.surface(label,patch,m,col,wrap=True)
    for edge in [patch[0],patch[-1]]:a.seam(label,edge,.064,STITCH,SOFT)
def arms(a):
    for s in [-1,1]:
        side='R' if s<0 else 'L'
        key='20   '+side+' sleeve'
        sh=np.array([[18.43,-8.54,-6.89,1.189,1.133],[18.97,-9.67,-6.533,4.697,4.873],[19.43,-11.87,-6.29,6.457,6.913],
                     [19.78,-15.27,-6.11,7.327,7.654],[20.64,-19.74,-5.61,7.278,7.106],
                     [21.82,-24.73,-4.48,6.89,7.517],[22.5,-29.79,-3.19,6.226,6.574],
                     [23.44,-33.46,-2.57,6.588,6.78],[23.72,-36.73,-1.18,6.05,6.367],
                     [23.31,-39.56,.91,5.893,5.778],[22.79,-41.13,2.37,4.799,4.914],[22.18,-42.1,3.97,2.17,2.66]])
        sh[:,0]*=s
        pp,n,xx=loft(a,key,sh,color((112,119,117)),SOFT,power=.898,amount=.392,ny=93,nx=57)
        band(a,key,pp,n,1,28,WEB,.105,WOVEN)
        band(a,key,pp,n,31,34,BORDER,.079)
        band(a,key,pp,n,54,58,LEATHER,.093,SATIN)
        band(a,key,pp,n,65,73,STITCH,.088,RIB)
        for j in (6,9,22,39,51):
            a.seam(key,pp[12:84,j]+n[12:84,j]*.073,.055,LEATHER)
        if s==-1:
            # The flag follows the photographed sleeve, including its
            # wrinkles and seam. Re-use the cloth's actual sample lattice.
            patch=pp[29:56,14:26][:,::-1]
            outward=n[29:56,14:26][:,::-1]
            a.surface('21   Shoulder insignia',patch+.226*outward,RIB,WEB)
            for j,tag in enumerate(('blue','red')):
                uv0,vv0=np.meshgrid(np.linspace(0.,1.,10),np.linspace(0.,1.,13))
                ind=slice(1+12*j,14+12*j)
                q=patch[ind,1:-1]+.264*outward[ind,1:-1]
                a.surface('21   Shoulder insignia',q,TEXT,(1.,.987,.954),atlas(tag,uv0,vv0))
        else:
            uv0,vv0=np.meshgrid(np.linspace(0.,1.,12),np.linspace(0.,1.,25))
            q=pp[30:55,2:14]+.161*n[30:55,2:14]
            a.surface('21   Sleeve stencil',q,STENCIL,color((116,123,121)),atlas('stamp',uv0,vv0))
        if s<0:
            arm=[(-23.54,-38.68,-3.01,4.69,4.87),(-23.44,-39.11,1.14,5.873,6.14),(-22.63,-39.98,6.31,6.178,6.246),
                 (-19.92,-40.48,10.76,6.415,6.277),(-16.91,-40.44,13.85,6.3,6.01),(-13.47,-40.388,17.36,5.63,5.72),
                 (-11.19,-40.08,19.32,5.563,5.302),(-9.63,-39.953,20.36,5.482,5.167),(-9.03,-39.86,20.71,4.633,4.707),(-8.45,-39.897,21.14,4.431,4.096)]
        else:
            arm=[(23.38,-38.94,-2.98,4.6,4.87),(23.24,-40.,1.03,5.89,6.04),(23.0,-41.893,5.671,6.12,6.11),
                 (22.79,-44.186,9.632,6.56,6.307),(22.471,-46.4,12.939,6.18,6.008),(21.58,-49.083,16.32,5.761,5.61),
                 (20.127,-51.21,18.936,5.478,5.291),(19.08,-52.317,20.343,5.37,5.13),(18.45,-52.619,20.628,4.77,4.64),
                 (18.01,-53.132,21.193,4.168,4.223)]
        if s>0:
            arm=np.array(arm)
            arm[:,1]+=3.448*smooth(2.9,20.11,arm[:,2])
        pp,n,xx=loft(a,'22   '+side+' gauntlet',arm,color((138,140,134)),axis=(0.,1.,0.),amount=.298,ny=61,nx=53)
        band(a,key,pp,n,9,13,BORDER,.081)
        band(a,key,pp,n,30,32,STITCH,.083,SOFT)
        band(a,key,pp,n,44,53,LEATHER,.112,WOVEN)
        band(a,key,pp,n,54,60,LINER,.124,RIB)
        for j in (3,11,28,46):a.seam(key,pp[10:53,j]+n[10:53,j]*.088,.066,STITCH)
        a.disk('23   '+side+' wrist seal',xx[-1],4.19,1.181,LINER,WOVEN,unit(xx[-1]-xx[-2]))
        p=xx[47]
        rot=mat3(-15.,34.*s,-13*s)
        a.box('23   '+side+' wrist lock',p+[.0,2.75,2.84],(2.37,3.46,1.04),.251,CLIP,HARD,rot)
def waist(a):
    key='24   Belt'
    pp=a.roll(key,[(-48.2,16.77,11.31,-5.53),(-46.32,17.23,11.95,-5.33),(-41.14,17.99,12.33,-5.36),
                   (-36.08,18.57,12.56,-5.6),(-34.31,17.92,11.98,-5.63)],BORDER,SOFT,46,71,.697,.17)
    for idx in (2,5,42,44):a.seam(key,pp[idx],.149,STITCH,RIB)
    a.roll(key,[(-57.,17.831,11.893,-6.68),(-54.1,18.442,12.092,-6.45),(-52.03,18.67,12.311,-6.43)],CLIP,WOVEN,12,64,.72,.112)
    a.box('25   Waist harness',(0.,-54.3,6.23),(13.12,5.618,1.26),.521,BLACK)
    a.box('25   Waist harness',(0.,-54.13,7.01),(5.12,5.896,1.23),.439,METAL)
    a.box('25   Waist harness',(-.37,-53.83,7.81),(4.96,5.088,.58),.273,color((143,149,147)),HARD,mat3(0.,-6.,7.))
    a.box('25   Waist harness',(-9.67,-41.27,6.948),(10.53,7.21,1.196),.565,BORDER,SOFT,mat3(y=-12.))
    a.box('25   Waist harness',(-9.67,-40.18,7.75),(7.54,2.33,.314),.14,color((144,149,147)),HARD,mat3(y=-12.))
    # Cinch tape with rolled edging, two channels through the clasp.
    for sign in (-1.,1.):
        path=spl([[0.,-49.372,10.67],[sign*7.23,-49.527,10.655],[sign*13.391,-50.891,8.631],
               [sign*17.075,-52.943,4.441],[sign*18.637,-55.14,-3.728],[sign*15.724,-55.421,-11.843]],
                np.linspace(.0,1.,56))
        a.tube('25   Waist harness',path,2.193,.427,WEB,WOVEN,12,.478,(.0,1.,.0))
        for dy in (-1.93,1.93):
            a.seam('25   Waist harness',path+[0.,dy,.302],.149,LEATHER,SOFT)
    a.box('25   Waist harness',(.0,-49.561,11.133),(10.676,5.214,1.426),.539,BLACK)
    a.box('25   Waist harness',(-.689,-49.182,11.971),(7.358,4.829,1.124),.548,METAL,HARD,mat3(-8.,5.,7.))
    a.box('25   Waist harness',(-.274,-49.125,12.657),(5.298,4.12,.521),.203,color((88,127,149)),GLASS,mat3(-8.,5.,7.))
    a.box('25   Waist harness',(6.68,-41.58,7.746),(2.04,5.86,.68),.18,WEB)
    a.box('25   Waist harness',(6.68,-41.21,8.237),(1.65,2.37,.375),.17,RED)
    d=unit(np.array([.45,.081,1.]))
    for r,off,dep,col in [(3.71,0.,1.32,LINER),(3.39,.76,.56,LEATHER),(2.77,.98,.76,WEB),(2.11,1.43,.61,METAL),(1.58,1.73,.55,BLACK),(.93,2.,.33,SILVER),(.61,2.02,.4,DARK)]:
        a.disk('26   Suit valve',[11.82,-41.941,5.83]+d*off,r,dep,col,HARD,d,39)
    for j in range(8):
        ang=j*TAU/8
        a.disk('26   Suit valve',[11.82+2.86*np.cos(ang),-41.941+2.866*np.sin(ang),5.83-1.19*np.cos(ang)]+d*1.32,.183,.16,CHROME,HARD,d,11)
def legs(a):
    for s in (-1,1):
        key='27   Thigh'
        split=len(a.groups)
        thigh=np.array([[9.,-57.4,-13.33,6.1,6.14],[9.3,-56.14,-7.7,9.17,9.23],[9.71,-56.65,1.09,9.11,9.28],
        [10.53,-56.93,9.91,8.86,8.759],[11.46,-57.93,17.64,8.675,8.156],[12.3,-58.24,25.32,8.345,8.021],
        [13.16,-59.52,30.573,7.881,7.99],[13.525,-61.79,35.682,7.784,8.19],[13.718,-65.44,37.14,7.371,7.97],
        [13.874,-69.13,37.96,6.66,7.03],[13.89,-72.67,38.27,6.663,6.719]])
        thigh[:,0]*=s
        pp,n,xx=loft(a,key,thigh,color((142,142,131)),amount=.278,ny=88,nx=53)
        for j in (4,10,19,22,34,39):a.seam(key,pp[8:83,j]+.066*n[8:83,j],.081,STITCH)
        band(a,key,pp,n,24,27,LEATHER,.084)
        band(a,key,pp,n,56,60,BORDER,.134)
        band(a,key,pp,n,68,86,STITCH,.14,RIB)
        if LOOK.get('wardrobe')!='flotation' or s<0:
            # Stitch the pocket lattice to the curved leg. A rigid box would
            # break through the top of the suit on a bent leg.
            i0,i1=18,43
            j=int(np.argmax(n[32,:-1,1]))
            grid0=np.arange(i0,i1)
            grid1=(j+np.arange(-6,7))%(n.shape[1]-1)
            ext=pp[grid0[:,None],grid1];nn=n[grid0[:,None],grid1]
            x0,y0=np.meshgrid(np.linspace(.0,1.,len(grid1)),np.linspace(.0,1.,len(grid0)))
            pad=.173+.514*smooth(0.,.173,np.minimum.reduce([x0,1.-x0,y0,1.-y0]))
            cover=ext+nn*pad[...,None]
            a.surface('27   Map pocket',cover,RIB,STITCH if LOOK.get('wardrobe')!='flotation' else color((98,34,23)))
            cover+=nn*.127
            a.surface('27   Map pocket',cover[3:-3,2:-2],GLASS,color((97,99,91)))
            for edge in (cover[2],cover[-3],cover[:,1],cover[:,-2]):a.seam('27   Map pocket',edge,.081,BORDER)
            if LOOK.get('wardrobe')=='flotation':
                for edge in (cover[:,0],cover[:,-1]):a.seam('27   Map pocket',edge,.211,color((93,28,17)))
        # A quilted knee over the flex point. Its soft shell follows the
        # bend and keeps the welt a separate, raised strip.
        theta,r=np.meshgrid(np.linspace(.0,TAU,79),np.linspace(.0001,1.,27))
        knee=vector(s*13.739+7.492*r*xp(np.cos(theta),.827),-63.813+9.56*r*xp(np.sin(theta),.726),
               38.641+8.08*np.sqrt(1.-.928*r*r)+1.589*r*np.sin(theta))
        knee[:,:,2]+=.279*np.sin(18.*r*np.cos(theta)+1.103*np.sin(4.*theta))*r**2
        knee[:,:,2]-=.681*np.exp(-((knee[:,:,1]+67.106+.361*np.sin(knee[:,:,0]*.719))/.294)**2)
        knee[:,:,2]-=1.561*smooth(-62.1,-54.01,knee[:,:,1])
        a.surface('28   Knee shell',knee,SOFT,color((114,121,117)))
        a.seam('28   Knee shell',knee[-4],.128,LEATHER,SOFT)
        a.seam('28   Knee shell',knee[-2],.071,STITCH,SOFT)
        for idx in [54,60]:
            a.seam('28   Knee shell',knee[4:26,idx]+[0.,0.,.047],.061,BORDER,SOFT)
        shin=np.array([[13.874,-68.13,37.96,6.64,6.616],[13.92,-73.471,37.81,6.524,6.68],[14.61,-78.941,36.718,6.706,6.991],
             [14.894,-89.123,34.668,6.004,6.34],[15.34,-93.62,34.641,5.93,6.09],[15.654,-99.763,35.212,5.95,6.182],[15.899,-103.241,35.86,5.31,5.894]])
        shin[:,0]*=s
        pp,n,xx=loft(a,'29   Gaiter',shin,color((117,123,121)),amount=.25,ny=58,nx=43)
        for j in [1,11,20,31,35]:a.seam('29   Gaiter',pp[3:52,j]+n[3:52,j]*.076,.069,WEB)
        for i,j,c in [(4,10,LINER),(13,16,WEB),(33,53,LEATHER),(37,40,BLACK),(47,50,BLACK)]:
            band(a,'29   Gaiter',pp,n,i,j,c,.217 if c is BLACK else .118)
        a.box('29   Boot',(s*16.1,-104.73,41.24),(12.8,11.41,25.71),4.66,WEB,SATIN,mat3(0.,6*s))
        a.box('29   Boot',(s*16.44,-105.81,48.15),(13.06,8.41,15.79),3.786,LEATHER,RIB,mat3(0.,6*s))
        a.box('29   Boot',(s*16.071,-110.33,42.21),(13.437,3.21,28.767),1.571,CLIP,RIB,mat3(0.,6*s))
        for i in range(11):
            a.box('29   Sole',(s*(15.4+.15*i),-111.88,30.+2.23*i),(12.86,.679,1.352),.299,BLACK,RIB,mat3(y=s*5.),4)
        # Individual seated stance. The knee centres separate with the
        # rider's posture, maintaining the same foot and boot volume.
        style=LOOK.get('wardrobe')
        spread=9.93 if style=='flight' else -.58 if style=='bouquet' else 1.16
        lean=-3.479 if style=='flight' else -.767 if style=='bouquet' else 8.967
        if style=='flight':
            if LOOK.get('rest_pose')=='braced':spread=10.691;lean=-4.27
            if LOOK.get('rest_pose')=='inward':spread=6.401;lean=-.811
        for key,v,faces in a.groups[split:]:
            p=v[:,:3]
            x,y,z=p.T
            opening=np.maximum(smooth(1.,35.,z),smooth(-69.,-81.,y))
            broad=(.317 if style=='flight' else .091)
            delta=(x-s*13.8)*broad
            x+=opening*(s*spread+delta)+lean*smooth(1.436,36.83,z)
            # Larger quilt volumes under the kneecap. The upper thighs
            # compress under a resting palm without shrinking the ankle.
            if style=='flight':
                y-=.758*smooth(6.,23.,z)*smooth(-63.,-49.,y)
                v[:,6:9]*=.879+.072*smooth(35.,20.,z[:,None])
            if style=='bouquet':
                y-=.847*smooth(7.4,19.46,z)*smooth(30.,21.34,z)*smooth(-61.,-50.,y)
                v[:,6:9]*=.739
            if style=='flotation':
                v[:,6:9]*=.761
                y-=1.176*smooth(2.,17.,z)*smooth(-84.,-48.,y)
            y+=opening*(1.619 if style=='flight' else -4.067 if style=='flotation' else -1.457)*smooth(-111.,-77.,y)
def bake():
    a=Outfit();arms(a);waist(a);a.save(ASSETS/'sleeves.npz')
    a=Outfit();legs(a);a.save(ASSETS/'trousers.npz')
if __name__=='__main__':bake()

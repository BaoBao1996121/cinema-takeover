"""Sleeves, wrist seals and articulated hand poses, in the common seat rig.

An elbow, wrist and palm frame drive the same sewn sleeve and digit topology.
Fingertip direction is in world centimetres. The full arm bends in 3D.
"""
from craftwear import *
from seated import loft,band
from florist import digit
from headform import undertone
from cast_profile import LOOK,evidence
from seat_contact import heightmap
import handshape
import json

# Each tuple specifies the elbow, wrist, finger direction, back of the
# hand, flex for index to pinky, and thumb opposition.
RIGHT_LAP=((-24.42,-40.2,-.45),(-22.05,-49.22,24.61),(.448,-.059,.887),(-.15,1.,.12),(.669,.681,.773,.763),.524)
LEFT_LAP=((24.36,-39.77,.03),(18.52,-49.07,24.58),(-.495,-.136,.844),(.217,1.,.12),(.229,.276,.315,.369),.241)
FOLDED_R=((-23.837,-40.95,.51),(-5.17,-49.66,20.47),(.833,-.094,.578),(-.45,.157,.89),(.681,.735,.821,.916),.895)
FOLDED_L=((23.43,-40.822,1.38),(6.389,-48.412,18.384),(-.973,-.166,.166),(.4,.7,-.67),(.769,.846,.867,.914),.694)
HELD_R=((-24.521,-39.952,3.65),(-6.78,-26.937,20.4),(.921,.253,.304),(-.316,-.072,.937),(.65,.732,.84,.834),.58)
HELD_L=((23.534,-40.524,3.659),(5.74,-29.292,17.317),(-.807,.219,.326),(-.264,.7,-.71),(.699,.79,.781,.883),.76)
POINT=((-28.677,-30.183,19.176),(-27.252,-15.154,47.189),(.107,.082,.998),(-.946,-.123,.185),(.021,.965,.996,.982),.93)
GRAB=((26.411,-37.971,2.764),(9.251,-26.913,19.326),(-.985,.11,.112),(.107,-.131,1.),(.131,.176,.197,.338),.063)
WATCH=((-25.68,-37.3,4.127),(-22.697,-34.84,29.487),(-.154,.443,.89),(-.516,.91,.12),(.054,.638,.766,.821),.687)
POSES={'idle':(RIGHT_LAP,LEFT_LAP),'folded':(FOLDED_R,FOLDED_L),'held':(HELD_R,HELD_L),'point':(POINT,LEFT_LAP),'grab':(RIGHT_LAP,GRAB),'raise':(WATCH,LEFT_LAP)}
REST={1:0.,-1:0.}
def vector_frame(direction,back,s):
    f=unit(direction)
    normal=unit(back-f*np.dot(back,f))
    index=-s*unit(np.cross(normal,f))
    return f,normal,index
def blend_pose(side,pose):
    src,dst,u,fall=pose
    start=joints(side,src);finish=joints(side,dst)
    o,e,w,d,n,f,oppose=(lerp(x,y,u) for x,y in zip(start,finish))
    u2=u*u*(3.-2.*u)
    f=lerp(start[5],finish[5],u2)
    if side<0:
        if dst=='point':
            w+=np.array([-3.61,-7.466,4.594])*fall
            e+=np.array([-3.815,-3.812,1.718])*fall
            # Uncurl the index after the forearm clears the bar.
            f[0]=lerp(start[5][0],finish[5][0],smooth(.49,.94,u))
            d+=np.array([-.331,-.238,.182])*fall
        if dst=='raise':
            w+=np.array([-.868,-.913,.841])*fall
    # Solve both bone lengths, keeping the elbow on the original side.
    lengths=lambda q:np.array([np.linalg.norm(q[j+1]-q[j]) for j in (0,1)])
    L,R=lerp(lengths(start),lengths(finish),u)
    sep=np.linalg.norm(w-o)
    axis=unit(w-o)
    w=o+axis*min(sep,L+R-.023)
    sep=np.linalg.norm(w-o)
    foot=np.clip((L*L-R*R+sep*sep)/(2.*sep),-L,L)
    elbow=o+axis*foot+unit(e-o-np.dot(e-o,axis)*axis)*np.sqrt(max(0.,L*L-foot*foot))
    return o,elbow,w,d,n,f,oppose
def joints(side,pose):
    if isinstance(pose,tuple):return blend_pose(side,pose)
    elbow,wrist,fore,top,flex,oppose=POSES[pose][0 if side<0 else 1]
    origin=np.array([19.49*side,-13.275,-6.151])
    if pose=='point' and side<0:origin+=np.array([.08,-3.22,.712])
    elbow,wrist,fore,top=map(lambda v:np.array(v,dtype=float),(elbow,wrist,fore,top))
    if LOOK.get('wardrobe')=='flight':
        origin[1]-=2.747
        if pose=='idle' or (pose=='raise' and side>0):
            if side<0:
                wrist+=np.array([-1.187,2.674,-.356])
                fore=np.array([.279,-.071,.941])
                flex=(.268,.316,.385,.409)
            else:
                wrist+=np.array([1.14,2.985,-.184])
                fore=np.array([-.308,-.104,.938])
                flex=(.241,.273,.346,.37)
        rest=LOOK.get('rest_pose')
        if rest=='braced':
            # Both elbows carry weight. Let the palm rest along the
            # inward sloping upper thigh instead of reaching past it.
            origin[0]+=.81*side
            if pose=='idle' or (pose=='raise' and side>0):
                elbow+=np.array([3.771*side,-.369,1.344])
                if side<0:
                    wrist+=np.array([-1.752,-.361,-2.194])
                    fore=np.array([.487,-.04,.811])
                    top=np.array([-.374,.911,.181])
                    flex=(.317,.38,.436,.506)
                else:
                    wrist+=np.array([2.136,-.173,-.483])
                    fore=np.array([-.477,-.074,.866])
                    top=np.array([.404,.935,.193])
                    flex=(.266,.357,.383,.413)
        elif rest=='inward':
            if pose=='idle' or (pose=='raise' and side>0):
                elbow+=np.array([.667*side,.154,1.161])
                wrist+=np.array([-1.765*side,.42,.513])
                if side>0:
                    fore=np.array([-.611,-.139,.823])
                    top=np.array([.216,.931,.295])
                    flex=(.213,.237,.302,.378)
                else:
                    fore=np.array([.488,-.14,.829])
                    top=np.array([-.257,.911,.161])
                    flex=(.186,.195,.253,.316)
    if pose=='folded':
        wrist[0]+=4.581
        wrist[1]-=.535
    if pose=='point' and side>0:wrist[1]-=3.035
    if pose in ('idle','folded') or (pose=='raise' and side>0):
        wrist[1]+=REST[side]
    return origin,elbow,wrist,fore,top,np.array(flex),oppose
def mitten(a,s,pose):
    _,elbow,wrist,fore,top,flex,oppose=joints(s,pose)
    f,n,i=vector_frame(fore,top,s)
    side='R' if s<0 else 'L'
    key='60   '+side+' hand'
    skin=color((116,78,64))*undertone()
    shaft=unit(wrist-elbow)
    wrist=wrist+shaft*.175
    path=[]
    for length,radial,high,wide,deep in [(-3.1,.0,.0,3.48,2.552),(-1.3,.0,.0,3.437,2.419),(.4,.0,.0,3.209,2.34),
                                         (2.5,.093,.12,3.549,2.232),(5.37,.209,.194,3.921,2.13),
                                         (7.31,.241,.176,4.123,1.853),(8.41,.376,.006,3.43,1.289),(8.77,.476,-.09,1.74,.866)]:
        path.append([*(wrist+max(0.,length)*f+min(0.,length)*shaft+radial*i+high*n),wide,deep])
    loft(a,key,path,skin,SKIN,axis=i,power=.786,amount=.036,ny=29,nx=31)
    for j in range(4):
        k=[.943,1.,.908,.776][j]
        radius=[1.008,1.032,.968,.859][j]
        lateral=[3.058,1.104,-.717,-2.483][j]
        outward=[.011 if flex[0]<.1 else .184,.036,-.087,-.215][j]
        bend=flex[j]
        base=wrist+f*[7.581,7.834,7.493,6.847][j]+i*lateral+n*(.21-.097*abs(j-1.3))
        p=[base-f*1.61,base]
        lengths=[1.68,1.81,1.03,1.037,.92,.994,.75]
        for z,L in enumerate(lengths):
            theta=bend*[.41,.85,1.63,2.23,2.72,3.08,3.52][z]
            theta+=.003 if j==0 and bend<.2 else .03
            extra=outward*(1.-min(1.,bend*1.35))*(.664+.044*z)
            direction=unit(f*np.cos(theta)-n*np.sin(theta)+i*extra)
            p.append(p[-1]+k*L*direction)
        digit(a,j,np.stack(p),radius,side,n)
    # The thumb leaves the heel of the palm, projects through the web
    # and rotates away from the observer during opposition.
    path=[]
    for L,I,H,DF,DI,DH in [(1.23,1.17,-.98,0.,0.,0.),(2.67,2.49,-.959,0.,0.,0.),(3.71,3.68,-1.212,.148,-.211,-.31),
                          (4.99,4.866,-1.66,.297,-.805,-.731),(6.639,5.74,-2.461,.452,-1.918,-.821),
                          (8.091,6.271,-3.243,.783,-3.016,-.803),(9.46,6.387,-3.864,1.07,-4.517,-.126)]:
        path.append(wrist+f*(L+DF*oppose)+i*(I+DI*oppose)+n*(H+DH*oppose))
    digit(a,4,path,1.243,side,unit(i+.43*n))
def decorate(a,key,P,N,facing,tag_a,tag_b):
    # Locate the outside of the cloth after shoulder rotation, then sample
    # the same vertex lattice as the sleeve. All decals stay on the folds.
    n=len(P[0])-1
    mid=len(P)//2
    idx=np.argmax(N[mid,:n]@facing)
    rows=np.arange(28,55);cols=(idx+np.arange(-6,7))%n
    if np.dot(np.cross(P[mid,cols[-1]]-P[mid,cols[0]],P[23,idx]-P[49,idx]),facing)<0:cols=cols[::-1]
    q=P[rows[:,None],cols];out=N[rows[:,None],cols]
    a.surface(key,q+out*.181,RIB,WEB)
    for j,tag in enumerate((tag_a,tag_b)):
        r=slice(1+12*j,14+12*j)
        p=q[r,1:-1]+out[r,1:-1]*.237
        u,v=np.meshgrid(np.linspace(0.,1.,p.shape[1]),np.linspace(0.,1.,p.shape[0]))
        a.surface(key,p,TEXT,(.764,.728,.717),atlas(tag,u,v))
    for k in (0,-1):a.seam(key,q[:,k]+out[:,k]*.23,.068,LEATHER)
def uniform(a,s,pose,red):
    origin,elbow,wrist,fore,top,flex,oppose=joints(s,pose)
    side='R' if s<0 else 'L'
    key='50   '+side+' sleeve'
    along=unit(elbow-origin);forearm=unit(wrist-elbow)
    out=np.array([s,.0,.0])
    if abs(np.dot(along,out))>.895:out=np.array([.0,0.,1.])
    upper=[]
    for u,r,t in [(-.189,1.12,1.22),(-.151,4.677,5.01),(-.07,6.298,6.574),(.019,7.189,7.566),
                  (.174,7.348,7.283),(.364,7.176,7.332),(.511,6.843,6.93),(.675,6.319,6.639),
                  (.8,6.66,6.714),(.919,6.38,6.389),(1.,6.02,5.918),(1.127,4.188,4.434),(1.167,.978,1.187)]:
        p=lerp(origin,elbow,u)
        p+=out*.752*np.sin(np.pi*u)
        pad=1.+(.095 if not red else .071)*smooth(-.13,.177,u)
        upper.append([*p,r*pad,t*pad])
    P,N,X=loft(a,key,upper,color((124,130,123)),SOFT,out,power=.913,amount=.496,ny=76,nx=53)
    band(a,key,P,N,3,12,BORDER,.197,WOVEN)
    band(a,key,P,N,15,21,SHELL,.201)
    band(a,key,P,N,46,49,BORDER,.106,SATIN)
    band(a,key,P,N,55,61,LEATHER,.138,RIB)
    for col in (3,8,18,27,41):a.seam(key,P[4:67,col]+N[4:67,col]*.103,.057,LEATHER)
    active=(pose=='point' or (isinstance(pose,tuple) and pose[1]=='point' and pose[2]>.51)) and s<0
    facing=unit([s*.891,.206 if active else .023,.441])
    if s<0:decorate(a,key,P,N,facing,'blue','red')
    else:
        j=np.arange(29,53);k=(np.arange(-6,7)+np.argmax(N[40]@facing))%52
        p=P[j[:,None],k]+N[j[:,None],k]*.174
        a.surface(key,p,RIB,BORDER)
        a.seam(key,p[1],.097,WEB)
    key='51   '+side+' gauntlet'
    front=unit(top-forearm*np.dot(forearm,top))
    lower=[]
    for u,r,d in [(-.187,.86,.61),(-.139,4.166,4.178),(-.038,5.728,5.849),(.084,6.13,6.167),
                  (.242,6.422,6.104),(.407,6.463,5.932),(.57,5.885,5.706),(.636,6.134,5.635),
                  (.749,5.473,5.261),(.834,5.212,4.88),(.928,5.099,4.943),(1.,5.103,4.799)]:
        p=lerp(elbow,wrist,u)+front*.329*np.sin(u*np.pi)
        pad=1.+(.066 if not red else .059)*smooth(.882,.56,u)
        lower.append([*p,r*pad,d*pad])
    P,N,X=loft(a,key,lower,color((133,136,128)),SOFT,front,power=.899,amount=.52,ny=76,nx=51)
    band(a,key,P,N,8,11,LEATHER,.081)
    band(a,key,P,N,37,40,BORDER,.112)
    band(a,key,P,N,57,73,BORDER if red else WEB,.126,WOVEN)
    band(a,key,P,N,69,75,SHELL if red else LINER,.169,SOFT)
    for col in (1,13,24,43):a.seam(key,P[13:73,col]+N[13:73,col]*.103,.06,STITCH)
    a.disk(key,wrist-forearm*.28,4.417,.591,LINER,WOVEN,forearm,32)
    normal=unit(np.cross(forearm,front))
    rot=np.stack([normal,forearm,front],axis=1)
    a.box(key,X[62]+front*5.11,(2.803,3.879,.859),.257,LEATHER if not red else BORDER,SOFT,rot)
    if not red and s==1:
        # Pressure watch sits just beyond the last stitched cuff.
        a.disk(key,X[63]+front*5.714,2.01,1.26,BLACK,HARD,front,31)
        a.disk(key,X[63]+front*6.379,1.802,.339,METAL,HARD,front,31)
        a.disk(key,X[63]+front*6.626,1.547,.205,WEB,GLASS,front,31)
def savepose(pose='idle',main=True):
    red=LOOK.get('wardrobe')=='flotation'
    su=Outfit();ha=Outfit()
    for s in (-1,1):
        uniform(su,s,pose,red)
        mitten(ha,s,pose)
    handshape.skin(ha)
    gain=undertone()*(1.027 if red else 1.286)
    for key,V,_ in ha.groups:
        V[:,6:9]*=gain
    for actor,part in [(su,'sleeves'),(ha,'hands')]:
        name=part if main else part+'_'+pose
        actor.save(ASSETS/(name+'.npz'))
def fit_rest(pose):
    # Close the chain at the wrist, rather than moving an already detached
    # hand mesh. This keeps the seal, watch, nails and bent elbow together.
    # Separate hands get independent offsets, clasped hands share one.
    field=heightmap(ASSETS/'trousers.npz')
    REST.update({1:0.,-1:0.})
    record=[]
    target=-.154
    for step in range(3):
        start=Outfit()
        for s in (-1,1):mitten(start,s,pose)
        handshape.skin(start)
        heights={}
        for s,label in ((-1,'R'),(1,'L')):
            base=np.concatenate([v[:,:3] for name,v,f in start.groups if '   '+label+' ' in name])
            heights[s]=float(field(base).min(initial=100.))
        if step==0 and max(heights.values())>5.5:raise ValueError('Check seated wrist targets')
        record.append(dict(heights_cm=heights,wrist_offset_cm=REST.copy()))
        values={s:target-d for s,d in heights.items()}
        if pose=='folded':values={s:max(values.values()) for s in heights}
        if max(map(abs,values.values()))<.055 or step==2:break
        for s,amount in values.items():
            REST[s]+=float(np.clip(amount,-1.75,1.75))
            if abs(REST[s])>2.75:raise ValueError('Seated wrist correction outside reach')
    result=dict(pose=pose,grid_mm=10./12.,target_cm=target,history=record,wrist_offset_cm=REST)
    evidence('contact_fit').write_text(json.dumps(result,indent=2)+'\n','utf8')
    print('Wrist heights / offset',heights,REST,flush=True)
def load_rest():
    data=json.loads(evidence('contact_fit').read_text('utf8'))
    REST.update({int(k):float(v) for k,v in data['wrist_offset_cm'].items()})
def bake():
    if LOOK['wardrobe']=='flotation':
        fit_rest('folded')
        savepose('folded')
        for tag in ('held','point','grab'):savepose(tag,False)
    else:
        from seated import legs,waist
        a=Outfit();legs(a);waist(a);a.save(ASSETS/'trousers.npz')
        fit_rest('idle')
        savepose('idle')
        savepose('raise',False)
if __name__=='__main__':bake()

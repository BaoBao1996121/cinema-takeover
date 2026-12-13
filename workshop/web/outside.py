"""Compile the lift, weather surveys, port and time data. Film not required."""
import ast
import numpy as np
from meshpack import ASSET, ROOT, Bundle
import airspace as A
import spans, weather

def sun():
    return next(ast.literal_eval(x.value) for x in ast.parse((ROOT/'skyride.py').read_text(encoding='utf-8-sig')).body
                if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='SKY_SUN')

def lens(cam):
    return np.r_[*cam]
def inlet(s,key,size):
    from PIL import Image
    terrain=Image.open(weather.FOLDER/'inlet.png').resize((size,size),Image.Resampling.LANCZOS)
    # R encodes height in half metres. Lossy chroma can raise the deck
    # through the road. WebP alpha is the independent lossless channel.
    terrain.putalpha(terrain.getchannel('R').point(lambda v:255-v))
    s.picture(key,terrain,82)

def flight():
    s=Bundle('ascent')
    direction=sun()
    with np.load(ASSET/'weather'/'printer.npz') as grade:
        for k,c in A.edit.by_shot.items():
            light=np.array(direction[k])
            s.json('sky'+str(k),dict(weather.optics(k),sun=light/np.linalg.norm(light)))
            rail=[]
            for n in range(c.start,c.end):
                friends=A.others(k,n)
                peers=[list(o[:3])+list(A.omega(o[3])) for o in friends]
                while len(peers)<2:peers.append([0.,0.,24000.,1.,0.])
                a=max(c.start,n-.23)
                b=min(c.end-1,a+.46)
                a=b-.46
                h=A.height(k,n)
                rail.append(np.r_[lens(A.film(k,n)),h,A.drive(k,n),A.shoe(k,n),A.halo(k,n),
                                  len(friends),*peers,grade[str(k)][n-c.start],
                                  lens(A.film(k,a)),lens(A.film(k,b)),h-A.height(k,a),h-A.height(k,b)])
            s.array('rail'+str(k),rail,'<f4')
            s.mesh('bundle'+str(k),spans.bundle(k))
    s.mesh('guide',spans.guide())
    s.mesh('convoy',spans.convoy())
    s.model('car7',ASSET/'car07.npz')
    s.model('crown',ASSET/'pier'/'crown.npz')
    s.model('collector',ASSET/'pier'/'collector.npz')
    s.picture('book',ASSET/'lift_book.png',92,.5,aniso=4)
    s.picture('ceramic',ASSET/'ceramic.png',88,1.,wrap=True,aniso=4)
    s.picture('survey8',weather.FOLDER/'high08.png',93)
    inlet(s,'inlet',512)
    s.picture('marine',weather.FOLDER/'marine.png',90,.375)
    return s

def surveys():
    s=Bundle('clouds')
    for k in (10,12,14):
        s.picture('survey'+str(k),weather.FOLDER/f'high{k:02}.png',93)
    s.model('car2',ASSET/'car02.npz')
    return s

def detail():
    s=Bundle('livery')
    s.picture('bookHD',ASSET/'lift_book.png',94,1.,aniso=8)
    inlet(s,'inletHD',1536)
    s.picture('marineHD',weather.FOLDER/'marine.png',92,1.)
    return s

def yard():
    s=Bundle('port')
    names=['rustica','pier','dock','platform','tower','service','arch','horizon','busy','clear','sled']
    for label in names:
        f=ASSET/'pier'/(label+'.npz')
        if f.exists():s.model(label,f)
    s.picture('labels',ASSET/'pier'/'labels.png',95,aniso=4)
    for f in sorted((ASSET/'pier').glob('road_*.npz')):
        s.model(f.stem,f)
    return s

def bustle():
    from convoy import Fleet
    from vents import clouds
    f=Fleet()
    s=Bundle('harbour')
    for k in (15,28):
        c=A.edit.by_shot[k]
        batches=[]
        sizes=[]
        jets=[]
        for n in range(c.start,c.end):
            if n==c.start or k==15:
                groups,m=f.matrix(k,n if k==15 else 0)
                batches.append(m)
            p=clouds(k,n)
            sizes.append(len(p))
            jets.append(p)
        s.json('gang'+str(k),groups)
        s.array('run'+str(k),np.array(batches,dtype='f').astype('<f2').view('<u2'),'u2',delta=True)
        s.array('jets'+str(k),np.concatenate(jets).astype('<f2').view('<u2'),'u2')
        s.json('counts'+str(k),np.cumsum([0]+sizes))
    with np.load(ASSET/'pier'/'rolls.npz') as a:
        s.array('rolls',a['rolls'],volume=True,wrap=True,mip=True)
    return s

BUNDLES=dict(ascent=flight,clouds=surveys,port=yard,harbour=bustle,livery=detail)

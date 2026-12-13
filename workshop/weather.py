"""Art direction for the launch site and high-level scattering volumes.
Cloud charts are cylindrical around an east-west axis. Axes are metres in
absolute space, independent of the position of the moving platform.
"""
from pathlib import Path
import math
import numpy as np

FOLDER=Path(__file__).resolve().parent/'asset'/'weather'
# east heading, elevation bounds around central axis, lateral tangent limit,
# centre height, base distance, film illumination base and key.
CHART={
 8: (-19.,.418,1.695,.44,483.,3265., (139,168,174),(42,41,41)),
 10:(11.,-.221,1.587,1.12,275.,4415., (120,154,170),(39,32,26)),
 12:(33.,.036,1.574,.42,273.,3720., (109,145,160),(73,63,53)),
 14:(21.,.735,1.881,.68,2663.,4880., (121,156,164),(78,67,54)),
 15:(0.,-.252,1.72,1.26,4.,3290.,(178,206,209),(39,31,22)),
 28:(0.,-.252,1.72,1.26,4.,3290.,(174,200,207),(31,29,23))}
def optics(k):
    angle,low,high,slant,level,radius,rgb,glow=CHART[k]
    x=math.radians(angle)
    r=np.array((math.cos(x),math.sin(x),0.))
    d=np.array((-math.sin(x),math.cos(x),0.))
    return dict(cloudPivot=(0.,-55.,level),cloudRig=(low,high,slant,radius),
                cloudEast=r,cloudNorth=d,skyBase=np.array(rgb)/255.,skyTint=np.array(glow)/255.)
def load():
    import gpu as g
    from PIL import Image
    store={}
    for k in (8,10,12,14):
        path=FOLDER/('high%02d.png'%k)
        a=np.array(Image.open(path).convert('RGB'))
        store[k]=g.Tex(a.shape[1],a.shape[0],32849,data=a,mip=True)
    for name in ('inlet','marine'):
        a=np.array(Image.open(FOLDER/(name+'.png')).convert('RGB'))
        store[name]=g.Tex(a.shape[1],a.shape[0],32849,data=a,mip=True)
    store[15]=store[28]=store[10]
    return store

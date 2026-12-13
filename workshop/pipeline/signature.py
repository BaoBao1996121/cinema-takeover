"""Optional fine detail following a fitted head. No image cards.

The frames are closed rounded rims. A thin highlight on the inside of
each lens is separated from the cornea. The arms turn above the earpiece.
"""
from craftwear import *
from cast_profile import LOOK
from headform import V

def optical(a):
    key='81   Eyeglass frame'
    bridge=V[168]
    d=V[263,0]-V[33,0]
    scale=np.clip(d/9.,.916,1.083)
    pivot=np.array([bridge[0],bridge[1]-.559,bridge[2]+.777])
    frame=color((67,71,72))
    trim=color((116,121,125))
    for s in (-1,1):
        def shape(t,r,y=.0):
            X=r*(2.774+.184*np.sin(t))*xp(np.cos(t),.736)
            Y=r*1.756*xp(np.sin(t),.821)+y
            Z=-.392-.164*X-.041*(X*X)-.013*Y*Y+.048*Y
            return pivot+vector(s*(3.53+X),Y,Z)*scale
        angle=np.linspace(.0,TAU,106)
        a.seam(key,shape(angle,1.),.103,frame,22,9)
        a.seam(key,shape(angle,.98)+[0,.0,.069],.049,trim,22,7)
        arc=np.linspace(-.212,3.05,53)
        a.seam(key,shape(arc,1.024,.038),.113,DARK,22,7)
        a.seam(key,shape(np.linspace(.728,1.427,22),.942)+[0.,0.,.051],.032,SILVER,22,6)
        # Nose pad and fine temple. The body tapers towards the helix.
        a.seam(key,spl([[s*1.29,2.58,5.941],[s*1.33,2.139,5.298],[s*1.396,2.219,4.517]],np.linspace(0.,1.,13)),.061,trim,22)
        a.ellipsoid(key,[s*1.18,2.123,4.833],[.171,.347,.319],22,color((65,53,45)),mat3(-11.,3.,s*19.),19,13)
        start=shape(.327,1.)
        arm=spl([start,[s*6.856,3.458,4.679],[s*7.36,3.582,3.712],[s*8.,3.331,1.224],[s*8.487,3.157,-1.767],[s*8.294,2.963,-4.189],[s*8.013,2.81,-5.426],[s*7.963,1.933,-6.127],[s*7.744,.866,-6.863]],np.linspace(.0,1.,53),True)
        a.tube(key,arm,.134,.159,trim,22,9,.673,(.0,1.,.0))
        a.seam(key,arm[4:29]+[.063*s,.103,0.],.047,SILVER,22,7)
        a.tube(key,arm[-19:],.161,.141,BLACK,22,8,.714,(.0,1.,.0))
        a.disk(key,arm[7],.167,.241,trim,22,(s,0.,0.),15)
        a.box(key,arm[6],(.246,.366,.827),.072,trim,22,mat3(.0,s*27.,0.))
    bridge=spl([[-1.26,3.212,5.963],[-.943,3.37,6.114],[0.,3.64,6.26],[.943,3.37,6.114],[1.26,3.212,5.963]],np.linspace(.0,1.,31))
    a.seam(key,bridge-[0.,.437,.161],.101,frame,22,10)
def bake():
    a=Outfit()
    if LOOK.get('eyewear'):optical(a)
    if a.groups:a.save(ASSETS/'personal.npz')
if __name__=='__main__':bake()

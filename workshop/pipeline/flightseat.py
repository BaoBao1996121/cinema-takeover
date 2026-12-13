"""Seat and over-shoulder bar of the matched rider. All parts are solid geometry."""
from craftwear import *

def upholstery(a):
    key='30   Head restraint'
    suede=color((29,28,27))
    weave=color((35,35,33))
    a.box(key,(0,4.732,-20.014),(38.77,19.03,9.58),3.25,weave,WOVEN,steps=15)
    a.box(key,(0,4.732,-17.94),(37.92,18.47,6.78),2.97,suede,WOVEN,steps=14)
    # The front cushion is crowned, with a narrow sewn bead around the edge.
    t,r=np.meshgrid(np.linspace(0.,TAU,193),np.linspace(.001,1.,35))
    p=vector(18.52*r*xp(np.cos(t),.228),4.664+9.03*r*xp(np.sin(t),.326),
             -14.266-.37*r*r-.721*smooth(.862,1.,r)**2)
    p[:,:,2]-=.114*np.exp(-((abs(p[:,:,0])-11.02)/.188)**2)
    a.surface(key,p,WOVEN,suede)
    for j in (30,33):
        a.seam('31   Cushion piping',p[j],.087 if j==33 else .025,BLACK if j==33 else WEB,SOFT)
    for x in [-11.,11.]:
        t=np.linspace(-3.95,13.35,69)
        z=-14.289-.37*np.maximum(abs(t-4.65)/9.03,.6)**2
        line=vector(x,t,z)
        a.seam('31   Cushion piping',line,.046,WEB)
    a.box('32   Rear shell',(0.,3.9,-24.83),(38.89,18.76,2.73),1.34,METAL,SATIN)
    a.box('32   Rear shell',(0.,2.1,-26.958),(34.1,16.32,4.11),1.679,CLIP,HARD)
    a.box('32   Rear shell',(0.,2.1,-29.046),(21.9,10.16,.22),.107,BLACK)
    for j in range(10):
        a.box('33   Louvres',(0.,-1.3+.791*j,-29.214),(19.46,.359,.56),.116,METAL,HARD,mat3(-19.))
    for sign in [-1,1]:
        a.box('34   Slide',(sign*14.32,-14.,-24.69),(4.66,33.77,4.61),.702,METAL)
        a.box('34   Slide',(sign*14.32,-13.,-27.2),(1.973,31.85,.85),.326,LINER)
        for y in [-7.,-21.,-27.]:
            a.disk('34   Slide',(sign*14.32,y,-27.74),.66,.681,SILVER)
            a.disk('34   Slide',(sign*14.32,y,-28.11),.316,.17,BLACK,segments=7)
        a.decal('35   Service marking','caution',np.array([[19.46,-1.64,-20.36],[19.46,-1.64,-24.71],[19.46,-4.27,-24.71],[19.46,-4.27,-20.36]])*[sign,1.,1.])
    # Back, articulated foam side pads and seat base.
    a.box('36   Backrest',(0.,-37.92,-23.18),(50.3,61.2,10.1),3.4,BLACK,WOVEN)
    a.box('36   Backrest',(0.,-38.5,-28.64),(50.78,62.69,5.75),2.36,METAL)
    for i in range(7):
        a.box('36   Backrest',(0.,-12.3-i*8.08,-18.97),(41.,8.,4.61),2.29,WEB,WOVEN)
    a.box('37   Seat pan',(0.,-69.17,1.3),(56.81,9.16,50.99),3.14,CLIP,SATIN)
    a.box('37   Seat pan',(0.,-65.6,3.3),(51.86,8.11,48.48),4.,WEB,WOVEN)
    a.box('37   Seat pan',(0.,-74.13,1.3),(54.74,3.,49.59),1.1,METAL)
    for s in (-1,1):
        a.box('38   Side bolster',(s*24.,-35.,-16.5),(6.8,51.6,11.33),2.91,BLACK,WOVEN)
        a.box('38   Side bolster',(s*23.75,-62.65,4.8),(7.45,10.38,43.01),3.71,DARK,WOVEN)
        a.box('39   Hub carrier',(s*29.54,-40.6,-21.75),(4.996,61.,9.04),1.72,METAL)
        a.box('39   Hub carrier',(s*29.47,-42.5,-16.2),(3.81,52.,4.89),1.1,WEB)
        a.box('39   Hub carrier',(s*29.99,-41.9,-13.47),(2.62,45.55,1.156),.27,LEATHER)
        a.box('39   Hub carrier',(s*29.19,-65.9,4.22),(3.15,14.83,42.66),.978,METAL)
        a.box('40   Armrest',(s*31.3,-60.45,5.368),(7.21,5.26,35.85),1.812,DARK,RIB)
        a.box('40   Armrest',(s*31.3,-57.512,4.95),(7.35,3.33,35.16),1.49,CLIP,WOVEN)
        for x in [25.6,31.24]:
            y0=-8.
            a.disk('41   Pivot',(s*x,y0,-22.12),2.316,6.48,WEB,HARD,(s,0,0))
            a.disk('41   Pivot',(s*x,y0,-22.12),2.395,1.44,METAL,HARD,(s,0,0))
        a.box('41   Pivot',(s*31.67,-13.91,-21.7),(5.42,17.53,9.742),1.31,color((79,87,85)),HARD,mat3(-6.44))
        a.box('41   Pivot',(s*31.67,-19.91,-15.63),(3.97,14.4,7.6),1.03,CLIP,HARD,mat3(-12.86))
        a.box('42   Shell edge',(s*31.67,-13.916,-15.85),(2.85,4.,1.206),.354,DARK)
        for j in range(8):
            a.box('42   Shell edge',(s*(30.5+.335*j),-13.91,-15.19),(.156,3.15,.305),.044,METAL,steps=3)
        a.box('42   Shell edge',(s*31.67,-21.916,-11.82),(2.85,10.78,1.206),.34,DARK)
        a.box('42   Shell edge',(s*31.67,-20.8,-11.1),(2.15,7.2,.456),.218,LEATHER)
        a.box('43   Signal strip',(s*34.17,-20.94,-15.52),(2.78,11.61,4.7),.62,METAL,HARD,mat3(-16.))
        a.box('43   Signal strip',(s*34.17,-19.94,-12.25),(2.37,2.13,3.12),.226,WEB,HARD,mat3(-16.))
        a.disk('44   Pivot cap',(s*31.6,-8.35,-17.34),.761,.604,LEATHER)
        a.disk('44   Pivot cap',(s*31.6,-8.35,-17.02),.535,.178,CLIP,segments=6)
        for j in range(6):
            a.disk('45   Backrest fastener',(s*29.64,-27.-6*j,-12.77),.273,.361,SILVER,segments=12)
    # The exposed side of the release is a silver casting; the release
    # button and stencilled legend are recessed into a common faceted top.
    for s in (-1.,1.):
        c=np.array([s*34.941,-12.244,-20.53])
        side=mat3(x=-11.4)
        a.box('45b   Cheek casting',c,(2.646,14.936,9.904),1.28,color((94,99,99)),HARD,side,9)
        a.box('45b   Cheek casting',c+[s*.38,-7.157,1.602],(1.936,14.937,10.041),.84,METAL,HARD,side,7)
        # UVs wind with side so the legend reads correctly on both sides.
        basis=side@np.array([[0.,0.,s],[.0,1.,.0],[-s,.0,.0]])
        corners=(np.array([[-3.693,2.843,1.344],[3.693,2.843,1.344],[3.693,-2.843,1.344],[-3.693,-2.843,1.344]])@basis.T+
                 c+side@[0.,3.45,.0])
        a.decal('45b   Release legend','handle',corners,tint=(1.377,1.361,1.372))
        for rad,off,surface in [(1.018,.0,CHROME),(.904,.061,BLACK),(.788,.099,RED),(.159,.175,BLACK)]:
            a.disk('45b   Release legend',c+side@[s*(1.331+off),4.371,.0],rad,.181,surface,HARD,(s,0.,0.),32)
        c+=side@[s*1.56,-6.474,1.48]
        a.box('45c   Aisle lamp',c,(4.628,5.569,1.259),.317,LEATHER,HARD,basis)
        a.box('45c   Aisle lamp',c+basis@[0.,-.983,.407],(5.611,4.533,1.269),.316,CLIP,HARD,basis)
        a.box('45c   Aisle lamp',c+basis@[0.,-1.027,1.014],(4.263,2.954,.176),.054,WEB,HARD,basis)
        for x in (-1.,1.):
            a.disk('45c   Aisle lamp',c+basis@[1.817*x,2.063,.585],.198,.178,SILVER,HARD,(s,0,0),13)
        a.box('45c   Aisle lamp',c+basis@[0.,-3.378,1.187],(5.99,2.078,.438),.158,color((144,167,184)),LIGHT,basis,4)
        a.box('45c   Aisle lamp',c+basis@[0.,-2.51,1.144],(6.113,.397,.658),.142,LEATHER,HARD,basis,4)
def restraint(a):
    key='46   Hold-down bar'
    # Rounded rectangular extrusion, with parallel-transport cross-sections
    # through the tight radius at the chest. The lower bridge is continuous.
    data=[[23.45,-8.13,-22.04],[23.45,-8.11,-18.],[23.44,-8.081,-13.1],[23.417,-8.08,-5.62],
          [23.33,-8.2,-1.95],[23.3,-8.669,.09],[23.148,-9.89,1.87],[23.07,-15.13,7.51],
          [23.01,-20.07,13.348],[22.72,-21.71,15.19],[22.16,-23.32,16.557],[21.09,-24.68,17.36],
          [19.76,-25.476,17.87],[17.827,-25.89,18.098],[13.61,-25.973,18.16],[5.5,-25.99,18.18],[0.,-25.99,18.18]]
    for sign in [-1,1]:
        pts=np.array(data)*[sign,1,1]
        # Align section axes through the bottom bend using the outward
        # normal of the bar. A planar bevel runs all the way around.
        line=spl(pts,np.linspace(0.,1.,111),arc=True)
        t=strip_normal(line)
        f=unit(vector(0.,smooth(-22.,-8.,line[:,1]),smooth(-8.,-19.,line[:,1])))
        f=unit(f-t*np.sum(f*t,axis=1,keepdims=True))
        r=unit(np.cross(t,f))
        outline=np.array([[-.98,-1.22],[.98,-1.22],[1.34,-1.19],[1.496,-1.07],[1.537,-.91],[1.537,.913],
                          [1.501,1.038],[1.374,1.176],[1.16,1.24],[-1.16,1.24],[-1.374,1.176],[-1.501,1.038],
                          [-1.537,.913],[-1.537,-.91],[-1.496,-1.07],[-1.34,-1.19],[-.98,-1.22]])
        p=line[:,None,:]+r[:,None,:]*outline[None,:,0:1]+f[:,None,:]*outline[None,:,1:2]
        a.surface(key,p,HARD,color((48,55,56)),wrap=True)
        for j in (7,10):
            a.seam('47   Bar chamfer',p[:,j],.046,color((103,110,103)),HARD)
        a.box('48   Hinge',(sign*23.44,-7.732,-21.03),(3.28,3.25,3.85),.371,METAL)
        a.box('48   Hinge',(sign*23.44,-6.25,-21.25),(3.05,1.36,2.14),.265,color((111,122,119)))
        a.box('48   Hinge',(sign*23.44,-6.597,-19.06),(2.17,.372,1.46),.174,CHROME)
        rot=mat3(-44.21)
        a.box('49   Grip insert',(sign*21.67,-19.09,12.97),(2.67,6.448,1.27),.256,color((106,118,114)),HARD,rot)
        for j in range(5):
            a.box('49   Grip insert',np.array([sign*21.67,-19.09,12.97])+rot@[0.,-1.56+.735*j,.66],
                  (2.32,.095,.142),.043,WEB,HARD,rot@mat3(z=22.*sign),steps=3)
    a.box('50   Latch',(0.,-26.16,19.42),(15.46,2.32,1.971),.433,LINER)
    a.box('50   Latch',(0.,-25.929,20.29),(14.12,1.51,.637),.283,color((119,124,116)))
    for s in [-1,1]:a.disk('50   Latch',(s*6.17,-25.93,20.59),.211,.161,CLIP,segments=12)
def bake():
    a=Outfit();upholstery(a);restraint(a);a.save(ASSETS/'chair.npz')
if __name__=='__main__':bake()

"""Timed steam releases at the surveyed vents. All source positions are in
station coordinates. The field is evaluated from shot time, even on a seek.
There is no view-space plate and no forward-only particle integration.
"""
import math
from math import cos,sin,pi
import numpy as np
import gpu as g
from portrait import src,ROOT
from airspace import smooth
X,Y,Z=224,160,104
EDGE=.32
# One record: advected centre, optical weight, ellipsoid radii and a phase.
def clouds(k,n):
    jets=[]
    def puff(p,r,a,phase=0.):
        if a>.0001 and min(r)>.0:
            x,y,z=p
            if k==28:
                # Let the cloud tops separate where the guide rail emerges.
                if y < -12. and abs(x)>11.:
                    z+=.611*smooth(29082.,29098.,n)*(1.-smooth(29102.,29111.,n))
                    if x>7.:z+=(.91-.127*(x-14.)**2)*.512*smooth(12.,15.,x)*(1.-smooth(20.,23.,x))
                if y< -12.3:
                    # Pressure spreads across the road before it climbs.
                    plane=1.-smooth(29110.,29119.,n)
                    upper=smooth(12.,17.,abs(x))
                    z-=plane*upper*(.691+.342*sin(phase))+.43*smooth(29118.,29136.,n)
                    z-=smooth(29113.,29129.,n)*5.76
                    y-=smooth(29087.,29107.,n)*.677
                    if abs(x)>12. and 29094.<n<29125.:
                        z-=1.64*smooth(29094.,29109.,n)*(1.-smooth(29114.,29125.,n))
                    if x< -15. and y< -18.:
                        z+=.936*smooth(29084.,29097.,n)*(1.-smooth(29101.,29112.,n))
                elif abs(x)>18.:
                    z-=1.371
                    sweep=smooth(29112.,29128.,n)
                    x+=sweep*8.421*(1 if x>0 else -1)
                    z-=sweep*9.27
                    a*=1.-.914*sweep
                    z-=(2.383 if x<0. else 1.461)*smooth(29104.,29121.,n)
                if y< -10.:
                    a*=1.-.997*smooth(29115.,29131.,n)
                    # Backwash rolls over the terminal before it is swept
                    # outward. Preserve the two separate burning streams.
                    front=smooth(29095.,29110.,n)*(1.-smooth(29115.,29124.,n))
                    z+=front*(.861+1.352*sin(phase*.41+.29*x))*smooth(6.,16.,abs(x))
                    if n>29115.:
                        t=smooth(29115.,29128.,n)
                        x+=(1 if x>0 else -1)*t*smooth(6.,12.,abs(x))*4.611
                        z-=t*2.41
                    z-=smooth(29114.,29127.,n)*1.943
                    if abs(x)>12.:
                        mid=smooth(29094.,29106.,n)*(1.-smooth(29112.,29122.,n))
                        z-=mid*1.251
                        x+=mid*.834*(1 if x>0. else -1)
                    if abs(x)>11.8 and x>0.:
                        # The near right-side socket opens up before the left.
                        x+=1.74*(1.-smooth(29099.,29113.,n))
                    if y< -16.1 and abs(x)>13. and abs(x)<16.:
                        z-=.723*(1.-smooth(29101.,29109.,n))
            jets.append((x,y,z,a,*r,phase))
    def chimney(x,y,z,rise,w,depth,weight,q,count=5,veer=0.,drift=0.,rate=1.):
        # World velocity, increasing radius and the thinning upper edge
        # are independent of the inspection camera.
        phase=q*.718+.071*rate
        for i in range(count):
            u=((i+.7)/count+phase+time*rate*.386)%1.
            f=.409+.894*u
            dx=cos(5.267*i+phase+u*5.48)*.328*w
            dy=sin(2.88*i+phase+u*4.06)*.341*depth
            alpha=smooth(.0,.153,u)*(1.-smooth(.569,1.,u))
            puff((x+dx+veer*u,y+dy+drift*u,z+u*rise),
                 (f*w,f*depth,(.63+.839*u)*rise*1.77/count),
                 weight*alpha*(1.34-.687*u),q+i*.37)
    if k==15:
        time=(n-28381.)/24.
        # Left-hand vent rising in front of the lower guide, drifting
        # into the side of the silvery cladding and the left stair landing.
        chimney(-14.813,-16.56,-1.097,9.416,1.741,1.867,1.142,1.6,6,-.599,.607,.89)
        chimney(-15.124,-15.923,-.403,7.32,.857,.797,.497,1.1,6,.268,.108,1.42)
        chimney(-10.312,-15.729,.713,6.626,1.436,1.221,.837,17.66,6,-.66,-.788,.944)
        chimney(-8.841,-15.486,-1.649,4.118,.824,.79,.593,3.9,5,-1.68,-.489,1.186)
        puff((-18.98,-17.933,-.371),(6.435,2.571,1.621),1.242,5.081)
        puff((-22.877,-15.913,1.554),(3.911,2.671,3.419),.473,4.217)
        puff((-21.001,-17.17,.0),(3.91,1.15,1.311),.247,.63)
        puff((-18.21,-18.987,-.864),(2.641,1.741,1.214),.724,.416)
        puff((-15.183,-17.631,3.857+cos(.781*time)*.612),(1.267,1.232,1.866),.771,1.938)
        puff((-10.838,-15.763,3.561+sin(time*.894)*.695),(1.326,1.147,1.737),.711,.371)
        puff((23.738,-15.977,4.331),(3.818,3.137,3.348),.421,7.691)
        puff((-9.539,-16.134,2.124+math.sin(time*1.02)),(2.731,1.871,3.212),.403,9.194)
        puff((-16.873,-15.489,.518),(3.233,2.012,1.341),.633,4.421)
        puff((22.462,-14.826,4.122+.522*math.cos(time*.446)),(4.253,4.077,3.811),.427,8.439)
        puff((13.073,-15.538,.677),(2.136,1.421,1.667),.519,7.621)
        puff((-14.751,-17.17,-.219),(2.714,1.566,1.422),.319,6.127)
        chimney(-24.692,-13.246,-1.412,9.374,2.633,1.893,.343,6.119,6,.62,.644,.604)
        chimney(-18.53,6.137,.016,10.372,4.07,3.717,.768,4.914,5,-3.2,-1.066,.528)
        chimney(-24.73,4.161,1.113,9.735,3.61,3.287,.646,8.561,6,-1.33,.17,.638)
        chimney(14.731,12.24,1.092,16.92,5.937,4.716,.821,7.223,6,-1.142,-.217,.417)
        chimney(8.914,-14.317,-1.261,5.661,1.37,1.286,.35,7.44,6,-1.214,-.19,1.104)
        chimney(14.49,-15.984,-1.31,5.013,2.127,1.691,.646,8.323,5,1.479,.061,.897)
        puff((20.661,-16.773,.487),(6.164,1.891,1.196),.53,8.361)
        puff((19.68,-16.452,.189),(5.262,2.147,2.218),.539,3.761)
        chimney(21.482,-14.97,-1.109,12.037,3.623,3.411,.573,3.191,6,6.411,.778,.574)
        chimney(21.71,-13.913,-1.321,8.173,2.861,2.831,.476,6.113,5,3.198,-1.145,.723)
        puff((24.967+1.516*sin(.941*time),-14.76,5.546+.644*time),(3.827,3.624,4.226),.364,4.043)
        puff((27.891,-12.531,7.451+time),(3.081,3.114,4.578),.226,12.388)
    elif k==28:
        time=(n-29069.)/24.
        flare=smooth(29083.,29109.,n)
        lunge=smooth(29096.,29113.,n)
        leap=smooth(29100.,29129.,n)
        late=smooth(29113.,29154.,n)
        for si,s in enumerate((-1,1)):
            skew=.0 if s<0 else .51
            v=time+skew*.3
            # Bank behind the car. The front bank has a cooler base because
            # it is in shadow below the boarding bridge, facing the viewer.
            for i in range(8):
                q=1.58*i+s*.91
                x=13.443+i*2.186+.62*sin(q+v*2.)
                y=5.761+cos(2.11*i)*4.13
                sw=1.3*sin(v*2.932+i*1.636)
                z=4.337+1.53*i%3.173+sw+flare*1.651+leap*7.817
                puff((x*s,y,z),(4.174,7.207,4.921+.433*cos(q)),1.493,5.745+q)
                puff(((x-1.343)*s,y-3.,z+2.659),(3.611,4.228,2.979),1.013,3.842+q)
            puff((s*23.289,1.613,13.501+3.09*flare),(7.786,5.642,10.33),1.174,8.113+s)
            # A continuous curtain in the lower side slots, under several
            # discrete expanding vortices. Coverage and peaks differ left/right.
            low=2.713+1.832*flare+.711*skew
            puff((s*18.581,-15.817,.441),(7.919+2.331*flare,3.674,low),1.177,1.75+si)
            puff((s*19.429,-13.229,2.377),(7.23,3.181,2.381+2.613*lunge),1.359,.417+si)
            for i in range(8):
                q=i*1.733+si*5.01
                w=2.069+.474*cos(q)
                h=1.823+.57*sin(3.113*i+v*.761)+skew*.563+flare*.936
                x=11.916+i*1.593+.67*sin(q+v*1.674)-.95*flare
                y=-15.918-.741*cos(q+v*1.121)-1.841*lunge
                z=h+.61*sin(2.445*v+i*1.68)+.991*max(.0,16.-x)*.194
                swell=1.+.393*flare+.214*leap
                puff((x*s,y,z),(w*swell,2.927,2.243*swell),1.391,q)
                puff((x*s,y-.733,z+.526),(w*.79*swell,1.429,1.998*swell),1.341,q+.942)
            plume=1.059-.22*late
            for i in range(5):
                q=i*.745+s*4.341
                x=(17.463+cos(q*2.817+v*.947)*3.734+lunge*.974)
                y=-16.723+1.657*cos(q*4.922)-4.238*leap
                z=1.477+sin(v*3.112+q*3.71)+i*.417+2.133*flare+2.976*lunge+3.437*leap
                r=2.381+.863*sin(q+v*1.87)+1.314*lunge
                puff((x*s,y,z),(r,2.678+.676*flare,r*.875),1.195*plume,q)
            # Small billows torn off the banks. On the right they
            # recede into the space beyond the receding gangway.
            for j in range(13):
                q=j*2.387+s*2.34
                w=.824+(.5+.5*cos(q+v*1.9))*.881+.63*lunge
                x=11.783+(j%7)*1.99+.427*cos(q+v*2.142)+lunge*1.667
                y=-17.95-.841*sin(q+v*1.571)-lunge*2.49
                z=3.121+1.328*sin(v*1.63+q)+flare*.966+lunge*2.743+leap*5.564
                if x>15.4 and s>0:z+=1.85-.731*flare
                puff((x*s,y,z),(1.029*w,w,w*1.232),1.388,q-.249)
            # First distinct circular cap, overtaken by the running front.
            lx,ly=(17.918,-18.117) if s<0 else (16.987,-16.871)
            puff((s*(lx+lunge*1.719),ly-leap*3.539,
                  2.175+(1.171 if s>0 else .0)+2.14*flare+2.763*lunge+6.79*leap),
                 (2.883+.818*flare,2.913,2.997+.842*lunge),1.777,.413+s)
            cap=smooth(29087.,29103.,n)*(1.-smooth(29114.,29126.,n))
            if s<0:
                puff((-18.51-v*.82,-21.664+1.04*sin(v*1.829),5.661+3.81*lunge),
                     (2.37,3.371,3.034),1.541*cap,-9.363)
                puff((-13.52,-19.672,4.286+4.47*lunge),(2.85,3.891,3.41),1.634*cap,-10.723)
            else:
                puff((16.68+lunge,-21.646,2.723+3.18*lunge),(1.967,3.769,2.509),1.226*cap,7.873)
            # A faster pressure front rolls over the road from the well.
            for i in range(6):
                q=3.861*i+7.814*s
                wide=1.854+1.115*lunge+.629*sin(q+.611*v)
                x=10.187+i*2.888+sin(q+.376*v)*1.221
                y=-17.237-5.727*lunge-1.41*cos(q)
                z=-.717+.829*sin(q+v)+2.459*lunge+4.736*leap
                puff((s*x,y,z),(wide*1.641,wide*1.181,wide*1.369),1.591*flare,q)
            chimney(s*9.612,-16.103,-1.479,4.427+leap*8.94,1.174+2.343*lunge,1.811,1.23*flare,
                    2.781+s,5,-1.93*s,-1.94,2.123)
            puff((s*10.531,-16.432,-.492+leap*3.316),(3.149+2.114*lunge,2.233+1.643*lunge,1.8+2.071*lunge),
                 1.542*smooth(29079.,29102.,n),q)
            puff((s*16.701,-15.571,4.831+9.882*leap),(6.812,5.503,5.544),.892*leap,18.12+s)
            # Finer, individually advected rolls spilling out over the lip.
            for j in range(29):
                phase=3.43*j+si*6.831
                r=.552+.76*(.5+.5*sin(phase))+.619*lunge
                x=10.372+15.67*((.618*j+.046*si) % 1.)
                y=-18.291-4.866*lunge-1.22*sin(phase+v*1.513)
                z=.497+2.834*(.5+.5*cos(phase*2.26+v*1.872))+1.482*flare+2.671*lunge+4.813*leap
                puff((x*s,y,z),(1.14*r,r,r*1.173),1.624,phase+1.053)
            # Small fast vents in the service cabinets on either side.
            chimney(s*7.894,-17.518,-2.071,3.06+1.42*flare,.708,.645,.931,4.474+s,5,-.491*s,-.781,1.042)
            puff((s*4.131,-16.55,-.561),(.881,1.127,1.188),1.31*smooth(29087.,29096.,n),4.44+s)
            # Near the end steam disperses around the outside guides.
            # Less regular spacing on the front lip of the pit.
            for j in range(9):
                phase=s*5.663+j*2.043
                u=(time*.296+si*.397+.311*j)%1.
                x=11.774+1.121*j+1.43*sin(phase+v)
                y=-18.149-3.546*lunge-1.374*u
                z=-1.612+5.627*u+1.626*flare+1.462*lunge+5.409*leap
                w=.683+1.23*u+1.067*leap
                puff((s*x,y,z),(1.147*w,w,1.25*w),
                     1.272*smooth(.0,.14,u)*(1.-smooth(.732,1.,u)),phase)
            puff((s*24.233,-8.442,6.173+9.96*leap+4.608*late),(5.39,6.71,10.139),.735*lunge,4.164-s)
        # Centre vents start after the main banks.
        door=smooth(29087.,29097.,n)
        mid=smooth(29094.,29109.,n)
        for i in range(9):
            x=(i-4)*1.357
            h=1.091+sin(1.313*i+time*6.577)*.416+.584*mid+leap*1.198
            puff((x,-16.143-1.19*sin(i)-2.816*lunge,-1.114+1.11*mid+1.096*leap),
                 (1.514+mid,1.224+mid*1.381,h),
                 (door if i in (1,7) else mid)*1.144,5.19+i)
        for j in range(6):
            q=j*.739
            x=1.717*(j-2.5)
            puff((x,-17.716-.619*cos(q),-.328+.286*mid+.539*sin(q+time*5.37)),(.854,.886,1.041),1.771*mid,q)
        puff((.0,-14.67,-.79+leap*2.4),(8.912,4.371,1.016+2.787*leap),.993*mid,1.136)
        for i in range(6):
            x=(i-2.5)*4.449
            v=smooth(29102.,29119.,n)*(1.-smooth(29124.,29136.,n))
            puff((x,-17.88,2.736+4.951*v+cos(i+time)*1.313),
                 (4.362,2.336,6.281),v*(.032+.026*cos(i*1.753)),3.15*i)
    if len(jets)>256:raise ValueError('too many sources in a smoke group')
    return np.ascontiguousarray(jets,'f')

class Vents:
    def __init__(self):
        if not hasattr(g,'BindImageTexture'):
            g.gl('BindImageTexture',None,g.U,g.U,g.I,g.B,g.I,g.U,g.U)
        self.groups=g.ident(g.GenBuffers)
        with np.load(ROOT/'asset'/'pier'/'rolls.npz') as archive:
            rolls=archive['rolls']
            self.rolls=g.Tex(rolls.shape[2],rolls.shape[1],33321,data=rolls,wrap=True,mip=True)
        self.splat=g.Shader(None,src('vapour.comp'))
        self.light=g.Shader(None,src('vapour_light.comp'))
        def volume(fmt,layout):
            tex=g.Tex.__new__(g.Tex)
            tex.x=X;tex.y=Y;tex.k=g.T3;tex.tex=g.ident(g.GenTextures)
            g.BindTexture(g.T3,tex.tex)
            for p in (10242,10243,32882):g.TexParameteri(g.T3,p,33071)
            for p in (10241,10240):g.TexParameteri(g.T3,p,9729)
            g.TexImage3D(g.T3,0,fmt,X,Y,Z,0,layout,g.U8,None)
            return tex
        self.fill=volume(33321,g.RED)
        self.field=volume(32856,g.RGBA)
        self.key=None
    def run(self,s,k,n,h,cam,un,pier):
        on=False
        if k in (15,28) and not un['maquette']:
            # Reject if the entire volume lies behind the eye. This is
            # common after the carriage is released, during the pan up.
            p=cam[0]+[.0,.0,h]
            q=np.array([.0,-3.2,13.44])-p
            score=cam[1]@q+np.abs(cam[1])@[35.84,25.6,16.64]
            on=score>0. and q@q<1440.*1440.
        if on:
            num=round(n,3)
            if self.key!=(k,num):
                emit=clouds(k,num)
                g.BindBuffer(37074,self.groups)
                g.BufferData(37074,emit.nbytes,g.pointer(emit),35040)
                g.BindBufferBase(37074,6,self.groups)
                self.splat.bind(**un,amount=len(emit),cell=EDGE,rolls=self.rolls)
                g.BindImageTexture(0,self.fill.tex,0,1,0,35001,33321)
                g.DispatchCompute(X//8,Y//8,Z//4)
                g.MemoryBarrier(40)
                self.light.bind(**un,rawCloud=self.fill,cell=EDGE)
                g.BindImageTexture(0,self.field.tex,0,1,0,35001,32856)
                g.DispatchCompute(X//8,Y//8,Z//4)
                g.MemoryBarrier(40)
                self.key=(k,num)
        return dict(plumes=self.field,rolls=self.rolls,harbourAir=float(on),cell=EDGE)

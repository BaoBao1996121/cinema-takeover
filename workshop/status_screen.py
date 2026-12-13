"""A live three-panel telemetry station on the aft bulkhead.
All symbols and maps are drawn procedurally. The lost-link transition is
indexed by source frame, independent of playback direction or camera.
"""
from functools import lru_cache
from math import sin,cos,pi
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import gpu as gl
from kit import Kit,coal,gun,grey
import world as W

ORIGIN=W.BRIDGE+W.V(-5.17,-5.934,2.11)
_WHITE=(201,222,224)
_ICE=(145,185,188)
_DARK=(12,22,24)
_DIM=(37,59,64)
_WARM=(206,166,123)
_RED=(179,43,38)

@lru_cache(None)
def _font(px,face):
    return ImageFont.truetype(('arialbd.ttf','bahnschrift.ttf','consolab.ttf')[face],px)

def _art():
    tex=Image.new('RGB',(4096,2048),_DARK)
    d=ImageDraw.Draw(tex)
    rng=np.random.default_rng(409)
    def xy(x,y):return round((x+512)*2),round(y*2)
    def line(x,y,u,v,c=_ICE,n=1):
        d.line([xy(x,y),xy(u,v)],fill=c,width=n)
    def box(x,y,w,h,c=_DIM,o=None,n=1):
        d.rectangle([xy(x,y),xy(x+w,y+h)],fill=c,outline=o,width=n)
    def circle(x,y,r,c=None,o=_WHITE,n=1):
        d.ellipse([xy(x-r,y-r),xy(x+r,y+r)],fill=c,outline=o,width=n)
    def label(x,y,s,h=5,c=_WHITE,f=0,w=None):
        ft=_font(round(h*2.8),f)
        if w is None:
            d.text(xy(x,y),s,font=ft,fill=c,anchor='lt')
        else:
            a,b,u,v=ft.getbbox(s)
            m=Image.new('L',(max(1,u-a),max(1,v-b)))
            ImageDraw.Draw(m).text((-a,-b),s,font=ft,fill=255)
            m=m.resize((round(2*w),round(2*h)),Image.Resampling.LANCZOS)
            tex.paste(c,xy(x,y),m)
    def bar(x,title):
        circle(x+11,12,8,None,_WHITE,2)
        for j in range(3):circle(x+9+j*2,12,5,None,_ICE,1)
        box(x+30,7,161,10,(108,138,138),_ICE)
        label(x+54,8.5,title,7,_WHITE,1,114)
        for j,s in enumerate(('FILE','EDIT','OPERATION','SET UP','HELP')):
            box(x+201+64*j,7,54,10,_DIM,_ICE)
            label(x+211+64*j,10,s,4.5,_WHITE,1,6+len(s)*3)
        for j in (659,759):
            box(x+j,7,92,10,_DIM,_ICE);label(x+j+26,10,'SYSTEM-E001',4.5,_WHITE)
            box(x+j+5,9,4,4,_WARM)
        box(x+857,7,150,10,(98,126,125),_ICE)
        label(x+884,8,'INTELLIGENTIALIZE',7,_WHITE,1,96)
        for y in (26,505):line(x+3,y,x+1006,y,_ICE)
    def page(loss):
        base=512*loss
        for group in range(3):
            x=12+group*335; y=base+31
            box(x,y,327,323,(6,11,13),_WHITE,2)
            box(x,y,16,15,_WARM);label(x+1,y+5,'SEV',5)
            box(x+21,y+3,41,8,_DIM);label(x+26,y+5,'▷  STATE',4)
            for j in range(15):
                u=x+72+14*j
                if j%4==3:circle(u+4,y+7,4,None,_WHITE,2)
                else:box(u,y+3,8,8,None,_WHITE,2)
                if j<3:label(u+2,y+5,chr(65+j),4)
                else:
                    line(u+2,y+7,u+6,y+7,_WHITE,2)
                    line(u+4,y+5,u+4,y+9,_WHITE,2)
            box(x+288,y+4,34,7,(172,154,122));label(x+291,y+5,'MONITOR',4)
            line(x,y+16,x+327,y+16,_WHITE,2)
            for j in range(48):
                a=x+2+j*6.66
                line(a,y+56,a+8,y+35,(127,93,75),7)
            label(x+5,y+43,'SECURITY DECK AREA',4.5)
            for j in range(77):line(x,y+18+4*j,x+(5 if j%5==0 else 2),y+18+4*j)
            for j in range(12):
                u=x+31+j*24
                line(u,y+17,u,y+322,(33,46,48))
            for j in range(32):line(x+5+j*10,y+210,x+10+j*10,y+210,_WHITE,2)
            label(x+7,y+254,'ATMOSPHERE',4)
            for j in range(3):
                i=group*3+j
                lost=i==8 and loss
                color=_RED if lost else _WHITE
                u=x+72+j*89
                for a in (-8,8):line(u+a,y+25,u+a,y+322,color,2)
                line(u-13,y+25,u+13,y+25,color,2)
                label(u-5,y+19,'E%02d'%(i+1),4,color)
                label(u-27,y+310,'%02d'%(i+1),9,color,1,11)
                for a in (-1,1):line(u+24,y+311,u+24+a*5,y+320,color,2)
                line(u+19,y+320,u+29,y+320,color,2)
                label(u+23,y+315,'!',4,color)
                v=y+[212,245,231,245,213,251,246,239,180][i]
                if lost:
                    box(u-22,v-9,44,19,None,_RED,2)
                    for a in (-1,1):line(u-22,v-9*a,u+22,v+9*a,_RED,2)
                    label(u+22,v-11,'NO SIGNAL',4,_RED)
                else:
                    for a in (-1,1):
                        box(u+12*a-1,v-9,2,18,_WHITE)
                        box(u+17*a-2,v-4,4,9,_ICE,_WHITE)
                    for h in (-4,-1,3):line(u-18,v+h,u+18,v+h,_WHITE,2)
                    box(u-7,v-2,14,5,_DARK,_WHITE,2)
                    box(u+25,v-30,32,40,(39,62,64),_ICE)
                    line(u+17,v,u+25,v-9,_WHITE)
                    for k,s in enumerate(('CABIN-%02d'%(i+1),'ALTITUDE','%03d KM'%(302+13*i),'POWER','100 %','SPEED','609 KM/H')):
                        label(u+28,v-28+k*5.3,s,4,_WHITE if k%2 else (215,205,177),2,22)
                z=y+330+j*49
                box(x,z,326,44,(13,25,28),_DIM)
                box(x+3,z+15,54,27,(92,25,23) if lost else (75,53,42))
                label(x+5,z+24,('SEV-09' if i==8 and not lost else 'CABIN-%02d'%(i+1)),9,color,1,49)
                label(x+4,z+4,'NUMBER          STATE          STAND BY             NORMAL               --ALL--',5,color,0,263)
                for k,s in enumerate(('POWER SYSTEMS','NORMAL','PRESSURE SYSTEM','NORMAL')):
                    label(x+69,z+15+6*k,s,4.2,color)
                label(x+175,z+15,'COMMUNICATION SYSTEM',4.2,color)
                label(x+175,z+22,'ALL-A',4,color)
                label(x+175,z+36,'LINK DISCONNECTED' if lost else '100%       TO BE DETERMINED',4,color)
                for k in range(6):box(x+163+k*2,z+35-k,1,2+k,color)
                box(x+201,z+29,55,3,color if lost else _WARM)
                label(x+266,z+15,'LAUNCH COMMAND',4,color)
                for k in range(2):
                    box(x+271+22*k,z+23,18,6,_RED if lost else (144,99,68))
                    label(x+276+22*k,z+24,['YES','NO'][k],3.5,_DARK)
                line(x+310,z+44,x+324,z+44,color);line(x+324,z+32,x+324,z+44,color)
    bar(7,'C O N T R O L   S Y S T E M')
    page(0)
    tex.paste(tex.crop((1024,0,3072,1024)),(1024,1024))
    page(1)
    # The left panel is a relay network. The right panel has three raster maps.
    bar(-1020,'DATA MONITORING')
    label(-164,33,'MONITOR-02',9,_WHITE,1,79)
    for j in range(24):
        z=42+j*16
        box(-64,z,42,9,None,_ICE)
        label(-59,z+2,('ANALYSIS','SYSTEM','STATE','INPUT','ENCODE','VERIFICATION')[j%6],4.3)
    nodes=[(-144,119),(-137,417),(-445,261),(-370,29),(-292,454),(-214,63)]
    for a,b in [(0,1),(0,2),(0,3),(0,5),(1,2),(1,4),(2,3),(2,4)]:
        line(*nodes[a],*nodes[b],_WHITE,2)
    for i,(x,y) in enumerate(nodes):
        circle(x,y,15,_DARK,_WHITE,2)
        d.polygon((xy(x-5,y+3),xy(x,y-4),xy(x+5,y+3)),_WARM)
        label(x-20,y+9,'AIRBASE-%02d'%(15-i),5)
    for j in range(40):line(-504+j*11,260,-498+j*11,260,_WHITE,2)
    label(-490,486,'COMMUNICATION LINK                 /                 SECURED              /             SECRET KEY',7)
    bar(1027,'C O N T R O L   S Y S T E M')
    for j in range(3):
        x,y=1042,52+j*142
        label(x,y-12,'AREA MAP-%d'%(j+1),7)
        for k in range(3):box(x+77+k*34,y-11,27,2,_ICE if k!=1 else _RED)
        shape=(356,232)
        a=np.zeros(shape[::-1])
        for octave in (4,9,18,37,74):
            a+=np.asarray(Image.fromarray(rng.random((octave,octave))*255).resize(shape,Image.Resampling.BICUBIC))/octave**.69
        yy,xx=np.indices(a.shape)
        t=(a-a.mean())/(a.std()+1)*.81+xx/196.-yy/310.-.46*j
        colors=np.array([_DARK,(20,47,54),(94,133,142),(165,192,201),(162,192,158),(206,181,116),(177,80,61)],np.uint8)
        im=Image.fromarray(colors[np.digitize(t,[.0,.23,.46,.97,1.55,1.87])])
        tex.paste(im,xy(x,y))
        for i in range(11):
            for k in range(7):
                u=x+3+i*17;v=y+6+k*17
                line(u-3,v,u+3,v);line(u,v-3,u,v+3)
        box(x,y,178,116,None,_ICE)
        tex.paste(im.resize((496,244)),xy(1240,y))
    for j in range(4):
        circle(1061+45*j,483,11,None,_ICE,2)
        circle(1061+45*j,483,7,None,_WHITE)
        line(1061+45*j,483,1066+45*j,477,_WHITE,2)
    # Off-screen region of the texture is a high-resolution warning strip.
    box(-512,520,511,55,(139,29,26))
    label(-494,529,'CABIN-09 SIGNAL LOST',36,(226,219,206),0,476)
    return np.asarray(tex)


def camera(t):
    """Frontal, very slightly elevated macro angle as the warning opens."""
    f=min(67.,max(0.,t*24.-40318.))
    p=f/67.
    eye=ORIGIN+W.V(.032-.021*p,2.934-.029*p,.534-.015*p)
    aim=ORIGIN+W.V(.020-.023*p,0.,.008-.017*p+.0013*sin(p*7.))
    return W.look(eye,aim,925.)

def shader(source):
    code=r"""
    if(mat==11.75){
        float up=sat(dot(n,normalize(vec3(-.4,.41,.8))));
        float grain=.76+.18*n3(loc*91.)+.16*n3(loc*17.);
        float edge=pow(sat(dot(n,normalize(vec3(.4,.82,.42)))),9.);
        vec3 metal=color*vec3(.24,.33,.312)*grain*(.39+.57*up);
        metal+=vec3(.011,.016,.015)*edge;
        result=vec4(metal,depth);
        return;
    }
    if(mat==11.5){
        // Decode the screen coordinates of one of the three physical panels.
        vec2 p=uv*vec2(2048.,1024.)-vec2(512.,0.);
        bool centre=p.x>0. && p.x<1024.;
        float frame=time*24.-40324.;
        float gone=step(-.007,frame);
        vec2 tAtlas=uv;
        if(centre)tAtlas.y+=.5*gone;
        vec3 data=texture(consoleAtlas,tAtlas).rgb;
        float scaleFade=1.-smoothstep(1.,5.,length(fwidth(p)));
        float key=0.;
        if(centre){
            // Animated travel indicators share the centre lines of the nine cars.
            float group=floor((p.x-12.)/335.);
            float rail=floor((p.x-group*335.-39.5)/89.);
            float dx=abs(p.x-(84.+group*335.+rail*89.));
            int id=int(clamp(group*3.+rail,0.,8.));
            float posY=float[9](243.,276.,262.,276.,244.,282.,277.,270.,211.)[id];
            float activeT=step(40324.,24.*time)*step(0.,sin(frame*.156+.15));
            float arrowY=p.y-posY;
            float arrows=step(dx,6.)*step(abs(arrowY),33.)*step(12.,abs(arrowY))*
                (1.-smoothstep(.27,.51,abs(fract((arrowY-dx)*.1667+time*3.)-.5)));
            if(id<8 && rail>=0. && rail<3. && group>=0. && group<3.)data=mix(data,vec3(.33,.77,.508),arrows*activeT);
            float pulse=exp(-sq((p.y-31.-mod(time*69.,322.))*.14));
            if(dx<7. && p.y>53. && p.y<350. && id<8)data+=vec3(.045,.09,.079)*pulse;
            // Unfold from the centre over exactly five source frames.
            float open=smoothstep(-1.,4.,frame);
            vec2 k=p-vec2(512.,267.);
            float width=270.*open;
            if(abs(k.x)<width && abs(k.y)<27.5 && gone>.5){
                vec2 warning=vec2(.125+.249*k.x/548.,(547.5+k.y)/1024.);
                data=textureLod(consoleAtlas,warning,clamp(log2(max(1.,length(fwidth(p))*.86)),0.,7.)).rgb;
                key=step(.5,data.g);
            }
        }
        vec3 glass=pow(data,vec3(2.18))*(.844+.169*key);
        float scan=sin(p.y*3.14159);
        glass*=1.+scaleFade*.082*scan;
        // Masked reflections: a diffuse visor, work lights and the opposite
        // console. All move in glass space as the visitor steps sideways.
        vec3 refl=reflect(-v,n);
        vec2 projected=vec2(p.x,p.y)+vec2(-refl.x,refl.z)*311.;
        vec2 e=(projected-vec2(494.,227.))/vec2(66.,89.);
        float glow=exp(-dot(e,e)*1.6);
        float ring=exp(-sq((length(e)-1.03)*6.));
        float haze=exp(-sq((projected.y-148.-projected.x*.143)*.021));
        float softness=.32+.51*n3(vec3(projected*.019,0.))+.17*n3(vec3(projected*.061,1.));
        float lens=exp(-sq((e.y+.64-.26*e.x)*2.43)-sq((e.x+.49)*1.82));
        float shoulder=exp(-sq((e.y-.03-.22*e.x)*2.96)-sq((e.x-1.19)*1.45));
        float glare=(.043*glow+.022*ring+.009*haze+.073*lens+.03*shoulder)*softness;
        glass+=vec3(.91,1.03,.94)*glare+vec3(.0011,.0019,.0019);
        glass+=pow(1.-sat(dot(n,v)),3.)*vec3(.083,.118,.133);
        result=vec4(glass*vec3(1.48,1.42,1.33),depth);
        return;
    }
    """
    marker='    float lit=sat(dot(n,sun));'
    if marker not in source:raise ValueError('screen surface hook not found')
    return 'uniform sampler2D consoleAtlas;\n'+source.replace(marker,code+marker,1)

def _station():
    b=Kit()
    def box(x,y,z,w,d,h,c,m=5):
        b.box(0,x,z,w,d,h,c,m,t=y)
    bezel=(.049,.062,.056)
    lip=(.018,.022,.021)
    box(0,-.105,0,4.368,.128,1.223,lip)
    for side in (-1,1):
        box(0,-.067,side*.867,4.33,.064,.548,(.002,.003,.004),3)
        box(0,.017,side*.576,4.33,.061,.038,lip)
        for i in range(4):box(0,-.023,side*(.652+.035*i),4.31,.047,.018,lip)
    for j in (-1,0,1):
        x=1.536*j
        w=.96 if j else 1.92
        left,right={0:(.25,.75),1:(0.,.25),-1:(.75,1.)}[j]
        a,h=x+w/2,.48
        box(x,-.048,0,w+.119,.083,1.11,bezel)
        box(x,-.013,0,w+.033,.023,.993,lip)
        b.quad([(a,0,h),(a-w,0,h),(a-w,0,-h),(a,0,-h)],
               (1.,1.,1.),11.5,uv=((left+.0003,.0004),(right-.0003,.0004),
                                     (right-.0003,.4996),(left+.0003,.4996)))
        for s in (-1,1):
            box(x,.007,s*.522,w+.104,.044,.061,bezel)
            box(x,.024,s*.493,w+.018,.014,.008,gun)
            box(x,.031,s*.546,w+.083,.006,.009,lip)
            box(x+s*(w/2+.035),.008,0,.052,.046,1.,bezel)
            box(x+s*(w/2+.01),.019,0,.008,.013,.988,gun)
            for u in (-1,1):
                box(x+u*(w/2+.026),.035,s*.528,.009,.012,.009,lip)
            for k in range(3):
                box(x-.041+.025*k,.013,.577,.014,.012,.006,(.15,.4,.29) if k==1 else lip,3)
    panels=b.arrays()
    panels[panels[:,9]==5.,9]=11.75
    return panels

class Display:
    def __init__(self):
        self.atlas=gl.Tex(4096,2048,32849,data=np.ascontiguousarray(_art()),mip=True)
        self.station=gl.Mesh(_station())
    def draw(self,draw,t,eye):
        if np.linalg.norm(eye-ORIGIN)<65.:
            draw(self.station,ORIGIN)

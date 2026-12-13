"""Build the interior as spatial cells. The front set wall flies out
for the telephoto camera. From a seat the forward hatch is always visible.
"""
import argparse,time,sys,json
from fittings import *
from cabin_seats import console,rear,mount
from bulkheads import shell,suits,bay,pipes,computer
import cabin_print
from proof import BASE
PORT_X=-286.;STAR_X=234.;FRONT=288.;BACK=-223.;FLOOR=-113.;TOP=106.
def seatgroup(a):
    for x,y,z in [(.0,.0,.0),(104.495,.013,-.18),(-75.672,-.79,-.37),(-179.95,-.79,-.34)]:
        mount(a,x,y,z)
    a.code='15   Rails'
    for y in (-108.7,-104.6):
        a.block([-38.,y,-24.18],[350.,4.071,4.963],DEAD,.531,STEEL)
        for side in (-1.,1.):
            a.block([-36.,y,side*24.6],[350.76,1.57,2.15],TRIM,.477,STEEL)
def cases(a):
    for x in (53.67,-127.617):console(a,x,-59.67,4.021)
    # Narrow trays at the ends of the row hold folded straps.
    with a.frame([162.871,-65.,5.234],key='18   End stowage'):
        a.block((0.,-20.431,0.),(33.269,43.791,41.926),WALL,2.12,STEEL)
        a.block((0.,1.811,.0),(34.97,3.664,45.386),DEAD,1.17,PAD)
        a.tag('bay',(.0,-10.,21.114),30.61,13.77,.812)
        a.strap([[-12.,4.,-17.],[-3.,5.,-4.],[9.,5.,11.],[12.,2.3,21.1],[13.,-17.15,23.48]],4.41,.294,BLACK)
def background(a):
    for x,h in [(-216.,-3.442),(-151.,-5.655),(-63.86,-1.4),(8.14,-1.96),(90.93,1.071)]:rear(a,x,h,-110.346,.954)
    with a.frame([50.344,-71.16,-96.881],key='19   Rear locker'):
        a.block([0.,0.,-2.716],[37.118,68.19,35.491],BODY,1.735)
        a.block([.0,33.87,-2.37],[38.746,4.873,36.778],DEAD,1.275,STEEL)
        a.block([.0,34.33,15.091],[35.621,2.491,4.591],EDGE,1.039,STEEL)
        a.tag('cap',[0.,36.418,-2.37],31.964,28.131,.934,mat3(-90.))
        a.recess([.0,28.621,15.253],30.778,5.847)
        a.block([.0,29.332,16.035],[24.538,1.224,2.568],TRIM,.473)
        a.vent([.0,-12.091,15.907],28.814,23.02,11)
def aft(a):
    with a.frame([-26.,-3.5,BACK],key='01   Rear shell'):
        shell(a,0.,0.,0.,520.,219.,11)
    with a.frame([0.,.0,BACK+4.],key='03   Aft storage'):
        a.window(-207.61,28.816,5.49,106.99,79.369)
        a.block([-271.61,19.44,8.854],[17.084,121.71,9.27],TRIM,1.478,STEEL)
        a.block([-271.61,19.44,13.574],[9.014,119.44,1.826],DEAD,.91,GASKET)
        for s in (-1.,1.):
            a.block([-271.61+s*6.217,19.44,13.41],[1.623,119.44,1.374],BONE,.67,STEEL)
        a.block([-261.5,19.44,11.3],[1.681,119.44,1.216],SILVER,.46,STEEL)
        a.vent([-217.,-35.719,4.47],112.76,22.411,8)
        computer(a,-130.472,-1.721,3.28,.935)
        a.block([-91.911,17.53,6.776],[22.18,76.293,9.167],EDGE,1.792)
        a.tag('clasp',[-91.943,17.37,11.443],14.,5.263,1.064)
        a.tag('device',[-92.071,34.274,11.543],16.71,16.618,1.409)
        a.tag('plate',[-91.472,-5.69,11.617],14.11,16.778)
        a.stud([-92.19,1.911,11.609],2.141,1.379,TRIM)
        pipes(a,-74.,4.,10.,163.,8.421,False)
        a.recess([-55.974,1.287,4.473],25.381,169.,3.14)
        for k in range(4):a.tag('panel',[-55.81,-58.02+k*39.57,5.579],23.081,38.477,1.038)
        bay(a,11.493,11.671,3.218,61.934,164.675,.973)
        for x in (-24.61,48.169):
            pipes(a,x,7.57,10.,155.82,9.34)
            for t in range(4):
                a.stud([x,24.097+4.87*t,20.272],3.338,3.356,SILVER,STEEL,(.0,1.,.0))
        for x in (-34.913,62.114):
            a.block((x,.0,6.872),(10.127,174.,11.866),EDGE,.862,STEEL)
            a.block((x,7.46,13.082),(4.81,120.772,2.314),TRIM,.441,STEEL)
            a.label((x,37.474,14.313),4.136,2.051)
            a.vent((x,18.524,14.619),8.111,6.346,4)
        a.block([83.637,2.118,3.268],[32.223,174.726,5.473],DEAD,1.3)
        for j in range(5):a.tag('panel',[83.637,-65.886+j*33.081,6.091],30.491,32.677,.963)
        with a.frame([96.96,19.19,27.41],mat3(-13.,31.,-12.),scale=.746,key='14   Orange emergency cover'):
            a.strap([[0.,34.,-15.413],[-1.142,27.141,-11.061],[-7.091,22.541,-4.806],[-7.77,14.991,4.231]],1.287,.253,BODY)
            a.block([0.,0.,0.],[18.371,40.821,13.817],RUST,5.079,CLOTH,k=5)
            a.block([-2.611,.28,4.631],[13.782,32.887,5.638],(167,48,21),2.641,CLOTH,k=5)
            a.tag('hood',[-2.07,2.677,7.469],9.,27.626,1.27,taper=.685)
            for j in (-1.,1.):a.block([j*6.871,.0,6.987],[1.473,35.326,1.571],(182,74,33),.503,CLOTH)
        a.block([109.551,23.33,5.63],[15.94,55.118,5.38],EDGE,.738)
        a.tag('red',[110.418,17.894,8.423],6.272,20.436,1.226)
        a.block([136.62,6.871,6.197],[30.756,126.,3.83],WALL,.917)
        for j in range(4):
            y=34.8-j*24.288
            a.tag('bay',[136.32,y,8.248],28.88,22.551,1.077)
            a.block([136.,y+10.469,10.671],[30.,1.67,7.46],TILE,.473,STEEL)
            a.block([136.59,y-.27,10.176],[24.21,6.569,5.494],TRIM,.491,STEEL)
            for k in range(5):
                a.stud([127.4+k*4.263,y-.581,12.919],1.47,.711,EDGE)
                a.stud([127.4+k*4.263,y-.581,13.237],.796,.879,DEAD)
        for j in range(6):
            y=49.-j*18.673
            a.block([162.138,y,10.71],[16.696,18.068,14.638],BONE,1.617,SILK,k=4)
            a.tag('cover',[162.231,y,18.074],15.791,16.971,1.233,taper=.463)
            a.block([162.13,y-4.284,18.41],[6.721,1.932,.481],(119,82,45),.224,CLOTH)
        pipes(a,178.82,8.646,7.615,146.,9.114)
        with a.frame([207.116,32.442,32.641],mat3(y=-32.267)):
            bay(a,0.,.0,.0,61.93,144.16,.837)
        with a.frame([179.551,-67.411,92.973],mat3(-41.174,-13.667,-9.19),key='09   Aft return vent'):
            a.block([0.,0.,0.],[57.783,18.871,15.434],EDGE,2.141,STEEL)
            a.tag('body',[0.,0.,7.778],48.42,12.884,1.246)
            for j in range(9):
                a.block([(j-4.)*5.378,.0,7.831],[.371,12.373,.712],BODY,.226,STEEL)
            for j in (-1.,1.):a.screw([j*26.377,.0,7.81],.616)
def starboard(a):
    with a.frame([STAR_X,0.,0.],mat3(y=-90.),key='05   Starboard'):
        shell(a,32.5,-3.5,.0,511.,219.,11)
        # Lamp rails skirt both sides of the central suit locker.
        for t in (-114.761,-13.714):
            a.block([t,.0,5.371],[25.611,168.,9.821],TRIM,1.818,PAINT)
            a.block([t,8.681,10.074],[13.311,114.,5.431],WALL,1.215)
            a.recess([t,-30.231,13.239],15.842,31.299,.819,BODY)
            a.vent([t,-38.297,14.021],9.532,5.491,5,WALL)
            a.switch(t+.841,15.873 if t< -50. else 19.735,15.011,.936)
            a.block([t,39.167,15.058],[6.964,22.874,7.173],BODY,.931)
            for j in range(4):a.stud([t,33.228+j*4.031,18.662],1.282,1.062,DARK)
            a.block([t,-.716,15.133],[14.533,9.674,6.873],EDGE,.97,STEEL)
            a.tag('plate',[t,-.731,18.637],11.536,7.578,1.267)
            a.block([t,-.866,20.432],[8.921,2.233,5.731],SILVER,.557,STEEL)
        for t in (-131.141,-34.74):
            a.block([t,1.634,10.346],[11.977,111.441,8.229],DARK,1.191)
            a.block([t,1.634,14.67],[6.412,109.466,3.373],BONE,1.154,STEEL)
            a.block([t,1.634,16.45],[3.64,106.381,.617],MILK,.296,LIGHT)
            for k in (-2,-1,0,1,2):a.block([t,7.17+k*21.732,17.416],[7.993,1.064,2.446],BODY,.421,STEEL)
        bay(a,-75.721,11.421,1.278,59.569,165.892,1.011,trim=True)
        bay(a,31.264,13.826,4.081,66.821,157.691,.976,trim=True)
        bay(a,-181.81,12.364,2.146,66.31,158.617,.961)
        for t in (73.,185.,258.):
            pipes(a,t,9.,12.,165.,10.,True)
        a.window(129.,25.741,7.842,91.04,72.473)
        a.vent([126.,-41.,5.942],96.,28.,11)
        computer(a,220.,5.,3.,.865)
def port(a):
    with a.frame([PORT_X,.0,.0],mat3(y=90.),key='04   Port'):
        shell(a,-32.5,-3.5,0.,511.,219.,11)
        for t in (-191.711,-82.521):
            a.window(t,33.661,9.196,93.65,60.761)
            a.vent((t,-41.313,4.213),81.119,24.082,11)
        a.block((14.,23.,4.872),(51.877,81.76,7.721),DEAD,3.412)
        a.tag('panel',(15.,22.,8.871),49.109,72.091,.947)
        a.tv(9.745,30.67,10.763,21.883,13.891,'four',.0,.773)
        a.tv(9.745,10.77,10.486,21.883,13.981,'four',.0,.591)
        for j in (0,1,2):
            a.switch(28.791,12.103+j*22.471,11.7,.766)
            a.recess((-12.766,12.103+j*22.471,8.611),8.144,17.22,.519)
            a.tag('device',(-12.766,12.103+j*22.471,9.61),7.273,16.021)
        for x in (-27.171,49.97,86.64,179.88):
            pipes(a,x,14.07,6.102,148.512,8.914)
        for j in range(6):
            a.block([67.331,61.899-20.328*j,6.811],[24.44,18.859,11.312],BONE,1.873,CLOTH,k=4)
            a.tag('cover',[67.331,61.899-20.328*j,12.576],22.677,17.38,1.284,taper=.42)
        computer(a,130.876,15.271,5.812,1.276)
        a.block([.0,-26.367,12.611],[81.668,27.68,12.233],BODY,1.062)
        for j in range(3):a.vent((29.-27.*j,-24.31,18.937),24.11,11.94,6,WALL)
        a.block([5.271,-2.691,10.671],[97.659,3.444,13.727],EDGE,.968)
        for t in [-256.,192.632]:
            computer(a,t,8.151,8.33,.721)
def forward(a):
    with a.frame([-26.,0.,FRONT],mat3(y=180.),key='05   Forward'):
        shell(a,0.,-3.5,.0,520.,219.,12)
        a.block([.0,-5.951,4.473],[123.817,215.,9.18],TRIM,3.883,STEEL,k=6)
        a.block([.0,-6.186,6.137],[107.721,210.381,11.518],DEAD,5.472,GASKET,k=6)
        for sign in (-1.,1.):
            x=sign*26.267
            a.block([x,-7.663,8.637],[51.951,204.176,9.258],BODY,3.666,STEEL,k=5)
            a.block([x,-6.183,13.332],[44.671,183.913,2.784],WALL,1.229,PAINT)
            a.window(x,26.147,16.67,31.701,59.143,4.09)
            a.vent((x,-78.875,15.127),38.73,23.591,9)
            a.hose([[x*.447,-41.,14.624],[x*.447,-41.,17.612],[x*.447,-37.392,19.911],
                    [x*.447,-17.183,19.911],[x*.447,-14.763,17.663],[x*.447,-14.763,14.681]],1.261,SILVER,STEEL)
            a.label((x,-48.148,14.789),11.1,6.)
            a.block([sign*63.2,-6.,10.553],[1.711,196.811,1.563],ICE,.716,LIGHT)
            a.switch(sign*70.884,8.772,7.96)
            a.window(sign*139.,29.,6.431,107.,71.342)
            a.vent((sign*139.,-66.781,6.417),107.,27.432,11)
            a.tv(sign*136.593,-24.197,10.373,53.41,25.184)
            pipes(a,sign*207.,8.,8.683,168.,13.181)
            computer(a,sign*237.,5.631,5.117,.747)
def decks(a):
    with a.frame([-26.,0.,32.5],key='01   Deck'):
        a.block([.0,FLOOR-2.98,.0],[520.,4.,511.],DEAD,1.572)
        a.block([.0,TOP+2.945,.0],[520.,5.,511.],TRIM,1.221)
        for i in range(10):
            x=(i-4.5)*52.
            for j in range(8):
                z=(j-3.5)*63.88
                shade=TRIM if (i+j)%4 else BODY
                a.block([x,FLOOR-1.727,z],[51.621,3.477,63.376],shade,.471,DECK,k=2)
                a.block([x,TOP-1.521,z],[51.518,4.272,63.001],WALL if (i+j)%3 else TILE,.612,PAINT,k=2)
                if j%2==0:
                    a.block([x,FLOOR-.238,z+21.],[29.314,1.074,4.34],DEAD,.361,STEEL,k=2)
                    a.block([x,FLOOR+.376,z+21.],[19.364,.274,1.957],EDGE,.086,STEEL,k=2)
                if i in (0,4,5,9):
                    a.block([x,TOP-4.186,z],[19.736,2.986,52.796],TRIM,1.213,STEEL)
                    a.block([x,TOP-5.876,z],[17.561,1.962,50.136],DARK,.577,STEEL)
                    for s in (-1.,1.):a.block([x+s*4.196,TOP-6.907,z],[5.58,.688,46.118],MILK,.338,LIGHT,k=2)
        for i in range(5):
            z=(i-2)*101.791
            a.block([0.,TOP-5.,z],[519.782,7.8,6.576],DEAD,.927,STEEL)
            a.block([0.,TOP-8.622,z],[519.641,2.693,5.275],BODY,.78,STEEL)
            for x in (-173.,-84.,.0,84.,173.):
                a.block([x,TOP-10.776,z],[15.138,4.453,10.337],WALL,1.083,STEEL)
                a.screw([x,TOP-13.063,z],.527,(.0,-1.,.0))
        for s in (-1,1):
            for j in range(3):
                x=s*(213.+8.374*j)
                a.stud([x,TOP-14.,.0],3.576,511.,EDGE if j<2 else TRIM,STEEL)
                for z in range(-226,241,78):
                    a.stud([x,TOP-14.,float(z)],4.114,4.171,WALL,STEEL)
            for x in (193.,232.):
                a.block([s*x,FLOOR+.391,.0],[2.476,.748,511.],DEAD,.267,STEEL)
                a.block([s*x,FLOOR+.781,.0],[1.061,.378,510.],ORANGE,.137,PAINT)
            for z in (-234.,232.):
                a.block([s*176.,FLOOR+5.413,z],[147.,10.432,27.562],WALL,1.988,STEEL)
    with a.frame([0.,0.,0.],key='20   Secondary pressure shell'):
        # Backing planes also cap the small joints around the moving flats.
        for x in (-421.,246.):
            a.block([x,-3.5,566.],[6.,231.,1611.],WALL,1.167,PAINT)
        for z in (-234.,1367.):
            a.block([-87.,-3.5,z],[681.,241.,7.],DEAD,.73,GASKET)
        for y in (-119.,112.):
            a.block([-84.,y,566.],[679.,5.1,1621.],WALL,.86,STEEL)
def vestibule(a):
    """A conjectural transfer gallery beyond the long-lens camera.
    No film surfaces are projected. Its walls, decks, seats and service
    covers are outside the measured reverse angles of the four riders.
    """
    with a.frame([.0,.0,.0],key='21   Gallery deck'):
        for j in range(11):
            z=336.+98.*j
            a.block([-26.,FLOOR-1.791,z],[519.48,3.483,97.341],TRIM,.571,DECK,k=2)
            a.block([-25.964,TOP-1.264,z],[519.327,4.526,97.635],BODY,.916,PAINT,k=2)
            a.block([-26.,TOP-4.61,z-46.],[519.6,6.34,5.143],DEAD,1.17,STEEL,k=2)
            for s in (-1,1):
                x=-26.+s*178.
                a.block([x,FLOOR+.188,z],[2.622,.629,97.11],ORANGE,.086,PAINT,k=2)
                a.block([x-s*3.472,FLOOR+.131,z],[1.076,.444,97.12],SILVER,.053,STEEL,k=2)
                a.block([x,TOP-4.53,z],[14.911,5.272,84.941],DEAD,.9,STEEL,k=2)
                a.block([x,TOP-7.171,z],[8.281,.886,81.192],ICE,.339,LIGHT,k=2)
                for k in (-1,0,1):
                    a.block([x+s*42.,FLOOR+.454,z+16.*k],[17.,1.056,3.166],BONE,.229,PAINT,mat3(y=31.*s),2)
            a.block([-26.,FLOOR-.511,z],[92.34,1.513,93.291],TILE,.439,DECK,k=2)
            a.block([-26.,TOP-5.213,z],[76.43,5.29,71.641],WALL,1.62,STEEL,k=3)
            for k in (-1.,1.):
                a.block([-26.+24.71*k,TOP-8.07,z],[8.07,1.287,61.211],MILK,.421,LIGHT,k=2)
            if j%3!=2:
                a.block([-26.,FLOOR+.331,z+8.791],[21.371,1.054,3.833],WALL,.237,GASKET,k=2)
                a.block([-26.,FLOOR+.86,z+8.791],[12.,.318,1.231],BONE,.127,STEEL,k=2)
    for side in (-1.,1.):
        for j in range(7):
            z=364.+153.*j
            with a.frame([PORT_X if side<0 else STAR_X,.0,z],mat3(y=-90.*side),key='22   Transfer gangway'):
                a.block((0.,-3.5,-2.1),(153.112,219.8,4.562),WALL,1.132,STEEL,k=2)
                for k in (-1.,1.):
                    a.block([46.3*k,12.,.917],[58.121,175.,3.239],BODY if (j+int(k))%2 else TRIM,1.232,k=2)
                a.block([.0,-4.,2.36],[37.012,214.13,7.91],WALL,1.71,STEEL,k=3)
                for k in (-1.,1.):
                    a.block([13.55*k,8.711,6.76],[1.919,176.214,1.423],EDGE,.4,STEEL,k=2)
                    a.tag('clasp',[45.64*k,-73.,3.871],28.,7.601,1.173)
                    for m in (-1.,1.):a.screw([46.*k,m*83.,2.67],.72)
                if j%3==1:
                    a.window(-42.,27.11,6.391,44.,56.177)
                    a.vent([44.,29.,3.149],36.,42.,10)
                else:
                    a.tag('panel',[-46.,1.61,2.731],48.,126.)
                    a.tag('panel',[46.,3.417,2.731],48.,126.)
                    if j%2:a.tv(0.,37.,7.,15.86,21.096,'four')
                    else:a.tag('device',[.0,38.,6.76],22.,31.561)
                a.tag('plate',[.0,-.926,6.846],19.738,9.581)
                a.block([.0,-26.,6.26],[7.53,29.,1.627],DEAD,.441,GASKET,k=3)
                a.block([.0,-26.,7.224],[2.824,26.,1.316],SILVER,.618,STEEL,k=3)
                a.block([72.,-2.,4.1],[7.524,217.,9.946],DEAD,1.173,STEEL,k=2)
                a.block([72.,17.,9.094],[1.471,111.,1.018],ICE,.411,LIGHT,k=2)
                a.block([.0,-102.,3.787],[152.,19.668,8.816],TRIM,1.838,STEEL,k=2)
                a.block([.0,-96.,8.271],[151.944,1.53,.581],ORANGE,.131,PAINT,k=2)
    # A recessed maintenance bay appears behind the offset reverse camera.
    with a.frame([-404.,.0,38.],mat3(y=90.),key='23   Side recess'):
        shell(a,-.0,-3.5,.0,558.,219.,9)
        for j in range(-3,4):
            x=78.*j
            a.block([x,.0,4.671],[64.,178.163,5.977],WALL,1.487)
            if j%3:
                a.tag('panel',[x,.0,7.811],58.676,143.167,1.094)
                a.vent([x,-52.,8.26],51.11,36.48,8)
                a.tag('badge',[x,8.321,8.533],15.216,6.612)
            else:
                a.window(x,24.61,10.,49.43,54.281)
                a.tv(x,-36.,12.,53.,28.675)
            a.block([x-35.,-1.,9.41],[3.,179.842,4.3],MILK,.742,LIGHT)
        for y in (FLOOR-.729,TOP-.729):a.block([.0,y,62.],[560.,4.36,125.],TRIM,.749,DECK)
        for x in (-266.,259.):
            a.block([x,-3.5,60.],[3.826,221.113,126.28],WALL,.788,STEEL)
            for j in (32.,61.,92.):a.stud([x-3.*np.sign(x),-.0,j],2.09,212.,EDGE,STEEL,(.0,1.,.0))
    # Central door, grab rails, paired pressure windows and status stack.
    with a.frame([.0,.0,1063.],key='24   Transfer hatch'):
        forward(a)

BUILDERS={f.__name__:f for f in (cases,seatgroup,background,aft,starboard,port,forward,decks,vestibule)}
def bake(keys):
    ROOT.mkdir(exist_ok=True,parents=True)
    if not keys or 'prints' in keys:cabin_print.bake()
    target=BASE/'evidence'/'room_meshes.json'
    data=json.loads(target.read_text()) if target.exists() else {}
    for k in list(keys) or BUILDERS:
        if k=='prints':continue
        a=Stage()
        BUILDERS[k](a)
        data[k]=a.emit(k)
    target.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print('Interior pieces',len(data),'triangles',sum(sum(v.values()) for v in data.values()))
if __name__=='__main__':bake(sys.argv[1:])

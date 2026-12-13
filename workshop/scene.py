"""Real-time scene renderer using world-space event transforms."""
import math,time
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import gpu as gl
from visibility import Bounds
import world as W
from film import Renderer,view,full,ROOT,src
from kit import tiles,unit
import crew,flight,rupture,tracking
import importlib.util
def module_ready(name,attr):
    spec=importlib.util.find_spec(name)
    return spec is not None and hasattr(__import__(name),attr)
def livery():
    tex=Image.open(ROOT/'panels.png').convert('RGB')
    draw=ImageDraw.Draw(tex)
    for name,label,u,v,r,b in [('engine','09',.17,.063,.86,.29),('right','09',.36,.21,.96,.92),('sev','SEV-09',.055,.06,.94,.73)]:
        x,y,w,h=tiles[name]
        x0,y0,x1,y1=map(int,(x+w*u,y+h*v,x+w*r,y+h*b))
        bg=tex.crop((x0-7,y0,x0-2,y1)).resize((x1-x0,y1-y0))
        tex.paste(bg,(x0,y0))
        font=ImageFont.truetype('arialbd.ttf',round((y1-y0)*1.38))
        draw.text(((x0+x1)//2,(y0+y1)//2),label,font=font,fill=(28,36,40),anchor='mm')
    # Additional heat shield texture for the cargo variant.
    panel=Image.new("RGB",(2080,960),(210,211,205))
    d=ImageDraw.Draw(panel)
    for i in range(0,2080,77):d.line((i,0,i,960),fill=(185,187,182),width=2)
    for i in range(0,960,24):d.line((0,i,2080,i),fill=(194,196,193),width=1)
    for j in [0,124,171,697,902,958]:
        d.line((0,j,2080,j),fill=(133,134,128),width=3)
        d.line((0,j+3,2080,j+3),fill=(241,244,235),width=3)
    for i in range(0,2080,156):
        for j in [19,115,179,708,935]:
            d.ellipse((i-4,j-4,i+4,j+4),fill=(107,110,106))
    for x,y,txt,sz in [(667,72,'U E G',59),(1020,428,'SEV-09',149),(1020,535,'J R B   U E G - G / E 0 9 A',42)]:
        d.text((x,y),txt,fill=(49,58,58),font=ImageFont.truetype('arialbd.ttf',sz),anchor='mm')
    tex.paste(panel,(8,2820))
    if hasattr(crew,'instruments'):crew.instruments(tex)
    return np.array(tex)
def reload(mesh,a):
    mesh.radius=None
    gl.BindBuffer(34962,mesh.buf)
    gl.BufferData(34962,a.nbytes,gl.pointer(a),35040);mesh.n=len(a)
class Stage(Renderer):
    def __init__(self,w=1600,h=900):
        super().__init__(w,h,1.)
        common=src('common.glsl')
        overlay=__import__('cargo').shader(crew.shader(src('surface.frag')))
        import status_screen
        self.console=status_screen.Display()
        overlay=status_screen.shader(overlay)
        for name in ('port','carriage','flight','spine'):
            if module_ready(name,'shader'):
                overlay=__import__(name).shader(overlay)
        # Insert this last so material-specific code cannot overwrite the lighting pass.
        overlay=overlay.replace("    result=vec4(c,depth);","    c=plumeBounce(c,n,v,rough);\n    result=vec4(c,depth);")
        assert 'plumeBounce(c,n,v,rough)' in overlay
        overlay=overlay.replace('void main(){',src('radiance.glsl')+'\nvoid main(){',1)
        self.mesh=gl.Shader(src('live.vert'),common+overlay)
        from streaks import Streaks
        shared=common+src('streaks.glsl')
        self.streaks=Streaks(shared+src('project_streaks.glsl'))
        jets=src('sky.frag')
        vfx=src('live.frag')
        vfx=vfx[:vfx.index('void main()')]+src('canopy.glsl')+'\n'+src('pyro.glsl')+'\n'+src('optics.glsl')+'\n'+src('storm.glsl')+'\n'+vfx[vfx.index('void main()'):]
        self.sky=gl.Shader(full,shared+src('atmosphere.glsl')+jets[jets.index('vec3 jet('):jets.index('vec3 burn(')]+vfx)
        self.post=gl.Shader(full,common+src('digital.frag'))
        self.squad=flight.Squadron()
        import fallout
        self.rain=fallout.Fallout()
        self.bits=gl.Mesh(W.debris())
        self.harbor=__import__('port').Port() if module_ready('port','Port') else None
        self.bay=__import__('cargo').Bay() if module_ready('cargo','Bay') else None
        self.highships=module_ready('carriage','upgrade')
        self.remoteShip=self.ship
        high=__import__('carriage').upgrade if self.highships else lambda x,n:x
        hero=high(W.detailed_car(2),2)
        cargo9=high(W.detailed_car(9),9)
        import wall_detail
        cargo9=np.vstack((cargo9,wall_detail.make()))
        self.markers=gl.Mesh(W.beacons());self.nine=gl.Mesh(cargo9)
        ring,small,hub=W.clearance_ring(True),W.clearance_ring(False),W.transfer_hub()
        if module_ready('spine','enhance_rail'):
            import spine,kit
            reload(self.rail,spine.enhance_rail(kit.cables()))
            # Secondary risers belong inboard of the moving bays. Preserve the actual
            # guide rails at the corners while clearing the occupied interiors.
            lines=spine.enhance_rail(kit.cables(True))
            xy=lines[:,:2]
            axis=np.rint((np.arctan2(xy[:,1],xy[:,0])+np.pi/2)*3/np.pi)*np.pi/3-np.pi/2
            normal=np.column_stack((np.cos(axis),np.sin(axis)))
            main=(xy*normal).sum(1)>94.
            # Keep the central spine visible through the launch gap and reduce
            # the apparent width of support stays, leaving guide rails full size.
            xy[main]-=normal[main]*41.
            # Cable arcs come in eight six-vertex faces, followed by rectangular clamps.
            arcCount=6*14
            wire=xy[:arcCount*48].reshape(arcCount,48,2)
            middle=wire.mean(1,keepdims=True)
            wire[:]=middle+(wire-middle)*.59
            reload(self.outer,lines)
        if module_ready('spine','enhance_ring'):
            ring=__import__('spine').enhance_ring(ring,True)
            small=__import__('spine').enhance_ring(small,False)
        if module_ready('spine','enhance_hub'):hub=__import__('spine').enhance_hub(hub)
        self.ship=gl.Mesh(hero);self.big=gl.Mesh(ring);self.small=gl.Mesh(small)
        import flightdeck
        self.airdeck=flightdeck.Deck(self.squad.hi)
        self.anchors={'deck':[self.airdeck.raw[:,:3].copy().reshape(-1,3,3)],'cap':[self.rain.head_tri]}
        def pieces(key,vertices):
            chunks=__import__('hull_break').split(vertices) if key=='09' else W.split_mesh(vertices)
            self.anchors[key]=[np.ascontiguousarray(a[:,:3]).reshape(-1,3,3) for a in chunks]
            return [gl.Mesh(x) for x in chunks]
        self.ninebits=pieces('09',cargo9)
        low=flight.airframe(False)[:,:3].copy().reshape(-1,3,3)
        highbody=self.squad.hi[:,:3].copy().reshape(-1,3,3)
        self.anchors['air']=[highbody if i in (0,14) else low for i in range(21)]
        self.arcs=pieces('ring',ring)
        self.deck=gl.Mesh(crew.deck());self.exterior=gl.Mesh(W.deckExterior())
        self.hub=pieces('hub',hub)
        self.operators=crew.deck_actors()
        self.people=gl.Mesh(crew.people(1140.,self.operators))
        self.livery=gl.Tex(4096,4096,32849,data=livery(),mip=True)
        self.shadow=gl.Target(4096,4096,False,True)
        import radiance
        self.fireAtlas=radiance.FireAtlas()
        self.shadows=gl.Shader(src('live.vert'),'void main(){}')
        self.last=None;self.free=W.camera_view(1676.,3)
        self.display=False;self.quality=1.
    def enable_film(self):
        if not hasattr(self,'film_mode'):
            from immersion import Remaster
            self.film_mode=Remaster(self)
        return self.film_mode
    def render(self,t,ss=1,fps=24):
        remaster=getattr(self,'film_mode',None)
        if remaster is not None:
            return remaster.render(self,t,ss,fps,self.standard)
        return self.standard(t,ss,fps)
    def standard(self,t,ss=1,fps=24):
        self.lens_index=getattr(self,"refine_index",None) or 0
        self.lens_count=ss
        self.port_height=None
        self.onboard=False
        self.exposurePath=None
        self.filmPlane=(0.,0.)
        if self.free is not None and not getattr(self,'lens_distance',None):
            eye,axis,_,_,lens=self.free
            # Distances are optical-axis distances, never fixed screen regions.
            portHeight=W.altitude(t)*1000.+eye[2]
            eyeDist=lambda p:float(np.linalg.norm(eye-p))
            def pull(p,width):
                z=np.dot(p-eye,axis)
                if z>.45 and z>.74*eyeDist(p):self.filmPlane=(float(z),width)
            if eyeDist(W.BRIDGE)<13.:
                self.filmPlane=(2.65,1.48)
            elif eyeDist(W.P2)<12.:
                self.filmPlane=(3.1 if lens>800. else 4.4,1.96)
            elif eyeDist(W.P9)<156. and 1672.<t<1688.:
                if eyeDist(W.P9)<30. and t<1677.53:self.filmPlane=(6.5 if lens<900. else 15.,1.7)
                elif t<1677.916:pull(W.P9,2.32)
                else:
                    import rupture
                    pull(rupture.corner(t),2.86)
            elif 2008.<t<2013.:
                pull(W.air(min(t,2010.04),14)[0],2.35)
                if 2008.5<=t<2010.04 and self.filmPlane[0]>0.:
                    self.filmPlane=(max(26.,self.filmPlane[0]),3.2)
                if self.filmPlane[0]<1.:self.filmPlane=(1.8,.96)
            elif 1289.<t<1309. and -10.<portHeight<19.:
                self.filmPlane=(15.5,2.12)
            elif 1531.<t<1660. or 2031.<t<2041.:
                self.filmPlane=(91. if t<1660. else 370.,1.42)
        if ss>1 and getattr(self,"shutter",1.) and getattr(self,'trajectory',None):
            self.exposurePath=self.trajectory

        if ss>1 and getattr(self,"shutter",1.) and self.free is not None:
            if 1997.05<t<2025.95:
                import flightdeck
                p,ax=flightdeck.pose(t)
                # Reproject every exposure sample into the moving local frame; the pilot
                # and canopy should not have different shutter transforms.
                if np.linalg.norm(self.free[0]-p)<.54:self.onboard=(p,ax)
            alt=W.altitude(t)*1000.
            if self.free[0][2]+alt<2200. and (np.linalg.norm(self.free[0][:2])>287. or self.free[0][2]<-800.):
                self.port_height=alt
        return super().render(t,ss,fps)
    def sample(self,t,jit):
        eye,d,r,q,f=self.free
        camera_valid=False
        if self.exposurePath:
            camera=self.exposurePath(t)
            if (np.dot(d,camera[1])>.991 and np.dot(r,camera[2])>.984
                    and np.linalg.norm(eye-camera[0])<18. and abs(camera[-1]-f)<.18*f):
                eye,d,r,q,f=camera
                camera_valid=True
        if not camera_valid and self.onboard:
            import flightdeck
            p,ax=self.onboard
            point,basis=flightdeck.pose(t)
            delta=basis@ax.T
            eye=point+delta@(eye-p)
            d,r,q=delta@d,delta@r,delta@q
        if not camera_valid and self.port_height is not None:
            eye=eye+W.V(0.,0.,self.port_height-1000.*W.altitude(t))
        x=500/f;y=x*self.h/self.w
        # A real aperture: displace the ray origin and offset the frustum back to
        # the chosen focal plane. Finish on-axis so subsequent depth picks stay exact.
        focus=getattr(self,'lens_distance',None)
        if focus and self.lens_count>1:
            index=self.lens_index
            self.lens_index+=1
            if index<self.lens_count-1:
                angle=2.39996323*index
                radius=math.sqrt((index+.5)/(self.lens_count-1))*min(.49,max(.004,focus*.0085))
                offset=radius*np.array([math.cos(angle),math.sin(angle)])
                eye=eye+offset[0]*r+offset[1]*q
                jit=tuple(np.array(jit)-offset*(self.w/(2*x*focus)))
            else:jit=(0.,0.)
        vp=view(eye,d,r,q,x,y)
        vp[:2]-=np.array(jit)[:,None]*2./np.array([self.w,self.h])[:,None]*vp[3]
        sun=unit(np.array([-.46,-.82,.46]))
        ef=sorted([e for e in W.flashpoints(t) if 0<e[3]<11.],key=lambda p:-np.linalg.norm(eye-p[:3]))[-4:]
        effects={('fx%d'%i):v for i,v in enumerate((ef+[(0,0,0,-1)]*4)[:4])}
        alt=W.altitude(t)
        un=dict(stationZ=W.ring_z(t),eye=eye,rdx=r*x,rdy=q*y,forward=d,sun=sun,resolution=(self.w,self.h),jit=jit,time=t,alt=alt,vol=self.noise,grainmap=self.grain,atlas=self.atlas,skyQuality=self.quality,**effects)
        if self.console:un["consoleAtlas"]=self.console.atlas
        stack=[]
        def draw(obj,p=(0,0,0),a=0.,swing=None):
            stack.append((obj,p,a,inside,elapsed,swing))
        inside=0.;elapsed=0.
        def wreck(parts,pos,dt):
            for i,mesh in enumerate(parts):
                if parts is self.ninebits:
                    origin,orientation=tracking.pose('09',i,t)
                    draw(mesh,origin,0.,orientation)
                else:
                    offs,turn=tracking.offset(i,dt)
                    draw(mesh,pos+offs,turn)
        z=W.ring_z(t);zero=W.V(0,0,0)
        ground=-1000.*alt
        hill=eye[2]-ground
        if self.harbor and hill<4900.:
            self.harbor.draw(draw,t,ground,eye)
        if hill<4000. and ground< -3900.:
            draw(self.outer,W.V(0,0,ground))
            for pt in W.CABLES:
                draw(self.rail,pt+W.V(0.,0.,ground))
                draw(self.remoteShip,pt+W.V(0.,0.,ground+85.+16*math.cos(pt[0]+t*.31)))
            for i in range(6):draw(self.small,W.V(0,0,ground+365.+460.*i))
        if abs(eye[2])<9000.:draw(self.outer)
        # Place each car in a guide channel. Frame origin rides SEV-02.
        engines={}
        for i,p in enumerate(W.CABLES):
            draw(self.rail,p)
            if t<2030.5:draw(self.markers,p+W.V(0,0,z%56))
            if i==0:centre=W.P2
            elif i==1:centre=W.P9
            else:centre=p+W.V(0,0,W.smooth((t-1165.4)/7.3)*(162*math.sin(i*4.65+t*.047)+23*(i-3)))
            live=True
            if i==1 and t>1677.70833333333:
                live=False
                if t<1691.:wreck(self.ninebits,centre,t-1677.70833333333)
            else:
                such=self.nine if i==1 else (self.ship if i==0 or np.linalg.norm(eye-centre)<162 else self.remoteShip)
                draw(such,centre)
            engines['car%d'%i]=(*centre,float(live))
        draw(self.rail,W.BRIDGE)
        draw(self.exterior,W.BRIDGE)
        inside=1.
        if self.console:self.console.draw(draw,t,eye)
        if self.bay and np.linalg.norm(eye-W.P2)<125.:
            self.bay.draw(draw,t,eye)
        draw(self.deck,W.BRIDGE)
        bridge_ground=W.V(85.,-572.,ground+82.)
        near_control=np.linalg.norm(eye-bridge_ground)<380.
        if near_control:draw(self.deck,bridge_ground)
        if near_control or np.linalg.norm(eye-W.BRIDGE)<258.:
            if t!=self.last:
                reload(self.people,crew.people(t,self.operators));self.last=t
            for operator in self.operators:draw(operator,bridge_ground if near_control else W.BRIDGE)
            draw(self.people,bridge_ground if near_control else W.BRIDGE)
        inside=0.
        for j in range(-4,5):
            p=W.V(0,0,z+460*j)
            if p[2]<ground+95:continue
            # Leave the lower launch shaft clear before the first transfer platform.
            if t<1189. and ground+331.<p[2]<ground+1470.:continue
            if j==0 and t>=2033.86:
                wreck(self.arcs,p,t-2033.86)
            else:draw(self.big if (j+min(17,math.floor(((t-1677.68)*22.5+170)/460)))%2 else self.small,p)
        if t>2020:
            wreck(self.hub,W.V(0,0,z+max(0.,2030.-t)**2*36.),max(0.,t-2034.55)**1.7*.059)
        self.airdeck.draw(draw,t,eye,un)
        self.rain.draw(draw,t)
        self.squad.draw(draw,t)
        for e in ef:
            elapsed=e[3];draw(self.bits,e[:3])
        # Directional shadow fit around the transfer train, independent of the active camera.
        axis=unit(np.cross(sun,[0,0,1]))
        up=np.cross(axis,sun)
        ls=np.eye(4)
        city=hill<1800. and eye[2]<-min(50.,alt*530.)
        span=564. if city else 246.
        ls[:3,:3]=[axis/span,up/span,-sun/(span*3.)]
        ls[:3,3]=-ls[:3,:3]@np.array([0,-157 if city else -46,ground+94 if city else 0])
        gl.Enable(2929)
        def render_meshes(shader,items):
            if not hasattr(shader,'meshvars'):
                shader.meshvars=tuple(gl.GetUniformLocation(shader.p,key) for key in (b'shift',b'spin',b'age',b'interior',b'swingX',b'swingY',b'swingZ',b'bodyScale'))
            off,rot,age,inter,xu,yu,zu,body=shader.meshvars
            posing=False
            gl.Uniform1f(body,0.)
            rotating=False
            gl.Uniform3f(xu,0.,0.,0.)
            for mesh,p,a,inner,dt,R in items:
                if R is not None:
                    gl.Uniform3f(xu,*R[0]);gl.Uniform3f(yu,*R[1]);gl.Uniform3f(zu,*R[2]);rotating=True
                elif rotating:
                    gl.Uniform3f(xu,0.,0.,0.);rotating=False
                gl.Uniform3f(off,*p);gl.Uniform2f(rot,math.cos(a),math.sin(a))
                gl.Uniform1f(inter,inner);gl.Uniform1f(age,dt)
                if hasattr(mesh,"apply"):
                    mesh.apply(shader);posing=True
                elif posing:
                    gl.Uniform1f(body,0.);posing=False
                mesh.draw()
        bounds=Bounds(stack)
        self.shadow.use();gl.Clear(256)
        self.shadows.bind(VP=ls)
        render_meshes(self.shadows,(item for item in bounds.select(ls) if item[3]<.5 and abs(item[1][2]-(ground if city else 0))<=2000.))
        sunfire=self.fireAtlas.render(t,ef,eye,bounds,self.shadows,render_meshes)
        self.geo.use();gl.ClearColor(0,0,0,0);gl.Clear(16384|256)
        self.mesh.bind(VP=vp,livery=self.livery,LS=ls,depthMap=self.shadow.depth,**sunfire,**un)
        render_meshes(self.mesh,bounds.select(vp))
        gl.Disable(2929)
        self.streaks.project_frame(ef,un)
        self.sky.draw(self.hdr,craft=self.geo.col,fuel=W.smooth((t-1165)/1.4),**engines,**un)
        self.squad.composite(self,t,eye,vp,r,q)
        return .95
if __name__=='__main__':
    s=Stage(1280,720)
    for i,(t,m) in enumerate([(1169,7),(1532,5),(1676,3),(1678.23,3),(1678.4,4),(1678.35,1),(2035.53,6),(1900.4,4),(1647,2),(1680.6,7)]):
        s.free=W.camera_view(t,m)
        Image.fromarray(s.render(t,4)).resize((768,432)).save('scene%d.jpg'%i,quality=94)
    s.display=True
    gl.Finish();a=time.perf_counter()
    for i in range(120):s.render(1678+i*.005)
    gl.Finish();print('1280x720 benchmark',120/(time.perf_counter()-a),'fps')

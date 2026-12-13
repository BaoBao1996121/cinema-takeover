"""An ensemble in shared space. Same meshes and materials for all cameras.
World Y up, +Z towards the front of the cabin. All dimensions are cm.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image
import gpu as g
from portrait import ROOT,ASSETS,atlas,unit,view,orbit,src,full,ambience
from acting import Morph
from weaving import Textile,ear_anchors
from luminary import Luminary
from crosscut import ExposureField
from skin_tiles import Tiles
from blocking import StageMarks,normalize,matrix,chain,rot,progress
I=np.eye(4)
def load_rgba(path):
    rgba=np.array(Image.open(path).convert('RGBA'))
    return g.Tex(rgba.shape[1],rgba.shape[0],32856,data=rgba,mip=True)
class Model:
    def __init__(self,path,excise=None):
        with np.load(path) as fil:
            v=np.ascontiguousarray(fil['vertices'],'f')
            idx=fil['triangles']
        if excise is not None:idx=idx[v[idx[:,0],9]!=excise]
        idx=np.ascontiguousarray(idx,np.uint32)
        self.vbo=g.Mesh(v)
        self.buffer=g.ident(g.GenBuffers)
        self.n=idx.size
        g.BindBuffer(34963,self.buffer)
        g.BufferData(34963,idx.nbytes,g.pointer(idx),35044)
        lo=v[:,:3].min(axis=0);hi=v[:,:3].max(axis=0)
        self.centre=(lo+hi)*.5;self.half=(hi-lo)*.5
        self.name=path.stem
        self.keys=None;self.blend=0.
    def install(self,values,keys):
        data=np.ascontiguousarray(values,np.int16)
        assert data.shape==(len(keys),self.vbo.n,6)
        self.keys=keys;self.slice=data[0].nbytes
        self.motion=g.ident(g.GenBuffers)
        g.BindVertexArray(self.vbo.va)
        g.BindBuffer(34962,self.motion)
        g.BufferData(34962,data.nbytes,g.pointer(data),35044)
        self.pair=None
        for loc in (5,6,7,8):g.EnableVertexAttribArray(loc)
        self.pose(1.)
        self.half+=np.array([33.,46.,52.])
    def pose(self,u):
        if self.keys is None:return
        end=min(len(self.keys)-1,max(1,int(np.searchsorted(self.keys,u))))
        self.blend=float((u-self.keys[end-1])/(self.keys[end]-self.keys[end-1]))
        if self.pair==end:return
        g.BindVertexArray(self.vbo.va)
        g.BindBuffer(34962,self.motion)
        for j in range(4):
            g.VertexAttribPointer(5+j,3,5122,0,12,(end-1+j//2)*self.slice+6*(j%2))
        self.pair=end
    def draw(self):
        g.BindVertexArray(self.vbo.va)
        g.DrawElements(4,self.n,5125,None)
def frustum(cam):
    return np.array([cam[3]+cam[0],cam[3]-cam[0],cam[3]+cam[1],cam[3]-cam[1],cam[3]+cam[2],cam[3]-cam[2]])
def inside(F,centre,half):
    d=F[:,:3]
    return not (d@centre+F[:,3]+np.abs(d)@half<0.).any()
def camera_matrix(cam,offset,w,h,near=.41,far=3230.):
    e,d,r,u,f=cam
    vp=view(e,d,r,u,500./f,500./f*h/w)
    vp[2]=vp[3]*((far+near)/(far-near))
    vp[2,3]-=2.*far*near/(far-near)
    vp[:2]+=np.outer(offset,vp[3])
    return vp

class Performer:
    def __init__(self,i,shared):
        self.id=i
        self.textile=None;self.illumination=Luminary(i)
        self.folder=folder=ASSETS.with_name(f'crew{i:02d}')
        self.rig=Morph(folder)
        self.skin=Tiles(folder/'skin.rhs')
        self.head=Model(folder/'head.npz',20)
        self.book=atlas('portrait',folder)
        self.contact=load_rgba(folder/'contact.png')
        self.tint=load_rgba(folder/'observation.png')
        self.fabric=atlas('costume',folder)
        self.items={}
        self.items['chair']=shared
        for name in ('tunic','trousers','roses','sleeves','hands','sleeves_held','hands_held','sleeves_point','hands_point'):
            if (folder/(name+'.npz')).is_file():self.items[name]=Model(folder/(name+'.npz'))
        if i==3:
            for name in ('sleeves_raise','hands_raise'):
                self.items[name]=Model(folder/(name+'.npz'))
        if (folder/'personal.npz').is_file():self.items['personal']=Model(folder/'personal.npz')
        if i in (2,3):
            with np.load(folder/'transition.npz') as sequence:
                for part in ('sleeves','hands'):
                    self.items[part+('_point' if i==2 else '_raise')].install(sequence[part],sequence['keys'])
        self.shadow=g.Target(1536,1536,False,True)
        self.previous=None
        self.active=False
        self.last=None
    def stage(self,q,scene,cam,vp):
        self.q=q
        self.root=root=q['root'];self.model=model=q['head'];self.size=q['scale']
        local_vp=vp@root
        F=frustum(local_vp)
        self.active=inside(F,(0.,-60.,17.),(46.,83.,71.))
        if not self.active:return
        near_face=inside(F,(0.,-2.,-4.),(18.,26.,21.))
        self.near_face=near_face
        self.invroot=matrix(root[:3,:3].T/(self.size**2))
        self.invroot[:3,3]=-self.invroot[:3,:3]@root[:3,3]
        self.part=[]
        self.visible=[]
        pressed=(max(0.,-model[0,2]),max(0.,model[0,2]))
        for name in ('chair','tunic','sleeves','trousers','roses','hands'):
            if name in ('sleeves','hands') and q['arm']:name+='_'+q['arm']
            obj=self.items.get(name)
            if obj is None:continue
            obj.pose(q['fraction'])
            transform=I
            if name=='chair':transform=self.invroot@q['chair']
            sub=(obj,transform,pressed if name!='chair' else (-1.,0.))
            self.part.append(sub)
            if inside(F,obj.centre,obj.half+5.):self.visible.append(sub)
        self.rig.update(q['morph'])
        self.skin.on=scene.skin_on
        if near_face and scene.skin_on and not scene.clay:self.skin.set(q['source'],q['last'],q.get('surface'))
        self.eye=chain(self.invroot,cam[0])
        self.axis=self.invroot[:3,:3]@cam[1]*self.size
        sun=self.invroot[:3,:3]@scene.sun*self.size
        self.sun=sun
    def cast_shadow(self,scene):
        if not self.active:return
        model,q,sun=self.model,self.q,self.sun
        token=(self.rig.sequence,model.tobytes(),q['arm'],sun.tobytes(),q['fraction'],q['motion'].tobytes())
        if self.previous!=token:
            tangent=unit(np.cross(sun,[0.,1.,0.]))
            up=np.cross(tangent,sun)
            ls=I.copy()
            ls[:3,:3]=[tangent/54.,up/54.,-sun/144.]
            ls[:3,3]=-ls[:3,:3]@[1.,-13.,-2.]
            self.LS=ls
            self.shadow.use();g.Clear(256)
            scene.depth.bind(VP=ls,seatNo=float(self.id))
            self.draw(scene.depth,True)
            self.previous=token
    def draw(self,shader,shadow=False):
        p=self.rig.weights
        if self.id==2:
            leftEar,rightEar=ear_anchors(self.model)
            shader.bind(earL=leftEar,earR=rightEar)
        if self.near_face or shadow:
            gaze=p[2:4]
            if self.skin.on and self.skin.available and self.skin.sight is not None:gaze=self.skin.sight
            shader.bind(model=self.model,cloth=(0.,0.),gaze=gaze,eyeHome=self.rig.eyes,jaw=p[4],lid=p[:2],bodyPart=0.)
            self.rig.draw()
            self.head.draw()
            if 'personal' in self.items:self.items['personal'].draw()
        for obj,m,cloth in (self.part if shadow else self.visible):
            part={'chair':0.,'tunic':1.,'trousers':2.,'sleeves':3.,'hands':4.,'roses':5.}[obj.name.split('_')[0]]
            shader.bind(model=m,cloth=cloth,yoke=float(obj.name=='tunic'),bodyPart=part,bodyMotion=self.q['motion'],handPhase=obj.blend)
            obj.draw()
    def show(self,scene,vp):
        if not self.active:return
        look=unit((self.eye-self.model[:3,3])@self.model[:3,:3])
        delta=np.dot(look,self.q['look'])
        u=min(1.,max(0.,(.992-delta)/.427))
        support=float(u**1.21*(1.38-.38*u))
        if self.id==4:
            # The filmed wide shot is strongly defocused. Retain the pose
            # and time-dependent mouth but favour the sharper identity
            # observations when a visitor approaches this seat.
            t=np.clip((198.-np.linalg.norm(self.eye-self.model[:3,3]))/92.,0.,1.)
            support=max(support,float(.828*t*t*(3.-2.*t)))
        layer=self.skin.bind()
        if scene.weave and scene.wardrobe and not scene.clay and not scene.measure and self.textile:
            layer.update(self.textile.uniforms(scene,self.q))
        else:layer.update(sampleCount=0.)
        layer.update(self.illumination.uniforms(scene.k,scene.n,scene.lighting if scene.weave and not scene.measure else 0.,scene.join,scene.light_end))
        scene.shell.bind(VP=vp@self.root,eye=self.eye,sun=self.sun,LS=self.LS,shadowMap=self.shadow.depth,
                         withSpecs=float('personal' in self.items),sightAxis=self.axis*self.size,seatNo=float(self.id),**layer,portrait=self.book,costume=self.fabric,
                         grain=scene.grain,contactField=self.contact,hasContact=1.,observation=self.tint,offAxis=support,
                         headView=look,diagnostic=float(scene.clay),measureMaterial=scene.measure,daylight=scene.window,
                         lamp=scene.lamp,takeNo=scene.k,cutBlend=scene.join)
        self.draw(scene.shell)
class Interior:
    def __init__(self,bounce=True):
        folder=ROOT/'asset'/'cabin'
        labels=('cases','seatgroup','background','aft','starboard','decks','vestibule','port','forward')
        self.pieces={label:Model(folder/(label+'.npz')) for label in labels}
        self.fabric=atlas('interior',folder)
        self.paint=g.Shader(src('compartment.vert'),src('compartment.frag'))
        if bounce and (folder/'bounce.npz').is_file():
            with np.load(folder/'bounce.npz') as data:self.install_bounce(data)
        else:
            # Keep distinct sampler types on distinct units even during
            # an asset build with the illumination term disabled.
            self.strength=0.
            self.field=g.Tex(2,2,32856,data=np.zeros((2,2,8),'u1'))
            self.pages=self.field
            self.grid=(0.,0.,0.,1.)
    def install_bounce(self,data):
        def volume(tex,nearest):
            d,h,w,c=tex.shape
            assert c==4 and tex.dtype==np.uint8
            return g.Tex(w,h,32856,data=np.ascontiguousarray(tex.reshape(d,h,w*c)),near=nearest)
        self.pages=volume(data['index'],True)
        self.field=volume(data['values'],False)
        self.grid=(*data['origin'],1./float(data['pitch']))
        self.strength=1.
    def show(self,scene,vp,cam):
        e,d,r,u,f=cam
        self.paint.bind(VP=vp,eye=e,opticalAxis=d,diagnostic=float(scene.clay),daylight=scene.window,beam=scene.beam,
                        secs=(scene.n-29791.)/24.,skyLamp=scene.skylight,windSide=float(scene.k),cutBlend=scene.join,fabric=self.fabric,grain=scene.grain,retraction=0.,
                        setCells=self.pages,setLight=self.field,setGrid=self.grid,setPower=self.strength)
        F=frustum(vp)
        # The long lens starts beyond two retractable set walls. Keep
        # walkable side and front cells behind them, including when the
        # player turns away from the action before descending the aisle.
        lateral=progress(202.,256.,-e[0])
        axial=progress(165.,239.,e[2])
        for label,obj in self.pieces.items():
            if label=='vestibule' and axial<=.0 and lateral<=.0:continue
            if label in ('port','forward'):
                phase=axial if label=='forward' else lateral
                if phase>=.999999:continue
                shift=234.*phase
                if inside(F,obj.centre+[0.,shift,0.],obj.half):
                    self.paint.bind(retraction=shift)
                    obj.draw()
            elif inside(F,obj.centre,obj.half):obj.draw()
class Cabin:
    def __init__(self,w,h,room=True,wardrobe=True,bounce=True):
        self.w=w;self.h=h;self.flow=StageMarks()
        self.grain=g.Tex(1024,1024,33321,data=np.random.default_rng(39).integers(0,256,(1024,1024),dtype='u1'),wrap=True)
        self.geo=g.Target(w,h,True,True,fmt=34836)
        self.frame=g.Target(w,h)
        self.out=g.Target(w,h,fmt=32856)
        self.finish=g.Shader(full,ambience)
        self.copy=g.Shader(full,src('glass.frag'))
        self.gather=g.Shader(full,src('gather.frag'))
        self.relays=[g.Target(max(1,w//r),max(1,h//r)) for r in (3,9,27)]
        self.depth=g.Shader(src('cast.vert'),'void main(){}')
        self.weave=wardrobe;self.wardrobe=wardrobe;self.lighting=1.
        base=src('cast.frag').replace('void main(){',src('weave.glsl')+src('carriage.glsl')+src('scatter.glsl')+'\nvoid main(){')
        base=base.replace('/* garment-radiance */','color=cabinLamp(color,N,V,lit,chip,observed);\n'+src('weave_color.glsl')+'\ncolor=corrected(color);')
        base=base.replace('if(measureMaterial>1.5){','if(measureMaterial>2.5){hit=vec4(lampChart(),seatNo);return;}\n    if(measureMaterial>1.5){')
        self.shell=g.Shader(src('cast.vert'),base)
        with np.load(ROOT/'asset'/'cabin'/'illumination.npz') as data:
            self.lights={int(k):data[k] for k in data.files}
        self.field=ExposureField(self.flow,self.lights)
        self.skin_on=True;self.dof=1.;self.measure=0.;self.clay=False
        self.chair=Model(ASSETS/'chair.npz')
        self.cast={i:Performer(i,self.chair) for i in self.flow.seats}
        if wardrobe:
            for i,cast in self.cast.items():cast.textile=Textile(i)
        self.room=Interior(bounce) if room else None
        self.pixel=1./w,1./h
        self.at(39,29791)
    def at(self,k,n):
        if hasattr(self,"blocking"):self.blocking.sample(k,n)
        else:self.flow.frame(k,n)
        self.k=k;self.n=n
        bank=self.lights[k]
        j=int(n)-int(bank[0,0])
        if not 0<=j<len(bank):raise ValueError('light clock '+str((k,n)))
        s=n-int(n)
        light=bank[j,1:]*(1.-s)+bank[min(j+1,len(bank)-1),1:]*s
        self.local_light=light
        self.field.set(self,self.field.eyes[self.k])
        return self.flow.film(self.w/self.h)
    def pivot(self,i=None,part='eyes'):
        i=i or self.flow.primary
        q=self.flow.marks[i]
        local=chain(q['head'],np.array([.0,2.621,2.732])) if part=='eyes' else np.array([0.,-21.,6.88])
        return chain(q['root'],local)
    def render(self,cam=None,offset=None,ss=1,display=False,focus=None):
        if cam is None:cam,offset=self.flow.film(self.w/self.h)
        if offset is None:offset=np.zeros(2)
        e,d,r,u,f=cam
        self.field.set(self,e)
        distance=np.linalg.norm(e-[0.,-21.,3.])
        vp=camera_matrix(cam,offset,self.w,self.h,max(.31,min(8.18,(distance-295.)*.219)))
        g.Enable(2929)
        for a in self.cast.values():a.stage(self.flow.marks[a.id],self,cam,vp)
        for a in self.cast.values():a.cast_shadow(self)
        g.Disable(2929)
        self.frame.use();g.ClearColor(0,0,0,0);g.Clear(16384)
        g.BlendFunc(1,1)
        for i in range(ss):
            jit=np.array([(i+.5)/ss-.5,(i*.6180339887+.5)%1.-.5])
            mat=vp.copy()
            mat[:2]-=np.outer(jit*2./[self.w,self.h],vp[3])
            self.geo.use();g.Clear(16384|256);g.Enable(2929)
            for a in self.cast.values():a.show(self,mat)
            if self.room and not self.measure:self.room.show(self,mat,cam)
            g.Disable(2929)
            if self.measure:
                rgba=np.empty((self.h,self.w,4),np.uint8 if self.measure==1. else np.float32)
                g.ReadPixels(0,0,self.w,self.h,g.RGBA,g.U8 if self.measure==1. else g.FLOAT,g.pointer(rgba))
                return rgba[::-1]
            g.Enable(3042)
            self.finish.draw(self.frame,actor=self.geo.col,grain=self.grain,amount=1./ss,subsurface=1.,focal=f*self.w*.001,pixel=self.pixel)
            g.Disable(3042)
        autofocus=focus is not None and focus<0.
        focus=float(np.dot(d,self.pivot()-e)) if focus is None else float(focus)
        stops={39:2.28,42:3.537,43:1.621,44:1.17,45:1.471,46:1.067}
        diameter=stops[self.k]+(stops[self.join[0]]-stops[self.k])*self.join[1]
        aperture=diameter*self.dof if focus>4. else 0.
        if autofocus:aperture=.385*min(1.,4.59*self.dof)
        if not self.clay:
            srcLayer=self.frame
            for j,dest in enumerate(self.relays):
                self.gather.draw(dest,tex=srcLayer.col,stepSize=(1.226/srcLayer.x,1.226/srcLayer.y),gate=float(j==0))
                srcLayer=dest
        self.copy.draw(self.out,tex=self.frame.col,grain=self.grain,geom=self.geo.col,pixel=self.pixel,
                       glow0=self.relays[0].col,glow1=self.relays[1].col,glow2=self.relays[2].col,
                       focus=-1. if autofocus else max(2.,focus),focal=f*self.w*.001,lamp=self.lamp,takeNo=self.k,cutBlend=self.join,aperture=aperture,diagnostic=float(self.clay))
        err=g.GetError()
        if err:raise RuntimeError('cabin GL '+hex(err))
        return self.out.col if display else self.out.read()

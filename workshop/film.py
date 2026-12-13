"""SEV-02 | GPU reconstruction and offline renderer."""
import numpy as np
from pathlib import Path
import os,math,sys,time,subprocess,argparse
from math import pi,sin,cos,radians,tan,exp
from PIL import Image
import gpu as gl
from kit import cabin,cables,station,unit
from track import camera,project_on_gate,hoops,traffic,flare
ROOT=Path(__file__).resolve().parent
def src(f):return (ROOT/f).read_text(encoding='utf-8-sig')
full="""out vec2 tc;
void main(){tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
gl_Position=vec4(2.*tc-1.,0.,1.);}"""
def smooth(x):
    s=float(np.clip(x,0,1))
    return s*s*(3.-2.*s)
def view(eye,d,r,u,w,h):
    m=np.eye(4);m[:3,:3]=np.array([r/w,u/h,-d])
    m[:3,3]=-m[:3,:3]@eye
    near,far=.083,13000.
    proj=np.eye(4);proj[2,2]=-(far+near)/(far-near)
    proj[2,3]=-2*far*near/(far-near);proj[3,2]=-1.;proj[3,3]=0.
    return proj@m
duration=17.
class Renderer:
    def __init__(self,w,h,quality):
        self.w=w;self.h=h;self.quality=quality
        common=src('common.glsl')
        self.free=None
        self.mesh=gl.Shader(src('mesh.vert'),common+src('mesh.frag'))
        self.sky=gl.Shader(full,common+src('sky.frag'))
        self.post=gl.Shader(full,common+src('post.frag'))
        rng=np.random.default_rng(276)
        self.grain=gl.Tex(1024,1024,33321,data=rng.integers(0,256,(1024,1024),dtype=np.uint8),wrap=True)
        self.noise=gl.Tex(128,128,33321,data=rng.integers(0,256,(128,128,128),dtype=np.uint8),wrap=True)
        self.atlas=gl.Tex(4096,4096,32849,data=np.array(Image.open(ROOT/'panels.png')),mip=True)
        self.geo=gl.Target(w,h,True,True)
        self.hdr=gl.Target(w,h)
        self.frame=gl.Target(w,h)
        self.mips=[[gl.Target(w//k,h//k) for m in range(2)] for k in (2,4,8,16)]
        self.smear=[gl.Target(w//8,h//8) for i in range(2)]
        self.out=gl.Target(w,h,fmt=32856)
        self.ship=gl.Mesh(cabin())
        self.rail=gl.Mesh(cables())
        self.outer=gl.Mesh(cables(True));self.bundle=gl.Mesh(cables(2))
        self.big=gl.Mesh(station(True));self.small=gl.Mesh(station(False))
        print("geometry",sum(o.n for o in [self.ship,self.rail,self.outer,self.big,self.small])//3,"triangles",flush=True)
    def sample(self,t,jit):
        k=t*24
        path=camera(t)
        eye,d,r,q,f=self.free if self.free is not None else path
        y=209.375/f;x=y*self.w/self.h
        vp=view(eye,d,r,q,x,y)
        vp[:2]-=np.array(jit)[:,None]*2./np.array([self.w,self.h])[:,None]*vp[3]
        sun=unit(np.array([-.46,-.82,.46]))
        un=dict(eye=eye,rdx=r*x,rdy=q*y,forward=d,sun=sun,resolution=(self.w,self.h),jit=jit,time=t,vol=self.noise,grainmap=self.grain,atlas=self.atlas)
        zero=(0.,0.,0.)
        meshes=[(self.ship,zero,0.),(self.rail,zero,0.)]
        exhaust=dict(A=(0,0,0,0),B=(0,0,0,0),C=(0,0,0,0))
        if self.free is None:
            for i,(start,end,fn) in enumerate(traffic):
                if start<=k<=end:
                    px,py,s=fn(k)
                    center=project_on_gate(path,px,py,s)
                    meshes+= [(self.ship,center,0.),(self.rail,center,0.)]
                    exhaust['ABC'[i]]=(*center,1.)
            for start,end,full,fn in hoops:
                if start<=k<=end:
                    px,py,rad,angle=fn(k)
                    center=project_on_gate(path,px,py,rad/108.)
                    meshes.append((self.big if full else self.small,center,radians(angle)))
            # Additional pitch-matched groups of load cables
            if k<156:
                meshes.append((self.rail,(0,67,0),0.))
            fan=np.interp(k,[0,70,100,120,144,173,196,214,236,256,283,303,317,355,385,408],[1180,820,591,530,525,501,458,507,602,675,696,646,530,430,425,472])
            sweep=radians(np.interp(k,[0,173,195,212,243,265,284,313,351,408],[0,0,-5,-20,-36,-38,-32,0,0,0]))
            for j in (-1,0,1):
                if j==0 and k<135:continue
                h=fan*j
                base=np.interp(k,[0,125,175,210,241,271,286,315,360,408],[500,500,495,472,493,520,520,511,503,487])
                py=418+sin(sweep)*h
                px=base+cos(sweep)*h-185*sin(sweep)
                if j<0 and k>182:py+=np.interp(k,[182,215,246,269,290,317],[0,54,35,-475,-510,0])
                scale=np.interp(k,[0,90,130,168,196,241,272,314,373,408],[5.,3.4,3.8,6.,7.1,8.3,9.3,7.7,6.,10.2])*(.58*smooth((k-134)/27.)+.005 if j==0 else 1.)
                p=project_on_gate(path,px,py,scale)
                meshes.append((self.bundle,p,sweep))
            fire=flare(k)
        else:
            meshes.append((self.outer,(0.,103.,0.),0.))
            for j in range(-2,4):
                meshes.append((self.big if j%2==0 else self.small,(0.,103.,100.+585.*j),0.))
            for i,center in enumerate([(89.,154.5,262.),(-89.,154.5,-172.)]):
                meshes.extend([(self.ship,center,0.),(self.rail,center,0.)])
                exhaust['ABC'[i]]=(*center,1.)
            fire=(0,0,0)
        gl.Enable(2929)
        self.geo.use();gl.ClearColor(0,0,0,0);gl.Clear(16384|256)
        self.mesh.bind(VP=vp,**un)
        off=gl.GetUniformLocation(self.mesh.p,b'shift')
        rot=gl.GetUniformLocation(self.mesh.p,b'spin')
        for mesh,p,a in meshes:
            gl.Uniform3f(off,*p);gl.Uniform2f(rot,cos(a),sin(a));mesh.draw()
        gl.Disable(2929)
        self.sky.draw(self.hdr,craft=self.geo.col,fire=fire,**un,**exhaust)
        return 1.
    def render(self,t,ss=1,fps=24):
        if self.free is None and ss>3 and any(abs(t*24-p)<4 for p in (102,194,230,239,285,330,395)):
            ss*=2
        # At rest the viewer requests one sub-sample per input poll. Offline
        # renders and explicit photographs still use a single complete exposure.
        index=getattr(self,'refine_index',None)
        if index is None or index==0:
            self.frame.use();gl.ClearColor(0,0,0,0);gl.Clear(16384)
        gl.BlendFunc(1,1)
        for j in range(ss) if index is None else (index,):
            u=(j+.5)/ss-.5
            jitter=(u,((j*.61803398875+.5)%1.-.5))
            bright=self.sample(max(0,t+u*getattr(self,"shutter",1.)*(.38 if t>=4 else .28)/fps),jitter)
            gl.Enable(3042)
            self.post.draw(self.frame,mode=0,img=self.hdr.col,brightness=1/ss)
            gl.Disable(3042)
        resolved=self.frame.col
        if index is not None and index+1<ss:
            # Normalise a *copy*, retaining the exact full-quality accumulation
            # order. The final sample takes the original rendering path.
            self.post.draw(self.hdr,mode=0,img=resolved,brightness=ss/(index+1))
            resolved=self.hdr.col
        c=resolved
        for j,(aa,bb) in enumerate(self.mips):
            self.post.draw(aa,mode=1,img=c,brightness=int(j==0))
            self.post.draw(bb,mode=2,img=aa.col,axis=(1.55,0))
            self.post.draw(aa,mode=2,img=bb.col,axis=(0,1.55))
            c=aa.col
        a,b=self.smear
        self.post.draw(a,mode=2,img=self.mips[2][0].col,axis=(3.,0))
        self.post.draw(b,mode=2,img=a.col,axis=(7.5,0))
        self.post.draw(self.out,mode=3,img=resolved,smallA=self.mips[0][0].col,smallB=self.mips[2][0].col,smallC=self.mips[3][0].col,smallD=b.col,sceneDepth=self.geo.col,filmPlane=getattr(self,"filmPlane",(0.,0.)),brightness=bright,fade=1.,time=t)
        err=gl.GetError()
        if err:raise Exception('OpenGL error '+hex(err))
        return self.out.read() if not getattr(self,"display",False) else self.out.col
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--width',type=int,default=2560)
    parser.add_argument('--fps',type=int,default=24)
    parser.add_argument('--ss',type=int,default=6)
    parser.add_argument('--quality',type=float,default=1.)
    parser.add_argument('--silent',action='store_true')
    parser.add_argument('--stills',nargs='+',type=int)
    parser.add_argument('--out',type=Path,default=Path('SEV02.mp4'))
    opt=parser.parse_args()
    w=opt.width;h=2*round(w*.209375)
    ren=Renderer(w,h,opt.quality)
    start=time.monotonic()
    if opt.stills:
        for t in opt.stills:
            im=Image.fromarray(ren.render(t/24,opt.ss,opt.fps))
            im.save('key%03d.jpg'%t,quality=96,subsampling=0)
            print(t,round(time.monotonic()-start,3),flush=True)
    else:
        import imageio_ffmpeg as ff
        audio=opt.out.with_suffix('.wav')
        if not opt.silent:
            from sound import soundtrack
            soundtrack(audio,duration)
        cmd=[ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-c:v','rawvideo','-pix_fmt','rgb24','-s',str(w)+'x'+str(h),'-r',str(opt.fps),'-i','-',*([] if opt.silent else ['-i',str(audio)]),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','16','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart',str(opt.out)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=w*h*3)
        for frame in range(int(duration*opt.fps)):
            pic=ren.render(frame/opt.fps,opt.ss,opt.fps)
            proc.stdin.write(np.ascontiguousarray(pic))
            if frame%24==0:print('frame',frame,'time',round(time.monotonic()-start,2),flush=True)
        proc.stdin.close()
        assert proc.wait()==0
        print(opt.out,round(time.monotonic()-start,2),flush=True)

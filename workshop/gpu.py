"""Off-screen OpenGL 4.5 binding for 64-bit Windows."""
import ctypes as c
import numpy as np
I,U,P,F,D,B,S=c.c_int,c.c_uint,c.c_void_p,c.c_float,c.c_double,c.c_ubyte,c.c_char_p
ogl=c.WinDLL('opengl32')
def fn(lib,name,ret,*args):
    f=getattr(lib,name);f.restype=ret;f.argtypes=args
    return f
user,gd=c.windll.user32,c.windll.gdi32
# A top-level window with its own OpenGL DC, processing standard keyboard and mouse messages.
class WindowClass(c.Structure):
    _fields_=[('style',U),('proc',P),('extraClass',I),('extraWindow',I),('instance',P),('icon',P),('cursor',P),('bg',P),('menu',P),('name',c.c_wchar_p)]
module=fn(c.windll.kernel32,'GetModuleHandleW',P,P)(None)
cursor=fn(user,'LoadCursorW',P,P,P)(None,32512)
wc=WindowClass(0x23,c.cast(user.DefWindowProcW,P),0,0,module,None,cursor,None,None,'WitnessGL')
assert fn(user,'RegisterClassW',c.c_ushort,P)(c.byref(wc))
hw=fn(user,'CreateWindowExW',P,U,c.c_wchar_p,c.c_wchar_p,U,I,I,I,I,P,P,P,P)(0,wc.name,'Witness',0x00cf0000,0,0,960,540,None,None,module,None)
assert hw
hdc=fn(user,'GetDC',P,P)(hw)
pfd=(c.c_ubyte*40)()
pfd[0]=40;pfd[2]=1;pfd[4]=0x25;pfd[9]=32;pfd[23]=24;pfd[24]=8
pix=fn(gd,'ChoosePixelFormat',I,P,P)(hdc,pfd)
assert fn(gd,'SetPixelFormat',I,P,I,P)(hdc,pix,pfd)
rc=fn(ogl,'wglCreateContext',P,P)(hdc)
assert fn(ogl,'wglMakeCurrent',I,P,P)(hdc,rc)
proc=fn(ogl,'wglGetProcAddress',P,S)
def gl(name,ret,*args):
    tag='gl'+name
    if hasattr(ogl,tag): f=fn(ogl,tag,ret,*args)
    else:
        addr=proc(tag.encode())
        if not addr: raise RuntimeError('Driver missing '+name)
        f=c.WINFUNCTYPE(ret,*args)(addr)
    globals()[name]=f
for rec in """GetString S U
CreateShader U U
ShaderSource V UIPP
CompileShader V U
GetShaderiv V UUP
GetShaderInfoLog V UIPP
CreateProgram U
AttachShader V UU
LinkProgram V U
GetProgramiv V UUP
GetProgramInfoLog V UIPP
UseProgram V U
GetUniformLocation I US
Uniform1i V II
UniformMatrix4fv V IIBP
GenFramebuffers V IP
BindFramebuffer V UU
FramebufferTexture2D V UUUUI
CheckFramebufferStatus U U
DrawBuffer V U
ReadBuffer V U
GenTextures V IP
BindTexture V UU
ActiveTexture V U
TexParameteri V UUI
TexImage2D V UIIIIIUUP
TexImage3D V UIIIIIIUUP
GenerateMipmap V U
GenBuffers V IP
BindBuffer V UU
BindBufferBase V UUU
ClearBufferData V UUUUP
MemoryBarrier V U
DispatchCompute V UUU
BufferData V ULPU
GenVertexArrays V IP
BindVertexArray V U
VertexAttribPointer V UIUBIP
EnableVertexAttribArray V U
DrawArrays V UII
Viewport V IIII
ClearColor V FFFF
Clear V U
Enable V U
Disable V U
ReadPixels V IIIIUUP
GetError U
Finish V
BlendFunc V UU
PixelStorei V UI""".splitlines():
    V=None;L=c.c_ssize_t
    name,*fmt=rec.split()
    gl(name,*(globals()[k] for k in ''.join(fmt)))
gl('Uniform4fv',None,I,I,P)
for i in (1,2,3,4):gl('Uniform%df'%i,None,I,*([F]*i))
print(GetString(0x1F01),GetString(0x1F02),flush=True)

T2=3553;T3=32879;FB=36160;DEPTH=36096;COLOR=36064;FLOAT=5126;RGB=6407;RED=6403;RGBA=6408;U8=5121
def ident(f):
    i=U(); f(1,c.byref(i)); return i.value
def pointer(a):return a.ctypes.data
class Tex:
    def __init__(self,x,y,fmt=34842,*,data=None,wrap=False,mip=False,near=False):
        self.x=x;self.y=y;self.tex=ident(GenTextures);self.k=T3 if data is not None and data.ndim==3 and data.shape[2]>4 else T2
        k=self.k
        BindTexture(k,self.tex)
        for m in (10242,10243,32882):TexParameteri(k,m,10497 if wrap else 33071)
        TexParameteri(k,10241,9987 if mip else (9728 if near else 9729))
        TexParameteri(k,10240,9728 if near else 9729)
        layout={33190:6402,33191:6402,36012:6402,32849:RGB,33321:RED,34843:RGB}.get(fmt,RGBA)
        dt=U8 if fmt in (32849,32856,33321) else FLOAT
        src=pointer(data) if data is not None else None
        if k==T3:TexImage3D(k,0,fmt,x,y,len(data),0,layout,dt,src)
        else:TexImage2D(k,0,fmt,x,y,0,layout,dt,src)
        if mip:GenerateMipmap(k)
class Target:
    def __init__(self,x,y,color=True,depth=False,fmt=34842):
        self.x=x;self.y=y;self.fb=ident(GenFramebuffers)
        self.use()
        if color:
            self.col=Tex(x,y,fmt)
            FramebufferTexture2D(FB,COLOR,T2,self.col.tex,0)
        else:DrawBuffer(0);ReadBuffer(0)
        if depth:
            self.depth=Tex(x,y,36012,near=True)
            FramebufferTexture2D(FB,DEPTH,T2,self.depth.tex,0)
        assert CheckFramebufferStatus(FB)==36053
    def use(self):
        BindFramebuffer(FB,self.fb);Viewport(0,0,self.x,self.y)
    def read(self):
        self.use()
        a=np.empty((self.y,self.x,3),np.uint8)
        ReadPixels(0,0,self.x,self.y,RGB,U8,pointer(a))
        return a[::-1]
def program(vs,fs):
    p=CreateProgram()
    stages=((vs,35633),(fs,35632)) if vs is not None else ((fs,37305),)
    for code,ty in stages:
        s=CreateShader(ty)
        st=S(('#version 450 core\n'+code).encode())
        ShaderSource(s,1,c.byref(st),None)
        CompileShader(s)
        status=I()
        GetShaderiv(s,35713,c.byref(status))
        if not status.value:
            buf=c.create_string_buffer(4096);GetShaderInfoLog(s,4096,None,buf)
            raise Exception(buf.value.decode())
        AttachShader(p,s)
    LinkProgram(p);GetProgramiv(p,35714,c.byref(status))
    if not status.value:
        buf=c.create_string_buffer(4096);GetProgramInfoLog(p,4096,None,buf)
        raise Exception(buf.value.decode())
    return p
class Shader:
    def __init__(self,vs,fs):
        self.p=program(vs,fs);self.locs={}
    def bind(self,**kwargs):
        UseProgram(self.p)
        t=0
        for key,v in kwargs.items():
            if key not in self.locs:self.locs[key]=GetUniformLocation(self.p,key.encode())
            i=self.locs[key]
            if i<0:continue
            if isinstance(v,Tex):
                ActiveTexture(33984+t);BindTexture(v.k,v.tex);Uniform1i(i,t);t+=1
            elif np.isscalar(v):Uniform1f(i,float(v))
            elif np.shape(v)==(4,4):
                a=np.ascontiguousarray(v,dtype='f');UniformMatrix4fv(i,1,1,pointer(a))
            else:globals()['Uniform%df'%len(v)](i,*v)
    def draw(self,target,**kwargs):
        target.use();self.bind(**kwargs)
        BindVertexArray(empty);DrawArrays(4,0,3)
class Mesh:
    def __init__(self,a):
        self.centre=(0.,0.,0.)
        self.radius=None
        if len(a) and a.ndim==2 and a.shape[1]>=3:
            extent=[(float(col.min()),float(col.max())) for col in a[:,:3].T]
            self.centre=tuple((lo+hi)*.5 for lo,hi in extent)
            self.radius=sum((hi-lo)**2 for lo,hi in extent)**.5*.5
        self.n=len(a);self.va=ident(GenVertexArrays);BindVertexArray(self.va)
        self.buf=ident(GenBuffers); BindBuffer(34962,self.buf)
        BufferData(34962,a.nbytes,pointer(a),35044)
        for i,(size,off) in enumerate([(3,0),(3,3),(3,6),(1,9),(2,10)]):
            VertexAttribPointer(i,size,FLOAT,0,48,off*4);EnableVertexAttribArray(i)
    def draw(self):
        BindVertexArray(self.va);DrawArrays(4,0,self.n)
empty=ident(GenVertexArrays)
PixelStorei(3333,1); PixelStorei(3317,1)

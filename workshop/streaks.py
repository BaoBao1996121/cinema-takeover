"""Conservative GPU screen tiling for finite, depth-tested luminous trails."""
import gpu as gl

SSBO=0x90D2
UPDATE_BARRIER=0x200
STORAGE_BARRIER=0x2000

class Streaks:
    def __init__(self,code):
        self.project=gl.Shader(None,code)
        self.buffer=gl.ident(gl.GenBuffers)
        self.capacity=0

    def project_frame(self,active,uniforms):
        # Storage is shared by the normal viewport and off-screen 4K photos.
        w,h=uniforms['resolution']
        size=140*32+60*16+((w+15)//16)*((h+15)//16)*5*8
        gl.BindBufferBase(SSBO,0,self.buffer)
        if self.capacity<size:
            gl.BufferData(SSBO,size,None,35048)
            self.capacity=size
        t=uniforms["time"]
        if not (active or 1677.69<t<1681.86 or 2007.99<t<2014.01):return
        gl.MemoryBarrier(UPDATE_BARRIER)
        gl.ClearBufferData(SSBO,0x8236,0x8D94,0x1405,None)
        self.project.bind(**uniforms)
        gl.DispatchCompute(35,5,1)
        gl.MemoryBarrier(STORAGE_BARRIER)

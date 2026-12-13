"""Seekable workstation-only source. Bounded lookahead, frame-level CRCs;
no OpenGL calls, no network and no dependence on decoder playback position.
"""
from pathlib import Path
import os,json,zlib,mmap,concurrent.futures,collections
import numpy as np
SHA='674915cf829c2aa3298fc96278af050a9e862cc7557d257a9956d69037996eab'
LIB=Path(os.getenv('RUHUA_LIBRARY',str(Path(__file__).resolve().parent/'outputs'/'library')))
FIRST,LAST=27360,49080
def number(t):return min(LAST-1,max(FIRST,int(t*24+.00001)))

class Vault:
    def __init__(self,root=LIB):
        import monitor,cv2
        self.cv=cv2
        v=monitor.findfilm()
        if not v or not v.is_file():raise FileNotFoundError('Local source unavailable')
        meta=json.loads((root/'gates.json').read_bytes())
        self.data=root/'gates.rhf'
        if (meta.get('format')!='RHF-1' or meta['source']!=SHA
            or meta['media_size']!=v.stat().st_size or self.data.stat().st_size!=meta['bytes']
            or (meta['start'],meta['end'],meta['fps'])!=(FIRST,LAST,24)
            or meta['gate']!=[1920,692] or meta['depth']!=[672,242]):
            raise ValueError('Incompatible RHF or film')
        self.list=meta['records']
        cursor=0
        for i,(n,offset,j,d,*_) in enumerate(self.list):
            if n!=FIRST+i or offset!=cursor or min(j,d)<8:raise ValueError(f'Broken RHF index near {n}')
            cursor+=j+d
        if cursor!=meta['bytes'] or len(self.list)!=LAST-FIRST:raise ValueError('Incomplete RHF index')
        with self.data.open('rb') as f:self.mem=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        self.pool=concurrent.futures.ThreadPoolExecutor(max_workers=2,thread_name_prefix='RHF')
        self.buf=collections.OrderedDict()
        self.prev=None
    def bytes(self,n):
        if not FIRST<=n<LAST:raise IndexError(n)
        k,o,j,d,checksum,*_=self.list[n-FIRST]
        b=self.mem[o:o+j+d]
        if zlib.crc32(b)!=checksum:raise OSError(f'Corrupt RHF record {k}')
        return b,j
    def decode(self,n):
        payload,j=self.bytes(n)
        bgr=self.cv.imdecode(np.frombuffer(payload,'u1',count=j),self.cv.IMREAD_COLOR)
        if bgr is None or bgr.shape!=(692,1920,3):raise OSError(f'Bad colour at {n}')
        depth=np.frombuffer(zlib.decompress(payload[j:]),'u1').reshape(242,672)
        return bgr,depth
    def get(self,n,ahead=2):
        if n in self.buf:
            hit=self.buf.pop(n)
            result=hit.result()
            self.buf[n]=hit
        else:
            task=concurrent.futures.Future()
            result=self.decode(n)
            task.set_result(result)
            self.buf[n]=task
        delta=1 if self.prev is None or n>=self.prev else -1
        self.prev=n
        for a in range(1,ahead+1):
            k=n+delta*a
            if k not in self.buf and FIRST<=k<LAST:self.buf[k]=self.pool.submit(self.decode,k)
        while len(self.buf)>7:self.buf.popitem(last=False)[1].cancel()
        return result
    def close(self):
        self.pool.shutdown(wait=True,cancel_futures=True)
        self.buf.clear()
        self.mem.close()

def audit():
    import time
    v=Vault()
    start=time.monotonic()
    nbytes=0
    try:
        for n in range(FIRST,LAST):
            b,j=v.bytes(n)
            nbytes+=len(b)
            if n%61==0 or n in (FIRST,LAST-1,28032,28108,28119,28418):v.decode(n)
            if (n-FIRST+1)%2400==0:print(n,'CRC OK',round(time.monotonic()-start,2),flush=True)
        print('RHF',LAST-FIRST,nbytes,'bytes, CRCs passed, seconds',time.monotonic()-start,flush=True)
    finally:v.close()
if __name__=='__main__':audit()

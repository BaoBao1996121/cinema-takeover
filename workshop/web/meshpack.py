"""Versioned, chunked stream for WebGL. Geometry remains indexed and editable.

The wire layout is byte planes of deltas, deflated for fast decode by the
platform. The resident VAO is 20 bytes per vertex instead of 48. No external
WASM, fonts, JavaScript runtime, or remote decoding service is needed.
"""
from pathlib import Path
import gzip, hashlib, io, json, struct
from time import perf_counter
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ASSET=ROOT/'asset'
def wire(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'),
                      default=lambda a:a.tolist() if isinstance(a,(np.generic,np.ndarray)) else str(a)).encode()
def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def plane(arr,delta=True):
    a=np.ascontiguousarray(arr).reshape(len(arr),-1)
    if delta:
        a=np.diff(a,axis=0,prepend=np.zeros_like(a[:1]))
    return a.view('u1').T.copy().tobytes()

def weld(v,idx=None):
    if idx is not None:
        keys,inv=np.unique(np.asarray(idx).ravel(),return_inverse=True)
        if len(keys)==len(v):return v,idx.ravel()
        return v[keys],inv
    # Preserve authoring order. np.unique by itself sorts by float bit
    # patterns, destroying post-transform locality on large static sets.
    items=np.ascontiguousarray(v).view('V48').reshape(-1)
    _,i,rev=np.unique(items,return_index=True,return_inverse=True)
    order=np.argsort(i)
    remap=np.empty_like(order)
    remap[order]=np.arange(len(order))
    return v[i[order]],remap[rev]

def quantize(v,idx=None,*,axes=None):
    v,idx=weld(v,idx)
    assert np.isfinite(v).all() and v.shape[1]==12 and idx.size%3==0
    lo,hi=v.min(0),v.max(0)
    if axes is not None:lo[:3],hi[:3]=axes
    span=hi[:3]-lo[:3]
    white=max(float(hi[6:9].max()),1.)
    bias=min(0.,float(lo[6:9].min()))
    white-=bias
    assert hi[9]<=65535 and lo[9]>=0
    pos=np.rint((v[:,:3].astype('d')-lo[:3])/np.maximum(span,1e-9)*65535.).clip(0,65535).astype('<u2')
    role=np.rint(v[:,9]).astype('<u2')
    n=np.rint(v[:,3:6]*127.).clip(-127,127).astype('i1')
    rgb=np.rint((v[:,6:9]-bias)*(255./white)).clip(0,255).astype('u1')
    half=bool(lo[10:].min()<0 or hi[10:].max()>1.00001)
    uv=v[:,10:12].astype('<f2').view('<u2') if half else np.rint(v[:,10:12]*65535.).clip(0,65535).astype('<u2')
    itype='<u2' if len(v)<65536 else '<u4'
    # Per attribute word deltas separate the high/low bytes; padding is
    # reinserted in the worker rather than shipped over the wire.
    arr=[pos,role,n,rgb,uv,idx.astype(itype)]
    payload=b''.join(plane(a) for a in arr)
    return dict(kind='mesh',v=len(v),n=idx.size,lo=lo[:3],span=span,white=white,bias=bias,half=half),payload

class Bundle:
    def __init__(self,key,verbose=False):
        self.key=key
        self.verbose=verbose
        self.items={}
        self.buf=io.BytesIO()
    def add(self,label,data,**meta):
        assert label not in self.items
        self.buf.write(b'\0'*(-self.buf.tell()%4))
        self.items[label]=dict(meta,offset=self.buf.tell(),bytes=len(data))
        self.buf.write(data)
        if self.verbose:print(' ',label,meta.get('v','-'),len(data),flush=True)
    def json(self,key,data):
        self.add(key,wire(data),kind='json')
    def array(self,key,a,dtype=None,delta=False,**kwargs):
        a=np.ascontiguousarray(a,dtype=dtype)
        assert a.dtype.str[1:] in ('i1','u1','i2','u2','f4','u4')
        self.add(key,plane(a) if delta else a.tobytes(),kind='array',type=a.dtype.str[1:],shape=a.shape,delta=delta,**kwargs)
    def mesh(self,name,v,idx=None,**kwargs):
        meta,b=quantize(v,idx,**kwargs)
        self.add(name,b,**meta)
    def model(self,name,path,drop=None):
        with np.load(path) as a:
            if 'verts' in a:self.mesh(name,a['verts'])
            else:
                v=a['vertices'];idx=a['triangles']
                if drop is not None:idx=idx[v[idx[:,0],9]!=drop]
                self.mesh(name,v,idx)
    def picture(self,key,im,quality=89,scale=1.,**meta):
        if isinstance(im,(str,Path)):im=Image.open(im)
        if isinstance(im,np.ndarray):im=Image.fromarray(im)
        if scale!=1.:
            im=im.resize(tuple(max(1,round(s*scale)) for s in im.size),Image.Resampling.LANCZOS)
        enc=io.BytesIO()
        im.save(enc,format='WEBP',quality=min(100,quality),method=4,exact=True,lossless=quality>100)
        self.add(key,enc.getvalue(),kind='image',width=im.width,height=im.height,**meta)
    def emit(self,out,level=7):
        meta=wire(self.items)
        raw=b'RH03'+struct.pack('<I',len(meta))+meta+b'\0'*(-len(meta)%4)+self.buf.getvalue()
        data=gzip.compress(raw,compresslevel=level,mtime=0)
        digest=sha(data)
        filename=self.key+'-'+digest[:18]+'.bin'
        if len(data)>24*1024*1024:raise ValueError('split '+self.key)
        out=Path(out)
        out.mkdir(parents=True,exist_ok=True)
        (out/filename).write_bytes(data)
        print('%-16s %9d -> %9d bytes  %2d items'%(self.key,len(raw),len(data),len(self.items)),flush=True)
        return dict(file=filename,hash=digest,size=len(data),raw=len(raw),items=len(self.items))

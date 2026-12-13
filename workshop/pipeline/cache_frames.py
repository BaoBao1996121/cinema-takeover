"""Build optional ID-checked, local, seekable records for 24 Hz photographic projection.
Derived colour stays on this workstation, outside the repository. No network access.
"""
import cv2
import math,time,os,subprocess as sp,json,zlib,hashlib,sys,struct,collections,concurrent.futures,threading
from pathlib import Path
from scipy.ndimage import gaussian_filter1d,median_filter
import numpy as np
from proof import BASE,CACHE,movie,ff
FIRST,LAST=27360,49080
FORMAT='RHF-1'
EXPECTED='674915cf829c2aa3298fc96278af050a9e862cc7557d257a9956d69037996eab'
def source_hash():
    with movie().open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def calibrate(data):
    q=np.empty((len(data),4),np.float32)
    for i in range(0,len(data),256):
        a=np.asarray(data[i:i+256,::4,::4],dtype=np.float32)
        if not np.isfinite(a).all():raise RuntimeError('Nonfinite depth')
        q[i:i+len(a)]=np.percentile(a,[.15,50,98.0,99.85],axis=(1,2)).T
    shots=json.loads((BASE/'shots.json').read_text('utf-8-sig'))
    scale=np.zeros((len(data),2),'f')
    for shot in shots:
        i,j=shot['frame']-FIRST,shot['end']-FIRST
        z=q[i:j][:,[0,3]]
        # A cut is a hard boundary. Preserve large changes within a dolly, filter small scale drift.
        zz=gaussian_filter1d(median_filter(z,size=(5,1),mode='nearest'),1.1,axis=0,mode='nearest')
        stable=z*.34+zz*.66
        lo=stable[:,0]*.95
        hi=np.maximum(stable[:,1],q[i:j,2])
        scale[i:j,0]=lo;scale[i:j,1]=255./np.maximum(.4,hi-lo)
    assert (scale[:,1]>0).all()
    return scale
def run():
    cv2.setNumThreads(1)
    root=Path(os.getenv('RUHUA_LIBRARY',str(BASE/'user_cache')))
    root.mkdir(exist_ok=True,parents=True)
    target=root/'gates.rhf'
    idx=root/'gates.json'
    progress=root/'processing.log'
    if idx.exists() and target.is_file() and '--restart' not in sys.argv:
        print('cache already present');return
    start=time.perf_counter()
    sha=source_hash()
    if sha!=EXPECTED:raise ValueError('wrong media for this shot list')
    data=np.memmap(CACHE/'da'/'raw.f16',dtype='<f2',mode='r',shape=(LAST-FIRST,242,672))
    scales=calibrate(data)
    ffmpeg=ff.get_ffmpeg_exe()
    path=target.with_suffix('.part')
    print('source checked, ranges solved',time.perf_counter()-start,'s',flush=True)
    rows=[]
    if progress.exists() and path.exists() and '--restart' not in sys.argv:
        for row in progress.read_text('utf8').splitlines():
            try:rec=json.loads(row)
            except ValueError:break
            if rec[0]!=FIRST+len(rows) or rec[1]+rec[2]+rec[3]>path.stat().st_size:break
            rows.append(rec)
    progress.write_text(''.join(json.dumps(r)+'\n' for r in rows),'utf8')
    begin=FIRST+len(rows)
    assert begin<=LAST
    skip=begin%24
    cmd=[ffmpeg,'-nostdin','-v','error','-ss',str(begin//24),'-c:v','hevc_cuvid','-i',str(movie()),'-frames:v',str(LAST-begin+skip),'-an','-sn','-vf','scale=1920:804:flags=lanczos,crop=1920:692','-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','-']
    def encode(n,frame):
        i=n-FIRST
        im=np.frombuffer(frame,'u1').reshape(692,1920,3)
        ok,jpeg=cv2.imencode('.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,97])
        if not ok:raise RuntimeError(n)
        def plane(k):
            lo,s=scales[k];return np.clip((np.array(data[k],dtype='f')-lo)*s,0,255)
        d=plane(i)
        if not np.isfinite(d).all():raise ValueError(n)
        # A light edge-aware filter suppresses quantisation steps from the offline network.
        d=cv2.bilateralFilter(d,5,6,1.1)
        q=(d+.5).astype(np.uint8)
        p=zlib.compress(q.tobytes(),2)
        return n,jpeg.tobytes(),p,float(q.std()),float(q[83:159,257:414].mean())
    def source():
        if begin==LAST:return
        p=sp.Popen(cmd,stdout=sp.PIPE,creationflags=0x08000000)
        try:
            size=1920*692*3
            if skip:assert len(p.stdout.read(size*skip))==size*skip
            for n in range(begin,LAST):
                image=p.stdout.read(size)
                if len(image)!=size:raise IOError(f'Decode stopped at {n}')
                yield n,image
            p.stdout.close()
            if p.wait()!=0:raise IOError('decode error')
        finally:
            if p.poll() is None:p.terminate();p.wait()
    with concurrent.futures.ThreadPoolExecutor(4) as pool,path.open('a+b') as out,progress.open('a',encoding='utf8') as log:
        offset=sum(rows[-1][1:4]) if rows else 0
        out.truncate(offset);out.seek(offset)
        work=collections.deque()
        def consume():
            n,jpeg,dep,std,centre=work.popleft().result()
            assert n==FIRST+len(rows)
            rec=[n,out.tell(),len(jpeg),len(dep),zlib.crc32(dep,zlib.crc32(jpeg)),round(std,3),round(centre,3)]
            out.write(jpeg);out.write(dep);rows.append(rec)
            log.write(json.dumps(rec)+'\n')
            if (n+1-begin)%240==0 or n==LAST-1:
                out.flush();log.flush()
                print('cache',n+1,'/',LAST,'%.1f MB %.1f fps'%(out.tell()/1.e6,(n+1-begin)/(time.perf_counter()-start)),flush=True)
        for n,rgb in source():
            work.append(pool.submit(encode,n,rgb))
            if len(work)>=9:consume()
        while work:consume()
    assert len(rows)==LAST-FIRST
    path.replace(target)
    meta=dict(format=FORMAT,source=sha,media_size=movie().stat().st_size,bytes=target.stat().st_size,
              start=FIRST,end=LAST,fps=24,gate=[1920,692],depth=[672,242],records=rows)
    staging=idx.with_suffix('.part')
    staging.write_text(json.dumps(meta,separators=(',',':')),'utf8')
    staging.replace(idx)
    print('cache complete',len(rows),time.perf_counter()-start,min(r[5] for r in rows))
if __name__=='__main__':run()

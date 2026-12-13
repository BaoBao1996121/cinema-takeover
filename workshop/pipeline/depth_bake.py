"""Offline relative depth for cinema gates. The game does not import Torch or ComfyUI.
Run from the local depth installation's interpreter, e.g. pipeline/build.ps1.
The monotonically indexed cache is resumable by batch. No reference RGB is stored.
"""
import argparse,os,sys,subprocess as sp,time,hashlib,json,threading,queue
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
FIRST=27360; LAST=49080
def findmovie():
    name=os.getenv('SEV_MOVIE')
    if name:return Path(name)
    raise FileNotFoundError("Set SEV_MOVIE to the source material before running this stage")
def frames(first,end,batch,w,h,ffmpeg):
    # Start at a whole second so the source's millisecond time base never skips the first frame.
    skip=first%24
    cmd=[ffmpeg,'-nostdin','-v','error','-ss',str(first//24),'-c:v','hevc_cuvid','-resize','1920x804','-i',str(findmovie()),'-an','-sn','-vf',f'crop=1920:692,scale={w}:{h}:flags=bicubic','-fps_mode','passthrough','-frames:v',str(end-first+skip),'-pix_fmt','rgb24','-f','rawvideo','-']
    p=sp.Popen(cmd,stdout=sp.PIPE,creationflags=0x08000000 if os.name=='nt' else 0)
    try:
        stride=w*h*3
        if skip:assert len(p.stdout.read(skip*stride))==skip*stride
        for i in range(first,end,batch):
            b=min(end-i,batch)
            chunk=p.stdout.read(stride*b)
            if len(chunk)!=stride*b:raise IOError('incomplete video decode at '+str(i))
            yield i,np.frombuffer(chunk,np.uint8).reshape(b,h,w,3).copy()
        p.stdout.close()
        if p.wait()!=0:raise RuntimeError('ffmpeg decode failed')
    finally:
        if p.poll() is None:p.terminate();p.wait()
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('--first',type=int,default=FIRST)
    ap.add_argument('--end',type=int,default=LAST)
    ap.add_argument('--batch',type=int,default=4)
    ap.add_argument('--width',type=int,default=1008)
    ap.add_argument('--height',type=int,default=364)
    ap.add_argument('--label',default='da')
    ap.add_argument('--precision',choices=['bf16','fp32'],default='bf16')
    opt=ap.parse_args()
    root=Path(os.environ['RUHUA_CACHE'])/opt.label
    root.mkdir(exist_ok=True,parents=True)
    config={'first':opt.first,'end':opt.end,'shape':[242,672],'width':opt.width,'height':opt.height,'precision':opt.precision,
            'source':findmovie().stat().st_size,'model':Path(os.environ['RUHUA_MODEL']).name}
    meta=root/'info.json'
    if meta.exists():assert json.loads(meta.read_text('utf-8'))==config
    else:meta.write_text(json.dumps(config,indent=1),'utf8')
    data=root/'raw.f16'
    stride=242*672*2
    last=data.stat().st_size//stride if data.exists() else 0
    if opt.first+last>=opt.end: print('complete',last);return
    import torch,torch.nn.functional as F
    from safetensors.torch import load_file
    comfy=Path(os.environ['RUHUA_DEP'])/'ComfyUI'
    sys.path[:0]=[str(comfy/'custom_nodes'/'ComfyUI-DepthAnythingV2'),str(comfy)]
    from depth_anything_v2.dpt import DepthAnythingV2
    print('depth',config,'device',torch.cuda.get_device_name(0),flush=True)
    torch.set_num_threads(3)
    net=DepthAnythingV2(encoder='vitb',features=128,out_channels=[96,192,384,768])
    print(net.load_state_dict(load_file(os.environ['RUHUA_MODEL']),strict=True))
    net.cuda().eval()
    m=torch.tensor([.485,.456,.406],device='cuda').view(1,3,1,1)
    s=torch.tensor([.229,.224,.225],device='cuda').view(1,3,1,1)
    first=opt.first+last
    source=frames(first,opt.end,opt.batch,opt.width,opt.height,os.environ['RUHUA_FFMPEG'])
    pending=queue.Queue(maxsize=4)
    def produce():
        try:
            for pair in source:pending.put(pair)
        except BaseException as e:pending.put(e)
        finally:pending.put(None)
    thread=threading.Thread(target=produce,daemon=True);thread.start()
    start=time.perf_counter()
    out=open(data,'ab')
    try:
        out.truncate(last*stride)
        with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16,enabled=opt.precision=='bf16'):
            while True:
                rec=pending.get()
                if rec is None:break
                if isinstance(rec,BaseException):raise rec
                idx,a=rec
                batch=torch.from_numpy(a).to('cuda',non_blocking=True).permute(0,3,1,2).float()
                x=net(((batch/255.-m)/s).contiguous())
                dep=F.interpolate(x[:,None].float(),size=(242,672),mode='bilinear',align_corners=False,antialias=True)[:,0].half().cpu().numpy()
                if not np.isfinite(dep).all():raise ArithmeticError(idx)
                out.write(dep.tobytes())
                n=idx+len(a)
                if (idx-first)%(opt.batch*48)==0 or n==opt.end:
                    out.flush()
                    elapsed=time.perf_counter()-start
                    print('frame',n,'of',opt.end,'%.2f fps  elapsed %.1fs  %.0f MB  range %.3f - %.3f'%( (n-first)/elapsed,elapsed,torch.cuda.max_memory_allocated()/1.e6,dep.min(),dep.max()),flush=True)
    finally:
        out.close()
    assert data.stat().st_size==(opt.end-opt.first)*stride
if __name__=='__main__':run()

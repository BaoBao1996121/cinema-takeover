"""Cut the local reference into independently seekable, silent VP9 shots.

Input is the production master at 24 fps. Use its integer frame numbers and
the same 1920 x 692 gate as the 3D solve. Audio belongs to the main clock.
"""
import argparse,hashlib,json,struct,subprocess as sp,tempfile
from pathlib import Path
import imageio_ffmpeg as ff
import numpy as np
from cutlist import Edit

W,H=1440,520
FPS=24
GOP=12

def run(args,out=False):
    p=sp.run([ff.get_ffmpeg_exe(),'-nostdin','-v','error','-y',*map(str,args)],
             check=True,stdout=sp.PIPE if out else None,creationflags=getattr(sp,'CREATE_NO_WINDOW',0))
    return p.stdout

def extract(movie,work,a,b):
    # Seek to a whole second in front of the cut. Skip whole frames, never a
    # rounded millisecond offset at the cut itself (Matroska has a 1 ms scale).
    path=work/f'{a}.yuv'
    base=a//FPS-1
    skip=a-base*FPS
    for gpu in (True,False):
        try:
            run(['-ss',base,*(['-c:v','hevc_cuvid'] if gpu else []),'-i',movie,'-map','0:v:0',
                 '-an','-sn','-frames:v',b-a,'-vf',f'trim=start_frame={skip}:end_frame={skip+b-a},'
                 'scale=1920:804:flags=lanczos,format=yuv420p','-fps_mode','passthrough','-f','rawvideo',path])
            if path.stat().st_size==(b-a)*1920*804*3//2:return path
        except sp.CalledProcessError:
            if not gpu:raise
    raise ValueError('Incomplete source at '+str(a))

def encode(raw,skip,c,path,quality):
    # Raw YUV has no matrix tag. Keep the source planes in studio range
    # rather than allowing swscale to round-trip through an inferred matrix.
    run(['-f','rawvideo','-pixel_format','yuv420p','-video_size','1920x804','-framerate',FPS,
         '-skip_initial_bytes',skip*1920*804*3//2,'-i',raw,'-an','-frames:v',c.length,
         '-vf','setparams=colorspace=bt709:range=limited,crop=1920:692:0:56,'
         f'scale={W}:{H}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709,setsar=1',
         '-c:v','libvpx-vp9','-pix_fmt','yuv420p','-threads',6,'-row-mt',1,
         '-tile-columns',2,'-speed',2,'-g',GOP,'-lag-in-frames',0,'-auto-alt-ref',0,
         '-b:v',0,'-crf',quality,'-colorspace','bt709','-color_primaries','bt709',
         '-color_trc','bt709','-map_metadata','-1','-fflags','+bitexact',path])
    # Keep the WebM for the native fallback. Index exact VP9 payload offsets for
    # WebCodecs. No runtime demuxer or second copy of the media is required.
    buf=path.read_bytes()
    ivf=run(['-i',path,'-map','0:v:0','-c','copy','-f','ivf','-'],True)
    assert ivf[:4]==b'DKIF' and ivf[8:12]==b'VP90'
    assert struct.unpack_from('<HH',ivf,12)==(W,H)
    den,num=struct.unpack_from('<II',ivf,16)
    seek=32
    end=0
    samples=[]
    while seek<len(ivf):
        size,pts=struct.unpack_from('<IQ',ivf,seek)
        seek+=12
        frame=ivf[seek:seek+size]
        seek+=size
        pos=buf.index(frame,end)
        end=pos+size
        assert abs(pts*num/den-len(samples)/FPS)<.001
        assert frame[0]>>4==8 and frame[0]&2   # profile 0, displayed frame
        key=not frame[0]&4
        if key:assert frame[1:4]==b'\x49\x83\x42'
        samples.append([pos,size if key else -size])
    assert seek==len(ivf) and len(samples)==c.length
    assert all(any(n>0 for _,n in samples[max(0,i-GOP+1):i+1]) for i in range(len(samples)))
    return buf,samples

def sample_y(buf,n):
    luma=np.frombuffer(buf,'u1').reshape(n,H,W)[:,2::4,2::4]
    return np.clip((luma.astype('f')-16)*255/219,0,255)

def graded_encode(raw,skip,c,path):
    # Gentle motion can be erased by inter-frame prediction. Check each
    # decoded picture against both temporal neighbours of the uncompressed
    # master and spend extra bits only on shots with ambiguous matches.
    ref=sample_y(run(['-f','rawvideo','-pixel_format','yuv420p','-video_size','1920x804',
        '-framerate',FPS,'-skip_initial_bytes',skip*1920*804*3//2,'-i',raw,
        '-frames:v',c.length,'-vf','crop=1920:692:0:56,'
        f'scale={W}:{H}:flags=lanczos,format=yuv420p,extractplanes=y','-f','rawvideo','-'],True),c.length)
    for quality in (24 if c.stage=='cabin' else 27,14,9):
        data,samples=encode(raw,skip,c,path,quality)
        vid=sample_y(run(['-i',path,'-vf','extractplanes=y','-f','rawvideo','-'],True),c.length)
        def mse(x):return (x*x).mean(axis=(1,2))
        error=mse(ref-vid)
        gap=np.minimum(mse(ref[1:]-vid[:-1])-error[:-1],mse(ref[:-1]-vid[1:])-error[1:])
        change=mse(ref[1:]-ref[:-1])
        if not np.any((gap<=0)&(change>0)):break
        print('Check fine motion',c.shot,'CRF',quality,'closest gap',round(float(gap.min()),4),flush=True)
    return data,samples,quality

def build(movie,root):
    dest=root/'build'
    dest.mkdir(parents=True,exist_ok=True)
    edit=Edit('extended')
    records={}
    with tempfile.TemporaryDirectory(dir=root,prefix='raw-reel-') as temp:
        work=Path(temp)
        for a,b in edit.cuts():
            raw=extract(movie,work,a,b)
            for c in edit.rails:
                if not a<=c.start<b:continue
                data,samples,quality=graded_encode(raw,c.start-a,c,work/'clip.webm')
                digest=hashlib.sha256(data).hexdigest()
                name='original'+str(c.shot)
                file=name+'-'+digest[:18]+'.bin'
                assert len(data)<24*1024**2
                (dest/file).write_bytes(data)
                records[name]=dict(file=file,hash=digest,size=len(data),start=c.start,at=c.at,
                                   shot=c.shot,width=W,height=H,samples=samples)
                print(name,c.start,c.length,len(data),'CRF',quality,flush=True)
            raw.unlink()
    assert sum(len(x['samples']) for x in records.values())==edit.length
    (dest/'originals.json').write_text(json.dumps(records,separators=(',',':')),encoding='utf8')
    print('Verified',edit.length,'reference frames',sum(x['size'] for x in records.values()),'bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--movie',type=Path,required=True)
    parser.add_argument('--root',type=Path,required=True)
    arg=parser.parse_args()
    build(arg.movie.resolve(strict=True),arg.root)

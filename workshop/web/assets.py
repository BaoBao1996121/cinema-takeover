"""Shared control mesh, spatial occupancy and soundtrack packaging."""
import tempfile, subprocess
from pathlib import Path
import numpy as np
from meshpack import ASSET, Bundle

def travel():
    from convoy import Fleet
    from dolly import Clearance
    f=Fleet();field=Clearance(f)
    pack=Bundle('walk')
    with np.load(ASSET/'clearance.npz') as file:
        for k in file.files:
            if not k.endswith('_info'):pack.array('hit_'+k,file[k],spec=file[k+'_info'])
    centers=[f.centers(n)+field.bias for n in range(28381,28456)]
    limits=np.column_stack([field.dir.reshape(-1,4),field.box,field.top,f.both])
    pack.array('vehicle',limits,'f4')
    pack.array('route',centers,'f4')
    return pack

def score():
    s=Bundle('score')
    s.add('sound',(Path(__file__).parent/'promo'/'score.mp3').read_bytes(),kind='sound')
    return s

def audio(frames):
    import imageio_ffmpeg
    s=Bundle('audio')
    with tempfile.TemporaryDirectory() as folder:
        out=Path(folder)/'track.mp3'
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-nostdin',
                        '-i',str(ASSET/'voice0.wav'),'-map_metadata','-1','-vn','-t',str(frames/24),
                        '-codec:a','libmp3lame','-b:a','128k','-ar','48000','-ac','2',
                        '-write_xing','1',str(out)],check=True)
        s.add('sound',out.read_bytes(),kind='sound')
    return s

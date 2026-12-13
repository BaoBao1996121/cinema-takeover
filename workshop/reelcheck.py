"""Decode the entire 27-second preview in all three encodings."""
import json
from pathlib import Path
import imageio_ffmpeg as ff
import numpy as np

def audit(path):
    it=ff.read_frames(str(path),pix_fmt="rgb24",output_params=["-vf","scale=160:90"])
    meta=next(it);prior=None;black=[];duplicates=[]
    for i,p in enumerate(it):
        if i>6 and i<645 and np.frombuffer(p,dtype=np.uint8).max()<16:black.append(i)
        if prior==p:duplicates.append(i)
        prior=p
    result=dict(name=path.name,frames=i+1,size=meta["source_size"],fps=meta["fps"],duration=meta["duration"],audio=(meta.get("audio_codec") or "").strip(","),black=black,repeated=duplicates)
    assert i==652 and abs(meta["fps"]-24)<.01 and not black and result["audio"],result
    print(result,flush=True)
    return result
if __name__=="__main__":
    folder=Path(__file__).resolve().parent.parent/"outputs"
    data=[audit(folder/s) for s in ("Witness-Exposure.mp4","Exposure-720p.mp4","Exposure.webm")]
    Path(__file__).with_name("exposure-video.json").write_text(json.dumps(data,indent=2))

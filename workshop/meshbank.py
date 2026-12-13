"""Optional precomputed local geometry. No pickle, video frames or camera data.

Running this module rebuilds the archive from the exact same procedural
generators as development builds. A source edit automatically invalidates it.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import zipfile
import numpy as np

ROOT=Path(__file__).resolve().parent
FILE=ROOT/"models.npz"
SOURCES=("meshbank","kit","crew","crew_control","world","groundmotion","baycraft","suits","cargo")
def signature():
    h=hashlib.sha256()
    for name in SOURCES:
        h.update(name.encode())
        h.update((ROOT/(name+".py")).read_bytes().replace(b"\r\n",b"\n"))
    return h.hexdigest()

def unpack(path):
    with np.load(path,allow_pickle=False) as store:
        if store["source"].item()!=signature():return {}
        out={}
        for key in ["cabin"]+[f"kit{i}" for i in range(3)]+[f"worker{k}_{n}" for k in range(8) for n in range(3)]:
            raw=store[key]
            if raw.dtype!=np.float32 or raw.ndim!=2 or raw.shape[1]!=12 or len(raw)%3:return {}
            if key=="cabin":
                out[key]=raw
                continue
            sizes=store[key+"_lengths"]
            if sizes.shape!=(12,) or sizes.dtype!=np.int64 or np.any(sizes<0) or sizes.sum()!=len(raw):return {}
            ends=np.cumsum(sizes).tolist()
            bounds=tuple(zip([0]+ends[:-1],ends))
            if key.startswith("worker"):out[key]=[raw[a:b] for a,b in bounds]
            else:out[key]=(raw,bounds)
        return out

@lru_cache(maxsize=1)
def archive():
    try:return unpack(FILE)
    except (OSError,ValueError,KeyError,EOFError,zipfile.BadZipFile):
        return {}

def prepare(stage):
    """Allocate once before the first input poll, not while crossing the hull."""
    if stage.bay is not None:
        import cargo
        if stage.bay.set is None:stage.bay.prepare()
        for i in range(3):cargo._pressure_kit(i)
    if stage.harbor is not None:
        import groundmotion,world
        for k in range(8):
            for n in range(3):groundmotion.template(k,n)
        # Materialize the initial apron draw list without displaying or seeking.
        # This allocates the actor buffers that would all be needed on one cut.
        t=1292.4
        eye=world.camera_view(t,10)[0]
        stage.harbor.apron.draw(lambda *args:None,t,-1000.*world.altitude(t),eye)

def build():
    import cargo,groundmotion,meshbank
    # Bypass all baked inputs, including a previously valid archive.
    meshbank.archive=lambda:{}
    values={"source":signature(),"cabin":cargo.cabin()}
    def add(key,parts):
        values[key]=np.vstack(parts)
        values[key+"_lengths"]=np.array([len(p) for p in parts],dtype=np.int64)
    for i in range(3):
        data,spans=cargo._pressure_kit(i)
        add(f"kit{i}",[data[a:b] for a,b in spans])
    for k in range(8):
        for n in range(3):add(f"worker{k}_{n}",groundmotion.template(k,n))
    tmp=FILE.with_suffix(".building.npz")
    np.savez_compressed(tmp,**values)
    assert len(unpack(tmp))==28
    with np.load(tmp,allow_pickle=False) as stored:
        assert all(np.array_equal(a,stored[k]) for k,a in values.items())
    tmp.replace(FILE)
    print("28 mesh sets, byte-equivalent array values, archive bytes",FILE.stat().st_size)

if __name__=="__main__":build()

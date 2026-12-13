"""Local conform. Physical movie frame IDs, short handles for the sound edit, no files fetched."""

import argparse
import os
import subprocess as sp
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.io import wavfile

from cutlist import Edit

BASE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("RUHUA_REEL_CACHE", BASE / "reel-cache"))
EDIT = Edit("extended")
SOUND = [(27901, 28498), (29043, 29214), (29767, 30255)]


def convert(args, **kw):
    return sp.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-y", *map(str, args)],
        check=True,
        creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
        **kw,
    )


def audio(movie):
    for a, b in SOUND:
        buf = convert(
            [
                "-ss",
                f"{a / 24:.8f}",
                "-i",
                movie,
                "-vn",
                "-sn",
                "-map",
                "0:a:0",
                "-t",
                f"{(b - a) / 24:.8f}",
                "-ar",
                48000,
                "-ac",
                2,
                "-f",
                "s16le",
                "-",
            ],
            stdout=sp.PIPE,
        ).stdout
        data = np.frombuffer(buf, "<i2").reshape(-1, 2)
        assert abs(len(data) - (b - a) * 2000) < 48
        path = CACHE / f"pcm-{a}.wav"
        count = (b - a) * 2000
        if len(data) < count:
            data = np.pad(data, ((0, count - len(data)), (0, 0)))
        wavfile.write(path, 48000, data[:count])
        print(path, len(data), flush=True)


def photo(movie, c):
    path = CACHE / f"film-{c.start:05d}.jpg"
    if all((CACHE / f"film-{k:05d}.jpg").is_file() for k in range(c.start, c.end)):
        return
    base = c.start // 24 - 1
    skip = c.start - base * 24
    for gpu in (True, False):
        try:
            convert(
                [
                    "-ss",
                    base,
                    *(["-c:v", "hevc_cuvid"] if gpu else []),
                    "-i",
                    movie,
                    "-an",
                    "-sn",
                    "-map",
                    "0:v:0",
                    "-frames:v",
                    c.length,
                    "-vf",
                    f"trim=start_frame={skip}:end_frame={skip + c.length},"
                    "setparams=colorspace=bt709:range=limited,crop=3840:1384:0:112,"
                    "scale=1920:692:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc,format=yuvj444p",
                    "-fps_mode",
                    "passthrough",
                    "-q:v",
                    1,
                    "-threads",
                    "4",
                    "-c:v",
                    "mjpeg",
                    "-start_number",
                    c.start,
                    CACHE / "film-%05d.jpg",
                ]
            )
            assert path.is_file() and (CACHE / f"film-{c.end - 1:05d}.jpg").is_file()
            print("shot", c.shot, c.start, c.end, c.title, flush=True)
            return
        except sp.CalledProcessError:
            if not gpu:
                raise


def conform(movie):
    CACHE.mkdir(parents=True, exist_ok=True)
    audio(movie)
    for c in EDIT.rails:
        photo(movie, c)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("source", type=Path)
    conform(arg.parse_args().source)

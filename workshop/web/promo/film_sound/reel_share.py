"""Phone copies under 20 MB. Preserve 48 fps and copy the checked AAC stream bit-for-bit."""

import hashlib
import subprocess as sp
import tempfile
from pathlib import Path

import imageio_ffmpeg as ff
from reel_check import check
from reel_cut import BASE, path


def audio(path):
    return hashlib.sha256(
        sp.check_output(
            [
                ff.get_ffmpeg_exe(),
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(path),
                "-vn",
                "-c:a",
                "copy",
                "-f",
                "adts",
                "-",
            ]
        )
    ).hexdigest()


def encode(tall):
    source = path(tall)
    dest = source.parent / "轻量分享" / source.name
    dest.parent.mkdir(exist_ok=True)
    work = dest.with_suffix(".tmp.mp4")
    w, h = (720, 1280) if tall else (1280, 720)
    with tempfile.TemporaryDirectory(dir=BASE) as cache:
        opts = [
            ff.get_ffmpeg_exe(),
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-threads",
            "4",
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-filter_threads",
            "3",
            "-vf",
            f"scale={w}:{h}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p",
            "-c:v",
            "libx264",
            "-threads",
            "7",
            "-preset",
            "fast",
            "-b:v",
            "3470k",
            "-maxrate",
            "6650k",
            "-bufsize",
            "10800k",
            "-g",
            "96",
            "-profile:v",
            "high",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-passlogfile",
            str(Path(cache) / "encode"),
            "-force_key_frames",
            "0,2,4,6,7.5,10,12,14,16,19,20,21,24,26.5,28,30,33,34,36",
        ]
        print("pass 1", dest.name, flush=True)
        sp.run(opts + ["-pass", "1", "-an", "-f", "null", "-"], check=True)
        print("pass 2", dest.name, flush=True)
        sp.run(
            opts
            + [
                "-map",
                "0:a:0",
                "-pass",
                "2",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart+write_colr",
                str(work),
            ],
            check=True,
        )
    assert 0 < work.stat().st_size < 20000000 and audio(work) == audio(source)
    work.replace(dest)
    print(dest.name, dest.stat().st_size, flush=True)
    check(dest, tall)


if __name__ == "__main__":
    for tall in [True, False]:
        encode(tall)

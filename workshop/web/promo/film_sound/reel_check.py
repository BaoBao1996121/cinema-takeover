"""Decode every delivered frame. Check the reference feed and film sound against their *real* source."""

import hashlib
import json
import re
import subprocess as sp
import sys

import cv2
import imageio_ffmpeg as ff
import numpy as np
from reel_cut import frame_info, path
from reel_design import reference_rect, scan
from reel_source import BASE, CACHE, SOUND
from scipy import signal
from scipy.io import wavfile

F = ff.get_ffmpeg_exe()
cv2.setNumThreads(2)


def rms(x):
    return np.sqrt((x**2).mean())


def samples(filename):
    return np.frombuffer(
        sp.check_output(
            [
                F,
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(filename),
                "-vn",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-f",
                "f32le",
                "pipe:1",
            ]
        ),
        "<f4",
    ).reshape(-1, 2)


def offsets(dest, ref, rate=48000):
    out = {}
    for t in [0.1, 2.0, 4.0, 6.5, 10.2, 14.1, 16.1, 19, 22, 25.35, 27.1, 30.2, 34.2, 36.4, 38.5]:
        if t + 1 > min(len(ref), len(dest)) / rate:
            break
        at = round(t * rate)
        span = rate
        x = dest[at : at + span].mean(1)
        y = ref[at : at + span].mean(1)
        cc = signal.correlate(x, y, mode="full", method="fft")
        out[t] = [int(np.argmax(cc) + 1 - len(y)), round(float(np.max(cc) / (rms(x) * rms(y) * len(x))), 6)]
    return out


def cue_test(dest):
    src = {n: wavfile.read(CACHE / f"pcm-{n}.wav")[1].mean(1) / 32768.0 for n, e in SOUND}
    out = {}
    for row in json.loads((BASE / "reel-cues.json").read_bytes())["source"]:
        a = row["source_frame"]
        lead = next(n for n, e in SOUND if n <= a < e)
        off = (a - lead) * 2000 + row["slip_samples"]
        st = round(row["samples"] * 0.117)
        en = round(row["samples"] * 0.908)
        # Midrange check excludes masking by the low-frequency trailer hits.
        filt = signal.butter(2, [390, 6700], fs=48000, btype="bandpass", output="sos")
        x = signal.sosfilt(filt, dest[row["offset"] + st : row["offset"] + en].mean(1))
        y = signal.sosfilt(filt, src[lead][off + st : off + en])
        cc = signal.correlate(x, y, mode="full", method="fft")
        dev = int(np.argmax(cc) + 1 - len(y))
        ratio = float(np.max(cc) / (rms(x) * rms(y) * len(y)))
        out[row["label"]] = [dev, round(ratio, 4)]
    return out


def check(movie, tall):
    buf = movie.read_bytes()
    assert "入画".encode() not in buf and b"astra6.3" in buf
    assert 0 < buf.index(b"moov") < buf.index(b"mdat")
    info = {"name": movie.name, "bytes": len(buf), "sha256": hashlib.sha256(buf).hexdigest()}
    del buf
    p = sp.run(
        [
            F,
            "-hide_banner",
            "-nostdin",
            "-i",
            str(movie),
            "-vn",
            "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    logs = p.stderr.decode("utf8", errors="ignore")
    streams = [
        x.strip()
        for x in logs.splitlines()
        if ("Stream #0:" in x and ("Video:" in x or "Audio:" in x)) or "Duration:" in x
    ]
    info["streams"] = streams[:3]
    data = json.loads(re.search(r'\{\s*"input_i".+?\}', logs, re.S).group(0))
    info["loudness"] = {k: float(v) for k, v in data.items() if k.startswith("input_")}
    assert -14.52 < float(data["input_i"]) < -13.42 and float(data["input_tp"]) <= -0.96
    stereo = samples(movie)
    rate, master = wavfile.read(BASE / "reel-original.wav")
    master = master.astype("f4") / 32768.0
    assert len(stereo) >= 1920000 and len(stereo) - 1920000 <= 1024 and rate == 48000
    info["master_offsets"] = offsets(stereo, master)
    info["cue_offsets"] = cue_test(stereo)
    print(
        info["streams"],
        info["loudness"],
        "\n",
        info["master_offsets"],
        "\n",
        info["cue_offsets"],
        flush=True,
    )
    assert all(abs(x[0]) <= 2 and x[1] > 0.97 for x in info["master_offsets"].values())
    assert all(abs(x[0]) < 20 and x[1] > 0.075 for x in info["cue_offsets"].values())
    video = cv2.VideoCapture(str(movie))
    w, h = map(round, (video.get(3), video.get(4)))
    assert video.isOpened() and int(video.get(7)) == 1920 and video.get(5) == 48.0
    assert (w, h) in ([(1080, 1920), (720, 1280)] if tall else [(1920, 1080), (1280, 720)])
    # Check the original movie against the fixed inset throughout the entire edit.
    info.update(width=w, height=h, fps=48, duration=40, reference_region=reference_rect(tall))
    fact = w / (1080 if tall else 1920)
    lums = []
    hold = []
    previous = last_picture = None
    minimap = []
    errors = []
    refids = set()
    for i in range(1920):
        ok, f = video.read()
        if not ok:
            raise RuntimeError("truncated " + str(i))
        _, item = frame_info(i, tall)
        box = reference_rect(tall)
        if box:
            n = item["source"]
            refids.add(n)
            x, y, a, b = box
            if fact == 1:
                roi = f[y : y + b, x : x + a]
            else:
                # Scaling an HD master by 2/3 puts the inset on fractional
                # pixels. Map pixel centres back to the master before comparing.
                affine = np.float32([[fact, 0, (x + 0.5) * fact - 0.5], [0, fact, (y + 0.5) * fact - 0.5]])
                roi = cv2.warpAffine(f, affine, (a, b), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
            sample = cv2.resize(roi, (192, 69), interpolation=cv2.INTER_AREA)[2:-3, 2:-3]
            thumb = cv2.resize(scan(n), (192, 69), interpolation=cv2.INTER_AREA)[2:-3, 2:-3]
            err = np.mean(cv2.absdiff(sample, thumb))
            errors.append((float(err), i, n))
        sm = cv2.resize(f, (108, 60), interpolation=cv2.INTER_AREA)
        if previous is not None:
            delta = cv2.absdiff(sm, previous).mean()
            # Confirm with full resolution because downscaling to 108x60
            # erases small eye and lip movements in the cabin.
            if delta < 0.14 and cv2.norm(last_picture, f, cv2.NORM_L1) / f.size < 0.075:
                hold.append(i)
        previous = sm
        last_picture = f
        lums.append(sm.mean())
        if i in [0, 133, 319, 432, 520, 697, 846, 926, 990, 1093, 1229, 1300, 1390, 1510, 1661, 1824]:
            minimap.append(cv2.resize(f, (202, 359) if tall else (340, 191), interpolation=cv2.INTER_AREA))
    assert not video.read()[0]
    video.release()
    info.update(
        frames=len(lums),
        film_frames_checked=len(errors),
        unique_reference_frames=len(refids),
        mean_movie_error=round(float(np.mean([row[0] for row in errors])), 4),
        peak_movie_error=max(errors),
        nearblack=[i for i, y in enumerate(lums) if y < 3.5],
        still_runs=[
            (int(g[0]), int(g[-1]))
            for g in np.split(hold, np.where(np.diff(hold) > 1)[0] + 1)
            if len(g) > 4
        ],
    )
    # 24fps shots are deliberately doubled at 48fps. Only a sustained run
    # of still frames outside the pause before the first orbit is an error.
    assert len(errors) == 1920
    print(
        "holds",
        len(hold),
        info["still_runs"],
        "inset error",
        info["mean_movie_error"],
        max(errors),
        flush=True,
    )
    assert all(
        (start >= 4 * 48 - 2 and end <= 6 * 48 + 2) or end - start < 8 for start, end in info["still_runs"]
    ), info["still_runs"]
    assert not info["nearblack"], info["nearblack"]
    assert info["mean_movie_error"] < 4.85 and max(errors)[0] < 10.5
    print(
        "picture",
        info["frames"],
        info["film_frames_checked"],
        info["mean_movie_error"],
        max(errors),
        info["nearblack"],
        info["still_runs"],
        flush=True,
    )
    gallery = np.vstack([np.hstack(minimap[z : z + 4]) for z in range(0, 16, 4)])
    cv2.imwrite(str(BASE / ("verified-%d.jpg" % w)), gallery, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    (BASE / ("verified-%d.json" % w)).write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return info


if __name__ == "__main__":
    tall = "tall" in sys.argv
    movie = path(tall)
    if "light" in sys.argv:
        movie = movie.parent / "轻量分享" / movie.name
    check(movie, tall)

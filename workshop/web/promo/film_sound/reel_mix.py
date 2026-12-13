"""New original-sound mix. Movie sync is integer source frames until the deliberate PA prelap."""

import json

import numpy as np
from instruments import amp, filt, ndimage, ramp
from master import db, look, measurement, rms, sr
from reel_source import BASE, CACHE, SOUND
from scipy.io import wavfile


def read(path):
    rate, x = wavfile.read(path)
    assert rate == sr and x.ndim == 2 and x.shape[1] == 2
    return x.astype(np.float32) / (32768 if x.dtype == np.int16 else 1)


def wetlevel(x):
    return round(20 * np.log10(max(0.000001, np.mean(x * x) ** 0.5)), 2)


def flanks(t, *pairs):
    return np.interp(t, pairs[::2], pairs[1::2])[:, None]


def main():
    out = BASE / "reel-original.wav"
    src = {a: read(CACHE / f"pcm-{a}.wav") for a, b in SOUND}
    track = np.zeros((40 * sr, 2), "f4")
    cuefile = []

    def cue(
        label, masterSec, anchor, duration, level, fadeIn=0.035, fadeOut=0.09, voice=0, shift=0, mod=None
    ):
        # 'shift' is a subframe slip in seconds only for the unsynchronised opening word.
        a = next(a for a, b in SOUND if a <= anchor < b)
        off = (anchor - a) * 2000 + round(shift * sr)
        nn = round(duration * sr)
        raw = src[a][off : off + nn]
        assert len(raw) == nn
        t = np.arange(nn, dtype="f4") / sr
        x = filt(raw, 27 if voice == 0 else 76 if voice == 1 else 109, 17600, 2)
        if voice:
            x += filt(x, 940, 4740, 2) * (0.21 if voice == 1 else 0.38)
            if voice == 2:
                x += filt(x, 4500, 7300, 2) * 0.165
            # Keep the physical bass of the stage underneath speech, but lower its wide slab of noise.
            med = np.sqrt(ndimage.uniform_filter1d((x**2).mean(1), size=6240).clip(1e-10))
            d = 20 * np.log10(med + 1e-8)
            gain = np.clip((np.percentile(d, 68) - d) * (0.29 if voice == 1 else 0.43), -6.5, 2.5)
            x *= amp(ndimage.uniform_filter1d(gain, 2880))[:, None]
        env = ramp(t, fadeIn, fadeOut)[:, None]
        if mod:
            env *= flanks(t, *mod)
        gain = level - wetlevel(x)
        x *= amp(gain) * env
        i = round(masterSec * sr)
        track[i : i + nn] += x
        print(
            label,
            masterSec,
            round(masterSec + duration, 3),
            anchor,
            "dB",
            wetlevel(x),
            "peak",
            round(db(np.max(np.abs(x))), 2),
            flush=True,
        )
        cuefile.append(
            dict(
                label=label,
                offset=i,
                source_frame=anchor,
                slip_samples=round(shift * sr),
                samples=nn,
                gain_db=round(gain, 2),
            )
        )

    cue("launch", 0, 29043, 1.120, -16.55, 0.032, 0.431, 1, 0.321, (0, 1, 0.645, 1, 0.92, 0.74))
    cue("cables", 0.625, 27983, 1.493, -18.72, 0.179, 0.201)
    cue("levitation", 1.875, 28042, 2.127, -18.7, 0.231, 0.015)
    cue("restart", 9.958333333, 28092, 1.588, -20.2, 0.090, 0.218)
    cue(
        "exhaust",
        11.291666667,
        28164,
        2.78,
        -19.62,
        0.234,
        0.212,
        0,
        0,
        (0, 0.92, 1.16, 1.21, 1.97, 1, 2.4, 0.82, 2.75, 0.6),
    )
    cue(
        "overtime",
        13.916666667,
        28299,
        2.22,
        -17.35,
        0.119,
        0.218,
        1,
        0,
        (0, 0.68, 0.16, 1.41, 1.071, 1.41, 1.386, 0.73, 2.04, 0.75),
    )
    cue("radio1", 15.875, 29803, 2.925, -19.3, 0.144, 0.163, 2)
    cue(
        "radio2",
        18.541666667,
        29984,
        6.78,
        -19.21,
        0.097,
        0.116,
        2,
        0,
        (0, 1, 3.84, 1, 4.93, 0.88, 5.72, 0.78, 6.69, 0.62),
    )
    cue("same-name", 25.208333333, 30144, 1.62, -18.8, 0.107, 0.343, 1)
    cue(
        "dispatch",
        26.275,
        28379,
        3.928,
        -17.93,
        0.206,
        0.104,
        2,
        0,
        (0, 1.035, 2.944, 1.035, 3.796, 1.123, 3.92, 0.65),
    )
    cue(
        "pad",
        30.0,
        29091,
        3.112,
        -19.1,
        0.446,
        0.275,
        0,
        0,
        (0, 0.58, 0.279, 0.74, 0.631, 0.9, 1.377, 1.17, 2.58, 0.92, 2.99, 0.79),
    )
    cue("close", 32.958333333, 28206, 0.929, -19.4, 0.143, 0.227)
    cue("ascent", 33.916666667, 28331, 1.985, -19.29, 0.098, 0.223)
    # The 120 bpm backing was produced locally from nine stems. No film excerpts in this file.
    music = read(BASE / "instrumental.wav")
    t = np.arange(len(music), dtype="f4") / sr
    scoreDB = flanks(
        t,
        0,
        -11,
        0.495,
        -10,
        0.835,
        -3.1,
        1.61,
        -1.5,
        2.02,
        -2.5,
        3.52,
        -1.33,
        3.961,
        -1.48,
        4.011,
        1.1,
        5.87,
        0.73,
        6,
        0.25,
        8,
        0.19,
        9.71,
        0.2,
        10,
        -0.85,
        11.66,
        -1.77,
        13.42,
        -0.61,
        13.846,
        -1.2,
        14.042,
        -8.8,
        15.050,
        -8.5,
        15.285,
        -2.14,
        15.765,
        -1.71,
        16.072,
        -4.6,
        16.177,
        -4.7,
        19.62,
        -4,
        19.942,
        -0.32,
        20.27,
        -1.29,
        20.85,
        -2.37,
        21.97,
        -3.05,
        23.0,
        -2.76,
        24.33,
        -3.08,
        24.92,
        -1.92,
        25.23,
        -5.41,
        25.422,
        -8.4,
        26.12,
        -8.1,
        26.352,
        -2.1,
        26.475,
        -2.52,
        26.709,
        -6.69,
        28.13,
        -7.74,
        29.4,
        -8.54,
        29.94,
        -7.6,
        30.16,
        -4.53,
        30.40,
        -1.2,
        31.01,
        -1.5,
        31.67,
        -0.61,
        32.48,
        -0.26,
        33,
        -0.65,
        33.73,
        -0.02,
        34.0,
        0.41,
        35.77,
        0.42,
        36.0,
        0.52,
        39.96,
        0.95,
    )
    music *= amp(scoreDB)
    # A short, clean key noise marks the reference window. Clicks never replace the original movie action.
    keys = read(BASE / "fx.wav")
    for where, vol in [(7.435, -8.44), (9.943, -8.45), (26.447, -10.62)]:
        x = keys[4 * sr : 4 * sr + 6530].copy()
        x *= ramp(np.arange(len(x)) / sr, 0.005, 0.068)[:, None]
        i = round(where * sr)
        music[i : i + len(x)] += x * amp(vol)
    x = music + track
    # Stereo-linked mastering. Restrain the bass hits before the true-peak headroom stage.
    x = filt(x, 23, 19000, 2)
    avg = np.sqrt(ndimage.uniform_filter1d((x * x).mean(1), size=9580).clip(1e-9))
    x *= amp(ndimage.uniform_filter1d(-0.39 * np.maximum(20 * np.log10(avg) + 11.5, 0), 2600))[:, None]
    x *= ramp(t, 0.009, 0.686)[:, None]
    factor = amp(-14.48 - db(rms(x)))
    for _ in range(4):
        raw = x * factor
        control = look(raw, 5, 0.058)
        reduction = 1.0 / np.maximum(1.0, control / amp(-1.045))
        master = raw * reduction[:, None]
        y = np.tanh(master * 0.62) / 0.62
        stats = measurement(y)
        print(
            "peak reduction max and mean dB",
            round(db(np.min(reduction)), 2),
            round(db(np.mean(reduction)), 3),
        )
        delta = -14.0 - stats["input_i"]
        if abs(delta) < 0.064:
            break
        factor *= amp(delta)
        if _ == 3:
            raise RuntimeError("LUFS")
    print("film", np.round(10 * np.log10(np.mean((track**2).reshape(40, -1), axis=1) + 1.0e-7)), flush=True)
    print("bed ", np.round(10 * np.log10(np.mean((music**2).reshape(40, -1), axis=1) + 1.0e-7)), flush=True)
    print("mix ", np.round(10 * np.log10(np.mean((y**2).reshape(40, -1), axis=1) + 1.0e-7)), flush=True)
    assert not np.any(np.abs(y) >= 1.0)
    dither = np.random.default_rng(556).triangular(-1, 0, 1, y.shape)
    wavfile.write(out, sr, np.rint(y * 32767 + dither).clip(-32767, 32767).astype("<i2"))
    (BASE / "reel-cues.json").write_text(
        json.dumps({"sr": sr, "source": cuefile, "master": stats}, indent=1), encoding="utf8"
    )


if __name__ == "__main__":
    main()

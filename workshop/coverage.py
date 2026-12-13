"""Render one source-frame midpoint per shot and audit the default 3D camera.

shot_id is the zero-based cut.index(). frame and end are the source interval
[frame, end). timecode is the sampled frame as HH:MM:SS:FF at 24 fps.
mean and std include all RGB channels on the 0..255 scale. Flags are review
cues only, since a correctly framed space scene may also be dark.
previous_delta compares 160x90 thumbnails (mean absolute RGB difference).
Consecutive near-identical views may be intentional continuations of a shot.
"""
import argparse
import csv
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def timecode(frame):
    s, f = divmod(frame, 24)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02}:{m:02}:{s:02}:{f:02}"


def measure(pixels):
    mean, std = pixels.mean(), pixels.std()
    center = pixels[90:270, 160:480].mean(axis=2)
    flags = []
    if mean < 27:
        flags.append("dark")
    if std < 13:
        flags.append("flat")
    if center.std() < 8:
        flags.append("flat_center")
    if (center < 12).mean() > 0.8:
        flags.append("dark_center")
    if (center > 244).mean() > 0.8:
        flags.append("bright_center")
    return round(mean, 2), round(std, 2), "|".join(flags)


def audit(sheets=None):
    import cut
    from scene import Stage
    stage = Stage(640, 360)
    stage.display = False
    stage.shutter = 0.0
    rows = []
    previous = None
    if sheets:
        sheets.mkdir(parents=True, exist_ok=True)
    for i, shot in enumerate(cut.shots):
        frame = (shot["frame"] + shot["end"]) // 2
        t = frame / 24.0
        if cut.index(t) != i:
            raise ValueError(f"Shot {i} has inconsistent timing")
        pose = cut.framing(t)
        if not all(np.isfinite(a).all() for a in pose) or pose[-1] <= 0:
            raise ValueError(f"Invalid pose at shot {i}, frame {frame}")
        stage.free = pose
        pixels = stage.render(t, 1)
        if pixels.shape != (360, 640, 3):
            raise ValueError(f"Invalid pixels at shot {i}")
        mean, std, flags = measure(pixels)
        mapped = cut.classify(t)
        thumb = Image.fromarray(pixels).resize((160, 90))
        sample = np.asarray(thumb, dtype=np.int16)
        delta = ""
        if previous is not None:
            delta = round(float(np.abs(sample - previous).mean()), 2)
            if delta < 5:
                flags = (flags + "|similar_view").strip("|")
        previous = sample
        rows.append(dict(shot_id=i, frame=shot["frame"], end=shot["end"],
                         label=shot["label"], type=shot["type"], mapped=mapped,
                         mean=mean, std=std, sample_frame=frame,
                         timecode=timecode(frame), previous_delta=delta, flags=flags))
        if sheets:
            if i % 64 == 0:
                sheet = Image.new("RGB", (8 * 162, 8 * 108), (12, 14, 18))
                draw = ImageDraw.Draw(sheet)
            x, y = (i % 8) * 162, (i // 8 % 8) * 108
            sheet.paste(thumb, (x, y))
            draw.text((x + 2, y + 90), f"{i:03} {mapped} {mean:.0f}/{std:.0f}",
                      fill="orange" if flags else "white")
            if i % 64 == 63 or i == len(cut.shots) - 1:
                sheet.save(sheets / f"coverage{i // 64}.jpg", quality=94)
        if (i + 1) % 64 == 0:
            print(f"Rendered {i + 1}/{len(cut.shots)}", flush=True)
    with Path(__file__).with_suffix(".csv").open("w", encoding="utf-8-sig",
                                                 newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Validated {len(rows)} poses and renders.")
    print("Review cues:", Counter(row["flags"] for row in rows if row["flags"]))
    print("Review shots:", [row["shot_id"] for row in rows if row["flags"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheets", type=Path, help="optional contact sheet directory")
    audit(parser.parse_args().sheets)

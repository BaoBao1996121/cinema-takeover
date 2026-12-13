"""Record the final 4s on the same WebGL stage as the rest of the interactive film."""

import json
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("RUHUA_PICKUP", BASE / "pickup"))
CUE = "s=filmAt(28380);section='tail'"


def new_rail():
    return (BASE / "reel_end.js").read_text("utf-8").strip()


def capture(test):
    import record

    cap = ROOT / "runtime"
    cap.mkdir(parents=True, exist_ok=True)
    src = (BASE / "shots.js").read_text("utf-8")
    assert src.count(CUE) == 1 and src.count("t<34?1.16:2.15;") == 1
    src = src.replace(CUE, "\n" + new_rail() + "\n").replace("t<34?1.16:2.15;", "t<34?1.16:t<36?2.15:1.19;")
    (cap / "shots.js").write_text(src, encoding="utf-8")
    record.base = cap
    for vert in (False, True):
        tag = ("probe-" if test else "") + ("up" if vert else "wide")
        dest = ROOT / tag
        os.environ["TAKE"] = tag
        os.environ["UPRIGHT"] = "1" if vert else "0"
        width = (456 if vert else 800) if test else (1440 if vert else 2880)
        times = range(1728, 1920, 24 if test else 1)
        record.execute(dest, [dict(t=i / 48, width=width, name=f"t{i:05d}") for i in times])
        rows = json.loads((dest / "frames.json").read_bytes())
        assert all(
            rows[f"t{i:05d}"]["source"] == 28380
            and not rows[f"t{i:05d}"]["blocked"]
            and rows[f"t{i:05d}"]["free"]
            for i in times
        )
    if test:
        import cv2
        import numpy as np

        for tag, w, h in [("wide", 400, 225), ("up", 210, 373)]:
            pics = [
                cv2.resize(
                    cv2.imread(str(ROOT / ("probe-" + tag) / f"t{i:05d}.jpg")),
                    (w, h),
                    interpolation=cv2.INTER_AREA,
                )
                for i in times
            ]
            mosaic = np.vstack((np.hstack(pics[:4]), np.hstack(pics[4:])))
            cv2.imwrite(str(BASE / f"proof-{tag}.jpg"), mosaic, [int(cv2.IMWRITE_JPEG_QUALITY), 94])


if __name__ == "__main__":
    capture("test" in sys.argv)

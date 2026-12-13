"""Picture edit for astra6.3, shot separately for the web player's two aspect ratios."""

import json
import os
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from motion import smooth
from reel_design import (
    WHITE,
    button,
    caption,
    closing_credit,
    copyline,
    liveclock,
    over,
    reference,
    scan,
    strip,
    win,
)
from reel_pickup import ROOT
from reel_source import BASE, EDIT

import cut
import portrait

EXPORT = Path(os.environ.get("RUHUA_REEL_EXPORT", BASE / "film-sound"))
NAME = "astra6.3-太空电梯-原声对比"
SAMPLES = [
    0.46,
    1.583,
    2.218,
    2.833,
    3.337,
    3.85,
    4.23,
    5.37,
    5.89,
    6.254,
    6.8,
    7.774,
    8.4,
    9.625,
    10.18,
    11.518,
    12.6,
    13.62,
    14.345,
    15.69,
    16.16,
    17.268,
    18.33,
    19.289,
    19.85,
    20.16,
    20.35,
    20.6,
    21.347,
    21.947,
    22.68,
    23.44,
    24.67,
    25.69,
    26.38,
    26.49,
    26.55,
    27.425,
    28.588,
    29.467,
    30.24,
    31.58,
    32.76,
    33.125,
    34.214,
    35.6,
    36.42,
    39.95,
]


def path(tall):
    return EXPORT / (NAME + ("-竖屏" if tall else "-横屏") + ".mp4")


@lru_cache(2)
def ending_log(tall):
    return json.loads((ROOT / ("up" if tall else "wide") / "frames.json").read_bytes())


def frame_info(i, tall):
    if i < 1728:
        key = cut.original(i)
        item = cut.show[key]
        if tall:
            assert portrait.log[key]["source"] == item["source"]
    else:
        key = f"t{i:05d}"
        item = ending_log(tall)[key]
        assert item["source"] == 28380 and item["free"]
    assert not item["blocked"] and item["frame"] == EDIT.locate(item["source"])
    return key, item


def stage_image(i, key, tall):
    if i < 1728:
        return cut.grade(portrait.tallshot(key) if tall else cut.primary(key), 768 <= i < 1344)
    frame = cv2.imread(str(ROOT / ("up" if tall else "wide") / (key + ".jpg")))
    if frame is None:
        raise FileNotFoundError(key)
    out = (1080, 1920) if tall else (1920, 1080)
    return cut.grade(cv2.resize(frame, out, interpolation=cv2.INTER_AREA), False)


def make(i, tall=False):
    t = i / 48.0
    key, info = frame_info(i, tall)
    n, idx = info["source"], info["frame"]
    f = stage_image(i, key, tall)
    gate = info["gate"]
    # These portrait takes use their own vertical lens. Keep the passenger faces above the reference.
    if tall:
        cut.black(f, 0 if t >= 33 else round(111 * (1 - gate)))
    else:
        cut.black(f, round(194 * (1 - gate)))
    manual = info["free"] or 5.762 <= t < 10
    mode = "三维实机" if t < 4 else ("自由漫游" if manual else "电影机位")
    liveclock(f, idx, 65 if tall else 62, 178 if tall else 82, 1.0, mode, 4 <= t < 10 or t >= 36)

    # The reference is never overpainted. Explanatory copy is kept on the opposite side.
    def keycap(k, s, begin, at, end):
        button(f, t, k, s, begin, at, end, 527 if tall else 67, 332 if tall else 966, tall, tall)

    def headline(txt, begin, end):
        if not begin < t < end:
            return
        if tall:
            copyline(f, t, txt, 53, 542, 340, begin, end, 0.48)
        else:
            a = win(t, begin, end, 0.22, 0.2)
            cut.shadow(f, 0.47 * a)
            over(f, caption(txt, 48, WHITE, 560, 1.53), 39, 957 + 9 * (1 - a), a, 0)

    def spoken(txt, begin, end):
        if not begin < t < end:
            return
        if tall:
            copyline(f, t, txt, 44, 542, 1105, begin, end, 0.45, WHITE, 525)
        else:
            # Dialogue needs separate room from both controls and the comparison.
            copyline(f, t, txt, 38, 885, 953, begin, end, 0.44, WHITE, 535)

    headline("只是复刻了一个电影镜头？", 0.17, 3.955)
    keycap("Space", "暂停", 3.954, 4.0, 5.238)
    keycap("Tab", "接管镜头", 5.235, 5.762, 7.57)
    keycap("Space", "继续播放", 9.246, 9.958, 11.39)
    keycap("W", "飞近电梯", 12.005, 12.179, 13.623)
    spoken("给不给加班费啊？", 14.022, 15.49)
    if 16 <= t < 19:
        if tall:
            headline("走进这一幕，剧情会停吗？", 16.0, 18.996)
        else:
            copyline(f, t, "走进这一幕，剧情会停吗？", 49, 981, 98, 16.0, 18.996)
        spoken("总控，总控，听到请回答。", 16.09, 18.738)
    keycap("Tab", "走进机舱", 19.075, 19.929, 20.94)
    headline("你在漫游，故事还在继续。", 21.11, 24.835)
    spoken("同名同姓？", 25.249, 26.299)
    keycap("Tab", "回到电影机位", 26.235, 26.48, 27.994)
    spoken("二号电梯轿厢", 26.46, 28.046)
    spoken("紧急发射程序启动", 28.093, 30.33)
    keycap("Shift+W", "加速漫游", 28.02, 28.23, 29.973)
    if t >= 36:
        a = smooth(36.11, 36.55, t)
        if tall:
            strip(f, 352, 345, a * 0.66)
            over(f, closing_credit(tall), 68, 355 + (1 - a) * 8, a, 0)
        else:
            strip(f, 1068, 435, 0.84 * a)
            over(f, closing_credit(tall), 66, 952 + (1 - a) * 8, a, 0)
    reference(f, scan(n), idx, tall)
    return f


def layout(tall, ts=SAMPLES, tag="layout", width=None, cols=None):
    w = width or (264 if tall else 480)
    h = round(w * (16 / 9 if tall else 9 / 16))
    cols = cols or (4 if tall else 3)
    rows = 3 if tall else 4
    for base in range(0, len(ts), cols * rows):
        slate = np.zeros(((h + 27) * rows, w * cols, 3), "u1") + 12
        for number, t in enumerate(ts[base : base + rows * cols]):
            i = round(t * 48)
            frame = make(i, tall)
            x = number % cols * w
            y = number // cols * (h + 27)
            slate[y : y + h, x : x + w] = cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA)
            cv2.putText(
                slate,
                f"{i / 48:.2f}",
                (x + 20, y + h + 20),
                cv2.FONT_HERSHEY_DUPLEX,
                0.46,
                (179, 208, 170),
                1,
                cv2.LINE_AA,
            )
        name = BASE / f"{tag}-{int(tall)}-{base}.jpg"
        cv2.imwrite(str(name), slate, [int(cv2.IMWRITE_JPEG_QUALITY), 94])
        print(name.name, flush=True)


def render(tall):
    EXPORT.mkdir(parents=True, exist_ok=True)
    cut.encode(
        path(tall),
        1080 if tall else 1920,
        1920 if tall else 1080,
        lambda i: make(i, tall),
        artist="astra6.3",
        title="太空电梯 · astra6.3 体验作品" + (" 竖屏" if tall else " 横屏"),
        crf=15.75,
        preset="medium",
        sound=BASE / "reel-original.wav",
        cuts="0,2,4,6,7.5,10,12,14,16,19,20,21,24,26.5,28,30,33,34,36",
    )


if __name__ == "__main__":
    tall = "tall" in sys.argv[1:]
    if "encode" in sys.argv:
        render(tall)
    else:
        layout(tall)

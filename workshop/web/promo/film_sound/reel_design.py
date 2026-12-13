"""Graphics for the film-sound edit. All time labels refer to the 24 Hz playable timeline."""

import math
from functools import lru_cache

import cv2
import numpy as np
from motion import (
    ACCENT,
    WHITE,
    badge,
    box,
    clockdigit,
    ink,
    keybox,
    line,
    measure,
    over,
    rise,
    surface,
    text,
    win,
    words,
)
from PIL import ImageDraw
from reel_source import CACHE

MINT = ACCENT
FROST = (244, 250, 249, 255)
PALE = (178, 199, 202, 255)
DEEP = (4, 14, 18, 239)


@lru_cache(8)
def scan(n):
    image = cv2.imread(str(CACHE / f"film-{n:05}.jpg"))
    if image is None or image.shape != (692, 1920, 3):
        raise ValueError(n)
    return image


def rat(p, k):
    if k == 1:
        return p
    return cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)


@lru_cache(20)
def caption(s, z, col=WHITE, wt=595, space=1.37):
    p = words(s, z, wt, space, "sans", col)
    sm = cv2.GaussianBlur(p[:, :, 3], (0, 0), z * 0.085)
    canvas = np.zeros_like(p)
    canvas[5:, :, 3] = np.minimum(sm[:-5].astype(float) * 1.66, 235.0)
    # Composite the glyph colour over the softened, offset shadow in premultiplied alpha.
    b = p[:, :, 3:].astype("f") / 255
    a = b + (1 - b) * canvas[:, :, 3:] / 255.0
    canvas[:, :, :3] = (p[:, :, :3] * b / np.maximum(a, 0.00001)).clip(0, 255)
    canvas[:, :, 3] = np.rint(a[:, :, 0] * 255).clip(0, 255)
    return canvas


def copyto(f, image, x, y, w, h, opacity=1.0):
    x, y, w, h = map(round, (x, y, w, h))
    if opacity < 0.001 or w < 1 or h < 1:
        return
    if image.shape[:2] != (h, w):
        image = cv2.resize(
            image, (w, h), interpolation=cv2.INTER_AREA if w <= image.shape[1] else cv2.INTER_CUBIC
        )
    if not (0 <= x and 0 <= y and x + w <= f.shape[1] and y + h <= f.shape[0]):
        raise ValueError((x, y, w, h, f.shape))
    dest = f[y : y + h, x : x + w]
    if opacity > 0.999:
        dest[:] = image
    else:
        cv2.addWeighted(dest, 1 - opacity, image, opacity, 0, dst=dest)


@lru_cache(4)
def monitor_bar(w, h):
    p = surface(w, h)
    dr = ImageDraw.Draw(p)
    k = h / 56
    box(dr, 0, 0, w, h + 16, (5, 14, 18, 249), 11, (154, 197, 187, 147), 1.2)
    box(dr, 19 * k, h / 2 - 4.9 * k, 9.8 * k, 9.8 * k, MINT, 5 * k)
    text(dr, (44 * k, h / 2 - 0.2), "电影原片", round(25 * k), 590, FROST, "sans", 1.65 * k, "ml")
    # Keep the time stamp above the movie. The encoded film has no clickable controls.
    return ink(p)


@lru_cache(40)
def tick(ch, k):
    return rat(clockdigit(ch, MINT), k)


def liveclock(f, n, x, y, a, title, paused):
    if a < 0.001:
        return
    over(f, badge(title, paused), x, y, a, 0)
    film_clock(f, x + 217, y, n, a, 1.02)


def film_clock(f, x, y, n, a, scale=1.0):
    # Match the app's truncation to centiseconds. Both feeds use exactly n.
    cs = n * 100 // 24
    stamp = f"{cs // 6000:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"
    for j, ch in enumerate(stamp):
        over(f, tick(ch, scale), x + j * 16.4 * scale, y, a)


@lru_cache(6)
def monitor_edge(w, h, top):
    width = w + 76
    height = h + top + 78
    mask = np.zeros((height, width), np.uint8)
    cv2.rectangle(mask, (39, 48), (w + 38, h + top + 48), 205, -1)
    dark = cv2.GaussianBlur(mask, (0, 0), 15)
    return cv2.cvtColor((255 - 0.75 * dark).astype("u1"), cv2.COLOR_GRAY2BGR)


def reference_rect(tall):
    # Constant on every frame, including the opening and the final 4 s camera move.
    x, y, w = (78, 1296, 840) if tall else (1244, 791, 614)
    return x, y, w, round(w * 692 / 1920)


def reference(f, src, n, tall):
    x, y, w, h = reference_rect(tall)
    head = 68 if tall else 56
    k = head / 56
    shade = monitor_edge(w, h, head)
    area = f[y - head - 38 : y - head - 38 + shade.shape[0], x - 38 : x - 38 + shade.shape[1]]
    cv2.multiply(area, shade, dst=area, scale=1 / 255)
    over(f, monitor_bar(w, head), x, y - head * 0.5, 1, 0)
    film_clock(f, x + w - 150 * k, y - head * 0.5, n, 1, round(k * 1.03, 4))
    # Composite last, after all titles, shadows, colour and keycaps.
    cv2.rectangle(f, (x - 1, y - 1), (x + w, y + h), (137, 157, 150), 1, cv2.LINE_AA)
    copyto(f, src, x, y, w, h)


def button(f, t, key, s, a, at, b, x, y, big=False, center=False):
    if not a < t < b:
        return
    u = win(t, a, b, 0.14, 0.2)
    p = rat(keybox(key, s, t >= at, not big), 1.23 if big else 1.0)
    push = math.exp(-15 * max(0, t - at)) if t >= at else 0
    over(f, p, x, y + round(5 * push + 9 * (1 - rise((t - a) / 0.22))), u, 0.5 if center else 0)


def strip(f, y, h, weight):
    if weight < 0.002:
        return
    a = max(int(y - h), 0)
    b = min(int(y + h), f.shape[0])
    r = np.arange(a, b, dtype="f")
    m = (255.0 - 255.0 * weight * np.cos((r - y) / h * 1.57079633) ** 2).clip(0, 255).astype("u1")
    layer = np.repeat(m[:, None, None], f.shape[1], axis=1)
    f[a:b] = cv2.multiply(f[a:b], cv2.merge([layer[:, :, 0]] * 3), scale=1.0 / 255.0)


def copyline(f, t, s, z, x, y, a, b, strength=0.0, colour=WHITE, wt=559):
    if not a < t < b:
        return
    u = win(t, a, b, 0.235, 0.193)
    strip(f, y, z * 3.8, u * strength)
    over(f, caption(s, z, colour, wt, 1.64), x, y + (1 - rise((t - a) / 0.33)) * 11, u)


@lru_cache(2)
def closing_credit(tall):
    # A small lower third with the source credit, no logo or full-page end title.
    k = 1.17 if tall else 1.0
    p = surface(762, round(119 * k))
    dr = ImageDraw.Draw(p)
    y = 29 * k
    text(dr, (2, y), "astra6.3", round(40 * k), 620, FROST, "sans", 0.5 * k, "ml")
    x = measure("astra6.3", round(40 * k), 620, "sans", 0.5 * k) + 28 * k
    line(dr, [(x, y - 14 * k), (x, y + 14 * k)], (220, 238, 234, 147), 1.6)
    text(dr, (x + 23 * k, y + 2 * k), "体验作品", round(29 * k), 519, MINT, "sans", 2.33 * k, "ml")
    text(
        dr,
        (-8 * k, y + 55 * k),
        "《流浪地球2》片段及原声  ·  非官方演示",
        round(23 * k),
        454,
        (218, 231, 232, 255),
        "sans",
        1.05,
        "ml",
    )
    return ink(p)

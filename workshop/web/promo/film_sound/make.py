"""Rebuild, listen-check or package the 40 s film-sound trailer and its 40 s playable companion."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMO = HERE.parent
PROJECT = PROMO.parent.parent
LIVE = "astra6.3-太空电梯-互动体验.html"
MOVIE = "astra6.3-太空电梯-原声对比-"
STEPS = [
    "source",
    "mix",
    "pickup",
    "preview",
    "encode",
    "check",
    "share",
    "interactive",
    "offline",
    "bundle",
]
NOTE = """太空电梯 · astra6.3 体验作品

解压到本机后，选横屏或竖屏 MP4 看 40 秒原声宣传片。两份视频都是每秒 48 帧，包含同一条立体声音轨。

想自己接手镜头，请用桌面版 Chrome 或 Edge 打开同目录的 HTML。全部素材已内置，开启浏览器硬件加速可改善运行效果。

点「播放原声预告」进入 40 秒实时三维版。全程保留同一帧的电影原片对照。最后 4 秒可以从电梯下方绕到舱顶。
第 8 秒试试按 Tab，在 07 号舱上方接管。按住右键拖动环绕，空格继续剧情。
第 22 秒再试一次，走进舱内听完他们的对话。用 T 可从开头重播预告。

Tab 切换自由漫游和电影机位。WASD 移动，Shift 加速，E 上升，Q 下降。
原片小窗默认常开。V 可随时隐藏或恢复。拖动标题栏移动，滚轮等比缩放。M 开关声音。

《流浪地球2》片段与原声来自所提供的素材。非官方技术演示，三维场景和人物含推断细节。请在有权使用的范围内观看与分享。
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def bundle(work, dest):
    data = {}
    live = dest / LIVE
    home = live.read_bytes()
    assert json.loads((work / "reel-test.json").read_bytes())["sha256"] == digest(home)
    for kind, width in [("横屏", 1280), ("竖屏", 720)]:
        source = dest / "轻量分享" / (MOVIE + kind + ".mp4")
        buf = source.read_bytes()
        assert json.loads((work / f"verified-{width}.json").read_bytes())["sha256"] == digest(buf)
        data[source.name] = buf
    data[LIVE] = home
    data["打开前请读.txt"] = NOTE.replace("\n", "\r\n").encode("utf-8-sig")
    pack = dest / "astra6.3-太空电梯-体验包.zip"
    tmp = pack.with_suffix(".partial.zip")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for name, content in data.items():
            z.writestr(
                name,
                content,
                compress_type=zipfile.ZIP_STORED if name.endswith(".mp4") else zipfile.ZIP_DEFLATED,
            )
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None and set(z.namelist()) == set(data)
        for name, expected in data.items():
            assert z.read(name) == expected
    tmp.replace(pack)
    print(pack, pack.stat().st_size, "bytes", digest(pack.read_bytes()), flush=True)


def main(a):
    work = a.work.resolve()
    dest = a.export.resolve()
    if work == PROMO or work == HERE or HERE in work.parents or work == PROJECT:
        raise ValueError("Choose a separate directory containing the captures and stems")
    work.mkdir(parents=True, exist_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    env = dict(
        os.environ,
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONUTF8="1",
        PYTHONIOENCODING="utf8",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        PYTHONPATH=os.pathsep.join(map(str, [PROJECT / "web", PROJECT, PROJECT / "pipeline"])),
        RUHUA_REEL_EXPORT=str(dest),
        RUHUA_REEL_CACHE=str((a.cache or work / "reel-cache").resolve()),
        TAKE_ROOT=str((a.takes or work / "trailer").resolve()),
    )
    env.setdefault("RUHUA_SITE", str(work / "distribution" / "ruhua"))
    steps = STEPS if "all" in a.steps else a.steps
    if steps == ["bundle"]:
        bundle(work, dest)
        return
    if "source" in steps and not a.film:
        raise ValueError("Specify --film for the original movie")
    if "interactive" in steps and not a.player:
        raise ValueError("Specify --player for the single-file HTML 1.5")
    sp.run(
        [sys.executable, "-B", str(PROMO / "production.py"), "--work", str(work), "prepare"],
        env=env,
        check=True,
    )
    for file in HERE.glob("reel_*"):
        if file.suffix in (".py", ".js", ".css", ".html"):
            shutil.copyfile(file, work / file.name)

    def run(module, *args):
        print(">>", module, *args, flush=True)
        sp.run(
            [sys.executable, "-B", str(work / ("reel_" + module + ".py")), *map(str, args)],
            cwd=work,
            check=True,
            env=env,
        )

    for step in steps:
        if step == "source":
            run("source", a.film.resolve())
        elif step == "pickup":
            run("pickup")
        elif step == "mix":
            run("mix")
        elif step in ("preview", "encode", "check"):
            module = "check" if step == "check" else "cut"
            extra = ["encode"] if step == "encode" else []
            run(module, *extra)
            run(module, "tall", *extra)
        elif step == "interactive":
            run("interactive", a.player.resolve())
        elif step == "offline":
            run("offline", dest / LIVE, a.browser)
        elif step == "share":
            run("share")
        elif step == "bundle":
            bundle(work, dest)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", required=True, type=Path, help="production.py capture / music folder")
    ap.add_argument("--takes", type=Path, help="Optional separate portrait capture root")
    ap.add_argument("--cache", type=Path, help="Conform folder dedicated to one source film")
    ap.add_argument("--export", required=True, type=Path)
    ap.add_argument("--film", type=Path)
    ap.add_argument("--player", type=Path)
    ap.add_argument("--browser", choices=["msedge", "chrome"], default="msedge")
    ap.add_argument("steps", choices=STEPS + ["all"], nargs="+")
    main(ap.parse_args())

"""Build the static site and the standalone player with Python 3.10+."""

import argparse
import base64
import gzip
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SRC, SITE = ROOT / "src", ROOT / "docs"
ORDER = "decode gpu navigation flight quay smoke stream reel monitor player showcase cast room route start"
URL = "https://baobao1996121.github.io/cinema-takeover/"


def read(path):
    return path.read_text("utf-8-sig")


def parse(path):
    return json.loads(read(path))


def wire(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


def b64(data):
    return base64.b64encode(data).decode("ascii")


def fill(page, key, value):
    if page.count(key) != 1:
        raise ValueError(f"Expected one {key}")
    return page.replace(key, value, 1)


def output(path, data, check):
    if check:
        if not path.exists() or path.read_bytes() != data:
            raise ValueError(f"Stale file: {path.name}. Run tools/build.py")
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def assets(config):
    inventory = config["files"] | config["originals"]
    for key, spec in inventory.items():
        name = spec["file"]
        if not re.fullmatch(r"[a-zA-Z0-9]+", key) or not re.fullmatch(
            r"[a-zA-Z0-9]+-[0-9a-f]{18}\.bin", name
        ):
            raise ValueError(f"Bad asset name: {key}")
        buf = (SITE / "assets" / name).read_bytes()
        if len(buf) != spec["size"] or sha(buf) != spec["hash"]:
            raise ValueError(f"Checksum failed: {key}")
        yield key, buf


def shaders():
    folder = SRC / "shaders"
    result = {}
    for scene, programs in parse(folder / "programs.json").items():
        result[scene] = {}
        for name in programs:
            result[scene][name] = [read(folder / scene / f"{name}.{ext}") for ext in ("vert", "frag")]
    # Force the portable OS byte so builds match across Python versions and operating systems.
    data = bytearray(gzip.compress(wire(result).encode(), compresslevel=9, mtime=0))
    data[9] = 255
    return b64(data)


def build(url, portable=False, check=False):
    base = urlsplit(url)
    if base.scheme != "https" or not base.netloc or base.query or base.fragment:
        raise ValueError("Expected the public HTTPS root")
    cfg = parse(SRC / "edition.json")
    css = read(SRC / "screen.css")
    for key in ("loading", "wide", "tall"):
        css = fill(css, "/*" + key.upper() + "*/", b64((SRC / "art" / f"{key}.webp").read_bytes()))
    script = "\n".join(read(SRC / f"{key}.js") for key in ORDER.split())
    script = fill(script, "/*DATA*/null", wire(cfg))
    script = fill(script, "/*GPU*/null", wire(shaders()))
    page = fill(read(SRC / "index.html"), "/*STYLE*/", css)
    page = fill(page, "/*PLAYER*/", script)
    landing = html.escape(url.rstrip("/") + "/", quote=True)
    share = f"""<meta property="og:type" content="website">
<meta property="og:title" content="太空电梯 · astra6.3 体验作品">
<meta property="og:description" content="第 8 秒按 Tab，绕到 07 号舱上方。你接手镜头，剧情继续。">
<meta property="og:url" content="{landing}">
<meta property="og:image" content="{landing}preview.jpg">
<meta property="og:image:width" content="1920">
<meta property="og:image:height" content="1080">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image:alt" content="实时俯视 07 号舱，右下方原片仍从舱下仰视。">"""
    notices = []
    for name in ("NOTICE.txt", "LICENSE-MediaPipe.txt"):
        notice = read(SITE / name)
        if "</script" in notice.lower():
            raise ValueError("Invalid notice")
        notices.append('<script type="text/plain">' + notice + "</script>")
    local = []
    total = 0
    for key, data in assets(cfg):
        total += len(data)
        if portable:
            local.append(f'<script type="application/octet-stream" id="asset-{key}">{b64(data)}</script>')
    web = fill(fill(page, "<!--SOCIAL-->", share), "<!--EMBED-->", "\n".join(notices)).encode()
    sw = read(SRC / "sw.js").replace("/*VERSION*/", sha(web)).encode()
    output(SITE / "index.html", web, check)
    output(SITE / "sw.js", sw, check)
    print(f"Verified {total:,} bytes. HTML {len(web):,} bytes. SHA-256 {sha(web)}")
    if portable:
        standalone = fill(fill(page, "<!--SOCIAL-->", ""), "<!--EMBED-->", "\n".join(local + notices))
        output(ROOT / "build" / "space-elevator.html", standalone.encode(), check)
        print("Offline player: build/space-elevator.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=URL, help="GitHub Pages URL for social previews")
    parser.add_argument("--standalone", action="store_true", help="Also assemble the offline HTML")
    parser.add_argument("--check", action="store_true", help="Check without modifying files")
    args = parser.parse_args()
    build(args.url, args.standalone, args.check)

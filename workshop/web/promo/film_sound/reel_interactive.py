"""Create the extra one-file interactive version without modifying the 1.5 release or the normal film sound."""

import base64
import gzip
import hashlib
import json
import re
import struct
import subprocess as sp
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg as ff
import numpy as np
from meshpack import Bundle, wire
from reel_check import offsets, samples
from reel_cut import BASE, EXPORT, cut, portrait
from reel_pickup import CUE, new_rail
from reel_source import EDIT

CURVE = [
    [0, 2.2],
    [96, 2.45],
    [114, 3.48],
    [132, 3.15],
    [138, 2.4],
    [199, 2.65],
    [222, 4.35],
    [244, 4.41],
    [253, 1.45],
    [304, 2.42],
    [309, 4.01],
    [379, 4.58],
    [382, 1.72],
    [498, 1.95],
    [502, 1.86],
    [504, 8.46],
    [627, 8.41],
    [631, 10.42],
    [653, 10.86],
    [774, 10.93],
    [778, 9.59],
    [805, 9.7],
    [845, 9.7],
]


def check_gains(blob, folder):
    raw = gzip.decompress(blob)
    assert raw[:4] == b"RH03"
    length = struct.unpack_from("<I", raw, 4)[0]
    clip = json.loads(raw[8 : 8 + length])["sound"]
    base = 8 + length + (-length % 4) + clip["offset"]
    p = folder / "film-handoff.mp3"
    p.write_bytes(raw[base : base + clip["bytes"]])
    film = samples(p)
    assert len(film) == 1692000
    frames, db = np.array(CURVE).T
    volume = np.interp(np.arange(len(film)) / 2000, frames, 10 ** (db / 20))
    peak = float(np.max(abs(film) * volume[:, None]))
    print("handoff peak", peak)
    assert peak < 0.89


def b64(b):
    return base64.b64encode(b).decode("ascii")


def launch_still(frame):
    ok, data = cv2.imencode(".webp", frame, [cv2.IMWRITE_WEBP_QUALITY, 89])
    assert ok
    return b64(data)


def assets(folder):
    # Full mix, including the final live orbit.
    sound = folder / "reel-audio.mp3"
    sp.run(
        [
            ff.get_ffmpeg_exe(),
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-i",
            str(BASE / "reel-original.wav"),
            "-vn",
            "-t",
            "40",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "256k",
            "-write_xing",
            "1",
            "-map_metadata",
            "-1",
            str(sound),
        ],
        check=True,
    )
    m = samples(sound)
    assert m.shape == (1920000, 2)
    test = offsets(m, samples(BASE / "reel-original.wav"))
    assert all(abs(a) <= 2 and b > 0.972 for a, b in test.values())
    print("mp3", len(test), min(b for a, b in test.values()), flush=True)
    package = Bundle("score")
    package.add("sound", sound.read_bytes(), kind="sound")
    spec = package.emit(folder)
    return dict(spec, label="原声预告"), (folder / spec["file"]).read_bytes()


def build(original):
    folder = BASE / "reel-preview"
    folder.mkdir(exist_ok=True)
    spec, payload = assets(folder)
    src = original.read_bytes().decode("utf-8")
    d = src.index("const edition=") + len("const edition=")
    data, end = json.JSONDecoder().raw_decode(src[d:])
    assert data["version"] == "RH WEB 1.5" and len(data["originals"]) == 12
    data["version"] = "astra6.3 · 体验作品"
    # Use the recorded edit for lookahead. Sparse time probes can miss
    # a group shorter than eight frames immediately before a hard cut.
    data["compareFrames"] = [cut.show[cut.original(i)]["frame"] for i in range(0, 1728, 2)] + [
        EDIT.locate(28380)
    ] * 96
    assert len(data["compareFrames"]) == 960
    data["files"]["score"] = spec
    src = src[:d] + wire(data).decode("utf8") + src[d + end :]
    a = src.index('id="asset-score">') + len('id="asset-score">')
    b = src.index("</script>", a)
    page = src[:a] + b64(payload) + src[b:]

    def replace(old, new):
        nonlocal page
        if page.count(old) != 1:
            raise ValueError((old[:44], page.count(old)))
        page = page.replace(old, new, 1)

    def grab(name):
        return (BASE / ("reel_lobby." + name)).read_text("utf-8")

    style = grab("css").replace("/*WIDE*/", launch_still(cut.grade(cut.primary(cut.original(407)), False)))
    style = style.replace("/*TALL*/", launch_still(cut.grade(portrait.tallshot(cut.original(326)), False)))
    replace("<title>入画 · 太空电梯</title>", "<title>太空电梯 · astra6.3 体验作品</title>")
    replace("</style>", "\n" + style + "\n\n</style>")
    replace('<main id="app">', grab("html") + '\n<main id="app" inert>')
    replace(
        "function showError(error) {",
        """function showError(error) {
  $('premiere').hidden=true;$('app').inert=false;""",
    )
    replace("    await app.open();", "    app.playing=false;await app.open();openReel(app);")
    replace(
        "gain.gain.setValueAtTime(0,start);gain.gain.linearRampToValueAtTime(1,start+.009);",
        "reelGain(gain.gain,start,app.time,app.rate,follow);",
    )
    replace(
        "gain.gain.cancelScheduledValues(when);\n        gain.gain.setValueAtTime(gain.gain.value,when);",
        "const previous=gain.gain.value;gain.gain.cancelScheduledValues(when);\n        gain.gain.setValueAtTime(previous,when);",
    )
    replace(
        "const compare=this.userCompare??(t>=20.36&&t<26.5);",
        "const compare=this.userCompare??true;",
    )
    replace(
        "async function main() {",
        grab("js").replace("/*REEL_GAIN*/", json.dumps(CURVE)) + "\nasync function main() {",
    )
    replace(
        "m.compare=this.userCompare??(take&&m.compare?true:b.compare);", "m.compare=this.userCompare??true;"
    )
    replace("this.decode(g);", "g.decoded=this.decode(g);")
    replace(
        "await this.prepared;",
        """const reel=m.inset.reel;
    await Promise.all([this.prepared,primeEntry(reel,reel.frames.find(f=>f?.n===27968))]);""",
    )
    replace(CUE, "\n" + new_rail() + "\n")
    replace("endFlight:'冲向云层'", "endFlight:'冲向云层',tail:'环绕舱顶'")
    replace("textContent='00:36';", "textContent='00:40';")
    replace("setAttribute('aria-valuemax',864);", "setAttribute('aria-valuemax',960);")
    replace("this.time=clamp(t,0,35.9999);", "this.time=clamp(t,0,39.9999);")
    replace("const pct=(this.time/36*100)", "const pct=(this.time/40*100)")
    replace("if(t>=36){", "if(t>=40){")
    replace("this.at(35.99,true);m.playing=false;", "this.at(39.99,true);m.playing=false;")
    replace(
        "const hold=this.time>=4&&this.time<10;", "const hold=(this.time>=4&&this.time<10)||this.time>=36;"
    )
    replace("tour?863:this.length-1", "tour?959:this.length-1")
    replace(
        """const t=m.showcase.time+step/24;
      if(t>=36)return s;
      const {s:v}=m.showcase.route(t,true);
      return this.frames[v.cue.at+v.j];""",
        """const index=(m.showcase.lastFrame>>1)+step;
      return this.frames[m.edit.compareFrames[index]]||s;""",
    )
    replace("if(this.app.showcase.active)step=step===1?7:step+8;", "if(this.app.showcase.active)step++;")
    page = re.sub(r'<link rel="icon"[^>]+>', '<link rel="icon" href="data:,">', page, count=1)
    page = re.sub(r'(<div class="brand">)<svg[^>]*>.*?</svg>', r"\1", page, count=1)
    page = (
        page.replace("入画", "astra6.3")
        .replace("ruhua.monitor.rect.1", "astra63.monitor.rect.1")
        .replace("ruhua-data-v3-", "astra63-data-v3-")
    )
    assert "入画" not in page and 'class="brand"><svg' not in page
    page = page.replace("体验预告片", "原声预告")
    for key, entry in (data["files"] | data["originals"]).items():
        mark = 'id="asset-' + key + '">'
        p = page.index(mark) + len(mark)
        blob = base64.b64decode(page[p : page.index("</script>", p)])
        if key == "audio":
            check_gains(blob, folder)
        assert len(blob) == entry["size"] and hashlib.sha256(blob).hexdigest() == entry["hash"], key
    assert not any(x in page for x in ("file:///", "RUHUA_CACHE", "/*WIDE*/", "/*TALL*/"))
    EXPORT.mkdir(parents=True, exist_ok=True)
    dest = EXPORT / "astra6.3-太空电梯-互动体验.html"
    assert dest.resolve() != original.resolve()
    tmp = dest.with_suffix(".partial.html")
    tmp.write_bytes(page.encode("utf-8"))
    tmp.replace(dest)
    print(dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())
    return dest


if __name__ == "__main__":
    build(Path(sys.argv[1]))

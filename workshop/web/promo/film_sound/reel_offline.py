"""The same offline release regression as the player, including the original sound A/B handoff."""

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
QA = BASE / "output" / "playwright"
QA.mkdir(exist_ok=True, parents=True)


def value(a):
    r = a.evaluate("""()=>{
   const m=theatre,s=m.sound,inset=m.inset;
   return {running:m.running,playing:m.playing,score:m.showcase.active,section:m.showcase.last,
   pos:+m.showcase.time.toFixed(3),frame:m.frame,source:m.state.n,original:inset.visible?inset.sample?.n:null,
   compare:m.compare,free:m.nav.free,p:[...m.nav.pose.e],error:m.d.g.getError(),problem:$('errMessage').textContent,
   track:!s.source?'none':s.source.buffer===s.score?'promo':s.source.buffer===s.buffer?'movie':'unexpected',
   audioContext:s.ctx?.state,rate:s.ctx?.sampleRate,durations:[s.score?.duration,s.buffer?.duration],
   vol:s.level?.gain.value};}""")
    assert r["running"] and r["error"] == 0 and not r["problem"], r
    return r


def capture(a, name):
    a.screenshot(path=QA / f"qa-{name}.jpg", type="jpeg", quality=92)


def wait(a, cond):
    a.wait_for_function('()=>!document.getElementById("failure").hidden||(' + cond + ")", timeout=65000)
    if a.locator("#failure").is_visible():
        raise RuntimeError(a.locator("#errMessage").text_content())


def energy(a):
    # Analyse a parallel output tap. The original gain remains connected to the normal destination.
    r = a.evaluate("""async()=>{
 const s=theatre.sound,gain=s.level,ctx=s.ctx,r=ctx.createAnalyser();r.fftSize=4096;
 gain.connect(r);
 await new Promise(done=>setTimeout(done,140));
 const x=new Float32Array(r.fftSize);r.getFloatTimeDomainData(x);
 gain.disconnect(r);
 return Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length)
 }""")
    assert 0.00035 < r < 0.65, r
    return round(r, 5)


def observe_entry(a):
    a.evaluate("""()=>{
          const first=new MutationObserver(()=>{
            if(!$('premiere').hidden)return;
            const v=theatre.inset;
            window.entryShot=[theatre.state.n,v.sample?.n,v.visible,v.status.hidden];
            first.disconnect();
          });
          first.observe($('premiere'),{attributes:true,attributeFilter:['hidden']});
        }""")


def panel_test(a):
    # Check actual pointer controls while paused in film view. Measure the
    # image rather than the enclosing window, whose toolbar is a fixed height.
    assert not value(a)["free"]
    image = a.locator("#refImage")
    original = image.bounding_box()
    top = a.locator("#refBar").bounding_box()
    x, y = top["x"] + 39, top["y"] + top["height"] * 0.5
    a.mouse.move(x, y)
    a.mouse.down()
    a.mouse.move(x - 260, y - 125, steps=6)
    a.mouse.up()
    moved = image.bounding_box()
    assert abs(moved["x"] - original["x"] + 260) < 2 and abs(moved["y"] - original["y"] + 125) < 2
    a.mouse.move(moved["x"] + 100, moved["y"] + 42)
    a.mouse.wheel(0, -130)
    wait(a, f'document.getElementById("refImage").clientWidth>{moved["width"] + 20}')
    larger = image.bounding_box()
    assert abs(larger["width"] / larger["height"] - 1920 / 692) < 0.03
    a.locator("#refLess").click()
    smaller = image.bounding_box()
    assert (
        smaller["width"] < larger["width"] and abs(smaller["width"] / smaller["height"] - 1920 / 692) < 0.03
    )
    a.locator("#refReset").click()
    reset = image.bounding_box()
    assert all(abs(reset[key] - original[key]) < 2 for key in original)
    a.locator("#refClose").click()
    assert not value(a)["compare"]
    a.keyboard.press("v")
    wait(a, "theatre.inset.visible&&theatre.inset.sample?.n===theatre.state.n")
    return dict(original=original, moved=moved, larger=larger, smaller=smaller, reset=reset)


def audit(home, browser="msedge"):
    log = {"file": home.name, "sha256": hashlib.sha256(home.read_bytes()).hexdigest(), "test": {}}
    errors = []
    outbound = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel=browser, headless=True)
        log["browser"] = (browser, b.version)
        ctx = b.new_context(viewport={"width": 1366, "height": 768}, offline=True)
        a = ctx.new_page()
        a.set_default_timeout(55000)
        a.on("pageerror", lambda err: errors.append(str(err)[:170]))
        a.on(
            "request",
            lambda req: outbound.append(req.url[:60]) if req.url.startswith(("http:", "https:")) else None,
        )
        start = time.perf_counter()
        a.goto(home.as_uri())
        wait(a, "document.getElementById('reelPlay').disabled===false")
        log["ready_seconds"] = round(time.perf_counter() - start, 2)
        print("ready", log["ready_seconds"], flush=True)
        assert "astra6.3" in a.title() and "入画" not in a.locator("body").inner_text()
        assert not a.evaluate("navigator.onLine")
        assert not value(a)["playing"]
        capture(a, "title")
        observe_entry(a)
        a.get_by_role("button", name="播放原声预告").click()
        wait(
            a,
            "theatre.showcase.active&&theatre.showcase.time>1.1&&theatre.inset.sample?.n===theatre.state.n",
        )
        log["entry_shot"] = a.evaluate("window.entryShot")
        print("cover revealed", log["entry_shot"], flush=True)
        assert log["entry_shot"] == [27968, 27968, True, True]
        first = value(a)
        print("first", first, flush=True)
        assert first["track"] == "promo" and first["compare"] and first["audioContext"] == "running"
        assert abs(first["durations"][0] - 40) < 0.05 and abs(first["durations"][1] - 35.25) < 0.05
        first["rms"] = energy(a)
        log["test"]["entry"] = first
        log["edit_errors"] = a.evaluate("""()=>{
          const v=theatre.showcase, script=theatre.edit.compareFrames,errors=[];
          for(let i=0;i<1920;i++){
            const {s}=v.route(i/48,true);
            if(s.cue.at+s.j!==script[i>>1])errors.push([i,s.cue.at+s.j,script[i>>1]]);
          }
          return errors
        }""")
        print("cut list", len(log["edit_errors"]), log["edit_errors"][:6], flush=True)
        assert not log["edit_errors"]
        log["initial_frame_ms"] = a.evaluate("theatre.stream.stats.first")
        log["complete_ms"] = a.evaluate("theatre.stream.stats.complete")
        wait(a, "theatre.showcase.time>8.064&&theatre.inset.visible&&theatre.inset.sample?.n===28093")
        before = value(a)
        capture(a, "air")
        a.keyboard.press("Tab")
        a.wait_for_timeout(52)
        after = value(a)
        print("hold", after, flush=True)
        assert before["frame"] == after["frame"] == 99 and after["free"] and not after["playing"]
        assert not after["score"] and after["track"] == "none" and after["compare"]
        log["test"]["frozen"] = after
        a.mouse.move(460, 405)
        a.mouse.down(button="right")
        a.mouse.move(664, 363, steps=9)
        a.mouse.up(button="right")
        moved = value(a)
        assert np.linalg.norm(np.subtract(moved["p"], after["p"])) > 0.5
        a.keyboard.press("Space")
        wait(a, "theatre.frame>104&&theatre.sound.source&&theatre.inset.sample?.n===theatre.state.n")
        back = value(a)
        back["rms"] = energy(a)
        print("resumed", back, flush=True)
        assert back["track"] == "movie"
        log["test"]["space_original"] = back
        a.keyboard.press("Tab")
        a.keyboard.press("Space")
        wait(a, "!theatre.playing&&!theatre.nav.free&&theatre.inset.sample?.n===theatre.state.n")
        a.keyboard.press("v")
        assert not value(a)["compare"]
        a.keyboard.press("v")
        wait(a, "theatre.compare&&theatre.inset.visible&&theatre.inset.sample?.n===theatre.state.n")
        log["test"]["pip_in_film"] = value(a)
        log["panel"] = panel_test(a)
        print("drag, zoom, reset, close, reopen", log["panel"], flush=True)
        a.keyboard.press("v")
        a.keyboard.press("t")
        wait(a, "theatre.showcase.active&&theatre.showcase.time<3")
        a.evaluate("""()=>{
    const report=window.reelReport={order:[],shown:0,mismatches:[],routeErrors:[],decoderWait:0,waitEvents:[],hiddenFrames:0};
    let last=-1,prev;
    const step=()=>{
     const m=theatre,v=m.showcase,vid=m.inset;
     if(!v.active){report.done=true;return}
     if(prev!==v.last){prev=v.last;report.order.push(prev)}
     if(v.time<last||!m.sound.source||m.sound.source.buffer!==m.sound.score)report.routeErrors.push([last,v.time])
     last=v.time;
     if(!vid.visible)++report.hiddenFrames;
     if(vid.visible){
      if(vid.status.hidden&&vid.image.style.visibility!=='hidden'){
        ++report.shown;
        if(vid.sample?.n!==m.state.n)report.mismatches.push([+v.time.toFixed(3),m.state.n,vid.sample?.n]);
      }else{++report.decoderWait;if(report.waitEvents.length<6)report.waitEvents.push([v.last,v.time,m.state.n])}
     }
     requestAnimationFrame(step)
    };requestAnimationFrame(step)
  }""")
        for sec, id in [
            (9, "orbit"),
            (16.64, "radio"),
            (22.64, "talk"),
            (25.56, "actor"),
            (28.4, "pa"),
            (31.1, "launch"),
            (38.2, "tail"),
        ]:
            wait(a, f"theatre.showcase.time>={sec}")
            st = value(a)
            st["rms"] = energy(a)
            assert st["track"] == "promo" and st["vol"] > 0.96
            assert st["compare"]
            if id == "tail":
                assert st["free"] and st["source"] == st["original"] == 28380
            if id in ("talk", "actor", "launch", "tail"):
                capture(a, id)
            log["test"][id] = st
            print("play", sec, st["pos"], st["track"], st["rms"], st["source"], st["original"], flush=True)
        wait(a, "window.reelReport.done")
        log["straight_through"] = a.evaluate("window.reelReport")
        print("all", log["straight_through"], flush=True)
        assert len(log["straight_through"]["order"]) >= 10 and not log["straight_through"]["routeErrors"]
        assert not log["straight_through"]["mismatches"] and log["straight_through"]["shown"] > 50
        assert not log["straight_through"]["hiddenFrames"] and "tail" in log["straight_through"]["order"]
        complete = value(a)
        assert complete["compare"] and complete["source"] == complete["original"] == 28380
        assert (
            complete["free"]
            and not complete["score"]
            and not complete["playing"]
            and complete["track"] == "none"
        ), complete
        log["test"]["end"] = complete
        a.keyboard.press("t")
        wait(a, "theatre.showcase.active&&theatre.showcase.time<5")
        # Scrub from the actual UI to a live dialogue before taking control mid-sentence.
        rect = a.locator("#seekbar").bounding_box()
        a.mouse.move(rect["x"] + rect["width"] * 0.551, rect["y"] + 3)
        a.mouse.click(rect["x"] + rect["width"] * 0.551, rect["y"] + rect["height"] / 2)
        wait(a, "theatre.showcase.time>21.91&&theatre.inset.sample?.n===theatre.state.n")
        st = value(a)
        a.keyboard.press("Tab")
        a.wait_for_timeout(85)
        direct = value(a)
        print("live", st, direct, flush=True)
        assert (
            direct["vol"] > 3.28
            and direct["track"] == "movie"
            and direct["free"]
            and direct["playing"]
            and direct["compare"]
        )
        assert 0 <= direct["frame"] - st["frame"] < 15
        direct["rms"] = energy(a)
        log["test"]["live_handoff"] = direct
        a.keyboard.press("m")
        a.wait_for_timeout(80)
        assert value(a)["track"] == "none"
        a.keyboard.press("m")
        a.wait_for_timeout(85)
        assert value(a)["track"] == "movie"
        a.keyboard.press("Tab")
        a.wait_for_timeout(90)
        assert not value(a)["free"]
        a.close()
        ctx.close()
        ctx = b.new_context(
            viewport={"width": 390, "height": 844},
            offline=True,
            has_touch=True,
            is_mobile=True,
            device_scale_factor=1,
        )
        a = ctx.new_page()
        a.on("pageerror", lambda err: errors.append(str(err)[:170]))
        a.on(
            "request",
            lambda req: outbound.append(req.url[:60]) if req.url.startswith(("http:", "https:")) else None,
        )
        a.goto(home.as_uri())
        wait(a, "document.getElementById('reelRoam').disabled===false")
        capture(a, "phone")
        observe_entry(a)
        a.get_by_role("button", name="直接漫游").tap()
        wait(a, "theatre.nav.free&&theatre.playing&&theatre.frame>105")
        log["mobile_entry"] = a.evaluate("window.entryShot")
        assert log["mobile_entry"] == [28093, 28093, True, True], log["mobile_entry"]
        last = value(a)
        print("mobile", last, flush=True)
        assert last["track"] == "movie" and last["free"] and not last["score"] and last["compare"]
        last["rms"] = energy(a)
        log["test"]["mobile_emulated"] = last
        capture(a, "touch-roam")
        ctx.close()
        b.close()
    assert not errors and not outbound, (errors, outbound)
    log["errors"] = errors
    log["outbound_requests"] = outbound
    (BASE / "reel-test.json").write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")
    print("PASS", browser, log["sha256"])


if __name__ == "__main__":
    audit(Path(sys.argv[1]), *(sys.argv[2:]))

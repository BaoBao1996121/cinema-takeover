"""Exercise a cold start and the cached copy at a GitHub Pages style subpath."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
prefix = "/cinema-takeover/"


class Site(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if not self.path.startswith(prefix):
            self.send_error(404)
            return
        self.path = "/" + self.path[len(prefix) :]
        super().do_GET()


def wait(page, cond):
    page.wait_for_function('()=>!document.getElementById("failure").hidden||(' + cond + ")", timeout=85000)
    if page.locator("#failure").is_visible():
        raise RuntimeError(page.locator("#errMessage").text_content())


def test():
    plan = json.loads((ROOT / "src" / "edition.json").read_bytes())
    expected = sum(x["size"] for x in (plan["files"] | plan["originals"]).values())
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Site, directory=str(ROOT / "docs")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}{prefix}"
    errors = []
    log = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)[:180]))
            page.on(
                "request",
                lambda req: (
                    errors.append(req.url[:120])
                    if req.url.startswith(("http:", "https:")) and not req.url.startswith(url)
                    else None
                ),
            )
            for offline in [False, True]:
                if offline:
                    context.set_offline(True)
                    page.reload()
                else:
                    page.goto(url)
                wait(
                    page,
                    "typeof theatre!=='undefined'&&theatre?.stream?.reelStats?.complete&&navigator.serviceWorker.controller",
                )
                data = page.evaluate("""()=>{
                    const a=theatre.stream,b=a.stats,c=a.reelStats;
                    return {label:$('receipt').textContent, verified:[b.verified,c.verified], online:b.online+c.online,cached:b.cached+c.cached,first:Math.round(b.first),complete:Math.round(c.complete)}
                }""")
                print(offline, data, flush=True)
                assert data["verified"] == [22, 12] and "缓存就绪" in data["label"]
                assert data["cached" if offline else "online"] == expected
                assert not data["online" if offline else "cached"]
                page.get_by_role("button", name="播放原声预告").click()
                wait(page, "theatre.showcase.time>=7.97&&theatre.inset.sample?.n===28093")
                page.keyboard.press("Tab")
                wait(
                    page,
                    "!theatre.showcase.active&&!theatre.playing&&theatre.nav.free&&theatre.inset.sample?.n===28093",
                )
                page.keyboard.press("Space")
                wait(page, "theatre.playing&&theatre.frame>=108&&theatre.inset.sample?.n===theatre.state.n")
                log.append(data)
            browser.close()
        assert not errors, errors
        print(json.dumps(log, ensure_ascii=False), flush=True)
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    test()

"""
Checks for the 3D room (spec .kiro/specs/haunted-3d).

    uv run --with playwright python apps/grandma-ghost/_3d_check.py [SITE_URL] [HUB_URL]

SITE_URL: the hosted demo or a local static server on site/ (default http://127.0.0.1:8092).
HUB_URL:  optional, a running test hub (for example http://127.0.0.1:8081). Only GET requests are
          sent to it: the served file types and the page. Never point it at a hub watching a room.

Uses the installed Edge (nothing downloaded). WebGL in headless Edge runs on software rendering
(SwiftShader), so this checks that frames render, not how fast.
"""
from __future__ import annotations

import sys
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8092").rstrip("/")
HUB = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else None
WEBGL_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
REQ_5_1_IDS = ["room", "ghost-0", "ghost-1", "wave-list", "event-list", "status-badge", "sound-btn",
               "ack-btn", "restart-btn", "alert-bar", "alarm-overlay", "calib-overlay",
               "calib-countdown", "rec-select", "replay-btn", "mode-toggle", "exorcise-btn"]

problems: list[str] = []


def check(cond: bool, what: str) -> None:
    print(("  ok   " if cond else "  FAIL ") + what)
    if not cond:
        problems.append(what)


def open_page(browser, url: str, width: int, height: int, mobile: bool = False, block: str | None = None):
    ctx = browser.new_context(viewport={"width": width, "height": height}, is_mobile=mobile,
                              has_touch=mobile, device_scale_factor=2 if mobile else 1)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
    page.on("response", lambda r: errors.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)
    if block:
        page.route(f"**/{block}", lambda route: route.abort())
    page.goto(url)
    return ctx, page, errors


def settle_view(page, ms: int = 8000) -> str:
    """Wait until the page has picked a view; return '3d' or '2d'."""
    page.wait_for_function("!document.body.classList.contains('view-3d-pending')", timeout=ms)
    return "3d" if page.evaluate("document.body.classList.contains('view-3d')") else "2d"


def two_d_room_visible(page) -> dict:
    return page.evaluate("""() => ({
        canvas: !!document.getElementById('room3d'),
        links: [...document.querySelectorAll('#links line')].length,
        linksShown: getComputedStyle(document.getElementById('links')).display !== 'none',
        boardsShown: [...document.querySelectorAll('#room .board')]
                       .filter(b => getComputedStyle(b).display !== 'none').length,
    })""")


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True, args=WEBGL_ARGS)

    print("== 3D view, desktop ==")
    ctx, page, errors = open_page(browser, f"{SITE}/?rec=none", 1280, 760)
    view = settle_view(page)
    check(view == "3d", f"page chose the 3D view ({view})")
    if view == "3d":
        info = page.evaluate("""() => {
            const c = document.getElementById('room3d'), r = document.getElementById('room');
            const gl = c.getContext('webgl2') || c.getContext('webgl');
            return {inRoom: c.parentElement === r, firstChild: r.firstElementChild === c,
                    webgl: !!gl, boards: GG_3D.boards(), frames0: GG_3D.frames};
        }""")
        check(info["inRoom"] and info["firstChild"], "canvas #room3d is the first child of #room")
        check(info["webgl"], "canvas has a WebGL context")
        check(info["boards"] == ["A", "B", "C", "D"], f"four boards in the scene ({info['boards']})")
        page.wait_for_timeout(1500)
        frames = page.evaluate("GG_3D.frames")
        check(frames > info["frames0"] + 5, f"frames keep rendering ({info['frames0']} -> {frames})")
        lit = page.evaluate("GG_3D.lit()")
        check(lit > 20, f"the frame is not blank ({lit} bright sample pixels)")
        hidden = two_d_room_visible(page)
        check(not hidden["linksShown"] and hidden["boardsShown"] == 0, f"2D links and boards hidden ({hidden})")
        ghosts = page.evaluate("[...document.querySelectorAll('#room .ghost')].map(g => getComputedStyle(g).opacity)")
        check(ghosts == ["0", "0"], f"DOM ghosts kept but transparent ({ghosts})")
    missing = page.evaluate("ids => ids.filter(i => !document.getElementById(i))", REQ_5_1_IDS)
    check(not missing, f"all haunted-ui Req 5.1 ids present (missing {missing})")
    marker = page.evaluate("document.documentElement.outerHTML.split('// ── WebSocket connection').length - 1")
    check(marker == 1, f"WebSocket marker comment appears once ({marker})")
    check(not errors, f"no console errors or failed requests {sorted(set(errors))}")
    ctx.close()

    print("== 3D ghost figure ==")
    ctx, page, errors = open_page(browser, f"{SITE}/?rec=none", 1280, 760)
    if settle_view(page) == "3d":
        # easeToward: property test over 300 generated inputs (never NaN, never overshoots,
        # moves toward the target, and stays put for dt = 0).
        import random
        rng = random.Random(7)
        cases = [[rng.uniform(-10, 10), rng.uniform(-10, 10), rng.choice([0, rng.uniform(0, .5)]),
                  rng.uniform(0, 8)] for _ in range(300)]
        bad = page.evaluate("""cs => cs.filter(([c, t, dt, r]) => {
            const v = easeToward(c, t, dt, r);
            const lo = Math.min(c, t), hi = Math.max(c, t);
            return !Number.isFinite(v) || v < lo - 1e-9 || v > hi + 1e-9 || (dt === 0 && v !== c);
        })""", cases)
        check(not bad, f"easeToward: 300 inputs, never NaN or overshooting ({bad[:3]})")
        odd = page.evaluate("[easeToward(NaN, 2, .1, 3), easeToward(1, NaN, .1, 3), easeToward(1, 2, NaN, 3)]")
        check(all(isinstance(v, (int, float)) for v in odd), f"easeToward handles NaN inputs ({odd})")

        page.evaluate("renderRoom([], 'empty', [])")
        page.wait_for_timeout(600)
        lit_empty = page.evaluate("GG_3D.lit()")
        check(sum(g["shown"] for g in page.evaluate("GG_3D.ghosts()")) == 0, "empty room: no figure")

        page.evaluate("renderRoom([{x: .5, y: .5}], 'present', [])")
        page.wait_for_timeout(2200)
        gs = page.evaluate("GG_3D.ghosts()")
        want = page.evaluate("roomToWorld(.5, .5)")
        check([g["shown"] for g in gs] == [True, False], f"one person: one figure ({gs})")
        check(abs(gs[0]["x"] - want["x"]) < .05 and abs(gs[0]["z"] - want["z"]) < .05,
              f"figure stands at the person's position ({gs[0]}, want {want})")
        lit_one = page.evaluate("GG_3D.lit()")
        check(lit_one > lit_empty + 50, f"the figure is drawn ({lit_empty} -> {lit_one} bright samples)")

        page.evaluate("renderRoom([{x: .1, y: .5}], 'moving', [])")
        page.wait_for_timeout(250)
        mid = page.evaluate("GG_3D.ghosts()[0].x")
        far = page.evaluate("roomToWorld(.1, .5).x")
        check(far < mid < want["x"], f"figure glides, not jumps ({want['x']} -> {mid} -> {far})")

        page.evaluate("renderRoom([{x: .25, y: .25}, {x: .75, y: .75}], 'moving', [])")
        page.wait_for_timeout(2200)
        gs = page.evaluate("GG_3D.ghosts()")
        check([g["shown"] for g in gs] == [True, True], f"two people: two figures ({gs})")

        page.evaluate("renderRoom([{x: .5, y: .5}], 'fall', [])")
        page.wait_for_timeout(1800)
        gs = page.evaluate("GG_3D.ghosts()")
        mirror = page.evaluate("document.getElementById('ghost-0').className")
        check(gs[0]["shown"] and gs[0]["down"], f"fall: figure lies down ({gs[0]})")
        check("visible" in mirror.split() and "down" in mirror.split(), f"DOM mirror is visible + down ({mirror!r})")

        page.evaluate("renderRoom([], 'empty', [])")
        page.wait_for_timeout(3500)
        gs = page.evaluate("GG_3D.ghosts()")
        check(not any(g["shown"] for g in gs) and all(g["fade"] < .05 for g in gs),
              f"room empty again: figures fade out ({gs})")
        check(not errors, f"no console errors or failed requests {sorted(set(errors))}")
    ctx.close()

    print("== ?view=2d keeps the 2D room ==")
    ctx, page, errors = open_page(browser, f"{SITE}/?rec=none&view=2d", 1280, 760)
    page.wait_for_timeout(1500)
    s = two_d_room_visible(page)
    loaded = page.evaluate("performance.getEntriesByType('resource').some(e => /three\\.(module|core)\\.js/.test(e.name))")
    check(not s["canvas"] and s["linksShown"] and s["links"] == 6 and s["boardsShown"] == 4,
          f"2D room unchanged, no canvas ({s})")
    check(not loaded, "three.js is not downloaded for ?view=2d")
    check(not errors, f"no console errors or failed requests {sorted(set(errors))}")
    ctx.close()

    print("== fallback when three.js cannot load ==")
    ctx, page, errors = open_page(browser, f"{SITE}/?rec=none", 1280, 760, block="three.module.js")
    view = settle_view(page)
    s = two_d_room_visible(page)
    check(view == "2d" and not s["canvas"] and s["linksShown"] and s["boardsShown"] == 4,
          f"blocked three.js -> 2D room ({view}, {s})")
    ctx.close()

    print("== phone, 390 px ==")
    ctx, page, errors = open_page(browser, f"{SITE}/?rec=none", 390, 844, mobile=True)
    view = settle_view(page)
    check(view == "3d", f"3D view on a phone ({view})")
    over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    check(over <= 0, f"no sideways scroll (overflow {over} px)")
    if view == "3d":
        size = page.evaluate("(() => { const c = document.getElementById('room3d'); "
                             "return {w: c.width, h: c.height, cw: c.clientWidth, dpr: devicePixelRatio}; })()")
        check(size["w"] <= size["cw"] * 2 + 1, f"pixel ratio capped at 2 ({size})")
        page.wait_for_timeout(800)
        check(page.evaluate("GG_3D.lit()") > 20, "phone frame is not blank")
    check(not errors, f"no console errors or failed requests {sorted(set(errors))}")
    ctx.close()

    if HUB:
        print(f"== hub at {HUB} serves the files ==")
        want = {"/three.module.js": "text/javascript", "/three.core.js": "text/javascript",
                "/three-LICENSE.txt": "text/plain", "/Creepster-Regular.ttf": "font/ttf",
                "/OFL.txt": "text/plain"}
        for path, mime in want.items():
            try:
                with urllib.request.urlopen(HUB + path, timeout=10) as r:
                    ct = r.headers.get("Content-Type", "")
                    check(r.status == 200 and ct.startswith(mime), f"{path}: {r.status} {ct}")
            except Exception as e:
                check(False, f"{path}: {e}")
        for path in ("/app.py", "/static/three.module.js", "/..%2Fapp.py"):
            try:
                urllib.request.urlopen(HUB + path, timeout=10)
                check(False, f"{path} must be refused")
            except urllib.error.HTTPError as e:
                check(e.code == 404, f"{path} refused ({e.code})")
        ctx, page, errors = open_page(browser, f"{HUB}/", 1280, 760)
        view = settle_view(page)
        check(view == "3d", f"hub page chose the 3D view ({view})")
        check(not [e for e in errors if "HTTP" in e or "pageerror" in e],
              f"no failed requests or page errors on the hub page {sorted(set(errors))}")
        ctx.close()

    browser.close()

print("RESULT:", "all checks passed" if not problems else f"{len(problems)} problem(s): {problems}")
sys.exit(1 if problems else 0)

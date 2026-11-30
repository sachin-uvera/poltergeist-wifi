"""
Checks for the haunted UI (spec: .kiro/specs/haunted-ui).

    uv run --with playwright python apps/grandma-ghost/_haunted_check.py [BASE_URL]

Without BASE_URL the script serves a temporary copy of site/ with the current
static/index.html swapped in (demo-player.js injected the same way export_demo.py does),
so no repo file is touched and no server has to be started by hand.

Parts:
  1. Layout smoke: 1fr 340px grid at 1280 px, no sideways scroll at 390 px, every Req 5.1 id,
     no console errors.
  2. Font-size sweep at 1280 px and 390 px: visible text >= 14 px, .epitaph-note >= 12 px.
  3. Property checks. Each one drives a pure page function through page.evaluate() with
     Python-generated inputs, at least RUNS times. A property whose page function is not
     defined yet is SKIPPED, not failed. The bodies are written in tasks 1.4 to 1.12.

Uses the installed Edge, so nothing is downloaded.
"""
import functools
import http.server
import random
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RUNS = 100          # minimum repetitions per property
SEED = 20260101     # fixed so a failure can be repeated

REQ_5_1_IDS = ["room", "ghost-0", "ghost-1", "wave-list", "event-list", "status-badge",
               "sound-btn", "ack-btn", "restart-btn", "alert-bar", "alarm-overlay",
               "calib-overlay", "calib-countdown", "rec-select", "replay-btn",
               "mode-toggle", "exorcise-btn"]

problems: list[str] = []
skipped: list[str] = []


def check(cond: bool, what: str) -> None:
    print(("  ok   " if cond else "  FAIL ") + what)
    if not cond:
        problems.append(what)


# ── page server ──────────────────────────────────────────────────────────────
def serve_current_page() -> tuple[str, http.server.ThreadingHTTPServer, Path]:
    """Serve site/ with the working-copy index.html (as build_site() would build it)."""
    tmp = Path(tempfile.mkdtemp(prefix="gg_haunted_"))
    shutil.copytree(ROOT / "site", tmp, dirs_exist_ok=True)
    page = (HERE / "static" / "index.html").read_text(encoding="utf-8")
    marker = "<script>\n// ── WebSocket connection"
    page = page.replace(marker, '<script src="demo-player.js"></script>\n' + marker)
    (tmp / "index.html").write_text(page, encoding="utf-8", newline="\n")
    shutil.copyfile(HERE / "demo" / "demo-player.js", tmp / "demo-player.js")
    for p in (HERE / "static").iterdir():          # ghost images, later the font and licence
        if p.is_file() and p.name != "index.html":
            shutil.copyfile(p, tmp / p.name)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                          functools.partial(Quiet, directory=str(tmp)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", srv, tmp


# ── helpers for page functions and properties ────────────────────────────────
def defined(page, name: str) -> bool:
    return page.evaluate("n => typeof window[n] === 'function' || "
                         "(() => { try { return typeof (0, eval)(n) === 'function'; } "
                         "catch (e) { return false; } })()", name)


def call(page, name: str, *args):
    """Call a top-level page function by name with JSON-able arguments."""
    return page.evaluate("([n, a]) => (0, eval)(n)(...a)", [name, list(args)])


class Property:
    """One property: number, text, the page functions it needs, and an optional body.

    body(page, rng) runs one example and returns True or an error string. It is None until
    tasks 1.4 to 1.12 write it, and then the property is reported as skipped.
    """
    def __init__(self, number: int, text: str, functions: list[str], body=None):
        self.number, self.text, self.functions, self.body = number, text, functions, body


def run_property(page, prop: Property, runs: int = RUNS) -> None:
    label = f"Property {prop.number}: {prop.text}"
    missing = [f for f in prop.functions if not defined(page, f)]
    if missing:
        print(f"  skip {label} (page function not defined yet: {', '.join(missing)})")
        skipped.append(label)
        return
    if prop.body is None:
        print(f"  skip {label} (test body not written yet)")
        skipped.append(label)
        return
    rng = random.Random(SEED + prop.number)
    for i in range(max(runs, RUNS)):
        result = prop.body(page, rng)
        if result is not True:
            check(False, f"{label} (example {i}: {result})")
            return
    check(True, f"{label} ({max(runs, RUNS)} examples)")


# Feature: haunted-ui, Property 1: Ambient ducking never exceeds 5% in an alarm
# Feature: haunted-ui, Property 2: Occupancy raises the ambient base level within bounds
# Feature: haunted-ui, Property 3: Ambient frequencies never land on a siren/confirmation frequency
# Feature: haunted-ui, Property 4: Score-to-dial mapping always clamps to [0,1] and is never NaN
# Feature: haunted-ui, Property 5: Needle position clamps to [0,1] and rests at the left end when all scores are zero
# Feature: haunted-ui, Property 6: Heartbeat BPM is monotonic in score and clamps to [50, 120]
# Feature: haunted-ui, Property 7: The flicker rate limiter never allows more than 3 accepted flickers per second
# Feature: haunted-ui, Property 8: Gravestone text always contains the event text, and furniture wording appears only for falls inside a zone
# Feature: haunted-ui, Property 9: The mute reducer never flips ambience on the click that first unlocks sound
PROPERTIES = [
    Property(1, "Ambient ducking never exceeds 5% in an alarm", ["duckedGain"]),
    Property(2, "Occupancy raises the ambient base level within bounds", ["occupancyMultiplier"]),
    Property(3, "Ambient frequencies never land on a siren/confirmation frequency", ["ambientFreqGuard"]),
    Property(4, "Score-to-dial mapping always clamps to [0,1] and is never NaN", ["clampBand"]),
    Property(5, "Needle position clamps to [0,1] and rests at the left end when all scores are zero",
             ["needleValue"]),
    Property(6, "Heartbeat BPM is monotonic in score and clamps to [50, 120]", ["bpmFor"]),
    Property(7, "The flicker rate limiter never allows more than 3 accepted flickers per second",
             ["flickerGate"]),
    Property(8, "Gravestone text always contains the event text, and furniture wording appears "
                "only for falls inside a zone", ["epitaphFor", "zoneNameAt"]),
    Property(9, "The mute reducer never flips ambience on the click that first unlocks sound",
             ["muteReducer"]),
]


# ── browser checks ───────────────────────────────────────────────────────────
def open_page(browser, base: str, width: int, height: int):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    errors: list[str] = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: errors.append("request failed: " + r.url))
    page.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 else None)
    page.goto(f"{base}/?rec=fall&speed=6", wait_until="load")
    page.wait_for_timeout(1500)
    return ctx, page, errors


FONT_SWEEP = """() => {
  const bad = [];
  const skip = new Set(['SCRIPT', 'STYLE', 'OPTION', 'OPTGROUP', 'HEAD', 'TITLE', 'META', 'LINK',
                        'NOSCRIPT', 'SVG', 'PATH', 'DEFS', 'IMG']);
  for (const el of document.body.querySelectorAll('*')) {
    if (skip.has(el.tagName.toUpperCase())) continue;
    if (el.closest('svg')) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    let hidden = cs.display === 'none' || cs.visibility === 'hidden' || r.width === 0 || r.height === 0;
    for (let p = el; p && !hidden; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) hidden = true;
    }
    if (hidden) continue;
    const size = parseFloat(cs.fontSize);
    const min = el.classList.contains('epitaph-note') ? 12 : 14;
    if (size < min) {
      const id = el.id ? '#' + el.id : '';
      const cls = el.classList.length ? '.' + [...el.classList].join('.') : '';
      bad.push(el.tagName.toLowerCase() + id + cls + ' ' + size + 'px (min ' + min + '): '
               + el.textContent.trim().slice(0, 30));
    }
  }
  return bad;
}"""


def layout_smoke(browser, base: str) -> None:
    print("\n== layout smoke, 1280 px ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    cols = page.evaluate("getComputedStyle(document.getElementById('app')).gridTemplateColumns")
    parts = cols.split()
    check(len(parts) == 2 and parts[1] == "340px", f"#app grid is 1fr 340px (computed {cols!r})")
    missing = page.evaluate("ids => ids.filter(i => !document.getElementById(i))", REQ_5_1_IDS)
    check(not missing, f"all {len(REQ_5_1_IDS)} Req 5.1 ids present (missing {missing})")
    marker = page.evaluate("document.documentElement.outerHTML.split('// ── WebSocket connection').length - 1")
    check(marker == 1, f"WebSocket marker comment appears once ({marker})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")

    print("== font sizes, 1280 px ==")
    bad = page.evaluate(FONT_SWEEP)
    check(not bad, f"visible text >= 14 px, .epitaph-note >= 12 px {bad}")
    ctx.close()

    print("\n== layout smoke, 390 px ==")
    ctx, page, errors = open_page(browser, base, 390, 844)
    over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    check(over <= 0, f"no sideways scroll (overflow {over} px)")
    missing = page.evaluate("ids => ids.filter(i => !document.getElementById(i))", REQ_5_1_IDS)
    check(not missing, f"all Req 5.1 ids present (missing {missing})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")

    print("== font sizes, 390 px ==")
    bad = page.evaluate(FONT_SWEEP)
    check(not bad, f"visible text >= 14 px, .epitaph-note >= 12 px {bad}")
    ctx.close()


def property_checks(browser, base: str) -> None:
    print("\n== properties ==")
    ctx, page, _ = open_page(browser, base, 1280, 760)
    for prop in PROPERTIES:
        run_property(page, prop)
    ctx.close()


MOOD_DOM = """() => {
  // Two ticks rendered back to back in one evaluate, so the demo player cannot interleave.
  const cls = () => document.getElementById('ghost-0').className;
  const out = {};
  renderRoom([{x: .5, y: .5}], 'moving', []);
  renderRoom([{x: .51, y: .5}], 'moving', []);  out.calm = cls();
  renderRoom([{x: .71, y: .5}], 'moving', []);  out.agitated = cls();
  const same = [{x: .71, y: .5}];
  renderRoom(same, 'moving', []);               // a new tick that did not move
  out.still = cls();
  renderRoom([{x: .3, y: .5}], 'fall', []);     out.down = cls();
  return out;
}"""


def mood_checks(browser, base: str) -> None:
    # Ghost moods, Req 22.1-22.4.
    print("\n== ghost moods ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    examples = [  # (prev, now, down, prevMood, expected)
        (None, {"x": .5, "y": .5}, False, None, "calm"),
        ({"x": .5, "y": .5}, {"x": .53, "y": .5}, False, "agitated", "calm"),
        ({"x": .5, "y": .5}, {"x": .65, "y": .5}, False, "calm", "agitated"),
        ({"x": .5, "y": .5}, {"x": .6, "y": .5}, False, "agitated", "agitated"),
        ({"x": .5, "y": .5}, {"x": .6, "y": .5}, False, "calm", "calm"),
        ({"x": .5, "y": .5}, {"x": .9, "y": .5}, True, "agitated", "down"),
    ]
    for prev, now, down, prev_mood, want in examples:
        got = call(page, "moodFor", prev, now, down, prev_mood)
        check(got == want, f"moodFor({prev}, {now}, down={down}, prev={prev_mood}) = {got!r}, want {want!r}")
    out = page.evaluate(MOOD_DOM)
    check("mood-calm" in out["calm"] and "mood-agitated" not in out["calm"], f"slow ghost is calm ({out['calm']})")
    check("mood-agitated" in out["agitated"], f"fast ghost is agitated ({out['agitated']})")
    check("mood-calm" in out["still"], f"ghost that stops is calm again ({out['still']})")
    check("down" in out["down"].split() and "mood-" not in out["down"],
          f"fallen ghost is down with no mood class ({out['down']})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")
    ctx.close()


EYES_DOM = """() => {
  // Render, move the mouse and read back in one evaluate, so the demo player cannot interleave.
  const g = document.getElementById('ghost-0');
  const eyes = g.querySelector('.eyes');
  if (!eyes) return {present: false};
  const out = {present: true, count: document.querySelectorAll('.ghost .eyes').length};
  const cs = getComputedStyle(eyes);
  out.pointer = cs.pointerEvents;
  out.display = cs.display;
  renderRoom([{x: .5, y: .5}], 'moving', []);
  const r = eyes.getBoundingClientRect();
  window.dispatchEvent(new MouseEvent('mousemove', {clientX: r.right + 300, clientY: r.top + 20}));
  out.ex = parseFloat(eyes.style.getPropertyValue('--ex')) || 0;
  out.ey = parseFloat(eyes.style.getPropertyValue('--ey')) || 0;
  const parts = g.querySelectorAll('.eye, .pupil');
  parts.forEach(e => e.style.transition = 'none');     // read end values, not mid-transition
  renderRoom([{x: .5, y: .5}], 'fall', []);
  out.downEx = eyes.style.getPropertyValue('--ex');
  const m = getComputedStyle(g.querySelector('.eye')).transform.match(/matrix\\(([^)]+)\\)/);
  out.downScaleY = m ? parseFloat(m[1].split(',')[3]) : 1;
  out.downPupil = getComputedStyle(g.querySelector('.pupil')).opacity;
  parts.forEach(e => e.style.transition = '');
  out.alertZ = parseInt(getComputedStyle(document.getElementById('alert-bar')).zIndex);
  return out;
}"""


def eyes_checks(browser, base: str) -> None:
    # Glowing eyes, Req 23.1-23.3 and 8.3.
    print("\n== glowing eyes ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    for dx, dy, mx in [(0, 0, 2), (300, 0, 2), (-3, 4, 2), (float("nan"), 1, 2), (10, -10, 0)]:
        o = call(page, "eyeOffset", dx, dy, mx) if dx == dx else page.evaluate(
            "([y, m]) => eyeOffset(NaN, y, m)", [dy, mx])
        ok = all(isinstance(o[k], (int, float)) and o[k] == o[k] for k in "xy") \
            and (o["x"] ** 2 + o["y"] ** 2) ** .5 <= mx + 1e-9
        check(ok, f"eyeOffset({dx}, {dy}, {mx}) = {o} is finite and within max")
    o = call(page, "eyeOffset", 300, 0, 2)
    check(abs(o["x"] - 2) < 1e-9 and o["y"] == 0, f"far pointer to the right gives full offset ({o})")
    out = page.evaluate(EYES_DOM)
    check(out.get("present") and out.get("count") == 2, f"eyes drawn on both ghost slots ({out})")
    if out.get("present"):
        check(out["pointer"] == "none", f"eyes are click-through ({out['pointer']})")
        check(out["ex"] > 1 and abs(out["ey"]) <= 2, f"eyes look toward the mouse (--ex {out['ex']}, --ey {out['ey']})")
        check(out["downEx"] == "" and out["downScaleY"] < 0.5 and out["downPupil"] == "0",
              f"down ghost's eyes close (scaleY {out['downScaleY']}, pupil opacity {out['downPupil']})")
        check(out["alertZ"] >= 300, f"#alert-bar stays above the room ({out['alertZ']})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")
    ctx.close()

    print("== glowing eyes, reduced motion ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{base}/?rec=fall&speed=6", wait_until="load")
    page.wait_for_timeout(800)
    out = page.evaluate(EYES_DOM)
    check(out.get("present") and out["ex"] == 0 and out["ey"] == 0,
          f"eyes drawn but still under Reduced_Motion ({out})")
    ctx.close()

    print("== glowing eyes, touch device ==")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.goto(f"{base}/?rec=fall&speed=6", wait_until="load")
    page.wait_for_timeout(800)
    hover = page.evaluate("matchMedia('(hover: hover)').matches")
    shown = page.evaluate("[...document.querySelectorAll('.ghost .eyes')]"
                          ".filter(e => getComputedStyle(e).display !== 'none').length")
    check(not hover and shown == 0, f"no eyes on a touch device (hover:hover {hover}, shown {shown})")
    ctx.close()


BUBBLE_DOM = """() => {
  const b = document.getElementById('speech-bubble');
  if (!b) return {present: false};
  renderRoom([], 'empty', []);
  renderRoom([{x: .5, y: .5}], 'present', []);
  const cs = getComputedStyle(b);
  const out = {present: true, text: b.textContent, show: b.classList.contains('show'),
               children: b.children.length, pointer: cs.pointerEvents, z: parseInt(cs.zIndex),
               font: parseFloat(cs.fontSize), inRoom: !!b.closest('#room')};
  renderRoom([{x: .5, y: .5}], 'present', []);   // same state again: no new bubble
  out.repeatText = b.textContent;
  renderRoom([{x: .5, y: .5}], 'moving', []);    out.moving = b.textContent;
  renderRoom([{x: .5, y: .5}], 'possible_fall', []);  out.fall = b.textContent;
  out.alarm = b.classList.contains('alarm');
  out.alertZ = parseInt(getComputedStyle(document.getElementById('alert-bar')).zIndex);
  const room = document.getElementById('room').getBoundingClientRect(), r = b.getBoundingClientRect();
  out.inside = r.left >= room.left - 1 && r.right <= room.right + 1 && r.top >= room.top - 1
               && r.bottom <= room.bottom + 1;
  return out;
}"""

BUBBLE_TIMING = """() => new Promise(done => {
  const b = document.getElementById('speech-bubble');
  renderRoom([], 'empty', []);
  renderRoom([{x: .5, y: .5}], 'inactive_too_long', []);
  const t0 = performance.now(), text = b.textContent;
  const poll = setInterval(() => {
    if (!b.classList.contains('show') || performance.now() - t0 > 7000) {
      clearInterval(poll);
      done({text, ms: performance.now() - t0});
    }
  }, 50);
})"""


def bubble_checks(browser, base: str) -> None:
    # Speech bubble, Req 24.1-24.5 and 6.1/6.2.
    print("\n== speech bubble ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    examples = [  # (prev, new, expected)
        ("empty", "present", "someone is here…"),
        ("empty", "moving", "someone is here…"),
        ("present", "moving", "drifting about…"),
        ("moving", "possible_fall", "I've fallen…"),
        ("possible_fall", "fall", "I've fallen…"),
        ("empty", "fall", "I've fallen…"),
        ("moving", "inactive_too_long", "so quiet…"),
        ("moving", "present", None),
        ("present", "empty", None),
        ("moving", "moving", None),
        (None, "moving", None),
    ]
    for prev, new, want in examples:
        got = call(page, "bubbleTextFor", prev, new)
        check(got == want, f"bubbleTextFor({prev!r}, {new!r}) = {got!r}, want {want!r}")
    out = page.evaluate(BUBBLE_DOM)
    check(out.get("present"), f"#speech-bubble exists ({out})")
    if out.get("present"):
        check(out["text"] == "someone is here…" and out["show"], f"empty -> present speaks ({out['text']!r})")
        check(out["children"] == 0, f"bubble is text only ({out['children']} child elements)")
        check(out["pointer"] == "none", f"bubble is click-through ({out['pointer']})")
        check(1 <= out["z"] <= 50 and out["z"] < out["alertZ"],
              f"bubble z-index {out['z']} in decor range, below #alert-bar {out['alertZ']}")
        check(out["inRoom"] and out["inside"], "bubble sits inside #room")
        check(out["font"] >= 14, f"bubble text >= 14 px ({out['font']})")
        check(out["repeatText"] == "someone is here…", "same state again does not change the bubble")
        check(out["moving"] == "drifting about…", f"present -> moving speaks ({out['moving']!r})")
        check(out["fall"] == "I've fallen…" and out["alarm"], f"moving -> possible_fall speaks ({out['fall']!r})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")
    ctx.close()

    print("== speech bubble, duration ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    page.goto(f"{base}/?rec=none", wait_until="load")   # no playback, so nothing else speaks
    page.wait_for_timeout(800)
    t = page.evaluate(BUBBLE_TIMING)
    check(t["text"] == "so quiet…" and 3000 <= t["ms"] <= 5000,
          f"bubble shown 3-5 s ({t['ms']:.0f} ms, {t['text']!r})")
    ctx.close()


SEANCE_DOM = """() => {
  const c = document.getElementById('seance-card');
  if (!c) return {present: false};
  const out = {present: true};
  setMode('replay', 'fall_check.csv');
  applyState('empty'); applyState('present');
  const cs = getComputedStyle(c);
  out.enter = c.classList.contains('show') ? c.textContent : null;
  out.children = c.children.length; out.pointer = cs.pointerEvents; out.z = parseInt(cs.zIndex);
  out.font = parseFloat(cs.fontSize); out.inRoom = !!c.closest('#room');
  out.color = cs.color; out.bg = cs.backgroundColor;
  hideSeanceCard();
  applyState('present');   out.repeat = c.classList.contains('show');   // same state: no card
  applyState('fall');      out.fall = c.textContent;
  applyState('empty');     out.empty = c.textContent;
  out.alertZ = parseInt(getComputedStyle(document.getElementById('alert-bar')).zIndex);
  const room = document.getElementById('room').getBoundingClientRect(), r = c.getBoundingClientRect();
  out.inside = r.left >= room.left - 1 && r.right <= room.right + 1 && r.top >= room.top - 1
               && r.bottom <= room.bottom + 1;
  setMode('live', '');     out.liveHidden = !c.classList.contains('show');
  applyState('present');   applyState('fall');   applyState('empty');
  out.liveShown = c.classList.contains('show');
  return out;
}"""

SEANCE_TIMING = """() => new Promise(done => {
  const c = document.getElementById('seance-card');
  setMode('replay', 'fall_check.csv');
  applyState('present'); applyState('empty');
  const t0 = performance.now(), text = c.textContent, trans = getComputedStyle(c).transitionDuration;
  const poll = setInterval(() => {
    if (!c.classList.contains('show') || performance.now() - t0 > 6000) {
      clearInterval(poll);
      done({text, trans, ms: performance.now() - t0});
    }
  }, 50);
})"""

ROOM_STATES = ["empty", "present", "moving", "possible_fall", "fall", "inactive_too_long"]
ALARM_STATES = {"possible_fall", "fall"}


def seance_expected(mode, prev, new):
    """Req 29.1-29.3 and 29.6 written out independently of the page code."""
    if mode != "replay" or prev is None or prev == new:
        return None
    if new in ALARM_STATES:                     # 29.3: once on entering, not possible_fall -> fall
        return None if prev in ALARM_STATES else "A fall."
    if new == "empty":                          # 29.1
        return "The room is empty…"
    if prev == "empty":                         # 29.2: empty -> occupied
        return "Someone enters…"
    return None


# Drives every prev -> new transition through applyState() in one mode and records any card shown.
SEANCE_SWEEP_DOM = """([mode, states]) => {
  const c = document.getElementById('seance-card');
  setMode(mode, mode === 'replay' ? 'fall_check.csv' : '');
  const shown = [];
  for (const a of states) for (const b of states) {
    if (a === b) continue;
    applyState(a); hideSeanceCard();
    applyState(b);
    if (c.classList.contains('show')) shown.push(a + '->' + b + ': ' + c.textContent);
  }
  hideSeanceCard();
  return shown;
}"""

SEANCE_WATCH = """() => new Promise(done => {
  const c = document.getElementById('seance-card'), seen = [];
  const t0 = performance.now();
  const poll = setInterval(() => {
    if (c.classList.contains('show') && seen[seen.length - 1] !== c.textContent) seen.push(c.textContent);
    if (seen.includes('A fall.') || performance.now() - t0 > 25000) { clearInterval(poll); done(seen); }
  }, 50);
})"""


def seance_checks(browser, base: str) -> None:
    # Séance cards, Req 29.1-29.6 and 6.1/6.2.
    print("\n== séance cards ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/?rec=none", wait_until="load")   # no playback, so nothing else changes state
    page.wait_for_timeout(800)
    examples = [  # (mode, prev, new, expected)
        ("replay", "moving", "empty", "The room is empty…"),
        ("replay", "fall", "empty", "The room is empty…"),
        ("replay", "empty", "present", "Someone enters…"),
        ("replay", "empty", "moving", "Someone enters…"),
        ("replay", "empty", "fall", "A fall."),
        ("replay", "moving", "possible_fall", "A fall."),
        ("replay", "present", "fall", "A fall."),
        ("replay", "possible_fall", "fall", None),
        ("replay", "present", "moving", None),
        ("replay", "empty", "empty", None),
        ("replay", None, "empty", None),
        ("live", "moving", "empty", None),
        ("live", "empty", "present", None),
        ("live", "moving", "fall", None),
        ("idle", "moving", "fall", None),
    ]
    for mode, prev, new, want in examples:
        got = call(page, "seanceTextFor", mode, prev, new)
        check(got == want, f"seanceTextFor({mode!r}, {prev!r}, {new!r}) = {got!r}, want {want!r}")
    # Systematic sweep: every mode x prev (incl. null) x new room state, against seance_expected().
    for mode in ("replay", "live", "idle"):
        wrong = []
        for prev in [None] + ROOM_STATES:
            for new in ROOM_STATES:
                got, want = call(page, "seanceTextFor", mode, prev, new), seance_expected(mode, prev, new)
                if got != want:
                    wrong.append(f"{prev}->{new}: {got!r} want {want!r}")
        n = 7 * len(ROOM_STATES)
        check(not wrong, f"seanceTextFor sweep, {mode}: {n} transitions match Req 29 {wrong}")
    # The same sweep through applyState(), so the wiring to the card element is covered too.
    for mode in ("replay", "live", "idle"):
        shown = page.evaluate(SEANCE_SWEEP_DOM, [mode, ROOM_STATES])
        want = [f"{a}->{b}: {seance_expected(mode, a, b)}" for a in ROOM_STATES for b in ROOM_STATES
                if a != b and seance_expected(mode, a, b)]
        check(shown == want, f"applyState sweep, {mode}: {len(shown)} cards shown, want {len(want)}"
                             + ("" if shown == want else f" (got {shown})"))
    out = page.evaluate(SEANCE_DOM)
    check(out.get("present"), f"#seance-card exists ({out})")
    if out.get("present"):
        check(out["enter"] == "Someone enters…", f"replay empty -> present shows a card ({out['enter']!r})")
        check(out["children"] == 0, f"card is text only ({out['children']} child elements)")
        check(out["pointer"] == "none", f"card is click-through ({out['pointer']})")
        check(1 <= out["z"] <= 50 and out["z"] < out["alertZ"],
              f"card z-index {out['z']} in decor range, below #alert-bar {out['alertZ']}")
        check(out["inRoom"] and out["inside"], "card sits inside #room")
        check(out["font"] >= 14, f"card text >= 14 px ({out['font']})")
        ratio = _contrast(out["color"], out["bg"])
        check(ratio >= 4.5, f"card contrast {ratio:.1f}:1 >= 4.5:1")
        check(not out["repeat"], "same state again shows no card")
        check(out["fall"] == "A fall.", f"present -> fall shows 'A fall.' ({out['fall']!r})")
        check(out["empty"] == "The room is empty…", f"fall -> empty card ({out['empty']!r})")
        check(out["liveHidden"], "switching to live hides the card")
        check(not out["liveShown"], "no card in live mode")
    t = page.evaluate(SEANCE_TIMING)
    check(t["text"] == "The room is empty…" and 1500 <= t["ms"] <= 2600,
          f"card fades after about 2 s ({t['ms']:.0f} ms, {t['text']!r})")
    check(not errors, f"no page errors {sorted(set(errors))}")
    ctx.close()

    print("== séance cards, real replay ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    seen = page.evaluate(SEANCE_WATCH)
    check("A fall." in seen, f"fall replay shows the fall card (seen {seen})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")
    ctx.close()

    print("== séance cards, reduced motion ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{base}/?rec=none", wait_until="load")
    page.wait_for_timeout(800)
    t = page.evaluate(SEANCE_TIMING)
    check(t["trans"] in ("0s", "0s, 0s"), f"no fade animation under reduced motion ({t['trans']})")
    ctx.close()


CANDLE_DOM = """() => {
  const c = document.getElementById('candle-glow');
  if (!c) return {present: false};
  const room = document.getElementById('room');
  const z = el => parseInt(getComputedStyle(el).zIndex) || 0;
  const kids = [...room.children];
  const at = el => kids.indexOf(el);
  const decor = [...room.querySelectorAll('.furniture, .cobweb')];
  const cs = getComputedStyle(c);
  return {present: true, pointer: cs.pointerEvents, z: z(c), inRoom: c.parentElement === room,
          // paints above decor: higher z, or same z and later in DOM order
          aboveDecor: decor.length > 0 && decor.every(d => z(c) > z(d) || (z(c) === z(d) && at(c) > at(d))),
          belowLinks: z(c) < z(document.getElementById('links')),
          belowBoards: [...room.querySelectorAll('.board')].every(b => z(c) < z(b)),
          belowGhosts: [0, 1].every(i => z(c) < z(document.getElementById('ghost-' + i))),
          alertZ: z(document.getElementById('alert-bar'))};
}"""

CANDLE_STATE = """() => {
  const c = document.getElementById('candle-glow');
  return {lit: c.classList.contains('lit'), opacity: getComputedStyle(c).opacity,
          cx: c.style.getPropertyValue('--cx'), cy: c.style.getPropertyValue('--cy')};
}"""


def candle_checks(browser, base: str) -> None:
    # Candle cursor, Req 25.1-25.3 and 8.3.
    print("\n== candle cursor ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    out = page.evaluate(CANDLE_DOM)
    check(out.get("present"), f"#candle-glow exists on a hover device ({out})")
    if out.get("present"):
        check(out["inRoom"] and out["pointer"] == "none", f"candle layer is inside #room and click-through ({out})")
        check(1 <= out["z"] <= 50 and out["z"] < out["alertZ"], f"z-index {out['z']} in decor range, below #alert-bar")
        check(out["aboveDecor"], "candle layer paints above furniture and cobwebs")
        check(out["belowLinks"] and out["belowBoards"] and out["belowGhosts"],
              "links, boards and ghosts paint above the candle layer")
        page.evaluate("document.getElementById('candle-glow').style.transition = 'none'")
        s = page.evaluate(CANDLE_STATE)
        check(not s["lit"] and float(s["opacity"]) == 0, f"normal dim level before the pointer enters ({s})")
        r = page.evaluate("(() => { const b = document.getElementById('room').getBoundingClientRect();"
                          " return {x: b.left, y: b.top, w: b.width, h: b.height}; })()")
        page.mouse.move(r["x"] + 120, r["y"] + 80)
        page.wait_for_timeout(100)
        s = page.evaluate(CANDLE_STATE)
        check(s["lit"] and float(s["opacity"]) == 1 and s["cx"] == "120.0px" and s["cy"] == "80.0px",
              f"light follows the pointer inside #room ({s})")
        page.mouse.move(r["x"] + r["w"] + 40, r["y"] + 10)
        page.wait_for_timeout(100)
        s = page.evaluate(CANDLE_STATE)
        check(not s["lit"] and float(s["opacity"]) == 0, f"normal dim level after the pointer leaves #room ({s})")
    check(not errors, f"no console or network errors {sorted(set(errors))}")
    ctx.close()

    print("== candle cursor, touch device ==")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.goto(f"{base}/?rec=fall&speed=6", wait_until="load")
    page.wait_for_timeout(800)
    shown = page.evaluate("[...document.querySelectorAll('.candle-glow')]"
                          ".filter(e => getComputedStyle(e).display !== 'none').length")
    check(shown == 0, f"no candle cursor on a touch device (shown {shown})")
    ctx.close()


HISTORY_POINTERS = """() => {
  const pe = el => getComputedStyle(el).pointerEvents;
  const room = document.getElementById('room');
  const out = {ghost0: pe(document.getElementById('ghost-0')), ghost1: pe(document.getElementById('ghost-1')),
               card: pe(document.getElementById('history-card')), others: []};
  // every other element inside #room except the visible ghost's own sprites must be click-through
  for (const el of room.querySelectorAll('*')) {
    // boards are existing room content, not overlays; links are SVG and unchanged; the 3D canvas
    // (#room3d, spec haunted-3d) is the room itself at the bottom layer and takes drags to rotate
    if (el.closest('.ghost.visible') || el.closest('#history-card') || el.closest('svg')
        || el.classList.contains('board') || el.id === 'room3d') continue;
    if (pe(el) !== 'none') out.others.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : '')
                                          + (el.className && typeof el.className === 'string' ? '.' + el.className : ''));
  }
  for (const sel of ['#vignette', '#vignette-red', '#alarm-overlay', '#speech-bubble', '.ghost .eyes'])
    for (const el of document.querySelectorAll(sel)) if (pe(el) !== 'none') out.others.push(sel);
  return out;
}"""

HISTORY_CARD = """() => {
  const c = document.getElementById('history-card');
  const cs = getComputedStyle(c);
  const room = document.getElementById('room').getBoundingClientRect(), r = c.getBoundingClientRect();
  const sizes = [...c.querySelectorAll('*')].map(e => parseFloat(getComputedStyle(e).fontSize));
  const colors = [...c.querySelectorAll('*')].map(e => getComputedStyle(e).color);
  // textContent: innerText drops text while the visibility transition is still at its start
  return {show: c.classList.contains('show'), text: c.textContent, pointer: cs.pointerEvents,
          z: parseInt(cs.zIndex), bg: cs.backgroundColor, colors, minFont: Math.min(...sizes),
          inside: r.left >= room.left - 1 && r.right <= room.right + 1 && r.top >= room.top - 1
                  && r.bottom <= room.bottom + 1};
}"""


def _rgb(css: str) -> tuple[float, float, float, float]:
    nums = [float(v) for v in css[css.index("(") + 1:css.index(")")].split(",")]
    return (nums[0], nums[1], nums[2], nums[3] if len(nums) > 3 else 1.0)


def _contrast(fg: str, bg: str, under=(4, 4, 6)) -> float:
    def lum(c):
        ch = [v / 255 for v in c]
        ch = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    br, bgc, bb, ba = _rgb(bg)
    back = tuple(ba * v + (1 - ba) * u for v, u in zip((br, bgc, bb), under))   # over #room's #040406
    fr, fgc, fb, _ = _rgb(fg)
    a, b = sorted([lum((fr, fgc, fb)), lum(back)], reverse=True)
    return (a + 0.05) / (b + 0.05)


def history_checks(browser, base: str) -> None:
    # Haunting history card, Req 26.1-26.5 and 6.3.
    print("\n== history card ==")
    ctx, page, errors = open_page(browser, base, 1280, 760)
    empty = call(page, "historySummary", [])
    check(empty == {"empty": True, "text": "Nothing has happened yet."}, f"no events: empty text ({empty})")
    check(call(page, "historySummary", None)["empty"], "non-list input counts as no events")
    evs = [{"kind": "present", "ts": "14:01", "text": "👻 Someone entered, 14:01"},
           {"kind": "moving", "ts": "14:02", "text": "Moving, 14:02"},
           {"kind": "moving", "ts": "14:03", "text": "Moving, 14:03"},
           {"kind": "possible_fall", "ts": "14:04", "text": "Possible fall, 14:04"},
           {"kind": "fall", "ts": "14:04", "text": "Fall detected, 14:04"},
           {"kind": "inactive", "text": "No movement, 14:09"}]
    s = call(page, "historySummary", evs)
    check(s == {"empty": False, "first": "14:01", "movements": 2, "falls": 1, "alerts": 2,
                "last": "No movement, 14:09"}, f"summary of a session ({s})")
    s = call(page, "historySummary", [{"kind": "reset", "text": "✅ Alert acknowledged, 09:30"}])
    check(s["first"] == "09:30" and s["movements"] == 0, f"time read from the text when ts is missing ({s})")
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/?rec=none", wait_until="load")      # no playback: the page drives itself
    page.wait_for_timeout(800)
    page.evaluate("renderRoom([{x: .5, y: .5}], 'present', [])")
    page.wait_for_timeout(1400)                            # let the ghost finish fading in
    p = page.evaluate(HISTORY_POINTERS)
    check(p["ghost0"] == "auto" and p["ghost1"] == "none" and p["card"] == "none",
          f"only the visible ghost takes clicks while the card is closed ({p})")
    check(not p["others"], f"every other overlay stays click-through ({p['others']})")

    box = page.evaluate("(() => { const r = document.getElementById('ghost-0').getBoundingClientRect();"
                        " return {x: r.left + r.width / 2, y: r.top + r.height / 2}; })()")
    page.mouse.click(box["x"], box["y"])
    c = page.evaluate(HISTORY_CARD)
    check(c["show"] and "Nothing has happened yet." in c["text"], f"ghost click opens the empty card ({c['text']!r})")
    check(c["pointer"] == "auto" and 1 <= c["z"] < 300 and c["inside"],
          f"open card takes clicks, z-index {c['z']} under #alert-bar, inside #room")
    check(c["minFont"] >= 14, f"card text >= 14 px ({c['minFont']})")
    worst = min(_contrast(fg, c["bg"]) for fg in c["colors"])
    check(worst >= 4.5, f"card text contrast >= 4.5:1 (lowest {worst:.1f}:1)")
    page.keyboard.press("Escape")
    check(not page.evaluate(HISTORY_CARD)["show"], "Escape closes the card")

    page.mouse.click(box["x"], box["y"])
    page.evaluate("""() => {
      handleMsg({type: 'event', room_state: 'moving', event: {kind: 'moving', ts: '10:00', text: 'Moving, 10:00'}});
      handleMsg({type: 'event', room_state: 'moving', event: {kind: 'fall', ts: '10:01', text: 'Fall detected, 10:01'}});
    }""")
    c = page.evaluate(HISTORY_CARD)
    check(c["show"] and "10:00" in c["text"] and "Fall detected, 10:01" in c["text"],
          f"open card follows new events ({c['text']!r})")
    cr = page.evaluate("(() => { const r = document.getElementById('history-card').getBoundingClientRect();"
                       " return {x: r.left + 10, y: r.top + 10}; })()")
    page.mouse.click(cr["x"], cr["y"])
    check(not page.evaluate(HISTORY_CARD)["show"], "clicking the card closes it")

    page.mouse.click(box["x"], box["y"])
    before = page.evaluate("document.getElementById('sound-btn').textContent")
    page.click("#sound-btn")
    page.wait_for_timeout(300)
    after = page.evaluate("({text: document.getElementById('sound-btn').textContent, ctx: !!audioCtx})")
    check(not page.evaluate(HISTORY_CARD)["show"], "outside click closes the card")
    check(after["ctx"] and after["text"] != before,
          f"that outside click still reaches #sound-btn and the unlock listener ({before!r} -> {after['text']!r})")

    # a fallen ghost and an open card never cover Acknowledge
    page.evaluate("handleMsg({type: 'event', room_state: 'fall', event: {kind: 'fall', ts: '10:02', text: 'Fall, 10:02'}})")
    page.mouse.click(box["x"], box["y"])
    hit = page.evaluate("""(() => { const b = document.getElementById('ack-btn').getBoundingClientRect();
                         return document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2).id; })()""")
    check(hit == "ack-btn", f"#ack-btn is the top element under its own centre ({hit!r})")
    check(not errors, f"no page errors {errors}")
    ctx.close()


BATS_DOM = """() => {
  const room = document.getElementById('room').getBoundingClientRect();
  const bats = [...document.querySelectorAll('.bat')];
  return {n: bats.length,
          inRoom: bats.every(b => b.parentElement && b.parentElement.id === 'room'),
          pointer: bats.map(b => getComputedStyle(b).pointerEvents),
          z: bats.map(b => parseInt(getComputedStyle(b).zIndex)),
          svg: bats.every(b => b.querySelector('svg') && !b.querySelector('img')
                               && getComputedStyle(b).backgroundImage === 'none'),
          shown: bats.some(b => getComputedStyle(b).display !== 'none'),
          alertZ: parseInt(getComputedStyle(document.getElementById('alert-bar')).zIndex)};
}"""


def bat_checks(browser, base: str) -> None:
    # Bats on a fall, Req 27.1-27.4 and 6.1/6.2, 7.2.
    print("\n== bats on a fall ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/?rec=none", wait_until="load")
    page.wait_for_timeout(800)
    check(page.evaluate(BATS_DOM)["n"] == 0, "no bats before a fall")
    page.evaluate("applyState('moving'); applyState('fall')")
    b = page.evaluate(BATS_DOM)
    check(b["n"] >= 1 and b["inRoom"] and b["svg"] and b["shown"],
          f"entering Fall_State sends SVG bats across #room ({b['n']} bats)")
    check(all(p == "none" for p in b["pointer"]), f"bats are click-through ({b['pointer']})")
    check(all(1 <= z <= 50 for z in b["z"]) and all(z < b["alertZ"] for z in b["z"]),
          f"bats on the decor layer under #alert-bar (z {b['z']} < {b['alertZ']})")
    hit = page.evaluate("""(() => { const r = document.getElementById('ack-btn').getBoundingClientRect();
                         return document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2).id; })()""")
    check(hit == "ack-btn", f"#ack-btn still on top while bats fly ({hit!r})")
    page.evaluate("document.querySelectorAll('.bat').forEach(b => b.remove());"
                  "applyState('possible_fall'); applyState('fall')")
    check(page.evaluate(BATS_DOM)["n"] == 0, "fall -> possible_fall -> fall does not send bats again")
    page.evaluate("applyState('empty'); applyState('fall')")
    page.wait_for_timeout(5900)
    check(page.evaluate(BATS_DOM)["n"] == 0, "bats removed from the page within 6 s")
    check(not errors, f"no page errors {errors}")
    ctx.close()

    print("== bats, reduced motion ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{base}/?rec=none", wait_until="load")
    page.wait_for_timeout(800)
    page.evaluate("applyState('moving'); applyState('fall')")
    check(page.evaluate(BATS_DOM)["n"] == 0, "no bats under Reduced_Motion")
    ctx.close()


ALL_KEYS = [f"{a}/CSI-{b}" for a in "ABCD" for b in "ABCD" if a != b]
NO_D_KEYS = [k for k in ALL_KEYS if "D" not in k]

GLITCH_DOM = """() => {
  const boards = [...document.querySelectorAll('.board.glitch')].map(b => b.dataset.board).sort();
  const links = [...document.querySelectorAll('#links line.glitch')].map(l => l.id).sort();
  const b = document.querySelector('.board.glitch');
  const l = document.querySelector('#links line.glitch');
  return {boards, links,
          pointer: [b && getComputedStyle(b).pointerEvents, l && getComputedStyle(l).pointerEvents],
          anim: [b && getComputedStyle(b, '::after').animationName, l && getComputedStyle(l).animationName],
          opacity: [b && getComputedStyle(b).opacity, l && getComputedStyle(l).opacity]};
}"""

# Feeds ticks every 400 ms with the given keys, like the hub would.
FEED = """keys => {
  clearInterval(window.__feed);
  const scores = Object.fromEntries(keys.map(k => [k, 0.01]));
  const tick = () => handleMsg({type: 'tick', scores, active_links: [], room_state: 'empty', ghosts: []});
  tick();
  window.__feed = setInterval(tick, 400);
}"""

SOURCE_COUNTS = """() => {
  if (!window.__counts) {
    window.__counts = {osc: 0, buf: 0};
    const o = OscillatorNode.prototype.start, s = AudioBufferSourceNode.prototype.start;
    OscillatorNode.prototype.start = function (...a) { window.__counts.osc++; return o.apply(this, a); };
    AudioBufferSourceNode.prototype.start = function (...a) { window.__counts.buf++; return s.apply(this, a); };
  }
  return {...window.__counts};
}"""


def glitch_checks(browser, base: str) -> None:
    # Board dropout glitch, Req 28.1-28.5 and 7.2.
    print("\n== board dropout glitch ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/?rec=none", wait_until="load")
    page.wait_for_timeout(800)
    for gap, want in ((2999, False), (3000, False), (3001, True)):
        got = call(page, "boardGlitched", 10000 + gap, 10000, 3000)
        check(got is want, f"boardGlitched at {gap} ms since last seen is {want}")

    page.click("#sound-btn")
    page.wait_for_timeout(400)
    page.evaluate(SOURCE_COUNTS)
    page.evaluate("handleMsg({type: 'mode', mode: 'replay', recording: 'x'})")
    page.evaluate(FEED, NO_D_KEYS)
    page.wait_for_timeout(2500)
    check(page.evaluate(GLITCH_DOM)["boards"] == [], "no glitch before 3 s without board D")
    before = page.evaluate(SOURCE_COUNTS)
    page.wait_for_timeout(1300)
    g = page.evaluate(GLITCH_DOM)
    check(g["boards"] == ["D"], f"board D glitches after 3 s unmentioned (glitched {g['boards']})")
    check(g["links"] == ["link-AD", "link-BD", "link-CD"], f"D's three links glitch ({g['links']})")
    check(g["pointer"] == ["none", "none"], f"glitch visuals are click-through ({g['pointer']})")
    check(g["anim"][0] != "none" and g["anim"][1] != "none", f"glitch is animated static ({g['anim']})")
    after = page.evaluate(SOURCE_COUNTS)
    sound = page.evaluate("soundOn()")
    check(not sound or after["buf"] - before["buf"] >= 1,
          f"static burst plays on glitch start (sound on {sound}, noise sources {after['buf'] - before['buf']})")
    check(after["osc"] == before["osc"], f"static burst starts no oscillator ({after['osc'] - before['osc']})")
    page.wait_for_timeout(1200)
    again = page.evaluate(SOURCE_COUNTS)
    check(again["buf"] == after["buf"], "static burst plays once per glitch start")

    page.evaluate(FEED, ALL_KEYS)
    page.wait_for_timeout(1000)
    check(page.evaluate(GLITCH_DOM)["boards"] == [], "glitch cleared within 1 s of D's keys returning")

    page.evaluate("setAmbienceMuted(true)")
    page.evaluate(FEED, NO_D_KEYS)
    page.wait_for_timeout(3600)
    muted = page.evaluate(SOURCE_COUNTS)
    check(page.evaluate(GLITCH_DOM)["boards"] == ["D"], "D glitches again")
    page.wait_for_timeout(200)
    check(page.evaluate(SOURCE_COUNTS)["buf"] == muted["buf"] and muted["buf"] == again["buf"],
          "no static burst while ambience is muted")
    page.evaluate("handleMsg({type: 'mode', mode: 'idle', recording: 'x'})")
    page.wait_for_timeout(600)
    check(page.evaluate(GLITCH_DOM)["boards"] == [], "no glitch in idle mode")
    page.evaluate("handleMsg({type: 'mode', mode: 'live', recording: ''})")
    page.evaluate(FEED, [])
    page.wait_for_timeout(3600)
    check(page.evaluate(GLITCH_DOM)["boards"] == [], "no glitch while scores is empty")
    page.evaluate("clearInterval(window.__feed)")
    check(not errors, f"no page errors {errors}")
    ctx.close()

    print("== glitch, fall replay with all four boards ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    page.add_init_script("""window.__glitchSeen = false;
      new MutationObserver(() => { if (document.querySelector('.glitch')) window.__glitchSeen = true; })
        .observe(document, {subtree: true, attributes: true, attributeFilter: ['class']});""")
    page.goto(f"{base}/?rec=fall&speed=6", wait_until="load")
    page.wait_for_timeout(9000)
    check(page.evaluate("currentMode") in ("replay", "idle"), "fall replay ran")
    check(not page.evaluate("window.__glitchSeen"), "no false glitch during the fall replay")
    ctx.close()

    print("== glitch, reduced motion ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{base}/?rec=none", wait_until="load")
    page.wait_for_timeout(800)
    page.evaluate("handleMsg({type: 'mode', mode: 'live', recording: ''})")
    page.evaluate(FEED, NO_D_KEYS)
    page.wait_for_timeout(3600)
    g = page.evaluate(GLITCH_DOM)
    check(g["boards"] == ["D"], f"board D still marked silent under Reduced_Motion ({g['boards']})")
    check(g["anim"] == ["none", "none"] and all(o and float(o) < 1 for o in g["opacity"]),
          f"still dimmed style, no animation (anim {g['anim']}, opacity {g['opacity']})")
    page.evaluate("clearInterval(window.__feed)")
    ctx.close()


OPENING_DOM = """() => {
  const o = document.getElementById('opening-overlay');
  const cs = getComputedStyle(o);
  let flag = null;
  try { flag = sessionStorage.getItem('gg_opening_shown'); } catch (e) { flag = 'blocked'; }
  return {shown: !o.hidden && cs.display !== 'none', z: parseInt(cs.zIndex), pointer: cs.pointerEvents,
          calibZ: parseInt(getComputedStyle(document.getElementById('calib-overlay')).zIndex),
          alertZ: parseInt(getComputedStyle(document.getElementById('alert-bar')).zIndex),
          openingShown, flag};
}"""

HIT = """id => { const r = document.getElementById(id).getBoundingClientRect();
  return document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2).id; }"""


def opening_checks(browser, base: str) -> None:
    # Opening sequence, Req 30.1-30.6 and 6.1/6.2, 7.2.
    print("\n== opening sequence ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/?rec=none", wait_until="load")
    for hs in (False, True):
        for rm in (False, True):
            for seen in (False, True):
                got = page.evaluate("f => shouldSkipOpening(f)",
                                    {"hasSpeedParam": hs, "reducedMotion": rm, "alreadyShownThisSession": seen})
                check(got is (hs or rm or seen), f"shouldSkipOpening(speed={hs}, rm={rm}, seen={seen}) is {got}")
    o = page.evaluate(OPENING_DOM)
    check(o["shown"] and o["openingShown"], "first load in a session shows the opening overlay")
    check(o["pointer"] == "none", f"opening overlay is click-through ({o['pointer']})")
    check(o["z"] < o["calibZ"] < o["alertZ"], f"opening below #calib-overlay and #alert-bar (z {o['z']})")
    check(o["flag"] == "1", "session is marked as having shown the opening")
    # messages are handled while it plays; alarm and calibration paint above it
    page.evaluate("handleMsg({type: 'tick', scores: {}, active_links: [], room_state: 'fall', ghosts: [{x: .5, y: .5}]})")
    page.evaluate("handleMsg({type: 'calibrating', secs_left: 30})")
    st = page.evaluate("""() => ({state: currentState,
      bar: document.getElementById('alert-bar').classList.contains('show'),
      calib: document.getElementById('calib-overlay').classList.contains('show'),
      shown: !document.getElementById('opening-overlay').hidden})""")
    check(st["shown"] and st["state"] == "fall" and st["bar"] and st["calib"],
          f"hub messages handled during the sequence ({st})")
    check(page.evaluate(HIT, "ack-btn") == "ack-btn", "#ack-btn on top during the sequence")
    page.evaluate("hideCalibOverlay(); handleMsg({type: 'tick', scores: {}, active_links: [], room_state: 'empty', ghosts: []})")
    page.wait_for_timeout(1900)
    check(not page.evaluate(OPENING_DOM)["shown"], "opening gone after about 1.6 s")
    page.reload(wait_until="load")
    check(not page.evaluate(OPENING_DOM)["shown"], "reload in the same session skips the opening")
    check(not errors, f"no page errors {errors}")
    ctx.close()

    print("== opening, click skips at once and still reaches the button ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    page.goto(f"{base}/?rec=none", wait_until="load")
    check(page.evaluate(OPENING_DOM)["shown"], "opening showing before the click")
    page.click("#sound-btn")
    check(not page.evaluate(OPENING_DOM)["shown"], "a click hides the opening at once")
    page.wait_for_timeout(400)
    btn = page.evaluate("document.getElementById('sound-btn').textContent")
    check("Sound on" in btn, f"same click still unlocked sound ({btn!r})")
    ctx.close()

    for label, kw, url in (("speed= param", {}, "?rec=fall&speed=6"),
                           ("reduced motion", {"reduced_motion": "reduce"}, "?rec=none")):
        print(f"== opening, {label} ==")
        ctx = browser.new_context(viewport={"width": 1280, "height": 760}, **kw)
        page = ctx.new_page()
        page.goto(f"{base}/{url}", wait_until="load")
        o = page.evaluate(OPENING_DOM)
        check(not o["shown"] and not o["openingShown"], f"opening skipped with {label}")
        ctx.close()

    print("== opening, sessionStorage blocked ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script("""Storage.prototype.getItem = () => { throw new Error('blocked'); };
                            Storage.prototype.setItem = () => { throw new Error('blocked'); };""")
    page.goto(f"{base}/?rec=none", wait_until="load")
    check(page.evaluate(OPENING_DOM)["shown"], "opening still plays when sessionStorage throws")
    check(not errors, f"no page errors with blocked sessionStorage {errors}")
    ctx.close()


def main() -> int:
    srv = tmp = None
    base = sys.argv[1] if len(sys.argv) > 1 else None
    if base is None:
        base, srv, tmp = serve_current_page()
    print("page served from", base)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            layout_smoke(browser, base)
            property_checks(browser, base)
            mood_checks(browser, base)
            eyes_checks(browser, base)
            bubble_checks(browser, base)
            candle_checks(browser, base)
            history_checks(browser, base)
            bat_checks(browser, base)
            glitch_checks(browser, base)
            seance_checks(browser, base)
            opening_checks(browser, base)
            browser.close()
    finally:
        if srv:
            srv.shutdown()
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    print(f"\nskipped {len(skipped)} propert{'y' if len(skipped) == 1 else 'ies'}")
    print("RESULT:", "all checks passed" if not problems else f"{len(problems)} problem(s): {problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

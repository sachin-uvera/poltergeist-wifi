# Design Document

## Overview

Haunted UI is a single-file visual and audio restyle of `apps/grandma-ghost/static/index.html`. No other file in the system changes: `app.py`, `core/`, `position.py`, `tombstones.py`, and `demo/demo-player.js` keep their current behavior and message contracts (Requirement 32). The only files touched are:

- `apps/grandma-ghost/static/index.html` — all new CSS and JS, inline, as today.
- A new self-hosted font file and its OFL licence file under `apps/grandma-ghost/static/` (Requirement 21).
- `apps/grandma-ghost/export_demo.py` — `build_site()` gets two more filenames in its copy list (the font and its licence file). No other change to that file.

The work ships in three reviewed phases, matching the requirements grouping:

- **Phase 1 — Atmosphere** (Req 9–14): drone, ghost trail, fog/dust, vignette, thunder/lightning on a fall, gravestone log.
- **Phase 2 — Room and controls** (Req 15–21): furniture, flickering light, spirit-box dial, exorcise ritual, ghost sound events, ambience mute, haunted title font.
- **Phase 3 — If there is time** (Req 22–30): ghost moods, eyes, speech bubble, history card, candle cursor, bats, board glitch, séance cards, opening sequence.

Ground rules (Req 1–8), layout (Req 31), and the no-change constraints (Req 32) apply to every phase and are built first, as the scaffolding the later phases plug into.

Because the page has no build step and no test runner, every new behavior that has a meaningful input space is factored into a small **pure helper function** defined near the top of the inline `<script>` block, before `connect()`. These helpers have no DOM and no Web Audio dependency, so they can be called directly from a Playwright `page.evaluate()` in a new Python check script, the same pattern the existing `_sound_check.py` and `_demo_check.py` already use. This gives the project property-based coverage of the page's logic without adding a JS test runner or any new dependency.

## Architecture

```
index.html
├── <style> (existing + new: layout, overlays, furniture, spirit-box, gravestones,
│            pentagram, fonts, reduced-motion / touch-device media queries)
└── <script>
    ├── Pure helpers (new, no DOM/audio — unit of property testing)
    │   ├── epitaphFor(event, lastGhostXY, FURNITURE, hhmm) -> {epitaph, secondary}
    │   ├── clampBand(score, maxScore) -> {width, brightness}   (spirit-box)
    │   ├── needleValue(scores, maxScore) -> number in [0,1]
    │   ├── bpmFor(score, maxScore) -> number in [50,120]
    │   ├── duckedGain(roomState, baseGain) -> number
    │   ├── ambientFreqGuard(freq) -> number (nudges away from 440/660/880)
    │   ├── flickerGate(history, now, windowMs, maxPerWindow) -> {allow, history'}
    │   ├── muteReducer(gateState, event) -> gateState'
    │   ├── boardGlitched(now, lastSeenMs, thresholdMs) -> bool
    │   └── shouldSkipOpening(flags) -> bool
    │
    ├── Existing WebSocket / state code (unchanged): connect(), handleMsg(),
    │   applyState(), setMode(), renderScores(), renderRoom(), renderEvents(),
    │   prependEvent(), showCalibOverlay(), hideCalibOverlay(), soundOn(),
    │   playAlarmSound(), stopAlarmSound(), updateSoundBtn(), updateBadge(),
    │   updateAlertBar()
    │
    └── New rendering/audio code (hooks into the above, does not replace them)
        ├── Ambient audio graph (Ambient_Gain bus, separate from siren path)
        ├── Overlay layer (fog, dust, vignette, trail, cards, bats, cursor)
        ├── Spirit-box dial renderer (replaces bar markup inside #wave-list)
        ├── Gravestone renderer (replaces plain text inside .event-item)
        ├── Furniture + pentagram SVG
        └── Opening sequence controller
```

### Why hook, not replace

`renderRoom`, `renderEvents`, `prependEvent`, `applyState`, `showCalibOverlay`/`hideCalibOverlay`, `setMode`, `soundOn`, `playAlarmSound`/`stopAlarmSound` stay as the single source of truth for state. New code wraps or calls them:

- `renderRoom` gets extra statements appended at its end (trail, furniture occupancy, mood, eyes, speech bubble) — it keeps setting `.visible`/`.down` exactly as today (Req 5.4), and the new code reads the same `ghosts`/`roomState`/`activeLinks` arguments already passed to it.
- `renderEvents`/`prependEvent` keep building a `.event-item` whose `textContent` always contains the event's `text` field (Req 5.3, Req 14.4/14.5/14.7/14.8); the gravestone look is pure CSS on `.event-item` plus small DOM changes (child spans for the carved icon, the epitaph and, for furniture falls, a secondary line) that never remove `text` from the element's text content. The epitaph substitution (Req 14.6) happens by computing the large epitaph and the secondary line with `epitaphFor()` before the element is built, never by mutating `event.text` itself or the wire message.
- `applyState` already centralizes the Alarm_State transition; the ducking call (`duckedGain`) and the thunder/bats/flash triggers are added at the point `applyState` detects entry into `fall`/`possible_fall`, alongside the existing `playAlarmSound()` call.
- `soundOn()` (the Sound_Gate) is reused unchanged as the single gate function; every new scheduling call (drone, heartbeat, footsteps, whoosh, static sweep, bells, rumble) is wrapped `if (!soundOn()) return;` at its own call site, mirroring the existing guard in `playAlarmSound()`.

## Components and Interfaces

### 1. Audio graph

```
AudioContext (audioCtx, created lazily by unlockSound() — unchanged)
│
├── Siren path (unchanged): oscillator → gain envelope → audioCtx.destination
│                            (playAlarmSound / stopAlarmSound / sirenNodes)
│
└── Ambient_Gain (new GainNode, created once, lazily, the first time any ambient
    sound is scheduled; connected straight to audioCtx.destination)
    ├── Drone (two detuned oscillators → lowpass filter → own GainNode → Ambient_Gain)
    ├── Heartbeat (two thump envelopes on a timer → GainNode → Ambient_Gain)
    ├── Footsteps (click envelopes on a timer → GainNode → Ambient_Gain)
    ├── Whoosh (noise buffer → bandpass → GainNode → Ambient_Gain)
    ├── Rumble (noise buffer → lowpass, slow decay → GainNode → Ambient_Gain, one-shot)
    ├── Static sweep (calibration) (noise buffer → bandpass, sweeping centre freq → GainNode → Ambient_Gain)
    ├── Board-glitch static (noise buffer → bandpass → GainNode → Ambient_Gain, one-shot)
    └── Calibration bells (oscillators, non-440/660/880 → GainNode → Ambient_Gain)
```

Design decisions:

- **Siren bus independence (Req 1.3, 1.6, 20.4):** the siren is never routed through `Ambient_Gain`. Muting ambience (`Ambience_Muted`) only ever touches `Ambient_Gain.gain`; `playAlarmSound`/`stopAlarmSound` are untouched, so Requirement 1.1 ("keep … unchanged") holds literally — these two functions are not edited.
- **Ducking (Req 1.3, 1.4, 9.3, 19.5):** a single function, `applyDucking(roomState)`, called from `applyState()`, sets `Ambient_Gain.gain` with `gain.gain.linearRampToValueAtTime(duckedGain(roomState, baseAmbientGain()), audioCtx.currentTime + (entering ? 0.05 : 2))`. Entering Alarm_State ramps down fast (well under the 300 ms budget that also stops the siren tails per Req 1.6); leaving it ramps back up over up to 2 s (Req 1.4). `duckedGain(roomState, baseGain)` is the pure, testable piece: it returns `baseGain * 0.05` (or less) for `fall`/`possible_fall`, and `baseGain` otherwise. The "2.5× while occupied" rule (Req 9.2) composes as `baseAmbientGain()` itself being `normalLevel * occupancyMultiplier(roomState)`, so ducking always applies on top of whatever the current base is.
- **Every scheduling call gated (Req 3.1, 1.3-class guards):** `playDrone()`, `playHeartbeatTick()`, `playFootstepTick()`, `playWhoosh()`, `playRumble()`, `playStaticSweep()`, `playBoardGlitchBurst()`, `playCalibrationBells()` each start with `if (!soundOn()) return;`, reusing the existing `soundOn()` Sound_Gate — no new gate function, no risk of divergence from the siren's own gate.
- **Frequency guard (Req 3.3, 19.6):** all ambient oscillator and filter centre frequencies are produced by a pure helper `ambientFreqGuard(freq)` that nudges any value landing within 1 Hz of 440, 660, or 880 by +2 Hz. Every call site that picks a frequency (drone detune, calibration bells, any future tonal ambient sound) passes its computed value through this guard before calling `osc.frequency.setValueAtTime(...)`. Noise-based sounds (rumble, whoosh, static sweep, board-glitch burst) have no fixed oscillator frequency at all, so they trivially satisfy Req 3.3/19.6 and — because `_sound_check.py` only counts `OscillatorNode.prototype.start` calls — adding them never inflates the tone count the check relies on (Req 13.5).
- **Noise buffer helper:** one shared helper, `makeNoiseBuffer(durationS)`, fills a mono `AudioBuffer` with white noise once and is reused (via `AudioBufferSourceNode`, which can only be started once, so each playback creates a new source node from the same buffer). Rumble, whoosh, static sweep, and board-glitch burst all build their sound by routing a fresh `AudioBufferSourceNode` from this buffer through a `BiquadFilterNode` (lowpass for rumble, bandpass for the others) into their own gain envelope.
- **Heartbeat/footsteps lifecycle (Req 19.3, 19.4):** a single `ambientTimers = { heartbeat: null, footsteps: null }` holds `setInterval` ids. `startHeartbeat()` is called when `room_state` first becomes non-`empty`; it computes the interval from `bpmFor(score, MAX_SCORE)` (recomputed on every `tick` message so the rate tracks the live score) and clears/reschedules the interval when the bpm changes by more than a small epsilon, rather than calling `setInterval` every tick. `stopHeartbeat()`/`stopFootsteps()` are called from the same `tick`/`event` handling path the moment `room_state` becomes `empty`, clearing the interval ids and nulling them — this is the "stop within 2 seconds" requirement (Req 19.4), satisfied immediately rather than on a timer, since the state transition itself is the trigger. Footsteps follow the same start/stop lifecycle, gated additionally to at most 3 per second by construction (fixed interval ≥ 334 ms, not derived from score).
- **Mute vs. first unlock (Req 20.1, 20.2, 20.5):** `#sound-btn`'s click handler calls a pure reducer, `muteReducer(state, click)`, where `state = {gateWasOnBeforeThisClick}`. If the gate was off, this click only unlocks audio (existing `unlockSound()` path) and `Ambience_Muted` is left untouched — satisfying "first click never toggles mute" without needing a separate first-click flag, because `soundOn()` reliably reports "was off" up until `unlockSound()`'s promise resolves. If the gate was already on, the click flips `Ambience_Muted` and updates the button text/tooltip (Req 20.2, 20.3). The siren path never reads `Ambience_Muted` (Req 20.4).

### 2. Layering / z-index stack

| Layer | Element(s) | z-index | pointer-events |
|---|---|---|---|
| Decor (bottom) | fog, dust, vignette, furniture, cobwebs, trail echoes, candle-cursor glow, speech bubble, séance cards, bats | 1–50 (new, scoped under `#room` or `#app` as appropriate) | `none` |
| Calibration | `#calib-overlay` (existing) | 100 (existing) | overlay intercepts clicks only while shown, as today |
| Alarm flash | `#alarm-overlay` (existing) | 200 (existing) | `none` (existing) |
| Alert bar | `#alert-bar` (existing) | 300 (existing) | normal (existing) |
| Opening sequence | new `#opening-overlay` | 400 (new, above everything so it can fully hide the page, but see skip rules) | `none`, and a capture-phase click listener skips it (Req 30.2) without blocking clicks from reaching anything beneath once it starts fading |

This satisfies Requirement 6 directly: every new Overlay gets `pointer-events: none` in its CSS rule, and nothing introduced sits at a z-index at or above 300 except the opening sequence, which only exists before first interaction and is dismissed by the same click it would otherwise intercept. The one exception the requirements carve out is the ghost sprite's click target for the history card (Req 6.3, 26.5): `.ghost` already has `pointer-events: none` inherited from being inside a decor-level stacking context region, so the design re-enables pointer events narrowly with `.ghost { pointer-events: auto; }` (ghosts are not part of the "Overlay" glossary term — they are the primary subject, not decoration) and the history card itself gets `pointer-events: auto` only while `.show`.

### 3. Grid layout (Requirement 31, Requirement 8)

```
Desktop (≥860px):
  #app { display: grid; grid-template-columns: 1fr 340px; grid-template-rows: auto 1fr; }
  header         { grid-column: 1 / -1; }
  #floor-panel   { grid-column: 1; grid-row: 2; }   /* room: ~70-75% of width */
  #wave-panel    { grid-column: 2; grid-row: 2; }   /* spirit-box, above */
  #log-panel     { grid-column: 2; grid-row: 2; }   /* tombstones, below, same column */
```

`#wave-panel` and `#log-panel` share column 2 and are stacked with `display:flex; flex-direction:column` inside a wrapper (or via `grid-template-rows` on column 2 if kept as direct grid children: `auto 1fr`), giving the Spirit_Box and Tombstones panels the same width as required (Req 17.6). The room (`#floor-panel`) spans the full row 2 height, matching Req 31.2's "full height on a 1280 px window" and "about 70–75% of the width" (340px right column out of 1280px ≈ 73% left column, inside the required 70-75% band without extra arithmetic). Header order is title → `#status-badge` → `#sound-btn` → Replay/Live toggle → `#exorcise-btn` (Req 31.3), matching the current markup order already in `index.html`. `#rec-select`/`#replay-btn` stay inside `#log-panel` (Req 31.5, already true today).

At `<860px` the existing `@media (max-width: 860px)` block (Compact_Layout) is extended, not replaced: it already collapses to one column and resizes `#room`; new rules add the same treatment for the new overlay layers (full-width, scoped under `#room` still) and keep all Spirit_Box/Tombstones text at 14px or larger (Req 7.1, 8.4, 17.1) via a `font-size: max(14px, …)` pattern on `.wave-key`, `.wave-val` (score values) and `.event-item` text. The one exception is the secondary epitaph line `.epitaph-note` (Req 14.7), which uses `font-size: max(12px, …)`. These floors apply at every viewport width, not only in the Compact_Layout, so the small text never drops below it on desktop either.

`Touch_Device` (`@media (hover: none)`) rules turn off the candle cursor and mouse-following eyes (Req 8.3, 23.1, 25.1) by scoping those features' activating JS behind `window.matchMedia('(hover: hover)').matches`, checked once at load (device capability does not change at runtime on these form factors, so no listener is needed) and CSS-guarded as a defense in depth (`@media (hover: none) { .eyes, .candle-glow { display: none !important; } }`).

`Reduced_Motion` (`prefers-reduced-motion: reduce`) is checked once into a module-level `const REDUCED_MOTION = matchMedia('(prefers-reduced-motion: reduce)').matches;` and both gates CSS (via a `reduced-motion` class added to `<body>` when true, so stylesheets can select `body.reduced-motion .fog { animation: none; }` etc.) and JS branches (skip flicker scheduling, skip bats, skip opening sequence, still-star pentagram, no candle-cursor motion beyond the static glow already gated by touch).

### 4. Furniture (Requirement 15)

```js
// Room coordinates (0..1), same space as ghosts[i].x/y. Uses the same toPct()
// mapping already defined for boards, so a ghost at a zone's centre sits on it.
const FURNITURE = {
  bed:    { x: 0.08, y: 0.70, w: 0.30, h: 0.22 },
  chair:  { x: 0.80, y: 0.75, w: 0.14, h: 0.18 },
  window: { x: 0.40, y: 0.04, w: 0.20, h: 0.10 },
};
```

`drawFurniture()` runs once at startup (like the existing `buildRoom()` IIFE for boards/links), creating one SVG `<rect>`/path per zone using `toPct(zone.x)`, `toPct(zone.y)`, scaled width/height through the same percent mapping, placed in an SVG layer inserted below `#links` in DOM order (so links/boards/ghosts paint over it — Req 15.5). Cobwebs are two small fixed SVG paths pinned to the top corners of `#room` that avoid the board markers' corner positions (Req 15.4) by inset from the exact corner. Because `drawFurniture()` reads percentages from the same `toPct()` function used by `renderRoom()` for ghost placement, resizing `#room` keeps both in alignment automatically (Req 15.6) — no separate resize listener is needed beyond the one (if any) already used for board placement.

`epitaphFor(event, lastGhostXY, FURNITURE, hhmm)` (pure helper, Req 14.6/14.7/14.8). It returns `{epitaph, secondary}`: `epitaph` is the large line, `secondary` is the smaller line or `null`.

```js
function zoneNameAt(xy, furniture) {
  if (!xy) return null;
  for (const [name, z] of Object.entries(furniture)) {
    if (xy.x >= z.x && xy.x <= z.x + z.w && xy.y >= z.y && xy.y <= z.y + z.h) return name;
  }
  return null;
}
function epitaphFor(event, lastGhostXY, furniture, hhmm) {
  if (event.kind !== "fall" && event.kind !== "possible_fall") return { epitaph: event.text, secondary: null };
  const zone = zoneNameAt(lastGhostXY, furniture);
  return zone
    ? { epitaph: `Fell near the ${zone}, ${hhmm}`, secondary: event.text }   // 14.6 + 14.7
    : { epitaph: event.text, secondary: null };                             // 14.8
}
```

This keeps the wire event's `text` field untouched (Requirement 32.2/32.3 — no new data is sent anywhere, this is purely a display-time string). `hhmm` is computed from the browser's clock at render time, matching how `tombstones.describe()` already leaves time formatting to the caller. In every branch the event `text` is present in the result, either as the epitaph or as the secondary line, so the gravestone's text content always contains it (Req 5.3, 14.7).

### 5. Spirit-box dial (Requirement 17)

`.wave-row` markup changes from a bar to a dial-styled row, but keeps one row per link and the score text:

```html
<div class="wave-row" id="wave-row-A/CSI-B">
  <span class="wave-key">A/CSI-B</span>
  <div class="wave-band-wrap"><div class="wave-band" id="wave-A/CSI-B"></div></div>
  <span class="wave-val" id="waveval-A/CSI-B">0.0000</span>
</div>
```

`.wave-band` keeps the existing ids (`wave-<key>`, `waveval-<key>`) so `renderWaveBars()` keeps writing `style.width` and `textContent` exactly as today; only the CSS (gradient glow, glass/needle chrome) and the width→glow mapping change. The pure mapping:

```js
function clampBand(score, maxScore) {
  const ratio = Math.max(0, Math.min(1, (Number.isFinite(score) ? score : 0) / maxScore));
  return { width: ratio, brightness: ratio };   // both already normalized 0..1
}
function needleValue(scores, maxScore) {
  const vals = Object.values(scores).filter(Number.isFinite);
  if (vals.length === 0) return 0;
  const m = Math.max(...vals);
  return Math.max(0, Math.min(1, m / maxScore));
}
```

A single `<div id="spirit-needle">` sits above the rows; its CSS `left`/`rotate` is driven by `needleValue(scores, MAX_SCORE)` with a CSS `transition: left 300ms` (or longer) satisfying the sweep-speed floor (Req 17.5). `active_links` membership still drives the `active` class → green glow exactly as the current `renderWaveBars(scores, activeSet)` call does (Req 17.4), since that function and its call sites are unchanged.

### 6. Gravestone log (Requirement 14)

```html
<div class="event-item fall">
  <span class="rip">RIP</span>
  <span class="epitaph">💀 Fall detected near B/CSI-D, 14:02</span>
</div>

<!-- fall inside a FURNITURE zone (Req 14.6, 14.7) -->
<div class="event-item fall">
  <span class="rip">RIP</span>
  <span class="epitaph">Fell near the bed, 14:02</span>
  <span class="epitaph-note">💀 Fall detected near B/CSI-D, 14:02</span>
</div>
```

`makeEventEl(e)` replaces the single `div.textContent = e.text` assignment with child spans built from `epitaphFor()`: `.rip` (carved icon), `.epitaph` (large line), and `.epitaph-note` only when `secondary` is non-null. The element's aggregate `textContent` is the concatenation of the child text nodes, so it always contains `e.text` (Req 5.3, 14.7, 14.8): as the epitaph when no zone applies, as the `.epitaph-note` when the furniture wording is the large epitaph. `_demo_check.py`/`_two_check.py` assert on `.event-item` text content by substring, so they keep passing.

`.epitaph-note` is styled smaller than `.epitaph` but never below `font-size: max(12px, …)` (Req 14.7; the only text on the page allowed under 14px, per Req 7.1, 8.4), and uses a text colour with at least 4.5:1 contrast against the stone gradient (Req 14.9, 7.4). The stone gradient's lightest stop is the value used for the contrast check, since the text sits on that gradient and not on a flat colour. `div.className` keeps `"event-item " + (e.kind || "")`, so the existing `.fall`/`.possible_fall` (red crack), `.inactive` (amber glow) CSS selectors from Req 14.2/14.3 apply unchanged structurally — only the gravestone shape, gradient, and crack/glow decoration are new CSS.

### 7. Calibration pentagram (Requirement 18)

`showCalibOverlay(secsLeft)` gains one extra line that updates an SVG `<path>`'s `stroke-dashoffset` as a function of elapsed/total countdown time (`baseline_secs`, read once from the first `calibrating` message's implied total, or tracked as `calibStart`/`calibTotal` module state set when the overlay first opens). `hideCalibOverlay()` is unchanged in signature; a `calibrated` handler branch (already present as `msg.type === "calibrated"`) adds the bell-tone playback (`playCalibrationBells()`, gated by `soundOn()`), then calls the existing `hideCalibOverlay()`. The static sweep starts when the overlay opens and is stopped either by `hideCalibOverlay()` normally completing or — per Req 18.5 — by any path that hides the overlay early, by having `hideCalibOverlay()` itself call `stopStaticSweep()` unconditionally before clearing the `show` class, so every hide path (early or on schedule) stops the sweep within the same function call. Under Reduced_Motion the star's `stroke-dashoffset` is still updated, but in discrete per-second steps driven by the same countdown tick rather than a continuous CSS transition (Req 18.6).

### 8. Opening sequence (Requirement 30)

```js
function shouldSkipOpening({ hasSpeedParam, reducedMotion, alreadyShownThisSession }) {
  return hasSpeedParam || reducedMotion || alreadyShownThisSession;
}
```

Computed once at load from `new URLSearchParams(location.search).has("speed")`, `REDUCED_MOTION`, and `sessionStorage.getItem("gg_opening_shown")`. If skipped, `#opening-overlay` is never shown and `sessionStorage` is still marked (so a later reload in the same tab/session also skips — Req 30.5 — consistently, whether or not the first load actually played the sequence). If not skipped, the overlay shows ~1s of CSS static noise then fades; a capture-phase `click` listener (reusing the same capture-phase pattern as `unlockSound`) immediately hides the overlay and marks `sessionStorage` on any click during the sequence (Req 30.2). Because the overlay is `pointer-events: none` and sits only visually on top, WebSocket/demo-player messages arriving during the sequence still reach `handleMsg()` and update state normally underneath it (Req 30.6) — the overlay never gates message handling, it only gates its own visibility.

### 9. Single-script-marker constraint (Requirement 4.2)

All new JS is added either before the existing `<script>\n// ── WebSocket connection` line (pure helpers, `FURNITURE`, `REDUCED_MOTION`, audio-graph setup functions — none of which need to run before the marker, but are declared there so later code can reference them) or appended within the same script block after the existing code (new call sites inside `handleMsg`/`renderRoom`/`applyState`, new DOM listeners). No second `<script>` tag is introduced in `index.html` itself, preserving `export_demo.py`'s `assert page.count(marker) == 1` and its marker-based injection of `demo-player.js` (Req 4.2, 4.5, 4.6, 32.1).

## Data Models

No new network messages, no new server-side data, no new persisted data beyond `sessionStorage` for the opening-sequence flag (client-only, per Req 32.2/32.3). The only "models" introduced are in-memory JS structures scoped to `index.html`:

```js
// Static configuration (declared once, near FURNITURE)
const FURNITURE = { bed: {x,y,w,h}, chair: {x,y,w,h}, window: {x,y,w,h} };
const MAX_SCORE = 0.35;              // already exists, reused for the dial and heartbeat
const AMBIENT_FREQ_FORBIDDEN = [440, 660, 880];

// Runtime state (module-level, alongside existing currentState/currentMode/etc.)
let ambientGainNode = null;          // created lazily
let ambienceMuted = false;
let ambientTimers = { heartbeat: null, footsteps: null };
let trailEchoes = [];                // [{x, y, el, bornAt}] per ghost slot
let flickerHistory = [];             // timestamps, for flickerGate()
let lastGhostXY = [null, null];      // last known position per ghost slot, for epitaphFor()
let openingShown = false;
```

These are page-local view/audio state, not business data, so they carry no correctness requirement beyond what each pure helper already specifies in its signature.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Because the page has no JS test runner and the project adds no new dependency, every property below is implemented as a **pure, dependency-free JS function** reachable from the inline `<script>`, and exercised by a new Playwright-driven check script, `apps/grandma-ghost/_haunted_check.py` (run with `uv run --with playwright python apps/grandma-ghost/_haunted_check.py`, matching the existing `_sound_check.py`/`_demo_check.py` pattern). The script loads the page once, then for each property generates ≥100 random inputs in Python, passes them into `page.evaluate()` to call the named JS function directly, and asserts the stated invariant on the result — no headless-DOM audio playback is required since the properties are on the pure helpers, not on real oscillators.

### Property 1: Ambient ducking never exceeds 5% in an alarm

*For any* room state and any positive base ambient gain, `duckedGain(roomState, baseGain)` returns a value no greater than `0.05 * baseGain` when `roomState` is `"fall"` or `"possible_fall"`, and returns exactly `baseGain` for every other room state.

**Validates: Requirements 1.3**

### Property 2: Occupancy raises the ambient base level within bounds

*For any* non-`"empty"` room state, the drone's base-gain multiplier computed for that state is between 1.5 and 2.5 inclusive; for `"empty"` it is 1.0.

**Validates: Requirements 9.2**

### Property 3: Ambient frequencies never land on a siren/confirmation frequency

*For any* finite number passed through `ambientFreqGuard(freq)`, the returned value is never exactly 440, 660, or 880.

**Validates: Requirements 3.3, 19.6**

### Property 4: Score-to-dial mapping always clamps to [0,1] and is never NaN

*For any* finite or non-finite score value and any positive `maxScore`, `clampBand(score, maxScore)` returns `{width, brightness}` values that are both finite numbers within `[0, 1]`.

**Validates: Requirements 17.2, 17.3**

### Property 5: Needle position clamps to [0,1] and rests at the left end when all scores are zero

*For any* non-empty map of link scores (including negative noise or values above `MAX_SCORE`) and any positive `maxScore`, `needleValue(scores, maxScore)` returns a finite number within `[0, 1]`; when every score in the map is `0`, the returned value is `0`.

**Validates: Requirements 17.2, 17.7**

### Property 6: Heartbeat BPM is monotonic in score and clamps to [50, 120]

*For any* two scores `s1 <= s2` and any positive `maxScore`, `bpmFor(s1, maxScore) <= bpmFor(s2, maxScore)`, and for any score (including negative or far above `maxScore`) the result is always within `[50, 120]`.

**Validates: Requirements 19.3**

### Property 7: The flicker rate limiter never allows more than 3 accepted flickers per second

*For any* sequence of attempted-flicker timestamps (random, including bursts and timestamps out of order within small jitter), replaying them through `flickerGate()` in order never accepts more than 3 flickers within any 1-second sliding window of the replayed timestamps.

**Validates: Requirements 16.3, 7.3, 12.2**

### Property 8: Gravestone text always contains the event text, and furniture wording appears only for falls inside a zone

*For any* event (any kind, any `text`), any ghost position (including `null`) and any FURNITURE layout, the gravestone text built from `epitaphFor(event, xy, furniture, hhmm)` (carved label + `epitaph` + `secondary`) contains `event.text`. Furthermore, the `epitaph` is `"Fell near the <zone>, <hhmm>"` with `secondary` equal to `event.text` if and only if the event's kind is `"fall"` or `"possible_fall"` and `xy` lies within a zone rectangle; in every other case the `epitaph` equals `event.text` and `secondary` is `null`, and the gravestone text does not contain the string `"Fell near the"` unless the event's own `text` does.

**Validates: Requirements 5.3, 14.6, 14.7, 14.8**

### Property 9: The mute reducer never flips ambience on the click that first unlocks sound

*For any* sequence of simulated clicks on `#sound-btn` starting from a locked audio context, the first click in the sequence that transitions the gate from locked to unlocked leaves `Ambience_Muted` unchanged; only clicks that occur while the gate is already unlocked toggle `Ambience_Muted`.

**Validates: Requirements 20.1, 20.5**

### Reflection on property redundancy

`flickerGate()` (Property 7) is deliberately written once and reused for the room-light flicker (Req 16.3), the vignette's own change-rate cap (Req 12.2, "no more than 3 changes per second"), and the lightning/flicker global cap (Req 7.3), rather than writing three near-identical limiter properties — the same sliding-window invariant covers all three call sites, so Property 7 is stated generically over "accepted events" rather than tied to one visual effect. Properties 4 and 5 are kept separate (not merged) because they validate two different pure functions with different domains (per-link band vs. cross-link needle) even though both enforce a `[0,1]` clamp; collapsing them would hide that `needleValue` additionally has a required zero-input behavior (Req 17.7) that `clampBand` does not. Property 8 subsumes what would otherwise be three properties ("inside a zone produces the zone epitaph", "outside every zone leaves text unchanged", and "the event text is always present") by stating them together, since they are the exhaustive cases of the one function and the always-present invariant holds in both branches.

## Error Handling

- **Font fails to load (Req 21.4):** the title's CSS `font-family` list always has a system fallback after the custom font (`font-family: "Creepster", "Segoe UI", system-ui, sans-serif`), so a failed `@font-face` load (blocked font, missing file, exporter copy step not yet run) degrades to the existing system font automatically via normal CSS fallback — no JS error handling needed, and no layout break since the fallback is the font already in use today.
- **Web Audio unavailable or throws:** every new audio-scheduling function follows the existing `try { ... } catch (err) { console.warn("Audio:", err); }` pattern already used by `unlockSound()`/`playAlarmSound()`, so a failure in any ambient sound (e.g., `AudioContext` construction fails, a `BiquadFilterNode` parameter throws) degrades to silence for that effect without breaking the siren, the WebSocket handling, or any visual effect.
- **Missing or malformed event fields (Req 14.4):** `epitaphFor`/`makeEventEl` only ever read `icon`, `text`, `kind`, `state`, `note` from an event object (per the glossary constraint that exporter-built events have no `label`); any other/missing field is simply not read, so no defensive code is needed beyond continuing to default `e.kind` to `""` the way `makeEventEl` already does (`e.kind || ""`).
- **FURNITURE lookup with a null/undefined ghost position:** `zoneNameAt` returns `null` for a `null`/`undefined` `xy` (e.g., before any ghost has ever appeared), so `epitaphFor` always falls back to the untouched event text rather than throwing.
- **Reduced-motion / touch detection unsupported by the browser:** `matchMedia` queries default to `.matches === false` on any browser that does not recognize the media feature, which is the safe default (full motion, mouse-following enabled) and matches current behavior for those visitors — no feature is silently disabled for everyone due to a detection failure.
- **sessionStorage unavailable (private browsing restrictions in some browsers):** the opening-sequence flag read/write is wrapped in `try/catch`; a failure to persist simply means the sequence may replay on the next reload in that same restrictive session, which is a cosmetic repeat, not a functional break, and `shouldSkipOpening` still honors `hasSpeedParam`/`reducedMotion` regardless.
- **Oscillator/AudioBufferSource double-start:** noise sources are always constructed fresh per playback from the shared buffer (Web Audio forbids starting a source node twice), so no "already started" exception path is reachable; the pattern mirrors `playAlarmSound()`'s existing habit of calling `stopAlarmSound()` (which safely no-ops via its own `try { o.stop(); } catch {}`) before creating new nodes.

## Testing Strategy

**Unit/property tests (`apps/grandma-ghost/_haunted_check.py`, new, Playwright + `uv`, no new dependency):**

- One property-based check per Correctness Property above (Properties 1–9), each run with a minimum of 100 randomized inputs generated in Python and passed into the page's pure helper functions via `page.evaluate()`.
- Each check is tagged in its source comment as **Feature: haunted-ui, Property N: <property text>**, matching the existing tagging convention used for traceability.
- Edge-case/example coverage added to the same or a sibling script for behaviors identified in prework as EXAMPLE/EDGE_CASE rather than PROPERTY:
  - `boardGlitched(now, lastSeenMs, 3000)` at exactly `now - lastSeenMs == 3000`, `2999`, and `3001` (Req 28.1 boundary).
  - `shouldSkipOpening()` over the 8 boolean combinations of its three flags (Req 30.2–30.5).
  - Gravestone class/decoration for the finite enum of kinds: `fall`, `possible_fall`, `inactive`, and one other kind (Req 14.2, 14.3).
  - On a real `.event-item` built by `makeEventEl`, with a fall at a position inside the bed zone: the `.epitaph` reads "Fell near the bed, <HH:MM>", `.epitaph-note` holds the original `text`, the item's `textContent` contains the `text`, and the computed `font-size` of `.epitaph-note` is at least 12 px (Req 14.6, 14.7). Contrast of `.epitaph-note` against the stone gradient is checked at 4.5:1 or better with a computed-colour check (Req 14.9).
  - Font-size sweep (Req 7.1, 8.4, 17.1), run at 1280 px and at a phone viewport: walk every visible text node's parent element and assert its computed `font-size` is at least 14 px, with the single exception of `.epitaph-note`, which must be at least 12 px. This covers `.wave-key`, `.wave-val` and `.event-item` text explicitly.
  - Séance card text for the finite set of `(mode, prevState, newState)` transitions named in Req 29.1–29.3, including the `mode === "live"` case showing no card (Req 29.6).

**Browser/integration tests (existing scripts, extended, still run via `uv run --with playwright python apps/grandma-ghost/<script>.py`):**

- `_demo_check.py`: extended assertions that the new layout (`grid-template-columns: 1fr 340px`), the gravestone log, and the spirit-box dial render with no console errors and no sideways scroll on phone, after each phase.
- `_sound_check.py`: re-run unmodified after every phase as the regression gate for Requirement 1 and Requirement 3 (Sound_Gate timing); its oscillator-start counting method is reused as the template for any new audio-timing check rather than duplicated.
- `_ack_check.py`, `_ws_check.py`: re-run unmodified after every phase per Requirement 32.5, since neither the WebSocket payload nor the acknowledge flow changes.
- New targeted checks added alongside `_haunted_check.py`'s property section for behaviors that need a real browser frame and timing (not pure functions): Alarm-state ducking actually ramping `Ambient_Gain.gain` within the page (Req 1.4), the pentagram `stroke-dashoffset` advancing with the countdown (Req 18.1), Reduced_Motion CSS class application (Req 7.2, 7.5), and Touch_Device feature suppression (Req 8.3) via Playwright's device/`reducedMotion` emulation (`page.emulate_media(reduced_motion="reduce")`, `has_touch=True` contexts).

**Manual/visual review (per phase, as today):** each phase ends with the existing phase-review checkpoint; the user visually reviews the rendered page (desktop and phone viewport) before the next phase starts, since overall "haunting" look and feel is explicitly out of scope for automated testing (Req 7's accessibility *mechanics* are tested; its *aesthetic* is reviewed by eye).

**Why no property-based testing library is introduced:** the project's existing PBT usage (`core/tests/test_pipeline_pbt.py`) is Python/Hypothesis against `core/`, which this feature does not touch. Adding a JS PBT library (e.g., fast-check) would violate Requirement 4.3 ("no npm … dependency") since the page has no build step to bundle one in anyway. Driving randomized inputs from the existing Python/Playwright toolchain against pure JS helper functions reached via `page.evaluate()` satisfies the same "≥100 iterations, property per design doc" testing-strategy requirement without adding anything to the shipped page.

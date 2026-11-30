# Design: Haunted 3D room

## Overview

```mermaid
flowchart LR
  Hub[app.py hub / live boards] -->|tick, event| Page
  Demo[demo-player.js / site/data] -->|same messages| Page
  Page[index.html handleMsg] --> State[scores, ghosts, room_state]
  State --> Mode{WebGL + three.js?}
  Mode -->|no or ?view=2d| Room2D[existing 2D room]
  Mode -->|yes| Scene3D[3D: waves + bumps + particle ghosts + camera]
  State --> Mirror[#ghost-0/1 hidden class mirrors] --> Checks
```

No message, endpoint or data file changes. The live hub and the hosted demo already send the page the same messages, so one implementation serves both.

## Loading three.js

- `static/three.module.js` and `static/three.core.js` come from the npm package `three@0.187.0` (r187, MIT). The tarball's sha512 was checked against the npm registry. r187 no longer ships `.min.js` builds, so the official unminified files are vendored (about 416 KB gzipped together). The module imports `./three.core.js`.
- The main (classic) script loads it with a dynamic `import("./three.module.js")`. This replaces the `<script type="module">` of the agreed plan: `?view=2d` then never downloads it, and a failed load is a rejected promise, so the page falls back at once instead of waiting. A relative import works at `/` and under `/poltergeist-wifi/`.
- The view is decided at load: `view=2d` in the URL → View_2D. Otherwise the page tests for WebGL; if available it adds `body.view-3d-pending`, which hides the 2D room's drawn parts, and imports three.js with a 3 s limit. On success it starts the scene and sets `body.view-3d`; on timeout or error it removes the pending class and stays in View_2D.

## Serving

- `app.py`: `_STATIC_FILES` maps a request path to `(file name, MIME type)`. Only those names are served. This also fixes the title font, which the hub did not serve before.
- `export_demo.py` `build_site()`: copies `three.module.js`, `three.core.js` and `three-LICENSE.txt`.

## Scene

- One `WebGLRenderer` canvas, `#room3d`, inside `#room`, under the DOM overlays (fog, vignette, lightning, bats, speech bubble, séance and history cards, alert bar). Pixel ratio `min(devicePixelRatio, 2)`. Rendering stops while `document.hidden`.
- Room_Coordinates map to the floor: x → world x, y → world z, centred, with the same 12% margin the 2D view uses, so boards sit at the room corners and furniture zones line up.
- Boards: small emissive boxes on thin posts, with a soft point of light.

## Pure helpers (top level, no DOM or WebGL)

| Helper | Returns |
|---|---|
| `flowDirection(key)` | `{from, to}`; `X/CSI-Y` → from Y to X; null for an unknown key |
| `strandLevel(score)` | brightness and speed factor in 0..1 from `score / MAX_SCORE` |
| `restingLevel(history)` | low percentile (20th) of the recent scores, 0 for no history |
| `projectOnLine(p, a, b)` | `{t, dist}`, `t` clamped to 0..1 |
| `bumpAt(t, t0, excess, dist, phase)` | displacement, 0 for no excess, peak at `t0`, capped |
| `cameraPose(timeMs, dragYaw, idleMs, reducedMotion)` | `{yaw, pitch}` within limits |

They are tested through `page.evaluate` with at least 100 generated inputs each.

## Ghost mirrors

`renderRoom()` keeps updating `#ghost-0` and `#ghost-1` (`visible`, `down`, mood classes, position). In View_3D they are transparent, so the existing checks and the history-card click keep working; the 3D ghosts read the same state.

## Risks

- Headless Edge may need software WebGL (`--use-angle=swiftshader --enable-unsafe-swiftshader`), which is slow; frame rate is measured only where meaningful.
- Phones may need fewer strands and points.

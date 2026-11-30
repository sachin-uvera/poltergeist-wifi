# Requirements Document: Haunted 3D room

## Introduction

Haunted 3D replaces the 2D "Haunted floor plan" of the Grandma Ghost page (`apps/grandma-ghost/static/index.html`) with a 3D room. Each board pair becomes a bundle of thin dotted wave strands that flow in both directions, a person's disturbance shows as a bump on the waves, and a procedural particle ghost moves through the room. The same page is served by the hub and, through `export_demo.py`, by the hosted GitHub Pages demo, so both get the 3D room.

> **How this spec was written.** The design was agreed in Kiro chat on Nov 27 (three decisions from the user: vendor three.js, a procedural particle ghost, a fixed cinematic camera with drag), then recorded here before implementation started.

This spec builds on `.kiro/specs/haunted-ui/requirements.md`. Its ground rules (Requirements 1 to 8 and 32) still apply, with two amendments:

- **Amends haunted-ui Req 4.3:** one vendored library is allowed, three.js r187 (MIT), self-hosted from `static/` with its licence file. Still no CDN, npm or build step.
- **Amends haunted-ui Req 32.1:** `app.py` may change in one way only, a fixed whitelist of static files it serves (three.js, its licence, and the existing title font and its licence, which the hub did not serve).

## Glossary

- **Page, Hub, Demo_Player, Exporter, Link, Room_Coordinates, FURNITURE, Alarm_State, Reduced_Motion**: as in the haunted-ui glossary.
- **View_3D**: the page is drawing the room with WebGL and three.js.
- **View_2D**: the existing 2D room from haunted-ui.
- **Strand**: one thin dotted line between two boards. A Link direction has 3 to 5 Strands.
- **Flow direction**: for the Link key `X/CSI-Y` (board X heard board Y), dots travel from Y to X.
- **Resting level**: a page-side estimate of a Link's score when nothing moves, a low percentile of its recent scores.
- **Excess**: a Link's score minus its resting level, never below 0.
- **Bump**: the displacement of a Strand near a ghost, driven by the Excess.

## Requirements

### Requirement 1: Choosing 3D or 2D

1. THE Page SHALL use View_3D when WebGL is available, three.js loads within 3 seconds, and the URL has no `view=2d` parameter.
2. OTHERWISE THE Page SHALL show View_2D exactly as before.
3. THE Page SHALL load three.js from a relative path (`./three.module.js`), so it works at `/` on the Hub and under `/poltergeist-wifi/` on GitHub Pages.
4. THE Page SHALL keep the line `<script>\n// ── WebSocket connection` exactly once.

### Requirement 2: Serving the files

1. THE Hub SHALL serve `three.module.js` and `three.core.js` as `text/javascript`, `three-LICENSE.txt` and `OFL.txt` as `text/plain`, and `Creepster-Regular.ttf` as `font/ttf`, from a fixed whitelist, never from a path in the request.
2. THE Exporter SHALL copy the three.js files and their licence into `site/`.
3. THE hosted `site/` page SHALL load with no failed request.

### Requirement 3: The 3D room

1. THE Page SHALL draw a dark floor, low walls, fog near the floor, and the furniture zones from `FURNITURE` as faint boxes, with moonlight through the window.
2. THE Page SHALL draw the four boards as small glowing boxes on posts at A top-left, B top-right, D bottom-left, C bottom-right, matching `BOARD_XY` and `BOARDS` in `position.py`.
3. THE Page SHALL map Room_Coordinates x and y (0 to 1) onto the floor plane.

### Requirement 4: Camera

1. THE Page SHALL view the room from a fixed cinematic angle about 35 degrees above the floor, with a slow idle sway.
2. THE user SHALL be able to drag (mouse or touch) to rotate the view, within set limits.
3. WHEN the user has not dragged for 5 seconds, THE Page SHALL ease the camera back to the fixed angle.
4. WHILE Reduced_Motion is active, THE Page SHALL not sway the camera.

### Requirement 5: Wave strands

1. THE Page SHALL draw each Link direction as 3 to 5 thin dotted Strands between its two boards.
2. THE dots SHALL flow in the Link's flow direction, at a speed and brightness set by that key's score, using `MAX_SCORE = 0.35` and clamped to 0 to 1.
3. WHILE a key is in `active_links`, THE Page SHALL make its Strands glow.
4. WHILE a Link's score is low, THE Page SHALL still show a faint shimmer.
5. WHILE Reduced_Motion is active, THE dots SHALL not flow.

### Requirement 6: Disturbance bump

1. ON every Strand, THE Page SHALL displace points by `A · exp(-((t − t0) / 0.08)²) · (1 + 0.3 · sin(ripple))`, where `t` is the position along the Strand (0 to 1) and `t0` is the ghost's projection onto the Link, clamped to 0 to 1.
2. `A` SHALL grow with the Excess, shrink with the ghost's distance from the Link, and never exceed a height cap.
3. THE Page SHALL estimate the resting level per Link from about the last 30 ticks, with no change to the messages.
4. Bumps from two ghosts SHALL add.
5. WHILE the Page is in Alarm_State, THE ripple SHALL freeze and the bump SHALL turn red.
6. WHILE Reduced_Motion is active, THE bump SHALL show without ripple.

### Requirement 7: Ghost figure

> Changed Nov 27 at the user's request: the user supplied a reference image of a human figure made of soft heat-coloured blobs (red head, orange/green shoulders and arms, cyan hips, blue feet), replacing the hooded-robe particle ghost. It was also built ahead of Tasks 2 to 4. The figure is illustration only: the boards give one position per person, not a pose.

1. THE Page SHALL draw each ghost as a human figure of about 16 soft glowing blobs in heat colours, about 3 world units tall, made in code with no model or image file.
2. THE ghost SHALL float, sway, glide to its position from the tick, and leave a fading trail.
3. THE ghost SHALL be cyan when calm, purple when moving fast (from the existing mood state), and lie down red in Alarm_State.
4. THE ghost SHALL fade out when the room is empty. Up to two ghosts.
5. THE Page SHALL keep `#ghost-0` and `#ghost-1` in the page with their `visible` and `down` classes updated as now, so the existing checks keep working.

### Requirement 8: Ground rules kept

1. THE alarm, Siren, Acknowledge, Restart and sound gating SHALL behave as in haunted-ui Requirements 1 to 3.
2. Overlays SHALL stay click-through and below `#alert-bar`. The 3D canvas is not an overlay: it is the room itself at the bottom layer of `#room`, under every overlay, and takes pointer events for dragging (Requirement 4.2). `_haunted_check.py` exempts it, as it exempts the boards.
3. Phones SHALL get one column with no sideways scrolling at 390 px.
4. THE Page SHALL keep every id in haunted-ui Requirement 5.1.
5. THE Page SHALL not change `core/`, `position.py`, `tombstones.py`, `demo/demo-player.js`, or the WebSocket and HTTP message formats.
6. THE Page SHALL never send or show raw CSI.

### Requirement 9: Performance

1. THE Page SHALL aim for 60 frames per second on a desktop and at least 30 on a mid-range phone.
2. THE Page SHALL cap the pixel ratio at 2 and pause rendering while the tab is hidden.

### Requirement 10: Checks

1. A new `_3d_check.py` (Playwright with the installed Edge) SHALL check the 3D canvas, the `view=2d` fallback, the served file types, the hosted `site/`, ghost counts and frame rendering.
2. Pure helpers (`flowDirection`, `restingLevel`, `projectOnLine`, `bumpAt`, `cameraPose`, strand brightness and speed) SHALL be top-level functions with no DOM or WebGL use, and SHALL be tested with at least 100 inputs each through `page.evaluate`.
3. THE existing checks (`_demo_check`, `_sound_check`, `_ack_check`, `_ws_check`, `_haunted_check`) SHALL keep passing.

## Amendment, Nov 30, 2026: UI pass (user request)
The user asked for ten UI changes with "all other functions untouched". These replace Requirement 7's heat-blob figure and Requirement 5's strands with flowing dots (now one thread per pair, 11.1). Requirement 6 (disturbance bumps) is dropped: the threads' ripple and the wisp's glow show the disturbance. Requirement 4 (camera sway and drag) is not built; the camera is fixed. They also amend haunted-ui Req 14.1 (RIP), Req 17.3 (four decimals) and Req 31.3 (header order).
### Requirement 11: UI pass
1. THE 3D room SHALL draw one ghostly thread per board pair (A↔B, A↔C, …). A calm thread SHALL glow faintly; a disturbed one SHALL brighten, ripple (no ripple under Reduced_Motion) and drive a low hum (about 98 Hz on Ambient_Gain, silent when calm, off when empty, muted or in an alarm).
2. THE person SHALL be drawn as a wisp: a translucent pale cyan-white glow with a tail and trailing particles at the detected position. Its outer glow SHALL grow as `wispUncertainty()` rises. The `GG_3D.ghosts()` contract stays.
3. ON a fall the wisp SHALL drop to the floor and turn red, the hanging lamp SHALL flicker (flickerGate, at most 3 per second, none under Reduced_Motion), the red vignette SHALL pulse with cracked-glass edges, the drone SHALL cut to silence within 0.1 s, and the alert bar SHALL read "Ba has fallen · M:SS ago" ("may have fallen" for a possible fall) with a large "I'm on my way" button (`#ack-btn`). The siren is unchanged.
4. Routine tombstones SHALL engrave only the time (no "RIP"); falls SHALL get their own cracked, glowing stone. The event text stays in the stone's text (link keys shown as "link A↔B").
5. THE motion panel SHALL show the 3 strongest links as "Link A↔B" with a word (calm / stirring / disturbed) and a live waveform; the full list (12 `.wave-row`, dial) SHALL sit behind a "Spirit box" toggle and show words, not numbers.
6. THE atmosphere SHALL add thin floor fog, a moonlight beam with motes and a pane-shaped patch on the floor, brighter furniture and a lamp that sways with motion. The moon disc SHALL be removed.
7. THE replay picker SHALL show labels like "Empty room · 25 Nov, 11:31 am" (`recordingLabel()`; file stamps are UTC, shown in IST).
8. THE header SHALL show "Ba's room" and the hub's family-alert state ("Family alert: on (Telegram)" from the additive `family_alert` snapshot field; "off in recorded demo" on the hosted demo).
9. THE room SHALL show a large state word: EMPTY / STIRRING / PRESENT / STILL / FALLEN.
10. THE calibration overlay SHALL light four candles one by one as the 60 s fills.

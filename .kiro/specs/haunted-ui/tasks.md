# Implementation Plan: Haunted UI

## Overview

All work happens in `apps/grandma-ghost/static/index.html` (inline CSS and JS), plus a font file and licence under `static/` and a two-name change to `build_site()` in `export_demo.py`. Nothing else is edited (Req 32.1).

The plan follows the three phases from the requirements. A foundation task comes first. It sets up the layout, the overlay stack, the pure helpers, the `_haunted_check.py` harness and the Ambient_Gain bus. Each phase ends with a checkpoint that runs every check script and the exporter, then stops so the user can review before the next phase starts.

Implementation language: JavaScript (inline in `index.html`) for the page, Python with Playwright via `uv` for checks. No new dependency is added (Req 4.3).

Check commands used by every checkpoint, run from the repo root:

- `uv run --with playwright python apps/grandma-ghost/_demo_check.py`
- `uv run --with playwright python apps/grandma-ghost/_sound_check.py`
- `uv run --with playwright python apps/grandma-ghost/_ack_check.py`
- `uv run --with playwright python apps/grandma-ghost/_ws_check.py`
- `uv run --with playwright python apps/grandma-ghost/_haunted_check.py`
- `uv run python apps/grandma-ghost/export_demo.py`, then confirm `<script>\n// ── WebSocket connection` appears exactly once in `index.html` and in `site/index.html`.

## Tasks

- [x] 1. Foundation: ground rules, helpers, harness and audio bus
  - [x] 1.1 Build the layout grid, overlay stack and motion/touch gates
    - Set `#app` to `grid-template-columns: 1fr 340px`, with the room spanning both rows and the Spirit_Box above the Tombstones, both the same width
    - Extend the existing `max-width: 860px` block into the Compact_Layout: one column, no horizontal scroll, ghost sprite inside `#room`, all text 14 px or larger, except `.epitaph-note` at 12 px or larger
    - Keep header order title, `#status-badge`, `#sound-btn`, Replay/Live toggle, `#exorcise-btn`
    - Add the z-index scale from the design (decor 1 to 50, `#calib-overlay` 100, `#alarm-overlay` 200, `#alert-bar` 300, opening overlay 400) and `pointer-events: none` on every Overlay class
    - Add `REDUCED_MOTION` (adds `body.reduced-motion`) and a `hover: hover` check once at load, plus CSS guards for `(hover: none)`
    - Keep every id listed in Req 5.1 and the `<script>\n// ── WebSocket connection` line exactly once
    - _Requirements: 4.1, 4.2, 4.6, 5.1, 5.4, 5.5, 6.1, 6.2, 6.4, 7.1, 7.2, 7.5, 8.1, 8.2, 8.3, 8.4, 17.6, 31.1, 31.2, 31.3, 31.4, 31.5, 31.6_

  - [x] 1.2 Create the `_haunted_check.py` harness
    - Create `apps/grandma-ghost/_haunted_check.py` using the same Playwright and `uv` pattern as `_sound_check.py` and `_demo_check.py`
    - Load the page once, expose a helper that calls a named page function through `page.evaluate()` with Python-generated inputs, and a small runner that repeats each property at least 100 times
    - Tag each check in a comment as `Feature: haunted-ui, Property N: <text>`
    - Add a layout smoke check: `1fr 340px` on a 1280 px window, no sideways scroll at 390 px, all Req 5.1 ids present, no console errors
    - Add a font-size sweep at 1280 px and at 390 px: every visible text element computes to 14 px or larger, except `.epitaph-note`, which must be 12 px or larger
    - _Requirements: 4.3, 5.1, 7.1, 8.1, 8.4, 31.1, 32.5_

  - [x] 1.3 Add the pure helpers and `FURNITURE`
    - Declare, before `connect()` and with no DOM or audio use: `duckedGain`, `occupancyMultiplier`, `ambientFreqGuard`, `clampBand`, `needleValue`, `bpmFor`, `flickerGate`, `muteReducer`, `zoneNameAt`, `epitaphFor`, `boardGlitched`, `shouldSkipOpening`
    - Declare `FURNITURE = {bed, chair, window}` in Room_Coordinates and `MAX_SCORE = 0.35` if not already present
    - Keep them as top-level functions so the harness can reach them
    - _Requirements: 1.3, 3.3, 9.2, 12.2, 14.6, 14.7, 14.8, 15.2, 16.3, 17.2, 17.7, 19.3, 19.6, 20.5, 28.1, 30.2, 30.3, 30.4, 30.5_

  - [ ]* 1.4 Write property test for ambient ducking
    - **Property 1: Ambient ducking never exceeds 5% in an alarm**
    - **Validates: Requirements 1.3**

  - [ ]* 1.5 Write property test for the occupancy multiplier
    - **Property 2: Occupancy raises the ambient base level within bounds**
    - **Validates: Requirements 9.2**

  - [ ]* 1.6 Write property test for the frequency guard
    - **Property 3: Ambient frequencies never land on a siren/confirmation frequency**
    - **Validates: Requirements 3.3, 19.6**

  - [ ]* 1.7 Write property test for the dial band mapping
    - **Property 4: Score-to-dial mapping always clamps to [0,1] and is never NaN**
    - **Validates: Requirements 17.2, 17.3**

  - [ ]* 1.8 Write property test for the needle position
    - **Property 5: Needle position clamps to [0,1] and rests at the left end when all scores are zero**
    - **Validates: Requirements 17.2, 17.7**

  - [ ]* 1.9 Write property test for heartbeat BPM
    - **Property 6: Heartbeat BPM is monotonic in score and clamps to [50, 120]**
    - **Validates: Requirements 19.3**

  - [ ]* 1.10 Write property test for the flicker rate limiter
    - **Property 7: The flicker rate limiter never allows more than 3 accepted flickers per second**
    - **Validates: Requirements 16.3, 7.3, 12.2**

  - [ ]* 1.11 Write property test for the epitaph builder
    - **Property 8: Gravestone text always contains the event text, and furniture wording appears only for falls inside a zone**
    - **Validates: Requirements 5.3, 14.6, 14.7, 14.8**

  - [ ]* 1.12 Write property test for the mute reducer
    - **Property 9: The mute reducer never flips ambience on the click that first unlocks sound**
    - **Validates: Requirements 20.1, 20.5**

  - [x] 1.13 Add the Ambient_Gain bus, noise buffer helper and ducking
    - Create `Ambient_Gain` lazily, connected to `audioCtx.destination`, separate from the siren path; do not edit `playAlarmSound()`, `stopAlarmSound()` or `sirenNodes`
    - Add `makeNoiseBuffer(durationS)` for noise-based sounds (fresh `AudioBufferSourceNode` per playback)
    - Add `ambienceMuted` state and `applyDucking(roomState)` called from `applyState()`: fast ramp down on entering Alarm_State, ramp up within 2 s on leaving, using `duckedGain` and `occupancyMultiplier`
    - Make Acknowledge also stop ambient sounds that have a tail within 300 ms
    - Wrap every ambient scheduling entry point with the `soundOn()` gate and the existing `try/catch` warn pattern
    - _Requirements: 1.1, 1.3, 1.4, 1.6, 2.1, 2.2, 3.1, 3.2, 3.4, 3.5, 3.6, 3.7, 20.4_

- [x] 2. Phase 1: Atmosphere
  - [x] 2.1 Ambient drone
    - Two detuned sine oscillators near 55 Hz and 58 Hz through a lowpass filter into `Ambient_Gain`, passed through `ambientFreqGuard`
    - Raise drone gain with `occupancyMultiplier` while the room is not `empty`
    - Fade to silence and stop the oscillators within 1 s when ambience is muted
    - _Requirements: 3.3, 9.1, 9.2, 9.3, 9.4_

  - [x] 2.2 Ghost trail
    - Keep 6 to 8 echo copies per ghost at its last positions, fading out in about 2 s, from `renderRoom()` without changing `visible` and `down`
    - Remove all echoes within 2 s when the room becomes `empty`, tint red or hide when the ghost is down, keep echoes inside `#room`
    - Store last known positions in `lastGhostXY` for later use by epitaphs
    - _Requirements: 5.4, 10.1, 10.2, 10.3, 10.4, 10.5_

  - [x] 2.3 Fog and dust
    - Two radial-gradient fog layers at the bottom of `#room`, animation cycle of 40 s or more; 8 to 16 dust motes rising with CSS animation
    - Draw both below boards, links and ghosts; still fog and hidden dust under Reduced_Motion
    - _Requirements: 6.1, 7.2, 11.1, 11.2, 11.3, 11.4_

  - [x] 2.4 Candle vignette
    - Dark radial vignette with `pointer-events: none`, opacity variation of at most 0.08 and at most 3 changes per second using `flickerGate`
    - No flicker under Reduced_Motion; add a red vignette during Alarm_State without changing the `#alarm-overlay` flash rate
    - _Requirements: 6.1, 7.3, 12.1, 12.2, 12.3, 12.4_

  - [x] 2.5 Thunder, lightning and rumble on a fall
    - On entering Fall_State only: one white flash of 400 ms or less over `#room` (skipped under Reduced_Motion), and one filtered-noise rumble with a decay of 1.5 s or more, from a noise buffer, never an oscillator
    - On `possible_fall` to `fall`, play once only; allow again after the state has left Alarm_State
    - Keep `#alarm-overlay` and the "🚨 FALL" badge behaviour unchanged
    - _Requirements: 1.5, 7.2, 7.3, 13.1, 13.2, 13.3, 13.4, 13.5_

  - [x] 2.6 Gravestone event log
    - Build each `.event-item` from `.rip`, `.epitaph` and optional `.epitaph-note` spans using `epitaphFor` and `lastGhostXY`; read only `icon`, `text`, `kind`, `state`, `note`
    - Stone gradient and rounded top; red crack for `fall` and `possible_fall`; amber glow for `inactive`
    - Keep newest event on top and the behaviour of `renderEvents()` and `prependEvent()`
    - Keep `.epitaph-note` at 12 px or larger and at least 4.5:1 contrast on the lightest gradient stop; keep `.epitaph` and all other `.event-item` text at 14 px or larger
    - _Requirements: 5.3, 7.1, 7.4, 14.1, 14.2, 14.3, 14.4, 14.5, 14.6, 14.7, 14.8, 14.9_

  - [ ]* 2.7 Write browser checks for the gravestone
    - In `_haunted_check.py`, build a real `.event-item` for a fall inside the bed zone: epitaph reads "Fell near the bed, HH:MM", `.epitaph-note` holds the original text, `textContent` contains the text, computed font size of the note is at least 12 px, contrast at least 4.5:1
    - Check classes for `fall`, `possible_fall`, `inactive` and one other kind
    - _Requirements: 5.3, 7.1, 14.2, 14.3, 14.6, 14.7, 14.9_

  - [ ]* 2.8 Write browser checks for ducking and reduced motion
    - Alarm_State ducks `Ambient_Gain` to 5% or less and restores within 2 s
    - With `reduced_motion="reduce"`: no flash, still fog, hidden dust, no vignette flicker
    - _Requirements: 1.3, 1.4, 7.2, 11.4, 12.3, 13.4_

- [x] 3. Checkpoint: Phase 1 review
  - Run the five check scripts and `export_demo.py` as listed in the Overview; confirm the WebSocket marker line appears exactly once in `index.html` and in `site/index.html`
  - Confirm `app.py`, `core/`, `position.py`, `tombstones.py` and `demo/demo-player.js` are unchanged (`git diff --stat`)
  - Ensure all tests pass, then STOP and ask the user to review Phase 1 before Phase 2 starts.
  - _Requirements: 4.2, 4.5, 32.1, 32.4, 32.5_

- [x] 4. Phase 2: Room and controls
  - [x] 4.1 Furniture and cobwebs
    - Draw the bed, chair and window with moon as SVG, positioned from `FURNITURE` with `toPct`, below links, boards and ghosts; two cobwebs in top corners clear of the boards
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6_

  - [x] 4.2 Flickering room light
    - Brighten `#room` while `active_links` is not empty and flicker through `flickerGate`; return to dim within 2 s when empty; brighten without flicker under Reduced_Motion
    - _Requirements: 7.2, 7.3, 16.1, 16.2, 16.3, 16.4_

  - [x] 4.3 Spirit-box dial
    - Restyle `.wave-row` as a tuner row with name, glowing band and 4-decimal score, keeping ids `wave-<key>` and `waveval-<key>` and one row per Link
    - Drive band width and brightness with `clampBand`, green glow for active links, and a needle driven by `needleValue` with a transition of 300 ms or more, resting left when all scores are 0
    - Keep the link name (`.wave-key`) and the score value (`.wave-val`) at 14 px or larger on every viewport
    - _Requirements: 5.2, 7.1, 7.4, 8.4, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7_

  - [x] 4.4 Exorcise ritual
    - Candle circle and five-pointed star in `#calib-overlay` drawn with `stroke-dashoffset` from the countdown, in per-second steps under Reduced_Motion; keep `#calib-countdown` updated by `showCalibOverlay()`
    - Radio-static sweep (bandpass noise with sweeping centre) while shown and audible; `hideCalibOverlay()` always stops it within 300 ms
    - On `calibrated`, ring two or three bells off 440, 660 and 880 Hz, then hide the overlay
    - _Requirements: 3.3, 18.1, 18.2, 18.3, 18.4, 18.5, 18.6_

  - [x] 4.5 Ghost sound events
    - Whoosh on a ghost appearing or moving more than 0.25; footsteps at no more than 3 per second while gliding; heartbeat of two thumps at `bpmFor(maxScore)`, rescheduled only when the rate changes
    - Stop heartbeat and footsteps as soon as the room becomes `empty`; apply ducking in Alarm_State; no 440, 660 or 880 Hz
    - _Requirements: 1.3, 19.1, 19.2, 19.3, 19.4, 19.5, 19.6_

  - [x] 4.6 Ambience mute on `#sound-btn`
    - Use `muteReducer`: the first click only unlocks and plays the 660 Hz tone; later clicks toggle `ambienceMuted`, set the text to "🔊 Sound on" or "🔈 Ambience off" and set a tooltip saying muting never silences the fall siren
    - Keep "Enable sound" text and the `nag` class before the first click, and the siren at normal level while muted
    - _Requirements: 3.5, 3.6, 3.7, 20.1, 20.2, 20.3, 20.4, 20.5_

  - [x] 4.7 Haunted title font
    - Check the licence: use a font under the SIL Open Font License (for example Creepster from Google Fonts) and record the source URL and licence in `PROGRESS.md`
    - Commit the font file and its licence file (for example `OFL.txt`) next to each other under `apps/grandma-ghost/static/`
    - Add `@font-face` and apply it to the "GRANDMA GHOST" title only, with the system font as fallback
    - Add the font and licence filenames to the copy list in `build_site()` in `export_demo.py`, and confirm `site/` loads them with no failed request
    - _Requirements: 4.4, 4.5, 7.1, 21.1, 21.2, 21.3, 21.4, 21.5_

  - [ ]* 4.8 Write browser checks for Phase 2 controls
    - Pentagram `stroke-dashoffset` advances with the countdown and stops the sweep when hidden early
    - Mute behaviour: first click does not mute, second click mutes, siren still plays while muted
    - Needle rests left at zero scores; furniture outlines align with a ghost at a zone centre after a resize
    - _Requirements: 15.3, 15.6, 17.7, 18.1, 18.5, 20.2, 20.4, 20.5_

- [x] 5. Checkpoint: Phase 2 review
  - Run the five check scripts and `export_demo.py` as listed in the Overview; confirm the WebSocket marker line appears exactly once in `index.html` and in `site/index.html`, and that `site/` contains the font and licence files
  - Confirm `app.py`, `core/`, `position.py`, `tombstones.py` and `demo/demo-player.js` are unchanged (`git diff --stat`)
  - Ensure all tests pass, then STOP and ask the user to review Phase 2 before Phase 3 starts.
  - _Requirements: 4.2, 4.4, 4.5, 21.3, 32.1, 32.4, 32.5_

- [x] 6. Phase 3: Extras (if there is time)
  - [x]* 6.1 Ghost moods
    - Compute speed from position change between ticks; calm cyan under 0.05, agitated purple with faster wobble at 0.15 or more, red when down
    - _Requirements: 22.1, 22.2, 22.3, 22.4_

  - [x]* 6.2 Glowing eyes
    - Eyes on visible ghosts that follow the mouse on non-touch devices; dim or closed when down; still under Reduced_Motion
    - _Requirements: 8.3, 23.1, 23.2, 23.3_

  - [x]* 6.3 Speech bubble
    - Text-only bubble for the four state changes in Req 24, shown 3 to 5 s, below `#alert-bar`
    - _Requirements: 6.2, 24.1, 24.2, 24.3, 24.4, 24.5_

  - [x]* 6.4 Candle cursor
    - Darken furniture and cobwebs except a soft light circle around the pointer on non-touch devices; ghost, boards and links stay fully visible; normal dim level when the pointer leaves `#room`
    - _Requirements: 8.3, 25.1, 25.2, 25.3_

  - [x]* 6.5 Haunting history card
    - Enable pointer events on the ghost sprite and card only; the card shows first event time, movements, falls and alerts, and last event text from events already received, or "Nothing has happened yet."
    - Close on card click, `Escape` or outside click
    - _Requirements: 6.3, 26.1, 26.2, 26.3, 26.4, 26.5_

  - [x]* 6.6 Bats on a fall
    - One CSS or SVG bat crossing on entering Fall_State, removed within 6 s, hidden under Reduced_Motion, below `#alert-bar`
    - _Requirements: 6.2, 7.2, 27.1, 27.2, 27.3, 27.4_

  - [x]* 6.7 Board dropout glitch
    - Use `boardGlitched` with a 3 s threshold in `live` and `replay` modes only; static on the board and its links, a short static burst when sound is on, removal within 1 s of a key mentioning the board returning, still dimmed style under Reduced_Motion
    - _Requirements: 7.2, 28.1, 28.2, 28.3, 28.4, 28.5_

  - [x]* 6.8 Séance cards
    - In `replay` mode only, cards for "The room is empty…", "Someone enters…" and "A fall.", fading after about 2 s, below `#alert-bar`, `pointer-events: none`
    - _Requirements: 6.1, 6.2, 29.1, 29.2, 29.3, 29.4, 29.5, 29.6_

  - [x]* 6.9 Opening sequence
    - Add `#opening-overlay` with about 1 s of static then a fade; skip via `shouldSkipOpening` (`speed=` param, Reduced_Motion, already shown in this session); capture-phase click skips at once; `sessionStorage` access wrapped in `try/catch`; hub and demo messages are still handled while it plays
    - _Requirements: 6.2, 7.2, 30.1, 30.2, 30.3, 30.4, 30.5, 30.6_

  - [x]* 6.10 Write checks for Phase 3 behaviour
    - `boardGlitched` at exactly 2999, 3000 and 3001 ms; `shouldSkipOpening` over all 8 flag combinations
    - Séance card text for each `(mode, prevState, newState)` transition, and no card in `live`
    - Touch-device context (`has_touch=True`) hides eyes and candle cursor; `reduced_motion="reduce"` hides bats and skips the opening
    - _Requirements: 8.3, 28.1, 29.1, 29.2, 29.3, 29.6, 30.2, 30.3, 30.4, 30.5_

- [x] 7. Final checkpoint: Phase 3 review
  - Run the five check scripts and `export_demo.py` as listed in the Overview; confirm the WebSocket marker line appears exactly once in `index.html` and in `site/index.html`
  - Confirm `app.py`, `core/`, `position.py`, `tombstones.py` and `demo/demo-player.js` are unchanged (`git diff --stat`), and that `?rec=fall&speed=6` still shows the same states and events as before
  - Ensure all tests pass, then STOP and ask the user for the final review.
  - _Requirements: 4.2, 4.5, 30.4, 32.1, 32.4, 32.5_

## Notes

- Tasks marked with `*` are optional. Phase 3 sub-tasks are all optional because they are "if there is time"; the format does not allow marking the parent task itself.
- Each checkpoint stops the run. Do not start the next phase until the user approves.
- Every task that edits `index.html` must keep the ids in Req 5.1 and must not edit `playAlarmSound()`, `stopAlarmSound()` or `sirenNodes`.
- Property tests drive pure helpers through `page.evaluate()`; no JS test library is added.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2"] },
    { "id": 2, "tasks": ["1.3"] },
    { "id": 3, "tasks": ["1.4"] },
    { "id": 4, "tasks": ["1.5"] },
    { "id": 5, "tasks": ["1.6"] },
    { "id": 6, "tasks": ["1.7"] },
    { "id": 7, "tasks": ["1.8"] },
    { "id": 8, "tasks": ["1.9"] },
    { "id": 9, "tasks": ["1.10"] },
    { "id": 10, "tasks": ["1.11"] },
    { "id": 11, "tasks": ["1.12"] },
    { "id": 12, "tasks": ["1.13"] },
    { "id": 13, "tasks": ["2.1"] },
    { "id": 14, "tasks": ["2.2"] },
    { "id": 15, "tasks": ["2.3"] },
    { "id": 16, "tasks": ["2.4"] },
    { "id": 17, "tasks": ["2.5"] },
    { "id": 18, "tasks": ["2.6"] },
    { "id": 19, "tasks": ["2.7"] },
    { "id": 20, "tasks": ["2.8"] },
    { "id": 21, "tasks": ["3"] },
    { "id": 22, "tasks": ["4.1"] },
    { "id": 23, "tasks": ["4.2"] },
    { "id": 24, "tasks": ["4.3"] },
    { "id": 25, "tasks": ["4.4"] },
    { "id": 26, "tasks": ["4.5"] },
    { "id": 27, "tasks": ["4.6"] },
    { "id": 28, "tasks": ["4.7"] },
    { "id": 29, "tasks": ["4.8"] },
    { "id": 30, "tasks": ["5"] },
    { "id": 31, "tasks": ["6.1"] },
    { "id": 32, "tasks": ["6.2"] },
    { "id": 33, "tasks": ["6.3"] },
    { "id": 34, "tasks": ["6.4"] },
    { "id": 35, "tasks": ["6.5"] },
    { "id": 36, "tasks": ["6.6"] },
    { "id": 37, "tasks": ["6.7"] },
    { "id": 38, "tasks": ["6.8"] },
    { "id": 39, "tasks": ["6.9"] },
    { "id": 40, "tasks": ["6.10"] },
    { "id": 41, "tasks": ["7"] }
  ]
}
```

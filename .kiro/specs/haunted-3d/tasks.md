# Implementation Plan: Haunted 3D room

Each task ends with a demo and stops for the user's review before the next starts.
Status as of Nov 30, 2026. The UI pass (task 8, Requirement 11) replaced parts of tasks 3–5; those are marked below.

- [x] 1. Vendor three.js, serve it everywhere, empty 3D floor with a 2D fallback
  - Vendor three.js r187 (`three.module.js`, `three.core.js`, `three-LICENSE.txt`) into `static/`
  - Hub whitelist path → (file, MIME), including the title font and `OFL.txt`; Exporter copies the three.js files
  - Module loader, View_3D decision (WebGL, three-ready within 3 s, no `view=2d`), canvas in `#room`, dark floor, four glowing boards
  - `_3d_check.py`: canvas and WebGL in 3D, `view=2d` fallback, hub MIME types, `site/` loads with no failed request; existing checks pass
  - _Requirements: 1, 2, 3.2, 3.3, 8, 10.1_

- [~] 2. Room, furniture, cinematic camera
  - [x] Room shell (Nov 27, user request): dollhouse cutaway with one-sided back and side walls, wallpaper, floorboards, skirting, corner posts, ceiling slab and crown moulding round the top, a ceiling facing down, a door, a back-wall window and moonbeam, a hanging lamp, depth fog, bed and chair at the `FURNITURE` zones
  - [x] Board glows painted on the floor instead of point lights (seven lights on the large walls and floor cut the frame rate several times)
  - [x] Pixel-ratio cap at 2 and rendering paused while the tab is hidden
  - [ ] `cameraPose`: idle sway, drag, snap back. Not built; the fixed cinematic camera is kept.
  - _Requirements: 3, 4, 9.2, 10.2_

- [x] 3. Link strands: built as ghostly threads in task 8
  - One glowing thread per board pair that brightens and ripples with the disturbance (Requirement 11.1 replaces Requirement 5's strands with flowing dots)
  - `restingLevel`, `linkLevel` and `pairOf` are top-level pure helpers
  - _Requirements: 5, 11.1_

- [ ] 4. Disturbance bumps: dropped (Nov 30)
  - The threads' ripple and the wisp's uncertainty glow show where the room is disturbed, so bumps along the lines were not built
  - _Requirements: 6_

- [x] 5. Ghost figure: now the wisp (task 8)
  - [x] Heat-blob figure (Nov 27), replaced on Nov 30 by the wisp: pale cyan-white glow, wavering tail, trailing particles, glow radius from `wispUncertainty`, drops to the floor and turns red on a fall, fades out when empty
  - [x] DOM mirrors kept and moved over the wisp each frame, so the speech bubble sits above it and a click opens the history card
  - [x] Trail particles; the tail wavers twice as wide while the ghost moves fast
  - [x] `_3d_check`: one and two figures, glide, down on a fall, fade out when empty
  - _Requirements: 7, 11.2_

- [x] 6. Alarms, overlays, reduced motion
  - Overlays above the canvas, 2D decor hidden in View_3D, Acknowledge and Restart during a 3D alarm
  - Reduced_Motion: no ripple, sway, flicker, particles or fog drift
  - `_demo_check`, `_sound_check` and `_haunted_check` pass in View_3D; `_3d_check` covers the `view=2d` fallback
  - _Requirements: 8_

- [~] 7. Performance, phone, hosted demo, docs
  - [x] Rebuild `site/`; live URL passes `_demo_check` and `_3d_check` (Nov 30)
  - [x] README, PROGRESS.md and this spec updated
  - [x] Phone: one column, no sideways scroll at 390 px, phone frame renders
  - [ ] Measure the frame rate on a desktop and a mid-range phone
  - _Requirements: 9, 10_

- [x] 8. UI pass (Requirement 11, Nov 30)
  - Threads and hum, wisp, fall moment and banner, tombstones, strongest links and spirit box, atmosphere, replay labels, Ba's room and family alert, state word, four candles
  - `_3d_check`, `_demo_check`, `_sound_check`, `_haunted_check` and core tests pass
  - _Requirements: 11_

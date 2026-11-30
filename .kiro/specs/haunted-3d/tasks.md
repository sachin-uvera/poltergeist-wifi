# Implementation Plan: Haunted 3D room

Each task ends with a demo and stops for the user's review before the next starts.

- [x] 1. Vendor three.js, serve it everywhere, empty 3D floor with a 2D fallback
  - Vendor three.js r187 (`three.module.js`, `three.core.js`, `three-LICENSE.txt`) into `static/`
  - Hub whitelist path → (file, MIME), including the title font and `OFL.txt`; Exporter copies the three.js files
  - Module loader, View_3D decision (WebGL, three-ready within 3 s, no `view=2d`), canvas in `#room`, dark floor, four glowing boards
  - `_3d_check.py`: canvas and WebGL in 3D, `view=2d` fallback, hub MIME types, `site/` loads with no failed request; existing checks pass
  - _Requirements: 1, 2, 3.2, 3.3, 8, 10.1_

- [~] 2. Room, furniture, cinematic camera
  - [x] Room shell (Nov 27, user request): dollhouse cutaway with one-sided back and side walls, wallpaper, floorboards, skirting, corner posts, ceiling slab and crown moulding round the top, a ceiling facing down, a door, a back-wall window with moon and moonbeam, a hanging lamp, depth fog, bed and chair at the `FURNITURE` zones
  - [x] Board glows painted on the floor instead of point lights (seven lights on the large walls and floor cut the frame rate several times)
  - [ ] `cameraPose`; idle sway, drag, snap back; pixel-ratio cap and pause when hidden are already in place
  - Property tests for `cameraPose`; frames render; no sideways scroll at 390 px
  - _Requirements: 3, 4, 9.2, 10.2_

- [ ] 3. Wave strands with two-way flowing dots
  - `flowDirection`, strand brightness and speed; 3 to 5 Strands per Link direction; active glow; rest shimmer; still under Reduced_Motion
  - Property tests; strands match the Links in a tick
  - _Requirements: 5, 10.2_

- [ ] 4. Disturbance bumps
  - `restingLevel`, `projectOnLine`, `bumpAt`; two ghosts add; red and frozen in Alarm_State
  - Property tests
  - _Requirements: 6, 10.2_

- [~] 5. Ghost figure (built early, Nov 27, at the user's request; trail and mood colours still to do)
  - [x] Heat-blob human figure from the user's reference image; glide, breathe and shimmer, two people, lie down red on an alarm, fade out when empty
  - [x] DOM mirrors kept and moved over the 3D figure each frame, so the speech bubble sits above its head and a click opens the history card
  - [ ] Fading trail and purple tint when moving fast
  - Ghost count and down-state checks
  - _Requirements: 7_

- [ ] 6. Alarms, overlays, reduced motion
  - Overlays above the canvas, 2D decor hidden in View_3D, Acknowledge and Restart during a 3D alarm
  - Existing checks pass in View_3D and View_2D
  - _Requirements: 8_

- [ ] 7. Performance, phone, hosted demo, docs
  - Measure frame rate, trim points on narrow screens, rebuild `site/`, update README, PROGRESS.md and the Grandma Ghost spec
  - Live URL passes `_demo_check` and `_3d_check`
  - _Requirements: 9, 10_
- [x] 8. UI pass (Requirement 11, Nov 30)
  - Threads and hum, wisp, fall moment and banner, tombstones, strongest links and spirit box, atmosphere, replay labels, Ba's room and family alert, state word, four candles
  - `_3d_check`, `_demo_check`, `_sound_check`, `_haunted_check` and core tests pass
  - _Requirements: 11_

# Requirements Document

## Introduction

Haunted UI restyles the Grandma Ghost web page (`apps/grandma-ghost/static/index.html`) for the Kiroween Costume Contest, where judges reward a polished, memorable, haunting interface. The change is visual and sound only. The hub (`app.py`), the WebSocket message format, the HTTP API and `demo/demo-player.js` stay as they are. The same page is served by the hub and, through `export_demo.py`, by the hosted GitHub Pages demo, so both must keep working.

The work is built in three phases, and the user reviews each phase before the next starts:

- **Phase 1, atmosphere** (Requirements 9 to 14): the cheapest changes with the biggest effect.
- **Phase 2, the room and the controls** (Requirements 15 to 21): furniture, spirit-box dial, exorcise ritual, sound events, mute, title font.
- **Phase 3, if there is time** (Requirements 22 to 30): ghost moods, eyes, speech bubble, history card, candle cursor, bats, board dropout glitch, séance cards, opening sequence.

Requirements 1 to 8 are ground rules. They apply to every phase and are never traded for effect. A fall concerns a real person, so the alarm stays clear and serious, and all spookiness lives in the ambient layer and the visuals.

Messages the page already receives (no change): `init`, `tick` (`scores`, `active_links`, `room_state`, `ghosts`), `event` (`icon`, `text`, `kind`, `state`, `note`), `mode`, `calibrating`, `calibrated`. Event objects built by `export_demo.py` have no `label` field, so epitaphs use `icon`, `text`, `kind` and `note` only.

## Glossary

- **Page**: `apps/grandma-ghost/static/index.html`, with all CSS and JS inline.
- **Hub**: the Python process `apps/grandma-ghost/app.py`. Not changed by this feature.
- **Demo_Player**: `apps/grandma-ghost/demo/demo-player.js`, which feeds the Page the same messages on the hosted site. Not changed by this feature.
- **Exporter**: `apps/grandma-ghost/export_demo.py`, which copies the Page into `site/` and inserts the Demo_Player script before the line `<script>\n// ── WebSocket connection`.
- **Sound_Check**: `apps/grandma-ghost/_sound_check.py`. It counts every `OscillatorNode.start()` call and uses the frequencies 440, 880 (siren) and 660 (confirmation tone) to recognise those sounds.
- **Siren**: the two-tone 880 Hz and 440 Hz alarm made by `playAlarmSound()` and stopped by `stopAlarmSound()`, tracked in `sirenNodes`.
- **Alarm_State**: `room_state` equal to `fall` or `possible_fall`.
- **Fall_State**: `room_state` equal to `fall`.
- **Ambient_Sound**: any sound the Page makes other than the Siren, the sound-button confirmation tone and the calibration bells, for example the drone, whoosh, footsteps, heartbeat and static sweep.
- **Sound_Gate**: the function `soundOn()`, true only when `audioCtx` exists and its state is `running`.
- **Ambient_Gain**: the master gain node that every Ambient_Sound passes through.
- **Ambience_Muted**: the state set by the second click on `#sound-btn`, in which Ambient_Sound is silent.
- **Overlay**: any decorative layer above the room: fog, dust, vignette, candle light, intro screen, séance card, bat, lightning flash.
- **Room_Coordinates**: positions from 0 to 1 across the room, as in `ghosts[i].x` and `ghosts[i].y`.
- **FURNITURE**: one JS object, `{name: {x, y, w, h}}` in Room_Coordinates, that defines the bed, chair and window zones.
- **Link**: one board-to-board pair, named like `A/CSI-B`. A key "mentions" a board when the board letter appears as either end.
- **Spirit_Box**: the right-hand panel of motion scores, drawn as a radio tuner.
- **Tombstones**: the right-hand panel that lists events as gravestones.
- **Compact_Layout**: the one-column layout used below 860 px width.
- **Touch_Device**: a device where `(hover: none)` matches.
- **Reduced_Motion**: the user setting `prefers-reduced-motion: reduce`.

## Requirements

### Requirement 1: The alarm stays serious and unchanged

**User Story:** As a family caregiver, I want the fall alarm to look and sound exactly as before, so that a real fall is never mistaken for decoration.

#### Acceptance Criteria

1. THE Page SHALL keep the functions `playAlarmSound()` and `stopAlarmSound()`, the array `sirenNodes`, the 880 Hz and 440 Hz Siren tones and their timing unchanged.
2. THE Page SHALL keep `#alert-bar`, `#ack-btn` and `#restart-btn` working as before, including the text of `ACK_TEXT`, the amber style for `inactive_too_long`, and the Restart button shown only in replay.
3. WHILE the Page is in Alarm_State, THE Page SHALL reduce the Ambient_Gain to at most 5 percent of its normal level.
4. WHEN the state leaves Alarm_State, THE Page SHALL restore the Ambient_Gain within 2 seconds.
5. WHEN `room_state` changes into Fall_State, THE Page SHALL still show `#alarm-overlay` and the badge text "🚨 FALL".
6. WHEN the user clicks Acknowledge, THE Page SHALL stop the Siren and every Ambient_Sound that has a continuing tail, within 300 ms.

### Requirement 2: Sound is made in the browser only

**User Story:** As the project owner, I want every sound generated in the browser, so that the demo video carries no licence risk.

#### Acceptance Criteria

1. THE Page SHALL make every sound with Web Audio oscillators, filtered noise buffers and gain envelopes.
2. THE Page SHALL load no audio file.
3. THE Exporter SHALL need no audio file in `site/`.

### Requirement 3: No sound before the user clicks

**User Story:** As a visitor, I want the page silent until I click, so that no sound plays late at the wrong moment, such as when I press Acknowledge.

#### Acceptance Criteria

1. WHEN the Page is about to schedule any sound, THE Page SHALL check the Sound_Gate first and schedule nothing when the Sound_Gate is false.
2. THE Page SHALL keep a single `click` listener in the capture phase that unlocks the audio context, as now.
3. THE Page SHALL use no frequency of exactly 440 Hz, 660 Hz or 880 Hz for any Ambient_Sound oscillator.
4. WHEN a visitor never clicks before an alarm, THE Page SHALL start zero oscillators, so that Sound_Check visitor 1 reports no tone before the click and no siren after Acknowledge.
5. WHEN a visitor presses `#sound-btn` first, THE Page SHALL play the 660 Hz confirmation tone, as now, and Sound_Check visitor 2 SHALL still report the Siren on the alarm and a stopped Siren after Acknowledge.
6. THE Page SHALL keep the text of `#sound-btn` containing "Enable sound" before the first click and "Sound on" after the first click.
7. WHILE an alarm is on screen and the Sound_Gate is false, THE Page SHALL keep the `nag` class on `#sound-btn`.

### Requirement 4: One page, no build step, no new dependencies

**User Story:** As the maintainer, I want the page to stay a single file, so that the hosted demo build keeps working.

#### Acceptance Criteria

1. THE Page SHALL hold all CSS and JS inline in `index.html`.
2. THE Page SHALL contain the line `<script>\n// ── WebSocket connection` exactly once.
3. THE Page SHALL add no npm, pip or CDN dependency.
4. WHERE a file other than `index.html`, `demo-player.js`, `ghost.png` or `ghost-red.png` is needed by the Page, THE Exporter function `build_site()` SHALL copy that file into `site/`.
5. WHEN `export_demo.py` runs, THE Exporter SHALL complete without error and the `site/` page SHALL load with no failed request.
6. THE Page SHALL keep `window.GG_DEMO` handling so the Demo_Player works unchanged.

### Requirement 5: Elements the checks rely on stay in place

**User Story:** As the maintainer, I want the existing check scripts to keep passing, so that the restyle breaks nothing.

#### Acceptance Criteria

1. THE Page SHALL keep these ids: `#room`, `#ghost-0`, `#ghost-1`, `#wave-list`, `#event-list`, `#status-badge`, `#sound-btn`, `#ack-btn`, `#restart-btn`, `#alert-bar`, `#alarm-overlay`, `#calib-overlay`, `#calib-countdown`, `#rec-select`, `#replay-btn`, `#mode-toggle`, `#exorcise-btn`.
2. THE Page SHALL render one `.wave-row` inside `#wave-list` for each Link in the scores received.
3. THE Page SHALL render one `.event-item` inside `#event-list` for each event, with the event `text` contained in its text content.
4. THE Page SHALL keep the class names `visible` and `down` on `.ghost` elements, as used by `renderRoom()`.
5. THE Page SHALL keep the status badge text format `<mode> · <state>` for non-alarm states.

### Requirement 6: Overlays never block clicks

**User Story:** As a caregiver, I want to press Acknowledge at any moment, so that decoration never gets in the way.

#### Acceptance Criteria

1. THE Page SHALL set `pointer-events: none` on every Overlay.
2. THE Page SHALL place every Overlay below `#alert-bar` (z-index 300) and below `#calib-overlay` (z-index 100 is raised above all Overlays if needed).
3. WHERE a ghost sprite opens the history card (Requirement 26), THE Page SHALL enable pointer events on that sprite only.
4. WHILE an Overlay is visible, THE Page SHALL still let the user click `#ack-btn`, `#restart-btn`, `#sound-btn`, `#replay-btn` and `#mode-toggle`.

### Requirement 7: Accessibility and readability

**User Story:** As a visitor sensitive to motion, I want the effects reduced or removed, so that the page is safe and readable.

#### Acceptance Criteria

1. THE Page SHALL use the spooky display font for the title "Grandma Ghost" only, and keep body text in the existing system font. THE Page SHALL show all text at 14 px or larger on every viewport width, except the gravestone secondary line of Requirement 14 criterion 7, which SHALL be 12 px or larger.
2. WHILE Reduced_Motion is active, THE Page SHALL turn off flicker, lightning, glitch, bats and the opening sequence.
3. THE Page SHALL flash lightning and flicker no more than 3 times in any 1-second window.
4. THE Page SHALL keep a text contrast ratio of at least 4.5 to 1 for event text, score values, the status badge and button labels.
5. WHILE Reduced_Motion is active, THE Page SHALL keep the ghost glide, the alert bar and the red `#alarm-overlay` working.

### Requirement 8: Phones keep working

**User Story:** As a caregiver on a phone, I want the same page to work in one column, so that I can see an alarm anywhere.

#### Acceptance Criteria

1. WHILE the viewport is narrower than 860 px, THE Page SHALL show one column with no horizontal scrolling.
2. WHILE the viewport is narrower than 860 px, THE Page SHALL keep the whole ghost sprite inside `#room`.
3. WHILE the device is a Touch_Device, THE Page SHALL turn off the candle cursor and the mouse-following eyes.
4. WHILE the viewport is narrower than 860 px, THE Page SHALL keep the Spirit_Box and Tombstones readable with all text at 14 px or larger, except the gravestone secondary line of Requirement 14 criterion 7, which SHALL be 12 px or larger.

### Requirement 9: Ambient drone

**User Story:** As a visitor, I want a low hum in the room, so that the page feels haunted from the first click.

#### Acceptance Criteria

1. WHILE the Sound_Gate is true and Ambience_Muted is false, THE Page SHALL play two detuned sine oscillators at about 55 Hz and 58 Hz through a lowpass filter into the Ambient_Gain.
2. WHILE `room_state` is not `empty`, THE Page SHALL raise the drone gain to a level between 1.5 and 2.5 times its empty-room level.
3. WHILE the Page is in Alarm_State, THE Page SHALL apply Requirement 1 criterion 3 to the drone.
4. WHEN Ambience_Muted becomes true, THE Page SHALL fade the drone to silence within 1 second and stop its oscillators.

### Requirement 10: Ghost trail

**User Story:** As a visitor, I want the ghost to leave echoes, so that its movement is easy to follow.

#### Acceptance Criteria

1. WHEN a ghost position changes, THE Page SHALL keep 6 to 8 echo copies of the sprite at its last positions.
2. THE Page SHALL fade each echo to fully transparent within about 2 seconds.
3. WHEN the room becomes `empty`, THE Page SHALL remove all echoes within 2 seconds.
4. WHEN a ghost is down, THE Page SHALL tint its echoes red or hide them.
5. THE Page SHALL keep every echo inside `#room`.

### Requirement 11: Fog and dust

**User Story:** As a visitor, I want drifting fog and dust, so that the room looks alive and eerie.

#### Acceptance Criteria

1. THE Page SHALL draw two radial-gradient fog layers along the bottom of `#room`, each drifting with a CSS animation of 40 seconds or longer per cycle.
2. THE Page SHALL float 8 to 16 dust motes upward through `#room` with CSS animation.
3. THE Page SHALL draw fog and dust below the boards, links and ghosts, and keep them within `#room`.
4. WHILE Reduced_Motion is active, THE Page SHALL show the fog still and hide the dust motes.

### Requirement 12: Candle vignette

**User Story:** As a visitor, I want dark, flickering screen edges, so that the page looks lit by a candle.

#### Acceptance Criteria

1. THE Page SHALL draw a dark radial vignette over the screen edges with `pointer-events: none`.
2. THE Page SHALL vary the vignette opacity by at most 0.08 around its base value, at no more than 3 changes per second.
3. WHILE Reduced_Motion is active, THE Page SHALL show the vignette at its base opacity without flicker.
4. WHILE the Page is in Alarm_State, THE Page SHALL add a red vignette to the existing red `#alarm-overlay`, with no change to the overlay's flash rate.

### Requirement 13: Thunder and lightning on a fall

**User Story:** As a visitor, I want a rumble and a flash when someone falls, so that the moment feels dramatic without hiding the alarm.

#### Acceptance Criteria

1. WHEN `room_state` changes into Fall_State, THE Page SHALL show one white flash over `#room` lasting no more than 400 ms.
2. WHEN `room_state` changes into Fall_State and the Sound_Gate is true and Ambience_Muted is false, THE Page SHALL play one filtered-noise rumble with a slow decay of at least 1.5 seconds, at a level below the Siren.
3. IF `room_state` changes from `possible_fall` to `fall`, THEN THE Page SHALL play the flash and rumble once, and not again until the state has left Alarm_State.
4. WHILE Reduced_Motion is active, THE Page SHALL skip the white flash.
5. THE Page SHALL start the rumble from a noise buffer source, not from an oscillator, so that Sound_Check counts no extra tone.

### Requirement 14: Gravestone event log

**User Story:** As a caregiver, I want each event shown as a gravestone, so that the log fits the theme and stays readable.

#### Acceptance Criteria

1. THE Page SHALL draw each `.event-item` as a gravestone with a rounded top, a stone gradient, "RIP" or the event `icon` carved at the top, and the event `text` below as the epitaph.
2. WHEN an event has `kind` equal to `fall` or `possible_fall`, THE Page SHALL draw a red crack on its gravestone.
3. WHEN an event has `kind` equal to `inactive`, THE Page SHALL give its gravestone an amber glow.
4. THE Page SHALL use only the fields `icon`, `text`, `kind`, `state` and `note` from the event object.
5. THE Page SHALL keep the newest event at the top and the existing list behaviour of `renderEvents()` and `prependEvent()`.
6. WHERE the last ghost position is inside a FURNITURE zone and the event is a fall (Requirement 15), THE Page SHALL write the large epitaph as "Fell near the <zone name>, <HH:MM>".
7. WHERE the furniture epitaph of criterion 6 is shown, THE Page SHALL also show the original event `text` on the same gravestone, in smaller type than the epitaph and at 12 px or larger, so that the text content of the `.event-item` contains the event `text` (Requirement 5 criterion 3).
8. IF the last ghost position is in no FURNITURE zone, THEN THE Page SHALL show the event `text` unchanged as the epitaph.
9. THE Page SHALL keep the text contrast ratio of at least 4.5 to 1 (Requirement 7 criterion 4) for the smaller event `text` of criterion 7.

### Requirement 15: Furniture in Room_Coordinates

**User Story:** As a visitor, I want a bed, a chair and a window in the room, so that the ghost has a place to haunt.

#### Acceptance Criteria

1. THE Page SHALL draw faint SVG outlines of a bed, a chair and a window with a moon inside `#room`.
2. THE Page SHALL define the three zones in one JS object, `FURNITURE = {name: {x, y, w, h}}`, in Room_Coordinates, and use it for both drawing and epitaphs.
3. THE Page SHALL place each outline using the same mapping as ghost positions (`toPct`, 12 percent margin), so that a ghost at a zone centre appears on that furniture.
4. THE Page SHALL draw cobwebs in two corners of `#room`, without covering the boards.
5. THE Page SHALL draw furniture and cobwebs below the links, boards and ghosts.
6. WHEN the room is resized, THE Page SHALL keep furniture outlines aligned with ghost positions.

### Requirement 16: Flickering room light

**User Story:** As a visitor, I want the room light to flicker when something moves, so that activity is felt and not only read.

#### Acceptance Criteria

1. WHILE `active_links` in the latest tick is not empty, THE Page SHALL brighten `#room` and flicker its light.
2. WHEN `active_links` becomes empty, THE Page SHALL return the room to its dim level within 2 seconds.
3. THE Page SHALL flicker no more than 3 times in any 1-second window.
4. WHILE Reduced_Motion is active, THE Page SHALL brighten the room without flicker.

### Requirement 17: Spirit-box dial

**User Story:** As a caregiver, I want motion scores shown on a radio-tuner dial, so that I can still read the numbers and the theme is kept.

#### Acceptance Criteria

1. THE Page SHALL replace the bars inside `#wave-list` with one `.wave-row` per Link, each showing the Link name, a glowing band and the score value in visually secondary text of 14 px or larger.
2. THE Page SHALL set the band brightness and width from the score, using `MAX_SCORE = 0.35` as the full-scale value.
3. THE Page SHALL show the score value with 4 decimals, as now.
4. WHILE a Link is in `active_links`, THE Page SHALL glow its band green.
5. THE Page SHALL draw a needle above the rows that sweeps to the row with the highest score, with a sweep of 300 ms or longer.
6. THE Page SHALL give the Spirit_Box and Tombstones panels the same width.
7. IF all scores are 0, THEN THE Page SHALL rest the needle at the left end.

### Requirement 18: Exorcise ritual

**User Story:** As a user calibrating the room, I want a ritual with a candle circle and a star, so that the 60-second wait feels intended.

#### Acceptance Criteria

1. WHILE `#calib-overlay` is shown, THE Page SHALL draw a candle circle with a five-pointed star that draws itself with `stroke-dashoffset` as the countdown runs.
2. THE Page SHALL keep `#calib-countdown` visible and updated by `showCalibOverlay()`.
3. WHILE `#calib-overlay` is shown, the Sound_Gate is true and Ambience_Muted is false, THE Page SHALL play a radio-static sweep of bandpass-filtered noise whose centre frequency sweeps.
4. WHEN a `calibrated` message arrives and the Sound_Gate is true, THE Page SHALL ring two or three bell tones, none at 440, 660 or 880 Hz, and hide `#calib-overlay`.
5. IF `#calib-overlay` is hidden before the countdown ends, THEN THE Page SHALL stop the static sweep within 300 ms.
6. WHILE Reduced_Motion is active, THE Page SHALL show the star drawn in steps of the countdown without extra motion.

### Requirement 19: Ghost sound events

**User Story:** As a visitor, I want soft sounds for the ghost, so that the room has presence.

#### Acceptance Criteria

1. WHEN a ghost appears or moves by more than 0.25 in Room_Coordinates between two ticks, THE Page SHALL play a soft whoosh of filtered noise.
2. WHILE a ghost is gliding, THE Page SHALL play faint footsteps as short low clicks, at no more than 3 per second.
3. WHILE `room_state` is not `empty`, THE Page SHALL play a heartbeat of two low thumps whose rate follows the highest score from 50 bpm at a score of 0 up to 120 bpm at `MAX_SCORE`.
4. WHEN the room becomes `empty`, THE Page SHALL stop the heartbeat and footsteps within 2 seconds.
5. WHILE the Page is in Alarm_State, THE Page SHALL apply Requirement 1 criterion 3 to these sounds.
6. THE Page SHALL use no frequency of exactly 440, 660 or 880 Hz for any of these sounds.

### Requirement 20: Ambience mute

**User Story:** As a visitor, I want to turn the ambient sound off without losing the alarm, so that I can keep the page open quietly.

#### Acceptance Criteria

1. WHEN the Sound_Gate is false and the user clicks `#sound-btn`, THE Page SHALL enable sound as now.
2. WHEN the Sound_Gate is true and the user clicks `#sound-btn`, THE Page SHALL toggle Ambience_Muted and set the button text to "🔊 Sound on" or "🔈 Ambience off".
3. THE Page SHALL set the `#sound-btn` tooltip to state that muting never silences the fall siren.
4. WHILE Ambience_Muted is true and an alarm starts, THE Page SHALL still play the Siren at its normal level.
5. WHEN the user clicks `#sound-btn` the first time, THE Page SHALL not toggle Ambience_Muted on that same click.

### Requirement 21: Haunted title font

**User Story:** As a judge, I want a haunted-house title, so that the first impression is memorable.

#### Acceptance Criteria

1. THE Page SHALL show "GRANDMA GHOST" in the header with a spooky display font self-hosted from `static/`.
2. THE font SHALL be licensed under the SIL Open Font License, for example Creepster, and its licence file SHALL be committed next to the font file.
3. THE Exporter function `build_site()` SHALL copy the font file and the licence file into `site/`.
4. IF the font fails to load, THEN THE Page SHALL show the title in the existing system font.
5. THE Page SHALL use the display font for the title only.

### Requirement 22: Ghost moods

**User Story:** As a visitor, I want the ghost's look to show how it moves, so that its state is readable at a glance.

#### Acceptance Criteria

1. WHILE a ghost is not down and moves less than 0.05 in Room_Coordinates per tick, THE Page SHALL show it calm and cyan.
2. WHILE a ghost is not down and moves at least 0.15 in Room_Coordinates per tick, THE Page SHALL show it agitated, with a faster wobble and a purple tint.
3. WHILE a ghost is down, THE Page SHALL show it red, as now.
4. THE Page SHALL compute speed from the change in position between two ticks, with no new message field.

### Requirement 23: Glowing eyes

**User Story:** As a desktop visitor, I want the ghost's eyes to follow my mouse, so that the ghost feels aware.

#### Acceptance Criteria

1. WHERE the device is not a Touch_Device, THE Page SHALL draw glowing eyes on each visible ghost that follow the mouse pointer.
2. WHILE a ghost is down, THE Page SHALL close or dim its eyes.
3. WHILE Reduced_Motion is active, THE Page SHALL keep the eyes still.

### Requirement 24: Speech bubble

**User Story:** As a visitor, I want short text from the ghost on state changes, so that the story is easy to follow.

#### Acceptance Criteria

1. WHEN the room goes from `empty` to occupied, THE Page SHALL show "someone is here…".
2. WHEN `room_state` changes to `moving`, THE Page SHALL show "drifting about…".
3. WHEN `room_state` changes to `fall` or `possible_fall`, THE Page SHALL show "I've fallen…".
4. WHEN `room_state` changes to `inactive_too_long`, THE Page SHALL show "so quiet…".
5. THE Page SHALL show each bubble for 3 to 5 seconds, as text only, and never over `#alert-bar`.

### Requirement 25: Candle cursor

**User Story:** As a desktop visitor, I want a pool of light around my mouse, so that the room feels explored by candle.

#### Acceptance Criteria

1. WHERE the device is not a Touch_Device, THE Page SHALL darken room decor (furniture and cobwebs) except a soft circle of light around the mouse pointer.
2. THE Page SHALL keep the ghost, boards and links fully visible at all times.
3. WHILE the pointer is outside `#room`, THE Page SHALL show the decor at its normal dim level.

### Requirement 26: Haunting history card

**User Story:** As a caregiver, I want to click the ghost to see a summary of the session, so that I can catch up quickly.

#### Acceptance Criteria

1. WHEN the user clicks a visible ghost sprite, THE Page SHALL open a small card with the time of the first event, the number of movements, the number of falls and alerts, and the text of the last event.
2. THE Page SHALL compute the card from events already received in this session, with no new request.
3. WHEN the user clicks the card, `Escape`, or anywhere outside it, THE Page SHALL close the card.
4. IF no event has been received, THEN THE Page SHALL show "Nothing has happened yet." on the card.
5. THE Page SHALL enable pointer events on the ghost sprite and the card only.

### Requirement 27: Bats on a fall

**User Story:** As a visitor, I want bats to cross the room on a fall, so that the moment is memorable.

#### Acceptance Criteria

1. WHEN `room_state` changes into Fall_State, THE Page SHALL send bats or a raven across `#room` once, drawn in CSS or SVG with no image file.
2. THE Page SHALL remove the bats from the page within 6 seconds.
3. WHILE Reduced_Motion is active, THE Page SHALL not show the bats.
4. THE Page SHALL keep the bats below `#alert-bar`.

### Requirement 28: Board dropout glitch

**User Story:** As a caregiver, I want a board that stops reporting to look broken, so that a silent board is noticed.

#### Acceptance Criteria

1. WHILE the mode is `live` or `replay`, and no key in the latest `scores` mentions a board for more than 3 seconds, THE Page SHALL show static on that board's marker and on its links.
2. WHEN the glitch starts and the Sound_Gate is true and Ambience_Muted is false, THE Page SHALL play a short burst of static.
3. WHEN a key mentioning the board appears again, THE Page SHALL remove the static within 1 second.
4. WHILE the mode is `idle` or `scores` is empty, THE Page SHALL show no glitch.
5. WHILE Reduced_Motion is active, THE Page SHALL mark the board as silent with a still dimmed style instead of animated static.

### Requirement 29: Séance cards

**User Story:** As a judge watching a replay, I want title cards on state changes, so that the story of the recording reads like a film.

#### Acceptance Criteria

1. WHILE the mode is `replay`, WHEN `room_state` changes to `empty`, THE Page SHALL show the card "The room is empty…".
2. WHILE the mode is `replay`, WHEN the room goes from `empty` to occupied, THE Page SHALL show the card "Someone enters…".
3. WHILE the mode is `replay`, WHEN `room_state` changes into Alarm_State (`possible_fall` or `fall`) from a state outside it, THE Page SHALL show the card "A fall." once; a change from `possible_fall` to `fall` SHALL show no new card.
4. THE Page SHALL fade each card out after about 2 seconds.
5. THE Page SHALL keep every card below `#alert-bar` and with `pointer-events: none`.
6. WHILE the mode is `live`, THE Page SHALL show no séance card.

### Requirement 30: Opening sequence

**User Story:** As a judge, I want a short atmospheric opening, so that the demo starts with a hook without slowing me down.

#### Acceptance Criteria

1. WHEN the Page loads for the first time in a browser session, THE Page SHALL show a dark screen with about 1 second of visual static, then fade the room in.
2. WHEN the user clicks anywhere during the sequence, THE Page SHALL skip it at once.
3. WHILE Reduced_Motion is active, THE Page SHALL skip the sequence.
4. WHERE the URL has a `speed=` parameter, THE Page SHALL skip the sequence, so that browser checks using `?rec=fall&speed=6` are not delayed.
5. WHEN the page is reloaded within the same browser session, THE Page SHALL skip the sequence.
6. THE Page SHALL keep the sequence below `#alert-bar` and `#calib-overlay`, and let messages from the Hub or Demo_Player be handled while it plays.

### Requirement 31: Layout

**User Story:** As a visitor, I want a clear two-column layout, so that the room is the star and the data is beside it.

#### Acceptance Criteria

1. THE Page SHALL use `grid-template-columns: 1fr 340px` on desktop, with the room spanning both rows and the Spirit_Box above the Tombstones in the right column.
2. THE Page SHALL show the room at about 70 to 75 percent of the width and the full height on a 1280 px wide window.
3. THE Page SHALL show the header with the title, the status badge, `#sound-btn`, the Replay/Live toggle and `#exorcise-btn`, in that order.
4. THE Page SHALL place boards A top-left, B top-right, D bottom-left and C bottom-right, with dotted links, matching `BOARD_XY` and `BOARDS` in `position.py`.
5. THE Page SHALL keep `[rec ▾]` and `[▶ Replay]` controls inside the Tombstones panel.
6. WHILE the viewport is narrower than 860 px, THE Page SHALL switch to the Compact_Layout of Requirement 8.

### Requirement 32: Nothing outside the page changes

**User Story:** As the maintainer, I want this change to stay in the page, so that the hub and the public demo data remain stable.

#### Acceptance Criteria

1. THE Page change SHALL leave `app.py`, `core/`, `position.py`, `tombstones.py` and `demo/demo-player.js` unchanged.
2. THE Page SHALL read only the WebSocket messages and HTTP endpoints it reads today.
3. THE Page SHALL send no raw CSI and no new data to any server.
4. WHEN the replay of `fall` runs on the hub and on the hosted demo, THE Page SHALL show the same sequence of states and events as before the change.
5. THE Page SHALL keep passing `_demo_check.py`, `_sound_check.py`, `_ack_check.py` and `_ws_check.py` after each phase.

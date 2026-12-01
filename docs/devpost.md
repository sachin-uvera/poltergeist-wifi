# Devpost submission text (draft)

Edit this into your own words before pasting. All materials must be in English.

**Project name:** Poltergeist: Grandma Ghost
**Tagline:** Your Wi-Fi is watching over you. No cameras.
**Category:** Costume Contest
**Live demo:** https://sachin-uvera.github.io/poltergeist-wifi/ (a recorded replay, no login and no hardware needed)
**Repo:** https://github.com/sachin-uvera/poltergeist-wifi (MIT)
**Video:** https://www.youtube.com/watch?v=L_QCsio5M8Q
**Team:** solo
**Bonus prizes:** Best Startup Project (confirm you are a founder; give your LinkedIn URL and your startup's website), Bonus Blog Prize (https://dev.to/sachin_upadhyay_dd22394e7/i-taught-my-wi-fi-to-watch-over-my-grandmother-no-cameras-built-with-kiro-for-kiroween-2026-2cm8), Social Blitz (post URL), Best Demo (no entry needed, judged from the overall score)

## Inspiration
Many elders live alone, or are alone at home all day while the family is at work. A fall can go unnoticed for hours. A camera in a bedroom feels like surveillance, and a wearable gets left on the nightstand. The Wi-Fi in the room is already there, and a person moving through it changes the signal.

## What it does
Four ESP32 boards in the corners of Ba's room (Ba is Gujarati for grandmother) send Wi-Fi frames to each other and measure the channel state information (CSI) of every link. The hub turns the disturbance into a haunted room:
- a pale wisp floats where the person is, and its glow widens when the position is less certain
- ghostly threads between the lanterns ripple and hum on the links the person disturbs
- a big state word in the corner: EMPTY, STIRRING, PRESENT, STILL or FALLEN
- a tombstone log with the time engraved on each stone

Consent comes first. The hub will not start live monitoring or calibration until the page records that Ba has agreed, and withdrawing consent stops monitoring at once.

On a fall, the wisp drops to the floor, the lamp flickers, the screen gets a red pulsing vignette with cracked glass, the drone cuts to silence and a siren plays. A banner says "Ba has fallen · 0:12 ago" with a large "I'm on my way" button. The family also gets a Telegram message. Inactivity for too long gets an amber alert.

The room can be creepy, but the alert is always the clearest thing on the screen. No cameras and no microphones: raw Wi-Fi data never leaves the hub, and only scores and event text reach the screen or Telegram.

## How we built it
- **Hardware:** four ESP32 DevKit boards running ESP-NOW frames and Arduino firmware, sending UDP to a Python hub (run with uv).
- **Detection:** configurable thresholds, not a trained model. The motion score is the variance of CSI amplitudes across subcarriers, compared with each link's empty-room baseline. A state machine detects a burst followed by stillness.
- **Page:** a single page with three.js. It falls back to a 2D room, works on phones, and respects reduced motion.
- **Hosted demo:** replays recorded sessions through the same code path as live data.

**Kiro** (see "How we used Kiro" in the README; the record is in `.kiro/`). Built entirely in the Kiro IDE, in 16 agent sessions, using plan, vibe and spec modes:
- four steering files: product, tech, structure, privacy
- spec-driven development for the firmware, pipeline, state machine, app and both UI features, with chat changes folded back into the specs as amendments
- an agent hook that replays every labelled recording whenever `core/` changes
- the "spirit box" MCP server, for live stats, replay and reading or setting thresholds from Kiro chat while the hub runs
- a read-only `ghost-hunter` custom agent that reports missed falls and false alarms
- a Kiro power with two skills (read the room, tune one threshold safely)
- property-based tests (Hypothesis for the signal math, and nine page properties with at least 100 inputs each)

## Challenges
- The boards are held in reset if a serial port asserts DTR or RTS, and their COM numbers change between USB sockets. Both rules went into steering so no session repeated the mistake.
- Two boards with CP210x USB chips would not flash with the normal upload, so a chunked flashing tool was needed.
- Browsers keep a page silent until the first click. A siren scheduled before that played late, when the user pressed Acknowledge. Sound is now only scheduled when it can play at once.
- In software WebGL, seven real lights slowed the 3D room down about five times, so the board glows are painted on the floor instead.

## Accomplishments
A working end-to-end system with real hardware, a public replay demo anyone can try, and a fall alert that stays unmistakable inside a deliberately spooky UI.

## What we learned
Specs made "done" checkable. Steering kept hardware and privacy rules alive across every session. An MCP server turned threshold tuning from editing files into a conversation that cannot quietly break fall detection.

## What's next
Testing with more rooms and more people, and the same sensing for other places where someone must not be left unnoticed, such as a worker inside a cold room.

## Built with
Kiro, ESP32, Arduino, ESP-NOW, Python, uv, NumPy, WebSockets, three.js, Web Audio API, Telegram Bot API, Model Context Protocol, Hypothesis, pytest, Playwright, GitHub Pages

# Blog post outline (Bonus Blog Prize)

Write the post yourself from this outline. Publish it on dev.to, Hashnode or Medium before Dec 4, 2:00 PM PT (Dec 5, 3:30 AM IST). The rules require the post to say it was written for Kiroween 2026.

**Working title:** "I taught my Wi-Fi to watch over my grandmother (no cameras), built with Kiro for Kiroween 2026"

1. **Opening (2–3 sentences).** Say it was written for the Kiroween Hackathon 2026, Costume Contest. Then the one-line problem: a fall at home that nobody sees.
2. **Why no cameras.** A camera in a bedroom feels like surveillance. Wi-Fi is already in the room, and a body changes the signal (CSI). Ba is Gujarati for grandmother.
3. **The hardware in one picture.** Four ESP32 boards in the corners, 12 links, a Python hub. Add your photo of a board.
4. **The haunted UI, and why the alert must not be spooky.** The wisp, the threads, the tombstones. On a fall: the red vignette, cracked glass, the drone cut to silence, and "Ba has fallen · 0:12 ago / I'm on my way". Add a GIF of the fall moment.
5. **How Kiro changed the way I built it.** Pick two or three stories and keep each one short:
   - Steering: the DTR/RTS reset gotcha and "identify boards by MAC, not COM port", written once and never repeated.
   - Specs compared with chat changes: haunted-ui was spec-driven, task by task with checkpoints. The UI pass came from chat requests and was folded back into the spec as Requirement 11.
   - The hook that replays every recording when `core/` changes, so a threshold tweak can't quietly miss a fall.
   - The spirit-box MCP server: tuning thresholds from Kiro chat while the room is live, with the ghost-hunter agent and the tune-thresholds power checking that no fall is missed.
6. **One thing that went wrong.** For example, the siren that played late, when the user clicked Acknowledge, because of browser autoplay rules. Or seven 3D lights that made the room five times slower.
7. **Privacy and consent.** Raw CSI never leaves the hub, consent comes first, and only event text goes to Telegram.
8. **Try it.** Live demo link and repo link.

Tips: write it in your own voice, use your board photo and a real screenshot, and keep it to about 800–1,200 words.

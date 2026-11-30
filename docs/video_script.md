# Demo video script (target 2:45, hard limit under 3:00)

For YouTube, public. Use no music, or only royalty-free music you have the licence for. The app's own sounds are fine. Don't show other companies' logos or trademarks beyond the tools you name. Record at 1080p, with the browser full screen and the page zoom at 100%.

Say "Kiroween 2026" in the opening line.

| Time | On screen | Voice-over (say it in your own words) |
|---|---|---|
| 0:00–0:15 | The live demo, empty room, slow pan of the 3D room. Title card: "Poltergeist: Grandma Ghost · Kiroween 2026 · Costume Contest". | "This is Grandma Ghost, my Kiroween 2026 entry. It watches over an elderly person's room using only Wi-Fi. No cameras, no microphones." |
| 0:15–0:30 | Photo or clip of the four ESP32 boards in the room corners. Then the header: "Ba's room", "Family alert: on (Telegram)". | The problem: falls at home, when an elder lives alone or the family is at work. Cameras in a bedroom feel like surveillance, and wearables get left on the nightstand. Four cheap boards in the corners measure how the Wi-Fi between them changes. Ba is Gujarati for grandmother. |
| 0:30–0:35 | On the live hub: switch to Live, and the consent dialog appears. Tick "Ba has agreed" and start. | Ba agrees first. Monitoring only starts after that, and she can withdraw at any time. |
| 0:35–1:20 | Replay "Fall onto the mat". Someone enters: the wisp appears, threads ripple, STIRRING, "Link B↔C · disturbed" with a waveform. Then the fall: the wisp drops, the lamp flickers, red vignette and cracked glass, the drone cuts out, the siren plays, and the banner reads "Ba has fallen · 0:05 ago". Click "I'm on my way". | Walk through what the family sees. The spooky part is the room. The alert is the clearest thing on the screen, and the button says what the family member will do. |
| 1:20–1:35 | Phone: the Telegram message arriving (from a live or test alert). | Only the event text is sent, for example "Fall detected". Raw Wi-Fi data never leaves the hub. |
| 1:35–1:50 | Tombstone log (time engraved, the cracked fall stone). Open the Spirit box to show all 12 links. Exorcise the room: four candles light up. | Every link in plain words. Calibration is a 60-second "exorcism" of the empty room. |
| 1:50–2:35 | Kiro IDE: `.kiro/steering` (privacy.md), `.kiro/specs/haunted-3d/requirements.md`, the replay-regression hook firing on a save in `core/`, then Kiro chat calling the spirit-box MCP tool `get_live_stats` or `set_thresholds`, and the ghost-hunter agent's report. | How Kiro built it: steering kept the hardware and privacy rules in every session, specs drove each part, a hook replays every recording on each change to `core/`, and the MCP "spirit box" lets me tune the live detector from chat without missing a fall. |
| 2:35–2:50 | Back to the room. End card: the live demo URL and the GitHub URL. | Who it's for: families who want to know their parent is safe without a camera in the room. Try the replay demo at the link, no hardware needed. |

## Shots to capture

1. The hosted demo (https://sachin-uvera.github.io/poltergeist-wifi/): fall replay, desktop and phone.
2. The hub running live with the boards, if you can: a real walk, then a real (safe) fall onto a mat.
3. A Telegram alert on your phone.
4. Kiro IDE: steering, a spec, the hook output, an MCP call, the ghost-hunter agent.

## Check before uploading

- [ ] Length under 3:00 (judges don't have to watch past 3 minutes)
- [ ] Public on YouTube, not unlisted or private
- [ ] No unlicensed music, and no bot token or chat id visible (blur the `.env` file and Telegram settings)
- [ ] The live demo URL and repo URL are readable on the end card

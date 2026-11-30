# Demo video script (target 2:45, hard limit under 3:00)

For YouTube, public. Use no music, or only royalty-free music you have the licence for. The app's own sounds are fine. Don't show other companies' logos or trademarks beyond the tools you name. Record at 1080p, with the browser full screen and the page zoom at 100%.

Say "Kiroween 2026" in the opening line. The voice-over lines are suggestions; say them in your own words. At about 150 words a minute they add up to roughly 2:45.

## Read first

1. **The recorded fall replay ends as a *possible* fall.** On the hosted demo the banner reads "Ba **may have** fallen · 0:05 ago" and the badge "POSSIBLE FALL". For "Ba has fallen", film a real fall on the live hub. After the drop, stay still for about 25 s (10 s of stillness, then 15 s to confirm).
2. **Telegram fires only on a confirmed fall or inactivity, and only on the live hub.** The replay never sends a message, so the Telegram shot comes from the live fall.
3. **Consent may already be recorded.** If `apps/grandma-ghost/consent.json` exists, the dialog won't appear. To film it, click "Consent: Ba agreed" in the header and withdraw first, then switch to Live.
4. **Click "Enable sound" before every take.** Browsers keep the page silent until the first click, so without it there's no siren and no drone.

Start the live hub with:

```
uv run --with websockets --with python-dotenv --with numpy apps/grandma-ghost/app.py --live
```

Then open http://localhost:8080.

## Scene by scene

### 1. Opening (0:00–0:15)
- **Show:** the hosted demo with the empty 3D room. Add a title card while editing: "Poltergeist: Grandma Ghost · Kiroween 2026 · Costume Contest".
- **How:** open https://sachin-uvera.github.io/poltergeist-wifi/?rec=none so nothing plays, and move the mouse slowly so the candle light drifts.
- **Say:** "Hi, I'm Sachin. This is Grandma Ghost, my entry for Kiroween 2026 in the Costume Contest. It watches over an elderly person's room using only Wi-Fi. No cameras, no microphones."

### 2. The problem and the hardware (0:15–0:38)
- **Show, in order:**
  1. Your board photo.
  2. The four boards in the room corners.
  3. The board diagram from `firmware/csi_node/README.md` (or the one in `docs/architecture.md`) for 2–3 s: four boards, ESP-NOW broadcasts between them, 12 directed links, UDP to the hub.
  4. The live page header: "Ba's room" and "Family alert: on (Telegram)".
- **Say:** "If Ba falls while she's alone, nobody may know for hours. Cameras feel like spying, and wearables stay on the nightstand. So four ESP32 boards sit in the corners of Ba's room. Ba is Gujarati for grandmother. Each board sends a tiny Wi-Fi broadcast every 30 milliseconds, and the other three measure it: twelve links across the room, sent to my laptop over home Wi-Fi."

### 3. Consent (0:38–0:43)
- **Show:** on the live hub, withdraw consent first if needed (Read first, 3), then flip the toggle to Live. Tick "Ba has agreed to have her room monitored" and click **Record consent and start**.
- **Say:** "Ba agrees first. Nothing is monitored until she does, and she can withdraw at any time."

### 4. The demo, the main scene (0:43–1:20)
- **Show, in order:**
  1. Someone walks in: the wisp appears and the threads between the lanterns ripple.
  2. The state word changes to STIRRING, and the right panel shows a link such as "Link B↔C · disturbed" with a moving waveform.
  3. The fall: the wisp drops to the floor and turns red, and the lamp flickers.
  4. The screen gets the red pulsing vignette and cracked glass, the drone cuts out and the siren sounds.
  5. The big red banner appears: "Ba has fallen · 0:05 ago".
  6. Click **I'm on my way**.
- **How:**
  - **Live (best):** walk in, then make a safe, controlled drop onto a mat and stay still for about 25 s. Cut the wait down when editing. Don't risk hurting yourself.
  - **Hosted replay (backup):** open `?rec=fall`. The person appears about 4 s after the page loads and the alarm about 15 s later. The banner will say "may have fallen".
- **Say:** "When Ba walks in, a wisp appears where the signals are disturbed, and the threads between the boards, one per pair, ripple. The room is meant to be spooky. But when she falls, the alert has to be the clearest thing on the screen: a siren, a red screen, and a banner that says how long ago it happened. The button says what the family does next: I'm on my way."

### 5. Telegram (1:20–1:35)
- **Show:** your phone getting the Telegram message from the live fall. Film the phone with another camera, or screen-record on the phone.
- **Say:** "The family gets a Telegram message at the same moment. It carries only the event, like 'Fall detected'. The raw Wi-Fi data never leaves the laptop."

### 6. Log, spirit box and calibration (1:35–1:50)
- **Show:**
  1. The tombstone log: the time engraved on each stone, and the cracked red stone for the fall.
  2. Click **Spirit box** to show all 12 links in words.
  3. On the live hub, press **Exorcise the room** and leave the room empty while the four candles light one by one.
- **How:** calibration takes 60 s. Speed it up to about 5 s when editing.
- **Say:** "Every event gets a tombstone. The spirit box shows all twelve links in plain words. Before a session, I 'exorcise' the room: sixty seconds of empty-room calibration, one candle at a time."

### 7. How Kiro built it (1:50–2:35)
This section counts for the Technological Implementation score, and one judge asked to see specs, steering and hooks.
- **Show, about 8–10 s each:**
  1. **Steering:** open `.kiro/steering/privacy.md`.
  2. **Spec:** open `.kiro/specs/haunted-3d/requirements.md`, scroll to Requirement 11, then `tasks.md` with the ticked tasks.
  3. **Hook:** open `core/pipeline.py`, press Ctrl+S, and show the replay-regression hook running and the tests passing.
  4. **MCP:** with the hub running, ask Kiro chat "What does the spirit box see right now?" and show it calling `get_live_stats`.
  5. **Custom agent:** ask Kiro to run the ghost-hunter agent and show its report. The test suite takes about 2 minutes, so cut to the result.
- **Say:** "I built all of it in the Kiro IDE. Steering files kept the hardware and privacy rules in every session. Each part started as a spec, built task by task. A hook replays every recording whenever I change the detection code, so a tweak can't quietly miss a fall. And my MCP server, the spirit box, lets me read and tune the live detector straight from Kiro chat. A custom agent, ghost-hunter, checks that no fall is ever missed."

### 8. Close (2:35–2:50)
- **Show:** back to the calm 3D room, then an end card with the demo URL and the GitHub URL, large enough to read.
- **Say:** "Grandma Ghost is for families who want to know their parent is safe, without a camera in the room. Try the replay demo at the link. No hardware needed."

## Filming order (not the same as the video order)

1. **Hosted demo takes:** the opening, the backup fall replay, the spirit box.
2. **Live hub session:**
   1. Start the hub and withdraw consent if needed.
   2. Header shot and consent dialog.
   3. Walk-in and real fall.
   4. Telegram on the phone, filmed during the fall.
   5. Tombstones and Exorcise.
3. **Kiro IDE shots:** keep the hub running for the MCP call.
4. **Board photos**, and a screen capture of the board diagram in `firmware/csi_node/README.md` on GitHub.

## Check before uploading

- [ ] Length under 3:00 (judges don't have to watch past 3 minutes)
- [ ] Public on YouTube, not unlisted or private
- [ ] No unlicensed music
- [ ] No `.env` file, bot token or chat id on screen
- [ ] The live demo URL and repo URL are readable on the end card

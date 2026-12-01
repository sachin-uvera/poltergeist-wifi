# Poltergeist: progress log

> Your Wi-Fi is watching over you. No cameras.

Kiroween 2026 entry, category **Costume Contest** (decided Nov 26): one app, **Grandma Ghost** (elder fall and inactivity alerts), on a reusable Wi-Fi sensing skeleton. Cold Room Guardian (a worker left inside a cold room) is mentioned in the README as another possible use only. It is not built and not in the demo, so the entry does not fall under Skeleton Crew.

**Submission deadline:** Dec 4, 2026, 2:00 PM PT (Dec 5, 3:30 AM IST). Last updated Dec 1, 2026.

**Focus (Nov 26):** Grandma Ghost, polished and spooky. No second app. The step-by-step build plan for the Kiro IDE is in [docs/KIRO_WORKPLAN.md](docs/KIRO_WORKPLAN.md).

---

## Done

### Setup
- [x] Joined the hackathon on Devpost and requested Kiro credits
- [x] Checked Kiro in India: supported; Claude Sonnet 5.5 has no regional limit
- [x] Created this public repo with an MIT license (the rules require public and open source; no specific license required)
- [x] Created the folder skeleton (see [Repo layout](#repo-layout))

### Hardware feasibility (go/no-go): passed Nov 20, two days early
Two classic **ESP32-D0WD-V3 DevKit** boards (CH9102 USB chip), both checked with `esptool`.

| | Board A | Board B |
|---|---|---|
| MAC | `20:9b:a9:60:e1:6c` | `8c:94:df:61:43:b8` |
| Wi-Fi | 2.4 GHz, ch 6, −55 dBm | 2.4 GHz, ch 6, −57 dBm |
| CSI rate | 100 packets/s | 100 packets/s |
| CSI size | 128 values (64 subcarriers, LLTF) | same |
| Motion score, still | ~0.03 | ~0.03–0.05 |
| Motion score, walking between board and router | ~0.145 (≈5×) | ~0.35 (≈8–10×) |

Conclusion: a person walking through the link is clearly visible in the Wi-Fi signal. Each crossing shows up as a separate peak.

### Two more boards: C and D (Nov 22)
Same chip (ESP32-D0WD-V3 rev 3.1), but with a CP210x USB chip. Both now run the spike firmware and stream CSI at 100 packets/s. They can't be flashed with the Arduino IDE Upload button; use the piece-by-piece method in the [work plan appendix](docs/KIRO_WORKPLAN.md#appendix-flashing-boards-c-and-d).

| | Board C | Board D |
|---|---|---|
| MAC | `8c:94:df:90:59:dc` | `00:70:07:a3:db:18` |
| CSI rate | 100 packets/s | 100 packets/s |

### Decisions so far
| Decision | Why |
|---|---|
| **Router mode**: each board pings the home router ~100×/s, and each reply carries CSI | No extra transmitter board needed. Two boards give two links, so two zones. |
| **Arduino core 3.3.11** instead of ESP-IDF | Already installed. CSI is compiled in (`CONFIG_ESP_WIFI_CSI_ENABLED=y`). Saves a 2 GB install. |
| **Own firmware** instead of esp-csi or ESPectre code | Original work for the rules, and no licence entanglement if this becomes a product |
| **No LEDs or buzzer in v1** | Minimal MVP. The alert is Telegram plus an on-screen alarm. LEDs only if time is left. |
| **Replay mode is mandatory** | Judges don't have our boards. The hosted app replays recorded sessions. |

### Gotchas we hit, so nobody hits them again
- **Board looks dead or stuck in download mode:** open the serial port with **DTR and RTS released** (`dtr=False`, `rts=False`). Asserting them holds these boards in reset ("waiting for download").
- **Board can't join Wi-Fi:** SSIDs are **case-sensitive**, and the ESP32 only sees **2.4 GHz** networks.
- **COM port number changes** depending on which USB socket is used. Identify boards by MAC address.

### Haunted 3D room and UI pass (Nov 30)
- [x] 3D room (three.js r187, vendored): dollhouse cutaway room, lantern boards, 2D fallback (`?view=2d`, no WebGL, or a slow load).
- [x] UI pass (haunted-3d Requirement 11): ghostly link threads that ripple and hum, the person as a wisp whose glow widens when the position is unsure, the fall moment (wisp drops, lamp flickers, red pulsing vignette with cracked glass, drone cuts out, "Ba has fallen · 0:12 ago" banner with "I'm on my way"), time-only tombstones with a cracked stone for falls, the 3 strongest links in plain words behind a "Spirit box" toggle, fog and moonlight, human replay labels, "Ba's room" and "Family alert: on (Telegram)" in the header, a big state word, four calibration candles.
- Recording file names are stamped in **UTC**. The replay picker shows them in IST, so `empty_20261125_060145.csv` reads "Empty room · 25 Nov, 11:31 am".
- [x] Consent (privacy.md): the hub refuses Live mode and calibration until the page records that Ba agreed (`/api/consent`, gitignored `consent.json`). `--live` waits and starts once consent is given; withdrawing it stops live at once. Replay needs none.
- The hub snapshot has a new additive field `family_alert` (`"telegram"` or `"off"`), a yes/no only. The token and chat id are never sent.

---

## Remaining

### Build: done in Kiro, so `.kiro/` is the evidence
- [x] Steering files: product, privacy (no raw CSI leaves the hub, consent first), tech conventions, structure
- [x] Spec: `firmware/csi_node`, the production firmware built from the spike (`.kiro/specs/firmware_csi_node.md`). Flashed on all four boards on Nov 27 (A and B by normal upload, C and D with `firmware/flash_chunked.py`); every board boots with its `# board X` line and all 12 links update about once a second. Not yet tested: Wi-Fi auto-reconnect (router off and on)
- [x] Spec: `core` signal pipeline (cleanup, motion score, per-link zones) (`.kiro/specs/core_pipeline.md`)
- [x] Spec: state machine (empty, present, moving, possible fall, fall, inactive too long) (`.kiro/specs/core_state.md`)
- [x] Spec: Grandma Ghost app (haunted floor plan, tombstone event log, Telegram alert) (`.kiro/specs/grandma_ghost.md`, written Nov 27 after the build, with each acceptance criterion marked verified or not)
- [x] Hook: replay `recordings/` as regression tests on every change (`.kiro/hooks/replay-regression.json`; seen going red on a bad threshold and green again)
- [x] MCP server "spirit box": streams live CSI stats to the Kiro agent so it can tune thresholds (signature demo moment). `core/mcp_server.py` has 5 tools and is registered in `.kiro/settings/mcp.json`. Fixed Nov 27: `get_live_stats` reads the running hub (live boards); `set_thresholds` changes values in place (comments, spacing and line endings kept, bad input refused) and the hub picks the change up without a restart (13 tests in `core/tests/test_mcp_thresholds.py`). Used from Kiro IDE chat on Nov 30: the ghost-hunter agent called `list_recordings`, `replay` and `get_thresholds` (no missed fall, no fan false alarm). Still to film: the live tuning moment with the boards running
- [x] Property-based tests on the signal math (no NaN; score rises with injected disturbance): 4 Hypothesis tests in `core/tests/test_pipeline_pbt.py`, plus 15 state-machine tests that replay the recordings
- [ ] Use at least one Kiro power and one custom agent (both are listed in the write-up topics). Built Nov 27: custom agent `.kiro/agents/ghost-hunter.md` (read-only regression checker) and custom power `powers/spirit-box` (skills `tune-thresholds` and `read-the-room`, validated against the Agent Plugins schema). Nov 30: power imported in the Kiro IDE; ghost-hunter run from chat as a sub-agent (36 tests passed, five recordings replayed). Still open: run a power skill (`read-the-room`) from chat with the hub live
- [x] "Exorcise the room" calibration (60 s empty-room baseline), run on the real boards in live mode
- [x] Record labelled sessions: empty, walking, sitting, fall, ceiling fan (Nov 25, in `recordings/`, kept local). Open: re-record `walk` without long standing pauses; they read as possible falls, so walk is left out of the hosted demo
- [x] Grandma Ghost app (`apps/grandma-ghost`): live and replay modes, dark map with a ghost per person (up to two), tombstone log, Acknowledge, on-screen alarm with sound, Telegram alert on fall and inactivity. Telegram verified end to end with a synthetic fall; not yet tried with a real person falling on the mat
- [x] Replay mode, hosted publicly, and kept up until Jan 29, 2027 (end of judging). Live since Nov 26 at https://sachin-uvera.github.io/poltergeist-wifi/ (static site on GitHub Pages, scores only). To keep it up: leave the repo public and Pages on.

### Submission
- [x] Demo video (https://www.youtube.com/watch?v=L_QCsio5M8Q): under 3 minutes, public on YouTube, no copyrighted music or third-party trademarks, shows the real hardware working
- [x] Kiro write-up covering IDE/CLI/Web/Crew, custom agents, hooks, specs, steering, MCP, PBT, powers
- [ ] Text description: problem, audience, features (in English). Draft in `docs/devpost.md`; paste into the Devpost form
- [x] README with setup instructions and a disclosure of pre-existing code and tools (first version; extend before submitting)
- [x] Blog post that mentions the **Kiroween 2026 hackathon**, published on dev.to Dec 1: https://dev.to/sachin_upadhyay_dd22394e7/i-taught-my-wi-fi-to-watch-over-my-grandmother-no-cameras-built-with-kiro-for-kiroween-2026-2cm8
- [ ] Social post that **starts with** `#KiroweenHackathon26`, about my favourite thing in Kiro (written by me, not AI)
- [ ] Best Startup Project: Uvera website live, LinkedIn up to date, founder confirmation on the form
- [ ] Devpost draft filled in early, **submitted by the evening of Dec 4 IST**

### Key dates
| Date | Milestone |
|---|---|
| ~~Nov 22~~ | ~~Hardware go/no-go~~ ✅ passed Nov 20 |
| ~~Nov 28~~ | ~~Decide Skeleton Crew or Costume Contest~~ Costume Contest, decided Nov 26 |
| Dec 1, 12:00 PM PT | Last day to request Kiro credits |
| Dec 2–3 | Record the video, write the submission |
| Dec 4 (evening IST) | Submit |

---

## Repo layout
```
.kiro/            steering, specs, hooks (Kiro's evidence; never gitignore it)
core/             shared sensing skeleton (ingest, pipeline, state machine, replay)
firmware/csi_node production ESP32 firmware
apps/grandma-ghost  the only app
recordings/       labelled CSI sessions for replay and regression tests
docs/             Kiro write-up, architecture, video script
spike/            hardware feasibility test (throwaway, kept as evidence)
```

## Run the spike
Needs the Arduino IDE (ESP32 core 3.3.x) and [uv](https://docs.astral.sh/uv/).
1. Copy `spike/csi_rx/secrets.h.example` to `secrets.h` and fill in a **2.4 GHz** SSID and password.
2. Flash `spike/csi_rx` to an ESP32 (board: *ESP32 Dev Module*).
3. Live graph: `uv run --with pyserial --with matplotlib --with numpy spike/live_plot.py COM4`
4. Walk between the board and the router: the line jumps.

## Third-party assets
| Asset | Where | Source | Licence |
|---|---|---|---|
| Creepster font (title only, haunted-ui Req 21) | `apps/grandma-ghost/static/Creepster-Regular.ttf`, licence in `apps/grandma-ghost/static/OFL.txt` | Google Fonts repo, https://github.com/google/fonts/tree/main/ofl/creepster (commit `50f8ff96f9de584858108a44a7b3dd4065dce11f`); upstream https://github.com/googlefonts/creepster | SIL Open Font License 1.1, Copyright (c) 2011 Font Diner, Inc (Sideshow), Reserved Font Name "Creepster". Checked in `OFL.txt` and `METADATA.pb` (`license: "OFL"`). Shipped unmodified, with the licence file next to it. |

The page serves the font locally (no CDN). `build_site()` copies both files into `site/`. The live hub's HTTP server only serves a fixed list of files, so on the live hub the title falls back to the system font.

## Check script notes (haunted-ui Phase 2 checkpoint)
- `_ack_check.py` read `msg["position"]` from tick messages, but the hub sends the ghost list under `"ghosts"`, so it crashed with `KeyError: 'position'`. This predated haunted-ui. Both reads now use `msg["ghosts"]`.
- On Windows the check commands in the haunted-ui `tasks.md` Overview need extra flags: set `PYTHONIOENCODING=utf-8` (emoji in output), add `--with websockets` for `_ack_check.py` and `_ws_check.py`, and add `--with numpy` for `export_demo.py`. Example: `$env:PYTHONIOENCODING='utf-8'; uv run --with playwright --with websockets python apps/grandma-ghost/_ack_check.py`.

## Tools disclosure
The `spike/` feasibility test was written with Claude Code as a co-pilot. Product code is built through Kiro specs, steering and hooks, recorded in `.kiro/`.

# Architecture

```
  ┌────────── the room ──────────┐
  │  A ────────────────────── B  │   4 × ESP32 (firmware/csi_node), all on the home router, 2.4 GHz ch 6
  │  │ ╲                    ╱ │  │   ESP-NOW: each board broadcasts a 1-byte frame every 30 ms (~33/s)
  │  │   ╲   12 links     ╱   │  │   CSI: each board measures the frames of the other three
  │  │     ╲  (A→B, B→A …)    │  │   → 12 directed links, ~100 readings/s per board
  │  D ────────────────────── C  │
  └──────────────┬───────────────┘
                 │ UDP to the hub on port 5005, through the home router
                 │ (text lines batched, ≤ 1400 B per datagram)
                 ▼
  hub: apps/grandma-ghost/app.py (Python, run with uv)
    app.py             UDP listener; maps each sender IP to its board letter (the receiver)
    core/ingest.py     parse "CSI-<tx>,…" lines into packets for link <rx>/CSI-<tx>
    core/pipeline.py   amplitudes → clip → motion score (spike metric) → smoothing
                       → per-link baseline ("exorcise the room") → active links
    core/state.py      empty → present → moving → possible_fall → fall, inactive_too_long
    position.py        ghost position(s) from the most disturbed links (0..1 room coordinates)
    tombstones.py      event wording shared by the hub and the hosted demo
    core/config.toml   every threshold, read at runtime
        │                          │                         │
        │ WebSocket (scores,       │ Telegram (event text    │ MCP (stdio)
        │ states, ghosts, events)  │ only, on fall/inactive) │
        ▼                          ▼                         ▼
  browser: static/index.html   family's phone          Kiro chat: core/mcp_server.py
  3D haunted room (three.js),                          ("spirit box": live stats, replay,
  threads, wisp, tombstones,                            read/set thresholds → hub reloads)
  fall banner and siren
```

## How the boards communicate

Each board sends two kinds of traffic on the router's 2.4 GHz channel. The firmware details and line formats are in `firmware/csi_node/README.md`.

1. **ESP-NOW between boards.** Every 30 ms each board broadcasts a 1-byte ESP-NOW frame to `FF:FF:FF:FF:FF:FF`, with no pairing, acknowledgement or encryption. The payload is ignored. The frame is sent at HT20 MCS0 so that it has an OFDM training field to measure.
2. **CSI on the receiving boards.** The other three boards each get a CSI reading from the frame's LLTF (64 subcarriers, 128 bytes). A board keeps readings only from the four known board MACs and drops its own frames.
3. **UDP to the hub.** Each board is a normal Wi-Fi station on the home router. It writes each reading as a `CSI-<tx>,<ms>,<rssi>,<len>,<values>` line, packs lines into UDP datagrams of at most 1400 bytes and sends them to `HUB_IP:5005`. Boot, heartbeat and reconnect lines start with `#`.
4. **Hub side.** `app.py` listens on UDP 5005 (`--udp-port`). A CSI line names only the transmitter, so the hub takes the receiver from the datagram's source IP, which it learns from each board's `# board` and `# heartbeat` lines. The link key is `<rx>/CSI-<tx>`, for example `C/CSI-B`.

USB serial carries the same lines at 921600 baud, but only for flashing and debugging. The hub never reads serial.

## Data boundaries

Raw CSI amplitudes stay inside the hub process. The browser, Telegram and the MCP tools only get derived values: motion scores per link, the room state, ghost positions and event text. The rules are in `.kiro/steering/privacy.md`.

## One code path for live and replay

`core/replay.py` feeds a recorded CSV through the same `ingest → pipeline → state` code as live UDP data, so every feature works without the boards. Two consumers use this:

- the regression tests and the agent hook (`.kiro/hooks/replay-regression.json`), which replay the labelled recordings after every change to `core/`
- `apps/grandma-ghost/export_demo.py`, which replays each recording once and writes only the derived values to `site/data/*.json`. `demo/demo-player.js` then plays those files in the browser with the same message format the hub sends, so the hosted demo on GitHub Pages runs the real page with no server.

## Detection

Detection uses configurable thresholds, not a trained model.

1. **Motion score per link:** the variance of the CSI amplitudes across subcarriers, smoothed.
2. **Active link:** a link whose score rises above its empty-room baseline by more than `motion_threshold`.
3. **State machine:** turns the set of active links over time into states. A burst on several links followed by stillness is a possible fall, and a fall if the stillness lasts. Long stillness with someone present is `inactive_too_long`.

All the timings are in `config.toml [state]`, and the spirit-box MCP tools can change them while the hub runs.

## Page

`apps/grandma-ghost/static/index.html` is one file with inline CSS and JS:

- **3D view:** three.js r187, vendored and loaded with a dynamic import. The page falls back to the 2D room when WebGL is missing, the load is slow, or the URL has `?view=2d`.
- **Pure helpers:** functions such as `restingLevel`, `linkLevel`, `wispUncertainty`, `bannerText`, `recordingLabel`, `duckedGain` and `flickerGate` sit at the top level, so the Playwright checks can test them as properties.
- **Sound:** the siren goes straight to the speakers. Every ambient sound (drone, hum, heartbeat, rumble) goes through one gain node that is ducked in an alarm and muted by the sound button. Muting never silences the siren.

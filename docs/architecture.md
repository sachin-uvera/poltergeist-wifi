# Architecture

```
  ┌────────── the room ──────────┐
  │  A ────────────────────── B  │   4 × ESP32 (firmware/csi_node)
  │  │ ╲                    ╱ │  │   each board broadcasts tiny ESP-NOW frames (~33 Hz)
  │  │   ╲   12 links     ╱   │  │   and measures the Wi-Fi CSI of every other board's frames
  │  │     ╲  (A→B, B→A …)    │  │
  │  D ────────────────────── C  │
  └──────────────┬───────────────┘
                 │ UDP batches over the home router (2.4 GHz)
                 ▼
  hub: apps/grandma-ghost/app.py (Python, run with uv)
    core/ingest.py     parse "CSI-<tx>,…" lines, tag each packet with its board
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

# Repo structure

```
poltergeist-wifi/
├── .kiro/
│   ├── steering/       # product.md, privacy.md, tech.md, structure.md
│   ├── specs/          # one spec per component (firmware, core, apps)
│   ├── hooks/          # replay regression hook and others
│   ├── agents/         # ghost-hunter: read-only regression checker
│   └── settings/       # mcp.json: the spirit-box MCP server
│
├── powers/
│   └── spirit-box/     # Kiro power (plugin.json + skills), imported from this folder;
│                       # uses the spirit-box server from .kiro/settings/mcp.json
│
├── firmware/
│   └── csi_node/       # production ESP32 firmware (built from spike/csi_rx)
│                       # secrets.h is gitignored; copy from secrets.h.example
│
├── core/               # shared sensing skeleton, imported by both apps
│   ├── ingest.py       # parses CSI-<tx> lines (live UDP or recorded CSV) into packets per link
│   ├── pipeline.py     # signal cleaning, motion score, zone logic
│   ├── state.py        # state machine: empty → present → moving → fall / inactive
│   ├── replay.py       # plays a recordings/ CSV through the same code path as live
│   └── config.toml     # all thresholds and tunable values (read by MCP server)
│
├── apps/
│   └── grandma-ghost/  # Grandma Ghost web app (the only app)
│                       # haunted floor plan, tombstone log, Telegram alert
│                       # imports only from core/
│
├── recordings/         # labelled raw CSI sessions for replay and regression tests (local only)
│                       # naming: <label>_<YYYYMMDD>_<HHMMSS>.csv (UTC)
│                       # labels: empty, walk, sitting, fall, fan
│
├── site/               # the public replay demo: derived scores and events only (site/data/)
│                       # built by apps/grandma-ghost/export_demo.py, published to GitHub Pages
│
├── docs/
│   ├── KIRO_WORKPLAN.md   # step-by-step build plan
│   ├── architecture.md    # system diagram and design notes
│   └── video_script.md    # demo video script
│
├── spike/              # hardware feasibility test — kept as evidence, not production
│   ├── csi_rx/         # Arduino sketch (secrets.h gitignored)
│   └── live_plot.py    # real-time CSI graph over serial
│
├── PROGRESS.md         # running log of decisions, gotchas, and remaining work
└── README.md           # setup instructions and tools disclosure
```

## Rules for each folder

**`.kiro/`** — never add to `.gitignore`. This folder is the judges' evidence that Kiro was used throughout the build.

**`core/`** — no app-specific logic here. Both apps import from `core/`; `core/` imports from neither app.

**`apps/`** — each app folder is self-contained except for its `core/` imports.

**`firmware/`** — Arduino sketches only. The hub-side Python never lives here.

**`recordings/`** — stays on the developer's machine; `*.csv` is gitignored. Each CSV holds the boards' raw CSI lines, which never leave the hub (see `privacy.md`). These files are the regression dataset and the source for the public replay demo. File names follow `<label>_<YYYYMMDD>_<HHMMSS>.csv`, stamped in UTC.

**`site/`** — the public replay demo, committed. `export_demo.py` replays each recording once and writes only derived values (motion scores, room states, ghost positions, event text) to `site/data/`. The Pages workflow uploads `site/` as it is and never needs `recordings/`. Rebuild and commit `site/` after any change to the pipeline or the page.

**`spike/`** — read-only after the hardware feasibility phase. Do not refactor or import from it.

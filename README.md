# Poltergeist: Grandma Ghost

> Your Wi-Fi is watching over you. No cameras.

Kiroween 2026 entry, **Costume Contest**.

**Live demo, no hardware needed: https://sachin-uvera.github.io/poltergeist-wifi/**

Grandma Ghost watches over an elderly person's room using only Wi-Fi signals. Four ESP32 boards in the room corners measure how the signal between each pair changes. A person walking through or lying on the floor disturbs those signals, and the app turns that into a haunted map: a ghost appears where the person is, a tombstone log records what happened, and the family gets a Telegram message when someone falls or has not moved for too long.

No cameras and no microphones. Raw Wi-Fi data never leaves the hub; only scores and events reach the screen and Telegram.

Consent comes first: the hub refuses Live mode and calibration until the page records that Ba has agreed, and withdrawing consent stops monitoring at once. The record stays on the hub machine (`apps/grandma-ghost/consent.json`, gitignored). Replays of the developer's own test recordings need no consent.

## How it works

```
4 ESP32 boards ──UDP──▶ hub (Python) ──▶ browser UI (ghost map, scores, tombstone log)
 ESP-NOW broadcasts     clean → score →         └──▶ Telegram alert on fall / inactivity
 measured as CSI       zones → state machine
```

States: `empty → present → moving → possible_fall → fall`, plus `inactive_too_long`. Detection uses configurable thresholds in `core/config.toml`, not a trained model.

Every recording in `recordings/` can be replayed through the same code path as live data, so the demo works without the hardware.

## Run it

Needs [uv](https://docs.astral.sh/uv/). Replay needs no hardware:

```
uv run --with websockets --with python-dotenv --with numpy apps/grandma-ghost/app.py --replay fall
```

Then open http://localhost:8080.

With the boards on the same Wi-Fi as your laptop, add `--live` instead of `--replay fall`. The first time, the page asks you to confirm that Ba has agreed; live monitoring starts as soon as you do. Then press **Exorcise the room** with the room empty to calibrate.

Hosted replay demo: the public demo at the link above is a static site in `site/`, published to GitHub Pages by `.github/workflows/pages.yml`. It has no server and needs no hardware. It plays back pre-computed files that hold only motion scores, room states, ghost positions and event text, never raw Wi-Fi data. To rebuild it after changing the pipeline (needs the local `recordings/`, which are not in the repo):

```
uv run --with numpy python apps/grandma-ghost/export_demo.py
```

Telegram alerts: copy `apps/grandma-ghost/.env.example` to `.env`, add a bot token from @BotFather, then run `apps/grandma-ghost/telegram_setup.py` to find your chat ID and send a test alert. The `.env` file is gitignored.

Tests:

```
uv run --with pytest --with numpy --with hypothesis --with "mcp[cli]" pytest core/tests -v
```

The replay regression tests need the labelled recordings. Those hold raw Wi-Fi CSI, which never leaves the hub (see `.kiro/steering/privacy.md`), so they are not in the repo and those tests skip on a fresh clone. The property-based tests and the MCP tests run anywhere.

## How we used Kiro

Everything in `.kiro/` is the working record of the build.

- **Kiro IDE, all the way through.** The project was built in 16 Kiro IDE agent sessions between Nov 20 and Nov 30, all in autopilot. Plan mode wrote the steering files. Vibe mode handled exploratory and visual work: reviewing the work plan, the firmware flashing tool, threshold tuning and the ten-point UI pass. Spec mode created the haunted-ui requirements, design and tasks, and ten more spec sessions each ran one task from the plan, with a review checkpoint after each phase. Kiro CLI, Kiro Web and Kiro Crew were not used for this project.

- **Steering (`.kiro/steering/`).** Four always-on files: `product.md` (one app, v1 scope, replay is mandatory), `tech.md` (hardware, uv, configurable thresholds, never open a serial port with DTR/RTS, identify boards by MAC), `structure.md` (folder rules, `core/` imports no app) and `privacy.md` (raw CSI never leaves the hub, consent first, secrets never committed). They kept every session on the same rules without repeating them, for example the hardware gotchas that once held boards in reset.
- **Spec-driven development (`.kiro/specs/`).** Firmware, core pipeline, state machine and the Grandma Ghost app each have a spec. The two UI features, `haunted-ui` and `haunted-3d`, have full requirements, design and task files, and tasks were run one at a time with a review after each. Quick changes such as "make the room look realistic" or the ten-point fall-first UI pass started as chat requests ("vibe" changes). We then folded them back into the spec as an amendment (haunted-3d Requirement 11), so the spec still describes what is built. Specs gave us acceptance criteria to check against. Chat was faster for visual tuning.
- **Agent hook (`.kiro/hooks/replay-regression.json`).** Saving any file in `core/` replays the labelled recordings through the pipeline and state machine and fails if a known fall is missed or a false alarm appears. A threshold change cannot quietly break fall detection.
- **MCP server: the "spirit box" (`core/mcp_server.py`).** Five tools let Kiro talk to the running detector from chat: `get_live_stats`, `list_recordings`, `replay`, `get_thresholds` and `set_thresholds`. The last one edits `core/config.toml` in place and the hub reloads it, so thresholds are tuned from Kiro chat while the room is live.
- **Custom agent: `ghost-hunter` (`.kiro/agents/ghost-hunter.md`).** A read-only regression checker with only read, shell and the spirit-box tools. It runs the suite and explains in plain language which fall was missed or which false alarm appeared, and which threshold caused it. We run it in the Kiro IDE: the main chat hands it the job as a sub-agent, and it works in its own context, so a two-minute test run and its long output do not crowd out the main conversation. Because it cannot edit files, asking it "did anything break?" can never change a threshold by accident. On its Nov 30 run it ran all 36 tests, replayed the five recordings through the spirit-box tools and confirmed the fall is caught and the fan causes no alarm. It also flagged two things we had not written down: the `walk` recording still raises two short possible-fall alerts during standing pauses (the reason `walk` is left out of the public demo), and the `sitting` recording never reaches `present`, which matters for the inactivity alert.
- **Kiro power: `powers/spirit-box`.** Two skills on top of the MCP tools: `read-the-room` explains what the hub sees right now, and `tune-thresholds` changes one value at a time, replays the recordings before and after, and puts the old value back if a fall would be missed.
- **Property-based testing.** `core/tests/test_pipeline_pbt.py` uses Hypothesis: the filters never output NaN, amplitudes are never negative, clipping stays in bounds, and the motion score rises when disturbance is injected. `apps/grandma-ghost/_haunted_check.py` drives nine UI properties (ambient ducking ≤ 5% in an alarm, ambient sounds never on the siren's frequencies, the dial always in [0, 1], at most 3 flickers per second, and more) with at least 100 generated inputs each. We used properties where a unit test would only check the few inputs we thought of. The motion score has to stay finite for any amplitude array a board might send, including all-zero and very short ones. The page has to keep the alarm readable for any mix of scores, events and clicks. The requirements behind them are the safety rules of the product: a fall alert is never drowned out by ambience (ducking, frequencies, flicker limit), the dial never shows a value outside its range or NaN, and the first click that unlocks sound never mutes it. Each property is written in the spec's design (`haunted-ui` design, Properties 1–9), so Kiro wrote the test straight from the requirement it checks.
- **Browser checks written with Kiro.** `_demo_check`, `_3d_check`, `_sound_check` and `_haunted_check` run the real page in Edge (desktop and phone) after every UI change.

## Repo layout

```
.kiro/             steering, specs, hooks, MCP config, the ghost-hunter agent (how the project was built with Kiro)
powers/spirit-box  a Kiro power: skills for tuning and reading the detector through the spirit-box MCP tools
core/              sensing: ingest, pipeline, state machine, replay, "spirit box" MCP server
apps/grandma-ghost the web app
firmware/csi_node  production ESP32 firmware (spec and sketch)
recordings/        labelled sessions (empty, walking, sitting, fall, ceiling fan); raw CSI, kept local
site/data/         the same sessions as derived scores and events only, used by the public demo
spike/             the hardware feasibility test, kept as evidence
docs/              work plan, architecture, demo video script, Devpost text
```

## Other possible uses (not part of this submission)

The sensing in `core/` has no app-specific code, so it could serve other places where someone must not be left alone or unnoticed. One example is a worker left inside a cold room: the same "someone is still in the room" signal, checked when the door is locked. We did not build this, and it is not in the demo.

## Third-party code and assets

| What | Where | Licence |
|---|---|---|
| three.js r187 (npm `three@0.187.0`, unmodified) | `apps/grandma-ghost/static/` and `site/`: `three.module.js`, `three.core.js` | MIT, `three-LICENSE.txt` |
| Creepster font (Font Diner, via Google Fonts) | `apps/grandma-ghost/static/` and `site/`: `Creepster-Regular.ttf` | SIL Open Font License 1.1, `OFL.txt` |
| Python packages run through `uv`: numpy, websockets, python-dotenv, mcp, pytest, hypothesis, playwright | not vendored | their own licences |

All other code was written for this project during the submission period. No starter template was used.

## Tools disclosure

- The hardware feasibility test in `spike/` was written with Claude Code as a co-pilot.
- The product code (`core/`, `apps/`, `firmware/csi_node`) was built through Kiro specs, steering and hooks. The record is in `.kiro/`.
- The ghost sprites in `apps/grandma-ghost/static/` are built from an image supplied by the author, using `make_ghost_image.py`.

## License

MIT. See `LICENSE`.

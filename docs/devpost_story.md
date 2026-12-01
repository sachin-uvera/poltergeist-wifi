## Inspiration

My grandmother, Ba ("Ba" is Gujarati for grandmother), is in her 80s, and her memory isn't what it used to be. Recently she collapsed in the washroom, and the cameras we had set up for her safety saw nothing, because no family puts a camera in a washroom or a bedroom. Those are the rooms where falls happen. A wearable doesn't solve it either: it gets left on the nightstand.

The Wi-Fi in those rooms is already there, and a person moving through it changes the signal. I wanted to watch over Ba without watching her.

## What it does

**Grandma Ghost** turns four cheap ESP32 boards into a camera-free fall and inactivity detector, and shows the room as a haunted floor plan:

- **A pale wisp** floats where the person is. Its glow widens when the position is less certain.
- **Ghostly threads** between the four lanterns ripple on the Wi-Fi links the person disturbs.
- **A state word** in the corner: EMPTY, STIRRING, PRESENT, STILL or FALLEN.
- **A tombstone log** engraves each event with its time.
- **The spirit box** panel describes all 12 links in plain words.

On a fall, the wisp drops to the floor, the lamp flickers, the screen gets a red pulsing vignette with cracked glass, the ambient drone cuts to silence and a siren plays. A banner says **"Ba has fallen · 0:12 ago"** with a large **"I'm on my way"** button, and the family gets a Telegram message. If nobody moves for too long, an amber inactivity alert fires.

The room can be creepy, but the alarm is always the clearest thing on the screen.

**Privacy and consent come first.** No cameras and no microphones. Raw Wi-Fi data never leaves the hub; only scores, states and event text (e.g. "Fall detected near bed, 14:02") reach the screen or Telegram. The hub refuses Live mode and calibration until the page records that Ba has agreed, and withdrawing consent stops monitoring at once.

**Try it without hardware:** the [live demo](https://sachin-uvera.github.io/poltergeist-wifi/) replays real recorded sessions through the same pipeline as the live boards.

## How I built it

### Hardware

Four ESP32 DevKit boards sit in the room corners on 2.4 GHz channel 6. Every 30 ms each board sends a one-byte ESP-NOW broadcast at HT20 MCS0, and the other three measure its channel state information (CSI): the amplitude of each OFDM subcarrier. That gives 12 directed links and about 100 CSI readings per second per board. The boards batch their readings into UDP datagrams and send them through the home router to a Python hub.

### Signal math

For each link, the hub keeps a window of the last $W = 50$ frames (about 0.5 s). Each frame's amplitudes $a_{t,k}$ over subcarriers $k = 1 \dots K$ are clipped at $4\sigma$ and normalised by the frame's mean to cancel gain swings:

$$\hat a_{t,k} = \frac{a_{t,k}}{\frac{1}{K}\sum_{j} a_{t,j}}$$

The motion score is how much each subcarrier shakes over time, averaged across subcarriers, then smoothed:

$$s_t = \frac{1}{K}\sum_{k=1}^{K} \operatorname{std}_{\,t' \in W}\!\left(\hat a_{t',k}\right), \qquad \tilde s_t = \alpha\, s_t + (1-\alpha)\,\tilde s_{t-1}, \quad \alpha = 0.3$$

Before a session, **"Exorcise the room"** records 60 s of the empty room to get a baseline $b$ per link. A link counts as disturbed when $\tilde s_t > b + \tau$, with $\tau = 0.17$.

### Fall rule

A state machine moves through `empty → present → moving → possible_fall → fall`, plus `inactive_too_long`. A fall is a burst of motion lasting at least 0.5 s on at least 2 links, followed by 10 s of stillness (possible fall) and 15 s more (confirmed fall, Telegram sent). There is no trained model: every threshold lives in `core/config.toml` and can be read, argued with and tuned.

### The page

A single page with three.js and the Web Audio API, served by the hub over WebSockets. It falls back to a 2D room, works on phones, and respects reduced motion. The public demo is a static GitHub Pages site holding only derived scores and events.

### How I used Kiro

I built the product in the **Kiro IDE** over 16 agent sessions between Nov 20 and Nov 30, using plan, vibe and spec modes. The full record is in `.kiro/`:

- **Steering** (product, tech, structure, privacy): hardware gotchas such as "never open a serial port with DTR or RTS asserted" and "identify boards by MAC, not COM port", plus "raw CSI never leaves the hub". Written once, applied in every session.
- **Specs** for the firmware, pipeline, state machine, app and both UI features. Tasks ran one at a time with review checkpoints. Visual changes made in chat were folded back into the spec as amendments, so the spec still describes what is built.
- **Agent hook:** saving any file in `core/` replays every labelled recording (empty, walk, sitting, fall, fan) and fails if a fall is missed or a false alarm appears.
- **MCP server, the "spirit box":** five tools (`get_live_stats`, `list_recordings`, `replay`, `get_thresholds`, `set_thresholds`) let Kiro read and tune the running detector from chat.
- **Custom agent `ghost-hunter`:** read-only, so asking "did anything break?" can never change a threshold.
- **Kiro power `spirit-box`:** two skills, `read-the-room` and `tune-thresholds` (one value at a time, restored if a fall would be missed).
- **Property-based tests:** Hypothesis for the signal math (never NaN, score rises with injected disturbance) and nine page properties with at least 100 inputs each (the ambience never drowns the alarm, the dial never leaves $[0, 1]$, at most 3 flickers per second).

## Challenges I ran into

- **Boards that played dead.** The ESP32s sit in reset if a serial port asserts DTR or RTS, and their COM numbers change between USB sockets. Both rules went into steering so no session repeated the mistake.
- **Two boards that wouldn't flash.** The CP210x boards failed the normal upload, so I built a chunked flashing tool.
- **A siren at the worst moment.** Browsers keep a page silent until the first click. A siren scheduled earlier played late, exactly when the user pressed Acknowledge. Sound is now scheduled only when it can play at once.
- **Seven lights, five times slower.** In software WebGL, seven real lights slowed the 3D room about fivefold, so the board glows are painted onto the floor.
- **Honest limits.** Long standing pauses while walking can raise a short "possible fall" that clears by itself, and very still sitting can read as empty. Everything is tested in one room with one person. That is why the thresholds are tunable from chat and guarded by the replay hook.

## Accomplishments that I'm proud of

A working end-to-end system on real hardware: four boards, a live hub, an on-screen alarm and a Telegram alert. Plus a public replay demo anyone can try without hardware, and a fall alert that stays unmistakable inside a deliberately spooky UI.

## What I learned

- Specs made "done" checkable. Chat was faster for visual taste, as long as the spec caught up afterwards.
- Steering is where hardware knowledge belongs: the board never changes its mind, so the rule should never be forgotten.
- One hook guarding the one behaviour that must never break ("never miss a fall") made every other change cheap.
- An MCP server turned threshold tuning from editing files into a conversation that cannot quietly break fall detection.

## What's next for Poltergeist

Testing in more rooms, including washrooms and bedrooms, and with more people. The same sensing in `core/` could also help wherever someone must not be left unnoticed, such as a worker inside a cold room. Also trying to distinguish between fall and left the room.

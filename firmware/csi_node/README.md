# firmware/csi_node

Production ESP32 firmware (Arduino core 3.3.11). All four boards run the same sketch, `csi_node.ino`, built from the Kiro spec `.kiro/specs/firmware_csi_node.md`. The hardware feasibility test lives in `spike/csi_rx/`.

## How the four boards communicate

Each board uses two kinds of traffic on the same 2.4 GHz channel: ESP-NOW between the boards to create CSI, and UDP through the home router to deliver it to the hub.

1. **ESP-NOW broadcast, to be measured.** Every 30 ms (about 33 times a second) each board sends a 1-byte ESP-NOW frame to the broadcast address `FF:FF:FF:FF:FF:FF`. There is no pairing, acknowledgement or encryption, and the payload byte carries no data. The frame exists only so the other three boards can measure it. Its rate is pinned to HT20 MCS0 because an 802.11b frame has no OFDM training field and produces no CSI.
2. **CSI measured on receipt.** When a board receives one of those frames, the Wi-Fi driver calls `onCsi()` with the CSI of the frame's LLTF: 64 subcarriers, imaginary and real parts, 128 bytes. The callback matches the sender's MAC against the four known boards and drops frames from unknown senders and from itself. It copies the reading into a 64-entry queue and drops it if the queue is full, so the Wi-Fi task never blocks.
3. **UDP to the hub.** Each board is also a normal Wi-Fi station on the home router (`WIFI_SSID` in `secrets.h`). `loop()` turns queued readings into text lines and packs them into UDP datagrams of at most 1400 bytes, sent to `HUB_IP:HUB_PORT` (port 5005 by default). The same bytes are written to USB serial at 921600 baud for debugging; the hub does not read serial.

ESP-NOW runs on the station interface, so it uses the router's channel. All four boards must join the same router. Power save is off (`WiFi.setSleep(false)`) because it makes CSI bursty.

Every board hears the other three, which gives 12 directed links (A→B, B→A, A→C, …). Each board receives about 3 × 33 ≈ 100 CSI readings a second, and the hub gets about 400 a second in total.

```
     A ◀──── ESP-NOW broadcast ────▶ B       every board broadcasts a 1-byte frame
     ▲  ╲                        ╱  ▲        every 30 ms; the other three measure
     │      ╲  12 directed   ╱      │        its CSI
     │          ╲ links  ╱          │
     ▼        ╱          ╲          ▼
     D ◀────────────────────────────▶ C
     │         │            │         │
     └─────────┴─────┬──────┴─────────┘
                     │ UDP datagrams (≤ 1400 B of text lines) via the home router
                     ▼
           hub UDP :5005  (apps/grandma-ghost/app.py)
```

## Lines sent to the hub

The same lines go over UDP and USB serial.

| Line | When |
|---|---|
| `# board <X> mac <mac> ch=<n> ip=<ip>` | Once at boot |
| `CSI-<tx>,<ms>,<rssi>,<len>,<v0> <v1> …` | One per CSI reading. `<tx>` is the board that sent the frame, `<ms>` is `millis()` on the receiving board, `<len>` is 128 |
| `# heartbeat board=<X> ms=<ms> ip=<ip>` | Every 5 s while no CSI has arrived for 5 s |
| `# wifi lost, reconnecting` and `# wifi reconnected` | When Wi-Fi drops. ESP-NOW and CSI are restarted after the reconnect |

A CSI line names only the transmitter. The receiver is the board that sent the UDP datagram. The hub learns each board's IP from its `# board` and `# heartbeat` lines (`app.py` has a fallback table) and names each link `<rx>/CSI-<tx>`. For example, `C/CSI-B` is frames from B measured by C.

## Setup

1. Copy `secrets.h.example` to `secrets.h` (gitignored) and set `WIFI_SSID`, `WIFI_PASS`, `HUB_IP` (the laptop's IP on the same network) and `HUB_PORT`.
2. Flash each board as listed in `.kiro/steering/tech.md`. Open serial ports with DTR and RTS off, or the board stays in reset.

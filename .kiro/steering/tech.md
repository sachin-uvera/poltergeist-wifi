# Tech conventions

## Hardware

Four ESP32-D0WD-V3 DevKit boards, all joined to the home router on 2.4 GHz Wi-Fi channel 6. Each board sends an ESP-NOW broadcast every 30 ms (about 33/s), so each board measures about 100 CSI readings/s from the other three, over 12 directed links.

| Board | USB chip | MAC | Flash method |
|---|---|---|---|
| A | CH9102 | `20:9b:a9:60:e1:6c` | Arduino IDE Upload button |
| B | CH9102 | `8c:94:df:61:43:b8` | Arduino IDE Upload button |
| C | CP210x | `8c:94:df:90:59:dc` | Piece-by-piece (see work plan appendix) |
| D | CP210x | `00:70:07:a3:db:18` | Piece-by-piece (see work plan appendix) |

## Firmware

- **Arduino core 3.3.11** via `arduino-cli`. Do not switch to ESP-IDF.
- CSI is enabled via `CONFIG_ESP_WIFI_CSI_ENABLED=y` (already compiled into this core).
- Wi-Fi credentials live in a gitignored `secrets.h`. Never hardcode them.
- `secrets.h` holds `WIFI_SSID`, `WIFI_PASS`, `HUB_IP` and `HUB_PORT` (5005).
- **ESP-NOW creates the CSI.** Each board broadcasts a 1-byte ESP-NOW frame to `FF:FF:FF:FF:FF:FF` every 30 ms at HT20 MCS0 (802.11b frames give no CSI). The payload is ignored. The other boards measure the frame's LLTF CSI and keep only frames from the four known board MACs.
- **UDP delivers it.** Each board batches its readings into UDP datagrams of at most 1400 bytes and sends them through the router to `HUB_IP:HUB_PORT`. ESP-NOW never carries CSI data to the hub.
- Line format (UDP, and the same on USB serial at 921600 baud): `CSI-<tx>,<ms>,<rssi>,<len>,<values…>`, where `<tx>` is the board that sent the frame.
- The board prints `# board <X> mac <mac> ch=<n> ip=<ip>` on boot, and a `# heartbeat` line every 5 s while idle, so the hub can map its IP to a board.

## Serial port rules

USB serial is for flashing and debugging only (for example `_fw_watch.py`). The hub does not read serial.

- Always open serial ports with **DTR=False and RTS=False**. Asserting either line holds these boards in reset.
- Never identify a board by its COM port number. COM ports change when the USB socket changes. Use the MAC address printed on boot.

## Hub (Python)

- Run everything with **`uv`**. No global pip installs.
- Live mode listens on UDP 5005 (`--udp-port`). Tag each line with the receiving board before any processing: the receiver is the datagram's source IP, mapped to a board letter learned from its `# board` and `# heartbeat` lines (the IP table in `app.py` is only a fallback). Links are named `<rx>/CSI-<tx>`.
- All thresholds and configurable values live in one config file so the MCP server can read and update them at runtime.

## Detection approach

- Detection uses **configurable thresholds**, not a trained ML model.
- The motion score starts from the spike metric (variance of CSI amplitudes across subcarriers).
- An empty-room baseline ("exorcise the room") is captured per link before each session.

## Testing

- **Replay mode** runs recorded sessions through the identical code path as live data. Every feature must work in replay mode.
- **Property-based tests** cover the signal math: filters never output NaN, and the motion score rises when disturbance is injected.
- Labelled recordings in `recordings/` (local only, raw CSI) are the regression dataset. Tests that need them skip when they are absent.

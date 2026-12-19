# ASIF | HANDHELD V1 — Recommended Software Architecture

**Status:** Proposal for review (Phase 1 deliverable). No code has been written yet.
**Constraints honored:** 512 MB RAM Pi Zero 2 W, 320×240 display, ESP32 as hardware-management co-processor, modular source (spec §11), single UART link with TXU0202 isolation (spec §12).

---

## 1. Big picture

```
┌──────────────────────────── Raspberry Pi Zero 2 W (Linux) ───────────────────────────┐
│                                                                                      │
│  launcher (SDL2, tty1) ──┐                                                           │
│  hardware-monitor ───────┤── Unix socket (JSON lines) ──►  esppi-hub (daemon, owns UART)
│  power-service ──────────┘                                        │        │        │
│  emulators (RetroArch lr-cores) ◄── uinput virtual gamepad ───────┘        │        │
│  systemd (boot, watchdogs, log rotation)                                   │        │
└────────────────────────────────────────────────────────────────────────────┼────────┘
                                                                             │ UART 115200
                                                                             │ GPIO14/15 via TXU0202
┌──────────────────────────── ESP32 (management MCU) ────────────────────────┼────────┐
│  input manager (MCP23017 + debounce)   joysticks (ADC + calibration)      ▼        │
│  power state machine (GPIO27 key)       fan control (GPIO26)      framed protocol  │
│  battery telemetry (I2C @ J11)          SD file management        CRC + heartbeat  │
│  self-test / watchdog / NVS config / serial debug log                           │
└────────────────────────────────────────────────────────────────────────────────────┘
```

**Key decision — a single serial-owning daemon (`esppi-hub`).** Three separate Pi services opening `/dev/serial0` would fight over the port. One daemon owns the UART, maintains the link, feeds uinput, and exposes a tiny Unix-domain-socket API that launcher/monitor/power clients consume. If the link drops, only `esppi-hub` needs recovery logic.

---

## 2. UART protocol (`protocol/`)

Framed, little-endian, versioned. Proposed layout (to be finalized in `protocol/SPEC.md`):

```
offset  size  field
0       2     SOF = 0xA5 0x5A
2       1     version (starts 1)
3       1     msg_type
4       1     seq (rolling counter, for loss detection)
5       1     payload_len (0..64)
6       N     payload
6+N     2     CRC16-CCITT over bytes 2..6+N
```

| msg_type | Direction | Payload (draft) |
|---|---|---|
| `0x01 INPUT_REPORT` | ESP→Pi | buttons u32 bitmask, LX,LY,RX,RY as u16 (raw ADC), flags |
| `0x02 HEARTBEAT` | ESP→Pi | uptime_ms u32, state byte |
| `0x03 BATTERY` | ESP→Pi | percent u8, charging u8, voltage u16 mV (0xFFFF = n/a) |
| `0x04 FAN_STATE` | ESP→Pi | on/off, source (auto/manual) |
| `0x05 SHUTDOWN_REQ` | Pi→ESP | reason code |
| `0x06 SHUTDOWN_ACK` | ESP→Pi | acknowledged, timeout_ms remaining |
| `0x07 SET_FAN` / `0x08 SET_LED` | Pi→ESP | future actuators |
| `0x09 PING` / `0x0A PONG` | both | echo timestamp |
| `0x0B FW_VERSION` | ESP→Pi | semantic version string, build date |
| `0x0C STATUS` | ESP→Pi | bitfield: SD present, MCP alive, gauge present, selftest flags |
| `0x0D ERROR` | ESP→Pi | code + context |

Rules:
- Pi is the **command** side; ESP is the **stream** side (input at ≥50 Hz, battery ≥1 Hz).
- CRC failure → discard; seq gap → count; no heartbeat for 3 s → hub marks controller **disconnected** (input service emits a neutral gamepad state; launcher shows "controller offline").
- ESP buffers TX if the Pi is not draining (Pi in shutdown) — bounded queue, drop-oldest.
- All multi-byte fields little-endian; keep payloads ≤64 bytes so a frame is <80 bytes (≈7 ms at 115200 — comfortable for 50 Hz input).

Deliverables in `protocol/`: `SPEC.md`, a message-definition table shared by both sides, and a host-side Python reference decoder for tests.

---

## 3. ESP32 firmware (`firmware/esp32/`, PlatformIO + Arduino framework)

Arduino framework recommended first (fast iteration, mature SD/Wire libraries); migrate hot paths to ESP-IDF only if measurement demands it.

```
firmware/esp32/
├── platformio.ini            ; env: esp32dev, monitor_speed 115200, build flags
├── src/
│   ├── main.cpp              ; setup()/loop(): init order, task/tick orchestration only
│   ├── config/
│   │   ├── pins.h            ; single source of truth for GPIO map (mirrors pin_assignments.csv)
│   │   └── version.h
│   ├── input/
│   │   ├── mcp23017.{h,cpp}  ; bare Wire driver (read/input, pull-ups on, 0x20)
│   │   ├── buttons.{h,cpp}   ; 13 button states, per-key debounce, edge events
│   │   └── joysticks.{h,cpp} ; 4× ADC, calibration min/center/max, dead-zone, smoothing
│   ├── com/
│   │   ├── proto.{h,cpp}     ; frame encode/decode, CRC16, seq tracking
│   │   └── link.{h,cpp}      ; Serial1 on GPIO17/16, TX buffering, timeout handling
│   ├── power/
│   │   ├── power_mgr.{h,cpp} ; state machine: OFF→RUN→SHUTDOWN→STANDBY, GPIO27 key
│   │   └── battery.{h,cpp}   ; I2C gauge driver (J11), percent/voltage/charging
│   ├── hw/
│   │   ├── fan.{h,cpp}       ; GPIO26 on/off, manual override, (future: thermostat curve)
│   │   ├── sdcard.{h,cpp}    ; mount, file ops for config/logs
│   │   └── selftest.{h,cpp}  ; MCP presence, gauge presence, ADC sanity, UART loopback
│   └── util/
│       ├── log.{h,cpp}       ; leveled serial logging, ring buffer for last errors
│       ├── nvs_config.{h,cpp}; calibration, dead zones, fan prefs
│       └── watchdog.{h,cpp} ; task WDT + link watchdog
└── test/                     ; host-buildable unit tests (CRC, debounce, calibration math)
```

Responsibilities kept out of firmware: anything emulator- or UI-related; sending "shutdown" is a *request*, the Pi decides how to halt (see §5).

Power state machine (draft):

```
STANDBY(deep sleep, GPIO27 EXT0 wake)
   │ short press / power manager wake
   ▼
RUN ──long press──► SHUTDOWN_REQ ──SHUTDOWN_ACK──► SAFE_OFF ──manager cuts Pi rail──► STANDBY
   │                     │ (no ACK in 15 s → force)
   └── Pi power enable (GPIO25) asserted only after ACK
```

The ESP never cuts its own rail (it must outlive the Pi). The external manager cuts `5V_PI_SWITCHED` after `PI_ENABLE` drops — exact sequencing to be validated against the selected manager (blocker H1).

---

## 4. Raspberry Pi software (`software/raspberry-pi/`)

### 4.1 OS choice (evaluated per spec §9)

| Option | Boot | RAM fit | Emulators | Display path | Verdict |
|---|---|---|---|---|---|
| **Raspberry Pi OS Lite (64-bit, Bookworm)** | ~10–15 s | 512 MB OK with no desktop | via RetroArch cores | KMS + `ili9341` overlay or `fbcp-ili9341` | ✅ **Recommended** |
| RetroPie | ~25–40 s | ES + emulationstation heavier | pre-integrated | same | Fallback if packaging beats control |
| Desktop environments | slow | ❌ | — | — | Rejected per spec |

**Recommendation:** Raspberry Pi OS **Lite** + systemd services + RetroArch (libretro) cores launched by our own SDL2 launcher. This satisfies "avoid heavyweight desktops", gives us full control of the 320×240 UI, and keeps every emulator behind one consistent API.

Display bring-up order: try `dtoverlay=ili9341` (DRM/KMS, rotation, splash) first; if SPI throughput is insufficient for emulation, switch to `fbcp-ili9341` (DMA framebuffer copy, typically much faster). Backlight = GPIO23 **active-low** (hardware fact from §7.2.2 of the status report).

Audio: I2S on GPIO18/19/21 → MAX98357A. Evaluate the kernel's available overlays (`/boot/overlays/`); if none fits cleanly, add a minimal `simple-audio-card` device tree overlay. Verify against the actual kernel before documenting a final `config.txt` snippet.

### 4.2 Services (systemd)

```
software/raspberry-pi/
├── hub/                      ; esppi-hub — owns /dev/serial0, protocol, uinput
│   ├── esppi_hub/            ; Python package: link.py, gamepad.py, api.py
│   └── esppi-hub.service
├── input-service/            ; (absorbed into hub — uinput lives here)
├── power-service/            ; listens SHUTDOWN_REQ → systemd poweroff; graceful ack
│   └── esppi-power.service
├── hardware-monitor/         ; polls hub socket + vcgencpu/sysfs → JSON snapshot
│   └── esppi-monitor.service
├── launcher/                 ; SDL2 console UI (see §4.3)
│   └── asif-launcher.service
└── config/                   ; config.txt fragments, udev rules, asif-user
```

- **`esppi-hub`** (Python 3 + `evdev`/`uinput`): single owner of the serial port; creates virtual gamepad **"ASIF Handheld Pad"** (buttons mapped to standard Linux gamepad codes so emulators need no per-game config); exposes `/run/esppi/hub.sock` (JSON-lines: subscribe input/battery/status, send fan/shutdown commands).
- **`esppi-power`**: on `SHUTDOWN_REQ` → `systemd poweroff` (graceful); on local shutdown → tells ESP to deassert Pi enable after ack. Also handles low-battery forced shutdown signaled by ESP.
- **`esppi-monitor`**: writes `/run/esppi/telemetry.json` (CPU %, temperature, RAM, storage, uptime, battery, fan, link status, firmware version). Launcher reads this — no service-to-service coupling.
- **`asif-launcher`**: starts on tty1 after multi-user target; restarts automatically; kills itself cleanly when a game runs (game gets the framebuffer), relaunches on exit.

Language choice: **Python 3** for hub/monitor/power (dev speed, `evdev` maturity, low idle CPU with `select` on serial+socket), **C/C++ SDL2** for the launcher (frame budget at 320×240). Protocol/CRC code in `protocol/` is duplicated in a tiny Python module and a header-only C file, kept byte-compatible by shared test vectors.

### 4.3 Launcher UI (spec §13)

SDL2, 320×240, integer-scaled, dark palette, zero image assets required at boot (font atlas + vector-ish drawing). Screens: Main Menu (Games, Applications, ESP32 Tools, File Manager, Music, Hardware Monitor, Settings, Power), status bar (battery, charging, Wi-Fi, BT, time, CPU temp, fan), Settings per spec, ESP32 Tools per spec §14 (all tools talk to the ESP through hub commands / a UART-passthrough mode — **no second process opens the serial port**).

Game library: scan `/home/pi/roms/<system>/`, cache JSON index + optional covers in `assets/covers/` (downloaded by a script on demand, never fabricated), launch via `retroarch -L <core> <rom>`, resume UI on exit. Save states = RetroArch's own; launcher surfaces them.

Emulator plan (measure before promising — spec §10): NES `lr-nestopia`/`lr-mesen`, SNES `lr-snes9x2010` (faster variant on Zero 2 W), GB/GBC `lr-mgba`, GBA `lr-mgba`, SMS `lr-picodrive`, Mega Drive `lr-picodrive`, PS1 `lr-pcsx-rearmed`, arcade `lr-fbalpha`/`lr-mame2003-plus` (small set), N64 `lr-mupen64plus-next` at reduced resolution — **experimental only**.

---

## 5. ESP32 ↔ Pi lifecycle (the tricky part)

| Event | Sequence |
|---|---|
| Power-on | Manager gives `5V_STANDBY` → ESP boots, self-test, asserts `PI_ENABLE` (GPIO25) → manager (via J10) enables `5V_PI_SWITCHED` → Pi boots → hub connects → heartbeat OK |
| Short press (off) | ESP wakes from deep sleep, asserts PI_ENABLE → normal boot |
| Long press (on) | ESP sends `SHUTDOWN_REQ`; Pi runs systemd poweroff; power-service sends `SHUTDOWN_ACK` just before halt; ESP waits for UART silence + timeout, then drops `PI_ENABLE` → manager cuts Pi rail; ESP enters deep sleep |
| Low battery | ESP warns via BATTERY messages → launcher shows warning → at critical threshold ESP issues same shutdown path autonomously |
| Link loss | Hub marks disconnected, keeps Pi alive (safe default), launcher shows banner; ESP keeps last state, retries |

Unknowns that must be closed by blocker **H1**: exact J10 logic levels/polarity, whether the manager latches or follows, standby current, and play-while-charging behavior. The protocol already carries `SHUTDOWN_ACK` with timeout so both sides fail safe.

---

## 6. Test strategy (spec §18 / §19)

- **Host unit tests** for protocol CRC/framing, debounce, calibration math (run in CI, no hardware).
- **Hardware-in-loop scripts** in `tests/`: serial loopback frame checker, MCP23017 presence read, ADC sanity, `gpio` self-test sequence driven from the ESP32 tools menu.
- **Pi-side**: `pytest` for hub message handling with a mocked serial; uinput verification script (reads back events from `/dev/input`).
- **No claim of pass without execution** — every test result gets recorded in `hardware/verification/` or `tests/results/` with date and setup notes.

---

*Proposal only — awaiting review before implementation begins.*

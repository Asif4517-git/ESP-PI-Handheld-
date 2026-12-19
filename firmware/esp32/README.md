# firmware/esp32 — ESP32 hardware-management firmware

**Status:** foundation written during the Phase 1 audit (2026-12-19).
**Not yet compiled or flashed** — the audit environment had no ESP32 toolchain.
Pure logic is host-tested (`tests/host_test.cpp`); everything with an `Arduino.h`
include needs `pio run` on your PC.

## Build & flash (on your PC)

```bash
cd firmware/esp32
pio run -e esp32dev            # compile
pio run -t upload              # flash (ESP32 DevKit on USB)
pio device monitor             # 115200 baud
```

Requires PlatformIO Core. No external libraries (spec §20) — drivers are first-party.

## Layout (spec §11 — modular, no oversized single file)

| Module | Files | Purpose |
|---|---|---|
| config | `config/pins.h` | **GENERATED** from `hardware/kicad/pin_assignments.csv` — never edit by hand (`scripts/gen_pins_header.py`) |
| input | `input/mcp23017.*` | register-level expander driver @0x20, pull-ups on |
| input | `input/buttons.*` | 13 keys + power key, 20 ms debounce, protocol bitmask (**pure, host-tested**) |
| input | `input/joysticks.*` | calibration min/center/max, dead-zone, ±1000 output (**pure, host-tested**) |
| com | `com/link.*` | Serial1 (16/17) TX queue (drop-oldest), RX decode |
| power | `power/power_mgr.*` | phone-like state machine: long-press shutdown, ACK + silence, deep sleep (**pure, host-tested**) |
| power | `power/battery.*` | J11 gauge — **honestly reports "n/a" until blocker H1 selects a part** |
| hw | `hw/fan.*` | GPIO26 on/off + thermal/manual modes |
| hw | `hw/selftest.*` | presence checks; UART status reporting |
| util | `util/log.*`, `util/nvs_config.*`, `util/watchdog.*` | logging, calibration NVS, task/link watchdogs |
| lib | `lib/asif_frames/` | protocol framing — **mirror of `protocol/frames.c`** (`scripts/sync_frames_mirror.py`) |

## Protocol

See [`../../protocol/SPEC.md`](../../protocol/SPEC.md). INPUT_REPORT @50 Hz,
HEARTBEAT/BATTERY/STATUS @1 Hz, PING/PONG, SHUTDOWN_REQ/ACK lifecycle.

## Known TODOs (tracked in `docs/DEVELOPMENT_CHECKLIST.md`)

- [ ] Compile + fix warnings with real toolchain (`pio run`)
- [ ] H1: battery gauge driver once the power system is selected (address ≠ 0x20)
- [ ] Calibration capture flow (menu command from Pi) → `NvsConfig::save`
- [ ] Thermal rule for fan (read source TBD — no temp sensor on carrier)
- [ ] SD card module (lib/SdFat) for logs/config backup
- [ ] Bluetooth investigation (spec §14) — separate diagnostic branch
- [ ] Hardware-in-the-loop tests per `tests/README.md`

# Test results — 2026-12-19 (Phase 1 audit, sandbox = Debian 12, gcc 12.2, Python 3.11)

All commands executed from the repo root. Exit codes verified.

| # | Command | Result |
|---|---|---|
| 1 | `python3 protocol/cross_test.py` | **PASS — 95 checks** (CRC vectors, Python↔C byte-exact encode/decode, split feeds, corrupt-frame rejection, resync) |
| 2 | `tests/run_host_tests.sh` (g++ -Wall -Wextra) | **PASS — 33 checks** (frames C API, ButtonManager debounce, AxisCal, PowerManager FSM) — 0 warnings |
| 3 | `python3 tests/test_hub.py` | **PASS — 14 checks** (link decode + signed axes, uinput mapping, unix-socket API) |
| 4 | `python3 scripts/check_bom_parity.py` | **PASS** — BOM = schematic = PCB = 47 refs |
| 5 | `python3 scripts/check_pin_net_parity.py` | **PASS** — 242/242 CSV rows match PCB pad nets |
| 6 | `python3 scripts/check_pins_header.py` | **PASS** — pins.h == regenerated from pin_assignments.csv |
| 7 | `python3 scripts/sync_frames_mirror.py --check` | **PASS** — firmware mirror == protocol/ |
| 8 | `esppi_monitor.py --once --out build/telemetry.json` | **PASS (smoke)** — produced JSON with real host values; `cpu_temp_c: null`, `esp: hub unavailable` (expected in sandbox) |
| 9 | `launcher.py --headless` | **PASS (smoke)** — menu navigation demo |

## Bugs found & fixed by these tests (same day)
1. `harness.c` missing `F ` prefix (protocol cross-test).
2. `harness.c` parsed type/seq as hex while Python sends decimal.
3. `joysticks.h` integer division off-by-one at full deflection (±1000 unreachable).
4. `power_mgr.cpp` grace timer reset on SHUTDOWN_REQ send (forced-shutdown path broken).
5. `power_mgr.cpp` BOOT asserted PI_ENABLE even when self-test failed (FAULT now forces Pi off).
6. `power_mgr.cpp` BOOT entry time latched every tick (never reached RUN at correct time).
7. `protocol/SPEC.md` had SHUTDOWN_REQ/ACK direction backwards vs firmware; axes documented as u16 raw instead of i16 calibrated — **SPEC corrected** to match firmware + architecture doc.
8. `frames.py` `decode_input_report` unpacked axes unsigned — corrected to `i16`.

## NOT tested here (requires hardware or KiCad — do not claim otherwise)
- ESP32 firmware compile/flash (`pio run`) — no toolchain in audit env
- ERC/DRC re-run (KiCad 10 not installed; release-file reports read only)
- uinput on real `/dev/uinput`, pyserial on real UART
- Any electrical, thermal, RF, or mechanical validation

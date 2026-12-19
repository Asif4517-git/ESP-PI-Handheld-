# tests/

| Test | Run | Status |
|---|---|---|
| Protocol Python↔C cross-validation | `python3 protocol/cross_test.py` | ✅ 95 PASS (2026-12-19) |
| Host unit tests (frames, buttons, joystick cal, power FSM) | `tests/run_host_tests.sh` | see `tests/results/` |
| BOM ↔ schematic ↔ PCB ref parity | `python3 scripts/check_bom_parity.py` | ✅ 47/47/47 (2026-12-19) |
| pin_assignments.csv ↔ PCB pad nets | `python3 scripts/check_pin_net_parity.py` | ✅ 242/242 (2026-12-19) |
| pins.h ↔ pin_assignments.csv | `python3 scripts/check_pins_header.py` | ✅ (2026-12-19) |
| frames mirror ↔ protocol/ | `python3 scripts/sync_frames_mirror.py --check` | see `tests/results/` |

**Rules:** a test may only be marked PASS if the command actually ran and exited 0
(spec §20). Results are logged in `tests/results/` with date + environment.
Hardware-in-the-loop tests (needs assembled board): UART loopback, MCP presence,
ADC sanity, full power lifecycle — added in Phase 9.

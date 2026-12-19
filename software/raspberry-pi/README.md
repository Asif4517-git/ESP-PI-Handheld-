# software/raspberry-pi — Linux side (Raspberry Pi Zero 2 W)

| Component | Path | Status |
|---|---|---|
| **esppi-hub** (UART owner, uinput gamepad, socket API) | `hub/` | ✅ code + unit tests pass (no hardware run yet) |
| **esppi-power** (SHUTDOWN_REQ → ACK → graceful halt) | `power-service/` | ✅ code; `--dry-run` mode for bench |
| **esppi-monitor** (real telemetry → `/run/esppi/telemetry.json`) | `hardware-monitor/` | ✅ code + host smoke test |
| **Launcher** (320×240 console UI) | `launcher/` | 🟡 menu model only — SDL2 loop is Phase 6 (P2) |
| **Boot config** (`config.txt` candidates) | `config/` | 🟡 all lines marked VERIFY — no hardware run |

Design rule: **only `esppi-hub` opens the serial port.** Everything else talks to
it over `/run/esppi/hub.sock` (JSON lines) — see `docs/SOFTWARE_ARCHITECTURE.md`.

OS recommendation: Raspberry Pi OS **Lite** (64-bit) — rationale in the
architecture doc §4.1. Emulator plan + measured-performance checklist in
`docs/DEVELOPMENT_CHECKLIST.md` Phase 5.

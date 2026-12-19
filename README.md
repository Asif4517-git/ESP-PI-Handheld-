# ESP-PI-Handheld-

**ASIF | HANDHELD V1** — a custom dual-processor handheld console combining a Raspberry Pi Zero 2 W
(Linux, emulation, UI, audio, USB) with an ESP32 38-pin DevKit (buttons, joysticks, battery telemetry,
power management, fan, expansion) on one removable-module carrier PCB.

> **Current revision: Rev C — routed engineering preview. Do not fabricate or power.**
> The KiCad project is in [`hardware/kicad/`](hardware/kicad/) (also archived as
> [`releases/Handheld_V1_RevC.zip`](releases/Handheld_V1_RevC.zip)).
> Power system, mechanical fit and on-hardware firmware are still in progress.

**Designed and developed by Asif** · [portfolio](https://asif4517-git.github.io/) ·
**Docs site:** [asif4517-git.github.io/ESP-PI-Handheld-/](https://asif4517-git.github.io/ESP-PI-Handheld-/) (enable GitHub Pages from `/docs` on `main`)

## Status at a glance (2026-12-19)

| | |
|---|---|
| ✅ Verified | BOM=schematic=PCB 47/47 · pin nets 242/242 · Rev B↔C pin map unchanged · protocol 95 checks · firmware logic 33 checks · hub 14 checks — see [`tests/results/`](tests/results/) |
| 🔴 Blockers | H1 power system not selected · H2 all module footprints DRAFT/unmeasured · H3 no mounting holes · H4 display voltage/backlight · H5 no antenna keep-outs |
| ⏳ Next | measure real modules → select power system → `pio run` → Pi image bring-up |

Full audit: [`docs/PROJECT_STATUS_REPORT.md`](docs/PROJECT_STATUS_REPORT.md) ·
Checklist: [`docs/DEVELOPMENT_CHECKLIST.md`](docs/DEVELOPMENT_CHECKLIST.md) ·
Architecture: [`docs/SOFTWARE_ARCHITECTURE.md`](docs/SOFTWARE_ARCHITECTURE.md)

## Repository layout

```
ESP-PI-Handheld-/
├── hardware/
│   ├── kicad/           # complete Rev C KiCad 10 project (open Handheld_V1.kicad_pro)
│   ├── bom/             # BOM gap analysis
│   ├── verification/    # measurement worksheet + pre-fab review checklist
│   ├── power/           # external power-system requirements (blocker H1)
│   ├── schematics/      # pointers to PDF + routed SVG views
│   ├── gerbers/         # intentionally empty until sign-off
│   └── assembly/        # Phase 8 placeholder
├── firmware/esp32/      # PlatformIO project (modular: input/com/power/hw/util)
├── software/raspberry-pi/
│   ├── hub/             # esppi-hub — the only UART owner; uinput gamepad; socket API
│   ├── power-service/   # SHUTDOWN_REQ → ACK → graceful halt
│   ├── hardware-monitor/# real telemetry → telemetry.json (never fabricated values)
│   ├── launcher/        # 320×240 console UI (menu model now, SDL2 loop = Phase 6)
│   └── config/          # config.txt candidates — every line marked VERIFY
├── protocol/            # SPEC.md + frames.py + frames.c (cross-tested)
├── tests/               # host tests, hub tests, results log
├── scripts/             # parity checks + pins.h generator
├── docs/                # status report, architecture, checklist + GitHub Pages site
├── enclosure/           # Phase 10 placeholder
├── assets/, releases/
└── README.md
```

## Run the tests (no hardware needed)

```bash
python3 protocol/cross_test.py        # Python ↔ C protocol: 95 checks
bash tests/run_host_tests.sh          # firmware logic: 33 checks
python3 tests/test_hub.py             # Pi hub: 14 checks
python3 scripts/check_bom_parity.py   # BOM = sch = PCB
python3 scripts/check_pin_net_parity.py
```

## Safety

- Never attach a raw LiPo to J8/J9/J10/J11 — charging/protection live in a **not-yet-selected**
  external protected system (`hardware/power/REQUIREMENTS.md`).
- The battery subsystem must be reviewed by a qualified person before physical assembly.
- No claim on this repo implies fabricated hardware or tests that were not actually run.

---

**Designed and developed by Asif** — [asif4517-git.github.io](https://asif4517-git.github.io/)
Repository: [github.com/Asif4517-git/ESP-PI-Handheld-](https://github.com/Asif4517-git/ESP-PI-Handheld-)

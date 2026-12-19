# ESP-PI-Handheld-

**ASIF | HANDHELD V1** — a custom dual-processor handheld console combining a Raspberry Pi Zero 2 W (Linux, emulation, UI) with an ESP32 38-pin DevKit (buttons, joysticks, battery telemetry, power management, expansion).

> **Current revision: Rev C — routed engineering preview. Do not fabricate or power.**
> The KiCad project lives in [`Handheld_V1_RevC.zip`](Handheld_V1_RevC.zip). Power system, mechanical fit, and firmware are still in progress — see the status report before using anything.

## Project status (Phase 1 audit — 2026-12-19)

| | |
|---|---|
| 📋 [Project status report](docs/PROJECT_STATUS_REPORT.md) | Full audit of Rev C: what exists, what's verified, what's missing |
| 🏗️ [Software architecture](docs/SOFTWARE_ARCHITECTURE.md) | Proposed firmware / protocol / Pi services design |
| ✅ [Development checklist](docs/DEVELOPMENT_CHECKLIST.md) | Prioritized roadmap, Phase 1 → Phase 11 |

**Top blockers:** external protected power system not selected · all plug-in footprints are DRAFT (unmeasured) · no mounting holes · firmware not started.

## Repository layout (target)

```
ESP-PI-Handheld-/
├── hardware/      # KiCad project, schematics, BOM, verification reports
├── firmware/      # ESP32 (PlatformIO)
├── software/      # Raspberry Pi services + launcher
├── protocol/      # ESP32 ↔ Pi UART protocol spec
├── docs/          # Status, pin guide, roadmap, GitHub Pages site
├── tests/         # Unit tests + hardware-in-loop scripts
└── releases/      # Tagged artifacts
```

## Documentation in the hardware release

The Rev C ZIP contains `Pin_Guide.html` (offline pin reference), `pin_assignments.csv`, `BOM_draft.csv`, `erc.txt` / `drc.txt`, schematic PDF, and routed SVG views.

---

**Designed and developed by Asif** — [asif4517-git.github.io](https://asif4517-git.github.io/)
Repository: [github.com/Asif4517-git/ESP-PI-Handheld-](https://github.com/Asif4517-git/ESP-PI-Handheld-)

# Physical measurement worksheet — fill with calipers on your PC/bench

**Purpose:** every `_DRAFT` footprint in Rev C is unverified. Record real readings here; anything that differs from the footprint → fix the footprint in KiCad **before** ordering.
**Date measured by:** ________ · **Modules on hand:** ________

## Modules

| # | Item | Footprint assumption (Rev C) | Real measurement | Match? |
|---|---|---|---|---|
| M1 | ESP32 38-pin DevKit | header rows **25.4 mm** apart, 2.54 mm pitch | row spacing: ____ mm; total length: ____ mm; width: ____ mm; USB connector side: ____ | ☐ |
| M2 | Raspberry Pi Zero 2 W | standard 40-pin, mounting holes: **none drilled on carrier** | hole positions vs carrier: ____ (plan M3/M2.5 holes — see REVIEW_CHECKLIST H-3) | ☐ |
| M3 | TFT 2.4″ ILI9341 v1.1 | 77.18 × 42.72 mm, 14-pin header, pin 1 at (55.0, 20.49) mm front | outline: ____ × ____ mm; header offset from edges: ____/____ mm; hole pattern: ____ | ☐ |
| M4 | KY-023 joystick L | 34 × 26 mm + header clearance, 5-pin | outline: ____ × ____ mm; header position: ____; **mounting hole positions:** ____ (none assumed per release README) | ☐ |
| M5 | KY-023 joystick R | same | same | ☐ |
| M6 | SPI microSD module | 42 × 24 mm, 6-pin; **J6 rotated 180° in Rev C**; card opening ~0.5 mm inside outline | outline: ____ × ____ mm; card travel direction: ____; does card clear enclosure edge: ☐ yes ☐ no | ☐ |
| M7 | SmartElex MAX98357A | **25 × 25 mm clearance only — not a verified dimension** | real outline: ____ × ____ mm; 7-pin header position: ____ | ☐ |
| M8 | Tactile switches (12) | SW_PUSH_6mm four-leg paired footprint | leg pitch: ____ mm; fits footprint: ☐ yes ☐ no; removable-button requirement met: ☐ yes ☐ no | ☐ |
| M9 | 5 V fan | on/off only | dims: ____; current idle/running: ____ mA; stall current: ____ mA | ☐ |
| M10 | Speaker | 4–8 Ω assumed | impedance: ____ Ω; power rating: ____ W | ☐ |
| M11 | OTG harness (Pi micro-USB → J14) | 4-wire, provisional | connector heights/strain: ____ | ☐ |
| M12 | Battery + power manager (H1) | not selected | see `../power/REQUIREMENTS.md` checklist | ☐ |

## Board-level

| Item | Measurement | OK? |
|---|---|---|
| Carrier outline vs enclosure budget | 184.00 × 102.00 mm (from Edge.Cuts — confirmed from files) | ☐ fits target shell |
| Antenna zones: Pi Zero 2 W | antenna area location on installed module: ____ | ☐ no copper/module violation |
| Antenna zone: ESP32 module antenna end | ____ | ☐ |
| USB ports reachable through enclosure | Pi micro-USB, ESP32 micro-USB, USB-A, USB-C (manager) | ☐ |
| microSD slots reachable without opening | Pi slot, ESP32 module slot (J6 card) | ☐ |

*No result may be marked OK without physically checking it (spec §20).*

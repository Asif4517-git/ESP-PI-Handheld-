# BOM gap analysis — Rev C

Source of truth for placed parts: [`../kicad/BOM_draft.csv`](../kicad/BOM_draft.csv) (47 line items — verified matching schematic & PCB, 2026-12-19).

This file lists what is **missing from that BOM** to build a complete unit. Quantities below are derived from PCB footprints (facts); part numbers are **TBD — decide on your PC**, not invented here.

## A. Missing orderable line items

| # | Item | Qty | Derivation | Notes |
|---|---|---|---|---|
| 1 | 2×20 female header / socket strip, 2.54 mm (Pi Zero 2 W) | 1 set | J1 footprint, 40 pins | Socket height determines module standoff clearance — pick after measuring module underside |
| 2 | 2×19 female socket strips, 2.54 mm (ESP32 38-pin DevKit) | 1 set | J2 footprint, 38 pins, 25.4 mm row spacing | **Measure real DevKit row spacing first** (some clones differ from 25.4 mm) |
| 3 | 1×14 female header, 2.54 mm (TFT module) | 1 | J3 footprint | Verify TFT module is 14-pin, correct orientation |
| 4 | 1×5 female header ×2 (KY-023 joysticks) | 2 | J4, J5 | Check module header side/height |
| 5 | 1×6 female header (SPI SD module) | 1 | J6 | Card opening must reach enclosure edge (J6 rotated in Rev C — verify) |
| 6 | 1×7 female header (SmartElex MAX98357A) | 1 | J7 | Only 25×25 mm clearance reserved — confirm real module size |
| 7 | Tactile switches 6 mm four-leg, matched to footprint | 12 | SW1–SW12 | Footprint flagged DRAFT — verify leg pitch before ordering |
| 8 | USB ESD protection array (USBLC6-2SC6 or equiv.) | 1 | D+/D− at J15 | *Proposed* — decide during USB review (blocker H6); schematic change required |
| 9 | Test points (loop/through-hole) | ≥4 | — | Suggested: 5V_STANDBY, 5V_PI_SWITCHED, ESP_3V3, GND (spec §5) |
| 10 | Mounting holes / standoffs M2.5 or M3 | TBD | **4x M2.5 NPTH holes H1–H4 on PCB (Rev C1)** | Blocker H3 resolved on the board; standoff/screw hardware + enclosure positions still TBD (corners offset around J13/J6) |
| 11 | Pi micro-USB OTG → 4-wire harness (to J14) | 1 | J14 | Strain relief + connector orientation to verify |
| 12 | Enclosure fan (5 V, 2-wire) | 1 | J12 | Current must be measured before MOSFET/trace sign-off |
| 13 | Speaker, 4–8 Ω suitably rated | 1 | Amp screw terminal | Impedance/power still TBD (project README) |
| 14 | Protected LiPo + power manager module | 1 | J8/J9/J10/J11 | **Blocker H1** — see [`../power/REQUIREMENTS.md`](../power/REQUIREMENTS.md) |

## B. Already flagged in release BOM (no action, just noted)
- C4 is 10 µF **10 V** in 0805 — OK on a 3.3 V rail, but confirm voltage derating with the chosen capacitor series.
- All SMD parts are 0805/SOIC/SOT-23/SMA/VSSOP — JLCPCB-assembly-friendly (spec §5).

## C. Change-control rule
Any BOM edit = new revision note in `kicad/README.md` "Rev C changes" style log. Never silently change parts (spec §20).

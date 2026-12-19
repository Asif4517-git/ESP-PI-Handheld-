# Pre-fabrication review checklist — Rev C → Rev D

Mirrors spec §18. **Tick only with evidence** (file, photo, test result, or reviewer sign-off). A green DRC does not prove electrical function.

## A. Files & parity
- [ ] Open `Handheld_V1.kicad_pro` (repository root since Rev C1) in **KiCad 10** on a real machine (audit env had no KiCad — release-file reports were not re-run)
- [ ] Re-run **ERC** → archive new `erc.txt` with date
- [ ] Re-run **DRC** (include courtyard checks now — they were ignored) → archive `drc.txt`
- [ ] Schematic ↔ PCB netlist parity re-checked
- [ ] `scripts/check_bom_parity.py` passes (BOM = schematic = PCB refs)
- [ ] `scripts/check_pins_header.py` passes (firmware `pins.h` = `pin_assignments.csv`)

## B. Footprints & mechanics (after `MEASUREMENTS.md` is filled)
- [ ] All six `_DRAFT` footprints signed off against real modules (M1–M8)
- [ ] Joystick mounting patterns + header orientation correct
- [ ] J6 card access confirmed (Rev C 180° rotation) at enclosure edge
- [ ] ESP32 header dimensions verified on the actual clone board
- [ ] Pi header/socket orientation + module clearance verified
- [ ] **Mounting holes added** (currently 0 on PCB) + standoffs specified
- [ ] Button footprints verified; removable-button strategy decided
- [ ] USB connector orientation/outlet + microSD slot access confirmed

## C. Electrical review (manual — ERC cannot do this; all symbol pins are `passive`)
- [ ] TFT VCC 5 V compatibility confirmed for the exact module
- [ ] TFT LED pin current measured; backlight high-side (Pi 3.3 V + AO3401A) load acceptable — else redesign to 5 V domain
- [ ] Backlight polarity documented for software: **BCM23 low = ON** (verified from Rev C netlist)
- [ ] Display logic voltage vs SPI levels confirmed
- [ ] External SD module logic levels = 3.3 V confirmed; standby-drain measured (module sits on `5V_STANDBY`)
- [ ] MAX98357A module pin order vs J7 confirmed (GAIN/SD defaults acceptable)
- [ ] Speaker impedance/power finalized; amp thermal check
- [ ] MOSFET pinouts vs footprint (AO3400A/AO3401A SOT-23 G-S-D) — **verify against datasheet, footprint, and physical part**
- [ ] TXU0202: voltage compatibility, power-off isolation (Ioff), OE behavior across rail sequencing — tested with real rails
- [ ] UART across power states tested (Pi off / ESP asleep combinations)
- [ ] MCP23017 pull-up loading with gauge module on shared I2C bus; address conflict check (gauge ≠ 0x20)
- [ ] GPIO36/39 input-only note present in expansion docs (no internal pulls)
- [ ] Power budget: 1.04 mm tracks / 0.3 mm vias vs real currents; IR drop & temperature rise calculated
- [ ] JP1 back-feed behavior tested with the actual DevKit (5V pin ↔ USB wiring)
- [ ] Battery subsystem reviewed by a qualified person **before any assembly** (spec §7)

## D. Layout / RF / USB
- [ ] Antenna keep-out zones added for Pi + ESP32 (none exist now)
- [ ] USB D+/D− return path review; ESD decision implemented or explicitly accepted
- [ ] USB VBUS current budget from Pi OTG measured with target peripherals
- [ ] Ground planes, decoupling, copper pour connectivity re-inspected after edits
- [ ] Silkscreen readability (≥0.81 mm text claimed — spot-check crowded areas incl. the 12 fab-layer fallback labels: R8.2, U1.18–23/25/26/28, U2.3, U2.7)

## E. Outputs (only after A–D)
- [ ] Gerbers + drill + map reviewed in a third-party viewer
- [ ] BOM final (incl. `../bom/BOM_gaps.md` items resolved) with real LCSC/MPN numbers
- [ ] CPL / pick-and-place file checked against board origin & rotation
- [ ] Fab notes (2-layer, 1.6 mm, 0.16/0.15 mm rules) confirmed with manufacturer
- [ ] **Manufacturing status honestly documented — no "working" claims before a tested prototype** (spec §18)

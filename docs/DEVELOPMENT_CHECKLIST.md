# ASIF | HANDHELD V1 — Prioritized Development Checklist

**Created:** 2026-12-19 · Phase 1 output. Every item is unchecked until evidence exists — check it only with a link to the commit, file, or test result that proves it.

Legend: **P0** = blocks everything downstream · **P1** = needed for first power-on · **P2** = needed for playable prototype · **P3** = polish/release · ⏸ = waiting on a decision only you can make (marked ⓘ)

---

## Phase 1 — Project audit ✅ (this report cycle)

- [x] Inspect repository, locate Rev C KiCad project → `Handheld_V1_RevC.zip` (commit `a0ca056`)
- [x] Read pin guide / `pin_assignments.csv` / BOM / ERC / DRC
- [x] Compare Rev B (brief) vs Rev C → **no pin changes** (see `docs/PROJECT_STATUS_REPORT.md` §5)
- [x] Identify missing files & specs (repo structure, power system, mechanical data)
- [x] Produce status report, blockers, architecture, checklist

## Phase 2 — Repository & documentation foundation

- [ ] **P0** Restructure repo per spec §16: extract ZIP → `hardware/kicad/`, keep original ZIP, add `firmware/`, `software/`, `protocol/`, `docs/`, `tests/`, `scripts/`, `enclosure/`, `releases/` skeletons ⏸ *go-ahead from you (major change)*
- [ ] **P0** Write real `README.md` (overview, status badges, credit: *Designed and developed by Asif*, link to portfolio)
- [ ] **P1** `docs/pin-guide.html` ported from `Pin_Guide.html` for GitHub Pages (spec §17)
- [ ] **P1** Enable GitHub Pages (`asif4517-git.github.io/ESP-PI-Handheld-/`) ⏸ requires Pages settings
- [ ] **P2** Docs site build (spec §17 pages: index, hardware, software, roadmap) — static, dark engineering theme, *concept renders clearly labeled, no invented verification results*
- [ ] **P3** `releases/` tagging scheme + changelog discipline

## Phase 3 — Hardware validation (spec §18) 🔴 critical path

- [ ] **P0** ⏸ **Select the power system** (blocker H1): write `hardware/power/REQUIREMENTS.md` — regulated 5 V out, switched Pi branch, play-while-charging, standby draw, J8/J9/J10/J11 interface definition, capacity for 4–5 h target → then choose and review a candidate module. *Never attach a raw cell to J11/J8/J9.*
- [ ] **P0** **Physical measurement session** → `hardware/verification/MEASUREMENTS.md`: ESP32 header row spacing (≠25.4 mm on some clones), TFT hole pattern & module thickness, joystick mounting holes + header orientation, SD module (the J6-rotated one — card must clear enclosure edge), amp module size, fan dims/current, speaker impedance/power
- [ ] **P0** **Button mechanics**: verify SW_PUSH_6mm legs fit intended sockets/carriers; decide fixed vs removable buttons (spec §5)
- [ ] **P0** Independent **schematic review** vs datasheets (MCP23017, TXU0202, AO3400A/3401A, SS14, ILI9341 module) — ERC can't help (all pins `passive`)
- [ ] **P1** **TFT voltage compatibility** (5 V on VCC?) + **backlight LED current** → decide whether backlight high-side stays on Pi 3.3 V (blocker H4)
- [x] **P1** Add **mounting holes** (blocker H3) — **DONE 2026-12-19 (Rev C1)**: H1 (36,40) H2 (198,52) H3 (26,116) H4 (198,116), M2.5 NPTH 2.7 mm, board-only footprints, >=2 mm copper / >=4 mm edge clearance verified by `scripts/apply_rev_c1.py`. Corner positions offset around J13/J6 — confirm against the enclosure.
- [x] **P1** Add **antenna keep-out zones** for Pi + ESP32 (blocker H5) — **DONE 2026-12-19 (Rev C1)**: `PI_ANTENNA_KEEPOUT` (110–126.5, 44.6–56.6) and `ESP32_ANTENNA_KEEPOUT` (136.5–141, 82.5–100), F.Cu+B.Cu, zero copper inside; `/BTN_MENU` re-routed around the ESP zone (routing change only, same net/endpoints). Positions derived from references, not measurement — physical confirmation still required.
- [ ] **P1** **USB review**: ESD part decision, VBUS current budget from Pi OTG, D+/D− return-path/layout pass, strain relief for OTG harness (blocker H6)
- [ ] **P1** Power-distribution IR-drop/thermal check with real load estimates (1.04 mm traces, 0.3 mm vias, no power pour)
- [ ] **P1** Complete **BOM**: female sockets/headers (Pi 2×20, ESP32 2×19, TFT 14, joy 2×5, SD 6, amp 7), ESD, test points, mounting hardware, speaker/fan/battery as separate lines
- [ ] **P2** Re-run **ERC/DRC in KiCad 10** (locally or CI) after changes; archive reports with dates — don't rely only on release-file claims
- [ ] **P2** Schematic ↔ PCB ↔ BOM parity script (47/47/47 today — keep it that way automatically)
- [ ] **P2** Silkscreen/assembly drawing review; JLCPCB-fab file generation **only after** the above
- [ ] **P3** Enclosure CAD around *measured* PCB + modules (after Phase 8 fit check)

## Phase 4 — ESP32 firmware foundation (spec §11)

- [ ] **P1** PlatformIO project skeleton per `docs/SOFTWARE_ARCHITECTURE.md` §3 (modular dirs, `pins.h` generated from `pin_assignments.csv`)
- [ ] **P1** MCP23017 driver + 13-button input manager with per-key debounce; **pull-ups enabled in firmware** (spec: active-low)
- [ ] **P1** Joystick reading: ADC1 channels 32–35, calibration (min/center/max stored in NVS), adjustable dead zones, light smoothing
- [ ] **P1** UART protocol encode/decode + CRC16 with host-side test vectors (`protocol/`)
- [ ] **P1** Heartbeat + FW_VERSION + link-loss behavior
- [ ] **P1** Serial debug logging + `selftest` command (MCP/gauge/SD presence)
- [ ] **P2** Power state machine (GPIO27 long-press, deep-sleep wake, PI_ENABLE sequencing) — validate against chosen power manager
- [ ] **P2** Battery telemetry driver (I2C on J11) once gauge module selected; graceful "absent" handling
- [ ] **P2** Fan control (GPIO26, manual + temperature-triggered rule), SD file management
- [ ] **P2** Watchdog + NVS config storage + firmware version reporting
- [ ] **P2** **Bluetooth investigation** (spec §14): Wi-Fi works, BT reportedly doesn't — start with stock `BluetoothSerial` example on the actual module, check coexistence, antenna, and whether the DevKit clone has BT disabled. Document findings; don't assume hardware fault.
- [ ] **P3** Hardware self-test menu items exposed over protocol for the Pi's ESP32 Tools screen

## Phase 5 — Raspberry Pi foundation (spec §9)

- [ ] **P1** OS decision recorded (recommendation: **Raspberry Pi OS Lite 64-bit**) with boot-time/RAM measurements
- [ ] **P1** Display bring-up: SPI0 (MOSI 10, SCLK 11, CE0 8) + DC 25 / RESET 24 / **backlight 23 active-low**; try `dtoverlay=ili9341`, benchmark vs `fbcp-ili9341`
- [ ] **P1** I2S audio to MAX98357A (GPIO 18/19/21) — identify working overlay, test tone
- [ ] **P1** `esppi-hub` daemon: serial owner, CRC link, **uinput virtual gamepad** ("ASIF Handheld Pad"), Unix socket API
- [ ] **P1** `esppi-power` systemd service (SHUTDOWN_REQ → graceful poweroff → ACK)
- [ ] **P1** `esppi-monitor` telemetry JSON (real values only — no fabricated sensors, spec §15)
- [ ] **P1** USB host mode: verify OTG harness → J15 works with keyboard/mouse/flash drive; measure available current
- [ ] **P2** Emulator cores installed + **measured** FPS per system (NES→PS1; N64 experimental) — record real numbers
- [ ] **P2** Save states, controller config per system

## Phase 6 — Custom launcher UI (spec §13)

- [ ] **P2** SDL2 skeleton at 320×240, dark theme, D-pad navigation, status bar fed by `telemetry.json`
- [ ] **P2** Main menu (8 items per spec), Settings screen, Power screen (shutdown/restart via hub)
- [ ] **P2** Games: library scan, console categories, search, favourites, recently played, cover art (real assets only)
- [ ] **P2** ESP32 Tools screen (GPIO monitor, I2C scanner, UART terminal, Wi-Fi/BT **passive** discovery, self-test) — all routed through hub; wireless tools passive/authorized only
- [ ] **P3** Music, File Manager, Applications screens
- [ ] **P3** Performance pass: startup time, RAM ceiling, animation budget

## Phase 7 — Power management integration

- [ ] **P0** *(inside Phase 3 H1)* manager selected & reviewed — battery subsystem validated by a qualified reviewer before any physical assembly (spec §7)
- [ ] **P2** Full lifecycle test: wake, graceful shutdown, forced low-battery shutdown, play-while-charging, standby drain measurement
- [ ] **P2** UART-across-power-states verification (TXU0202 isolation under real rail sequencing)
- [ ] **P3** Runtime characterization vs 4–5 h target

## Phase 8 — Prototype manufacturing (spec §18)

- [ ] **P2** Footprint verification against measurements (every `_DRAFT` footprint signed off)
- [ ] **P2** Gerbers + drill + BOM + CPL (pick-and-place) generated from final KiCad 10 project
- [ ] **P2** Independent layout review (antenna, USB, power, thermal, silkscreen readability)
- [ ] **P3** Order JLCPCB assembly for SMD parts; THT modules hand-installed

## Phase 9 — Physical bring-up

- [ ] **P2** Power-on with regulated bench supply **before** any battery (per README)
- [ ] **P2** Subsystem-by-subsystem test log in `tests/results/` (ESP first, then Pi, then link, then audio/display/controls)
- [ ] **P3** Integrated soak test; only then declare "working"

## Phase 10 — Enclosure

- [ ] **P3** CAD around measured PCB, screen, joysticks, battery, speaker, fan, port cutouts, SD access without opening (J6 edge requirement)

## Phase 11 — Release

- [ ] **P3** GitHub release: hardware files, firmware, software, docs, photos of the real prototype
- [ ] **P3** Roadmap page with honest status; version history maintained

---

### Standing rules (spec §20) — apply to every item above
Inspect before modifying · no invented specs · no silent GPIO/BOM changes · keep revision history · modular code · document assumptions · *never claim a test passed unless it was actually run* · ask before major hardware changes · never publish credentials.

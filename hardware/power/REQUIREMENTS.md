# Power system requirements — external protected manager (blocker H1)

**Status:** DRAFT for selection · **Created:** 2026-12-19 · **Author:** audit (Phase 1)
Nothing on the carrier PCB charges or protects a cell — this is intentional (Rev C README). This document defines what the *finished* battery/power system must do so J8/J9/J10/J11 can stop being "provisional".

> ⚠️ Never connect a raw LiPo to J8, J9, J10 or J11. Have a qualified reviewer validate the selected system before physical assembly (spec §7).

## 1. Electrical requirements

| # | Requirement | Value / notes |
|---|---|---|
| P1 | Output `5V_STANDBY` (→ J8) | Regulated 5 V, **always on** while battery has charge — feeds ESP32 via JP1, SD module, fuel gauge |
| P2 | Output `5V_PI_SWITCHED` (→ J9) | Regulated 5 V, switched by manager per `EN_3V3_LOGIC`; current ≥ Pi Zero 2 W recommended supply class (5 V/2.5 A rating) **plus** display, amplifier, fan, USB peripherals budget |
| P3 | Enable input (← J10) | 3.3 V logic, active-high (assumed — **confirm against chosen module**); default state must be OFF (matches R5 100k pull-down on GPIO25) |
| P4 | Telemetry (→ J11) | 3.3 V I2C (SDA/SCL, shared with MCP23017 @0x20 — gauge must not use 0x20), percent/charging status; gauge part TBD |
| P5 | Charging input | USB-C to the **manager**, not the carrier; charge-while-playing supported |
| P6 | Protection | Over-charge, over-discharge, over-current, short-circuit — integrated in the selected pack/manager |
| P7 | Standby draw | System in standby = ESP32 deep sleep + gauge + SD module (note: J6 SD module is on `5V_STANDBY` and always powered — measure its contribution, consider switching in a future revision) |
| P8 | Runtime target | 4–5 hours (user goal) — capacity = measured consumption × margin; **estimate only until characterized** |

## 2. Sequencing requirements (must match firmware power state machine)

1. Battery connected → `5V_STANDBY` present → ESP32 boots → self-test → asserts `PI_ENABLE` (GPIO25, active-high, pulled low at boot).
2. Manager sees enable → closes `5V_PI_SWITCHED` → Pi boots.
3. Long power key → ESP sends `SHUTDOWN_REQ` → Pi acks → ESP drops `PI_ENABLE` → manager opens Pi rail → ESP deep-sleeps (wake on GPIO27).
4. Low battery → ESP forces same path autonomously.
5. Failure mode: enable line floating/faulted ⇒ Pi rail must default **OFF**.

## 3. Selection checklist (fill in when evaluating candidates)

- [ ] Candidate module name / link / price:
- [ ] Supports simultaneous charge + load (power-path)?
- [ ] `5V_STANDBY` current capability (mA):
- [ ] `5V_PI` switched current capability (A):
- [ ] Enable logic: level ____ polarity ____ default ____
- [ ] I2C telemetry: chip ____ address ____ (≠0x20)
- [ ] Quiescent/standby current (mA):
- [ ] Cell connector type + polarity protection:
- [ ] Physical size (fits enclosure?):
- [ ] Reviewed by (name/date):

## 4. Open questions
- Does the manager latch the Pi rail or follow the enable line? (affects J10 semantics)
- Play-while-charging pass-through topology — does `5V_PI` stay regulated during charge?
- Is a separate 3.3 V rail ever needed on J10/J11, or is 3.3 V taken from ESP_3V3 (as drawn)?

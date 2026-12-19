#!/usr/bin/env python3
"""Generate firmware/esp32/src/config/pins.h from hardware/kicad/pin_assignments.csv.

Single source of truth = released Rev C pin data. Never edit pins.h by hand;
re-run this script and commit both files together.

Run:  python3 scripts/gen_pins_header.py
      python3 scripts/check_pins_header.py   (regenerates to a temp buffer and diffs)
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "hardware" / "kicad" / "pin_assignments.csv"
OUT_PATH = ROOT / "firmware" / "esp32" / "src" / "config" / "pins.h"

HEADER = """/* pins.h — GENERATED FILE, DO NOT EDIT.
 * Source: hardware/kicad/pin_assignments.csv (Rev C, released 2026-12-19)
 * Regenerate: python3 scripts/gen_pins_header.py
 *
 * ASIF | HANDHELD V1 — ESP32 38-pin DevKit carrier pin map.
 */
#pragma once

#include <stdint.h>

/* ---- ESP32 module nets (J2) -------------------------------------------- */
"""

FOOTER = """
/* ---- Raspberry Pi BCM reference (J1) — Pi-side software only ----------- */
#define PI_PIN_MOSI        10u
#define PI_PIN_MISO        9u
#define PI_PIN_SCLK        11u
#define PI_PIN_CS          8u
#define PI_PIN_RESET       24u
#define PI_PIN_DC          25u
#define PI_PIN_BACKLIGHT   23u   /* active-LOW: 0 = backlight on (Rev C Q2 net) */
#define PI_PIN_I2S_BCLK    18u
#define PI_PIN_I2S_LRCLK   19u
#define PI_PIN_I2S_DOUT    21u
#define PI_PIN_UART_TX     14u
#define PI_PIN_UART_RX     15u

/* ---- MCP23017 (U1) button map, I2C address 0x20 (A0-A2 = GND) --------- */
#define MCP23017_ADDR      0x20
#define MCP_BTN_UP_BIT     0   /* GPA0 */
#define MCP_BTN_DOWN_BIT   1   /* GPA1 */
#define MCP_BTN_LEFT_BIT   2   /* GPA2 */
#define MCP_BTN_RIGHT_BIT  3   /* GPA3 */
#define MCP_BTN_A_BIT      4   /* GPA4 */
#define MCP_BTN_B_BIT      5   /* GPA5 */
#define MCP_BTN_X_BIT      6   /* GPA6 */
#define MCP_BTN_Y_BIT      5   /* GPB5 */
#define MCP_BTN_START_BIT  0   /* GPB0 */
#define MCP_BTN_SELECT_BIT 1   /* GPB1 */
#define MCP_BTN_MENU_BIT   2   /* GPB2 */
#define MCP_BTN_L3_BIT     3   /* GPB3 */
#define MCP_BTN_R3_BIT     4   /* GPB4 */
#define MCP_PORT_A         0x12  /* GPIOA register */
#define MCP_PORT_B         0x13  /* GPIOB register */

/* ---- Board-level constants -------------------------------------------- */
#define ESP_ADC_JOY_L_X    32   /* ADC1_CH4 */
#define ESP_ADC_JOY_L_Y    33   /* ADC1_CH5 */
#define ESP_ADC_JOY_R_X    34   /* ADC1_CH6 (input-only) */
#define ESP_ADC_JOY_R_Y    35   /* ADC1_CH7 (input-only) */
"""


def esp_nets(csv_path: Path) -> dict[str, tuple[str, str]]:
    """net -> (gpio token, pin name) for rows of J2 (ESP32)."""
    out: dict[str, tuple[str, str]] = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["Reference"].strip() != "J2":
                continue
            net = row["Net"].strip()
            name = row["Pin name"].strip()
            if net in ("NC", ""):
                continue
            m = re.match(r"(?:VP_|VN_)?GPIO(\d+)", name) or re.match(r"GPIO(\d+)", name)
            if not m:
                continue  # e.g. GND
            out[net] = (m.group(1), name)
    return out


def generate(csv_path: Path) -> str:
    nets = esp_nets(csv_path)
    lines = [HEADER]
    for net in sorted(nets):
        gpio, name = nets[net]
        macro = "PIN_" + re.sub(r"[^A-Za-z0-9]+", "_", net).upper()
        lines.append(f"#define {macro:<22} {gpio}u  /* J2 {name} -> {net} */\n")
    lines.append(FOOTER)
    return "".join(lines)


def main() -> int:
    text = generate(CSV_PATH)
    if "--check" in sys.argv:
        current = OUT_PATH.read_text(encoding="utf-8") if OUT_PATH.exists() else ""
        if current == text:
            print("PASS pins.h is up to date with pin_assignments.csv")
            return 0
        print("FAIL pins.h differs from pin_assignments.csv — run scripts/gen_pins_header.py")
        return 1
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(text, encoding="utf-8")
    n = text.count("#define PIN_")
    print(f"wrote {OUT_PATH.relative_to(ROOT)} ({n} ESP32 net pins)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

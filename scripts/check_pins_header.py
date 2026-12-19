#!/usr/bin/env python3
"""Verify firmware/esp32/src/config/pins.h matches hardware/kicad/pin_assignments.csv."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_pins_header as g

text = g.generate(g.CSV_PATH)
current = g.OUT_PATH.read_text(encoding="utf-8") if g.OUT_PATH.exists() else ""
if current == text:
    print("PASS pins.h is up to date with pin_assignments.csv")
    sys.exit(0)
print("FAIL pins.h differs from pin_assignments.csv — run scripts/gen_pins_header.py")
sys.exit(1)

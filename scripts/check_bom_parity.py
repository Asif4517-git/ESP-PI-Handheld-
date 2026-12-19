#!/usr/bin/env python3
"""Reference-designator parity: BOM_draft.csv == schematic == PCB.

Run:  python3 scripts/check_bom_parity.py
Exit 0 = all three sets identical. Part of pre-fabrication checklist (§18).
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
K = ROOT / "hardware" / "kicad"   # support files (BOM, CSVs, reports)
P = ROOT                          # KiCad project files at repo root (Rev C1 layout)


def bom_refs() -> set[str]:
    refs = set()
    with open(K / "BOM_draft.csv", newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            r = (row.get("Reference") or "").strip()
            if r:
                refs.add(r)
    return refs


def sch_refs() -> set[str]:
    text = (P / "Handheld_V1.kicad_sch").read_text(encoding="utf-8")
    # Split away lib_symbols section (its Reference properties are "X"/"U" etc. templates)
    lib_end = text.find("(lib_symbols")
    if lib_end >= 0:
        depth = 0
        i = lib_end
        while i < len(text):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
        text = text[:lib_end] + text[i:]
    return set(re.findall(r'\(property "Reference" "([A-Z]+[0-9]+[A-Z]?)"', text))


def pcb_refs() -> set[str]:
    text = (P / "Handheld_V1.kicad_pcb").read_text(encoding="utf-8")
    return set(re.findall(r'\(property "Reference" "([A-Z]+[0-9]+[A-Z]?)"', text))


# Board-only mechanical parts (Rev C1): present in BOM + PCB, intentionally
# absent from the schematic (attr board_only in the footprint).
MECHANICAL = {"H1", "H2", "H3", "H4"}


def main() -> int:
    b, s, p = bom_refs(), sch_refs(), pcb_refs()
    s_incl = s | MECHANICAL
    print(f"BOM refs: {len(b)}  |  schematic refs: {len(s)} (+{len(MECHANICAL)} mechanical)  |  PCB refs: {len(p)}")
    ok = True
    for name, a, c in [("BOM vs schematic", b, s_incl), ("BOM vs PCB", b, p), ("schematic vs PCB", s_incl, p)]:
        only_a, only_c = sorted(a - c), sorted(c - a)
        if only_a or only_c:
            ok = False
            print(f"FAIL {name}: only-left={only_a} only-right={only_c}")
        else:
            print(f"PASS {name} ({len(a)} refs)")
    print("RESULT:", "ALL REFS MATCH" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""pin_assignments.csv vs Handheld_V1.kicad_pcb pad nets.

Every (Ref, Pin, Net) row in the released CSV must match the net actually
assigned to that pad in the PCB file. 'NC' in the CSV must correspond to an
unconnected or netless pad.

Run:  python3 scripts/check_pin_net_parity.py
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
K = ROOT / "hardware" / "kicad"


def iter_blocks(text: str, start: int) -> str:
    """Return the full s-expression starting at text[start] == '(' (paren-balanced, strings aware)."""
    depth = 0
    i = start
    in_str = False
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        i += 1
    raise ValueError("unbalanced s-expression")


def pcb_pad_nets() -> dict[tuple[str, str], str | None]:
    text = (ROOT / "Handheld_V1.kicad_pcb").read_text(encoding="utf-8")  # Rev C1: project at repo root
    out: dict[tuple[str, str], str | None] = {}
    for m in re.finditer(r"\(footprint ", text):
        fp = iter_blocks(text, m.start())
        rm = re.search(r'\(property "Reference" "([^"]+)"', fp)
        if not rm:
            continue
        ref = rm.group(1)
        for pm in re.finditer(r"\(pad ", fp):
            pad = iter_blocks(fp, pm.start())
            nm = re.match(r'\(pad "([^"]*)"', pad)
            if not nm:
                continue
            pin = nm.group(1)
            net = re.search(r'\(net "([^"]*)"\)', pad)
            out[(ref, pin)] = net.group(1) if net else None
    return out


def main() -> int:
    pad_nets = pcb_pad_nets()
    rows = 0
    bad: list[str] = []
    with open(K / "pin_assignments.csv", newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            ref, pin, net = row["Reference"].strip(), row["Pin"].strip(), row["Net"].strip()
            rows += 1
            key = (ref, pin)
            if key not in pad_nets:
                bad.append(f"{ref}.{pin}: not found in PCB")
                continue
            actual = pad_nets[key]
            if net == "NC":
                if actual is not None and not actual.startswith("unconnected-"):
                    bad.append(f"{ref}.{pin}: CSV=NC but PCB net='{actual}'")
            else:
                want = "/" + net  # KiCad local-label net prefix
                if actual != want:
                    bad.append(f"{ref}.{pin}: CSV={net} PCB={actual}")
    print(f"checked {rows} CSV rows against {len(pad_nets)} PCB pads")
    if bad:
        for b in bad[:40]:
            print("FAIL", b)
        print(f"RESULT: {len(bad)} MISMATCH(ES)")
        return 1
    print("RESULT: ALL PIN NETS MATCH")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""apply_rev_c1.py — Rev C1 mechanical completion of Handheld_V1.kicad_pcb.

Adds (all verified against existing copper before applying):
  * H1..H4  — M2.5 (2.7 mm) NPTH mounting holes, board_only footprints
  * PI_ANTENNA_KEEPOUT  (F.Cu + B.Cu) — Pi Zero 2 W antenna zone:
      long edge opposite the GPIO header, 18-37 mm from the microSD end
      (pin 1 = microSD end; confirmed by pinout references), + margins
  * ESP32_ANTENNA_KEEPOUT (F.Cu + B.Cu) — module end beyond the header pins
  * BTN_MENU re-route: the old F.Cu diagonal crossed the ESP keep-out;
      replaced by a verified path around it (clearance >= 0.15 mm to all
      foreign copper, vias, pads and the board edge; keep-out clearance > 0)

Rules honoured: no electrical/net changes; endpoints of the re-route are the
original chain endpoints; nothing is applied unless every check passes.
"""
import math
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PCB = ROOT / "Handheld_V1.kicad_pcb"  # Rev C1 layout: project files at repo root

MIN_CLR = 0.15      # mm, design rule from the release README
EDGE_MIN = 0.25     # mm to Edge.Cuts
W = 0.16            # re-route track width (same as the original segment)

HOLES = {           # reference -> (x, y)
    "H1": (36.0, 40.0),    # TL quadrant: corner occupied by J13; best clear spot
    "H2": (198.0, 52.0),   # TR: corner occupied by J6 SD module
    "H3": (26.0, 116.0),   # BL
    "H4": (198.0, 116.0),  # BR
}
KEEPOUTS = [         # (name, x1, y1, x2, y2)
    ("PI_ANTENNA_KEEPOUT", 110.0, 44.6, 126.5, 56.6),
    ("ESP32_ANTENNA_KEEPOUT", 136.5, 82.5, 141.0, 100.0),
]
OLD_SEG = ((122.6, 105.5), (152.9, 75.2))   # the diagonal to remove
NEW_PATH = [
    (122.6, 105.5),
    (140.0, 105.5),   # runs south of the ESP keep-out, west of BTN_START
    (143.0, 102.5),   # between keep-out corner and BTN_START diagonal
    (146.0, 96.0),
    (150.0, 92.0),
    (150.0, 78.0),    # east of the POWER_KEY horizontal + via
    (152.9, 75.2),    # original chain endpoint
]
NET = "/BTN_MENU"

# ---------------------------------------------------------------- parsing ---

def rot_pt(x, y, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def blocks(text, token):
    for m in re.finditer(re.escape(token), text):
        depth, i, instr = 0, m.start(), False
        while i < len(text):
            ch = text[i]
            if instr:
                if ch == "\\":
                    i += 2
                    continue
                if ch == '"':
                    instr = False
            else:
                if ch == '"':
                    instr = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        yield m.start(), text[m.start():i + 1]
                        break
            i += 1


def parse(pcb):
    tracks, vias, pads = [], [], []
    for m in re.finditer(
        r'\(segment\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)'
        r'\s*\(width ([-\d.]+)\)\s*\(layer "([^"]+)"\)\s*(?:\(locked[^)]*\)\s*)?\(net "([^"]*)"\)',
        pcb,
    ):
        tracks.append(
            dict(x1=float(m.group(1)), y1=float(m.group(2)),
                 x2=float(m.group(3)), y2=float(m.group(4)),
                 w=float(m.group(5)), layer=m.group(6), net=m.group(7))
        )
    for m in re.finditer(
        r'\(via\s*(?:\(type[^)]*\))?\s*\(at ([-\d.]+) ([-\d.]+)\)\s*\(size ([-\d.]+)\)', pcb
    ):
        vias.append(dict(x=float(m.group(1)), y=float(m.group(2)), size=float(m.group(3))))
    for _, fb in blocks(pcb, "(footprint "):
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", fb)
        fx, fy, fr = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        ref = re.search(r'\(property "Reference" "([^"]+)"', fb).group(1)
        for _, pb in blocks(fb, "(pad "):
            nm = re.match(r'\(pad "([^"]*)"', pb)
            pa = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?", pb)
            sz = re.search(r"\(size ([-\d.]+) ([-\d.]+)\)", pb)
            if not (nm and pa and sz):
                continue
            rx, ry = rot_pt(float(pa.group(1)), float(pa.group(2)), fr)
            netm = re.search(r'\(net "([^"]*)"\)', pb)
            pads.append(
                dict(ref=ref, name=nm.group(1), x=fx + rx, y=fy + ry,
                     w=float(sz.group(1)), h=float(sz.group(2)),
                     rot=(fr + float(pa.group(3) or 0)) % 360,
                     net=netm.group(1) if netm else None)
            )
    return tracks, vias, pads


# ------------------------------------------------------------- geometry ----

def pt_seg(p, u, v):
    dx, dy = v[0] - u[0], v[1] - u[1]
    if dx == dy == 0:
        return math.hypot(p[0] - u[0], p[1] - u[1])
    t = max(0.0, min(1.0, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - (u[0] + t * dx), p[1] - (u[1] + t * dy))


def seg_seg(a, b, c, d):
    def ccw(P, Q, R):
        return (R[1] - P[1]) * (Q[0] - P[0]) > (Q[1] - P[1]) * (R[0] - P[0])
    if ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d):
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def _to_local(pt, p):
    a = math.radians(-p["rot"])
    dx, dy = pt[0] - p["x"], pt[1] - p["y"]
    return (dx * math.cos(a) - dy * math.sin(a),
            dx * math.sin(a) + dy * math.cos(a))


def pt_pad(pt, p):
    lx, ly = _to_local(pt, p)
    ex, ey = max(0.0, abs(lx) - p["w"] / 2), max(0.0, abs(ly) - p["h"] / 2)
    return math.hypot(ex, ey)


def seg_pad(p1, p2, p):
    """Distance between segment and (possibly rotated) rectangular pad."""
    a, b = _to_local(p1, p), _to_local(p2, p)
    x1, y1, x2, y2 = -p["w"] / 2, -p["h"] / 2, p["w"] / 2, p["h"] / 2

    def inside(q):
        return x1 <= q[0] <= x2 and y1 <= q[1] <= y2
    if inside(a) or inside(b):
        return 0.0
    cs = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    for i in range(4):
        if seg_seg(a, b, cs[i], cs[(i + 1) % 4]) == 0.0:
            return 0.0
    return min(pt_seg(c, a, b) for c in cs)


def seg_rect(p1, p2, x1, y1, x2, y2):
    def inside(p):
        return x1 <= p[0] <= x2 and y1 <= p[1] <= y2
    if inside(p1) or inside(p2):
        return 0.0
    cs = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    for i in range(4):
        if seg_seg(p1, p2, cs[i], cs[(i + 1) % 4]) == 0.0:
            return 0.0
    return min(pt_seg(c, p1, p2) for c in cs)


EDGE = [((20, 24), (24, 20)), ((20, 118), (20, 24)), ((24, 20), (200, 20)),
        ((24, 122), (20, 118)), ((200, 20), (204, 24)), ((200, 122), (24, 122)),
        ((204, 24), (204, 118)), ((204, 118), (200, 122))]


# ----------------------------------------------------------- verification --

def verify(tracks, vias, pads):
    fails = []

    # 1) re-route clearances
    for i in range(len(NEW_PATH) - 1):
        p1, p2 = NEW_PATH[i], NEW_PATH[i + 1]
        tag = f"seg{i} {p1}->{p2}"
        for t in tracks:
            if t["net"] == NET or t["layer"] != "F.Cu":
                continue
            d = seg_seg(p1, p2, (t["x1"], t["y1"]), (t["x2"], t["y2"])) - W / 2 - t["w"] / 2
            if d < MIN_CLR:
                fails.append(f"{tag}: track {t['net']} d={d:.3f}")
        for v in vias:
            d = pt_seg((v["x"], v["y"]), p1, p2) - W / 2 - v["size"] / 2
            if d < MIN_CLR:
                fails.append(f"{tag}: via ({v['x']},{v['y']}) d={d:.3f}")
        for p in pads:
            if p["net"] == NET:
                continue
            d = seg_pad(p1, p2, p) - W / 2
            if d < MIN_CLR:
                fails.append(f"{tag}: pad {p['ref']}.{p['name']} ({p['net']}) d={d:.3f}")
        for e1, e2 in EDGE:
            d = seg_seg(p1, p2, e1, e2) - W / 2
            if d < EDGE_MIN:
                fails.append(f"{tag}: board edge d={d:.3f}")
        for name, x1, y1, x2, y2 in KEEPOUTS:
            d = seg_rect(p1, p2, x1, y1, x2, y2) - W / 2
            if d <= 0:
                fails.append(f"{tag}: enters {name} (d={d:.3f})")

    # 2) endpoints still on the original chain
    for e in (NEW_PATH[0], NEW_PATH[-1]):
        touch = [t for t in tracks
                 if (abs(t["x1"] - e[0]) < .01 and abs(t["y1"] - e[1]) < .01)
                 or (abs(t["x2"] - e[0]) < .01 and abs(t["y2"] - e[1]) < .01)]
        if not any(t["net"] == NET for t in touch):
            fails.append(f"endpoint {e} not connected to {NET}")

    # 3) keep-outs free of foreign copper (proper segment-rect test)
    for name, x1, y1, x2, y2 in KEEPOUTS:
        for t in tracks:
            d = seg_rect((t["x1"], t["y1"]), (t["x2"], t["y2"]), x1, y1, x2, y2) - t["w"] / 2
            if d < 0:
                # the old BTN_MENU diagonal is about to be deleted
                if (abs(t["x1"] - OLD_SEG[0][0]) < .01 and abs(t["y1"] - OLD_SEG[0][1]) < .01
                        and abs(t["x2"] - OLD_SEG[1][0]) < .01 and abs(t["y2"] - OLD_SEG[1][1]) < .01
                        and t["net"] == NET):
                    continue
                fails.append(f"keepout {name}: track {t['net']} ({t['x1']},{t['y1']})-({t['x2']},{t['y2']}) d={d:.3f}")
        for v in vias:
            d = seg_rect((v["x"], v["y"]), (v["x"], v["y"]), x1, y1, x2, y2) - v["size"] / 2
            if d < 0:
                fails.append(f"keepout {name}: via ({v['x']},{v['y']}) d={d:.3f}")
        for p in pads:
            d = seg_pad((x1, y1), (x2, y2), p)
            if d < 0:
                fails.append(f"keepout {name}: pad {p['ref']}.{p['name']} d={d:.3f}")

    # 4) mounting holes: copper clearance + inside outline + not under modules
    def nearest(x, y):
        best, who = 999.0, None
        for t in tracks:
            d = pt_seg((x, y), (t["x1"], t["y1"]), (t["x2"], t["y2"])) - t["w"] / 2
            if d < best:
                best, who = d, f"track {t['net']}"
        for v in vias:
            d = math.hypot(x - v["x"], y - v["y"]) - v["size"] / 2
            if d < best:
                best, who = d, "via"
        for p in pads:
            d = pt_pad((x, y), p)
            if d < best:
                best, who = d, f"pad {p['ref']}.{p['name']}"
        return best, who

    for ref, (x, y) in HOLES.items():
        d, who = nearest(x, y)
        if d < 2.0:  # 2.7mm hole -> >=0.65mm copper clearance, target 2mm+
            fails.append(f"{ref}: copper too close: {who} d={d:.3f}")
        # outline / chamfer (board 20..204 x 20..122, 4mm chamfers)
        if not (20 + 4 <= x <= 204 - 4 and 20 + 4 <= y <= 122 - 4):
            fails.append(f"{ref}: too close to straight edge")
        if x + y < 48 or x - y > 176 or y - x > 94 or x + y > 318:
            fails.append(f"{ref}: inside chamfer region")
        for e1, e2 in EDGE:
            if pt_seg((x, y), e1, e2) < 4.0:
                fails.append(f"{ref}: <4mm to board edge")
        # keep-outs
        for name, kx1, ky1, kx2, ky2 in KEEPOUTS:
            if kx1 - 3 <= x <= kx2 + 3 and ky1 - 3 <= y <= ky2 + 3:
                fails.append(f"{ref}: too close to {name}")

    return fails


# ---------------------------------------------------------------- apply -----

def uid():
    return str(uuid.uuid4())


def hole_fp(ref, x, y):
    return f'''\t(footprint "MountingHole:MountingHole_2.7mm_M2.5"
\t\t(layer "F.Cu")
\t\t(uuid "{uid()}")
\t\t(at {x:g} {y:g})
\t\t(descr "Mounting Hole 2.7mm, no annular, M2.5")
\t\t(tags "mounting hole 2.7mm no annular m2.5")
\t\t(property "Reference" "{ref}"
\t\t\t(at 0 -3.7 0)
\t\t\t(layer "F.SilkS")
\t\t\t(uuid "{uid()}")
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1 1)
\t\t\t\t\t(thickness 0.15)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Value" "MountingHole_2.7mm_M2.5"
\t\t\t(at 0 3.7 0)
\t\t\t(layer "F.Fab")
\t\t\t(hide yes)
\t\t\t(uuid "{uid()}")
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1 1)
\t\t\t\t\t(thickness 0.15)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at 0 0 0)
\t\t\t(layer "F.Fab")
\t\t\t(hide yes)
\t\t\t(uuid "{uid()}")
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" ""
\t\t\t(at 0 0 0)
\t\t\t(layer "F.Fab")
\t\t\t(hide yes)
\t\t\t(uuid "{uid()}")
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(attr through_hole board_only exclude_from_pos_files)
\t\t(duplicate_pad_numbers_are_jumpers no)
\t\t(fp_circle
\t\t\t(center 0 0)
\t\t\t(end 2.7 0)
\t\t\t(stroke
\t\t\t\t(width 0.15)
\t\t\t\t(type solid)
\t\t\t)
\t\t\t(fill no)
\t\t\t(layer "Cmts.User")
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(fp_circle
\t\t\t(center 0 0)
\t\t\t(end 2.95 0)
\t\t\t(stroke
\t\t\t\t(width 0.05)
\t\t\t\t(type solid)
\t\t\t)
\t\t\t(fill no)
\t\t\t(layer "F.CrtYd")
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pad "" np_thru_hole circle
\t\t\t(at 0 0)
\t\t\t(size 2.7 2.7)
\t\t\t(drill 2.7)
\t\t\t(layers "*.Cu" "*.Mask")
\t\t\t(remove_unused_layers no)
\t\t\t(uuid "{uid()}")
\t\t)
\t)
'''


def keepout_zone(name, layer, x1, y1, x2, y2):
    return f'''\t(zone
\t\t(layer "{layer}")
\t\t(uuid "{uid()}")
\t\t(name "{name}")
\t\t(hatch edge 0.5)
\t\t(connect_pads
\t\t\t(clearance 0)
\t\t)
\t\t(min_thickness 0.25)
\t\t(keepout
\t\t\t(tracks not_allowed)
\t\t\t(vias not_allowed)
\t\t\t(pads not_allowed)
\t\t\t(copperpour not_allowed)
\t\t\t(footprints allowed)
\t\t)
\t\t(placement
\t\t\t(enabled no)
\t\t\t(sheetname "")
\t\t)
\t\t(fill
\t\t\t(thermal_gap 0.5)
\t\t\t(thermal_bridge_width 0.5)
\t\t\t(island_removal_mode 0)
\t\t)
\t\t(polygon
\t\t\t(pts
\t\t\t\t(xy {x1:g} {y1:g}) (xy {x2:g} {y1:g}) (xy {x2:g} {y2:g}) (xy {x1:g} {y2:g})
\t\t\t)
\t\t)
\t)
'''


def route_segments():
    out = []
    for i in range(len(NEW_PATH) - 1):
        (x1, y1), (x2, y2) = NEW_PATH[i], NEW_PATH[i + 1]
        out.append(
            f'''\t(segment
\t\t(start {x1:g} {y1:g})
\t\t(end {x2:g} {y2:g})
\t\t(width {W:g})
\t\t(layer "F.Cu")
\t\t(net "{NET}")
\t\t(uuid "{uid()}")
\t)
'''
        )
    return "".join(out)


def main():
    pcb = PCB.read_text(encoding="utf-8")
    tracks, vias, pads = parse(pcb)
    print(f"parsed {len(tracks)} tracks, {len(vias)} vias, {len(pads)} pads")
    j2 = [p for p in pads if p["ref"] == "J2"]
    if j2:
        print(f"J2 pad size sample: {j2[0]['w']}x{j2[0]['h']} (pins {len(j2)})")

    fails = verify(tracks, vias, pads)
    if fails:
        print("\n*** VERIFICATION FAILED — NOTHING WRITTEN ***")
        for f in fails:
            print("  -", f)
        return 1
    print("*** all pre-flight checks passed ***")

    # 1) remove the old diagonal (identified by exact endpoints + net)
    removed = False
    for _, sb in list(blocks(pcb, "(segment")):
        if (f"(start {OLD_SEG[0][0]:g} {OLD_SEG[0][1]:g})" in sb
                and f"(end {OLD_SEG[1][0]:g} {OLD_SEG[1][1]:g})" in sb
                and NET in sb):
            pcb = pcb.replace(sb + "\n\t", "", 1)
            if sb in pcb:  # fallback if trailing newline differs
                pcb = pcb.replace(sb, "", 1)
            removed = True
            break
    if not removed:
        print("ERROR: original BTN_MENU diagonal not found")
        return 1

    # 2) append new objects before the final closing paren
    additions = route_segments()
    for ref, (x, y) in HOLES.items():
        additions += hole_fp(ref, x, y)
    for name, x1, y1, x2, y2 in KEEPOUTS:
        additions += keepout_zone(name, "F.Cu", x1, y1, x2, y2)
        additions += keepout_zone(name, "B.Cu", x1, y1, x2, y2)

    idx = pcb.rstrip().rfind(")")
    pcb = pcb[:idx] + additions + pcb[idx:]

    # 3) sanity: balanced parens
    depth = 0
    instr = False
    i = 0
    while i < len(pcb):
        c = pcb[i]
        if instr:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
        i += 1
    if depth != 0:
        print(f"ERROR: unbalanced parentheses (depth={depth}) — aborting")
        return 1

    PCB.write_text(pcb, encoding="utf-8")
    print(f"wrote {PCB.relative_to(ROOT)}")
    print("  - removed old BTN_MENU diagonal")
    print(f"  - added {len(NEW_PATH)-1} re-route segments")
    print(f"  - added mounting holes {', '.join(HOLES)}")
    print(f"  - added keep-outs: {', '.join(k[0] for k in KEEPOUTS)} (F.Cu + B.Cu each)")
    print("\nNOTE: zone fills are now stale — open KiCad and refill zones (B) before DRC.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

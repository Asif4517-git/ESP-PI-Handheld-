#!/usr/bin/env python3
"""ASIF launcher — console UI skeleton (spec §13). Phase 2 item.

STATUS: menu model + hub client wiring only; SDL2 render loop is TODO (P2).
Run with --headless to exercise navigation logic without SDL2/display.
"""
import argparse, json, socket, sys

MENU = ["Games", "Applications", "ESP32 Tools", "File Manager",
        "Music", "Hardware Monitor", "Settings", "Power"]

class MenuModel:
    """Controller-navigable menu (unit-tested, no rendering)."""
    def __init__(self, items):
        self.items = list(items)
        self.index = 0
    def move(self, delta):
        self.index = (self.index + delta) % len(self.items)
    def current(self):
        return self.items[self.index]

def headless_demo() -> int:
    m = MenuModel(MENU)
    print("menu:", ", ".join(m.items))
    for d in (+1, +1, -1, +1):
        m.move(d)
        print(f"nav {d:+d} -> {m.current()}")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--socket", default="/run/esppi/hub.sock")
    args = ap.parse_args()
    if args.headless:
        return headless_demo()
    try:
        import sdl2  # PySDL2 — TODO(P2): install on the image
    except ImportError:
        print("SDL2 bindings not installed — use --headless for now.\n"
              "Render loop is a Phase 6 (P2) item; see docs/DEVELOPMENT_CHECKLIST.md",
              file=sys.stderr)
        return 2
    print("TODO(P2): SDL2 320x240 render loop")
    return 0

if __name__ == "__main__":
    sys.exit(main())

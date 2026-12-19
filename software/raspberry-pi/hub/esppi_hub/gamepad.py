"""Virtual Linux gamepad (uinput) for ESP32 INPUT_REPORT frames.

evdev is imported lazily; tests inject a fake `ui` object exposing
`write(type, code, value)` and `syn()` — matching evdev's UInput interface.
"""
from __future__ import annotations

from typing import Dict, Optional

# protocol/SPEC.md §4 bit -> Linux input event code
try:
    from evdev import ecodes as _e

    def _c(name: str) -> int:
        return getattr(_e, name)
except Exception:  # unit tests / non-Linux
    def _c(name: str) -> int:
        return _BTN_CODES[name]

_BTN_CODES = {  # fallback table (linux/input-event-codes.h values)
    "BTN_SOUTH": 0x130, "BTN_EAST": 0x131, "BTN_WEST": 0x134, "BTN_NORTH": 0x133,
    "BTN_START": 0x13D, "BTN_SELECT": 0x13E, "BTN_MODE": 0x13C,
    "BTN_THUMBL": 0x13F, "BTN_THUMBR": 0x140,
    "ABS_X": 0x00, "ABS_Y": 0x01, "ABS_RX": 0x03, "ABS_RY": 0x04,
    "ABS_HAT0X": 0x10, "ABS_HAT0Y": 0x11, "SYN_REPORT": 0x00,
    "EV_KEY": 0x01, "EV_ABS": 0x03, "EV_SYN": 0x00,
}

BTN_BITS = {
    0: ("hat", 0, +1),   # UP    -> HAT0Y -1 (linux: up = -1)
    1: ("hat", 0, -1),   # DOWN
    2: ("hat", 1, -1),   # LEFT  -> HAT0X -1
    3: ("hat", 1, +1),   # RIGHT
    4: ("key", "BTN_SOUTH", None),  # A
    5: ("key", "BTN_EAST", None),   # B
    6: ("key", "BTN_WEST", None),   # X
    7: ("key", "BTN_NORTH", None),  # Y
    8: ("key", "BTN_START", None),
    9: ("key", "BTN_SELECT", None),
    10: ("key", "BTN_MODE", None),   # MENU
    # bit 11 = POWER: deliberately NOT mapped to the gamepad (power service)
    12: ("key", "BTN_THUMBL", None),  # L3
    13: ("key", "BTN_THUMBR", None),  # R3
}

AXIS_ABS = {0: "ABS_X", 1: "ABS_Y", 2: "ABS_RX", 3: "ABS_RY"}


class Gamepad:
    def __init__(self, ui=None, name: str = "ASIF Handheld Pad"):
        if ui is None:
            from evdev import UInput  # lazy: needs /dev/uinput on the Pi
            ui = UInput(
                {
                    _c("EV_KEY"): [ _c(k) for k in
                        ("BTN_SOUTH", "BTN_EAST", "BTN_WEST", "BTN_NORTH",
                         "BTN_START", "BTN_SELECT", "BTN_MODE",
                         "BTN_THUMBL", "BTN_THUMBR") ],
                    _c("EV_ABS"): {
                        _c("ABS_X"): (-1000, 1000, 0, 0),
                        _c("ABS_Y"): (-1000, 1000, 0, 0),
                        _c("ABS_RX"): (-1000, 1000, 0, 0),
                        _c("ABS_RY"): (-1000, 1000, 0, 0),
                        _c("ABS_HAT0X"): (-1, 1, 0, 0),
                        _c("ABS_HAT0Y"): (-1, 1, 0, 0),
                    },
                },
                name=name,
            )
        self.ui = ui
        self._keys: Dict[int, int] = {bit: 0 for bit in range(14) if bit != 11}
        self._hat = {0: 0, 1: 0}
        self._axes = {i: 0 for i in range(4)}

    def update(self, buttons: int, axes=(0, 0, 0, 0)) -> None:
        """Apply an INPUT_REPORT; emits only changed events + SYN."""
        changed = False
        # keys
        for bit, (kind, code, extra) in BTN_BITS.items():
            if kind != "key":
                continue
            want = 1 if (buttons >> bit) & 1 else 0
            if self._keys[bit] != want:
                self.ui.write(_c("EV_KEY"), _c(code), want)
                self._keys[bit] = want
                changed = True
        # d-pad as hat: HAT0Y up=-1/down=+1, HAT0X left=-1/right=+1 (Linux)
        want_y = (-1 if (buttons >> 0) & 1 else 0) + (1 if (buttons >> 1) & 1 else 0)
        want_x = (-1 if (buttons >> 2) & 1 else 0) + (1 if (buttons >> 3) & 1 else 0)
        for hat_id, want in ((0, want_y), (1, want_x)):
            if self._hat[hat_id] != want:
                code = _c("ABS_HAT0Y") if hat_id == 0 else _c("ABS_HAT0X")
                self.ui.write(_c("EV_ABS"), code, want)
                self._hat[hat_id] = want
                changed = True
        # axes
        for i, v in enumerate(axes):
            v = max(-1000, min(1000, int(v)))
            if self._axes[i] != v:
                self.ui.write(_c("EV_ABS"), _c(AXIS_ABS[i]), v)
                self._axes[i] = v
                changed = True
        if changed:
            self.syn()

    def neutral(self) -> None:
        """Release everything (link dead / suspend)."""
        self.update(0, (0, 0, 0, 0))

    def syn(self) -> None:
        if hasattr(self.ui, "syn"):
            self.ui.syn()
        else:
            self.ui.write(_c("EV_SYN"), _c("SYN_REPORT"), 0)

#!/usr/bin/env python3
"""Unit tests for the Pi-side hub pieces (no pyserial/evdev/hardware needed).

Run:  python3 tests/test_hub.py
"""
from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "protocol"))
sys.path.insert(0, os.path.join(ROOT, "software", "raspberry-pi", "hub"))

import frames as proto  # noqa: E402
from esppi_hub.link import Link  # noqa: E402
from esppi_hub.gamepad import Gamepad  # noqa: E402
from esppi_hub.api import HubApi  # noqa: E402

failures = 0


def check(cond: bool, msg: str) -> None:
    global failures
    if cond:
        print(f"  PASS  {msg}")
    else:
        print(f"  FAIL  {msg}")
        failures += 1


class FakeUInput:
    def __init__(self):
        self.events = []
    def write(self, etype, code, value):
        self.events.append((etype, code, value))
    def syn(self):
        self.events.append(("SYN", 0, 0))


def test_link_decode():
    print("== link ==")
    link = Link(stream=None)  # no serial; drive feed() directly
    frame = proto.encode_input_report(3, buttons=0b1001, lx=500, ly=-250, rx=0, ry=1000)
    got = link.feed(frame)
    check(len(got) == 1 and got[0].msg_type == proto.MSG_INPUT_REPORT, "INPUT_REPORT decoded")
    d = proto.decode_input_report(got[0].payload)
    check(d["buttons"] == 0b1001 and d["lx"] == 500 and d["ly"] == -250 and d["ry"] == 1000,
          "signed axes round-trip (500/-250/0/1000)")
    check(link.alive, "link alive after RX")
    # split delivery
    link2 = Link(stream=None)
    f2 = proto.Frame(proto.MSG_PING, 9, b"\x01\x02\x03\x04").encode()
    check(link2.feed(f2[:5]) == [] and len(link2.feed(f2[5:])) == 1, "split-frame reassembly")
    # send() works without a stream (encoded bytes returned)
    raw = link.send(proto.MSG_PONG, b"\x01")
    check(raw[0] == 0xA5 and raw[1] == 0x5A, "send encodes SOF without serial")


def test_gamepad():
    print("== gamepad ==")
    ui = FakeUInput()
    gp = Gamepad(ui=ui)
    # press A (bit4)
    gp.update(1 << 4, (0, 0, 0, 0))
    check((0x01, 0x130, 1) in ui.events, "A -> BTN_SOUTH press")
    # dpad right (bit3): HAT0X +1
    gp.update(1 << 3, (0, 0, 0, 0))
    check((0x03, 0x10, 1) in ui.events, "RIGHT -> HAT0X +1")
    # press A again, then release everything
    ui.events.clear()
    gp.update(1 << 4, (0, 0, 0, 0))
    ui.events.clear()
    gp.update(0, (0, 0, 0, 0))
    check((0x01, 0x130, 0) in ui.events, "release A")
    # axes
    ui.events.clear()
    gp.update(0, (750, -750, 0, 0))
    check((0x03, 0x00, 750) in ui.events and (0x03, 0x01, -750) in ui.events,
          "ABS_X/ABS_Y axis values")
    # settle back to neutral, then POWER bit (11) must NOT create any event
    gp.update(0, (0, 0, 0, 0))
    ui.events.clear()
    gp.update(1 << 11, (0, 0, 0, 0))
    check(ui.events == [], "POWER bit not mapped to gamepad")


def test_api():
    print("== api ==")
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "hub.sock")
        seen = []
        api = HubApi(path, on_command=lambda m: {"ev": "cmd_ok", "name": m.get("name")})
        api.start()
        # client connect + ping (single-threaded: pump manually)
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.connect(path)
        api.accept_ready()
        c.sendall(b'{"op":"ping"}\n')
        api.client_ready(api._clients[0])
        c.settimeout(1.0)
        resp = json.loads(c.recv(4096).split(b"\n")[0])
        check(resp == {"ev": "pong"}, "ping -> pong")
        # broadcast reaches client
        api.broadcast({"ev": "link", "alive": True})
        ev = json.loads(c.recv(4096).split(b"\n")[0])
        check(ev == {"ev": "link", "alive": True}, "broadcast delivered")
        # command path
        c.sendall(b'{"op":"cmd","name":"set_fan","value":1}\n')
        api.client_ready(api._clients[0])
        resp = json.loads(c.recv(4096).split(b"\n")[0])
        check(resp.get("ev") == "cmd_ok", "cmd routed to handler")
        c.close()
        api.close()


def test_power_service_reason_codes():
    print("== protocol constants ==")
    check(proto.MSG_SHUTDOWN_REQ == 0x05 and proto.MSG_SHUTDOWN_ACK == 0x06,
          "shutdown message IDs stable")
    # ack payload shape used by power-service: bytes([1])
    f = proto.Frame(proto.MSG_SHUTDOWN_ACK, 0, bytes([1])).encode()
    dec = proto.FrameDecoder()
    got = dec.feed(f)
    check(got and got[0].payload == b"\x01", "ACK payload decodes as ok=1")


if __name__ == "__main__":
    test_link_decode()
    test_gamepad()
    test_api()
    test_power_service_reason_codes()
    print()
    print("RESULT:", "FAILED" if failures else "ALL HUB TESTS PASSED", f"({failures} failure(s))")
    sys.exit(1 if failures else 0)

#!/usr/bin/env python3
"""esppi-hub — the only process that owns the ESP32 UART.

Responsibilities (architecture doc §4.2):
  * maintain the framed link, report link health
  * convert INPUT_REPORT -> uinput virtual gamepad
  * expose the Unix socket API (JSON lines) for launcher/monitor/power clients

Run on the Pi:  esppi-hub.service (see esppi-hub.service next to this file)
Dev on PC:      python3 -m esppi_hub.hub --serial /dev/ttyUSB0 --socket /tmp/hub.sock
"""
from __future__ import annotations

import argparse
import os
import select
import signal
import sys
import time

from .api import DEFAULT_PATH, HubApi
from .gamepad import Gamepad
from .link import Link  # importing link installs the protocol/ path shim

import frames as proto  # resolved via the shim link.py installed (protocol/frames.py)


class Hub:
    def __init__(self, link: Link, api: HubApi, gamepad: Gamepad | None, use_gamepad: bool = True):
        self.link = link
        self.api = api
        self.gp = gamepad if use_gamepad else None
        self.running = True
        self.state_name = "BOOT"
        self.last_input = None
        self.battery = {"percent": 0xFF, "charging": False, "voltage_mv": 0xFFFF}
        self._input_seq = 0

    # ---- frame handling ----------------------------------------------------
    def handle_frame(self, f) -> None:
        t = f.msg_type
        if t == proto.MSG_INPUT_REPORT and len(f.payload) >= 13:
            d = proto.decode_input_report(f.payload[:13])
            self.last_input = d
            if self.gp:
                self.gp.update(d["buttons"], (d["lx"], d["ly"], d["rx"], d["ry"]))
            self.api.broadcast({"ev": "input", **d})
        elif t == proto.MSG_BATTERY and len(f.payload) >= 4:
            pct, flags, mv = f.payload[0], f.payload[1], f.payload[2] | (f.payload[3] << 8)
            self.battery = {
                "percent": pct, "charging": bool(flags & 1),
                "fault": bool(flags & 2), "voltage_mv": mv,
            }
            self.api.broadcast({"ev": "battery", **self.battery})
        elif t == proto.MSG_HEARTBEAT and len(f.payload) >= 5:
            state = f.payload[4]
            names = {0: "BOOT", 1: "RUN", 2: "SHUTDOWN_PENDING", 3: "STANDBY_REQUESTED", 4: "FAULT"}
            self.state_name = names.get(state, "?")
        elif t == proto.MSG_SHUTDOWN_REQ:
            # ESP asks us to halt (long press / critical battery)
            self.api.broadcast({"ev": "shutdown_req",
                                "reason": f.payload[0] if f.payload else 0})
        elif t == proto.MSG_FW_VERSION:
            ver = ".".join(str(b) for b in f.payload[:3])
            build = f.payload[3:].split(b"\0")[0].decode(errors="replace")
            self.api.broadcast({"ev": "fw_version", "version": ver, "build": build})
        elif t == proto.MSG_STATUS:
            self.api.broadcast({"ev": "hw_status", "payload": f.payload.hex()})
        elif t == proto.MSG_ERROR:
            self.api.broadcast({"ev": "esp_error",
                                "code": f.payload[0] if f.payload else 0})

    # ---- commands from clients --------------------------------------------
    def on_command(self, msg: dict):
        op = msg.get("op")
        if op == "cmd":
            name = msg.get("name")
            if name == "set_fan":
                self.link.send(proto.MSG_SET_FAN, bytes([1 if msg.get("value") else 0]))
                return {"ev": "cmd_ok", "name": name}
            if name == "set_fan_mode":
                self.link.send(proto.MSG_SET_FAN_MODE, bytes([int(msg.get("value", 0)) & 0xFF]))
                return {"ev": "cmd_ok", "name": name}
            if name == "ping_esp":
                tok = int(msg.get("value", 0)) & 0xFFFFFFFF
                self.link.send(proto.MSG_PING, tok.to_bytes(4, "little"))
                return {"ev": "cmd_ok", "name": name}
            return {"err": f"unknown cmd {name!r}"}
        if op == "ack_shutdown":
            self.link.send(proto.MSG_SHUTDOWN_ACK, bytes([1]))
            return {"ev": "ack_sent"}
        return {"err": f"unknown op {op!r}"}

    # ---- main loop ---------------------------------------------------------
    def run(self) -> int:
        self.api.start()
        last_status = 0.0
        while self.running:
            rlist = [self.link._stream] if self.link._stream is not None else []
            rlist.append(self.api.server_socket)
            rlist.extend(self.api.filenos())
            rlist = [fd for fd in dict.fromkeys(rlist)
                     if hasattr(fd, "fileno")]
            try:
                readable, _, _ = select.select(rlist, [], [], 0.02)
            except (InterruptedError, ValueError):
                continue
            for fd in readable:
                if fd is self.api.server_socket:
                    self.api.accept_ready()
                elif isinstance(fd, socket_type):
                    self.api.client_ready(fd)
                else:
                    for f in self.link.pump():
                        self.handle_frame(f)

            # link health transitions
            alive = self.link.alive
            if getattr(self, "_was_alive", True) != alive:
                self.api.broadcast({"ev": "link", "alive": alive})
                if not alive and self.gp:
                    self.gp.neutral()
                self._was_alive = alive

            now = time.monotonic()
            if now - last_status >= 1.0:
                last_status = now
                self.api.broadcast({"ev": "status", "state": self.state_name,
                                    "link": self.link.stats(),
                                    "battery": self.battery})
        if self.gp:
            self.gp.neutral()
        self.api.close()
        return 0


def socket_type():
    import socket
    return socket.socket


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ASIF HANDHELD ESP32-Pi hub daemon")
    ap.add_argument("--serial", default="/dev/serial0")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--socket", default=DEFAULT_PATH)
    ap.add_argument("--no-gamepad", action="store_true",
                    help="run without uinput (bench testing without /dev/uinput)")
    args = ap.parse_args(argv)

    link = Link.open_serial(args.serial, args.baud)
    api = HubApi(args.socket)
    gp = None if args.no_gamepad else Gamepad()
    hub = Hub(link, api, gp, use_gamepad=gp is not None)

    signal.signal(signal.SIGTERM, lambda *_: setattr(hub, "running", False))
    signal.signal(signal.SIGINT, lambda *_: setattr(hub, "running", False))
    print(f"esppi-hub: serial={args.serial}@{args.baud} socket={args.socket} "
          f"gamepad={'on' if gp else 'off'}", flush=True)
    return hub.run()


if __name__ == "__main__":
    sys.exit(main())

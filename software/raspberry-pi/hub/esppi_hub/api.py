"""Unix-domain socket API for esppi-hub (JSON lines).

Single-threaded: hub.py select()s on the listening socket + client sockets.
Protocol: one JSON object per line, both directions.
  client -> {"op":"subscribe"} | {"op":"cmd","name":"set_fan","value":1}
          | {"op":"ack_shutdown"} | {"op":"ping"}
  server -> {"ev":"input","buttons":..,"lx":..,"ly":..,"rx":..,"ry":..}
          | {"ev":"battery","percent":..,"charging":..}
          | {"ev":"status","link":{..},"state":..}
          | {"ev":"link","alive":bool}
          | {"ev":"pong"} | {"err":"..."}
"""
from __future__ import annotations

import json
import os
import socket
from typing import Callable, Iterable, List, Optional

DEFAULT_PATH = "/run/esppi/hub.sock"


class HubApi:
    def __init__(self, path: str = DEFAULT_PATH,
                 on_command: Optional[Callable[[dict], Optional[dict]]] = None):
        self.path = path
        self.on_command = on_command
        self._srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._clients: List[socket.socket] = []

    def start(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass
        self._srv.bind(self.path)
        self._srv.listen(4)
        self._srv.setblocking(False)

    @property
    def server_socket(self) -> socket.socket:
        return self._srv

    def accept_ready(self) -> None:
        try:
            c, _ = self._srv.accept()
        except BlockingIOError:
            return
        c.setblocking(False)
        self._clients.append(c)

    def client_ready(self, sock: socket.socket) -> None:
        try:
            data = sock.recv(4096)
        except (BlockingIOError, ConnectionResetError):
            data = b""
        if not data:
            self.drop(sock)
            return
        for line in data.split(b"\n"):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                self._send(sock, {"err": "bad json"})
                continue
            self._handle(sock, msg)

    def _handle(self, sock: socket.socket, msg: dict) -> None:
        op = msg.get("op")
        if op == "ping":
            self._send(sock, {"ev": "pong"})
        elif op == "subscribe":
            self._send(sock, {"ev": "subscribed"})
        elif op in ("cmd", "ack_shutdown"):
            if self.on_command:
                resp = self.on_command(msg)
                if resp is not None:
                    self._send(sock, resp)
            else:
                self._send(sock, {"err": "no handler"})
        else:
            self._send(sock, {"err": f"unknown op {op!r}"})

    def broadcast(self, event: dict) -> None:
        dead = []
        for c in self._clients:
            if not self._send(c, event):
                dead.append(c)
        for c in dead:
            self.drop(c)

    @staticmethod
    def _send(sock: socket.socket, event: dict) -> bool:
        try:
            sock.sendall((json.dumps(event) + "\n").encode())
            return True
        except (BrokenPipeError, ConnectionResetError, BlockingIOError):
            return False

    def drop(self, sock: socket.socket) -> None:
        if sock in self._clients:
            self._clients.remove(sock)
        try:
            sock.close()
        except OSError:
            pass

    def filenos(self) -> Iterable[socket.socket]:
        yield self._srv
        yield from list(self._clients)

    def close(self) -> None:
        for c in list(self._clients):
            self.drop(c)
        self._srv.close()
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass

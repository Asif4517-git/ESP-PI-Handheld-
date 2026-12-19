"""Serial link to the ESP32: framing from protocol/frames.py (single source).

pyserial is imported lazily so unit tests can drive `feed()` with raw bytes
without serial hardware.
"""
from __future__ import annotations

import pathlib
import sys
import time
from typing import Optional

# Reuse the repo's reference implementation (protocol/frames.py)
_PROTO = pathlib.Path(__file__).resolve().parents[4] / "protocol"
if _PROTO.is_dir() and str(_PROTO) not in sys.path:
    sys.path.insert(0, str(_PROTO))

import frames as proto  # noqa: E402


class Link:
    """Pumps bytes through the shared FrameDecoder; tracks link health."""

    LINK_DEAD_S = 3.0  # SPEC §6

    def __init__(self, stream=None, now=time.monotonic):
        self._stream = stream
        self._now = now
        self.dec = proto.FrameDecoder()
        self.last_rx: Optional[float] = None
        self.tx_count = 0
        self.rx_count = 0

    @classmethod
    def open_serial(cls, path: str = "/dev/serial0", baud: int = 115200, **kw) -> "Link":
        import serial  # lazy: pyserial required only on real hardware
        s = serial.Serial(path, baud, timeout=0, **kw)
        return cls(stream=s)

    def feed(self, data: bytes) -> list:
        """Deliver raw bytes; returns decoded frames (also updates health)."""
        fs = self.dec.feed(data)
        if fs:
            self.last_rx = self._now()
            self.rx_count += len(fs)
        return fs

    def pump(self, max_bytes: int = 512) -> list:
        """Read from the serial stream (non-blocking) and decode."""
        if self._stream is None:
            return []
        data = self._stream.read(max_bytes)
        return self.feed(data) if data else []

    def send(self, msg_type: int, payload: bytes = b"", seq: Optional[int] = None) -> bytes:
        """Encode and write one frame; returns the encoded bytes."""
        if seq is None:
            seq = self.tx_count & 0xFF
        raw = proto.Frame(msg_type, seq, payload).encode()
        self.tx_count += 1
        if self._stream is not None:
            self._stream.write(raw)
        return raw

    @property
    def alive(self) -> bool:
        if self.last_rx is None:
            return False
        return (self._now() - self.last_rx) <= self.LINK_DEAD_S

    def stats(self) -> dict:
        return {
            "alive": self.alive,
            "rx": self.rx_count,
            "tx": self.tx_count,
            "crc_errors": self.dec.crc_errors,
            "format_errors": self.dec.format_errors,
            "seq_gaps": self.dec.seq_gaps,
            "last_rx_age_s": None if self.last_rx is None else round(self._now() - self.last_rx, 3),
        }

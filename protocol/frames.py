"""ASIF | HANDHELD V1 — UART framing (protocol v1).

Reference implementation for Raspberry Pi side (esppi-hub).
Byte-compatible with frames.c — verified by protocol/cross_test.py.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional

SOF0, SOF1 = 0xA5, 0x5A
VERSION = 0x01
MAX_PAYLOAD = 64
HEADER_LEN = 6  # SOF0 SOF1 ver type seq len
CRC_LEN = 2
MAX_FRAME = HEADER_LEN + MAX_PAYLOAD + CRC_LEN

# Message types (SPEC.md §3)
MSG_INPUT_REPORT = 0x01
MSG_HEARTBEAT = 0x02
MSG_BATTERY = 0x03
MSG_FAN_STATE = 0x04
MSG_SHUTDOWN_REQ = 0x05
MSG_SHUTDOWN_ACK = 0x06
MSG_SET_FAN = 0x07
MSG_SET_FAN_MODE = 0x08
MSG_PING = 0x09
MSG_PONG = 0x0A
MSG_FW_VERSION = 0x0B
MSG_STATUS = 0x0C
MSG_ERROR = 0x0D


def crc16_ccitt(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, no xorout."""
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


@dataclass(frozen=True)
class Frame:
    msg_type: int
    seq: int
    payload: bytes = b""
    version: int = VERSION

    def encode(self) -> bytes:
        if not 0 <= self.msg_type <= 0xFF:
            raise ValueError("msg_type out of range")
        if not 0 <= self.seq <= 0xFF:
            raise ValueError("seq out of range")
        if len(self.payload) > MAX_PAYLOAD:
            raise ValueError("payload too large")
        body = bytes([self.version, self.msg_type, self.seq, len(self.payload)]) + self.payload
        crc = crc16_ccitt(body)
        return bytes([SOF0, SOF1]) + body + struct.pack("<H", crc)


class FrameDecoder:
    """Incremental decoder with resync-on-error semantics (SPEC.md §2)."""

    def __init__(self) -> None:
        self._buf = bytearray()
        self.crc_errors = 0
        self.format_errors = 0
        self.unknown_types = 0
        self.seq_gaps = 0
        self._last_seq: Optional[int] = None

    def feed(self, data: bytes) -> list[Frame]:
        self._buf.extend(data)
        frames: list[Frame] = []
        while True:
            # hunt for SOF
            i = 0
            while i + 1 < len(self._buf) and not (
                self._buf[i] == SOF0 and self._buf[i + 1] == SOF1
            ):
                i += 1
            if i:
                del self._buf[:i]
            if len(self._buf) < HEADER_LEN:
                break
            ver, mtype, seq, plen = self._buf[2], self._buf[3], self._buf[4], self._buf[5]
            total = HEADER_LEN + plen + CRC_LEN
            if ver != VERSION or plen > MAX_PAYLOAD:
                self.format_errors += 1
                del self._buf[0]  # resync from next byte
                continue
            if len(self._buf) < total:
                break  # wait for more data
            body = bytes(self._buf[2:HEADER_LEN + plen])
            rx_crc = self._buf[HEADER_LEN + plen] | (self._buf[HEADER_LEN + plen + 1] << 8)
            if crc16_ccitt(body) != rx_crc:
                self.crc_errors += 1
                del self._buf[0]
                continue
            if self._last_seq is not None:
                expected = (self._last_seq + 1) & 0xFF
                if seq != expected:
                    self.seq_gaps += (seq - expected) & 0xFF
            self._last_seq = seq
            frames.append(Frame(msg_type=mtype, seq=seq, payload=bytes(self._buf[HEADER_LEN:HEADER_LEN + plen]), version=ver))
            del self._buf[:total]
        return frames


# --- payload helpers -------------------------------------------------------

BTN_BITS = {
    "UP": 0, "DOWN": 1, "LEFT": 2, "RIGHT": 3, "A": 4, "B": 5, "X": 6, "Y": 7,
    "START": 8, "SELECT": 9, "MENU": 10, "POWER": 11, "L3": 12, "R3": 13,
}


def encode_input_report(seq: int, buttons: int, lx: int, ly: int, rx: int, ry: int, flags: int = 0) -> bytes:
    payload = struct.pack("<IhhhhB", buttons, lx, ly, rx, ry, flags)
    return Frame(MSG_INPUT_REPORT, seq, payload).encode()


def decode_input_report(payload: bytes) -> dict:
    """INPUT_REPORT payload: buttons u32, lx/ly/rx/ry i16 (-1000..1000), flags u8."""
    buttons, lx, ly, rx, ry, flags = struct.unpack("<IhhhhB", payload)
    return {"buttons": buttons, "lx": lx, "ly": ly, "rx": rx, "ry": ry, "flags": flags}


def encode_fw_version(seq: int, major: int, minor: int, patch: int, build: str) -> bytes:
    raw = build.encode("ascii", "replace")[:10]
    payload = bytes([major, minor, patch]) + raw.ljust(10, b"\0")
    return Frame(MSG_FW_VERSION, seq, payload).encode()

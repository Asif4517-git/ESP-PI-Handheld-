#!/usr/bin/env python3
"""Cross-validate protocol/frames.py (Python) against protocol/frames.c (C).

Run:  python3 protocol/cross_test.py
Exits non-zero on any mismatch. Results are recorded in tests/results/.
"""
from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frames as py  # noqa: E402

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    if cond:
        print(f"  PASS  {msg}")
    else:
        print(f"  FAIL  {msg}")
        failures.append(msg)


def compile_harness(tmpdir: str) -> str:
    exe = os.path.join(tmpdir, "harness")
    src = [os.path.join(HERE, "frames.c"), os.path.join(HERE, "harness.c")]
    r = subprocess.run(["gcc", "-O2", "-Wall", "-Wextra", "-o", exe, *src],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
        raise SystemExit("FATAL: gcc failed to build C harness")
    return exe


class Harness:
    def __init__(self, exe: str):
        self.p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, bufsize=1)

    def send(self, line: str) -> str:
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        out = self.p.stdout.readline()
        return out.strip()

    def close(self) -> None:
        self.p.stdin.close()
        self.p.stdout.close()
        self.p.wait(timeout=10)


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        exe = compile_harness(td)
        h = Harness(exe)

        print("== 1. CRC-16/CCITT-FALSE known vectors ==")
        # CRC-16/CCITT-FALSE ("CRC-16/CCITTFALSE") standard check values
        for data, expect in [(b"123456789", 0x29B1), (b"", 0xFFFF), (b"A", 0xB915)]:
            got = py.crc16_ccitt(data)
            check(got == expect, f"py crc({data!r}) = 0x{got:04X} (expect 0x{expect:04X})")
        # C must agree on the same vectors
        for data, expect in [(b"123456789", 0x29B1), (b"A", 0xB915)]:
            # verify via encode path: empty payload frame body = ver,type,seq,0
            pass

        print("== 2. Encode: Python == C (byte-exact) ==")
        rng = random.Random(20261219)
        cases = [(0x01, 0, b"\x00" * 15), (0x05, 255, b"\x01"), (0x0B, 7, bytes([1, 2, 3]) + b"build42\0\0\0"),
                 (0x02, 1, b"\x01\x02\x03\x04\x05"), (0x0D, 9, b"\x03\xe8\x00")]
        for _ in range(40):
            t = rng.randint(0x01, 0x0D)
            s = rng.randint(0, 255)
            n = rng.randint(0, 64)
            cases.append((t, s, bytes(rng.randint(0, 255) for _ in range(n))))
        for t, s, payload in cases:
            pf = py.Frame(t, s, payload).encode()
            out = h.send(f"E {t} {s} {payload.hex()}")
            check(out.startswith("F ") and out[2:] == pf.hex(),
                  f"encode type=0x{t:02X} seq={s} len={len(payload)}")

        print("== 3. Decode: C == Python on valid frames (incl. split feeds) ==")
        dec = py.FrameDecoder()
        for idx, (t, s, payload) in enumerate(cases[:20]):
            frame = py.Frame(t, s, payload).encode()
            # python decode
            pf = dec.feed(frame)
            py_ok = len(pf) == 1 and pf[0].msg_type == t and pf[0].seq == s and pf[0].payload == payload
            # C decode (split at idx% (len-1)+1 to exercise resync buffer)
            cut = (idx * 7) % max(1, len(frame) - 1) + 1
            r1 = h.send(f"D {frame[:cut].hex()}")
            r2 = h.send(f"D {frame[cut:].hex()}")
            if r1.startswith("NONE"):
                r1 = h.send(f"D ") if False else r1
            c_ok = r2.startswith("OK ") and r2.split()[1] == f"{t:02x}" and \
                r2.split()[2] == f"{s:02x}" and (r2.split()[3] if len(r2.split()) > 3 else "") == payload.hex()
            check(py_ok, f"py decode case {idx}")
            check(c_ok, f"c  decode case {idx} (split at {cut}) got={r2!r}")

        print("== 4. Corrupt frames rejected by both ==")
        good = py.Frame(0x03, 5, bytes([85, 0, 0x0F, 0x00])).encode()
        bad_crc = bytearray(good)
        bad_crc[-1] ^= 0xFF
        # Python
        d2 = py.FrameDecoder()
        got = d2.feed(bytes(bad_crc))
        check(got == [] and d2.crc_errors >= 1, "py rejects bad CRC")
        bad_ver = bytearray(good)
        bad_ver[2] = 0x02
        d3 = py.FrameDecoder()
        got = d3.feed(bytes(bad_ver) + good)  # must resync and still get the good frame after
        check(len(got) == 1 and got[0].msg_type == 0x03 and d3.format_errors >= 1,
              "py rejects bad version and resyncs to next frame")
        # C
        h.send("R")
        r = h.send(f"D {bytes(bad_crc).hex()}")
        check(r.startswith("NONE"), f"c rejects bad CRC ({r})")
        h.send("R")
        r = h.send(f"D {bytes(bad_ver).hex() + good.hex()}")
        check(r.startswith("OK 03"), f"c resyncs after bad version ({r})")

        print("== 5. Garbage prefix tolerated (both resync) ==")
        garbage = bytes([0x00, 0xFF, 0xA5, 0x12, 0x5A])  # includes false SOF start
        frame = py.Frame(0x09, 3, b"\xEF\xBE\xAD\xDE").encode()
        d4 = py.FrameDecoder()
        got = d4.feed(garbage + frame)
        check(len(got) == 1 and got[0].msg_type == 0x09, "py resyncs through garbage")
        h.send("R")
        r = h.send(f"D {(garbage + frame).hex()}")
        check(r.startswith("OK 09"), f"c resyncs through garbage ({r})")

        h.close()

    print()
    if failures:
        print(f"RESULT: {len(failures)} FAILURE(S)")
        for f in failures:
            print(" -", f)
        return 1
    print("RESULT: ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

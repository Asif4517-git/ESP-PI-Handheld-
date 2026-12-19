#!/usr/bin/env python3
"""esppi-power — reacts to ESP32 SHUTDOWN_REQ with an ACK + graceful poweroff.

Flow (protocol SPEC §6): ESP sends SHUTDOWN_REQ -> we send ack_shutdown to the
hub (ESP receives SHUTDOWN_ACK) -> small delay for the ACK to flush -> systemctl poweroff.
The ESP drops PI_ENABLE after ACK + line silence; we never cut power ourselves.
"""
import argparse, json, socket, sys, time

def send(sock, obj):
    sock.sendall((json.dumps(obj) + "\n").encode())

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--socket", default="/run/esppi/hub.sock")
    ap.add_argument("--settle", type=float, default=1.0,
                    help="seconds to wait after ACK before poweroff")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the action instead of powering off (bench)")
    args = ap.parse_args()

    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    for _ in range(20):  # wait for hub to come up
        try:
            s.connect(args.socket); break
        except OSError:
            time.sleep(0.5)
    else:
        print("esppi-power: hub socket unavailable", file=sys.stderr); return 1

    send(s, {"op": "subscribe"})
    buf = b""
    while True:
        data = s.recv(4096)
        if not data:
            print("esppi-power: hub closed connection", file=sys.stderr); return 1
        buf += data
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("ev") == "shutdown_req":
                reason = ev.get("reason", 0)
                print(f"esppi-power: shutdown requested (reason={reason})")
                send(s, {"op": "ack_shutdown"})
                time.sleep(args.settle)   # let SHUTDOWN_ACK reach the ESP
                if args.dry_run:
                    print("esppi-power: DRY-RUN — would run: systemctl poweroff")
                    return 0
                import subprocess
                subprocess.run(["systemctl", "poweroff"], check=False)
                return 0

if __name__ == "__main__":
    sys.exit(main())

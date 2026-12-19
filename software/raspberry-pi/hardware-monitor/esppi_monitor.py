#!/usr/bin/env python3
"""esppi-monitor — builds /run/esppi/telemetry.json from REAL sources only.

Sources: sysfs thermal/mem/disk, loadavg, hub socket (link, battery, firmware).
Missing telemetry is reported as null/"unavailable" — never fabricated (spec §15).
"""
import argparse, json, os, socket, time

def rd(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default

def cpu_temp_c():
    # thermal zone 0 (SoC) — millidegrees
    v = rd("/sys/class/thermal/thermal_zone0/temp")
    return round(int(v) / 1000, 1) if v and v.lstrip("-").isdigit() else None

def cpu_percent(interval=0.5):
    def snap():
        p = rd("/proc/stat")
        f = [int(x) for x in p.split()[1:5]]
        idle, total = f[3], sum(f)
        return idle, total
    a, b = snap(), snap() if False else None
    t0, tt0 = a
    time.sleep(interval)
    t1, tt1 = snap()
    if tt1 == tt0: return None
    return round(100.0 * (1 - (t1 - t0) / (tt1 - tt0)), 1)

def mem_pct():
    info = {}
    for line in (rd("/proc/meminfo") or "").splitlines():
        k, v = line.split(":")
        info[k] = int(v.split()[0])
    if "MemTotal" not in info: return None
    used = info["MemTotal"] - info.get("MemAvailable", info["MemFree"])
    return round(100.0 * used / info["MemTotal"], 1)

def disk_pct(path="/"):
    st = os.statvfs(path)
    tot = st.f_blocks * st.f_frsize
    if not tot: return None
    return round(100.0 * (tot - st.f_bfree) / tot, 1)

def hub_snapshot(sock_path):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(2.0)
        s.connect(sock_path)
        s.sendall(b'{"op":"subscribe"}\n')
        buf = b""
        deadline = time.time() + 1.5
        out = None
        while time.time() < deadline:
            try:
                d = s.recv(4096)
            except socket.timeout:
                break
            if not d: break
            buf += d
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if not line.strip(): continue
                ev = json.loads(line)
                if ev.get("ev") == "status":
                    out = ev  # latest status frame carries link + battery
        s.close()
        return out
    except OSError:
        return None

def uptime_s():
    v = rd("/proc/uptime")
    return round(float(v.split()[0]), 1) if v else None

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--socket", default="/run/esppi/hub.sock")
    ap.add_argument("--out", default="/run/esppi/telemetry.json")
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--once", action="store_true")
    args = ap.parse_args()

    while True:
        hub = hub_snapshot(args.socket)
        tel = {
            "ts": int(time.time()),
            "cpu_percent": cpu_percent(),
            "cpu_temp_c": cpu_temp_c(),
            "mem_percent": mem_pct(),
            "disk_percent": disk_pct(),
            "uptime_s": uptime_s(),
            "esp": None if hub is None else {
                "link": hub.get("link"), "state": hub.get("state"),
                "battery": hub.get("battery"),
            },
            "fan": None,           # reported by ESP STATUS when fan state lands
            "firmware": None,      # filled from fw_version event (hub persists it)
        }
        if tel["esp"] is None:
            tel["esp"] = {"link": {"alive": False}, "note": "hub unavailable"}
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        tmp = args.out + ".tmp"
        with open(tmp, "w") as f:
            json.dump(tel, f, indent=1)
        os.replace(tmp, args.out)
        if args.once:
            print(json.dumps(tel, indent=1))
            return 0
        time.sleep(args.interval)

if __name__ == "__main__":
    import sys
    sys.exit(main())

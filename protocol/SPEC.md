# ESP32 ↔ Pi UART protocol — SPEC v1

**Status:** draft v1, implemented in `frames.py` (Python, used by `esppi-hub`) and `frames.c`/`frames.h` (C, used by ESP32 firmware). Cross-tested: `python3 protocol/cross_test.py`.

## 1. Physical layer
- 115200 baud, 8-N-1, UART1 on ESP32 GPIO17 (TX) / GPIO16 (RX), through the TXU0202 isolator to Pi GPIO15 (RX) / GPIO14 (TX).
- Pi = command side (requests, config, shutdown). ESP = stream side (input reports, telemetry, heartbeats).

## 2. Frame format (little-endian)

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 1 | SOF0 | `0xA5` |
| 1 | 1 | SOF1 | `0x5A` |
| 2 | 1 | version | `0x01` |
| 3 | 1 | msg_type | see §3 |
| 4 | 1 | seq | rolling 0–255 per direction |
| 5 | 1 | payload_len | 0–64 |
| 6 | N | payload | ≤64 bytes |
| 6+N | 2 | crc16 | CRC-16/CCITT-FALSE over bytes `[2 .. 6+N-1]`, stored low byte first |

- Max frame size: 6+64+2 = 72 bytes (≈6.3 ms at 115200).
- CRC-16/CCITT-FALSE: poly `0x1021`, init `0xFFFF`, refin=false, refout=false, xorout=`0x0000`.
- Resync rule: receiver hunts for `A5 5A`, validates version, len ≤64, CRC; on any failure it resynchronizes from the next byte and increments an error counter.
- Loss detection: gap in `seq` > 1 → count lost frames (do not resync).

## 3. Message types

| ID | Name | Dir | Payload |
|---|---|---|---|
| `0x01` | INPUT_REPORT | ESP→Pi | `buttons u32` (bitmask §4), `lx,ly,rx,ry i16` (calibrated, −1000..+1000, little-endian two's complement), `flags u8` |
| `0x02` | HEARTBEAT | ESP→Pi | `uptime_ms u32`, `state u8` (see §5) |
| `0x03` | BATTERY | ESP→Pi | `percent u8` (0–100, 0xFF=n/a), `flags u8` (bit0=charging, bit1=fault), `voltage_mv u16` (0xFFFF=n/a) |
| `0x04` | FAN_STATE | ESP→Pi | `on u8`, `source u8` (0=off,1=manual,2=thermal) |
| `0x05` | SHUTDOWN_REQ | **ESP→Pi** | `reason u8` (0=user,1=low_batt,2=error) — raised by long-press or critical battery |
| `0x06` | SHUTDOWN_ACK | **Pi→ESP** | `ok u8` — sent by the Pi power service just before halting |
| `0x07` | SET_FAN | Pi→ESP | `on u8` |
| `0x08` | SET_FAN_MODE | Pi→ESP | `mode u8` (0=off,1=manual,2=thermal) |
| `0x09` | PING | both | `token u32` (echo) |
| `0x0A` | PONG | both | `token u32` |
| `0x0B` | FW_VERSION | ESP→Pi | `major,minor,patch u8`, `build[10]` ASCII (NUL-padded) |
| `0x0C` | STATUS | ESP→Pi | `bits u16` (bit0=SD, bit1=MCP23017, bit2=gauge, bit3=selftest_ok, bit4=overtemp), `error_count u16` |
| `0x0D` | ERROR | ESP→Pi | `code u8`, `arg u16` |

Unknown msg_type: receiver ignores the frame (forward compatibility), counts it.

## 4. Button bitmask (INPUT_REPORT.buttons, u32)

| Bit | Key | Bit | Key | Bit | Key |
|---|---|---|---|---|---|
| 0 | UP | 5 | B | 10 | MENU |
| 1 | DOWN | 6 | X | 11 | POWER |
| 2 | LEFT | 7 | Y | 12 | L3 |
| 3 | RIGHT | 8 | START | 13 | R3 |
| 4 | A | 9 | SELECT | 14..31 | reserved 0 |

Released=0, pressed=1 (active-low hardware is normalized in firmware). POWER bit mirrors the GPIO27 key state.

## 5. ESP power `state` (HEARTBEAT)

`0`=BOOT, `1`=RUN, `2`=SHUTDOWN_PENDING, `3`=STANDBY_REQUESTED, `4`=FAULT

## 6. Timing & lifecycle

- ESP streams INPUT_REPORT at 50 Hz (20 ms) while RUN; HEARTBEAT every 1000 ms; BATTERY every 1000 ms (0xFF/0xFFFF when no gauge).
- Pi sends PING every 2 s; **hub link-dead after 3 s** without any valid frame → gamepad neutralized, UI shows "controller offline".
- Shutdown (corrected 2026-12-19 to match firmware `power_mgr`): ESP long-press/low-battery → ESP sends `SHUTDOWN_REQ` → Pi power-service sends `SHUTDOWN_ACK` and runs `systemd poweroff` → ESP waits ACK + 3 s line silence (or 15 s force) → drops `PI_ENABLE`.
- ESP TX queue: bounded (8 frames), drop-oldest, count drops in STATUS.error_count.

## 7. Test vectors

`cross_test.py` generates frames and verifies Python ↔ C byte-exact agreement (encode and decode, including corrupt-frame rejection). Vectors are committed implicitly by running the test; results recorded in `tests/results/`.

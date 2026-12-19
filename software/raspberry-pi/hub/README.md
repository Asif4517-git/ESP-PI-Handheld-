# esppi-hub — single UART owner daemon

Owns `/dev/serial0`, runs the framed protocol (`protocol/SPEC.md`), feeds the
**uinput virtual gamepad** ("ASIF Handheld Pad"), and serves the JSON-lines
Unix socket API at `/run/esppi/hub.sock` for launcher/monitor/power clients.

```bash
# on the Pi (after installing this dir to /opt/asif/esppi/hub)
sudo cp esppi-hub.service /etc/systemd/system/
sudo systemctl enable --now esppi-hub

# bench dev without hardware:
python3 -m esppi_hub.hub --serial /dev/ttyUSB0 --no-gamepad --socket /tmp/hub.sock
```

Requires: Python 3.9+, pyserial, python3-evdev (only when gamepad enabled).

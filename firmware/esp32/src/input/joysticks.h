/* joysticks.h — joystick calibration + dead-zone (pure C++, host-testable).
 * Raw ADC input 0..4095 (ESP32 12-bit). KY-023 modules run at 3.3 V (Rev C).
 */
#pragma once
#include <stdint.h>

namespace asif {

struct AxisCal {
  uint16_t raw_min = 200;     // resting extremes (defaults are placeholders —
  uint16_t raw_center = 2048; // real values come from calibration, stored in NVS)
  uint16_t raw_max = 3900;
  uint16_t deadzone = 120;    // raw-ADC units around center ignored

  // Returns -1000..+1000, 0 inside the dead-zone. Inverted axes: set invert=true.
  int16_t apply(uint16_t raw, bool invert = false) const {
    int32_t v;
    if (raw > raw_center) {
      const int32_t span = (int32_t)raw_max - (int32_t)raw_center;
      v = span > 0 ? (int32_t)(raw - raw_center) * 1000 / span : 1000;
    } else {
      const int32_t span = (int32_t)raw_center - (int32_t)raw_min;
      v = span > 0 ? -(int32_t)(raw_center - raw) * 1000 / span : -1000;
    }
    if (v > 1000) v = 1000;
    if (v < -1000) v = -1000;
    if (v > -deadzone && v < deadzone) v = 0;
    if (invert) v = -v;
    return (int16_t)v;
  }

  // Track extremes during a calibration swirl (call with every sample).
  void observe(uint16_t raw) {
    if (raw < raw_min) raw_min = raw;
    if (raw > raw_max) raw_max = raw;
  }
  void finishCalibration(uint16_t center_sample) {
    raw_center = center_sample;
    if (raw_max <= raw_center) raw_max = raw_center + 1;
    if (raw_min >= raw_center) raw_min = raw_center ? raw_center - 1 : 0;
  }
};

struct JoystickState {
  int16_t lx, ly, rx, ry;  // -1000..1000
};

class Joysticks {
public:
  AxisCal cal[4];  // 0=LX 1=LY 2=RX 3=RY

  JoystickState update(uint16_t raw_lx, uint16_t raw_ly,
                       uint16_t raw_rx, uint16_t raw_ry) {
    JoystickState s;
    s.lx = cal[0].apply(raw_lx);
    s.ly = cal[1].apply(raw_ly, /*invert=*/true);  // up = negative ADC on most mounts
    s.rx = cal[2].apply(raw_rx);
    s.ry = cal[3].apply(raw_ry, /*invert=*/true);
    return s;
  }
};

}  // namespace asif

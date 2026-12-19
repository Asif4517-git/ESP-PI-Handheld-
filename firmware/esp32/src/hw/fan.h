/* fan.h — 2-wire 5V fan, on/off only (Rev C: AO3400A low-side, GPIO26 active-HIGH).
 * No PWM/speed control is assumed (Rev C README). */
#pragma once
#include <stdint.h>

namespace asif {

class Fan {
public:
  enum class Mode : uint8_t { OFF, MANUAL_ON, THERMAL };
  void begin();                       // pin setup, gate low
  void setMode(Mode m) { mode_ = m; }
  Mode mode() const { return mode_; }
  void setThermalOn(bool hot);        // called by thermal rule
  void apply();                       // drive GPIO from mode + thermal flag
  bool isOn() const { return on_; }

private:
  Mode mode_ = Mode::OFF;
  bool thermal_hot_ = false;
  bool on_ = false;
};

}  // namespace asif

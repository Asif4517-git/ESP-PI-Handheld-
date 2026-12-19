/* battery.cpp — gauge driver lands here once hardware/power/REQUIREMENTS.md
 * selects the module (must not use I2C address 0x20 — taken by MCP23017). */
#include "battery.h"
#include <Wire.h>

namespace asif {

bool Battery::begin() {
  // TODO(H1): probe selected gauge (e.g. MAX17048 @0x36) once selected.
  present_ = false;
  return present_;
}

BatteryStatus Battery::read() {
  BatteryStatus st;
  st.present = present_;
  // TODO(H1): read percent / voltage / charging flags from the gauge.
  return st;  // percent=0xFF, voltage=0xFFFF => honest "n/a"
}

}  // namespace asif

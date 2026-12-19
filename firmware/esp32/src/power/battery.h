/* battery.h — battery telemetry via J11 (3.3 V I2C).
 * The gauge module is NOT selected yet (blocker H1). Until it is, every read
 * reports "unavailable" — never fabricated values (spec §15). */
#pragma once
#include <stdint.h>

namespace asif {

struct BatteryStatus {
  bool present = false;
  uint8_t percent = 0xFF;      // 0xFF = n/a (protocol BATTERY)
  uint16_t voltage_mv = 0xFFFF;
  bool charging = false;
  bool fault = false;
};

class Battery {
public:
  // Probe the I2C bus for the (TBD) gauge; safe to call repeatedly.
  bool begin();
  BatteryStatus read();
  bool present() const { return present_; }

private:
  bool present_ = false;
};

}  // namespace asif

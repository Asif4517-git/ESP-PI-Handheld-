/* nvs_config.h — persistent configuration (calibration, dead zones, fan prefs).
 * Backed by ESP32 NVS via Arduino Preferences (spec §11). */
#pragma once
#include <stdint.h>

namespace asif {

struct Config {
  uint16_t joy_deadzone = 120;          // raw ADC units
  uint16_t joy_min[4] = {200, 200, 200, 200};
  uint16_t joy_center[4] = {2048, 2048, 2048, 2048};
  uint16_t joy_max[4] = {3900, 3900, 3900, 3900};
  uint8_t fan_mode = 0;                 // 0 off, 1 manual, 2 thermal
  uint8_t cal_valid = 0;                // 1 once user calibration stored
};

class NvsConfig {
public:
  bool begin();
  bool load(Config &out);
  bool save(const Config &in);
  bool clear();
};

}  // namespace asif

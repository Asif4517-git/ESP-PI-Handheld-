/* nvs_config.cpp — see nvs_config.h */
#include "nvs_config.h"
#include <Preferences.h>

namespace asif {

static Preferences prefs;
static constexpr const char *kNs = "asif";

bool NvsConfig::begin() { return prefs.begin(kNs, false); }

bool NvsConfig::load(Config &out) {
  if (!prefs.isKey("cal_valid")) return false;
  out.cal_valid = prefs.getUChar("cal_valid", 0);
  out.joy_deadzone = prefs.getUShort("dz", out.joy_deadzone);
  out.fan_mode = prefs.getUChar("fan", out.fan_mode);
  char key[8];
  for (int i = 0; i < 4; i++) {
    snprintf(key, sizeof key, "mn%d", i); out.joy_min[i] = prefs.getUShort(key, out.joy_min[i]);
    snprintf(key, sizeof key, "ct%d", i); out.joy_center[i] = prefs.getUShort(key, out.joy_center[i]);
    snprintf(key, sizeof key, "mx%d", i); out.joy_max[i] = prefs.getUShort(key, out.joy_max[i]);
  }
  return true;
}

bool NvsConfig::save(const Config &in) {
  bool ok = true;
  ok &= prefs.putUChar("cal_valid", in.cal_valid) > 0;
  ok &= prefs.putUShort("dz", in.joy_deadzone) > 0;
  ok &= prefs.putUChar("fan", in.fan_mode) > 0;
  char key[8];
  for (int i = 0; i < 4; i++) {
    snprintf(key, sizeof key, "mn%d", i); ok &= prefs.putUShort(key, in.joy_min[i]) > 0;
    snprintf(key, sizeof key, "ct%d", i); ok &= prefs.putUShort(key, in.joy_center[i]) > 0;
    snprintf(key, sizeof key, "mx%d", i); ok &= prefs.putUShort(key, in.joy_max[i]) > 0;
  }
  return ok;
}

bool NvsConfig::clear() { return prefs.clear(); }

}  // namespace asif

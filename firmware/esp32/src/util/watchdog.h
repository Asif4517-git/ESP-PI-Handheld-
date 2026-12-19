/* watchdog.h — task watchdog + link watchdog (spec §11). */
#pragma once
#include <stdint.h>

namespace asif {

class Watchdog {
public:
  void begin(uint32_t timeout_ms = 5000);
  // Call from the main loop; resets the WDT if fed in time.
  void feed();
  // True if the UART link has been silent longer than limit (link watchdog).
  bool linkStale(uint32_t silence_ms, uint32_t limit_ms = 3000) const {
    return silence_ms > limit_ms;
  }
};

}  // namespace asif

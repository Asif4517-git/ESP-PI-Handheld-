/* selftest.h — hardware presence/sanity checks (spec §11). */
#pragma once
#include <stdint.h>

namespace asif {

struct SelfTestResult {
  bool mcp23017 = false;
  bool battery_gauge = false;
  bool sd_card = false;
  bool uart_link_ok = false;   // filled by main after first valid frame
  bool ok = false;             // ok = required subsystems present
};

class SelfTest {
public:
  SelfTestResult run(bool mcp_present, bool gauge_present, bool sd_present,
                     bool uart_seen_frame);
};

}  // namespace asif

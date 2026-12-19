#include "selftest.h"

namespace asif {

SelfTestResult SelfTest::run(bool mcp, bool gauge, bool sd, bool uart) {
  SelfTestResult r;
  r.mcp23017 = mcp;
  r.battery_gauge = gauge;   // optional until H1 resolved
  r.sd_card = sd;            // required for logs/config — reported, not fatal
  r.uart_link_ok = uart;     // link may come up after boot — not fatal
  // Required today: MCP23017 (all 13 buttons ride on it)
  r.ok = r.mcp23017;
  return r;
}

}  // namespace asif

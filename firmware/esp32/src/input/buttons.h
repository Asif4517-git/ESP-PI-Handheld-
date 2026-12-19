/* buttons.h — debounced button input manager (13 expander keys + power key).
 * Pure C++ (no Arduino) so it is host-testable in tests/host_test.cpp.
 * Hardware is active-low; this class works with pressed=1 normalized masks.
 */
#pragma once
#include <stdint.h>

namespace asif {

// Bit positions match protocol/SPEC.md §4 (FR_BTN_*).
enum ButtonBit : uint32_t {
  BTN_UP = 1u << 0, BTN_DOWN = 1u << 1, BTN_LEFT = 1u << 2, BTN_RIGHT = 1u << 3,
  BTN_A = 1u << 4, BTN_B = 1u << 5, BTN_X = 1u << 6, BTN_Y = 1u << 7,
  BTN_START = 1u << 8, BTN_SELECT = 1u << 9, BTN_MENU = 1u << 10,
  BTN_POWER = 1u << 11, BTN_L3 = 1u << 12, BTN_R3 = 1u << 13,
};

class ButtonManager {
public:
  static constexpr uint32_t kDebounceMs = 20;

  // mcp_raw: 16-bit PORTA|PORTB sample, 0 = pressed (active-low, pull-ups on).
  //   port A bits 0..6 = UP DOWN LEFT RIGHT A B X (GPA7 unused)
  //   port B bits 0..4 = START SELECT MENU L3 R3, bit 5 = Y
  // power_down: true while GPIO27 POWER_KEY is pressed (active-low, read by caller).
  // Returns the debounced pressed bitmask (BTN_* bits).
  uint32_t update(uint16_t mcp_raw, bool power_down, uint32_t now_ms);

  uint32_t pressed() const { return stable_; }
  uint32_t pressedEdges() const { return edges_; }   // valid for the last update() only
  uint32_t releasedEdges() const { return rel_edges_; }

  static uint32_t mapMcp(uint16_t raw);  // exposed for tests

private:
  uint32_t stable_ = 0;      // debounced state
  uint32_t cand_ = 0;        // candidate state
  uint32_t cand_since_[14] = {0};
  bool cand_valid_[14] = {false};
  uint32_t edges_ = 0, rel_edges_ = 0;
};

}  // namespace asif

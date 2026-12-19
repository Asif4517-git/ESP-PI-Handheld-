/* buttons.cpp — see buttons.h */
#include "buttons.h"

namespace asif {

static const uint8_t kBitIndex[14] = {
    // stable bit -> per-key slot (order matches enum ButtonBit)
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13};

uint32_t ButtonManager::mapMcp(uint16_t raw) {
  // PORTA = low byte, PORTB = high byte; inputs active-low => pressed = 0 bit
  const uint8_t a = (uint8_t)(raw & 0xFF);
  const uint8_t b = (uint8_t)(raw >> 8);
  uint32_t m = 0;
  if (!(a & (1u << 0))) m |= BTN_UP;
  if (!(a & (1u << 1))) m |= BTN_DOWN;
  if (!(a & (1u << 2))) m |= BTN_LEFT;
  if (!(a & (1u << 3))) m |= BTN_RIGHT;
  if (!(a & (1u << 4))) m |= BTN_A;
  if (!(a & (1u << 5))) m |= BTN_B;
  if (!(a & (1u << 6))) m |= BTN_X;
  if (!(b & (1u << 5))) m |= BTN_Y;
  if (!(b & (1u << 0))) m |= BTN_START;
  if (!(b & (1u << 1))) m |= BTN_SELECT;
  if (!(b & (1u << 2))) m |= BTN_MENU;
  if (!(b & (1u << 3))) m |= BTN_L3;
  if (!(b & (1u << 4))) m |= BTN_R3;
  return m;
}

uint32_t ButtonManager::update(uint16_t mcp_raw, bool power_down, uint32_t now_ms) {
  uint32_t raw_mask = mapMcp(mcp_raw);
  if (power_down) raw_mask |= BTN_POWER;

  edges_ = 0;
  rel_edges_ = 0;

  for (int i = 0; i < 14; i++) {
    const uint32_t bit = 1u << i;
    const bool r = (raw_mask & bit) != 0;
    const bool s = (stable_ & bit) != 0;
    if (r == s) {
      cand_valid_[i] = false;  // cancel pending change
      continue;
    }
    if (!cand_valid_[i] || r != ((cand_ & bit) != 0)) {
      cand_valid_[i] = true;
      cand_ = (cand_ & ~bit) | (r ? bit : 0);
      cand_since_[i] = now_ms;
      (void)kBitIndex;
      continue;
    }
    if ((uint32_t)(now_ms - cand_since_[i]) >= kDebounceMs) {
      stable_ = (stable_ & ~bit) | (r ? bit : 0);
      if (r) edges_ |= bit; else rel_edges_ |= bit;
      cand_valid_[i] = false;
    }
  }
  return stable_;
}

}  // namespace asif

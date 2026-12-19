/* mcp23017.h — minimal register-level driver for MCP23017T-E/SO (Rev C U1).
 * I2C address 0x20 (A0-A2 tied to GND on the carrier).
 * Inputs only (buttons), internal pull-ups enabled by buttons.begin().
 */
#pragma once
#include <stdint.h>

namespace asif {

class Mcp23017 {
public:
  static constexpr uint8_t kAddr = 0x20;

  // Returns true if the expander ACKs on the bus.
  bool begin();

  // 0 = port A (GPA0..7), 1 = port B (GPB0..7)
  uint8_t readPort(uint8_t port);
  bool writeReg(uint8_t reg, uint8_t value);
  bool readReg(uint8_t reg, uint8_t &value);

  // Enable internal pull-ups on all 16 pins (buttons are active-low).
  bool enablePullups();

  bool present() const { return present_; }

private:
  bool present_ = false;

  // Register map (datasheet 3.5)
  static constexpr uint8_t IODIRA = 0x00;
  static constexpr uint8_t IODIRB = 0x01;
  static constexpr uint8_t GPPUA  = 0x0C;
  static constexpr uint8_t GPPUB  = 0x0D;
  static constexpr uint8_t GPIOA  = 0x12;
  static constexpr uint8_t GPIOB  = 0x13;
};

}  // namespace asif

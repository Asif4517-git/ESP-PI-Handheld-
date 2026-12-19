/* mcp23017.cpp — see mcp23017.h */
#include "mcp23017.h"
#include <Wire.h>

namespace asif {

bool Mcp23017::writeReg(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(kAddr);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool Mcp23017::readReg(uint8_t reg, uint8_t &value) {
  Wire.beginTransmission(kAddr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;  // repeated start
  if (Wire.requestFrom((int)kAddr, 1) != 1) return false;
  value = Wire.read();
  return true;
}

bool Mcp23017::begin() {
  Wire.begin();
  uint8_t v;
  present_ = readReg(IODIRA, v);  // probe: any register works
  return present_;
}

bool Mcp23017::enablePullups() {
  if (!present_) return false;
  // All pins inputs (1) with pull-ups (1)
  return writeReg(IODIRA, 0xFF) && writeReg(IODIRB, 0xFF) &&
         writeReg(GPPUA, 0xFF) && writeReg(GPPUB, 0xFF);
}

uint8_t Mcp23017::readPort(uint8_t port) {
  uint8_t v = 0xFF;  // fail-safe: all released if bus dies
  readReg(port == 0 ? GPIOA : GPIOB, v);
  return v;
}

}  // namespace asif

/* fan.cpp — see fan.h */
#include "fan.h"
#include <Arduino.h>
#include "config/pins.h"

namespace asif {

void Fan::begin() {
  pinMode(PIN_FAN_GATE_CTRL, OUTPUT);
  digitalWrite(PIN_FAN_GATE_CTRL, LOW);  // R7 pulls gate low => default off
  on_ = false;
}

void Fan::setThermalOn(bool hot) { thermal_hot_ = hot; }

void Fan::apply() {
  on_ = (mode_ == Mode::MANUAL_ON) ||
        (mode_ == Mode::THERMAL && thermal_hot_);
  digitalWrite(PIN_FAN_GATE_CTRL, on_ ? HIGH : LOW);
}

}  // namespace asif

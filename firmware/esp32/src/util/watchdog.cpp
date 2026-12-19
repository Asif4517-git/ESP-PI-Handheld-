/* watchdog.cpp — see watchdog.h */
#include "watchdog.h"
#include <Arduino.h>
#include <esp_task_wdt.h>

namespace asif {

void Watchdog::begin(uint32_t timeout_ms) {
  esp_task_wdt_init(timeout_ms / 1000, true);  // panic => reboot
  esp_task_wdt_add(nullptr);
}

void Watchdog::feed() { esp_task_wdt_reset(); }

}  // namespace asif

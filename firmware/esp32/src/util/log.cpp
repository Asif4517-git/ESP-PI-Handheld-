/* log.cpp — see log.h */
#include "log.h"
#include <Arduino.h>
#include <stdarg.h>

namespace asif {

static LogLevel g_level = LogLevel::INFO;

void logSetLevel(LogLevel lvl) { g_level = lvl; }

static const char *prefix(LogLevel l) {
  switch (l) {
    case LogLevel::DEBUG: return "D";
    case LogLevel::INFO:  return "I";
    case LogLevel::WARN:  return "W";
    case LogLevel::ERROR: return "E";
  }
  return "?";
}

void logPrint(LogLevel lvl, const char *tag, const char *fmt, ...) {
  if (lvl < g_level) return;
  char buf[160];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf, sizeof buf, fmt, ap);
  va_end(ap);
  Serial.printf("[%s/%s] %s\n", prefix(lvl), tag, buf);
}

}  // namespace asif

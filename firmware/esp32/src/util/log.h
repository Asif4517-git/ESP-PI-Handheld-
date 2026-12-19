/* log.h — leveled serial debug logging (spec §11). */
#pragma once
#include <stdint.h>

namespace asif {

enum class LogLevel : uint8_t { DEBUG = 0, INFO, WARN, ERROR };

void logSetLevel(LogLevel lvl);
void logPrint(LogLevel lvl, const char *tag, const char *fmt, ...)
#if defined(__GNUC__)
    __attribute__((format(printf, 3, 4)))
#endif
    ;

}  // namespace asif

#define LOGD(tag, ...) ::asif::logPrint(::asif::LogLevel::DEBUG, tag, __VA_ARGS__)
#define LOGI(tag, ...) ::asif::logPrint(::asif::LogLevel::INFO, tag, __VA_ARGS__)
#define LOGW(tag, ...) ::asif::logPrint(::asif::LogLevel::WARN, tag, __VA_ARGS__)
#define LOGE(tag, ...) ::asif::logPrint(::asif::LogLevel::ERROR, tag, __VA_ARGS__)

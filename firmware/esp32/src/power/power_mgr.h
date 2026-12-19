/* power_mgr.h — phone-like power state machine (pure C++, host-testable).
 *
 * Behaviours (spec §7):
 *   - short press while off  -> wake (handled by RTC deep-sleep reset; BOOT asserts enable)
 *   - long press while on    -> request graceful Pi shutdown (SHUTDOWN_REQ/ACK)
 *   - auto shutdown on critical battery
 *   - ESP never cuts its own rail; it cuts PI_ENABLE after the Pi acked + line silence
 *
 * GPIO25 (PI_ENABLE) is pulled LOW on the carrier (R5 100k) => Pi rail OFF by
 * default; this machine only ever drives it HIGH to turn the Pi branch on.
 */
#pragma once
#include <stdint.h>

namespace asif {

class PowerManager {
public:
  enum class State : uint8_t {
    BOOT,              // ESP just started; self-test then assert pi_enable
    RUN,               // Pi on, system live
    SHUTDOWN_PENDING,  // SHUTDOWN_REQ sent (or sending), waiting ACK/silence
    ENTERING_STANDBY,  // pi_enable dropped, brief discharge delay
    STANDBY,           // deep sleep requested
    FAULT,             // safe: Pi off, stay awake, report error
  };

  static constexpr uint32_t kLongPressMs = 1000;
  static constexpr uint32_t kAckGraceMs = 15000;   // no ACK -> force shutdown
  static constexpr uint32_t kSilenceMs = 3000;     // line quiet after ACK -> cut rail
  static constexpr uint32_t kStandbyDelayMs = 500; // rail discharge delay

  struct Inputs {
    bool key_down = false;
    uint32_t key_held_ms = 0;
    bool shutdown_ack = false;        // latched: we have seen SHUTDOWN_ACK
    uint32_t uart_silence_ms = 0;     // since any valid frame in either dir
    bool low_battery_critical = false;
    bool selftest_ok = true;
    uint32_t now_ms = 0;
  };

  struct Output {
    bool pi_enable = false;        // drive on GPIO25
    bool send_shutdown_req = false;  // one-shot: link layer emits SHUTDOWN_REQ
    bool enter_standby = false;    // one-shot: caller starts deep sleep
    State state = State::BOOT;
  };

  Output tick(const Inputs &in);
  State state() const { return st_; }
  const char *stateName() const;

private:
  State st_ = State::BOOT;
  uint32_t state_since_ = 0;
  bool boot_started_ = false;
  bool req_sent_ = false;
  bool ack_seen_ = false;
  bool standby_sent_ = false;
};

}  // namespace asif

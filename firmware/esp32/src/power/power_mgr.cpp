/* power_mgr.cpp — see power_mgr.h */
#include "power_mgr.h"

namespace asif {

PowerManager::Output PowerManager::tick(const Inputs &in) {
  Output out;
  out.state = st_;

  switch (st_) {
    case State::BOOT:
      if (!boot_started_) {   // latch entry time once, not every tick
        boot_started_ = true;
        state_since_ = in.now_ms;
      }
      if (!in.selftest_ok) {
        st_ = State::FAULT;   // fail-safe: never boot the Pi on a bad self-test
        out.pi_enable = false;
        break;
      }
      out.pi_enable = true;  // boot the Pi once we are alive
      if (in.key_held_ms >= kLongPressMs && in.key_down) {
        // Long press during boot: skip Pi boot entirely (stay off)
        st_ = State::SHUTDOWN_PENDING;
        req_sent_ = false;
        ack_seen_ = false;
        out.pi_enable = false;
        out.send_shutdown_req = true;  // tell a booted Pi (if any) to halt
        req_sent_ = true;
      } else if ((uint32_t)(in.now_ms - state_since_) > 100) {
        st_ = State::RUN;  // give the Pi 100 ms of stable rail before RUN
      }
      break;

    case State::RUN:
      out.pi_enable = true;
      if (in.low_battery_critical ||
          (in.key_down && in.key_held_ms >= kLongPressMs)) {
        st_ = State::SHUTDOWN_PENDING;
        state_since_ = in.now_ms;
        req_sent_ = false;
        ack_seen_ = false;
      }
      break;

    case State::SHUTDOWN_PENDING:
      out.pi_enable = true;  // keep Pi alive until it halts itself
      if (!req_sent_) {
        out.send_shutdown_req = true;
        req_sent_ = true;   // grace timer keeps measuring from state entry
      }
      if (in.shutdown_ack) ack_seen_ = true;
      {
        const bool acked_and_quiet =
            ack_seen_ && in.uart_silence_ms >= kSilenceMs;
        const bool forced = (uint32_t)(in.now_ms - state_since_) >= kAckGraceMs;
        if (acked_and_quiet || forced) {
          st_ = State::ENTERING_STANDBY;
          state_since_ = in.now_ms;
          out.pi_enable = false;
        }
      }
      break;

    case State::ENTERING_STANDBY:
      out.pi_enable = false;
      if ((uint32_t)(in.now_ms - state_since_) >= kStandbyDelayMs) {
        st_ = State::STANDBY;
        state_since_ = in.now_ms;
      }
      break;

    case State::STANDBY:
      out.pi_enable = false;
      if (!standby_sent_) {
        out.enter_standby = true;  // one-shot deep sleep
        standby_sent_ = true;
      }
      break;

    case State::FAULT:
      out.pi_enable = false;  // fail-safe: Pi rail off
      break;
  }
  out.state = st_;
  return out;
}

const char *PowerManager::stateName() const {
  switch (st_) {
    case State::BOOT: return "BOOT";
    case State::RUN: return "RUN";
    case State::SHUTDOWN_PENDING: return "SHUTDOWN_PENDING";
    case State::ENTERING_STANDBY: return "ENTERING_STANDBY";
    case State::STANDBY: return "STANDBY";
    case State::FAULT: return "FAULT";
  }
  return "?";
}

}  // namespace asif

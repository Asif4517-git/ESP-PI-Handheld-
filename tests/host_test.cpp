/* host_test.cpp — host-side unit tests for the pure firmware logic.
 * Build & run:  tests/run_host_tests.sh   (g++, no hardware needed)
 *
 * Covers: protocol frames (C side), ButtonManager debounce/edges/mapping,
 * AxisCal scaling + dead-zone, PowerManager state machine (spec §7).
 */
#include <cassert>
#include <cstdio>
#include <cstring>

#include "../protocol/frames.h"
#include "../firmware/esp32/src/input/buttons.h"
#include "../firmware/esp32/src/input/joysticks.h"
#include "../firmware/esp32/src/power/power_mgr.h"

using namespace asif;

static int failures = 0;
#define CHECK(cond, msg)                                                     \
  do {                                                                       \
    if (cond) { std::printf("  PASS  %s\n", msg); }                           \
    else { std::printf("  FAIL  %s\n", msg); failures++; }                    \
  } while (0)

static void test_crc_and_encode() {
  std::printf("== frames (C) ==\n");
  CHECK(fr_crc16((const uint8_t *)"123456789", 9) == 0x29B1, "CRC-16/CCITT-FALSE check value");
  uint8_t frame[FR_MAX_FRAME];
  const uint8_t payload[2] = {0xAA, 0xBB};
  int n = fr_encode(FR_MSG_PING, 7, payload, 2, frame, sizeof frame);
  CHECK(n == 10, "encode length = 6+2+2");
  CHECK(frame[0] == 0xA5 && frame[1] == 0x5A && frame[2] == 0x01, "SOF + version");
  CHECK(frame[3] == FR_MSG_PING && frame[4] == 7 && frame[5] == 2, "type/seq/len fields");
  fr_decoder_t d;
  fr_decoder_init(&d);
  struct Cb { static void go(const fr_frame_t *f, void *) {
    assert(f->type == FR_MSG_PING && f->seq == 7 && f->len == 2);
  } };
  int got = fr_decoder_feed(&d, frame, (size_t)n, Cb::go, nullptr);
  CHECK(got == 1 && d.crc_errors == 0, "round-trip decode");
  frame[n - 1] ^= 0xFF;  // corrupt CRC
  fr_decoder_init(&d);
  got = fr_decoder_feed(&d, frame, (size_t)n, nullptr, nullptr);
  CHECK(got == 0 && d.crc_errors == 1, "corrupt CRC rejected");
}

static void test_buttons() {
  std::printf("== buttons ==\n");
  ButtonManager bm;
  const uint16_t none = 0xFFFF;  // all released (active-low)
  // press UP (port A bit0 low)
  uint16_t up = none & ~(1u << 0);
  bm.update(up, false, 0);
  CHECK(bm.pressed() == 0, "press not accepted before debounce");
  bm.update(up, false, 10);
  CHECK(bm.pressed() == 0, "still not accepted at 10 ms");
  bm.update(up, false, 25);
  CHECK(bm.pressed() == BTN_UP, "accepted after 20 ms stable");
  CHECK(bm.pressedEdges() == BTN_UP, "press edge reported");
  // glitch: release shorter than debounce must not count
  bm.update(none, false, 30);
  bm.update(up, false, 40);  // < 20 ms later back to pressed
  bm.update(up, false, 55);
  CHECK(bm.pressed() == BTN_UP, "glitch ignored");
  // real release
  bm.update(none, false, 60);
  bm.update(none, false, 85);
  CHECK(bm.pressed() == 0 && bm.releasedEdges() == BTN_UP, "release after debounce");
  // mapping: START (port B bit0), Y (port B bit5), power key
  CHECK(ButtonManager::mapMcp(none & ~(1u << 8)) == BTN_START, "map START (GPB0)");
  CHECK(ButtonManager::mapMcp(none & ~(1u << 5)) == BTN_B, "map B (port A bit5)");
  CHECK(ButtonManager::mapMcp((uint16_t)(none & ~((1u << 5) << 8))) == BTN_Y, "map Y (GPB5)");
  bm.update(none, true, 100);
  bm.update(none, true, 125);
  CHECK(bm.pressed() == BTN_POWER, "power key debounced");
}

static void test_joysticks() {
  std::printf("== joysticks ==\n");
  AxisCal ax;
  ax.raw_min = 100; ax.raw_center = 2000; ax.raw_max = 3900; ax.deadzone = 100;
  CHECK(ax.apply(2000) == 0, "center = 0");
  CHECK(ax.apply(2050) == 0, "inside dead-zone = 0");
  CHECK(ax.apply(3900) == 1000, "full right = +1000");
  CHECK(ax.apply(100) == -1000, "full left = -1000");
  CHECK(ax.apply(3000, /*invert=*/true) < 0, "invert flag flips sign");
  Joysticks js;
  js.cal[0].raw_min = 100; js.cal[0].raw_center = 2000; js.cal[0].raw_max = 3900;
  JoystickState s = js.update(3900, 2000, 2000, 2000);
  CHECK(s.lx == 1000 && s.ly == 0, "LX full deflection");
}

static void test_power() {
  std::printf("== power state machine ==\n");
  PowerManager pm;
  PowerManager::Inputs in;
  PowerManager::Output out;

  // BOOT: Pi enabled, transitions to RUN after 100 ms
  in.now_ms = 0; in.selftest_ok = true;
  out = pm.tick(in);
  CHECK(out.pi_enable && pm.state() == PowerManager::State::BOOT, "BOOT asserts PI_ENABLE");
  in.now_ms = 150;
  out = pm.tick(in);
  CHECK(pm.state() == PowerManager::State::RUN && out.pi_enable, "BOOT -> RUN after 100 ms");

  // Long press -> SHUTDOWN_PENDING, one-shot req
  in.key_down = true; in.key_held_ms = 1000; in.now_ms = 500;
  out = pm.tick(in);
  CHECK(pm.state() == PowerManager::State::SHUTDOWN_PENDING, "long press -> SHUTDOWN_PENDING");
  in.key_down = false; in.key_held_ms = 0; in.now_ms = 520;
  out = pm.tick(in);
  CHECK(out.send_shutdown_req && out.pi_enable, "SHUTDOWN_REQ one-shot, Pi still powered");

  // ACK + 3 s silence -> rail off -> standby
  in.shutdown_ack = true; in.now_ms = 1000; in.uart_silence_ms = 0;
  pm.tick(in);
  in.uart_silence_ms = 3001; in.now_ms = 4100;
  out = pm.tick(in);
  CHECK(!out.pi_enable && pm.state() == PowerManager::State::ENTERING_STANDBY,
        "ACK + silence drops PI_ENABLE");
  in.now_ms = 4700;
  out = pm.tick(in);
  CHECK(pm.state() == PowerManager::State::STANDBY, "ENTERING_STANDBY -> STANDBY after 500 ms");
  out = pm.tick(in);
  CHECK(out.enter_standby, "deep-sleep request one-shot");
  out = pm.tick(in);
  CHECK(!out.enter_standby, "deep-sleep request not repeated");

  // Forced shutdown without ACK after 15 s
  PowerManager pm2;
  in = PowerManager::Inputs{};
  in.now_ms = 0; in.selftest_ok = true;
  pm2.tick(in);
  in.now_ms = 150; pm2.tick(in);                 // RUN
  in.key_down = true; in.key_held_ms = 1000; in.now_ms = 300; pm2.tick(in);  // pending
  in.key_down = false; in.key_held_ms = 0;
  in.now_ms = 300 + PowerManager::kAckGraceMs + 1;
  out = pm2.tick(in);
  CHECK(!out.pi_enable && pm2.state() == PowerManager::State::ENTERING_STANDBY,
        "forced shutdown without ACK after grace");

  // Self-test failure -> FAULT with Pi off
  PowerManager pm3;
  in = PowerManager::Inputs{};
  in.now_ms = 0; in.selftest_ok = false;
  out = pm3.tick(in);
  CHECK(pm3.state() == PowerManager::State::FAULT && !out.pi_enable,
        "self-test failure -> FAULT, Pi rail off");

  // Low battery in RUN initiates shutdown
  PowerManager pm4;
  in = PowerManager::Inputs{};
  in.now_ms = 0; in.selftest_ok = true; pm4.tick(in);
  in.now_ms = 150; pm4.tick(in);
  in.low_battery_critical = true; in.now_ms = 200;
  out = pm4.tick(in);
  CHECK(pm4.state() == PowerManager::State::SHUTDOWN_PENDING && out.pi_enable,
        "critical battery -> graceful shutdown path");
}

int main() {
  test_crc_and_encode();
  test_buttons();
  test_joysticks();
  test_power();
  std::printf("\n%s (%d failure(s))\n", failures ? "RESULT: FAILED" : "RESULT: ALL HOST TESTS PASSED", failures);
  return failures ? 1 : 0;
}

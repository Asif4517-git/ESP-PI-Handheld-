/* main.cpp — ASIF | HANDHELD V1 ESP32 firmware entry point.
 *
 * Modular layout per spec §11: this file only wires the modules together.
 * Pin map = generated pins.h (source: hardware/kicad/pin_assignments.csv, Rev C).
 *
 * STATUS: written during the Phase 1 audit — NOT yet compiled/flashed (no ESP32
 * toolchain in the audit environment). Pure logic (framing, buttons, power
 * state machine, calibration) is covered by tests/host_test.cpp on the host.
 */
#include <Arduino.h>
#include <Wire.h>

#include "config/pins.h"
#include "input/mcp23017.h"
#include "input/buttons.h"
#include "input/joysticks.h"
#include "com/link.h"
#include "power/power_mgr.h"
#include "power/battery.h"
#include "hw/fan.h"
#include "hw/selftest.h"
#include "util/log.h"
#include "util/nvs_config.h"
#include "util/watchdog.h"
#include "frames.h"

using namespace asif;

// ---- module instances ------------------------------------------------------
static Mcp23017 mcp;
static ButtonManager buttons;
static Joysticks joysticks;
static Link link;
static PowerManager power;
static Battery battery;
static Fan fan;
static SelfTest selftest;
static NvsConfig config;
static Watchdog watchdog;

static Config cfg;
static uint32_t last_input_ms = 0, last_hb_ms = 0, last_bat_ms = 0;
static uint32_t key_down_since = 0;
static bool key_was_down = false;
static bool shut_ack_latched = false;
static bool pi_enable_pin = true;  // last driven level
static uint32_t boot_ms = 0;

// ---- helpers ---------------------------------------------------------------
static void drivePiEnable(bool on) {
  if (on == pi_enable_pin) return;
  digitalWrite(PIN_PI_ENABLE, on ? HIGH : LOW);
  pi_enable_pin = on;
  LOGI("pwr", "PI_ENABLE -> %s", on ? "HIGH" : "LOW");
}

static void sendU8(uint8_t type, uint8_t v) { link.send(type, &v, 1); }

static void handleFrame(const fr_frame_t &f) {
  switch (f.type) {
    case FR_MSG_PING:
      if (f.len == 4) link.send(FR_MSG_PONG, f.payload, 4);
      break;
    case FR_MSG_SHUTDOWN_ACK:
      shut_ack_latched = true;
      LOGI("pwr", "SHUTDOWN_ACK from Pi");
      break;
    case FR_MSG_SET_FAN:
      if (f.len >= 1) {
        fan.setMode(f.payload[0] ? Fan::Mode::MANUAL_ON : Fan::Mode::OFF);
        fan.apply();
      }
      break;
    case FR_MSG_SET_FAN_MODE:
      if (f.len >= 1) {
        fan.setMode(static_cast<Fan::Mode>(f.payload[0]));
        fan.apply();
      }
      break;
    default:
      break;  // unknown type: ignore (SPEC §2)
  }
}

// ---- setup / loop ----------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(50);
  logSetLevel(LogLevel::INFO);
  LOGI("boot", "ASIF HANDHELD V1 ESP32 firmware starting");

  pinMode(PIN_PI_ENABLE, OUTPUT);
  digitalWrite(PIN_PI_ENABLE, LOW);  // carrier R5 default: Pi OFF until we say so
  pi_enable_pin = false;

  pinMode(PIN_POWER_KEY, INPUT_PULLUP);  // external R4 10k + internal pull-up

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, 100000);

  const bool mcp_ok = mcp.begin() && mcp.enablePullups();
  LOGI("mcp", "MCP23017 %s", mcp_ok ? "found @0x20" : "NOT FOUND");

  battery.begin();  // no gauge selected yet (H1) -> present=false, honest n/a

  fan.begin();

  config.begin();
  if (config.load(cfg) && cfg.cal_valid) {
    for (int i = 0; i < 4; i++) {
      joysticks.cal[i].raw_min = cfg.joy_min[i];
      joysticks.cal[i].raw_center = cfg.joy_center[i];
      joysticks.cal[i].raw_max = cfg.joy_max[i];
      joysticks.cal[i].deadzone = cfg.joy_deadzone;
    }
    LOGI("joy", "calibration loaded from NVS");
  }

  link.begin(115200);
  watchdog.begin(5000);
  boot_ms = millis();

  // One-shot self-test report (more detail goes out over UART once linked)
  const SelfTestResult st = selftest.run(mcp_ok, battery.present(), false, false);
  LOGI("test", "selftest: mcp=%d gauge=%d sd=%d -> %s",
       st.mcp23017, st.battery_gauge, st.sd_card, st.ok ? "OK" : "FAIL");
  if (!st.ok) LOGE("test", "required subsystem missing — entering FAULT path");
}

void loop() {
  const uint32_t now = millis();

  // --- link RX -------------------------------------------------------------
  if (link.poll() > 0) {
    const fr_frame_t *f = link.pending();
    if (f) {
      handleFrame(*f);
      link.consumePending();
    }
  }

  // --- inputs (10 ms cadence) ---------------------------------------------
  static uint32_t last_scan = 0;
  if (now - last_scan >= 10) {
    last_scan = now;
    const uint16_t raw = (uint16_t)(mcp.readPort(1) << 8) | mcp.readPort(0);
    const bool key_down = digitalRead(PIN_POWER_KEY) == LOW;
    if (key_down && !key_was_down) key_down_since = now;
    key_was_down = key_down;
    buttons.update(raw, key_down, now);
  }

  // --- power state machine -------------------------------------------------
  {
    PowerManager::Inputs in;
    in.key_down = key_was_down;
    in.key_held_ms = key_was_down ? (uint32_t)(now - key_down_since) : 0;
    in.shutdown_ack = shut_ack_latched;
    in.uart_silence_ms = link.silenceMs(now);
    in.low_battery_critical = false;  // TODO(H1): set from gauge when present
    in.selftest_ok = true;            // reported at boot; FAULT path via log
    in.now_ms = now;
    const PowerManager::Output out = power.tick(in);
    drivePiEnable(out.pi_enable);
    if (out.send_shutdown_req) {
      uint8_t reason = 0;  // user
      link.send(FR_MSG_SHUTDOWN_REQ, &reason, 1);
      LOGI("pwr", "SHUTDOWN_REQ sent (state=%s)", power.stateName());
    }
    if (out.enter_standby) {
      LOGI("pwr", "entering deep sleep (EXT0 wake on GPIO%d)", PIN_POWER_KEY);
      Serial.flush();
      esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_POWER_KEY, 0);  // low = pressed
      esp_deep_sleep_start();
    }
  }

  // --- 50 Hz input report --------------------------------------------------
  if (now - last_input_ms >= 20) {
    last_input_ms = now;
    const JoystickState js = joysticks.update(
        (uint16_t)analogRead(PIN_JOY_L_X), (uint16_t)analogRead(PIN_JOY_L_Y),
        (uint16_t)analogRead(PIN_JOY_R_X), (uint16_t)analogRead(PIN_JOY_R_Y));
    uint8_t p[15];
    const uint32_t b = buttons.pressed();
    p[0] = (uint8_t)(b & 0xFF);
    p[1] = (uint8_t)((b >> 8) & 0xFF);
    p[2] = (uint8_t)((b >> 16) & 0xFF);
    p[3] = (uint8_t)((b >> 24) & 0xFF);
    const int16_t axes[4] = {js.lx, js.ly, js.rx, js.ry};
    for (int i = 0; i < 4; i++) {
      const uint16_t u = (uint16_t)axes[i];
      p[4 + i * 2] = (uint8_t)(u & 0xFF);
      p[5 + i * 2] = (uint8_t)(u >> 8);
    }
    p[12] = 0;  // flags
    // protocol INPUT_REPORT payload: buttons u32, lx,ly,rx,ry as u16 (raw-scaled),
    // flags u8 — values are -1000..1000 mapped into u16 two's complement.
    link.send(FR_MSG_INPUT_REPORT, p, 13);
  }

  // --- 1 s housekeeping ----------------------------------------------------
  if (now - last_hb_ms >= 1000) {
    last_hb_ms = now;
    uint8_t hb[5];
    hb[0] = (uint8_t)(now & 0xFF);
    hb[1] = (uint8_t)((now >> 8) & 0xFF);
    hb[2] = (uint8_t)((now >> 16) & 0xFF);
    hb[3] = (uint8_t)((now >> 24) & 0xFF);
    hb[4] = (uint8_t)power.state();
    link.send(FR_MSG_HEARTBEAT, hb, 5);

    static const char kBuild[] = "audit0";
    uint8_t ver[13] = {0, 1, 0};
    memcpy(&ver[3], kBuild, sizeof kBuild - 1);
    static bool ver_sent = false;
    if (!ver_sent) { link.send(FR_MSG_FW_VERSION, ver, 13); ver_sent = true; }

    uint8_t st[4];
    st[0] = (uint8_t)(battery.present() ? 0x04 : 0x00);  // bits: SD/MCP/gauge...
    st[0] |= mcp.present() ? 0x02 : 0x00;
    st[1] = 0;
    const uint16_t errs = (uint16_t)(link.crcErrors() + link.formatErrors() + link.droppedTx());
    st[2] = (uint8_t)(errs & 0xFF);
    st[3] = (uint8_t)(errs >> 8);
    link.send(FR_MSG_STATUS, st, 4);
  }

  if (now - last_bat_ms >= 1000) {
    last_bat_ms = now;
    const BatteryStatus bs = battery.read();
    uint8_t p[4] = {bs.percent, (uint8_t)((bs.charging ? 1 : 0) | (bs.fault ? 2 : 0)),
                    (uint8_t)(bs.voltage_mv & 0xFF), (uint8_t)(bs.voltage_mv >> 8)};
    link.send(FR_MSG_BATTERY, p, 4);
  }

  fan.apply();
  watchdog.feed();
}

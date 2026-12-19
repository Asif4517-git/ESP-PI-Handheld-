/* link.h — UART link over Serial1 (GPIO17 TX / GPIO16 RX) using protocol frames.
 * Arduino-dependent; framing logic lives in lib/asif_frames (protocol/).
 */
#pragma once
#include <stdint.h>
#include "frames.h"

namespace asif {

class Link {
public:
  void begin(unsigned long baud = 115200);

  // Pump RX bytes; returns number of frames received during this call.
  int poll();

  // Queue a frame for TX (bounded, drop-oldest — SPEC §6).
  bool send(uint8_t type, const uint8_t *payload, uint8_t len);

  uint32_t lastRxMs() const { return last_rx_ms_; }
  uint32_t silenceMs(uint32_t now) const {
    return last_rx_ms_ ? (uint32_t)(now - last_rx_ms_) : 0xFFFFFFFFu;
  }
  uint32_t crcErrors() const { return dec_.crc_errors; }
  uint32_t formatErrors() const { return dec_.format_errors; }
  uint32_t droppedTx() const { return dropped_tx_; }

  // Newest decoded frame; call consumePending() when handled.
  const fr_frame_t *pending() const { return has_pending_ ? &pending_ : nullptr; }
  void consumePending() { has_pending_ = false; }

  // Internal: framing callback target (used by C trampoline in link.cpp).
  void onFrame(const fr_frame_t &f) {
    pending_ = f;
    has_pending_ = true;
    last_rx_ms_ = millis();
  }

private:
  fr_decoder_t dec_ = {};
  fr_frame_t pending_ = {};
  bool has_pending_ = false;
  uint8_t tx_seq_ = 0;
  uint32_t last_rx_ms_ = 0;
  uint32_t dropped_tx_ = 0;
};

}  // namespace asif

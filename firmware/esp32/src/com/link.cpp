/* link.cpp — see link.h */
#include "link.h"
#include <Arduino.h>
#include <string.h>

namespace asif {

static constexpr uint8_t kTxQueueDepth = 8;
static uint8_t q_buf[kTxQueueDepth][FR_MAX_FRAME];
static uint8_t q_len[kTxQueueDepth];
static uint8_t q_head = 0, q_tail = 0, q_count = 0;

static void rx_cb(const fr_frame_t *f, void *user) {
  static_cast<Link *>(user)->onFrame(*f);
}

void Link::begin(unsigned long baud) {
  fr_decoder_init(&dec_);
  // pins.h: PIN_ESP_RX=16 (UART RX from Pi), PIN_ESP_TX=17 (UART TX to Pi)
  Serial1.begin(baud, SERIAL_8N1, /*RX*/16, /*TX*/17);
}

int Link::poll() {
  int frames = 0;
  uint8_t buf[64];
  while (Serial1.available() > 0) {
    size_t n = Serial1.readBytes(buf, sizeof buf);
    if (!n) break;
    const bool had = has_pending_;
    fr_decoder_feed(&dec_, buf, n, rx_cb, this);
    if (has_pending_ && !had) frames++;
    else if (has_pending_ && had) frames++;  // newer frame replaced an unconsumed one
  }
  // drain TX queue whenever there is room for a full frame
  while (q_count && Serial1.availableForWrite() > (int)FR_MAX_FRAME) {
    Serial1.write(q_buf[q_head], q_len[q_head]);
    q_head = (q_head + 1) % kTxQueueDepth;
    q_count--;
  }
  return frames;
}

bool Link::send(uint8_t type, const uint8_t *payload, uint8_t len) {
  uint8_t frame[FR_MAX_FRAME];
  int n = fr_encode(type, tx_seq_++, payload, len, frame, sizeof frame);
  if (n < 0) return false;
  if (q_count == kTxQueueDepth) {  // drop oldest (SPEC §6)
    q_head = (q_head + 1) % kTxQueueDepth;
    q_count--;
    dropped_tx_++;
  }
  memcpy(q_buf[q_tail], frame, (size_t)n);
  q_len[q_tail] = (uint8_t)n;
  q_tail = (q_tail + 1) % kTxQueueDepth;
  q_count++;
  return true;
}

}  // namespace asif

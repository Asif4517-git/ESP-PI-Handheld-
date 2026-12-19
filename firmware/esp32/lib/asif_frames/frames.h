/* ASIF | HANDHELD V1 — UART framing (protocol v1) — C reference for ESP32 firmware.
 * Byte-compatible with frames.py — verified by protocol/cross_test.py.
 * SPDX-License-Identifier: MIT
 */
#ifndef ASIF_FRAMES_H
#define ASIF_FRAMES_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define FR_SOF0          0xA5u
#define FR_SOF1          0x5Au
#define FR_VERSION       0x01u
#define FR_MAX_PAYLOAD   64u
#define FR_HEADER_LEN    6u
#define FR_MAX_FRAME     (FR_HEADER_LEN + FR_MAX_PAYLOAD + 2u)

/* Message types (SPEC.md §3) */
#define FR_MSG_INPUT_REPORT   0x01u
#define FR_MSG_HEARTBEAT      0x02u
#define FR_MSG_BATTERY        0x03u
#define FR_MSG_FAN_STATE      0x04u
#define FR_MSG_SHUTDOWN_REQ   0x05u
#define FR_MSG_SHUTDOWN_ACK   0x06u
#define FR_MSG_SET_FAN        0x07u
#define FR_MSG_SET_FAN_MODE   0x08u
#define FR_MSG_PING           0x09u
#define FR_MSG_PONG           0x0Au
#define FR_MSG_FW_VERSION     0x0Bu
#define FR_MSG_STATUS         0x0Cu
#define FR_MSG_ERROR          0x0Du

/* Button bitmask bits (SPEC.md §4) */
#define FR_BTN_UP      (1u << 0)
#define FR_BTN_DOWN    (1u << 1)
#define FR_BTN_LEFT    (1u << 2)
#define FR_BTN_RIGHT   (1u << 3)
#define FR_BTN_A       (1u << 4)
#define FR_BTN_B       (1u << 5)
#define FR_BTN_X       (1u << 6)
#define FR_BTN_Y       (1u << 7)
#define FR_BTN_START   (1u << 8)
#define FR_BTN_SELECT  (1u << 9)
#define FR_BTN_MENU    (1u << 10)
#define FR_BTN_POWER   (1u << 11)
#define FR_BTN_L3      (1u << 12)
#define FR_BTN_R3      (1u << 13)

/* CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, no xorout */
uint16_t fr_crc16(const uint8_t *data, size_t len);

/* Encode a frame. Returns total frame length, or -1 on error. */
int fr_encode(uint8_t type, uint8_t seq, const uint8_t *payload, uint8_t plen,
              uint8_t *out, size_t out_cap);

/* One decoded frame. */
typedef struct {
    uint8_t type;
    uint8_t seq;
    uint8_t version;
    uint8_t len;
    uint8_t payload[FR_MAX_PAYLOAD];
} fr_frame_t;

/* Streaming decoder with resync-on-error semantics (SPEC.md §2). */
typedef struct {
    uint8_t  buf[FR_MAX_FRAME];
    size_t   len;
    uint32_t crc_errors;
    uint32_t format_errors;
    uint32_t seq_gaps;
    int      have_seq;
    uint8_t  last_seq;
} fr_decoder_t;

void fr_decoder_init(fr_decoder_t *d);

/* Feed raw bytes; invokes cb for each valid frame (cb may be NULL to just parse).
 * Returns number of frames delivered. */
int fr_decoder_feed(fr_decoder_t *d, const uint8_t *data, size_t n,
                    void (*cb)(const fr_frame_t *f, void *user), void *user);

#ifdef __cplusplus
}
#endif
#endif /* ASIF_FRAMES_H */

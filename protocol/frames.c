/* ASIF | HANDHELD V1 — UART framing (protocol v1) — C implementation.
 * Byte-compatible with frames.py — verified by protocol/cross_test.py.
 */
#include "frames.h"
#include <string.h>

uint16_t fr_crc16(const uint8_t *data, size_t len)
{
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (int b = 0; b < 8; b++) {
            if (crc & 0x8000u)
                crc = (uint16_t)((crc << 1) ^ 0x1021u);
            else
                crc = (uint16_t)(crc << 1);
        }
    }
    return crc;
}

int fr_encode(uint8_t type, uint8_t seq, const uint8_t *payload, uint8_t plen,
              uint8_t *out, size_t out_cap)
{
    if (plen > FR_MAX_PAYLOAD) return -1;
    size_t total = FR_HEADER_LEN + plen + 2u;
    if (out_cap < total) return -1;
    out[0] = FR_SOF0;
    out[1] = FR_SOF1;
    out[2] = FR_VERSION;
    out[3] = type;
    out[4] = seq;
    out[5] = plen;
    if (plen && payload) memcpy(&out[6], payload, plen);
    uint16_t crc = fr_crc16(&out[2], (size_t)(4u + plen)); /* ver..payload */
    out[FR_HEADER_LEN + plen]     = (uint8_t)(crc & 0xFFu);        /* low byte first */
    out[FR_HEADER_LEN + plen + 1] = (uint8_t)((crc >> 8) & 0xFFu);
    return (int)total;
}

void fr_decoder_init(fr_decoder_t *d)
{
    memset(d, 0, sizeof(*d));
    d->have_seq = 0;
}

int fr_decoder_feed(fr_decoder_t *d, const uint8_t *data, size_t n,
                    void (*cb)(const fr_frame_t *f, void *user), void *user)
{
    int delivered = 0;
    for (size_t i = 0; i < n; i++) {
        if (d->len < FR_MAX_FRAME)
            d->buf[d->len++] = data[i];

        for (;;) {
            /* hunt for SOF */
            size_t s = 0;
            while (s + 1 < d->len &&
                   !(d->buf[s] == FR_SOF0 && d->buf[s + 1] == FR_SOF1))
                s++;
            if (s) {
                memmove(d->buf, d->buf + s, d->len - s);
                d->len -= s;
            }
            if (d->len < FR_HEADER_LEN) break;

            uint8_t ver  = d->buf[2];
            uint8_t plen = d->buf[5];
            if (ver != FR_VERSION || plen > FR_MAX_PAYLOAD) {
                d->format_errors++;
                memmove(d->buf, d->buf + 1, d->len - 1);
                d->len--;
                continue;
            }
            size_t total = FR_HEADER_LEN + (size_t)plen + 2u;
            if (d->len < total) break; /* wait for more bytes */

            uint16_t rx = (uint16_t)(d->buf[FR_HEADER_LEN + plen] |
                                     ((uint16_t)d->buf[FR_HEADER_LEN + plen + 1] << 8));
            if (fr_crc16(&d->buf[2], 4u + plen) != rx) {
                d->crc_errors++;
                memmove(d->buf, d->buf + 1, d->len - 1);
                d->len--;
                continue;
            }

            fr_frame_t f;
            f.type    = d->buf[3];
            f.seq     = d->buf[4];
            f.version = ver;
            f.len     = plen;
            memcpy(f.payload, &d->buf[FR_HEADER_LEN], plen);

            if (d->have_seq) {
                uint8_t expected = (uint8_t)(d->last_seq + 1u);
                if (f.seq != expected)
                    d->seq_gaps += (uint32_t)((uint8_t)(f.seq - expected));
            }
            d->last_seq = f.seq;
            d->have_seq = 1;

            if (cb) cb(&f, user);
            delivered++;

            memmove(d->buf, d->buf + total, d->len - total);
            d->len -= total;
        }
    }
    return delivered;
}

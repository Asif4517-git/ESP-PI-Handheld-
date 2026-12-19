/* Test harness for cross_test.py — compiles frames.c for host testing.
 * Line protocol on stdin/stdout (hex is lowercase, no separators):
 *   E <type> <seq> <payload_hex>      -> F <frame_hex>
 *   D <frame_hex>                    -> OK <type> <seq> <payload_hex> | ERR <reason>
 *   R                                -> reset decoder counters
 */
#include "frames.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static fr_decoder_t dec;
static int last_ok = -1;
static fr_frame_t last_frame;

static void cb(const fr_frame_t *f, void *user)
{
    (void)user;
    last_ok = 1;
    last_frame = *f;
}

static int hex2bin(const char *h, uint8_t *out, size_t cap)
{
    size_t n = strlen(h);
    if (n % 2) return -1;
    if (n / 2 > cap) return -1;
    for (size_t i = 0; i < n / 2; i++) {
        unsigned v;
        if (sscanf(h + 2 * i, "%2x", &v) != 1) return -1;
        out[i] = (uint8_t)v;
    }
    return (int)(n / 2);
}

int main(void)
{
    char line[4096];
    fr_decoder_init(&dec);
    while (fgets(line, sizeof line, stdin)) {
        size_t n = strlen(line);
        while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
        if (n == 0) continue;
        if (line[0] == 'R') {
            fr_decoder_init(&dec);
            printf("OK\n");
        } else if (line[0] == 'E') {
            unsigned type, seq;
            char ph[256] = "";
            /* type and seq are DECIMAL on this interface (payload is hex) */
            if (sscanf(line, "E %u %u %255s", &type, &seq, ph) < 2) { printf("ERR args\n"); continue; }
            uint8_t payload[FR_MAX_PAYLOAD] = {0};
            int plen = 0;
            if (ph[0]) {
                plen = hex2bin(ph, payload, sizeof payload);
                if (plen < 0) { printf("ERR payload\n"); continue; }
            }
            uint8_t out[FR_MAX_FRAME];
            int r = fr_encode((uint8_t)type, (uint8_t)seq, payload, (uint8_t)plen, out, sizeof out);
            if (r < 0) { printf("ERR encode\n"); continue; }
            printf("F ");
            for (int i = 0; i < r; i++) printf("%02x", out[i]);
            printf("\n");
        } else if (line[0] == 'D') {
            uint8_t in[512];
            int n2 = hex2bin(line + 2, in, sizeof in);
            if (n2 < 0) { printf("ERR hex\n"); continue; }
            last_ok = 0;
            int got = fr_decoder_feed(&dec, in, (size_t)n2, cb, NULL);
            if (got == 1 && last_ok == 1) {
                printf("OK %02x %02x ", last_frame.type, last_frame.seq);
                for (int i = 0; i < last_frame.len; i++) printf("%02x", last_frame.payload[i]);
                printf("\n");
            } else if (got == 0) {
                printf("NONE crc=%u fmt=%u gaps=%u\n", dec.crc_errors, dec.format_errors, dec.seq_gaps);
            } else {
                printf("ERR multi\n");
            }
        } else {
            printf("ERR cmd\n");
        }
        fflush(stdout);
    }
    return 0;
}

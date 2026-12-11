#include "protocol.h"
#include "cobs.h"
#include "uart_parser.h"
#include "reference_vectors.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
static unsigned long checks;
static unsigned tests;

#define CHECK(expr) do { \
    ++checks; \
    if (!(expr)) { \
        fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #expr); \
        exit(EXIT_FAILURE); \
    } \
} while (0)

#define STATUS(expr, expected) do { \
    proto_status_t got_ = (expr); \
    proto_status_t expected_ = (expected); \
    ++checks; \
    if (got_ != expected_) { \
        fprintf(stderr, "FAIL %s:%d: %s: expected %s, actual %s\n", \
                __FILE__, __LINE__, #expr, proto_status_name(expected_), \
                proto_status_name(got_)); \
        exit(EXIT_FAILURE); \
    } \
} while (0)

static size_t unhex(const char *hex, uint8_t *out, size_t capacity)
{
    size_t length = 0;
    while (*hex != '\0') {
        char *end;
        unsigned long value = strtoul(hex, &end, 16);
        CHECK(end != hex && value <= 255 && length < capacity);
        out[length++] = (uint8_t)value;
        hex = end;
        while (*hex == ' ') ++hex;
    }
    return length;
}

static void equal_bytes(const uint8_t *actual, const uint8_t *expected, size_t length)
{
    ++checks;
    if (memcmp(actual, expected, length) != 0) {
        fprintf(stderr, "FAIL hex expected:");
        for (size_t i = 0; i < length; ++i) fprintf(stderr, " %02X", expected[i]);
        fprintf(stderr, "\nactual:");
        for (size_t i = 0; i < length; ++i) fprintf(stderr, " %02X", actual[i]);
        fprintf(stderr, "\n");
        exit(EXIT_FAILURE);
    }
}

static void print_hex(const char *label, const uint8_t *data, size_t length)
{
    printf("    %s", label);
    for (size_t i = 0; i < length; ++i) printf(" %02X", data[i]);
    putchar('\n');
}

static proto_packet_t fixture_packet(size_t index)
{
    proto_packet_t p = {0};
    p.version = PROTO_VERSION;
    p.source = PROTO_GESTURE;
    if (index == 0) {
        p.type = PROTO_BRIDGE_HELLO;
        p.source = PROTO_BRIDGE;
        p.body.hello.bridge_boot_id = UINT64_C(0x1112131415161718);
    } else if (index == 3) {
        p.type = PROTO_STOP_REQUEST;
    } else {
        p.epoch = UINT64_C(0x0102030405060708);
        p.seq = UINT32_C(0xfffffffe);
        if (index == 1) {
            p.type = PROTO_GRANT;
            p.source = PROTO_STM32;
            p.body.grant.phase = PROTO_RUN;
            p.body.grant.bridge_boot_id = UINT64_C(0x1112131415161718);
        } else {
            p.type = PROTO_REPORT;
            p.body.report.tx_boot_id = UINT64_C(0x2122232425262728);
            if (index == 2) {
                p.body.report.command_id = PROTO_FORWARD;
                p.body.report.flags = PROTO_ENABLE_HELD;
            } else if (index == 4) {
                p.seq = 0;
                p.body.report.flags = PROTO_ARM_EDGE;
            } else {
                p.seq = 1;
            }
        }
    }
    return p;
}

static void same_packet(const proto_packet_t *a, const proto_packet_t *b)
{
    uint8_t x[PROTO_RAW_MAX], y[PROTO_RAW_MAX];
    size_t nx, ny;
    STATUS(proto_raw_encode(a, x, sizeof x, &nx), PROTO_OK);
    STATUS(proto_raw_encode(b, y, sizeof y, &ny), PROTO_OK);
    CHECK(nx == ny);
    equal_bytes(x, y, nx);
}

static void crc_check(void)
{
    uint16_t crc;
    STATUS(proto_crc16((const uint8_t *)"123456789", 9, &crc), PROTO_OK);
    CHECK(crc == UINT16_C(0x29b1));
    printf("  CRC 123456789: expected=29B1 actual=%04X\n", (unsigned)crc);
    STATUS(proto_crc16(NULL, 0, &crc), PROTO_OK);
    CHECK(crc == UINT16_C(0xffff));
    STATUS(proto_crc16(NULL, 1, &crc), PROTO_ERR_ARGUMENT);
    STATUS(proto_crc16(NULL, 0, NULL), PROTO_ERR_ARGUMENT);
}

static void revision2_vectors(void)
{
    for (size_t i = 0; i < COUNT(reference_vectors); ++i) {
        uint8_t raw[PROTO_RAW_MAX], uart[PROTO_UART_MAX], out[PROTO_UART_MAX];
        size_t raw_size = unhex(reference_vectors[i].raw, raw, sizeof raw);
        size_t uart_size = unhex(reference_vectors[i].uart, uart, sizeof uart);
        size_t length;
        proto_packet_t p = fixture_packet(i), decoded;
        STATUS(proto_raw_encode(&p, out, sizeof out, &length), PROTO_OK);
        CHECK(length == raw_size);
        equal_bytes(out, raw, length);
        printf("  R2 %s raw expected: %s\n", reference_vectors[i].name, reference_vectors[i].raw);
        print_hex("raw actual: ", out, length);
        STATUS(proto_raw_decode(raw, raw_size, &decoded), PROTO_OK);
        same_packet(&p, &decoded);
        STATUS(proto_uart_encode(&p, out, sizeof out, &length), PROTO_OK);
        CHECK(length == uart_size);
        equal_bytes(out, uart, length);
        printf("    UART expected: %s\n", reference_vectors[i].uart);
        print_hex("UART actual:", out, length);
        STATUS(proto_cobs_decode(uart + 1, uart_size - 2, out, sizeof out, &length), PROTO_OK);
        CHECK(length == raw_size);
        equal_bytes(out, raw, length);
        printf("  R2 %-23s raw=%zu UART=%zu expected/actual=MATCH\n",
               reference_vectors[i].name, raw_size, uart_size);
    }
}

static void codec_capacity(void)
{
    for (size_t i = 0; i < COUNT(reference_vectors); ++i) {
        proto_packet_t p = fixture_packet(i);
        uint8_t reference[PROTO_UART_MAX];
        size_t raw_n = unhex(reference_vectors[i].raw, reference, sizeof reference);
        size_t uart_n = unhex(reference_vectors[i].uart, reference, sizeof reference);
        for (size_t cap = 0; cap <= PROTO_UART_MAX; ++cap) {
            uint8_t guarded[PROTO_UART_MAX + 2];
            size_t length = 999;
            memset(guarded, 0xa5, sizeof guarded);
            STATUS(proto_raw_encode(&p, guarded + 1, cap, &length),
                   cap < raw_n ? PROTO_ERR_CAPACITY : PROTO_OK);
            CHECK(length == (cap < raw_n ? 0 : raw_n));
            CHECK(guarded[0] == 0xa5);
            for (size_t k = cap + 1; k < sizeof guarded; ++k) CHECK(guarded[k] == 0xa5);
            memset(guarded, 0xa5, sizeof guarded);
            STATUS(proto_uart_encode(&p, guarded + 1, cap, &length),
                   cap < uart_n ? PROTO_ERR_CAPACITY : PROTO_OK);
            CHECK(length == (cap < uart_n ? 0 : uart_n));
            CHECK(guarded[0] == 0xa5);
            for (size_t k = cap + 1; k < sizeof guarded; ++k) CHECK(guarded[k] == 0xa5);
        }
    }
}

static void fix_crc(uint8_t *raw, size_t length)
{
    uint16_t crc;
    CHECK(length >= 2);
    STATUS(proto_crc16(raw, length - 2, &crc), PROTO_OK);
    raw[length - 2] = (uint8_t)crc;
    raw[length - 1] = (uint8_t)(crc >> 8);
}

static void reject_unchanged(const uint8_t *raw, size_t length, proto_status_t expected)
{
    proto_packet_t output = fixture_packet(1);
    unsigned char before[sizeof output];
    memcpy(before, &output, sizeof output);
    STATUS(proto_raw_decode(raw, length, &output), expected);
    /* Compare object representation only against an exact byte copy. */
    CHECK(memcmp(before, &output, sizeof output) == 0);
}

static void packet_lengths_and_corruption(void)
{
    for (size_t i = 0; i < COUNT(reference_vectors); ++i) {
        uint8_t raw[PROTO_RAW_MAX + 2], cut[PROTO_RAW_MAX];
        size_t n = unhex(reference_vectors[i].raw, raw, sizeof raw);
        for (size_t len = 0; len < n; ++len) {
            /* Put the last available input byte at the allocation boundary so
             * ASan detects reads beyond a claimed truncated length. */
            uint8_t *tail = cut + sizeof cut - len;
            memcpy(tail, raw, len);
            reject_unchanged(tail, len, PROTO_ERR_LENGTH);
        }
        raw[n] = 0;
        reject_unchanged(raw, n + 1, PROTO_ERR_LENGTH);
        for (size_t byte = 0; byte < n; ++byte) {
            for (unsigned bit = 0; bit < 8; ++bit) {
                proto_packet_t out;
                raw[byte] ^= (uint8_t)(1u << bit);
                CHECK(proto_raw_decode(raw, n, &out) != PROTO_OK);
                raw[byte] ^= (uint8_t)(1u << bit);
            }
        }
        for (unsigned payload = 0; payload <= 255; ++payload) {
            if (payload == (unsigned)(n - PROTO_RAW_MIN)) continue;
            raw[3] = (uint8_t)payload;
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_LENGTH);
        }
    }
    {
        uint8_t raw[PROTO_RAW_MAX + 1] = {0};
        reject_unchanged(raw, sizeof raw, PROTO_ERR_LENGTH);
    }
}

static void schema_fields(void)
{
    for (size_t i = 0; i < COUNT(reference_vectors); ++i) {
        uint8_t raw[PROTO_RAW_MAX];
        size_t n = unhex(reference_vectors[i].raw, raw, sizeof raw);
        const uint8_t source = raw[2], type = raw[1];
        for (unsigned v = 0; v <= 255; ++v) {
            if (v == PROTO_VERSION) continue;
            raw[0] = (uint8_t)v;
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_VERSION);
        }
        raw[0] = PROTO_VERSION;
        for (unsigned s = 0; s <= 255; ++s) {
            if (s == source) continue;
            raw[2] = (uint8_t)s;
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_SOURCE);
        }
        raw[2] = source;
        raw[1] = 0xff;
        fix_crc(raw, n);
        reject_unchanged(raw, n, PROTO_ERR_TYPE);
        raw[1] = type;
    }
    for (size_t i = 0; i <= 3; ++i) {
        uint8_t raw[PROTO_RAW_MAX];
        size_t n = unhex(reference_vectors[i].raw, raw, sizeof raw);
        if (i == 0 || i == 3) {
            raw[4] = 1;
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_SCHEMA);
            raw[4] = 0;
            raw[12] = 1;
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_SCHEMA);
            raw[12] = 0;
        } else {
            memset(raw + 4, 0, 8);
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_SCHEMA);
            n = unhex(reference_vectors[i].raw, raw, sizeof raw);
        }
        if (i != 3) {
            memset(raw + (i == 1 ? 17 : 16), 0, 8);
            fix_crc(raw, n);
            reject_unchanged(raw, n, PROTO_ERR_SCHEMA);
        }
    }
    for (unsigned phase = 0; phase <= 255; ++phase) {
        uint8_t raw[PROTO_RAW_MAX];
        proto_packet_t p;
        size_t n = unhex(reference_vectors[1].raw, raw, sizeof raw);
        raw[16] = (uint8_t)phase;
        fix_crc(raw, n);
        STATUS(proto_raw_decode(raw, n, &p), phase <= PROTO_RUN ? PROTO_OK : PROTO_ERR_SCHEMA);
    }
    /* Header length is self-consistent and CRC valid, but disagrees with type. */
    for (size_t i = 0; i < COUNT(reference_vectors); ++i) {
        uint8_t raw[PROTO_RAW_MAX] = {0};
        size_t n = unhex(reference_vectors[i].raw, raw, sizeof raw);
        ++raw[3];
        fix_crc(raw, n + 1);
        reject_unchanged(raw, n + 1, PROTO_ERR_LENGTH);
    }
}

static void report_command_flags_exhaustive(void)
{
    uint8_t raw[PROTO_RAW_MAX];
    size_t n = unhex(reference_vectors[2].raw, raw, sizeof raw);
    unsigned valid = 0;
    for (unsigned command = 0; command <= 255; ++command) {
        for (unsigned flags = 0; flags <= 255; ++flags) {
            proto_packet_t decoded;
            proto_packet_t p = fixture_packet(2);
            const int allowed = (command == PROTO_STOP && (flags == 0 || flags == PROTO_ARM_EDGE)) ||
                                (command >= PROTO_FORWARD && command <= PROTO_RIGHT &&
                                 flags == PROTO_ENABLE_HELD);
            uint8_t output[PROTO_RAW_MAX];
            size_t output_length;
            raw[24] = (uint8_t)command;
            raw[25] = (uint8_t)flags;
            fix_crc(raw, n);
            STATUS(proto_raw_decode(raw, n, &decoded), allowed ? PROTO_OK : PROTO_ERR_SCHEMA);
            p.body.report.command_id = (uint8_t)command;
            p.body.report.flags = (uint8_t)flags;
            STATUS(proto_raw_encode(&p, output, sizeof output, &output_length),
                   allowed ? PROTO_OK : PROTO_ERR_SCHEMA);
            if (allowed) ++valid;
            else CHECK(output_length == 0);
        }
    }
    CHECK(valid == 6);
    printf("  REPORT command/flags: 65536 combinations, valid=%u\n", valid);
}

static void endian_boundaries(void)
{
    const uint64_t ids[] = {1, UINT64_C(0x8000000000000000), UINT64_MAX};
    const uint32_t sequences[] = {0, UINT32_C(0x80000000), UINT32_MAX};
    for (size_t v = 0; v < COUNT(reference_vectors); ++v) {
        for (size_t j = 0; j < COUNT(ids); ++j) {
            proto_packet_t p = fixture_packet(v), decoded;
            uint8_t raw[PROTO_RAW_MAX];
            size_t length;
            if (p.type == PROTO_GRANT || p.type == PROTO_REPORT) {
                p.epoch = ids[j];
                p.seq = sequences[j];
            }
            if (p.type == PROTO_GRANT) p.body.grant.bridge_boot_id = ids[j];
            if (p.type == PROTO_REPORT) p.body.report.tx_boot_id = ids[j];
            if (p.type == PROTO_BRIDGE_HELLO) p.body.hello.bridge_boot_id = ids[j];
            STATUS(proto_raw_encode(&p, raw, sizeof raw, &length), PROTO_OK);
            for (unsigned k = 0; k < 8; ++k) CHECK(raw[4 + k] == (uint8_t)(p.epoch >> (8u * k)));
            for (unsigned k = 0; k < 4; ++k) CHECK(raw[12 + k] == (uint8_t)(p.seq >> (8u * k)));
            STATUS(proto_raw_decode(raw, length, &decoded), PROTO_OK);
            CHECK(decoded.epoch == p.epoch && decoded.seq == p.seq);
            if (p.type == PROTO_GRANT) CHECK(decoded.body.grant.bridge_boot_id == ids[j]);
            if (p.type == PROTO_REPORT) CHECK(decoded.body.report.tx_boot_id == ids[j]);
            if (p.type == PROTO_BRIDGE_HELLO) CHECK(decoded.body.hello.bridge_boot_id == ids[j]);
            same_packet(&p, &decoded);
        }
    }
}

static void cobs_case(const uint8_t *input, size_t n, const uint8_t *expected, size_t e)
{
    uint8_t out[512], decoded[512];
    size_t length;
    STATUS(proto_cobs_encode(input, n, out, sizeof out, &length), PROTO_OK);
    CHECK(length == e);
    equal_bytes(out, expected, e);
    STATUS(proto_cobs_decode(expected, e, decoded, sizeof decoded, &length), PROTO_OK);
    CHECK(length == n);
    if (n != 0) equal_bytes(decoded, input, n);
    for (size_t cap = 0; cap <= e; ++cap) {
        memset(out, 0xa5, sizeof out);
        STATUS(proto_cobs_encode(input, n, out + 1, cap, &length),
               cap < e ? PROTO_ERR_CAPACITY : PROTO_OK);
        CHECK(length == (cap < e ? 0 : e));
        CHECK(out[0] == 0xa5);
        for (size_t j = cap + 1; j < sizeof out; ++j) CHECK(out[j] == 0xa5);
    }
    for (size_t cap = 0; cap <= n; ++cap) {
        memset(decoded, 0xa5, sizeof decoded);
        STATUS(proto_cobs_decode(expected, e, decoded + 1, cap, &length),
               cap < n ? PROTO_ERR_CAPACITY : PROTO_OK);
        CHECK(length == (cap < n ? 0 : n));
        CHECK(decoded[0] == 0xa5);
        for (size_t j = cap + 1; j < sizeof decoded; ++j) CHECK(decoded[j] == 0xa5);
    }
}

static void cobs_reference_and_boundaries(void)
{
    const uint8_t empty[] = {1}, zero[] = {0}, zero_encoded[] = {1, 1};
    const uint8_t mixed[] = {0x11, 0, 0, 0x22, 0};
    const uint8_t mixed_encoded[] = {2, 0x11, 1, 2, 0x22, 1};
    uint8_t input[34], expected[35];
    cobs_case(NULL, 0, empty, sizeof empty);
    cobs_case(zero, sizeof zero, zero_encoded, sizeof zero_encoded);
    cobs_case(mixed, sizeof mixed, mixed_encoded, sizeof mixed_encoded);
    memset(input, 0xab, sizeof input);
    expected[0] = 0x23;
    memset(expected + 1, 0xab, 34);
    cobs_case(input, sizeof input, expected, sizeof expected);
    memset(input, 0, sizeof input);
    memset(expected, 1, sizeof expected);
    cobs_case(input, sizeof input, expected, sizeof expected);
    /* Exercise 0xff block path beyond the protocol's own bounded raw size. */
    {
        uint8_t long_input[254], long_expected[256];
        memset(long_input, 0x7e, sizeof long_input);
        long_expected[0] = 0xff;
        memset(long_expected + 1, 0x7e, 254);
        long_expected[255] = 1;
        cobs_case(long_input, sizeof long_input, long_expected, sizeof long_expected);
    }
}

static void cobs_malformed(void)
{
    static const uint8_t bad[][5] = {{0}, {2}, {3, 0x11}, {2, 0}, {1, 0}, {0xff, 1}};
    const size_t sizes[] = {1, 1, 2, 2, 2, 2};
    uint8_t out[PROTO_RAW_MAX], input_tail[5];
    size_t length;
    STATUS(proto_cobs_decode(NULL, 0, out, sizeof out, &length), PROTO_ERR_COBS);
    for (size_t i = 0; i < COUNT(bad); ++i) {
        uint8_t *input = input_tail + sizeof input_tail - sizes[i];
        memcpy(input, bad[i], sizes[i]);
        STATUS(proto_cobs_decode(input, sizes[i], out, sizeof out, &length), PROTO_ERR_COBS);
        CHECK(length == 0);
    }
}

static proto_ingress_t vector_ingress(size_t index)
{
    return index == 1 ? PROTO_BRIDGE_FROM_STM32_UART : PROTO_STM32_FROM_BRIDGE_UART;
}

static unsigned feed(proto_uart_parser_t *parser, const uint8_t *bytes, size_t length,
                     uint32_t now, proto_packet_t *last)
{
    unsigned packets = 0;
    for (size_t i = 0; i < length; ++i) {
        proto_uart_event_t event = proto_uart_parser_feed(parser, bytes[i], now, last);
        if (event == PROTO_UART_PACKET) ++packets;
        CHECK(parser->used <= PROTO_ENCODED_MAX);
    }
    return packets;
}

static void ingress_matrix(void)
{
    for (size_t i = 0; i < COUNT(reference_vectors); ++i) {
        proto_packet_t p = fixture_packet(i);
        uint8_t uart[PROTO_UART_MAX];
        size_t n = unhex(reference_vectors[i].uart, uart, sizeof uart);
        for (unsigned ingress = 0; ingress < 4; ++ingress) {
            proto_uart_parser_t parser;
            proto_packet_t output = fixture_packet(1);
            const int allowed = ingress < 2 ? p.type == PROTO_GRANT :
                                ingress == 2 ? (p.type == PROTO_REPORT || p.type == PROTO_STOP_REQUEST) :
                                p.type != PROTO_GRANT;
            STATUS(proto_validate_ingress(&p, (proto_ingress_t)ingress),
                   allowed ? PROTO_OK : PROTO_ERR_INGRESS);
            STATUS(proto_uart_parser_init(&parser, (proto_ingress_t)ingress), PROTO_OK);
            CHECK(feed(&parser, uart, n, 0, &output) == (allowed ? 1u : 0u));
            if (!allowed) {
                STATUS(parser.last_error, PROTO_ERR_INGRESS);
                CHECK(parser.stats.rejected == 1);
                { proto_packet_t before = fixture_packet(1); same_packet(&before, &output); }
            }
        }
    }
}

static void parser_chunks_and_truncation(void)
{
    for (size_t v = 0; v < COUNT(reference_vectors); ++v) {
        uint8_t uart[PROTO_UART_MAX];
        size_t n = unhex(reference_vectors[v].uart, uart, sizeof uart);
        proto_packet_t expected = fixture_packet(v);
        for (size_t split = 0; split <= n; ++split) {
            proto_uart_parser_t p;
            proto_packet_t out;
            unsigned packets;
            STATUS(proto_uart_parser_init(&p, vector_ingress(v)), PROTO_OK);
            packets = feed(&p, uart, split, 0, &out);
            packets += feed(&p, uart + split, n - split, 1, &out);
            CHECK(packets == 1 && p.stats.packets == 1 && p.stats.rejected == 0);
            same_packet(&expected, &out);
        }
        for (size_t cut = 1; cut < n - 1; ++cut) {
            proto_uart_parser_t p;
            proto_packet_t out;
            STATUS(proto_uart_parser_init(&p, vector_ingress(v)), PROTO_OK);
            CHECK(feed(&p, uart, cut, 0, &out) == 0);
            CHECK(feed(&p, uart, n, 1, &out) == 1);
            CHECK(p.stats.rejected == (cut > 1 ? 1u : 0u));
            same_packet(&expected, &out);
        }
    }
}

static void parser_sync_and_delimiters(void)
{
    uint8_t uart[PROTO_UART_MAX];
    size_t n = unhex(reference_vectors[2].uart, uart, sizeof uart);
    proto_uart_parser_t p;
    proto_packet_t out;
    const uint8_t noise[] = {0x22, 0xff, 0x99};
    STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
    CHECK(feed(&p, noise, sizeof noise, 0, &out) == 0);
    CHECK(feed(&p, uart + 1, n - 2, 0, &out) == 0); /* No initial boundary. */
    CHECK(feed(&p, uart, n, 1, &out) == 1);
    CHECK(p.stats.rejected == 0);
    /* Either of two consecutive boundaries may be lost without frame loss. */
    for (unsigned missing = 0; missing < 2; ++missing) {
        unsigned count;
        STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
        count = feed(&p, uart, n - (missing != 0 ? 1u : 0u), 0, &out);
        count += feed(&p, uart + 1, n - 1, 1, &out);
        count += feed(&p, uart, n, 2, &out);
        CHECK(count == (missing == 0 ? 3u : 1u));
        if (missing != 0) CHECK(p.stats.rejected == 1);
    }
    /* Loss of suffix only, prefix of next frame still closes prior frame. */
    STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
    CHECK(feed(&p, uart, n - 1, 0, &out) == 0);
    CHECK(feed(&p, uart, n, 1, &out) == 2);
    CHECK(p.stats.rejected == 0);
    /* Repeated empty boundaries are ignored. */
    STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
    for (unsigned i = 0; i < 100; ++i)
        CHECK(proto_uart_parser_feed(&p, 0, 0, &out) == PROTO_UART_NONE);
    CHECK(p.stats.empty_delimiters == 99 && p.stats.rejected == 0);
}

static void parser_gap_and_wrap(void)
{
    uint8_t uart[PROTO_UART_MAX];
    size_t n = unhex(reference_vectors[2].uart, uart, sizeof uart);
    const uint32_t starts[] = {100, UINT32_MAX - 5u};
    for (size_t s = 0; s < COUNT(starts); ++s) {
        for (uint32_t gap = 9; gap <= 10; ++gap) {
            proto_uart_parser_t p;
            proto_packet_t out;
            STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
            CHECK(feed(&p, uart, 5, starts[s], &out) == 0);
            CHECK(feed(&p, uart + 5, n - 5, starts[s] + gap, &out) == (gap == 9 ? 1u : 0u));
            CHECK(p.stats.gap_errors == (gap == 10 ? 1u : 0u));
            CHECK(feed(&p, uart, n, starts[s] + gap + 1, &out) == 1);
        }
        {
            proto_uart_parser_t p;
            proto_packet_t out;
            STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
            CHECK(feed(&p, uart, 5, starts[s], &out) == 0);
            CHECK(proto_uart_parser_expire(&p, starts[s] + 9) == PROTO_UART_NONE);
            CHECK(proto_uart_parser_expire(&p, starts[s] + 10) == PROTO_UART_REJECTED);
            STATUS(p.last_error, PROTO_ERR_GAP);
            CHECK(proto_uart_parser_expire(&p, starts[s] + 11) == PROTO_UART_NONE);
            CHECK(p.stats.gap_errors == 1 && p.stats.rejected == 1);
            /* Timeout's next byte is a delimiter, reopening a clean boundary. */
            CHECK(feed(&p, uart, n, starts[s] + 12, &out) == 1);
        }
        {
            proto_uart_parser_t p;
            proto_packet_t out;
            STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
            CHECK(feed(&p, uart, n - 1, starts[s], &out) == 0);
            CHECK(proto_uart_parser_feed(&p, 0, starts[s] + 10, &out) == PROTO_UART_REJECTED);
            CHECK(p.state == PROTO_UART_COLLECT && p.used == 0);
            CHECK(feed(&p, uart + 1, n - 1, starts[s] + 11, &out) == 1);
        }
    }
}

static void parser_overflow_and_stream_fault(void)
{
    uint8_t uart[PROTO_UART_MAX];
    size_t n = unhex(reference_vectors[3].uart, uart, sizeof uart);
    proto_uart_parser_t p;
    proto_packet_t out;
    STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
    CHECK(proto_uart_parser_feed(&p, 0, 0, &out) == PROTO_UART_NONE);
    /* Max encoded length is accepted as a candidate, not overflowed early. */
    for (unsigned i = 0; i < PROTO_ENCODED_MAX; ++i)
        CHECK(proto_uart_parser_feed(&p, 1, 0, &out) == PROTO_UART_NONE);
    CHECK(p.used == PROTO_ENCODED_MAX);
    CHECK(proto_uart_parser_feed(&p, 1, 0, &out) == PROTO_UART_REJECTED);
    STATUS(p.last_error, PROTO_ERR_OVERSIZE);
    CHECK(p.stats.oversize_errors == 1 && p.state == PROTO_UART_DISCARD_UNTIL_ZERO);
    for (unsigned i = 0; i < 100; ++i)
        CHECK(proto_uart_parser_feed(&p, 1, 0, &out) == PROTO_UART_NONE);
    CHECK(feed(&p, uart, n, 1, &out) == 1);
    proto_uart_parser_stream_error(&p);
    STATUS(p.last_error, PROTO_ERR_STREAM);
    CHECK(p.stats.stream_errors == 1 && p.stream_fault == 1);
    CHECK(feed(&p, uart, n, 2, &out) == 0);
    CHECK(proto_uart_parser_expire(&p, 100) == PROTO_UART_NONE);
    proto_uart_parser_restart(&p);
    CHECK(feed(&p, uart + 1, n - 2, 101, &out) == 0);
    CHECK(feed(&p, uart, n, 102, &out) == 1);
    CHECK(p.stats.packets == 2 && p.stats.rejected == 2 && p.stats.stream_errors == 1);
    /* 35 encoded bytes decoding to exactly 34: framing succeeds, raw rejects. */
    CHECK(proto_uart_parser_feed(&p, 0, 103, &out) == PROTO_UART_NONE);
    for (unsigned i = 0; i < 35; ++i)
        CHECK(proto_uart_parser_feed(&p, 1, 103, &out) == PROTO_UART_NONE);
    CHECK(proto_uart_parser_feed(&p, 0, 103, &out) == PROTO_UART_REJECTED);
    STATUS(p.last_error, PROTO_ERR_LENGTH);
    CHECK(p.stats.oversize_errors == 1);
    CHECK(feed(&p, uart, n, 104, &out) == 1);
}

static void parser_malformed_and_recovery(void)
{
    uint8_t good[PROTO_UART_MAX], raw[PROTO_RAW_MAX];
    size_t good_n = unhex(reference_vectors[2].uart, good, sizeof good);
    size_t raw_n = unhex(reference_vectors[2].raw, raw, sizeof raw);
    for (unsigned mode = 0; mode < 5; ++mode) {
        proto_uart_parser_t p;
        proto_packet_t out;
        uint8_t bad[PROTO_UART_MAX + 1];
        size_t bad_n = good_n;
        STATUS(proto_uart_parser_init(&p, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
        memcpy(bad, good, good_n);
        proto_status_t expected = PROTO_ERR_COBS;
        if (mode == 0) { bad[1] = 0xff; }
        if (mode == 1) { /* Delete byte from inside a COBS run. */
            memmove(bad + 5, bad + 6, good_n - 6);
            --bad_n;
        }
        if (mode == 2) { /* Insert byte inside the run. */
            memmove(bad + 6, bad + 5, good_n - 5);
            bad[5] = 0xaa;
            ++bad_n;
        }
        if (mode >= 3) {
            size_t encoded;
            raw[raw_n - 1] ^= 0x01;
            if (mode == 4) {
                raw[2] = PROTO_BRIDGE;
                fix_crc(raw, raw_n);
            }
            STATUS(proto_cobs_encode(raw, raw_n, bad + 1, sizeof bad - 2, &encoded), PROTO_OK);
            bad_n = encoded + 2;
            bad[0] = bad[bad_n - 1] = 0;
            expected = mode == 3 ? PROTO_ERR_CRC : PROTO_ERR_SOURCE;
        }
        CHECK(feed(&p, bad, bad_n, 0, &out) == 0);
        STATUS(p.last_error, expected);
        CHECK(p.stats.rejected == 1);
        CHECK(feed(&p, good, good_n, 1, &out) == 1);
        CHECK(p.stats.packets == 1 && p.stats.rejected == 1);
        printf("  Recovery mode=%u reject=%s packets=%u rejected=%u\n", mode,
               proto_status_name(expected), (unsigned)p.stats.packets, (unsigned)p.stats.rejected);
    }
}

static uint32_t next_random(uint32_t *state)
{
    *state ^= *state << 13;
    *state ^= *state >> 17;
    *state ^= *state << 5;
    return *state;
}

static void deterministic_stress(void)
{
    uint32_t seed = UINT32_C(0x4d315232);
    uint8_t good[PROTO_UART_MAX];
    size_t good_n = unhex(reference_vectors[3].uart, good, sizeof good);
    for (unsigned iteration = 0; iteration < 10000; ++iteration) {
        uint8_t input[80], encoded[96], decoded[80], raw[80];
        size_t n = (size_t)(next_random(&seed) % 81u), enc_n, dec_n;
        proto_packet_t packet;
        proto_uart_parser_t parser;
        for (size_t i = 0; i < n; ++i) input[i] = (uint8_t)next_random(&seed);
        STATUS(proto_cobs_encode(input, n, encoded, sizeof encoded, &enc_n), PROTO_OK);
        STATUS(proto_cobs_decode(encoded, enc_n, decoded, sizeof decoded, &dec_n), PROTO_OK);
        CHECK(dec_n == n);
        equal_bytes(decoded, input, n);
        /* Arbitrary raw/COBS bytes: sanitizer checks reads, canaries check caps. */
        (void)proto_raw_decode(input, n, &packet);
        (void)proto_cobs_decode(input, n, raw, (size_t)(next_random(&seed) % 81u), &dec_n);
        STATUS(proto_uart_parser_init(&parser, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
        (void)feed(&parser, input, n, 0, &packet);
        { const uint8_t delimiter = 0; (void)feed(&parser, &delimiter, 1, 1, &packet); }
        CHECK(feed(&parser, good, good_n, 2, &packet) == 1);
    }
    printf("  Deterministic stress: seed=4D315232 iterations=10000\n");
}

static void invalid_arguments(void)
{
    proto_packet_t p = fixture_packet(1), out;
    proto_uart_parser_t parser;
    uint8_t buffer[PROTO_UART_MAX] = {0};
    size_t n = 10;
    STATUS(proto_packet_validate(NULL), PROTO_ERR_ARGUMENT);
    STATUS(proto_validate_ingress(NULL, PROTO_HAND_FROM_BRIDGE_RF), PROTO_ERR_ARGUMENT);
    STATUS(proto_validate_ingress(&p, (proto_ingress_t)99), PROTO_ERR_ARGUMENT);
    STATUS(proto_raw_encode(NULL, buffer, sizeof buffer, &n), PROTO_ERR_ARGUMENT);
    CHECK(n == 0);
    STATUS(proto_raw_encode(&p, NULL, 0, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_raw_encode(&p, buffer, sizeof buffer, NULL), PROTO_ERR_ARGUMENT);
    STATUS(proto_raw_decode(NULL, 0, &out), PROTO_ERR_ARGUMENT);
    STATUS(proto_raw_decode(buffer, sizeof buffer, NULL), PROTO_ERR_ARGUMENT);
    STATUS(proto_uart_encode(NULL, buffer, sizeof buffer, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_uart_encode(&p, NULL, 0, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_uart_encode(&p, buffer, sizeof buffer, NULL), PROTO_ERR_ARGUMENT);
    STATUS(proto_cobs_encode(NULL, 1, buffer, sizeof buffer, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_cobs_encode(buffer, 1, NULL, 0, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_cobs_encode(buffer, 1, buffer, sizeof buffer, NULL), PROTO_ERR_ARGUMENT);
    STATUS(proto_cobs_decode(NULL, 1, buffer, sizeof buffer, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_cobs_decode(buffer, 1, NULL, 0, &n), PROTO_ERR_ARGUMENT);
    STATUS(proto_cobs_decode(buffer, 1, buffer, sizeof buffer, NULL), PROTO_ERR_ARGUMENT);
    STATUS(proto_uart_parser_init(NULL, PROTO_STM32_FROM_BRIDGE_UART), PROTO_ERR_ARGUMENT);
    STATUS(proto_uart_parser_init(&parser, (proto_ingress_t)99), PROTO_ERR_ARGUMENT);
    STATUS(proto_uart_parser_init(&parser, PROTO_STM32_FROM_BRIDGE_UART), PROTO_OK);
    CHECK(proto_uart_parser_feed(NULL, 0, 0, &out) == PROTO_UART_REJECTED);
    CHECK(proto_uart_parser_expire(NULL, 0) == PROTO_UART_REJECTED);
    CHECK(proto_uart_parser_feed(&parser, 0, 0, NULL) == PROTO_UART_REJECTED);
    STATUS(parser.last_error, PROTO_ERR_ARGUMENT);
    proto_uart_parser_stream_error(NULL);
    proto_uart_parser_restart(NULL);
    CHECK(strcmp(proto_status_name((proto_status_t)99), "UNKNOWN") == 0);
}

static void run(const char *name, void (*test)(void))
{
    test();
    ++tests;
    printf("PASS %s\n", name);
}

int main(void)
{
    puts("Protocol Core M1 / Revision 2 / deterministic host tests");
    run("CRC-16/IBM-3740", crc_check);
    run("Revision 2 raw/UART vectors (6)", revision2_vectors);
    run("codec capacity sweep and canaries", codec_capacity);
    run("packet truncation/oversize/single-bit corruption", packet_lengths_and_corruption);
    run("version/type/source/length/epoch/boot ID/phase schema", schema_fields);
    run("REPORT command/flags exhaustive", report_command_flags_exhaustive);
    run("little-endian uint64/uint32 boundaries", endian_boundaries);
    run("COBS reference vectors and capacity/canary boundaries", cobs_reference_and_boundaries);
    run("COBS malformed input", cobs_malformed);
    run("ingress matrix and no wrong-ingress publication", ingress_matrix);
    run("parser every split/truncation", parser_chunks_and_truncation);
    run("parser noise/delimiter loss/empty candidates", parser_sync_and_delimiters);
    run("parser gap 9/10 ms, idle expiry, tick wrap", parser_gap_and_wrap);
    run("parser bounded overflow and latched stream fault", parser_overflow_and_stream_fault);
    run("parser malformed frames and recovery", parser_malformed_and_recovery);
    run("deterministic codec/parser stress", deterministic_stress);
    run("invalid arguments", invalid_arguments);
    printf("RESULT: %u tests passed, 0 failed, %lu checks\n", tests, checks);
    return EXIT_SUCCESS;
}

#ifndef WHEELCHAIR_UART_PARSER_H
#define WHEELCHAIR_UART_PARSER_H

#include "protocol.h"

#define PROTO_UART_GAP_MS UINT32_C(10)

typedef enum { PROTO_UART_DISCARD_UNTIL_ZERO, PROTO_UART_COLLECT } proto_uart_state_t;
typedef enum { PROTO_UART_NONE, PROTO_UART_PACKET, PROTO_UART_REJECTED } proto_uart_event_t;

typedef struct {
    uint32_t packets;
    uint32_t rejected;
    uint32_t empty_delimiters;
    uint32_t gap_errors;
    uint32_t oversize_errors;
    uint32_t stream_errors;
} proto_uart_stats_t;

/* Caller-owned, single execution context; no ISR/task synchronization provided. */
typedef struct {
    uint8_t encoded[PROTO_ENCODED_MAX];
    size_t used;
    uint32_t last_byte_ms;
    proto_uart_state_t state;
    proto_ingress_t ingress;
    proto_status_t last_error;
    uint8_t stream_fault;
    proto_uart_stats_t stats;
    /* Borrowed exact validated raw bytes, valid only on PACKET until the next
     * feed/restart. No re-encoding; ingress remains the parser's configured one. */
    uint8_t decoded_raw[PROTO_RAW_MAX];
    size_t decoded_length;
} proto_uart_parser_t;

proto_status_t proto_uart_parser_init(proto_uart_parser_t *parser, proto_ingress_t ingress);
/* Feed RX byte timestamps in order, uint32 milliseconds from one local clock.
 * Call expire even when no bytes arrive. Unsigned subtraction handles tick wrap;
 * service intervals must be less than a full uint32 clock period.
 * Only PACKET publishes *packet. REJECTED exposes last_error; NONE does not
 * change last_error. No callback, queue, STOP action or motion permission. */
proto_uart_event_t proto_uart_parser_feed(proto_uart_parser_t *parser, uint8_t byte,
                                         uint32_t rx_ms, proto_packet_t *packet);
proto_uart_event_t proto_uart_parser_expire(proto_uart_parser_t *parser, uint32_t now_ms);
/* Driver overrun/lost bytes: latch fault and ignore ALL bytes until restart.
 * Adapter must actually repair/reset/restart RX before calling restart. These
 * functions only change library state, never touch hardware. Stats retained. */
void proto_uart_parser_stream_error(proto_uart_parser_t *parser);
void proto_uart_parser_restart(proto_uart_parser_t *parser);

#endif

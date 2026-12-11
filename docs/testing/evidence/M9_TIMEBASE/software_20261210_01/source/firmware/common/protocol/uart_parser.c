#include "uart_parser.h"
#include "cobs.h"

static proto_uart_event_t reject(proto_uart_parser_t *p, proto_status_t error)
{
    p->last_error = error;
    ++p->stats.rejected;
    return PROTO_UART_REJECTED;
}

proto_status_t proto_uart_parser_init(proto_uart_parser_t *p, proto_ingress_t ingress)
{
    if (p == NULL) return PROTO_ERR_ARGUMENT;
    switch (ingress) {
    case PROTO_HAND_FROM_BRIDGE_RF:
    case PROTO_BRIDGE_FROM_STM32_UART:
    case PROTO_BRIDGE_FROM_HAND_RF:
    case PROTO_STM32_FROM_BRIDGE_UART: break;
    default: return PROTO_ERR_ARGUMENT;
    }
    *p = (proto_uart_parser_t){0};
    p->ingress = ingress;
    p->state = PROTO_UART_DISCARD_UNTIL_ZERO;
    return PROTO_OK;
}

proto_uart_event_t proto_uart_parser_expire(proto_uart_parser_t *p, uint32_t now_ms)
{
    if (p == NULL) return PROTO_UART_REJECTED;
    if (!p->stream_fault && p->state == PROTO_UART_COLLECT && p->used != 0 &&
        (uint32_t)(now_ms - p->last_byte_ms) >= PROTO_UART_GAP_MS) {
        p->used = 0;
        p->decoded_length = 0;
        p->state = PROTO_UART_DISCARD_UNTIL_ZERO;
        ++p->stats.gap_errors;
        return reject(p, PROTO_ERR_GAP);
    }
    return PROTO_UART_NONE;
}

proto_uart_event_t proto_uart_parser_feed(proto_uart_parser_t *p, uint8_t byte,
                                         uint32_t rx_ms, proto_packet_t *packet)
{
    proto_uart_event_t gap;
    if (p == NULL) return PROTO_UART_REJECTED;
    if (packet == NULL) return reject(p, PROTO_ERR_ARGUMENT);
    p->decoded_length = 0;
    if (p->stream_fault) return PROTO_UART_NONE;
    gap = proto_uart_parser_expire(p, rx_ms);
    if (p->state == PROTO_UART_DISCARD_UNTIL_ZERO) {
        if (byte == 0) p->state = PROTO_UART_COLLECT;
        return gap;
    }
    if (byte == 0) {
        size_t length;
        proto_packet_t decoded;
        proto_status_t status;
        if (p->used == 0) {
            ++p->stats.empty_delimiters;
            return PROTO_UART_NONE;
        }
        status = proto_cobs_decode(p->encoded, p->used, p->decoded_raw, sizeof p->decoded_raw, &length);
        p->used = 0; /* Closing delimiter is also the next opening boundary. */
        if (status == PROTO_OK) status = proto_raw_decode(p->decoded_raw, length, &decoded);
        if (status == PROTO_OK) status = proto_validate_ingress(&decoded, p->ingress);
        if (status != PROTO_OK) return reject(p, status);
        *packet = decoded;
        p->decoded_length = length;
        p->last_error = PROTO_OK;
        ++p->stats.packets;
        return PROTO_UART_PACKET;
    }
    if (p->used == sizeof p->encoded) {
        p->used = 0;
        p->state = PROTO_UART_DISCARD_UNTIL_ZERO;
        ++p->stats.oversize_errors;
        return reject(p, PROTO_ERR_OVERSIZE);
    }
    p->encoded[p->used++] = byte;
    p->last_byte_ms = rx_ms;
    return PROTO_UART_NONE;
}

void proto_uart_parser_stream_error(proto_uart_parser_t *p)
{
    if (p == NULL) return;
    p->used = 0;
    p->decoded_length = 0;
    p->state = PROTO_UART_DISCARD_UNTIL_ZERO;
    p->stream_fault = 1;
    ++p->stats.stream_errors;
    (void)reject(p, PROTO_ERR_STREAM);
}

void proto_uart_parser_restart(proto_uart_parser_t *p)
{
    if (p == NULL) return;
    p->used = 0;
    p->last_byte_ms = 0;
    p->decoded_length = 0;
    p->stream_fault = 0;
    p->state = PROTO_UART_DISCARD_UNTIL_ZERO;
    p->last_error = PROTO_OK;
}

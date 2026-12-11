#ifndef WHEELCHAIR_USART2_LOOPBACK_H
#define WHEELCHAIR_USART2_LOOPBACK_H
#include "uart_transport.h"

#define LB_FRAME_COUNT 6u
#define LB_START_KEY UINT32_C(0x4c423232)
#define LB_CANCEL_KEY UINT32_C(0x53544f50)
#define LB_FRAME_TIMEOUT_MS UINT32_C(100)
typedef enum { LB_IDLE, LB_RUNNING, LB_PASS, LB_FAIL } lb_state_t;
typedef enum { LB_ERROR_NONE, LB_ERROR_NOT_READY, LB_ERROR_CODEC, LB_ERROR_TX,
               LB_ERROR_FRAME, LB_ERROR_TIMEOUT, LB_ERROR_STREAM, LB_ERROR_CANCEL } lb_error_t;
typedef struct {
    lb_state_t state;
    lb_error_t error;
    uint32_t frame_index, verified, verified_mask, tx_starts, tx_completes;
    uint32_t started_at_ms, frame_at_ms;
    bool waiting, rx_match, tc_match;
    ut_ticket_t ticket;
    ut_stats_t baseline;
} usart2_loopback_t;
void lb_init(usart2_loopback_t *l);
ut_result_t lb_start(usart2_loopback_t *l, uart_transport_t *u, uint32_t now);
void lb_cancel(usart2_loopback_t *l, uart_transport_t *u);
void lb_packet(void *context, const proto_packet_t *packet);
void lb_tx_event(usart2_loopback_t *l, const ut_tx_event_t *event);
void lb_step(usart2_loopback_t *l, uart_transport_t *u, uint32_t now);
/* Literal Revision 2 fixtures, usable by independent host assertions. */
const uint8_t *lb_reference_raw(size_t index, size_t *length);

#endif

#ifndef WHEELCHAIR_BRIDGE_CORE_H
#define WHEELCHAIR_BRIDGE_CORE_H

#include <stdbool.h>
#include "uart_parser.h"

#define BR_RX_CAPACITY 256u
#define BR_RX_BUDGET 128u
#define BR_HELLO_MS UINT32_C(100)
#define BR_TX_TIMEOUT_MS UINT32_C(10)
#define BR_QUEUE_MS UINT32_C(20)
/* Diagnostics only, never a permission or STM32 Safety timeout. */
#define BR_SILENCE_MS UINT32_C(300)

typedef enum { BR_TX_WAIT, BR_TX_DONE, BR_TX_ERROR } br_tx_result_t;
typedef enum {
    BR_FAULT_NONE, BR_FAULT_RX_OVERFLOW, BR_FAULT_UART_OVERFLOW,
    BR_FAULT_UART_ERROR, BR_FAULT_TX_ERROR, BR_FAULT_TX_TIMEOUT,
    BR_FAULT_EVENT_OVERFLOW, BR_FAULT_CLOCK, BR_FAULT_RF
} br_fault_t;
typedef struct {
    void *context;
    /* Synchronous bounded copy to driver/FIFO: -1 error, 0 busy, n accepted.
     * No async callback; only this single owner may write the UART. */
    int (*tx_push)(void *context, const uint8_t *data, size_t length);
    /* DONE means local transmitter idle after all submitted bytes, NOT peer ACK. */
    br_tx_result_t (*tx_done)(void *context);
} br_port_t;
typedef struct {
    uint64_t boot_id, grant_epoch;
    uint32_t grant_seq, grant_phase;
    uint32_t hello_attempted, hello_accepted, hello_completed, hello_coalesced;
    uint32_t tx_bytes_accepted, tx_busy, tx_errors, tx_timeouts;
    uint32_t rx_bytes, rx_frames, rx_rejected, grants, probes, wrong_boot_id;
    uint32_t crc_errors, cobs_errors, length_errors, schema_errors, ingress_errors;
    uint32_t gap_errors, oversize_errors, rx_overflows, stream_faults;
    uint32_t uart_overflows, uart_errors, event_backlogs, timestamp_ambiguities;
    uint32_t rx_service_max_ms, recovery_requested;
    uint32_t epoch_changes, duplicates, reordered, unexpected_phase;
    uint32_t no_peer_events, silence_events, peer_resumes;
    uint32_t online, peer_seen, peer_silent;
    uint32_t rf_grants, rf_reports, rf_stops, rf_rejected, rf_duplicates, rf_stale;
    uint32_t report_completed, stop_completed, queue_expired;
    br_fault_t fault;
    proto_status_t last_reject;
} br_status_t;
typedef struct {
    br_port_t port;
    proto_uart_parser_t parser;
    br_status_t status;
    uint8_t rx[BR_RX_CAPACITY];
    uint32_t rx_ms[BR_RX_CAPACITY], head, tail;
    uint8_t active[PROTO_UART_MAX], pending[PROTO_UART_MAX];
    size_t active_len, active_sent, pending_len;
    uint32_t last_poll_ms, last_hello_ms, tx_started_ms, last_grant_ms, boot_ms;
    bool initialized, have_hello, tx_active, tx_accepted, no_peer_reported;
    /* Forwarding is opt-in. No independent grant authority/table: only a
     * transport epoch/sequence filter; STM32 remains the final validator. */
    bool forwarding, rf_grant_pending, report_watermark, forward_blocked;
    uint8_t peer[6], report_wire[PROTO_UART_MAX], stop_wire[PROTO_UART_MAX];
    size_t report_len, stop_len;
    proto_packet_t rf_grant;
    uint32_t rf_grant_ms, report_ms, last_report_seq, stop_grant_seq, report_floor_seq;
    uint8_t active_type;
} bridge_core_t;

/* Zero-initialized, single-task storage. No in-place restart of a live core.
 * A real adapter reset must quiesce UART and generate a new boot ID. */
bool br_init(bridge_core_t *b, uint64_t boot_id, const br_port_t *port, uint32_t now_ms);
bool br_request_hello(bridge_core_t *b);
bool br_rx(bridge_core_t *b, const uint8_t *bytes, size_t length, uint32_t rx_ms);
void br_fault(bridge_core_t *b, br_fault_t reason);
void br_poll(bridge_core_t *b, uint32_t now_ms);
bool br_forward_enable(bridge_core_t *b, const uint8_t peer[6]);
bool br_rf_receive(bridge_core_t *b, const uint8_t peer[6], const uint8_t *raw,
                   size_t length, uint32_t ingress_ms, uint32_t now_ms);
/* Take only with an available RF TX slot. Output copied by caller/adapter. */
bool br_take_grant(bridge_core_t *b, uint32_t now_ms, proto_packet_t *packet);

#endif

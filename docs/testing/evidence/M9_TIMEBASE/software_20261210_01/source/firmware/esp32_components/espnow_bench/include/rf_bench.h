#ifndef RF_BENCH_H
#define RF_BENCH_H
#include <stdbool.h>
#include "protocol.h"

/* M4.2A isolated neutral REPORT/byte-exact echo experiment, NOT a grant client.
 * No UART output or motion authority. All APIs below have one task owner. */
#define RB_PERIOD_MS 100u
#define RB_TX_TIMEOUT_MS 50u
#define RB_REPLY_TIMEOUT_MS 80u
#define RB_QUEUE_AGE_MS 20u
#define RB_EVENT_CAPACITY 8u
typedef enum { RB_OK, RB_QUEUE_OVERFLOW, RB_TX_TIMEOUT, RB_SEND_ERROR,
               RB_CALLBACK_ERROR, RB_TICKET_EXHAUSTED } rb_fault_t;
typedef struct {
    uint32_t tx_started, tx_mac_ok, tx_mac_fail, send_errors, tx_timeouts;
    uint32_t rx_valid, replies, reply_timeouts, bad_peer, bad_length, bad_packet;
    uint32_t duplicate, reordered, wrong_session, wrong_reply, stale_rx;
    uint32_t overflow, stale_callbacks, last_seq, last_reply_seq;
    rb_fault_t fault;
    uint64_t session_id;
} rb_status_t;
typedef struct {
    bool hand, initialized, active, pending, awaiting, have_seq;
    uint8_t peer[6], pending_raw[PROTO_RAW_MAX], active_raw[PROTO_RAW_MAX];
    size_t pending_len, active_len;
    uint64_t boot_id;
    uint32_t sequence, ticket, started_ms, last_attempt_ms, reply_ms;
    rb_status_t status;
} rb_core_t;
bool rb_mac_parse(const char *text, uint8_t out[6]);
bool rb_init(rb_core_t *b, bool hand, uint64_t boot_id, const uint8_t peer[6], uint32_t now);
void rb_fault(rb_core_t *b, rb_fault_t reason);
void rb_poll(rb_core_t *b, uint32_t now);
void rb_receive(rb_core_t *b, const uint8_t peer[6], const uint8_t *raw,
                size_t len, uint32_t ingress_ms, uint32_t now);
bool rb_take_tx(rb_core_t *b, uint32_t now, const uint8_t **raw, size_t *len, uint32_t *ticket);
void rb_send_result(rb_core_t *b, bool accepted);
void rb_complete(rb_core_t *b, uint32_t ticket, bool success);

/* ESP-IDF wrapper; absent peer => MAC discovery only, no RF send. Never retries
 * initialization or reuses adapter after timeout/overflow; reset is required. */
void rf_bench_start(bool hand, uint64_t boot_id);
extern volatile rb_status_t g_rf_bench_status;
#endif

#ifndef WHEELCHAIR_RX_COMMIT_H
#define WHEELCHAIR_RX_COMMIT_H
#include "safety_fsm.h"
#include "uart_transport.h"

typedef enum {
    RC_IDLE, RC_ACCEPTED, RC_NOT_CLOSED, RC_STREAM, RC_GENERATION, RC_RX_CHANGED,
    RC_TX_EVENTS, RC_CLOCK_RETRY, RC_TIMEBASE, RC_PREPARED_CHANGED, RC_DEADLINE,
    RC_NOT_CONFIGURED, RC_CONTEXT, RC_MODE
} rc_reason_t;
typedef struct {
    uint32_t attempts, accepted, rejected;
    rc_reason_t reason;
    uint32_t cut_generation, decision_ms, stop_events, transport_races, token_or_replay_rejects;
    uint32_t deadline_rejects, last_body_cycles, max_body_cycles;
    uint32_t last_bracket_cycles, max_bracket_cycles, timing_valid;
    uint32_t output_inhibited, state, fault_mask;
} rc_status_t;
/* Main-only, zero-initialized storage. No Safety/Grant state duplication. */
typedef struct {
    safety_fsm_t *safety;
    uart_transport_t *uart;
    rc_status_t *status;
    ut_rx_cut_t prepared_cut;
    sf_commit_check_t check;
    bool initialized, pending;
} rx_commit_t;

bool rc_init(rx_commit_t *r, safety_fsm_t *f, uart_transport_t *u, rc_status_t *status);
sf_result_t rc_receive(rx_commit_t *r, const uint8_t *raw, size_t length,
                        proto_ingress_t ingress, uint32_t at_ms, uint32_t now);
/* Split for deterministic event ordering tests; normal main calls each once
 * consecutively, after bounded RX and TX-event drain. No retry loops. */
sf_result_t rc_prepare(rx_commit_t *r);
sf_result_t rc_commit(rx_commit_t *r);
#endif

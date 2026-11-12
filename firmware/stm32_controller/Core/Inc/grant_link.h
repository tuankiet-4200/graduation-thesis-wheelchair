#ifndef WHEELCHAIR_GRANT_LINK_H
#define WHEELCHAIR_GRANT_LINK_H
#include "safety_fsm.h"
#include "uart_transport.h"
#include "rx_commit.h"

/* M3.3B observation only. No ACK/ARM/debugger command inputs. */
typedef struct {
    uint32_t polls, safety_ticks, offers, queued, starts, completions, failures;
    uint32_t busy, stale_events, dispatch_errors, cancelled, recovery_sessions;
    uint32_t rx_hello, rx_stop, reports_staged, reports_rejected, rx_dropped;
    uint32_t rx_at_ms, decision_at_ms, max_rx_age_ms, batches_discarded, backlog_events;
    uint32_t no_motion_guard, guard_violations, hello_seen, physical_ready;
    uint32_t rx_generation, ticket_pending, last_event_at_ms;
    ge_result_t last_offer, last_tx;
    sf_result_t last_rx;
    ge_token_t last_token;
    uint64_t last_transfer_id, epoch, bridge_id;
    rc_status_t commit;
} gl_status_t;

/* Zero-initialized caller storage, main-only binding, not a second Grant FSM.
 * M2 owns all token state. One
 * mapping exists solely until the accepted UT ticket's terminal event. */
typedef struct {
    safety_fsm_t *safety;
    uart_transport_t *uart;
    ut_ticket_t ticket;
    gl_status_t status;
    uint32_t generation, recoveries;
    uint64_t observed_epoch;
    bool initialized, mapped, started, have_hello, cancellation_requested;
    rx_commit_t commit;
} grant_link_t;

bool gl_init(grant_link_t *g, safety_fsm_t *safety, uart_transport_t *uart);
/* Called ONLY by runtime_foundation's Safety update (including forced faults).
 * Drains queued TX history before evaluating current-time M2 deadlines. */
void gl_safety_tick(grant_link_t *g, uint32_t additional_faults);
/* One bounded UART service, called from the existing UART main-loop entry.
 * Atomic prepare/commit gate; no ACK input or peer-readiness override. */
void gl_poll(grant_link_t *g);
#endif

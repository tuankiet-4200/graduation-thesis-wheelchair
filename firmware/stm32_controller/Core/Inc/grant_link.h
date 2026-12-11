#ifndef WHEELCHAIR_GRANT_LINK_H
#define WHEELCHAIR_GRANT_LINK_H
#include "safety_fsm.h"
#include "runtime_profile.h"
#include "uart_transport.h"
#include "rx_commit.h"

/* Request callsites, NOT bit-indexed UT recovery episode causes. */
typedef enum {
    GL_CANCEL_START_REJECTED=0, GL_CANCEL_GENERATION_MISMATCH,
    GL_CANCEL_TICKET_NOT_LIVE, GL_CANCEL_RX_BACKLOG, GL_CANCEL_ORIGINS
} gl_cancel_origin_t;
typedef struct {
    /* Bookkeeping registration time, not an atomic permission timestamp.
     * Identity/cursor may describe UT's earlier certified final cut. */
    uint32_t valid, at_ms, generation, cursor, recoveries;
} gl_clean_observation_t;
typedef struct {
    uint32_t valid, at_ms, origin, timebase_latched, fault_mask;
    uint32_t mapped, started, cancellation_requested;
    uint32_t link_generation, link_recoveries, backlog_since_ms;
    uint32_t event_at_ms; /* START event time; zero for other origins. */
    ge_result_t start_result; /* Meaningful only for START_REJECTED. */
    uint64_t safety_epoch;
    ut_ticket_t ticket;
    ut_rx_cut_t cut; /* Observed cut before request, not an atomic commit cut. */
    gl_clean_observation_t last_clean; /* Last pre-POST physical episode boundary. */
} gl_cancel_snapshot_t;
typedef struct {
    uint32_t version, publish_seq;
    uint32_t count[GL_CANCEL_ORIGINS];
    uint32_t before_timebase[GL_CANCEL_ORIGINS], after_timebase[GL_CANCEL_ORIGINS];
    gl_cancel_snapshot_t first;
    uint32_t clean_before_post, post_defer_after_clean;
    gl_clean_observation_t last_clean;
} gl_cancel_status_t;

#if STM32_M9_LOCAL_ACK
/* M9 VM-OFF observation only: first physical/M2 backlog and bounded worker
 * timing. Native view, never copied by APP_PUBLISH or used for authorization. */
typedef struct {
    uint32_t valid, at_ms, backlog_since_ms, blocked_at_ms, polls;
    uint32_t head, tail, parser_used, state, reason, faults;
    ut_rx_cut_t cut;
} m9_rx_fault_t;
typedef struct {
    uint32_t version, polls, last_ms, last_cycles, max_gap_ms, max_gap_cycles;
    uint32_t max_poll_cycles, max_pending, closure_ok, closure_retry;
    m9_rx_fault_t physical, m2;
#if STM32_M9_RX_CHECKPOINTS
    /* Main-only breadcrumbs; captured at FIRST detector observation, not a
     * claim that this phase caused the preceding gap. No permission inputs. */
    uint32_t timing_phase, rx_checkpoint_bytes, rx_checkpoints;
    uint32_t first_deadline_phase, first_deadline_rx_bytes, first_deadline_rx_checkpoints;
#endif
} m9_rx_diag_t;
extern volatile m9_rx_diag_t g_m9_rx_diag;
#if STM32_M9_RX_CHECKPOINTS
typedef enum { M9_PHASE_NONE, M9_PHASE_MAIN_ENTRY, M9_PHASE_GL_PREFIX,
    M9_PHASE_RX_WORK, M9_PHASE_RX_SERVICE, M9_PHASE_AFTER_RX,
    M9_PHASE_ATOMIC_CLOSE, M9_PHASE_OFFER, M9_PHASE_AFTER_UART,
    M9_PHASE_LOCAL_ACK } m9_timing_phase_t;
#endif
#endif

#if STM32_M9_M2_DIAGNOSTICS
/* Main-only observations AFTER the first committed ACK. No permission inputs,
 * no hooks inside atomic validate/publish, no saved cut usable for commit.
 * Native reads are non-atomic while live; frozen valid is published last. */
typedef enum { M9_M2_PREFIX, M9_M2_RX, M9_M2_POST, M9_M2_CLOSE, M9_M2_FAULT } m9_m2_stage_t;
typedef struct {
    uint32_t at_ms, stage, state, phase, reason, faults;
    uint32_t blocked_at, physical_since, flags, cursor, generation, parser_used;
    uint32_t staged, committed, rollbacks, rc_reason, commit_check, last_ut;
    uint32_t epoch_lo, epoch_hi, candidate_epoch_lo, candidate_epoch_hi, candidate_seq;
    uint32_t candidate_command, candidate_flags;
} m9_m2_snapshot_t;
typedef struct {
    uint32_t valid, blocked_at, clean_observations, last_clean_ms;
    uint32_t rx_yields, post_dirty, close_attempts, close_ok;
    uint32_t rc_reason_counts[14]; /* rc_reason_t RC_IDLE..RC_MODE */
    m9_m2_snapshot_t start, first_retry, last_retry, terminal;
} m9_m2_episode_t;
typedef struct {
    uint32_t version, tracking, frozen, episodes, retired;
    uint32_t last_retired_at, last_retired_stage;
    m9_m2_episode_t episode;
} m9_m2_diag_t;
extern volatile m9_m2_diag_t g_m9_m2_diag;
#endif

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
    uint32_t yields, work_defers, work_faults;
    ut_poll_result_t last_ut;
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
    /* Physical RX obstruction, independent of M2 transaction/clock retries. */
    uint32_t rx_backlog_since;
    uint64_t observed_epoch;
    bool initialized, mapped, started, have_hello, cancellation_requested;
#if STM32_DEMO_RUNTIME
    /* Physical session evidence; normal M2 STOP/ACK epoch rotation must not
     * manufacture a new external fault. Recovery requires a new HELLO. */
    bool demo_session_ready;
#endif
    bool rx_backlog_active;
    /* Scheduling position only, never an RX/permission certificate. Resume
     * only while UT is idle; POST/transaction still take fresh observations. */
    bool post_pending, close_pending;
    rx_commit_t commit;
    /* Separate from gl_status_t: no extra per-poll bulk publication. Main-only
     * writer; debugger reads an equal-even publish_seq or halts the target. */
    volatile gl_cancel_status_t cancel;
} grant_link_t;

bool gl_init(grant_link_t *g, safety_fsm_t *safety, uart_transport_t *uart);
/* Called ONLY by runtime_foundation's Safety update (including forced faults).
 * Drains queued TX history before evaluating current-time M2 deadlines. */
void gl_safety_tick(grant_link_t *g, uint32_t additional_faults);
/* One bounded UART service, called from the existing UART main-loop entry.
 * Atomic prepare/commit gate; no ACK input or peer-readiness override. */
#if STM32_DEMO_RUNTIME
/* Explicit synchronous mock/local input only; caller must own the main loop.
 * true means level delivered, not recovery accepted. No automatic caller. */
bool gl_demo_ack_input(grant_link_t *g, bool held);
/* One bounded UT slice; checkpoint only AFTER callbacks and BEFORE preparing.
 * Fresh health/gate are mandatory. No WB admission or continuation hints. */
void gl_demo_poll(grant_link_t *g, void (*checkpoint)(void));
#else
void gl_poll(grant_link_t *g);
#endif
#endif

#ifndef WHEELCHAIR_SAFETY_FSM_H
#define WHEELCHAIR_SAFETY_FSM_H

#include "command_manager.h"
#include "mock_motor.h"

#define SF_LINK_TIMEOUT_MS UINT32_C(200)
#define SF_BACKLOG_MS UINT32_C(10)

typedef enum { SF_BOOT, SF_WAIT_NEUTRAL, SF_WAIT_ARM, SF_ARMED_IDLE,
               SF_MOVING, SF_FAULT_LATCHED } sf_state_t;
enum {
    SF_FAULT_ESTOP = 1u, SF_FAULT_RX_STREAM = 2u, SF_FAULT_TRANSPORT = 4u,
    SF_FAULT_RNG = 8u, SF_FAULT_TIMEBASE = 16u, SF_FAULT_GUARD = 32u
};
typedef enum {
    SF_OK, SF_STAGED, SF_REJECT_WIRE, SF_REJECT_TOKEN, SF_REJECT_ORDER,
    SF_RESTRICTED, SF_NOT_CLOSED, SF_RETRY, SF_ARGUMENT, SF_NOT_READY
} sf_result_t;

typedef struct {
    uint64_t generation;
    uint32_t cursor;
    bool bytes_pending, parser_partial, discard_partial, error_pending;
} sf_rx_cut_t;

typedef struct {
    grant_engine_t grants;
    command_manager_t commands;
    sf_state_t state;
    safe_reason_t reason;
    uint8_t command;
    bool stop_in_wait;
} sf_core_t;

/* Static storage; caller serializes API calls. No hidden ISR or atomic support.
 * prepare is speculative; commit must run behind the adapter's atomic RX gate.
 * Snapshots model a producer identity (generation,cursor), not a byte count. */
typedef struct {
    sf_core_t live, trial;
    mock_motor_t motor;
    proto_packet_t staged[GE_SLOTS];
    size_t staged_count;
    uint32_t active_faults, observed_faults, blocked_at;
    uint64_t revision, prepared_revision;
    sf_rx_cut_t prepared_cut;
    bool batch_open, batch_restricted, prepared, blocked;
    bool ack_held, ack_pending;
    bool ack_basis_valid;
    uint32_t ack_basis_at;
    uint32_t wire_rejects, token_rejects, order_rejects, policy_rejects;
    uint32_t committed, rollbacks;
    /* Atomic integration uses the SAME two cores as alternating banks. Direct
     * live/trial field inspection is legacy-only; use sf_current[_const]. */
    uint32_t live_bank, prepared_at, commit_budget_ms, prepared_faults;
    uint32_t validated_at;
    bool atomic_commit, commit_validated, finish_pending, output_inhibited;
} safety_fsm_t;

static inline sf_core_t *sf_current(safety_fsm_t *f)
{ return f->live_bank==0 ? &f->live : &f->trial; }
static inline const sf_core_t *sf_current_const(const safety_fsm_t *f)
{ return f->live_bank==0 ? &f->live : &f->trial; }

typedef enum { SF_COMMIT_VALID, SF_COMMIT_CHANGED, SF_COMMIT_CUT,
               SF_COMMIT_DEADLINE, SF_COMMIT_CLOCK, SF_COMMIT_MODE } sf_commit_check_t;
/* Main-only setup. Inhibit is one-way for an initialized context and survives
 * sf_reset; it changes backend output, never the internal FSM decision. */
void sf_inhibit_output(safety_fsm_t *f, uint32_t now);
void sf_enable_atomic_commit(safety_fsm_t *f);
/* prepare does all loops/copies outside IRQ mask. validate and publish are O(1)
 * and called under the adapter gate with the same now. Between them ONLY the
 * adapter's final pending/error check may run; no M2 mutation. publish switches
 * banks, never copies cores or logs/applies output. finish is outside the gate. */
sf_commit_check_t sf_commit_validate(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now);
sf_result_t sf_commit_publish(safety_fsm_t *f, uint32_t now);
void sf_commit_finish(safety_fsm_t *f, uint32_t now);
void sf_commit_cancel(safety_fsm_t *f);
void sf_commit_abort(safety_fsm_t *f, uint32_t now);

sf_result_t sf_init(safety_fsm_t *f, uint64_t epoch_seed, uint32_t now);
sf_result_t sf_boot_complete(safety_fsm_t *f, bool initialized, uint32_t now);
/* reset requires an already initialized instance; preserves mock history and
 * advances TX generations across resets, including injected repeated RNG seeds. */
sf_result_t sf_reset(safety_fsm_t *f, uint64_t epoch_seed, uint32_t now);
void sf_tick(safety_fsm_t *f, uint32_t now);
void sf_set_faults(safety_fsm_t *f, uint32_t active_faults, uint32_t now);
void sf_transport_recovered(safety_fsm_t *f, uint32_t now);
/* Discard ordinary candidates WITHOUT prepare/commit or any new authority.
 * Restrictive actions already applied survive. Only closes a clean RX cut;
 * callers needing motion must use the full atomic prepare/commit contract. */
sf_result_t sf_discard_rx(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now);
/* In FAULT_LATCHED, TRANSPORT alone does not forbid recovery PROBE when the
 * adapter is usable and a real HELLO has bound Bridge. It still forbids motion
 * and ACK recovery. Caller must separately certify physical UART availability. */
ge_result_t sf_offer_grant(safety_fsm_t *f, uint32_t now,
                           ge_token_t *token, proto_packet_t *packet);
ge_result_t sf_tx_start(safety_fsm_t *f, ge_token_t token, uint32_t now, ge_start_t outcome);
ge_result_t sf_tx_tc(safety_fsm_t *f, ge_token_t token, uint32_t now);
ge_result_t sf_tx_fail(safety_fsm_t *f, ge_token_t token, uint32_t now);
sf_result_t sf_receive_raw(safety_fsm_t *f, const uint8_t *raw, size_t length,
                           proto_ingress_t ingress, uint32_t now);
/* Timestamp-preserving adapter API. REPORT must be strictly AFTER true TC in
 * HAL-ms: equal-tick ordering is ambiguous and rejected conservatively. TTL and
 * policy use decision time now; STOP is independent of Grant and age. Legacy
 * receive_raw retains its serialized same-tick event-order contract. */
sf_result_t sf_receive_raw_at(safety_fsm_t *f, const uint8_t *raw, size_t length,
                              proto_ingress_t ingress, uint32_t received_at, uint32_t now);
/* ACK is a local input LEVEL, not a wire command. Every change/held sample can
 * be injected. An early rising edge is discarded, never queued for later. */
void sf_ack_input(safety_fsm_t *f, bool held, uint32_t now);
#ifndef SF_ACK_DIAGNOSTICS
#define SF_ACK_DIAGNOSTICS 0
#endif
#if SF_ACK_DIAGNOSTICS
/* Main-only, observation-only ACK diagnostics. No callbacks in validate/publish,
 * no command interface, no change to freshness or candidate lifetime. First
 * edge/prepare/retry/terminal snapshots freeze; counters remain cumulative. */
enum {
    SFA_NOT_FAULT=1u, SFA_ACTIVE_FAULT=2u, SFA_NO_EPOCH=4u,
    SFA_TRANSPORT=8u, SFA_NO_NEUTRAL=16u, SFA_NEUTRAL_STALE=32u,
    SFA_NO_BASIS=64u, SFA_BASIS_STALE=128u, SFA_RESTRICTED=256u
};
enum {
    SFA_EDGE=1u, SFA_PREPARE, SFA_RETRY, SFA_COMMIT, SFA_CANCEL, SFA_API_REJECT
};
enum {
    SFA_STOP=1u, SFA_FAULT, SFA_SESSION, SFA_RESET, SFA_DISCARD,
    SFA_NO_RECOVERY_PUBLISH, SFA_API_PENDING, SFA_API_PREPARED, SFA_RESTRICTED_TRANSITION
};
typedef struct {
    uint32_t valid, at_ms, event, reason, faults, state, phase, flags;
    uint32_t neutral_at, basis_at, neutral_age_ms, basis_age_ms;
    uint64_t epoch;
    uint32_t watermark, committed, rollbacks, detail0, detail1;
} sf_ack_snapshot_t;
typedef struct {
    uint32_t version, physical_presses, physical_releases, physical_press_ms;
    uint32_t api_rejected, input_levels, rising_edges, eligible_edges, rejected_edges;
    uint32_t candidates, prepare_selected, retries, recoveries_committed, cancelled;
    uint32_t neutral_staged, neutral_committed, staged_at, staged_issued_at;
    uint32_t neutral_commit_ms, neutral_issued_at, neutral_seq;
    uint32_t retry_reason_counts[16];
    sf_ack_snapshot_t edge, prepare, retry, terminal, api_reject;
} sf_ack_diag_t;
extern volatile sf_ack_diag_t g_sf_ack_diag;
void sf_ack_diag_physical(bool pressed, bool released, uint32_t now);
void sf_ack_diag_api_reject(safety_fsm_t *f, uint32_t now, uint32_t reason);
void sf_ack_diag_gate_retry(safety_fsm_t *f, uint32_t now, uint32_t reason,
                            uint32_t gate, uint32_t check);
#define SFA_CALL(call) do { call; } while (0)
#else
#define SFA_CALL(call) do { } while (0)
#endif
sf_result_t sf_prepare(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now);
sf_result_t sf_commit(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now);
const char *sf_state_name(sf_state_t state);

#endif

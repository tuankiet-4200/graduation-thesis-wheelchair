#ifndef WHEELCHAIR_UART_TRANSPORT_H
#define WHEELCHAIR_UART_TRANSPORT_H

#include <stdbool.h>
#include "uart_parser.h"
#include "work_hooks.h"
#include "runtime_profile.h"

#define UT_RX_CAPACITY 256u
#define UT_TX_EVENTS 4u
#define UT_RX_BUDGET 128u
/* Default preserves historical profiles. M9 explicitly selects32 so a31-byte
 * REPORT fits one service; the one-closing-candidate bound still applies. */
#ifndef UT_RX_SLICE_BYTES
#define UT_RX_SLICE_BYTES 8u
#endif
#if UT_RX_SLICE_BYTES < 1 || UT_RX_SLICE_BYTES > UT_RX_BUDGET
#error UART_RX_slice_must_fit_bounded_budget
#endif
#define UT_TX_DEADLINE_MS UINT32_C(10)
#define UT_QUEUE_DEADLINE_MS UINT32_C(20)
#define UT_RECOVERY_DEADLINE_MS UINT32_C(10)

typedef enum { UT_PORT_OK, UT_PORT_BUSY, UT_PORT_ERROR } ut_port_result_t;
typedef enum { UT_OK, UT_BUSY, UT_ARGUMENT, UT_NOT_READY, UT_CODEC_ERROR } ut_result_t;
typedef enum { UT_TX_IDLE, UT_TX_ACTIVE, UT_TX_TERMINAL, UT_TX_QUARANTINED } ut_tx_state_t;
typedef enum { UT_EVENT_START, UT_EVENT_TC, UT_EVENT_FAIL } ut_event_type_t;
enum {
    UT_FAULT_RX_HW = 1u, UT_FAULT_RX_OVERFLOW = 2u, UT_FAULT_RX_ARM = 4u,
    UT_FAULT_TX_START = 8u, UT_FAULT_TX_TIMEOUT = 16u,
    UT_FAULT_EVENTS = 32u, UT_FAULT_GENERATION = 64u, UT_FAULT_CANCEL = 128u,
    UT_FAULT_BUDGET = 256u
};
typedef enum { UT_POLL_DONE, UT_POLL_YIELD, UT_POLL_FAULT } ut_poll_result_t;
/* COMPAT preserves existing callers: hooks imply bounded RX, no hooks retain
 * the legacy batch. BOUNDED selects slices independently of work admission. */
typedef enum { UT_RX_COMPAT, UT_RX_BOUNDED } ut_rx_policy_t;
typedef struct {
    uint32_t slices, yields, defers, faults, bytes, frames;
    uint32_t last_bytes, last_frames, max_bytes;
    uint32_t start_failures, queue_timeouts, active_timeouts, late_tc_timeouts;
    uint32_t recovery_causes[9]; /* bit-indexed NEW recovery episodes */
} ut_slice_status_t;
typedef struct {
    uint64_t transfer_id, application_generation, epoch;
    uint32_t seq;
} ut_ticket_t;
typedef struct {
    ut_event_type_t type;
    ut_ticket_t ticket;
    uint32_t at_ms, started_at_ms, reason;
    bool started;
} ut_tx_event_t;
typedef struct { uint32_t at_ms; uint8_t byte; } ut_rx_byte_t;
typedef struct {
    uint32_t rx_bytes, rx_packets, rx_rejected, rx_overflow, rx_arm_errors;
    uint32_t hal_errors, last_hal_error, tx_queued, tx_start, tx_tc, tx_fail;
    uint32_t tx_busy, stale_callbacks, recoveries, recovery_failures;
    uint32_t tx_event_overflow, faults_latched, rx_high_water;
} ut_stats_t;
typedef struct {
    uint32_t generation, cursor;
    bool bytes_pending, parser_partial, discard_partial, stream_fault;
    /* Current operational state, separate from sticky stream_fault history.
     * recoveries increments ONLY after certified quiescence and RX rearm. */
    bool ready, offline, active_fault;
    uint32_t recoveries;
} ut_rx_cut_t;

/* Port lock/unlock must save/restore interrupt state and provide compiler/CPU
 * memory barriers. Never wait or parse in these hooks. Main calls quiesce
 * OUTSIDE this lock, with ready=false/fault=true and active storage quarantined.
 * Port must exclude its own UART IRQ throughout abort/reset and leave it masked
 * on return; arm_rx may unmask it only after the core has flushed old RX state.
 * quiesce is nonblocking: OK certifies old callbacks/pipeline can no longer act. */
typedef struct {
    void *context;
    uint32_t (*lock)(void *context);
    void (*unlock)(void *context, uint32_t key);
    uint32_t (*now_ms)(void *context);
    ut_port_result_t (*start_tx)(void *context, const uint8_t *data, size_t length, uint64_t id);
    ut_port_result_t (*arm_rx)(void *context);
    ut_port_result_t (*quiesce)(void *context);
    bool (*rx_pending)(void *context);
} ut_port_t;
typedef void (*ut_packet_fn)(void *context, const proto_packet_t *packet);
typedef struct {
    const uint8_t *raw;
    size_t length;
    proto_ingress_t ingress;
    uint32_t at_ms, rx_generation;
} ut_frame_t;
/* Main-only synchronous borrowed frame; never retain its raw pointer. */
typedef void (*ut_frame_fn)(void *context, const ut_frame_t *frame);
typedef enum { UT_CLOCK_VALID, UT_CLOCK_RETRY, UT_CLOCK_FAULT } ut_clock_state_t;
typedef ut_clock_state_t (*ut_commit_clock_fn)(void *context, uint32_t now);
typedef uint32_t (*ut_cycles_fn)(void *context);
typedef enum {
    UT_GATE_OK, UT_GATE_DISABLED, UT_GATE_CONTEXT, UT_GATE_STREAM,
    UT_GATE_GENERATION, UT_GATE_RX_CHANGED, UT_GATE_NOT_CLOSED, UT_GATE_TX_EVENTS,
    UT_GATE_CLOCK_RETRY, UT_GATE_CLOCK_FAULT, UT_GATE_DECISION
} ut_gate_result_t;
typedef struct {
    ut_gate_result_t result;
    uint32_t at_ms, generation, body_cycles, bracket_cycles;
    bool timing_valid;
} ut_gate_observation_t;
/* These callbacks MUST be O(1), no parsing/copying/HAL/logging/waiting. Main
 * validates M2 then activates its prepared bank while producer IRQs are masked. */
typedef bool (*ut_commit_validate_fn)(void *, uint32_t now);
typedef bool (*ut_commit_publish_fn)(void *, uint32_t now);

/* Caller-owned storage. Main owns codec/parser/pending TX; ISR owns RX producer
 * and terminal callback publication. All shared access is behind port lock.
 * volatile cursors/flags aid visibility; they do not replace the lock contract. */
typedef struct {
    ut_port_t port;
    ut_packet_fn on_packet;
    void *packet_context;
    ut_frame_fn on_frame;
    void *frame_context;
    proto_uart_parser_t parser;
    ut_rx_byte_t rx[UT_RX_CAPACITY];
    volatile uint32_t head, tail, rx_generation;
    uint32_t last_rx_ms;
    bool have_rx_time, discard_partial;
    uint8_t tx[PROTO_UART_MAX], pending[PROTO_UART_MAX];
    size_t tx_length, pending_length;
    ut_ticket_t active_ticket, pending_ticket;
    uint64_t next_transfer_id;
    uint32_t started_at_ms, queued_at_ms;
    volatile ut_tx_state_t tx_state;
    bool pending_valid, tx_failure_reported;
    ut_tx_event_t events[UT_TX_EVENTS];
    uint32_t event_head, event_tail;
    volatile bool ready, fault;
    bool recovering, offline;
    uint32_t recovery_at_ms;
    ut_stats_t stats;
    uint32_t active_fault_reasons;
    ut_commit_clock_fn commit_clock;
    ut_cycles_fn commit_cycles;
    work_hooks_t work;
    ut_slice_status_t slice;
    ut_rx_policy_t rx_policy; /* Main-only startup configuration, default COMPAT. */
} uart_transport_t;

ut_result_t ut_init(uart_transport_t *u, const ut_port_t *port,
                    ut_packet_fn on_packet, void *packet_context);
/* Main only; copies/encodes p. application_generation is 0 for loopback, never
 * a grant permission. M3.3 must supply and route the real engine token itself. */
ut_result_t ut_send(uart_transport_t *u, const proto_packet_t *p,
                    uint64_t application_generation, ut_ticket_t *ticket);
ut_poll_result_t ut_poll(uart_transport_t *u, uint32_t now_ms, size_t rx_budget);
/* Main-only variant: copies the ordinary FINAL locked observation to caller
 * storage. Zero (ready=false) on ALL early exits, including recovered DONE.
 * On DONE a clean final_cut certifies a past RX episode boundary ONLY. IRQs
 * may already have produced new data/faults when this returns. Never use it
 * for commit/offer permission; those paths must sample and validate afresh.
 * No certificate for callback clean points followed by TAIL YIELD (D2). */
ut_poll_result_t ut_poll_with_final_cut(uart_transport_t *u, uint32_t now_ms,
                                      size_t rx_budget, ut_rx_cut_t *final_cut);
#if STM32_M9_RX_CHECKPOINTS
/* Synchronous main-only safe points before each8-byte group and before a
 * closing decode/callback. Same total byte/one-candidate bounds and final cut.
 * Callback must not consume/recover UART, borrow a frame or prepare a bank;
 * Runtime/Safety may revoke authority/request cancellation. No lock held. */
ut_poll_result_t ut_poll_with_checkpoints(uart_transport_t *u, uint32_t now_ms,
        size_t rx_budget, ut_rx_cut_t *final_cut,
        void (*checkpoint)(void *context), void *context);
#endif
/* Main-only after ut_init, before polling. BOUNDED caps caller budget at8 and
 * stops after one nonempty closing candidate (valid OR rejected). Parser/callback
 * remain synchronous. This is a count bound, NOT a time/WCET guarantee.
 * Changing work hooks never clears this policy. Invalid arguments change nothing. */
ut_result_t ut_set_rx_policy(uart_transport_t *u, ut_rx_policy_t policy);
/* Startup-only; engine/hook context must outlive this transport. A nonempty
 * pair always enables bounded RX, independently of rx_policy. A NULL pair
 * disables admission only; explicit BOUNDED still slices. */
void ut_set_work_hooks(uart_transport_t *u, work_hooks_t hooks);
bool ut_take_tx_event(uart_transport_t *u, ut_tx_event_t *event);
ut_result_t ut_set_ingress(uart_transport_t *u, proto_ingress_t ingress);
/* Main-only before polling, overrides legacy decoded callback when non-NULL.
 * Does not change ingress or consume any RX bytes. */
void ut_set_frame_handler(uart_transport_t *u, ut_frame_fn handler, void *context);
void ut_request_recovery(uart_transport_t *u, uint32_t reason);
ut_rx_cut_t ut_rx_cut(uart_transport_t *u);
void ut_configure_commit_clock(uart_transport_t *u, ut_commit_clock_fn clock, ut_cycles_fn cycles);
/* Exactly one attempt. IRQs must be enabled at entry (saved key==0). Final
 * clock observation is bracketed by sticky RX/error checks. That observation
 * is the linearization point; arrivals after it belong to the next cut. */
ut_gate_observation_t ut_commit_gate(uart_transport_t *u, ut_rx_cut_t expected,
                                    ut_commit_validate_fn validate,
                                    ut_commit_publish_fn publish, void *context);
void ut_snapshot(uart_transport_t *u, ut_stats_t *stats);
bool ut_idle(uart_transport_t *u);

/* ISR-only entry points. RX callback rearms HAL only when this returns true.
 * TX callback must carry the captured transfer ID, not an untagged late event. */
bool ut_rx_isr(uart_transport_t *u, uint8_t byte, uint32_t at_ms);
void ut_tx_tc_isr(uart_transport_t *u, uint64_t id, uint32_t at_ms);
void ut_error_isr(uart_transport_t *u, uint32_t hal_error);
void ut_rx_arm_failed_isr(uart_transport_t *u);

#endif

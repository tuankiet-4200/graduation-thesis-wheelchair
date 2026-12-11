#ifndef WHEELCHAIR_RX_BACKLOG_TRACE_H
#define WHEELCHAIR_RX_BACKLOG_TRACE_H
#include "uart_transport.h"
#include "uart_profile.h"

/* Diagnostic only, OFF for firmware integration, independently of UART DWT
 * profiling. Explicit uniform -D...=1 is reserved for capture tests/comparison. */
#ifndef STM32_RX_BACKLOG_TRACE
#define STM32_RX_BACKLOG_TRACE 0
#endif
#if STM32_RX_BACKLOG_TRACE != 0 && STM32_RX_BACKLOG_TRACE != 1
#error STM32_RX_BACKLOG_TRACE_must_be_0_or_1
#endif
#define RBT_CAPACITY 24u
typedef enum {
    RBT_ARM=1, RBT_AFTER_UNIT, RBT_UT_FINAL, RBT_UT_EXIT, RBT_GL_DEFER,
    RBT_RECONCILE_ENTER, RBT_RECONCILE_EXIT, RBT_GL_FRESH, RBT_GL_FRESH_RESULT,
    RBT_GL_CLOSED, RBT_CANCEL, RBT_EXIT_SAMPLE
} rbt_event_t;
typedef enum {
    RBT_EXIT_DONE=0, RBT_EXIT_BYTE_CAP, RBT_EXIT_FRAME_LIMIT, RBT_EXIT_RX_FRAME_DEFER,
    RBT_EXIT_RX_BYTE_DEFER, RBT_EXIT_TAIL_DEFER, RBT_EXIT_SERVICE_DEFER,
    RBT_EXIT_RECOVERY_DEFER, RBT_EXIT_CUT_PENDING, RBT_EXIT_FAULT,
    RBT_EXIT_RECOVERED, RBT_EXITS
} rbt_exit_t;
typedef enum { RBT_GL_ENTRY=1, RBT_GL_RECONCILE, RBT_GL_POST, RBT_GL_CLOSE, RBT_GL_TX } rbt_stage_t;
enum {
    RBT_PENDING=1u, RBT_PARTIAL=2u, RBT_DISCARD=4u, RBT_READY=8u,
    RBT_OFFLINE=16u, RBT_FAULT=32u, RBT_STREAM_HISTORY=64u,
    RBT_NEXT_VALID=128u, RBT_CLEAN=256u
};
typedef struct { uint32_t ms, cycles, cycles_valid; } rbt_stamp_t;
typedef struct {
    uint32_t generation, head, tail, used, parser_state, recoveries, flags;
    uint32_t next_byte, next_at_ms, last_rx_ms;
} rbt_rx_t;
typedef struct {
    uint32_t valid, phase, result, at_ms, at_cycles, safety_age_cycles;
    uint32_t required_cycles, remaining_cycles, control_due;
    uint32_t pending_systick_valid, pending_systick;
} rbt_admission_t;
typedef struct {
    uint32_t serial, event, reason, stage, repeats;
    rbt_stamp_t at, last_at, rx_at; /* marks may refer to an earlier RX sample */
    rbt_rx_t rx;
    rbt_admission_t admission;
} rbt_record_t;
typedef struct { uint32_t valid; rbt_stamp_t at; rbt_rx_t rx; } rbt_clean_t;
typedef struct { uint32_t valid, sr, cr1, cr3, brr, nvic_pending; } rbt_hardware_t;
typedef struct {
    uint32_t valid, check_at_ms, backlog_since_ms;
    rbt_record_t record;
    rbt_hardware_t hardware;
} rbt_cancel_t;
typedef struct {
    uint32_t version, enabled, frozen, publish_seq, capacity, window, episode_open;
    uint32_t count, next, serial, dropped, coalesced, clean_observations;
    uint32_t gl_fresh_rejected, exits[RBT_EXITS];
    rbt_clean_t first_clean, last_clean, previous_clean;
    rbt_record_t first_frame_defer;
    uint32_t first_frame_defer_valid;
    rbt_cancel_t cancel;
    /* Inclusive DWT brackets, NOT exclusive instrumentation CPU or WCET.
     * Capture includes the existing cut call and any interrupt interference. */
    uint32_t capture_calls, capture_total_cycles, capture_max_cycles, capture_invalid;
    uint32_t admission_calls, admission_total_cycles, admission_max_cycles, admission_invalid;
    uint32_t mark_calls, mark_total_cycles, mark_max_cycles, mark_invalid;
    rbt_record_t records[RBT_CAPACITY];
} rbt_status_t;
typedef struct {
    void *context;
    rbt_stamp_t (*stamp)(void *); /* O(1), no waits/locks; used under RX cut lock. */
    void (*hardware)(void *, rbt_hardware_t *); /* O(1), registers only, NEVER DR. */
} rbt_port_t;

#if STM32_RX_BACKLOG_TRACE
extern volatile rbt_status_t g_stm32_rx_trace;
/* Startup-only, main-only. Reset BEFORE Runtime/Safety/RNG clock anchors;
 * no UART, work context or clock is accessed. Host fixtures reset per boot. */
void rbt_reset(void);
/* Bind only AFTER UART and work hooks are initialized. Does not clear RAM or
 * sample hardware/time; rbt_reset must already have run for this boot. */
void rbt_init(uart_transport_t *, void *work_context, rbt_port_t);
void rbt_arm(uart_transport_t *, uint32_t since);
void rbt_stage(uart_transport_t *, rbt_stage_t);
void rbt_systick_pending(bool pending);
void rbt_admission(void *work_context, wb_phase_t, wb_result_t,
                   uint32_t ms, uint32_t cycles, uint32_t age,
                   uint32_t required, uint32_t remaining, bool due);
void rbt_expect_cut(uart_transport_t *, rbt_event_t);
void rbt_cut_locked(uart_transport_t *, const ut_rx_cut_t *);
void rbt_cut_finished(uart_transport_t *);
void rbt_sample(uart_transport_t *, rbt_event_t);
void rbt_after_unit(uart_transport_t *);
void rbt_exit(uart_transport_t *, rbt_exit_t, ut_poll_result_t);
void rbt_gl_defer(uart_transport_t *, wb_phase_t, wb_result_t);
void rbt_gl_fresh_result(uart_transport_t *, bool accepted);
void rbt_closed(uart_transport_t *);
void rbt_freeze(uart_transport_t *, uint32_t checked_at, uint32_t since);
#define RBT_CALL(call) do { call; } while (0)
#else
#define RBT_CALL(call) do { } while (0)
#endif
#endif

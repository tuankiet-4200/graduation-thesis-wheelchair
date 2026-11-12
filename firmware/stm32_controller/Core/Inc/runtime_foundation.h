#ifndef WHEELCHAIR_RUNTIME_FOUNDATION_H
#define WHEELCHAIR_RUNTIME_FOUNDATION_H
#include "stm32_app.h"

typedef enum { RT_IO_OK, RT_IO_BUSY, RT_IO_ERROR } rt_io_t;
typedef enum { RT_PENDING, RT_OK, RT_INIT_ERROR, RT_READ_ERROR, RT_RNG_TIMEOUT,
               RT_ZERO_SEED, RT_REPEATED_WORD, RT_CLOCK_ERROR, RT_REINIT_ERROR, RT_DISABLED } rt_result_t;
enum { RT_TIME_INVALID=1u, RT_TIME_REGRESSION=2u, RT_TIME_STALL=4u,
       RT_TIME_DRIFT=8u, RT_TIME_DEADLINE=16u };
typedef struct { uint32_t ms, cycles; bool valid, debug_attached; } rt_clock_t;
typedef struct {
    void *context;
    rt_clock_t (*clock)(void *context);
    rt_io_t (*rng_init)(void *context);
    rt_io_t (*rng_word)(void *context, uint32_t *word);
    void (*rng_stop)(void *context);
} rt_port_t;
typedef struct {
    uint32_t core_hz, period_ms, max_safety_interval_ms;
    uint32_t clock_window_ms, clock_tolerance_ms, rng_timeout_ms;
} rt_config_t;
/* Observation only, written once per zero-initialized boot context. Raw modulo
 * deltas refer to poll-entry samples, not to completion of the Safety call. */
typedef struct {
    uint32_t valid, fault_bits, safety_interval_ms, last_safety_tick_ms, now_ms;
    uint32_t poll_delta_ms, poll_delta_cycles, safety_delta_cycles;
    uint32_t now_cycles, last_safety_cycles, period_ms, deadline_ms;
    uint32_t poll_number, safety_runs_before, words_read, debug_attached;
} rt_deadline_snapshot_t;
typedef struct {
    rt_result_t rng_init, epoch_result;
    sf_result_t safety_init, boot_result;
    uint64_t seed_material, active_epoch, elapsed_ms;
    uint32_t polls, safety_runs, tick_ms, last_step_ms, max_step_ms;
    uint32_t last_safety_ms, max_safety_ms, time_faults, timing_fault_events;
    uint32_t missed_deadlines, reinit_rejected, words_read;
    sf_state_t state;
    safe_reason_t reason;
    /* motor_disabled reports zero backend output only (C inhibit semantics),
     * not unarmed/FSM readiness. Inspect app armed/decision_motion_permit and
     * grant integration guard separately; this field never grants permission. */
    uint32_t fault_mask, motor_disabled, debug_attached;
    rt_deadline_snapshot_t first_deadline;
} rt_status_t;
/* Static/zero-initialized caller storage, main-only. No HAL, allocation or ISR.
 * Start once per MCU boot; a second start is rejected and invalidates authority.
 * RNG callbacks must be bounded/nonblocking; BUSY does not reset the deadline. */
typedef struct {
    rt_port_t port;
    rt_config_t config;
    rt_status_t status;
    rt_clock_t last, anchor, rng_started;
    uint32_t last_safety_tick, previous_word, low_word;
    uint32_t last_safety_cycles;
    bool started, rng_running;
} runtime_foundation_t;
rt_config_t rt_default_config(void);
bool rt_start(runtime_foundation_t *r, const rt_port_t *port, rt_config_t config);
void rt_poll(runtime_foundation_t *r);
#endif

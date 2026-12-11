#ifndef WHEELCHAIR_RUNTIME_FOUNDATION_H
#define WHEELCHAIR_RUNTIME_FOUNDATION_H
#include "stm32_app.h"

typedef enum { RT_IO_OK, RT_IO_BUSY, RT_IO_ERROR } rt_io_t;
typedef enum { RT_PENDING, RT_OK, RT_INIT_ERROR, RT_READ_ERROR, RT_RNG_TIMEOUT,
               RT_ZERO_SEED, RT_REPEATED_WORD, RT_CLOCK_ERROR, RT_REINIT_ERROR, RT_DISABLED } rt_result_t;
enum { RT_TIME_INVALID=1u, RT_TIME_REGRESSION=2u, RT_TIME_STALL=4u,
       RT_TIME_DRIFT=8u, RT_TIME_DEADLINE=16u, RT_TIME_WORK_BUDGET=32u };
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
/* Main-only clock observations; neither inspection nor admission calls M2,
 * reads RNG, refreshes a control timestamp or acknowledges a historical fault. */
typedef struct {
    rt_clock_t at;
    uint32_t fault_bits, safety_age_ms, safety_age_cycles;
    uint32_t period_cycles, deadline_cycles;
    bool available, control_due;
} rt_time_check_t;
typedef struct {
    uint32_t unit_cycles, exit_cycles, dispatch_cycles, irq_margin_cycles;
    uint32_t control_cycles; /* Fresh-window feasibility, not charged twice. */
    /* Caller assertion about ALL bounds, not proof provided by this API.
     * Zero/unverified is fail-closed. No target WCET values are supplied here. */
    bool verified;
} rt_work_bound_t;
typedef enum {
    RT_ADMIT_UNSCHEDULABLE, RT_ADMIT_ALLOW, RT_ADMIT_DEFER,
    RT_ADMIT_CONTROL_DUE, RT_ADMIT_FAULT
} rt_admit_result_t;
typedef struct {
    rt_time_check_t time;
    rt_admit_result_t result;
    uint32_t required_cycles, remaining_cycles;
} rt_admission_t;
typedef struct {
    uint32_t calls, fault_notifications, first_deadline_from_checkpoint;
    rt_time_check_t last;
} rt_checkpoint_status_t;
/* Observed periodic runtime-service dispatch boundaries, not every internal
 * sf_tick(), ISR WCET, or physical output timing. DWT deltas include preemption.
 * starts==1 has no previous interval. HAL-ms deadline policy is unchanged. */
typedef struct {
    uint32_t starts, entry_ms, entry_cycles;
    uint32_t last_interval_ms, max_interval_ms;
    uint32_t last_interval_cycles, max_interval_cycles, over_max_cycles;
    uint32_t last_duration_cycles, max_duration_cycles, invalid_samples;
} rt_service_status_t;
/* Observation only, written once per zero-initialized boot context. Raw modulo
 * deltas refer to poll/checkpoint observations, not Safety-call completion.
 * checkpoints.first_deadline_from_checkpoint distinguishes the new origin. */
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
    bool deadline_reported; /* One missed gap even if checked repeatedly. */
    rt_checkpoint_status_t checkpoints;
    rt_service_status_t service;
} runtime_foundation_t;
rt_config_t rt_default_config(void);
bool rt_start(runtime_foundation_t *r, const rt_port_t *port, rt_config_t config);
void rt_poll(runtime_foundation_t *r);
rt_time_check_t rt_inspect_time(const runtime_foundation_t *r);
rt_admission_t rt_admit(const runtime_foundation_t *r, rt_work_bound_t bound);
/* Fault handling only; healthy/DUE never dispatches periodic Safety or RNG.
 * Caller must be at a main-loop safe point, outside a borrowed-frame callback
 * or prepared/atomic transaction. Control remains rt_poll(), nominally 4 ms. */
rt_time_check_t rt_checkpoint(runtime_foundation_t *r);
/* Main, unlocked work boundary only. Conservatively latches TIMEBASE for an
 * experimental budget violation; distinct from the HAL-ms deadline bit16. */
void rt_work_fault(runtime_foundation_t *r);
#endif

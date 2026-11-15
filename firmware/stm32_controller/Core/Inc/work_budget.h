#ifndef WHEELCHAIR_WORK_BUDGET_H
#define WHEELCHAIR_WORK_BUDGET_H
#include "work_hooks.h"
#include "runtime_foundation.h"

typedef struct { uint32_t unit_cycles; wb_kind_t kind; } wb_policy_t;
typedef struct {
    uint32_t budget_cycles, kind;
    uint32_t allowed, deferred, completed, max_cycles, overruns;
    uint32_t deferred_at;
    bool waiting;
} wb_phase_status_t;
typedef struct {
    uint32_t valid, phase, reason, kind, at_ms, start_cycles, end_cycles;
    uint32_t elapsed_cycles, unit_cycles, safety_age_cycles;
} wb_fault_snapshot_t;
typedef struct {
    uint32_t version, publish_seq, enabled, experimental, disabled, active;
    uint32_t allowed, deferred, faults, overruns, unschedulable;
    uint32_t last_phase, last_reason, remaining_cycles, required_cycles;
    uint32_t exit_cycles, dispatch_cycles, irq_cycles, sampling_cycles, control_cycles;
    wb_phase_status_t phase[WB_PHASES];
    wb_fault_snapshot_t first_fault;
} wb_status_t;
typedef struct {
    void *context;
    rt_time_check_t (*inspect)(void *);
    bool (*context_valid)(void *);
    void (*fault)(void *, wb_reason_t, wb_phase_t);
} wb_port_t;
typedef struct {
    wb_port_t port;
    wb_policy_t policy[WB_PHASES];
    volatile wb_status_t *status; /* main-only writer; debugger equal-even snapshot */
    uint32_t exit_cycles, dispatch_cycles, irq_cycles, sampling_cycles, control_cycles;
    uint32_t start_cycles, defer_limit_ms;
    wb_phase_t active;
    bool initialized, experimental, disabled;
} work_budget_t;
/* Static/zeroed storage. No target WCET constants supplied by this module. */
bool wb_init(work_budget_t *, wb_port_t, volatile wb_status_t *, bool experimental);
wb_result_t wb_begin(void *, wb_phase_t);
bool wb_end(void *, wb_phase_t);
#endif

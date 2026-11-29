#ifndef WHEELCHAIR_STM32_RUNTIME_H
#define WHEELCHAIR_STM32_RUNTIME_H
#include "runtime_foundation.h"
#include "work_budget.h"

/* Build with -DSTM32_UART_DIAGNOSTIC_MODE=1 to retain M3.2B/C's isolated
 * SAFE_RNG/epoch0 mode. Default runtime refuses UART test-start commands. */
#ifndef STM32_UART_DIAGNOSTIC_MODE
#define STM32_UART_DIAGNOSTIC_MODE 0
#endif
#if STM32_UART_DIAGNOSTIC_MODE != 0 && STM32_UART_DIAGNOSTIC_MODE != 1
#error STM32_UART_DIAGNOSTIC_MODE_must_be_0_or_1
#endif
typedef struct {
    uint32_t last_poll_cycles, max_poll_cycles;
    uint32_t last_uart_ms, max_uart_ms, last_uart_cycles, max_uart_cycles;
} stm32_runtime_work_t;
typedef struct {
    uint32_t version, enabled, period_ms, deadline_ms;
    uint32_t control_stamp_ms, control_stamp_cycles; /* Periodic dispatch sample. */
    rt_checkpoint_status_t checkpoints;
    uint32_t admission_calls, allowed, deferred, control_due, unschedulable, fault;
    uint32_t pending_systick_defers;
    rt_admission_t last_admission;
    rt_service_status_t service; /* schema2: observed periodic dispatch timing */
} stm32_scheduler_status_t;
typedef struct {
    uint32_t version, mode, initialized, platform_fatal;
    uint32_t core_hz, systick_reload, rng_clock_hz, clock_config_valid;
    uint32_t rng_hal_init_attempted, rng_hal_init_result, rng_error_flags;
    rt_status_t runtime;
    stm32_runtime_work_t work, first_deadline_work;
    uint32_t publish_seq;
    const char *build_tag;
    /* Appended scheduler diagnostic schema2; legacy prefix remains schema2. */
    stm32_scheduler_status_t scheduler;
} stm32_runtime_status_t;
/* Observation only, main-only publisher. A debugger reader must read seq,
 * status, then seq again: accept only equal EVEN sequence values. Halt at odd
 * seq means publication is incomplete; Resume then Halt elsewhere. This is a
 * debugger protocol, not permission for concurrent C/ISR reads of the struct.
 * Never write status to clear faults. Timing includes interrupt preemption;
 * debugger presence does not provide worst-case real-time measurements. */
extern volatile stm32_runtime_status_t g_stm32_runtime_status;
extern const char g_stm32_runtime_build_tag[];
extern volatile wb_status_t g_stm32_work_status;
/* Explicit motor-inhibited M4.1 experiment; NO phase has verified WCET. */
#if !STM32_DEMO_RUNTIME
work_hooks_t stm32_runtime_work_hooks(void);
#endif
void stm32_runtime_init(void);
void stm32_runtime_step(void);
/* P2 foundations only: NOT wired into main/UART. Main + IRQs enabled only,
 * outside callbacks, borrowed frames and prepared/atomic transactions.
 * checkpoint never dispatches periodic control; it can force safe on a fault.
 * admission is not authorization and its bookkeeping belongs in dispatch cost.
 * Bounds must have independent assurance; no target bound table is installed. */
rt_time_check_t stm32_runtime_checkpoint(void);
rt_admission_t stm32_runtime_admit(rt_work_bound_t bound);
/* Call once after the UART main-loop service, with its entry sample. No ISR. */
void stm32_runtime_note_uart(uint32_t start_ms, uint32_t start_cycles);
void stm32_runtime_fatal(void);
/* Read-only bounded clock callbacks used by the atomic UART commit gate. */
ut_clock_state_t stm32_runtime_commit_clock(void *context, uint32_t now_ms);
uint32_t stm32_runtime_commit_cycles(void *context);
#endif

#ifndef WHEELCHAIR_STM32_APP_H
#define WHEELCHAIR_STM32_APP_H

#include "safety_fsm.h"
#include "grant_link.h"

/* M3.1: debugger-only RAM observation, written by the main loop. Halt before
 * reading a coherent snapshot, especially the 64-bit fields. This is NOT a
 * command interface or ISR synchronization; do not write it to control the FSM. */
typedef struct {
    uint32_t version;
    uint32_t init_complete;
    uint32_t steps;
    uint32_t last_tick_ms;
    sf_result_t init_result;
    sf_state_t state;
    safe_reason_t reason;
    uint32_t active_faults;
    uint64_t epoch;
    uint32_t reserved_grants;
    uint32_t armed;
    uint32_t motor_enabled;
    int32_t left_setpoint;
    int32_t right_setpoint;
    uint32_t control_context_bytes;
    uint32_t motor_output_inhibited, decision_motion_permit;
} stm32_app_status_t;

extern volatile stm32_app_status_t g_stm32_app_status;

/* No valid RNG seed or transport exists in M3.1. Initialization deliberately
 * uses invalid epoch seed 0: M2 returns SF_NOT_READY / FAULT_LATCHED / SAFE_RNG.
 * No boot_complete, grants, REPORT, ACK or motor hardware calls are made. */
void stm32_app_init(uint32_t now_ms);
/* Nonblocking, main-loop only. now_ms is supplied by the existing HAL_GetTick;
 * its use for diagnostics does not qualify it as a verified protocol timebase. */
void stm32_app_step(uint32_t now_ms);
/* Main-only RNG foundation. Advanced retains TRANSPORT; Demo retains session
 * GUARD until validated health/HELLO, without fabricating a physical TX fault.
 * After real UART attach,
 * Runtime routes TX history, PROBE/RX and an atomic M2 commit, always retaining
 * a separate backend inhibit. Advanced keeps peer-readiness faults; Demo can
 * deliver explicit mock ACK levels through the API below, never automatically.
 * sf_reset preserves M2 TX
 * generation semantics. boot_result can be NOT_READY because transport stays
 * faulted even when reset/init with valid material returned SF_OK. */
sf_result_t stm32_app_runtime_seed(uint64_t seed, uint32_t now_ms, sf_result_t *boot_result);
void stm32_app_runtime_tick(uint32_t now_ms, uint32_t additional_faults);
bool stm32_app_uart_tests_allowed(void);
/* M3.3B main-only: one real transport, runtime mode only. No fabricated peer.
 * Status is observation only; Halt for a coherent multiword snapshot. */
extern volatile gl_status_t g_stm32_grant_status;
/* Native observation only; counts requests at four GL callsites, not completed
 * UT recoveries. Halt or read an equal-even publish_seq. Never write through. */
extern const volatile gl_cancel_status_t * volatile g_stm32_grant_cancel_status;
bool stm32_app_attach_uart(uart_transport_t *uart);
bool stm32_app_runtime_uart_step(void);
#if STM32_DEMO_RUNTIME
/* Local LEVEL: host fixture or isolated M9 PE4 main-loop binding. No ISR/wire
 * or debugger-command caller. Original Demo_Comm has no physical producer.
 * true = input delivered; M2 alone decides ACK validity at fresh atomic commit.
 * Never queued or synthesized by HELLO, neutral, readiness or elapsed time. */
bool stm32_app_demo_ack_input(bool held);
#endif
/* Main-only early retry before UART_ADMIN, for idle pending CLOSE/closure POST.
 * Returns true if the runtime worker was attempted; no cached permission. */
#if !STM32_DEMO_RUNTIME
bool stm32_app_runtime_uart_continue(void);
#endif

#endif

#ifndef WHEELCHAIR_STM32_UART2_H
#define WHEELCHAIR_STM32_UART2_H
#include "stm32f4xx_hal.h"
#include "usart2_loopback.h"
#include "usart2_fault_test.h"

/* Runtime mode0: copied fields (ready..slice, loopback/fault snapshots and
 * publication count/time) retain initialization values. Only the direct
 * loopback_commands_rejected counter may change independently. Diagnostic
 * mode1 still refreshes full snapshots. No firmware decision uses this view. */
typedef struct {
    uint32_t initialized;
    uint32_t ready, offline, rx_generation, rx_cursor, rx_pending, parser_partial;
    uint32_t parser_discard_partial, tx_state;
    ut_stats_t counters;
    lb_state_t loopback_state;
    lb_error_t loopback_error;
    uint32_t loopback_verified, loopback_mask, loopback_tx_start, loopback_tx_tc;
    uint32_t loopback_rx_bytes, loopback_commands_rejected;
    ut_slice_status_t slice;
    uint32_t publications, published_at_ms;
    /* Live debugger-only native views; read after Suspend, not as a coherent
     * running snapshot or a motion-permission input. Lifetime = transport. */
    const volatile ut_stats_t *native_counters;
    const volatile ut_slice_status_t *native_slice;
} stm32_uart2_status_t;

extern volatile stm32_uart2_status_t g_usart2_status;
/* Debugger test request only: LB_START_KEY / LB_CANCEL_KEY, then resume.
 * Does not enter any motion/control command path. Defaults to 0 after reset. */
extern volatile uint32_t g_usart2_loopback_command;
/* Test-only commands: UFI_KEY_BASE + case (1..13), UFI_CANCEL_KEY. */
extern volatile uint32_t g_usart2_fault_command;
extern volatile ufi_status_t g_usart2_fault_status;
typedef struct {
    uint32_t commands_rejected, synthetic_tc_drops, synthetic_late_tc;
    uint32_t rx_rearm_pauses, hal_error_callbacks, hal_error_mask;
    uint32_t quiesce_calls, quiesce_primask_last, quiesce_mask_violations;
    uint32_t quiesce_last_ms, quiesce_max_ms, safe_checks, safe_failures;
} stm32_uart2_test_diag_t;
extern volatile stm32_uart2_test_diag_t g_usart2_test_diag;

void stm32_uart2_init(UART_HandleTypeDef *uart);
void stm32_uart2_step(uint32_t now_ms);
void stm32_uart2_set_work_hooks(work_hooks_t hooks);
/* Hooks bracket the generated HAL handler inside USER CODE sections. */
void stm32_uart2_irq_begin(void);
void stm32_uart2_irq_end(void);

#endif

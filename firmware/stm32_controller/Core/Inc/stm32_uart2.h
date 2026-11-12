#ifndef WHEELCHAIR_STM32_UART2_H
#define WHEELCHAIR_STM32_UART2_H
#include "stm32f4xx_hal.h"
#include "usart2_loopback.h"

typedef struct {
    uint32_t initialized;
    uint32_t ready, offline, rx_generation, rx_cursor, rx_pending, parser_partial;
    uint32_t parser_discard_partial, tx_state;
    ut_stats_t counters;
    lb_state_t loopback_state;
    lb_error_t loopback_error;
    uint32_t loopback_verified, loopback_mask, loopback_tx_start, loopback_tx_tc;
    uint32_t loopback_rx_bytes, loopback_commands_rejected;
} stm32_uart2_status_t;

extern volatile stm32_uart2_status_t g_usart2_status;
/* Debugger test request only: LB_START_KEY / LB_CANCEL_KEY, then resume.
 * Does not enter any motion/control command path. Defaults to 0 after reset. */
extern volatile uint32_t g_usart2_loopback_command;

void stm32_uart2_init(UART_HandleTypeDef *uart);
void stm32_uart2_step(uint32_t now_ms);
/* Hooks bracket the generated HAL handler inside USER CODE sections. */
void stm32_uart2_irq_begin(void);
void stm32_uart2_irq_end(void);

#endif

#ifndef ICR_STM32_H
#define ICR_STM32_H
#include "main.h"
#include "icr.h"
typedef struct {
    uint32_t publication, tick, loops, rx_bytes, max_slice, overflows, uart_errors, parse_errors, recoveries;
    icr_runtime_t runtime;
    icr_packet_t last_packet;
    const char *build;
    uint32_t parse_reason, parse_ms; /* Positive ICR_PARSE_* magnitude; observation only. */
} icr_stm32_status_t;
extern volatile icr_stm32_status_t g_icr_stm32;
void icr_stm32_init(UART_HandleTypeDef *uart);
void icr_stm32_step(void);
void icr_stm32_fatal(void);
#endif

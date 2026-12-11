#ifndef WHEELCHAIR_DEMO_RUNTIME_H
#define WHEELCHAIR_DEMO_RUNTIME_H
#include "runtime_profile.h"
#if STM32_DEMO_RUNTIME
#include "stm32_uart2.h"
/* Main-only facade. No scheduler/admission callbacks in ISR. */
void demo_runtime_init(UART_HandleTypeDef *uart);
void demo_runtime_step(void);
#endif
#endif

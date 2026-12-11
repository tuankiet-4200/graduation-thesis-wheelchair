#include "demo_runtime.h"
#if STM32_DEMO_RUNTIME
#include "stm32_runtime.h"
void demo_runtime_init(UART_HandleTypeDef *uart)
{
    stm32_runtime_init();
    stm32_uart2_init(uart);
}
void demo_runtime_step(void)
{
    if (__get_IPSR()!=0 || __get_PRIMASK()!=0) return;
    stm32_runtime_step();
    stm32_uart2_step(HAL_GetTick());
    stm32_runtime_step();
}
#endif

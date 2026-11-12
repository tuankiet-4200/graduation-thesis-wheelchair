/* Host HAL-binding fixture ONLY. No production timebase replacement. The
 * runtime suite executes the real clock gate with fake CMSIS registers. */
#include "stm32_runtime.h"
#include "stm32f4xx_hal.h"
ut_clock_state_t stm32_runtime_commit_clock(void *context, uint32_t now)
{ (void)context; (void)now; return UT_CLOCK_VALID; }
uint32_t stm32_runtime_commit_cycles(void *context)
{ (void)context; return HAL_GetTick()*16000u; }

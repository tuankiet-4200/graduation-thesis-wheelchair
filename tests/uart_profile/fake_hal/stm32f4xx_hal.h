#ifndef PROFILE_TEST_HAL_H
#define PROFILE_TEST_HAL_H
#include <stdint.h>
/* Deliberately NO DR member and no interrupt-mask API. */
typedef struct { volatile uint32_t SR, CR1, CR3, BRR; } USART_TypeDef;
typedef struct { volatile uint32_t CTRL, CYCCNT; } DWT_Type;
extern USART_TypeDef test_usart2;
extern DWT_Type test_dwt;
extern uint32_t SystemCoreClock;
#define USART2 (&test_usart2)
#define DWT (&test_dwt)
#define USART_SR_FE 2u
#define DWT_CTRL_CYCCNTENA_Msk 1u
#define DWT_CTRL_NOCYCCNT_Msk (1u<<25)
#define HAL_OK 0u
uint32_t HAL_GetTick(void);
void __DMB(void);
#endif

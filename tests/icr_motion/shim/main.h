#ifndef B2_TEST_MAIN_H
#define B2_TEST_MAIN_H
#include "stm32f4xx_hal.h"
#include <stdbool.h>
#define ODR output
extern GPIO_TypeDef fake_gpioe;
#define GPIOE (&fake_gpioe)
#define GPIO_MODE_INPUT 3u
#define __HAL_RCC_GPIOE_CLK_ENABLE() ((void)0)
#define USART2_IRQn 2u
#define HAL_UART_ERROR_NONE 0u
#define HAL_UART_ERROR_PE 1u
#define HAL_UART_ERROR_NE 2u
#define HAL_UART_ERROR_FE 4u
#define HAL_UART_ERROR_ORE 8u
#define HAL_UART_ERROR_DMA 16u
typedef struct { uint32_t ErrorCode; } UART_HandleTypeDef;
typedef struct { int unused; } RNG_HandleTypeDef;
uint32_t __get_PRIMASK(void);
void __disable_irq(void);
void __set_PRIMASK(uint32_t mask);
uint32_t HAL_GetTick(void);
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef *port,uint16_t pin);
void HAL_NVIC_DisableIRQ(unsigned irq);
void HAL_NVIC_EnableIRQ(unsigned irq);
HAL_StatusTypeDef HAL_RNG_GenerateRandomNumber(RNG_HandleTypeDef *,uint32_t *);
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *,uint8_t *,uint16_t);
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *,uint8_t *,uint16_t);
HAL_StatusTypeDef HAL_UART_AbortReceive(UART_HandleTypeDef *);
void fake_uart_clear_errors(UART_HandleTypeDef *);
#define __HAL_UART_CLEAR_OREFLAG(p) fake_uart_clear_errors(p)
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *);
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *);
void HAL_UART_ErrorCallback(UART_HandleTypeDef *);
#endif

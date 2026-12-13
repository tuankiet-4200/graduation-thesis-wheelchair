#ifndef ICR_TEST_MAIN_H
#define ICR_TEST_MAIN_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
typedef struct { uint32_t ErrorCode; } UART_HandleTypeDef;
typedef struct { int unused; } RNG_HandleTypeDef;
typedef struct { uint32_t Pin,Mode,Pull,Speed; } GPIO_InitTypeDef;
typedef enum { HAL_OK,HAL_ERROR } HAL_StatusTypeDef;
#define HAL_UART_ERROR_NONE 0u
#define GPIOD 1u
#define GPIOE 2u
#define GPIO_PIN_2 4u
#define GPIO_PIN_4 16u
#define GPIO_PIN_RESET 0u
#define GPIO_PIN_SET 1u
#define GPIO_MODE_OUTPUT_PP 1u
#define GPIO_MODE_INPUT 2u
#define GPIO_NOPULL 0u
#define GPIO_PULLUP 1u
#define GPIO_SPEED_FREQ_LOW 0u
#define USART2_IRQn 2u
#define __HAL_RCC_GPIOD_CLK_ENABLE() ((void)0)
#define __HAL_RCC_GPIOE_CLK_ENABLE() ((void)0)
uint32_t __get_PRIMASK(void);
void __disable_irq(void);
void __set_PRIMASK(uint32_t mask);
void __DMB(void);
uint32_t HAL_GetTick(void);
void HAL_GPIO_WritePin(unsigned port,uint32_t pin,unsigned level);
unsigned HAL_GPIO_ReadPin(unsigned port,uint32_t pin);
void HAL_GPIO_Init(unsigned port,const GPIO_InitTypeDef *gpio);
void HAL_NVIC_DisableIRQ(unsigned irq);
void HAL_NVIC_EnableIRQ(unsigned irq);
HAL_StatusTypeDef HAL_RNG_GenerateRandomNumber(RNG_HandleTypeDef *rng,uint32_t *out);
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *uart,uint8_t *data,uint16_t n);
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *uart,uint8_t *data,uint16_t n);
HAL_StatusTypeDef HAL_UART_AbortReceive(UART_HandleTypeDef *uart);
void fake_uart_clear_errors(UART_HandleTypeDef *uart);
#define __HAL_UART_CLEAR_OREFLAG(uart) fake_uart_clear_errors(uart)
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *uart);
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *uart);
void HAL_UART_ErrorCallback(UART_HandleTypeDef *uart);
#endif

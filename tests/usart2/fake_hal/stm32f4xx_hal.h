#ifndef TEST_STM32F4XX_HAL_H
#define TEST_STM32F4XX_HAL_H
/* Host test double for the binding only. Does not model the STM32 registers,
 * interrupt latency, wire timing or the production HAL driver. */
#include <stdint.h>
#include <stddef.h>
typedef enum { HAL_OK, HAL_ERROR, HAL_BUSY, HAL_TIMEOUT } HAL_StatusTypeDef;
typedef struct { uint32_t SR, CR1, CR3, BRR; } USART_TypeDef; /* no DR */
#if STM32_UART_PROFILE
typedef struct { volatile uint32_t CTRL, CYCCNT; } DWT_Type;
extern DWT_Type profile_dwt;
extern uint32_t SystemCoreClock;
#define DWT (&profile_dwt)
#define DWT_CTRL_CYCCNTENA_Msk 1u
#define DWT_CTRL_NOCYCCNT_Msk (1u<<25)
#endif
typedef struct {
    uint32_t BaudRate, WordLength, StopBits, Parity, Mode, HwFlowCtl;
} UART_InitTypeDef;
typedef struct {
    USART_TypeDef *Instance;
    UART_InitTypeDef Init;
    void *hdmatx, *hdmarx;
    uint32_t ErrorCode;
} UART_HandleTypeDef;
extern USART_TypeDef fake_usart2;
#define USART2 (&fake_usart2)
#define USART2_IRQn 38
#define UART_WORDLENGTH_8B 0u
#define UART_STOPBITS_1 0u
#define UART_PARITY_NONE 0u
#define UART_MODE_TX_RX 12u
#define UART_HWCONTROL_NONE 0u
#define HAL_UART_ERROR_NONE 0u
#define HAL_UART_ERROR_ORE 8u
#define USART_SR_PE 1u
#define USART_SR_FE 2u
#define USART_SR_NE 4u
#define USART_SR_ORE 8u
#define USART_SR_RXNE 32u
uint32_t __get_PRIMASK(void);
void __disable_irq(void);
void __set_PRIMASK(uint32_t key);
void __DMB(void);
uint32_t HAL_GetTick(void);
uint32_t NVIC_GetPendingIRQ(int irq);
void HAL_NVIC_DisableIRQ(int irq);
void HAL_NVIC_EnableIRQ(int irq);
void HAL_NVIC_ClearPendingIRQ(int irq);
void fake_force_reset(void);
void fake_release_reset(void);
#define __HAL_RCC_USART2_FORCE_RESET() fake_force_reset()
#define __HAL_RCC_USART2_RELEASE_RESET() fake_release_reset()
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef *uart);
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *uart, const uint8_t *p, uint16_t n);
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *uart, uint8_t *p, uint16_t n);
HAL_StatusTypeDef HAL_UART_Abort_IT(UART_HandleTypeDef *uart);
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *uart);
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *uart);
void HAL_UART_ErrorCallback(UART_HandleTypeDef *uart);
void HAL_UART_AbortCpltCallback(UART_HandleTypeDef *uart);
#endif

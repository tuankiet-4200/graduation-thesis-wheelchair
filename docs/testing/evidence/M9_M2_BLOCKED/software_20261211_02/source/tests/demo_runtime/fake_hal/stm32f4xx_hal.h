#ifndef RUNTIME_TEST_HAL_H
#define RUNTIME_TEST_HAL_H
/* Selected F407 CMSIS bits and HAL signatures for production binding tests.
 * RAM register model only; does not execute the ST HAL or model analog RNG. */
#include <stdint.h>
#include <stddef.h>
typedef enum { HAL_OK, HAL_ERROR, HAL_BUSY, HAL_TIMEOUT } HAL_StatusTypeDef;
typedef enum { HAL_RNG_STATE_RESET, HAL_RNG_STATE_READY } HAL_RNG_StateTypeDef;
typedef struct { volatile uint32_t CR, SR, DR; } RNG_TypeDef;
typedef struct { RNG_TypeDef *Instance; HAL_RNG_StateTypeDef State; } RNG_HandleTypeDef;
typedef struct { volatile uint32_t CR, PLLCFGR, CFGR; } RCC_TypeDef;
typedef struct { volatile uint32_t CTRL, CYCCNT; } DWT_Type;
typedef struct { volatile uint32_t SR, CR1, CR3, BRR; } USART_TypeDef; /* no UART DR */
extern USART_TypeDef test_usart2;
#define USART2 (&test_usart2)
#define USART_SR_FE 2u
typedef struct { volatile uint32_t DHCSR, DEMCR; } CoreDebug_Type;
typedef struct { volatile uint32_t CTRL, LOAD; } SysTick_Type;
typedef struct { volatile uint32_t ICSR; } SCB_Type;
extern RNG_TypeDef test_rng;
extern RCC_TypeDef test_rcc;
extern DWT_Type test_dwt;
extern CoreDebug_Type test_debug;
extern SysTick_Type test_systick;
extern SCB_Type test_scb;
extern uint32_t SystemCoreClock;
#define RNG (&test_rng)
#define RCC (&test_rcc)
#define DWT (&test_dwt)
#define CoreDebug (&test_debug)
#define SysTick (&test_systick)
#define SCB (&test_scb)
#define SCB_ICSR_PENDSTSET_Msk (1u<<26)
#define RCC_CR_PLLON (1u<<24)
#define RCC_CR_PLLRDY (1u<<25)
#define RCC_CR_HSIRDY (1u<<1)
#define RCC_PLLCFGR_PLLM 0x3fu
#define RCC_PLLCFGR_PLLN 0x7fc0u
#define RCC_PLLCFGR_PLLN_Pos 6u
#define RCC_PLLCFGR_PLLP 0x30000u
#define RCC_PLLCFGR_PLLSRC (1u<<22)
#define RCC_PLLCFGR_PLLQ (15u<<24)
#define RCC_PLLCFGR_PLLQ_Pos 24u
#define RCC_CFGR_SWS 12u
#define RCC_CFGR_SWS_HSI 0u
#define RCC_CFGR_HPRE 0xf0u
#define RCC_CFGR_PPRE1 0x1c00u
#define RCC_CFGR_PPRE2 0xe000u
#define SysTick_CTRL_ENABLE_Msk 1u
#define SysTick_CTRL_TICKINT_Msk 2u
#define SysTick_CTRL_CLKSOURCE_Msk 4u
#define DWT_CTRL_CYCCNTENA_Msk 1u
#define DWT_CTRL_NOCYCCNT_Msk (1u<<25)
#define CoreDebug_DEMCR_TRCENA_Msk (1u<<24)
#define CoreDebug_DHCSR_C_DEBUGEN_Msk 1u
#define HAL_TICK_FREQ_1KHZ 1u
#define RNG_SR_DRDY 1u
#define RNG_SR_CECS 2u
#define RNG_SR_SECS 4u
#define RNG_SR_CEIS 0x20u
#define RNG_SR_SEIS 0x40u
#define __HAL_RNG_DISABLE(h) ((h)->Instance->CR=0)
uint32_t HAL_GetTick(void);
uint32_t HAL_GetTickFreq(void);
HAL_StatusTypeDef HAL_RNG_Init(RNG_HandleTypeDef *h);
void __DSB(void);
void __ISB(void);
void __DMB(void);
uint32_t __get_IPSR(void);
uint32_t __get_PRIMASK(void);
typedef struct {
    uint32_t BaudRate, WordLength, StopBits, Parity, Mode, HwFlowCtl;
} UART_InitTypeDef;
typedef struct {
    USART_TypeDef *Instance;
    UART_InitTypeDef Init;
    void *hdmatx, *hdmarx;
    uint32_t ErrorCode;
} UART_HandleTypeDef;
#define USART2_IRQn 38
#define UART_WORDLENGTH_8B 0u
#define UART_STOPBITS_1 0u
#define UART_PARITY_NONE 0u
#define UART_MODE_TX_RX 12u
#define UART_HWCONTROL_NONE 0u
#define HAL_UART_ERROR_NONE 0u
#define HAL_UART_ERROR_ORE 8u
#define USART_SR_PE 1u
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

#define HAL_UART_ERROR_FE 4u
#endif

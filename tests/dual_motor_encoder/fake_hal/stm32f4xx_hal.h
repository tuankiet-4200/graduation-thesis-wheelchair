#ifndef DUAL_FAKE_HAL_H
#define DUAL_FAKE_HAL_H
#include <stddef.h>
#include <stdint.h>
typedef enum { HAL_OK, HAL_ERROR } HAL_StatusTypeDef;
typedef enum { GPIO_PIN_RESET, GPIO_PIN_SET } GPIO_PinState;
typedef struct { uint32_t output; } GPIO_TypeDef;
typedef struct { volatile uint32_t CCR1, EGR, CCR2, CNT, CR1; } TIM_TypeDef;
typedef struct { uint32_t CFGR; } RCC_TypeDef;
extern GPIO_TypeDef fake_gpiod, fake_gpioa;
extern TIM_TypeDef fake_tim4, fake_tim2, fake_tim3;
extern RCC_TypeDef fake_rcc;
extern uint32_t SystemCoreClock;
#define GPIOD (&fake_gpiod)
#define GPIOA (&fake_gpioa)
#define TIM2 (&fake_tim2)
#define TIM3 (&fake_tim3)
#define TIM4 (&fake_tim4)
#define RCC (&fake_rcc)
#define GPIO_PIN_0 (1u << 0)
#define GPIO_PIN_1 (1u << 1)
#define GPIO_PIN_2 (1u << 2)
#define GPIO_PIN_3 (1u << 3)
#define GPIO_PIN_4 (1u << 4)
#define GPIO_PIN_6 (1u << 6)
#define GPIO_PIN_7 (1u << 7)
#define GPIO_PIN_12 (1u << 12)
#define GPIO_PIN_13 (1u << 13)
#define GPIO_MODE_OUTPUT_PP 1u
#define GPIO_MODE_AF_PP 2u
#define GPIO_PULLDOWN 2u
#define GPIO_SPEED_FREQ_LOW 0u
#define GPIO_AF2_TIM4 2u
#define GPIO_AF2_TIM3 2u
#define RCC_CFGR_PPRE1 (7u << 10)
#define TIM_EGR_UG 1u
#define TIM_CR1_UDIS 2u
#define TIM_COUNTERMODE_UP 0u
#define TIM_CLOCKDIVISION_DIV1 0u
#define TIM_AUTORELOAD_PRELOAD_DISABLE 0u
#define TIM_OCMODE_PWM1 6u
#define TIM_OCPOLARITY_HIGH 0u
#define TIM_OCFAST_DISABLE 0u
#define TIM_CHANNEL_1 0u
#define TIM_CHANNEL_2 4u
#define __HAL_RCC_GPIOD_CLK_ENABLE() ((void)0)
#define __HAL_RCC_TIM4_CLK_ENABLE() ((void)0)
typedef struct { uint32_t Pin, Mode, Pull, Speed, Alternate; } GPIO_InitTypeDef;
typedef struct { uint32_t Prescaler, CounterMode, Period, ClockDivision, AutoReloadPreload; } TIM_Base_InitTypeDef;
typedef struct { TIM_TypeDef *Instance; TIM_Base_InitTypeDef Init; } TIM_HandleTypeDef;
typedef struct { uint32_t OCMode, Pulse, OCPolarity, OCFastMode; } TIM_OC_InitTypeDef;
void HAL_GPIO_WritePin(GPIO_TypeDef *, uint16_t, GPIO_PinState);
void HAL_GPIO_Init(GPIO_TypeDef *, const GPIO_InitTypeDef *);
uint32_t HAL_RCC_GetPCLK1Freq(void);
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef *);
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef *, const TIM_OC_InitTypeDef *, uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *, uint32_t);
#define GPIO_NOPULL 0u
#define GPIO_PULLUP 1u
#define GPIO_AF1_TIM2 1u
#define __DMB() ((void)0)
#define __HAL_RCC_GPIOA_CLK_ENABLE() ((void)0)
#define __HAL_RCC_TIM2_CLK_ENABLE() ((void)0)
#define __HAL_RCC_TIM2_FORCE_RESET() fake_tim2_reset()
#define __HAL_RCC_TIM2_RELEASE_RESET() ((void)0)
#define __HAL_TIM_GET_COUNTER(h) ((h)->Instance->CNT)
#define TIM_ENCODERMODE_TI12 3u
#define TIM_ICPOLARITY_RISING 0u
#define TIM_ICSELECTION_DIRECTTI 1u
#define TIM_ICPSC_DIV1 0u
#define TIM_CHANNEL_ALL 0x3Cu
void fake_tim2_reset(void);
void fake_tim3_reset(void);
#define __HAL_RCC_TIM3_CLK_ENABLE() ((void)0)
#define __HAL_RCC_TIM3_FORCE_RESET() fake_tim3_reset()
#define __HAL_RCC_TIM3_RELEASE_RESET() ((void)0)
typedef struct {
    uint32_t EncoderMode, IC1Polarity, IC2Polarity, IC1Selection, IC2Selection;
    uint32_t IC1Prescaler, IC2Prescaler, IC1Filter, IC2Filter;
} TIM_Encoder_InitTypeDef;
HAL_StatusTypeDef HAL_TIM_Encoder_Init(TIM_HandleTypeDef *, const TIM_Encoder_InitTypeDef *);
HAL_StatusTypeDef HAL_TIM_Encoder_Start(TIM_HandleTypeDef *, uint32_t);
#endif

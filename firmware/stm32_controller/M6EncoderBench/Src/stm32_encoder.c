#include "stm32_encoder.h"

se_error_t stm32_encoder_init(stm32_encoder_t *e)
{
    if (e == NULL) return SE_ARGUMENT;
    *e = (stm32_encoder_t){0};
    if (SystemCoreClock != UINT32_C(16000000) ||
        HAL_RCC_GetPCLK1Freq() != UINT32_C(16000000) ||
        (RCC->CFGR & RCC_CFGR_PPRE1) != 0) {
        e->error = SE_CLOCK;
        return e->error;
    }
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_TIM2_CLK_ENABLE();
    /* Only this encoder profile owns TIM2. A re-init starts a new baseline. */
    __HAL_RCC_TIM2_FORCE_RESET();
    __HAL_RCC_TIM2_RELEASE_RESET();
    GPIO_InitTypeDef gpio = {0};
    gpio.Pin = GPIO_PIN_0 | GPIO_PIN_1;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Pull = GPIO_PULLUP; /* Provisional: verify actual C1/C2 HIGH/LOW levels. */
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    gpio.Alternate = GPIO_AF1_TIM2;
    HAL_GPIO_Init(GPIOA, &gpio);
    e->timer.Instance = TIM2;
    e->timer.Init.Prescaler = 0;
    e->timer.Init.CounterMode = TIM_COUNTERMODE_UP;
    e->timer.Init.Period = UINT32_MAX;
    e->timer.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    e->timer.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    TIM_Encoder_InitTypeDef config = {0};
    config.EncoderMode = TIM_ENCODERMODE_TI12;
    config.IC1Polarity = TIM_ICPOLARITY_RISING; /* Non-inverted; TI12 gives x4. */
    config.IC2Polarity = TIM_ICPOLARITY_RISING;
    config.IC1Selection = TIM_ICSELECTION_DIRECTTI;
    config.IC2Selection = TIM_ICSELECTION_DIRECTTI;
    config.IC1Prescaler = TIM_ICPSC_DIV1;
    config.IC2Prescaler = TIM_ICPSC_DIV1;
    config.IC1Filter = 0;
    config.IC2Filter = 0;
    if (HAL_TIM_Encoder_Init(&e->timer, &config) != HAL_OK) {
        e->error = SE_INIT;
        return e->error;
    }
    if (HAL_TIM_Encoder_Start(&e->timer, TIM_CHANNEL_ALL) != HAL_OK) {
        e->error = SE_START;
        return e->error;
    }
    e->ready = true;
    return SE_OK;
}

bool stm32_encoder_read(const stm32_encoder_t *e, uint32_t *raw)
{
    if (e == NULL || !e->ready || raw == NULL) return false;
    *raw = __HAL_TIM_GET_COUNTER(&e->timer);
    return true;
}

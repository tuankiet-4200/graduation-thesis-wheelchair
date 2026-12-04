#include "dual_hw.h"
#define STBY GPIO_PIN_2
#define DIRECTIONS (GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_3 | GPIO_PIN_4)

void dual_hw_force_safe(void)
{
    __HAL_RCC_GPIOD_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOD, STBY, GPIO_PIN_RESET); /* Shared gate FIRST. */
    __HAL_RCC_TIM4_CLK_ENABLE();
    TIM4->CCR1 = 0;
    TIM4->CCR2 = 0;
    TIM4->EGR = TIM_EGR_UG;
    HAL_GPIO_WritePin(GPIOD, DIRECTIONS, GPIO_PIN_RESET);
}

void dual_motor_disable(dual_motor_t *m)
{
    dual_hw_force_safe();
    if (m != NULL) { m->enabled = false; m->running = false; }
}

bool dual_motor_init(dual_motor_t *m, bool allow_output)
{
    dual_hw_force_safe();
    if (m == NULL) return false;
    *m = (dual_motor_t){0};
    m->allow_output = allow_output;
    HAL_GPIO_WritePin(GPIOD, GPIO_PIN_12 | GPIO_PIN_13, GPIO_PIN_RESET);
    GPIO_InitTypeDef gpio = {0};
    gpio.Pin = DIRECTIONS | STBY | GPIO_PIN_12 | GPIO_PIN_13;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_PULLDOWN;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOD, &gpio);
    if (SystemCoreClock != UINT32_C(16000000) || HAL_RCC_GetPCLK1Freq() != UINT32_C(16000000) ||
        (RCC->CFGR & RCC_CFGR_PPRE1) != 0) return false;
    m->pwm.Instance = TIM4;
    m->pwm.Init.Prescaler = 0;
    m->pwm.Init.CounterMode = TIM_COUNTERMODE_UP;
    m->pwm.Init.Period = TB_PWM_COUNTS - 1u;
    m->pwm.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    m->pwm.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    if (HAL_TIM_PWM_Init(&m->pwm) != HAL_OK) goto failed;
    TIM_OC_InitTypeDef oc = {0};
    oc.OCMode = TIM_OCMODE_PWM1;
    oc.Pulse = 0;
    oc.OCPolarity = TIM_OCPOLARITY_HIGH;
    oc.OCFastMode = TIM_OCFAST_DISABLE;
    if (HAL_TIM_PWM_ConfigChannel(&m->pwm, &oc, TIM_CHANNEL_1) != HAL_OK ||
        HAL_TIM_PWM_ConfigChannel(&m->pwm, &oc, TIM_CHANNEL_2) != HAL_OK ||
        HAL_TIM_PWM_Start(&m->pwm, TIM_CHANNEL_1) != HAL_OK ||
        HAL_TIM_PWM_Start(&m->pwm, TIM_CHANNEL_2) != HAL_OK) goto failed;
    gpio.Pin = GPIO_PIN_12 | GPIO_PIN_13;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Alternate = GPIO_AF2_TIM4;
    HAL_GPIO_Init(GPIOD, &gpio);
    m->ready = true;
    return true;
failed:
    dual_motor_disable(m);
    return false;
}

bool dual_motor_enable(dual_motor_t *m)
{
    if (m == NULL || !m->ready || m->enabled) { dual_motor_disable(m); return false; }
    dual_motor_disable(m);
    m->enabled = true; /* Logical arm; STBY remains LOW. */
    return true;
}

static bool valid_channel(int32_t direction, uint16_t duty)
{
    return direction >= -1 && direction <= 1 &&
           (direction == 0 ? duty == 0 : duty > 0 && duty <= TB_MAX_PERMILLE);
}

bool dual_motor_run(dual_motor_t *m, int32_t a, int32_t b, uint16_t da, uint16_t db)
{
    if (m == NULL || !m->ready || !m->enabled || m->running || (a == 0 && b == 0) ||
        !valid_channel(a, da) || !valid_channel(b, db)) { dual_motor_disable(m); return false; }
    dual_hw_force_safe();
    if (a != 0) HAL_GPIO_WritePin(GPIOD, a > 0 ? GPIO_PIN_0 : GPIO_PIN_1, GPIO_PIN_SET);
    if (b != 0) HAL_GPIO_WritePin(GPIOD, b > 0 ? GPIO_PIN_3 : GPIO_PIN_4, GPIO_PIN_SET);
    TIM4->CCR1 = (TB_PWM_COUNTS * da) / UINT32_C(1000);
    TIM4->CCR2 = (TB_PWM_COUNTS * db) / UINT32_C(1000);
    TIM4->EGR = TIM_EGR_UG; /* Both compares/directions loaded while STBY LOW. */
    if (m->allow_output) HAL_GPIO_WritePin(GPIOD, STBY, GPIO_PIN_SET);
    m->running = true;
    return true;
}

se_error_t dual_encoder_b_init(stm32_encoder_t *e)
{
    if (e == NULL) return SE_ARGUMENT;
    *e = (stm32_encoder_t){0};
    if (SystemCoreClock != UINT32_C(16000000) || HAL_RCC_GetPCLK1Freq() != UINT32_C(16000000) ||
        (RCC->CFGR & RCC_CFGR_PPRE1) != 0) { e->error = SE_CLOCK; return e->error; }
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_TIM3_CLK_ENABLE();
    __HAL_RCC_TIM3_FORCE_RESET();
    __HAL_RCC_TIM3_RELEASE_RESET();
    GPIO_InitTypeDef gpio = {0};
    gpio.Pin = GPIO_PIN_6 | GPIO_PIN_7;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Pull = GPIO_PULLUP; /* Provisional; verify motor B output levels/topology. */
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    gpio.Alternate = GPIO_AF2_TIM3;
    HAL_GPIO_Init(GPIOA, &gpio);
    e->timer.Instance = TIM3;
    e->timer.Init.Prescaler = 0;
    e->timer.Init.CounterMode = TIM_COUNTERMODE_UP;
    e->timer.Init.Period = UINT16_MAX;
    e->timer.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    e->timer.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    TIM_Encoder_InitTypeDef config = {0};
    config.EncoderMode = TIM_ENCODERMODE_TI12;
    config.IC1Polarity = config.IC2Polarity = TIM_ICPOLARITY_RISING;
    config.IC1Selection = config.IC2Selection = TIM_ICSELECTION_DIRECTTI;
    config.IC1Prescaler = config.IC2Prescaler = TIM_ICPSC_DIV1;
    config.IC1Filter = config.IC2Filter = 0;
    if (HAL_TIM_Encoder_Init(&e->timer, &config) != HAL_OK) e->error = SE_INIT;
    else if (HAL_TIM_Encoder_Start(&e->timer, TIM_CHANNEL_ALL) != HAL_OK) e->error = SE_START;
    else e->ready = true;
    return e->error;
}

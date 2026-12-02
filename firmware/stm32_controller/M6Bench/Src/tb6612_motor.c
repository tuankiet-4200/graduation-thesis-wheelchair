#include "tb6612_motor.h"

#define STBY GPIO_PIN_2
#define AIN1 GPIO_PIN_0
#define AIN2 GPIO_PIN_1
#define UNUSED_B (GPIO_PIN_3 | GPIO_PIN_4 | GPIO_PIN_13)

void tb_motor_force_safe(void)
{
    /* First kill the driver, then clear even a preloaded compare. Do not
     * wait for the PWM period, use HAL tick, or depend on initialized RAM. */
    __HAL_RCC_GPIOD_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOD, STBY, GPIO_PIN_RESET);
    __HAL_RCC_TIM4_CLK_ENABLE();
    TIM4->CCR1 = 0;
    TIM4->EGR = TIM_EGR_UG;
    HAL_GPIO_WritePin(GPIOD, AIN1 | AIN2 | UNUSED_B, GPIO_PIN_RESET);
}

void tb_motor_disable(tb_motor_t *m)
{
    tb_motor_force_safe();
    if (m != NULL) { m->enabled = false; m->running = false; }
}

void tb_motor_stop(tb_motor_t *m) { tb_motor_disable(m); }

bool tb_motor_init(tb_motor_t *m, bool allow_output)
{
    GPIO_InitTypeDef gpio = {0};
    TIM_OC_InitTypeDef oc = {0};
    tb_motor_force_safe();
    if (m == NULL) return false;
    *m = (tb_motor_t){0};
    m->allow_output = allow_output;
    /* Preload before mode/AF: also hold future B inputs LOW, never start CH2. */
    HAL_GPIO_WritePin(GPIOD, GPIO_PIN_12, GPIO_PIN_RESET);
    gpio.Pin = STBY | AIN1 | AIN2 | UNUSED_B | GPIO_PIN_12;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_PULLDOWN;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOD, &gpio);
    if (SystemCoreClock != UINT32_C(16000000) ||
        HAL_RCC_GetPCLK1Freq() != UINT32_C(16000000) ||
        (RCC->CFGR & RCC_CFGR_PPRE1) != 0) return false;
    m->pwm.Instance = TIM4;
    m->pwm.Init.Prescaler = 0;
    m->pwm.Init.CounterMode = TIM_COUNTERMODE_UP;
    m->pwm.Init.Period = TB_PWM_COUNTS - 1u;
    m->pwm.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    m->pwm.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    if (HAL_TIM_PWM_Init(&m->pwm) != HAL_OK) goto failed;
    oc.OCMode = TIM_OCMODE_PWM1;
    oc.Pulse = 0;
    oc.OCPolarity = TIM_OCPOLARITY_HIGH;
    oc.OCFastMode = TIM_OCFAST_DISABLE;
    if (HAL_TIM_PWM_ConfigChannel(&m->pwm, &oc, TIM_CHANNEL_1) != HAL_OK)
        goto failed;
    if (HAL_TIM_PWM_Start(&m->pwm, TIM_CHANNEL_1) != HAL_OK) goto failed;
    gpio.Pin = GPIO_PIN_12;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Alternate = GPIO_AF2_TIM4;
    HAL_GPIO_Init(GPIOD, &gpio);
    m->ready = true;
    return true;
failed:
    tb_motor_disable(m);
    return false;
}

bool tb_motor_enable(tb_motor_t *m)
{
    if (m == NULL || !m->ready || m->enabled) {
        tb_motor_disable(m);
        return false;
    }
    tb_motor_disable(m);
    /* Logical enable only; do not raise STBY until a bounded run request. */
    m->enabled = true;
    return true;
}

bool tb_motor_run(tb_motor_t *m, tb_direction_t direction, uint16_t permille)
{
    if (m == NULL || !m->ready || !m->enabled || m->running ||
        (direction != TB_FORWARD && direction != TB_REVERSE) ||
        permille == 0 || permille > TB_MAX_PERMILLE) {
        tb_motor_disable(m);
        return false;
    }
    /* No live reversal. Previous output is disabled before any pin changes.
     * User must separately confirm rotor stopped before enabling again. */
    tb_motor_force_safe();
    HAL_GPIO_WritePin(GPIOD, direction == TB_FORWARD ? AIN1 : AIN2, GPIO_PIN_SET);
    TIM4->CCR1 = (TB_PWM_COUNTS * permille) / UINT32_C(1000);
    TIM4->EGR = TIM_EGR_UG; /* Load compare while STBY still LOW. */
    if (m->allow_output) HAL_GPIO_WritePin(GPIOD, STBY, GPIO_PIN_SET);
    m->running = true;
    return true;
}

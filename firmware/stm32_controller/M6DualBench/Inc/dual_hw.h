#ifndef M6_DUAL_HW_H
#define M6_DUAL_HW_H
#include "tb6612_motor.h"
#include "stm32_encoder.h"
typedef struct {
    TIM_HandleTypeDef pwm;
    bool ready, enabled, running, allow_output;
} dual_motor_t;
void dual_hw_force_safe(void);
void dual_motor_disable(dual_motor_t *m);
bool dual_motor_init(dual_motor_t *m, bool allow_output);
bool dual_motor_enable(dual_motor_t *m);
/* Electrical -1/0/+1, NOT calibrated wheel/chassis directions. */
bool dual_motor_run(dual_motor_t *m, int32_t a, int32_t b, uint16_t duty_a, uint16_t duty_b);
/* Proposed TIM3 PA6/PA7 AF2: physical header/loading still UNVERIFIED. */
se_error_t dual_encoder_b_init(stm32_encoder_t *e);
#endif

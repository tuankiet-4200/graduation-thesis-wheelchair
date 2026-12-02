#ifndef M6_TB6612_MOTOR_H
#define M6_TB6612_MOTOR_H
#include <stdbool.h>
#include <stdint.h>
#include "stm32f4xx_hal.h"

#define TB_PWM_HZ UINT32_C(20000)
#define TB_PWM_COUNTS UINT32_C(800)
#define TB_MAX_PERMILLE UINT16_C(200)
typedef enum { TB_FORWARD = 1, TB_REVERSE = 2 } tb_direction_t;
typedef struct {
    TIM_HandleTypeDef pwm;
    bool ready, enabled, running, allow_output;
} tb_motor_t;

/* One owner, main context only; one TIM4/PD12 channel. Pin map is a proposal
 * until the actual board headers are verified. false keeps STBY LOW even
 * during signal-only pulses. Never substitutes for a physical power check. */
bool tb_motor_init(tb_motor_t *m, bool allow_output);
bool tb_motor_enable(tb_motor_t *m);
bool tb_motor_run(tb_motor_t *m, tb_direction_t direction, uint16_t permille);
/* Both operations disarm. STBY is shared: motor B must remain disconnected. */
void tb_motor_stop(tb_motor_t *m);
void tb_motor_disable(tb_motor_t *m);
/* Bounded hardware writes, usable by fatal handlers without tick/HAL waits. */
void tb_motor_force_safe(void);
#endif

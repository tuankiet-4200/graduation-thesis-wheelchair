#ifndef WHEEL_SPEED_H
#define WHEEL_SPEED_H
#include "encoder_speed.h"
typedef struct { encoder_speed_config_t right_a, left_b; } wheel_speed_config_t;
typedef struct { encoder_speed_t right_a, left_b; } wheel_speed_t;
typedef struct { encoder_speed_result_t right_a, left_b; } wheel_speed_result_t;
wheel_speed_config_t wheel_speed_defaults(void);
bool wheel_speed_init(wheel_speed_t *w, const wheel_speed_config_t *config);
void wheel_speed_update(wheel_speed_t *w, const encoder_speed_sample_t *raw_a, const encoder_speed_sample_t *raw_b);
void wheel_speed_get(wheel_speed_t *w, uint32_t now, wheel_speed_result_t *out);
#endif

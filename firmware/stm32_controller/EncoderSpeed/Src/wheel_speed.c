#include "wheel_speed.h"
#include <stddef.h>
wheel_speed_config_t wheel_speed_defaults(void)
{
    wheel_speed_config_t c = {
        {1400,100,100,100,-1,0.043f}, {1400,100,100,100,1,0.043f}
    };
    return c;
}
bool wheel_speed_init(wheel_speed_t *w, const wheel_speed_config_t *c)
{
    if (w == NULL) return false;
    bool a = encoder_speed_init(&w->right_a, c != NULL ? &c->right_a : NULL);
    bool b = encoder_speed_init(&w->left_b, c != NULL ? &c->left_b : NULL);
    return a && b;
}
void wheel_speed_update(wheel_speed_t *w, const encoder_speed_sample_t *a, const encoder_speed_sample_t *b)
{
    if (w == NULL) return;
    (void)encoder_speed_update(&w->right_a, a);
    (void)encoder_speed_update(&w->left_b, b);
}
void wheel_speed_get(wheel_speed_t *w, uint32_t now, wheel_speed_result_t *out)
{
    if (w == NULL || out == NULL) return;
    encoder_speed_get(&w->right_a, now, &out->right_a);
    encoder_speed_get(&w->left_b, now, &out->left_b);
}

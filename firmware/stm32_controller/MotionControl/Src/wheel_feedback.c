#include "wheel_feedback.h"
#include <limits.h>
#include <stddef.h>

bool wheel_feedback_valid(const wheel_feedback_t *s)
{
    return s != NULL && s->acquisition_epoch != 0 &&
        s->right_a.valid == 1 && s->left_b.valid == 1 &&
        s->right_a.error == 0 && s->left_b.error == 0 &&
        s->right_a.faults == 0 && s->left_b.faults == 0 &&
        s->right_a.timestamp_ms == s->left_b.timestamp_ms &&
        s->right_a.sample_count == s->left_b.sample_count;
}
bool wheel_feedback_normalize(const encoder_speed_sample_t *a,
                              const encoder_speed_sample_t *b, uint32_t epoch,
                              wheel_feedback_t *out)
{
    if (out == NULL) return false;
    /* Copy inputs before clearing output, also supporting input/output alias. */
    wheel_feedback_t next = {0};
    if (a != NULL && b != NULL) next = (wheel_feedback_t){*a,*b,epoch};
    *out = (wheel_feedback_t){0};
    if (!wheel_feedback_valid(&next) || next.right_a.position == INT64_MIN ||
        next.right_a.delta == INT32_MIN) return false;
    next.right_a.position = -next.right_a.position;
    next.right_a.delta = -next.right_a.delta;
    *out = next;
    return true;
}

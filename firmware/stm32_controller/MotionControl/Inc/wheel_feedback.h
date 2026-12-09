#ifndef WHEEL_FEEDBACK_H
#define WHEEL_FEEDBACK_H
#include "encoder_speed.h"

/* Vehicle-normalized samples: RIGHT/A, LEFT/B; feed existing speed with sign+1.
 * Serialized owner; epoch must change on counter reset/reinit/sign changes.
 * Paired acquisition timestamps and IDs must match. No HAL or authorization. */
typedef struct {
    encoder_speed_sample_t right_a, left_b;
    uint32_t acquisition_epoch; /* Nonzero; not a geometry calibration claim. */
} wheel_feedback_t;
bool wheel_feedback_valid(const wheel_feedback_t *sample);
bool wheel_feedback_normalize(const encoder_speed_sample_t *raw_a,
                              const encoder_speed_sample_t *raw_b,
                              uint32_t acquisition_epoch,
                              wheel_feedback_t *normalized);
#endif

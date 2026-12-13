#ifndef HAND_MOUNTING_H
#define HAND_MOUNTING_H
#include "hand_gesture.h"

/* Final back-of-hand mounting V2, measured 2026-12-13.
 * Hand frame preserves the established roll-/pitch- command convention.
 * R = [0 -1 0; -1 0 0; 0 0 -1], R^T R=I, det(R)=+1.
 * Apply exactly once to both vectors before HG calibration/attitude. Keep the
 * sensor driver/native diagnostics unchanged. Float negation avoids int16 limits.
 */
static inline void hg_final_mount_v2(hg_sample_t *sample)
{
    float ax=sample->accel_g[0],gx=sample->gyro_dps[0];
    sample->accel_g[0]=-sample->accel_g[1];
    sample->accel_g[1]=-ax;
    sample->accel_g[2]=-sample->accel_g[2];
    sample->gyro_dps[0]=-sample->gyro_dps[1];
    sample->gyro_dps[1]=-gx;
    sample->gyro_dps[2]=-sample->gyro_dps[2];
}
#endif

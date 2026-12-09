#ifndef WHEEL_ODOMETRY_H
#define WHEEL_ODOMETRY_H
#include "differential_drive.h"
#include "wheel_feedback.h"
typedef enum {
    ODOM_OK, ODOM_REFERENCE, ODOM_DUPLICATE, ODOM_NO_REFERENCE,
    ODOM_BAD_CONFIG, ODOM_BAD_SAMPLE, ODOM_STALE, ODOM_TIME_ORDER,
    ODOM_GAP, ODOM_DISCONTINUITY, ODOM_ARITHMETIC
} odom_reason_t;
typedef struct {
    dd_geometry_t geometry;
    uint32_t max_gap_ms, stale_ms; /* Nonzero, <2^31; defaults100/20ms. */
} wheel_odometry_config_t;
typedef struct {
    double delta_right_m, delta_left_m, delta_center_m, delta_heading_rad;
    double center_signed_m, center_path_m, wheel_path_m, heading_rad;
    uint32_t timestamp_ms, sample_count, acquisition_epoch, reference_epoch;
    bool valid;
    odom_reason_t reason;
} odom_result_t;
/* Single serialized owner. Public storage for static allocation, not mutation.
 * Existing encoder_count handles raw rollover. Samples must be consecutive
 * (ID+1 modulo32), position delta must match acquisition delta, epoch immutable.
 * No-reference needs explicit reset; errors latch until fresh explicit reset.
 * Updates/get never grant motion permission or reset underlying counters. */
typedef struct {
    wheel_odometry_config_t config;
    wheel_feedback_t previous;
    odom_result_t result;
    double scale_right, scale_left, inverse_track;
    uint32_t last_now;
    bool configured, referenced;
} wheel_odometry_t;
wheel_odometry_config_t wheel_odometry_defaults(const dd_geometry_t *g);
bool wheel_odometry_init(wheel_odometry_t *o, const wheel_odometry_config_t *config);
bool wheel_odometry_reset(wheel_odometry_t *o, const wheel_feedback_t *reference,
                          uint32_t now_ms);
odom_reason_t wheel_odometry_update(wheel_odometry_t *o,
                                    const wheel_feedback_t *sample, uint32_t now_ms);
/* Copy of last update; caller must update with now_ms for current freshness. */
bool wheel_odometry_get(const wheel_odometry_t *o, odom_result_t *out);
#endif

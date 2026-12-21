#ifndef HAND_GESTURE_H
#define HAND_GESTURE_H
#include <stdbool.h>
#include <stdint.h>

/* LOG ONLY: no protocol IDs, commands, ARM or motion interface. Single owner. */
typedef enum { HG_INVALID, HG_AMBIGUOUS, HG_NEUTRAL, HG_FORWARD, HG_BACKWARD,
               HG_LEFT, HG_RIGHT } hg_state_t;
typedef enum { HG_CAL_REQUIRED, HG_CALIBRATING, HG_CAL_MOTION, HG_CAL_TIMEOUT,
               HG_IO, HG_STALE, HG_TIME, HG_NONFINITE, HG_ACCEL, HG_FAST_MOTION,
               HG_POSE, HG_MAPPING, HG_DWELL, HG_DIAGONAL, HG_OK, HG_CAL_SETTLING } hg_reason_t;
typedef enum { HG_CAL_GYRO, HG_CAL_ACCEL_VARIATION, HG_CAL_INVALID_ACCEL,
               HG_CAL_OTHER, HG_CAL_CAUSES } hg_cal_cause_t;
typedef struct {
    float enter_deg, neutral_deg, filter_tau_ms;
    float backward_enter_deg; /* 0 inherits enter_deg for retained profiles. */
    uint32_t dwell_ms, stale_ms;
    uint32_t neutral_dwell_ms; /* 0 inherits dwell_ms for retained profiles. */
    unsigned forward_axis; /* 0 = relative pitch, 1 = relative roll; other = left. */
    int forward_sign, left_sign; /* +/-1, must be established on real mounting. */
    bool mapping_verified;
    uint32_t cal_settle_ms, cal_window_ms, cal_deadline_ms;
    float cal_spread_deg, cal_rms_deg, cal_mean_gyro_dps, cal_gyro_excursion_deg;
} hg_config_t;
typedef struct { float accel_g[3], gyro_dps[3]; bool valid; } hg_sample_t;
typedef struct {
    hg_config_t config;
    hg_state_t state, pending;
    hg_reason_t reason;
    bool initialized, calibrated, calibrating, have_sample, filtered, need_neutral;
    uint32_t last_sample_ms, cal_started_ms, pending_since_ms, cal_count;
    uint32_t cal_window_started_ms, cal_restarts;
    uint32_t cal_rejects[HG_CAL_CAUSES]; /* Saturating, per explicit attempt.
                                        * Includes window resets/terminal faults. */
    float reference_pitch_deg, reference_roll_deg, pitch_deg, roll_deg;
    float filtered_g[3], previous_g[3], cal_sum[3], cal_min[3], cal_max[3];
    float cal_integral[3], cal_integral_min[3], cal_integral_max[3], cal_previous_gyro[3];
    float cal_spread_deg, cal_rms_deg, cal_mean_gyro_dps, cal_gyro_excursion_deg;
} hand_gesture_t;

hg_config_t hg_default_config(void);
bool hg_init(hand_gesture_t *g, hg_config_t config);
/* Explicit startup/recalibration request; only the sampling-task owner calls.
 * Does not authorize anything. Unstable pose discards the current window within
 * the fixed attempt deadline (default 3s). Terminal failure is NOT retried. */
bool hg_begin_calibration(hand_gesture_t *g, uint32_t now_ms);
/* Invalidates immediately; retains an established reference, requires neutral
 * dwell before any direction can reappear. I/O also rejects an active cal. */
void hg_invalidate(hand_gesture_t *g, hg_reason_t reason);
void hg_poll(hand_gesture_t *g, uint32_t now_ms);
/* Acquisition time and service time use monotonic wrapping uint32 milliseconds.
 * Duplicate, reverse, future, stale or gapped samples cannot extend dwell. */
hg_state_t hg_update(hand_gesture_t *g, const hg_sample_t *sample,
                     uint32_t acquired_ms, uint32_t now_ms);
const char *hg_state_name(hg_state_t state);
const char *hg_reason_name(hg_reason_t reason);
#endif

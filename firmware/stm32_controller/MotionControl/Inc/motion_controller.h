#ifndef MOTION_CONTROLLER_H
#define MOTION_CONTROLLER_H
#include "wheel_odometry.h"
typedef enum {
    MOTION_DISABLED, MOTION_ARMED_IDLE, MOTION_FORWARD, MOTION_BACKWARD,
    MOTION_TURN_LEFT, MOTION_TURN_RIGHT, MOTION_STOPPING, MOTION_FAULT
} motion_state_t;
typedef enum {
    MOTION_REASON_NONE, MOTION_REASON_ARMED, MOTION_REASON_STARTED,
    MOTION_REASON_STOPPED, MOTION_REASON_COMPLETED, MOTION_REASON_TIMEOUT,
    MOTION_REASON_AUTH_LOST, MOTION_REASON_FEEDBACK, MOTION_REASON_ODOMETRY,
    MOTION_REASON_PIVOT_INCOMPLETE, MOTION_REASON_SETTLE_TIMEOUT,
    MOTION_REASON_BAD_REQUEST, MOTION_REASON_BAD_CONFIG, MOTION_REASON_CLOCK,
    MOTION_REASON_EXTERNAL_FAULT, MOTION_REASON_SEQUENCE
} motion_reason_t;
typedef struct {
    wheel_odometry_config_t odometry;
    float nominal_rpm, stationary_rpm_max; /* default30 /0; allowed20..30 RPM. */
    double minimum_pivot_fraction; /* (0,1], default0.5 of EACH ideal wheel travel. */
    uint32_t max_run_ms, max_authorization_ms, stationary_ms, settle_timeout_ms;
    uint32_t feedback_age_ms, max_step_gap_ms;
    bool bounded_demo; /* Explicit B-Lite opt-in; default strict4s/5s remains. */
} motion_config_t;
typedef struct {
    wheel_feedback_t feedback; /* Already normalized exactly once. */
    encoder_speed_result_t right_speed, left_speed; /* Existing estimator sign+1. */
    uint32_t now_ms, authorization_generation, authorization_deadline_ms;
    bool authorized, stop;
    bool hand_live; /* Adapter-only current HAND authority, never transport input. */
    uint32_t external_fault; /* Future monitor/adapter restriction, 0 means absent. */
} motion_inputs_t;
typedef struct { motion_intent_t intent; uint32_t request_id, duration_ms; } motion_request_t;
typedef struct {
    motion_state_t state;
    motion_reason_t reason, pending_result;
    dd_targets_t targets;
    bool drive_permit, require_pi_stop, turn_crossed, final_heading_valid;
    uint32_t run_generation, request_id, stationary_ms, external_fault;
    double relative_heading_rad, progress_rad, peak_progress_rad;
    double crossing_relative_heading_rad, final_relative_heading_rad, overshoot_rad;
} motion_output_t;
/* Serialized single-owner portable supervisor. Owns measured odometry, NOT PI,
 * hardware, transport, Grant/Epoch or physical geometry verification.
 * All durations/elapsed intervals <2^31ms. Owner must step frequently; absence
 * of CPU calls is NOT a physical watchdog. Active step gap>50ms defaults faults.
 * Disabled first valid sample establishes initial reference only. No active
 * automatic re-reference. Fault reset is explicit and re-references stationary
 * counts; it preserves consumed request/authorization watermarks.
 * PI adapter contract: off synchronously on external STOP/revoke FIRST. Start
 * generation edge -> reset/enable both PIs once; no permit -> off+stop both;
 * recheck current restrictive inputs immediately before paired apply. */
typedef struct {
    motion_config_t config;
    wheel_odometry_t odometry;
    motion_output_t output;
    wheel_feedback_t stationary_previous;
    int64_t start_right_count, start_left_count;
    double start_heading, pivot_minimum_m;
    uint32_t last_now, start_ms, duration_ms, stop_ms, stationary_since;
    uint32_t authorization_generation, authorization_deadline;
    uint32_t last_request, last_authorization;
    int32_t turn_sign;
    bool configured, have_time, stationary_candidate, have_stationary_sample;
    bool have_request, have_authorization;
    bool normal_duration_end; /* Set only by bounded-start API after full validation. */
    bool continuous_hand; /* Only explicit HAND F/B API; no periodic re-START. */
} motion_t;
motion_config_t motion_defaults(const dd_geometry_t *geometry);
bool motion_init(motion_t *m, const motion_config_t *config);
bool motion_arm(motion_t *m, const motion_inputs_t *in);
bool motion_start(motion_t *m, const motion_request_t *request, const motion_inputs_t *in);
/* Explicit demo policy: duration expiry is terminal only after normal off/settle.
 * Requires bounded_demo config; does not clear/preempt real faults or reauthorize.
 * Legacy motion_start remains strict, including failed90-degree turn timeouts. */
bool motion_start_bounded(motion_t *m, const motion_request_t *request, const motion_inputs_t *in);
bool motion_start_hand_continuous(motion_t *m,const motion_request_t *request,const motion_inputs_t *in);
void motion_stop(motion_t *m, uint32_t now_ms);
void motion_fault(motion_t *m, uint32_t fault_code);
void motion_step(motion_t *m, const motion_inputs_t *in, motion_output_t *out);
bool motion_reset_fault(motion_t *m, const motion_inputs_t *in);
bool motion_get(const motion_t *m, motion_output_t *out);
#endif

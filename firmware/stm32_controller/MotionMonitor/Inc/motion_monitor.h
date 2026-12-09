#ifndef MOTION_MONITOR_H
#define MOTION_MONITOR_H
#include <stdbool.h>
#include <stdint.h>

#define MM_WHEEL_A 1u /* right; inputs already vehicle-normalized */
#define MM_WHEEL_B 2u /* left */
#define MM_BOTH 3u
#define MM_TARGET_MIN_RPM 20.0f
#define MM_TARGET_MAX_RPM 30.0f

typedef enum { MM_INACTIVE, MM_STARTUP, MM_RUNNING, MM_FAULT_LATCHED } mm_state_t;
typedef enum {
    MM_NONE, MM_STARTUP_FAILURE, MM_RUNNING_NO_MOTION,
    MM_SPEED_MISMATCH, MM_WRONG_DIRECTION
} mm_reason_t;
/* BAD_* restrictions go to existing owner validity/config/time fault paths;
 * they are not additional motion-detector reasons or independent authority. */
typedef enum { MM_OK, MM_BAD_INPUT, MM_BAD_TIME, MM_BAD_CONFIG } mm_status_t;
typedef struct {
    float startup_rpm, running_min_rpm, mismatch_rpm, wrong_rpm;
    uint32_t period_ms, startup_timeout_ms, startup_confirm_ms;
    uint32_t startup_confirm_counts, running_persist_ms;
    uint32_t mismatch_grace_ms, mismatch_persist_ms;
    uint32_t wrong_persist_ms, wrong_counts, recovery_stationary_ms;
    uint32_t feedback_age_ms, max_service_gap_ms;
} mm_config_t;
typedef struct {
    uint32_t now_ms, run_generation, acquisition_epoch;
    uint32_t sample_id[2], sample_ms[2];
    int64_t position[2];
    float target_rpm[2], measured_rpm[2];
    /* Existing owner's fresh zero-motion dwell, NOT a new monitor timer.
     * Owner must prove zero count delta as well as zero estimated RPM. */
    uint32_t owner_stationary_ms;
    bool drive_permit, upstream_feedback_ok;
} mm_input_t;
typedef struct {
    mm_state_t state;
    mm_reason_t reason;
    mm_status_t status;
    uint32_t wheel_mask, confirmed_mask, trip_ms, start_ms;
    float directional_rpm[2], mismatch_rpm;
    uint32_t bad_span_ms[2];
    bool inhibit; /* Restriction only: false NEVER grants a drive permit. */
} mm_output_t;
typedef struct {
    int64_t startup_position, wrong_position;
    uint32_t startup_since, low_since, wrong_since, confirmed_ms;
    bool startup_candidate, low_candidate, wrong_candidate;
} mm_wheel_t;
/* Serialized single owner; no ISR/SWD synchronization, HAL, outputs or allocation.
 * All serviced time intervals <2^31ms. Caller supplies upstream normalized,
 * paired, validated acquisition/speed results; nominal service20ms, max50ms.
 * Call on STOP/revoke/completion with permit=false BEFORE motion checks/output.
 * Config and targets immutable during a generation. Zero target excludes a wheel;
 * nonzero magnitudes20..30RPM only. Target/command refresh is not a new begin.
 * mm_update evaluates actual timestamps at each call (no assumed fixed dt).
 * Exact duplicates earn no dwell; wall-clock startup timeout still expires.
 * First fault/rejection latches; disarm never clears it. */
typedef struct {
    mm_config_t config;
    mm_input_t previous;
    mm_output_t output;
    mm_wheel_t wheel[2];
    uint32_t last_now, last_generation, mismatch_since;
    bool configured, have_previous, have_generation, mismatch_candidate;
    bool recovery_ready;
} mm_t;

mm_config_t mm_defaults(void);
bool mm_init(mm_t *m, const mm_config_t *config);
bool mm_begin(mm_t *m, const mm_input_t *in);
mm_status_t mm_update(mm_t *m, const mm_input_t *in, mm_output_t *out);
void mm_disarm(mm_t *m);
/* Call immediately after a current off-state update. Owner approval attests
 * output/PI off, authority revoked, stationary dwell valid and no other faults.
 * Clear cannot rearm; a new owner-approved generation/ARM+START is required. */
bool mm_clear_fault(mm_t *m, bool owner_recovery_approved);
bool mm_get(const mm_t *m, mm_output_t *out);
#endif

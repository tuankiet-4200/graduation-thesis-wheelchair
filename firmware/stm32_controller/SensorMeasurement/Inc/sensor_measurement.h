#ifndef SENSOR_MEASUREMENT_H
#define SENSOR_MEASUREMENT_H

#include <stdbool.h>
#include <stdint.h>

/* Native C interface, not a wire format. IDs are opaque, including zero.
 * VALID means the provider certified the measurement, not obstacle clearance.
 * No sensor-specific range or distance sentinel is assumed (even 0 is data). */
typedef enum { SM_MEAS_UNKNOWN, SM_MEAS_VALID, SM_MEAS_INVALID } sm_measurement_status_t;
typedef struct {
    uint8_t sensor_id;
    uint32_t distance_mm, sample_id, acquired_ms;
    sm_measurement_status_t status;
    uint32_t error; /* Provider diagnostic; VALID requires zero. */
} sm_measurement_t;
typedef struct {
    uint8_t sensor_id;
    uint32_t stale_ms; /* Required: 0 < stale_ms < 2^31; no default. */
} sm_config_t;
typedef enum {
    SM_NOT_INITIALIZED, SM_OK, SM_BAD_CONFIG, SM_BAD_INPUT, SM_BAD_TIME,
    SM_DUPLICATE, SM_OUT_OF_ORDER, SM_TIMESTAMP_ORDER,
    SM_INVALID_SAMPLE, SM_STALE_SAMPLE
} sm_status_t;
typedef enum {
    SM_EVENT_NONE, SM_EVENT_VALID_SAMPLE, SM_EVENT_INVALID_SAMPLE,
    SM_EVENT_STALE_SAMPLE, SM_EVENT_READ_ERROR, SM_EVENT_INPUT_ERROR
} sm_event_t;
typedef enum {
    SM_NOT_READY, SM_VALID, SM_INVALID, SM_STALE, SM_READ_ERROR,
    SM_INPUT_ERROR, SM_TIME_ERROR
} sm_state_t;
typedef struct {
    sm_state_t state;
    sm_event_t latest_event;
    sm_status_t last_submission;
    uint32_t event_ms, error, good_age_ms;
    bool configured, clock_valid, have_good, good_fresh, valid;
    /* Historical only unless valid=true. Invalid/error/stale input never
     * replaces this record. good_fresh alone is NOT current validity. */
    sm_measurement_t last_good;
} sm_result_t;

/* Static caller-owned storage; zero-init before use or call sm_init first.
 * Single serialized owner; no ISR synchronization, allocation, HAL or authority.
 * Do not mutate fields/config after init. One context per sensor/stream.
 *
 * All calls use one millisecond clock. Between calls, elapsed must be <2^31;
 * acquisition-to-submission age must also be <2^31 (future/ambiguous rejected).
 * Ordered sample IDs advance by 1..2^31-1, modulo 2^32. Acquisition timestamps
 * may be equal (ms resolution), otherwise must advance by <2^31. Invalid and
 * stale measurements advance ordering watermarks, never last_good. Read errors
 * have NO sample ID/acquisition: use sm_read_error, not a fabricated sample.
 * Well-formed duplicate/reordered samples are ignored except diagnostics/aging;
 * they cannot clear a previous error. Malformed inputs fail current validity.
 * Bad clock order latches until explicit sm_init. Reset/restart of a sensor's
 * counter needs explicit sm_init too; all history is then discarded.
 * Service at least once per half-clock range even during long outages. */
typedef struct {
    sm_config_t config;
    sm_measurement_t good;
    sm_status_t init_status, last_submission;
    sm_event_t latest_event;
    uint32_t last_now, last_id, last_acquired_ms;
    uint32_t good_age_ms, event_ms, error;
    bool configured, have_time, have_order, have_good, time_fault;
} sm_t;

bool sm_init(sm_t *s, const sm_config_t *config);
sm_status_t sm_update(sm_t *s, const sm_measurement_t *sample, uint32_t now_ms);
/* SM_OK here means the failed read was recorded, NOT that distance is valid.
 * The error must be nonzero; no acquisition/sequence watermark is changed. */
sm_status_t sm_read_error(sm_t *s, uint32_t error, uint32_t now_ms);
/* Ages state even without incoming data. Age saturates at UINT32_MAX, so long
 * serviced outages/full clock wraps cannot resurrect an old good sample.
 * Stale at age >= stale_ms. No-good always reports NOT_READY, with event/error
 * diagnostics distinguishing initial, invalid, read-error and stale arrivals.
 * With history, latest failure takes precedence over STALE; inspect good_fresh.
 * NULL out is rejected without modifying the context. NULL s clears out. */
sm_status_t sm_get(sm_t *s, uint32_t now_ms, sm_result_t *out);

#endif

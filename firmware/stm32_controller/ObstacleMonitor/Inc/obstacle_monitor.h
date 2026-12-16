#ifndef OBSTACLE_MONITOR_H
#define OBSTACLE_MONITOR_H
#include "sensor_measurement.h"
#include "differential_drive.h"

#define OM_FRONT 0u
#define OM_REAR 1u
#define OM_SOURCE_FRONT UINT32_C(1)
#define OM_SOURCE_REAR UINT32_C(2)
#define OM_SOURCE_GLOBAL UINT32_C(4)
#define OM_INHIBIT_FORWARD UINT32_C(1)
#define OM_INHIBIT_BACKWARD UINT32_C(2)
#define OM_INHIBIT_LEFT UINT32_C(4)
#define OM_INHIBIT_RIGHT UINT32_C(8)
#define OM_INHIBIT_PIVOT UINT32_C(12)
#define OM_INHIBIT_ALL UINT32_C(15)

#define OM_R_NO_SAMPLE UINT32_C(1)
#define OM_R_BLOCKED UINT32_C(2)
#define OM_R_CLEAR_PENDING UINT32_C(4)
#define OM_R_INVALID UINT32_C(8)
#define OM_R_READ_ERROR UINT32_C(16)
#define OM_R_STALE UINT32_C(32)
#define OM_R_STREAM_RESET UINT32_C(64)
#define OM_R_CONTINUITY UINT32_C(128)
#define OM_R_BAD_INPUT UINT32_C(256)
#define OM_R_BAD_TIME UINT32_C(512)
#define OM_R_SERVICE_GAP UINT32_C(1024)
#define OM_R_BAD_CONFIG UINT32_C(2048)
#define OM_R_CONTEXT UINT32_C(4096)
#define OM_R_COVERAGE UINT32_C(8192)
#define OM_R_ID_EXHAUSTED UINT32_C(16384)
#define OM_R_BARRIER_EXPIRED UINT32_C(32768)

typedef enum { OM_CLEAR, OM_BLOCKED, OM_UNKNOWN, OM_SENSOR_FAULT } om_state_t;
typedef enum {
    OM_OK, OM_NOT_INITIALIZED, OM_BAD_CONFIG, OM_BAD_INPUT, OM_BAD_TIME,
    OM_RESTRICTED, OM_BACKLOG, OM_DUPLICATE, OM_OUT_OF_ORDER,
    OM_INVALID_SAMPLE, OM_STALE_SAMPLE, OM_ACK_REJECTED, OM_ID_EXHAUSTED
} om_status_t;
typedef struct {
    uint8_t sensor_id;
    uint32_t block_distance_mm, clear_distance_mm, stale_timeout_ms;
    uint32_t clear_confirmation_count;
} om_sensor_config_t;
typedef enum { OM_POLICY_FAIL_CLOSED = 0, OM_POLICY_DEMO_DEGRADED = 1 } om_policy_t;
typedef struct {
    om_sensor_config_t sensor[2];
    uint32_t max_service_gap_ms;
    bool pivot_coverage_verified; /* Historical field; not a permit in directional policy. */
    om_policy_t availability_policy; /* Explicit at init, never selected on failure. */
} om_config_t;
typedef enum {
    OM_EVENT_NONE, OM_EVENT_MEASUREMENT, OM_EVENT_READ_ERROR,
    OM_EVENT_STREAM_RESET, OM_EVENT_CONTINUITY_LOST
} om_event_type_t;
typedef struct {
    om_event_type_t type;
    uint8_t sensor_id; /* Routing; must match measurement.sensor_id. */
    sm_measurement_t measurement;
    uint32_t error, continuity_mask;
    bool owner_recovery_approved; /* Required on STREAM_RESET. */
} om_event_t;
typedef struct {
    motion_intent_t intent; /* Last active direction also during STOPPING. */
    bool motion_possible; /* False only after owner's qualified off/stationary. */
} om_motion_context_t;
typedef struct {
    uint32_t now_ms;
    om_event_t event;
    om_motion_context_t motion;
} om_input_t;
typedef struct {
    om_state_t state;
    uint32_t reasons, clear_count, barrier_ms;
    bool barrier_active;
    sm_result_t measurement; /* Diagnostic/history, NOT clearance. */
} om_sensor_output_t;
typedef struct {
    om_sensor_output_t sensor[2];
    uint64_t context_generation;
    uint32_t evaluation_id, evaluated_at_ms, stop_id;
    uint32_t policy_inhibit_mask, inhibit_mask, incident_reasons, stop_reasons;
    om_status_t status;
    bool stop_required;
} om_output_t;
typedef struct {
    uint64_t context_generation;
    uint32_t stop_id, evaluation_id, verified_at_ms;
    bool output_safe_off, pi_safe_off, authority_revoked;
    bool stationary_qualified, no_motion_active, no_motion_queued;
} om_stop_proof_t;

/* Static storage only. Fields below are private to this implementation; caller
 * must not mutate/copy a live context. Core storage is accessed only via sm_*.
 * Integrity guards detect ordinary structural inconsistency, not arbitrary
 * memory corruption. Valid pointers/storage remain a C caller requirement. */
typedef struct {
    om_sensor_output_t output;
    uint32_t barrier_age_ms, latched_reasons;
    bool expired;
} om_sensor_storage_t;
typedef struct {
    uint32_t guard;
    om_config_t config;
    sm_t core[2];
    om_sensor_storage_t source[2];
    om_output_t output;
    om_motion_context_t last_motion;
    uint32_t last_now_ms;
    bool configured, clock_valid, off_evaluation;
} om_t;

/* Revision 3 directional policy. Serialized owner, no authority/output/transport/synchronization.
 * No operating defaults. Owner supplies a unique nonzero generation from a
 * ledger OUTSIDE om_t, also across failed/repeated init. Init/reinit requires
 * output/PI off, authority revoked, stationary and old proof channels retired.
 * All clock/service/acquisition intervals <2^31ms. Periodic NONE is required;
 * absence of CPU calls is not a watchdog. Provider preserves FIFO, timestamps,
 * READ_ERROR/RESET, and hands off sticky continuity loss before more samples.
 * STREAM_RESET is explicit owner-approved recovery, not a fabricated sample.
 * Update requires out; on any API failure caller must honor returned restriction
 * or force safe-off if no usable output. get is a snapshot, never a permit.
 * ACK immediately follows a fresh off-state update at the SAME decision time;
 * no intervening owner change. It neither ages nor increments evaluation ID. */
bool om_init(om_t *m, const om_config_t *config, uint32_t now_ms, uint64_t context_generation);
om_status_t om_update(om_t *m, const om_input_t *input, om_output_t *out);
bool om_get(const om_t *m, om_output_t *out);
bool om_ack_stopped(om_t *m, const om_stop_proof_t *proof, uint32_t now_ms, om_output_t *out);
#endif

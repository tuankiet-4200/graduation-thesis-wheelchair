#ifndef HAND_CONTROL_INPUT_H
#define HAND_CONTROL_INPUT_H
#include "hand_gesture.h"
#include "hand_policy.h"

/* Local typed mailbox, NOT a protocol/observation packet. Sampling task is the
 * sole classifier owner; policy task receives a synchronized value copy. */
typedef struct {
    hg_state_t state;
    uint32_t acquired_ms, stale_ms;
    bool ready, have_sample;
    bool transitioning; /* Calibrated AMBIGUOUS only; no movement eligibility. */
    bool raw_valid; /* Physical validity, independent of old Neutral. */
    bool reference_valid; /* Restored/calibrated reference, even when not ready/Neutral. */
    uint32_t calibration_generation;
    uint8_t calibration_result;
} hc_snapshot_t;
/* ICR owner -> existing IMU logger, one synchronized latest-value diagnostic.
 * debounced uses MB_*; reason uses ICR_H_*. Never used for authorization. */
typedef struct {
    uint32_t at_ms, intent;
    uint8_t debounced, reason;
    bool raw_high, qualified;
} hc_icr_diag_t;
bool hc_icr_diag_read(hc_icr_diag_t *out);
/* Logical operator signals; the optional GPIO27 binding maps one physical
 * button by phase. Gesture quality alone never creates authorization. */
typedef struct { bool enable, arm, stop; } hc_operator_t;
typedef struct {
    uint32_t generation, after_ms, last_sample_ms;
    uint32_t accepted, rejected, waiting;
    bool have_grant, have_sample, neutral_seen;
} hand_control_input_t;

hc_snapshot_t hc_capture(const hand_gesture_t *gesture, bool have_sample,
                         uint32_t acquired_ms);
/* Call immediately AFTER each accepted hp_grant, using the owner clock now.
 * Strictly later acquisition required: cross-task same-ms order is unknown. */
void hc_after_grant(hand_control_input_t *input, const hand_policy_t *hand,
                    uint32_t now);
/* One policy owner. Call even when mailbox is unavailable so stale/lost input
 * cannot sustain a direction. Freshness uses acquisition time, never peek time. */
void hc_step(hand_control_input_t *input, hand_policy_t *hand,
             const hc_snapshot_t *sample, hc_operator_t operator_input, uint32_t now);
/* ESP-IDF sampling-task mailbox; nonblocking peek, no sensor access here. */
bool mpu6050_control_read(hc_snapshot_t *out);
enum {HC_CAL_NONE,HC_CAL_PREPARE,HC_CAL_FINISH,HC_CAL_CANCEL};
void mpu6050_calibration_control(uint32_t generation,uint8_t action,bool permitted,uint32_t started,uint32_t now);
#endif

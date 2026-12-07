#ifndef ENCODER_SPEED_H
#define ENCODER_SPEED_H
#include <stdbool.h>
#include <stdint.h>

#define ES_CAPACITY 128u
#define ES_MAX_WINDOW_MS 1000u
typedef enum {
    ES_UNINITIALIZED, ES_WARMUP, ES_VALID, ES_BAD_CONFIG, ES_BAD_SAMPLE,
    ES_TIME_ORDER, ES_GAP, ES_STALE, ES_ARITHMETIC, ES_HISTORY_LIMIT
} encoder_speed_status_t;
typedef struct {
    uint32_t cpr, window_ms, max_gap_ms, stale_ms;
    int32_t direction_sign;
    float diameter_m;
} encoder_speed_config_t;
/* Validated cumulative position from encoder_count, NOT a raw timer counter.
 * delta/sample_count are diagnostic; window math uses position/timestamp only.
 * Caller must serialize update/get/reset; no IRQ/SWD synchronization here. */
typedef struct {
    int64_t position;
    int32_t delta;
    uint32_t timestamp_ms, sample_count, valid, error, faults;
} encoder_speed_sample_t;
typedef struct {
    int64_t delta_counts; /* Vehicle-normalized, exact when valid. */
    float rpm, linear_mps; /* NaN when invalid; test valid BEFORE use. */
    uint32_t timestamp_ms, interval_ms, sample_count, valid, fresh, status, age_ms;
    uint32_t reserved; /* Zero; explicit 48-byte snapshot representation. */
} encoder_speed_result_t;
typedef struct { int64_t position; uint32_t timestamp_ms; } encoder_speed_point_t;
typedef struct {
    encoder_speed_config_t config;
    encoder_speed_point_t history[ES_CAPACITY];
    encoder_speed_result_t result;
    uint32_t next, used, last_ms;
    bool configured, have_time, have_sample;
} encoder_speed_t;

bool encoder_speed_init(encoder_speed_t *e, const encoder_speed_config_t *config);
void encoder_speed_reset(encoder_speed_t *e); /* Retain config; discard all history. */
encoder_speed_status_t encoder_speed_update(encoder_speed_t *e, const encoder_speed_sample_t *sample);
/* Also expires history when stale. now must share the sample clock. */
void encoder_speed_get(encoder_speed_t *e, uint32_t now, encoder_speed_result_t *out);
#endif

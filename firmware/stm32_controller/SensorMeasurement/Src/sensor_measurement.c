#include "sensor_measurement.h"
#include <limits.h>
#include <stddef.h>

#define SM_HALF UINT32_C(0x80000000)

bool sm_init(sm_t *s, const sm_config_t *config)
{
    if (s == NULL) return false;
    sm_config_t copy = {0};
    bool ok = config != NULL && config->stale_ms != 0 && config->stale_ms < SM_HALF;
    if (ok) copy = *config; /* Support reinitialization with &s->config. */
    *s = (sm_t){0};
    s->config = copy;
    s->configured = ok;
    s->init_status = ok ? SM_OK : SM_BAD_CONFIG;
    s->last_submission = s->init_status;
    return ok;
}

static sm_status_t advance(sm_t *s, uint32_t now)
{
    if (!s->configured) return s->init_status;
    if (s->time_fault) return SM_BAD_TIME;
    if (s->have_time) {
        uint32_t dt = now - s->last_now;
        if (dt >= SM_HALF) { s->time_fault = true; return SM_BAD_TIME; }
        if (s->have_good) {
            s->good_age_ms = dt > UINT32_MAX - s->good_age_ms ? UINT32_MAX : s->good_age_ms + dt;
        }
    }
    s->last_now = now;
    s->have_time = true;
    return SM_OK;
}

static sm_status_t input_error(sm_t *s, sm_status_t status, uint32_t now)
{
    s->latest_event = SM_EVENT_INPUT_ERROR;
    s->event_ms = now;
    s->error = 0; /* No invented provider error code. See last_submission. */
    s->last_submission = status;
    return status;
}

sm_status_t sm_update(sm_t *s, const sm_measurement_t *sample, uint32_t now)
{
    if (s == NULL) return SM_BAD_INPUT;
    sm_measurement_t next = {0};
    bool present = sample != NULL;
    if (present) next = *sample; /* Copy before aging; permits &s->good input. */
    sm_status_t status = advance(s, now);
    if (status != SM_OK) { s->last_submission = status; return status; }
    if (!present || next.sensor_id != s->config.sensor_id ||
        (next.status != SM_MEAS_VALID && next.status != SM_MEAS_INVALID) ||
        (next.status == SM_MEAS_VALID && next.error != 0))
        return input_error(s, SM_BAD_INPUT, now);
    if (s->have_order) {
        uint32_t d = next.sample_id - s->last_id;
        if (d == 0) { s->last_submission = SM_DUPLICATE; return SM_DUPLICATE; }
        if (d >= SM_HALF) { s->last_submission = SM_OUT_OF_ORDER; return SM_OUT_OF_ORDER; }
    }
    uint32_t age = now - next.acquired_ms;
    if (age >= SM_HALF || (s->have_order && (uint32_t)(next.acquired_ms - s->last_acquired_ms) >= SM_HALF))
        return input_error(s, SM_TIMESTAMP_ORDER, now);
    s->have_order = true;
    s->last_id = next.sample_id;
    s->last_acquired_ms = next.acquired_ms;
    s->event_ms = now;
    s->error = next.error;
    if (next.status == SM_MEAS_INVALID) {
        s->latest_event = SM_EVENT_INVALID_SAMPLE;
        status = SM_INVALID_SAMPLE;
    } else if (age >= s->config.stale_ms) {
        s->latest_event = SM_EVENT_STALE_SAMPLE;
        status = SM_STALE_SAMPLE;
    } else {
        s->good = next;
        s->have_good = true;
        s->good_age_ms = age;
        s->latest_event = SM_EVENT_VALID_SAMPLE;
        status = SM_OK;
    }
    s->last_submission = status;
    return status;
}

sm_status_t sm_read_error(sm_t *s, uint32_t error, uint32_t now)
{
    if (s == NULL) return SM_BAD_INPUT;
    sm_status_t status = advance(s, now);
    if (status != SM_OK) { s->last_submission = status; return status; }
    if (error == 0) return input_error(s, SM_BAD_INPUT, now);
    s->latest_event = SM_EVENT_READ_ERROR;
    s->event_ms = now;
    s->error = error;
    s->last_submission = SM_OK; /* Successfully recorded a failed read. */
    return SM_OK;
}

sm_status_t sm_get(sm_t *s, uint32_t now, sm_result_t *out)
{
    if (out == NULL) return SM_BAD_INPUT;
    *out = (sm_result_t){0};
    out->state = SM_NOT_READY;
    out->good_age_ms = UINT32_MAX;
    if (s == NULL) return SM_BAD_INPUT;
    sm_status_t status = advance(s, now);
    out->configured = s->configured;
    out->clock_valid = s->configured && !s->time_fault;
    out->latest_event = s->latest_event;
    out->last_submission = s->last_submission;
    out->event_ms = s->event_ms;
    out->error = s->error;
    out->have_good = s->have_good;
    if (!s->have_good) return status;
    out->last_good = s->good;
    out->good_age_ms = s->good_age_ms;
    out->good_fresh = out->clock_valid && s->good_age_ms < s->config.stale_ms;
    if (status != SM_OK) out->state = SM_TIME_ERROR;
    else if (s->latest_event == SM_EVENT_INPUT_ERROR) out->state = SM_INPUT_ERROR;
    else if (s->latest_event == SM_EVENT_READ_ERROR) out->state = SM_READ_ERROR;
    else if (s->latest_event == SM_EVENT_INVALID_SAMPLE) out->state = SM_INVALID;
    else if (s->latest_event == SM_EVENT_STALE_SAMPLE || !out->good_fresh) out->state = SM_STALE;
    else out->state = SM_VALID;
    out->valid = out->state == SM_VALID;
    return status;
}

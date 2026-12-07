#include "encoder_speed.h"
#include <limits.h>
#include <math.h>
#include <stddef.h>

#define ES_PI 3.14159265358979323846f
#define ES_HALF_TIME UINT32_C(0x80000000)
static void invalidate(encoder_speed_t *e, encoder_speed_status_t status, bool clear)
{
    e->result.rpm = NAN; e->result.linear_mps = NAN;
    e->result.valid = 0; e->result.interval_ms = 0; e->result.delta_counts = 0;
    e->result.status = (uint32_t)status;
    if (clear) { e->used = e->next = 0; e->have_time = false; }
}
static bool good_config(const encoder_speed_config_t *c)
{
    return c != NULL && c->cpr != 0 && c->window_ms != 0 && c->window_ms <= ES_MAX_WINDOW_MS &&
        c->max_gap_ms != 0 && c->max_gap_ms <= ES_MAX_WINDOW_MS &&
        c->stale_ms != 0 && c->stale_ms <= ES_MAX_WINDOW_MS &&
        (c->direction_sign == -1 || c->direction_sign == 1) &&
        isfinite(c->diameter_m) && c->diameter_m > 0.0f && isfinite(c->diameter_m * ES_PI);
}
bool encoder_speed_init(encoder_speed_t *e, const encoder_speed_config_t *config)
{
    if (e == NULL) return false;
    /* Permit reinitialization with &e->config. */
    encoder_speed_config_t copy = {0};
    bool ok = good_config(config);
    if (ok) copy = *config;
    *e = (encoder_speed_t){0}; e->config = copy; e->configured = ok;
    invalidate(e, ok ? ES_WARMUP : ES_BAD_CONFIG, true);
    return ok;
}
void encoder_speed_reset(encoder_speed_t *e)
{
    if (e == NULL) return;
    if (!e->configured) { (void)encoder_speed_init(e, NULL); return; }
    encoder_speed_config_t copy = e->config;
    (void)encoder_speed_init(e, &copy);
}
static void append(encoder_speed_t *e, const encoder_speed_sample_t *s)
{
    e->history[e->next] = (encoder_speed_point_t){s->position, s->timestamp_ms};
    e->next = (e->next + 1u) % ES_CAPACITY;
    if (e->used < ES_CAPACITY) ++e->used;
    e->last_ms = s->timestamp_ms; e->have_time = e->have_sample = true;
    e->result.timestamp_ms = s->timestamp_ms; e->result.sample_count = s->sample_count;
    e->result.age_ms = 0; e->result.fresh = 1;
}
encoder_speed_status_t encoder_speed_update(encoder_speed_t *e, const encoder_speed_sample_t *s)
{
    if (e == NULL) return ES_UNINITIALIZED;
    if (!e->configured) {
        encoder_speed_status_t status = e->result.status == ES_BAD_CONFIG ? ES_BAD_CONFIG : ES_UNINITIALIZED;
        invalidate(e, status, true); return status;
    }
    if (s == NULL || s->valid != 1 || s->error != 0 || s->faults != 0) {
        invalidate(e, ES_BAD_SAMPLE, true); return ES_BAD_SAMPLE;
    }
    if (e->have_time) {
        uint32_t gap = s->timestamp_ms - e->last_ms;
        if (gap == 0 || gap >= ES_HALF_TIME) {
            invalidate(e, ES_TIME_ORDER, true); return ES_TIME_ORDER;
        }
        if (gap > e->config.max_gap_ms || gap > e->config.stale_ms) {
            invalidate(e, ES_GAP, true); append(e, s); return ES_GAP;
        }
    }
    append(e, s);
    /* Nearest earlier endpoint at least window_ms old; no interpolation. */
    const encoder_speed_point_t *old = NULL;
    uint32_t dt = 0;
    for (uint32_t back = 2; back <= e->used; ++back) {
        uint32_t index = (e->next + ES_CAPACITY - back) % ES_CAPACITY;
        dt = s->timestamp_ms - e->history[index].timestamp_ms;
        if (dt >= e->config.window_ms) { old = &e->history[index]; break; }
    }
    if (old == NULL) {
        encoder_speed_status_t status = e->used == ES_CAPACITY ? ES_HISTORY_LIMIT : ES_WARMUP;
        invalidate(e, status, false); return status;
    }
    int64_t previous = old->position;
    if ((previous > 0 && s->position < INT64_MIN + previous) ||
        (previous < 0 && s->position > INT64_MAX + previous)) {
        invalidate(e, ES_ARITHMETIC, true); return ES_ARITHMETIC;
    }
    int64_t difference = s->position - previous;
    if (e->config.direction_sign == -1) {
        if (difference == INT64_MIN) { invalidate(e, ES_ARITHMETIC, true); return ES_ARITHMETIC; }
        difference = -difference;
    }
    float rps = (((float)difference / (float)dt) * 1000.0f) / (float)e->config.cpr;
    float rpm = rps * 60.0f, mps = rps * (ES_PI * e->config.diameter_m);
    if (!isfinite(rpm) || !isfinite(mps)) {
        invalidate(e, ES_ARITHMETIC, true); return ES_ARITHMETIC;
    }
    e->result.delta_counts = difference; e->result.interval_ms = dt;
    e->result.rpm = rpm; e->result.linear_mps = mps;
    e->result.valid = 1; e->result.status = ES_VALID;
    return ES_VALID;
}
void encoder_speed_get(encoder_speed_t *e, uint32_t now, encoder_speed_result_t *out)
{
    if (e == NULL || out == NULL) return;
    if (!e->configured) {
        encoder_speed_status_t status = e->result.status == ES_BAD_CONFIG ? ES_BAD_CONFIG : ES_UNINITIALIZED;
        invalidate(e, status, true);
    }
    if (e->have_sample) {
        uint32_t age = now - e->result.timestamp_ms;
        e->result.age_ms = age;
        e->result.fresh = age <= e->config.stale_ms ? 1u : 0u;
        if (age >= ES_HALF_TIME) { invalidate(e, ES_TIME_ORDER, true); e->result.fresh = 0; }
        else if (age > e->config.stale_ms && e->have_time) invalidate(e, ES_STALE, true);
    } else e->result.fresh = 0;
    *out = e->result;
}

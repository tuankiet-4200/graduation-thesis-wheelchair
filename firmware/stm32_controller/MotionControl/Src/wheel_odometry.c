#include "wheel_odometry.h"
#include <limits.h>
#include <math.h>
#include <stddef.h>
#define HALF_TIME UINT32_C(0x80000000)
static void zero_delta(odom_result_t *r)
{ r->delta_right_m = r->delta_left_m = r->delta_center_m = r->delta_heading_rad = 0.0; }
static odom_reason_t fail(wheel_odometry_t *o, odom_reason_t reason)
{
    zero_delta(&o->result); o->result.valid = false; o->result.reason = reason;
    return reason;
}
static odom_reason_t sample_check(const wheel_odometry_t *o,
                                 const wheel_feedback_t *s, uint32_t now)
{
    if (!wheel_feedback_valid(s)) return ODOM_BAD_SAMPLE;
    uint32_t age = now - s->right_a.timestamp_ms;
    if (age >= HALF_TIME) return ODOM_TIME_ORDER;
    return age > o->config.stale_ms ? ODOM_STALE : ODOM_OK;
}
wheel_odometry_config_t wheel_odometry_defaults(const dd_geometry_t *g)
{
    wheel_odometry_config_t c = {0};
    if (g != NULL) c.geometry = *g;
    c.max_gap_ms = 100; c.stale_ms = 20;
    return c;
}
bool wheel_odometry_init(wheel_odometry_t *o, const wheel_odometry_config_t *c)
{
    if (o == NULL) return false;
    wheel_odometry_config_t copy = {0};
    if (c != NULL) copy = *c;
    *o = (wheel_odometry_t){0}; o->config = copy;
    if (!dd_geometry_valid(&copy.geometry) || copy.max_gap_ms == 0 ||
        copy.max_gap_ms >= HALF_TIME || copy.stale_ms == 0 || copy.stale_ms >= HALF_TIME) {
        (void)fail(o,ODOM_BAD_CONFIG); return false;
    }
    o->scale_right = DD_PI * copy.geometry.diameter_right_m / (double)copy.geometry.cpr_right;
    o->scale_left = DD_PI * copy.geometry.diameter_left_m / (double)copy.geometry.cpr_left;
    o->inverse_track = 1.0 / copy.geometry.track_m;
    o->configured = true; o->result.reason = ODOM_NO_REFERENCE;
    return true;
}
bool wheel_odometry_reset(wheel_odometry_t *o, const wheel_feedback_t *s, uint32_t now)
{
    if (o == NULL || !o->configured) return false;
    odom_reason_t reason = sample_check(o,s,now);
    if (reason != ODOM_OK) { (void)fail(o,reason); return false; }
    if (o->result.reference_epoch == UINT32_MAX) { (void)fail(o,ODOM_ARITHMETIC); return false; }
    wheel_feedback_t copy = *s;
    uint32_t epoch = o->result.reference_epoch + 1u;
    o->previous = copy; o->referenced = true; o->last_now = now; o->result = (odom_result_t){0};
    o->result.timestamp_ms = copy.right_a.timestamp_ms;
    o->result.sample_count = copy.right_a.sample_count;
    o->result.acquisition_epoch = copy.acquisition_epoch;
    o->result.reference_epoch = epoch; o->result.valid = true; o->result.reason = ODOM_REFERENCE;
    return true;
}
static bool subtract(int64_t a, int64_t b, int64_t *out)
{
    if ((b > 0 && a < INT64_MIN + b) || (b < 0 && a > INT64_MAX + b)) return false;
    *out = a - b; return true;
}
static bool accumulate(double previous, double increment, double *out)
{
    double next = previous + increment;
    if (!isfinite(next) || (increment != 0.0 && next == previous)) return false;
    *out = next; return true;
}
odom_reason_t wheel_odometry_update(wheel_odometry_t *o, const wheel_feedback_t *s, uint32_t now)
{
    if (o == NULL) return ODOM_BAD_SAMPLE;
    if (!o->configured) return fail(o,ODOM_BAD_CONFIG);
    if (!o->result.valid) return o->result.reason;
    odom_reason_t reason = sample_check(o,s,now);
    if (reason != ODOM_OK) return fail(o,reason);
    if ((uint32_t)(now - o->last_now) >= HALF_TIME) return fail(o,ODOM_TIME_ORDER);
    o->last_now = now;
    if (!o->referenced) return fail(o,ODOM_NO_REFERENCE);
    const wheel_feedback_t *p = &o->previous;
    if (s->acquisition_epoch != p->acquisition_epoch) return fail(o,ODOM_DISCONTINUITY);
    if (s->right_a.sample_count == p->right_a.sample_count) {
        bool same = s->right_a.timestamp_ms == p->right_a.timestamp_ms &&
            s->right_a.position == p->right_a.position && s->left_b.position == p->left_b.position &&
            s->right_a.delta == p->right_a.delta && s->left_b.delta == p->left_b.delta;
        if (!same) return fail(o,ODOM_DISCONTINUITY);
        zero_delta(&o->result); o->result.reason = ODOM_DUPLICATE; return ODOM_DUPLICATE;
    }
    uint32_t dt = s->right_a.timestamp_ms - p->right_a.timestamp_ms;
    if (dt == 0 || dt >= HALF_TIME) return fail(o,ODOM_TIME_ORDER);
    if (dt > o->config.max_gap_ms) return fail(o,ODOM_GAP);
    if ((uint32_t)(s->right_a.sample_count - p->right_a.sample_count) != 1u)
        return fail(o,ODOM_DISCONTINUITY);
    int64_t dr,dl;
    if (!subtract(s->right_a.position,p->right_a.position,&dr) ||
        !subtract(s->left_b.position,p->left_b.position,&dl)) return fail(o,ODOM_ARITHMETIC);
    if (dr != (int64_t)s->right_a.delta || dl != (int64_t)s->left_b.delta)
        return fail(o,ODOM_DISCONTINUITY);
    odom_result_t next = o->result;
    next.delta_right_m = (double)dr * o->scale_right;
    next.delta_left_m = (double)dl * o->scale_left;
    /* Halve before addition/subtraction to avoid unnecessary intermediate overflow. */
    next.delta_center_m = next.delta_right_m * 0.5 + next.delta_left_m * 0.5;
    next.delta_heading_rad = (next.delta_right_m - next.delta_left_m) * o->inverse_track;
    double path = fabs(next.delta_right_m) * 0.5 + fabs(next.delta_left_m) * 0.5;
    if (!isfinite(next.delta_right_m) || !isfinite(next.delta_left_m) ||
        !isfinite(next.delta_center_m) || !isfinite(next.delta_heading_rad) || !isfinite(path) ||
        (dr != 0 && next.delta_right_m == 0.0) || (dl != 0 && next.delta_left_m == 0.0) ||
        (next.delta_right_m != next.delta_left_m && next.delta_heading_rad == 0.0) ||
        !accumulate(next.center_signed_m,next.delta_center_m,&next.center_signed_m) ||
        !accumulate(next.center_path_m,fabs(next.delta_center_m),&next.center_path_m) ||
        !accumulate(next.wheel_path_m,path,&next.wheel_path_m) ||
        !accumulate(next.heading_rad,next.delta_heading_rad,&next.heading_rad)) return fail(o,ODOM_ARITHMETIC);
    next.timestamp_ms = s->right_a.timestamp_ms; next.sample_count = s->right_a.sample_count;
    next.valid = true; next.reason = ODOM_OK; o->previous = *s; o->result = next;
    return ODOM_OK;
}
bool wheel_odometry_get(const wheel_odometry_t *o, odom_result_t *out)
{
    if (out == NULL) return false;
    *out = o != NULL ? o->result : (odom_result_t){0};
    return o != NULL && o->result.valid;
}

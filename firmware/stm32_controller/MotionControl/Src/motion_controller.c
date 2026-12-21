#include "motion_controller.h"
#include <limits.h>
#include <math.h>
#include <stddef.h>
#define HALF_TIME UINT32_C(0x80000000)
static bool interval(uint32_t n) { return n != 0 && n < HALF_TIME; }
static bool newer(uint32_t n, uint32_t previous)
{ uint32_t d = n - previous; return n != 0 && d != 0 && d < HALF_TIME; }
static bool active(motion_state_t s)
{ return s >= MOTION_FORWARD && s <= MOTION_TURN_RIGHT; }
static void no_output(motion_t *m)
{
    m->output.drive_permit = false; m->output.require_pi_stop = true;
    m->output.targets = (dd_targets_t){0};
    m->continuous_hand=false;
}
static void fault(motion_t *m, motion_reason_t reason)
{
    no_output(m); m->output.state = MOTION_FAULT;
    m->output.reason = reason; m->output.pending_result = reason;
    m->output.final_heading_valid = false;
}
static bool subtract(int64_t a, int64_t b, int64_t *out)
{
    if ((b > 0 && a < INT64_MIN + b) || (b < 0 && a > INT64_MAX + b)) return false;
    *out = a - b; return true;
}
static bool raw_fresh(const motion_t *m, const motion_inputs_t *in)
{
    return wheel_feedback_valid(&in->feedback) &&
        (uint32_t)(in->now_ms - in->feedback.right_a.timestamp_ms) <= m->config.feedback_age_ms;
}
static bool speed_good(const motion_t *m, const motion_inputs_t *in,
                       const encoder_speed_result_t *s)
{
    uint32_t age = in->now_ms - s->timestamp_ms;
    return s->valid == 1 && s->fresh == 1 && s->status == ES_VALID &&
        isfinite(s->rpm) && s->interval_ms != 0 && age <= m->config.feedback_age_ms &&
        s->age_ms == age && s->timestamp_ms == in->feedback.right_a.timestamp_ms &&
        s->sample_count == in->feedback.right_a.sample_count;
}
static bool feedback_good(const motion_t *m, const motion_inputs_t *in)
{ return raw_fresh(m,in) && speed_good(m,in,&in->right_speed) && speed_good(m,in,&in->left_speed); }
static bool authority_good(const motion_t *m, const motion_inputs_t *in)
{
    uint32_t remaining = m->authorization_deadline - in->now_ms;
    return in->authorized && in->authorization_generation == m->authorization_generation &&
        (m->continuous_hand ? in->hand_live :
         (in->authorization_deadline_ms == m->authorization_deadline && interval(remaining)));
}
static void stationary(motion_t *m, const motion_inputs_t *in)
{
    if (!feedback_good(m,in)) {
        m->stationary_candidate = m->have_stationary_sample = false;
        m->output.stationary_ms = 0; return;
    }
    const wheel_feedback_t *s = &in->feedback, *p = &m->stationary_previous;
    bool same_id = m->have_stationary_sample && s->acquisition_epoch == p->acquisition_epoch &&
        s->right_a.sample_count == p->right_a.sample_count;
    bool same = same_id && s->right_a.timestamp_ms == p->right_a.timestamp_ms &&
        s->right_a.position == p->right_a.position && s->left_b.position == p->left_b.position &&
        s->right_a.delta == p->right_a.delta && s->left_b.delta == p->left_b.delta;
    if (same) return; /* Duplicates cannot advance dwell. */
    bool adjacent = m->have_stationary_sample && s->acquisition_epoch == p->acquisition_epoch &&
        (uint32_t)(s->right_a.sample_count - p->right_a.sample_count) == 1u &&
        interval(s->right_a.timestamp_ms - p->right_a.timestamp_ms) &&
        (uint32_t)(s->right_a.timestamp_ms - p->right_a.timestamp_ms) <= m->config.odometry.max_gap_ms &&
        s->right_a.position == p->right_a.position && s->left_b.position == p->left_b.position;
    bool zero = s->right_a.delta == 0 && s->left_b.delta == 0 &&
        fabsf(in->right_speed.rpm) <= m->config.stationary_rpm_max &&
        fabsf(in->left_speed.rpm) <= m->config.stationary_rpm_max;
    if (!zero || !adjacent) { m->stationary_candidate = false; m->output.stationary_ms = 0; }
    if (zero) {
        if (!m->stationary_candidate) {
            m->stationary_candidate = true; m->stationary_since = s->right_a.timestamp_ms;
        }
        m->output.stationary_ms = s->right_a.timestamp_ms - m->stationary_since;
    }
    m->stationary_previous = *s; m->have_stationary_sample = true;
}
static void begin_stop(motion_t *m, uint32_t now, motion_reason_t reason)
{
    no_output(m);
    if (m->output.state == MOTION_FAULT) return;
    if (m->output.state == MOTION_STOPPING) {
        if (reason == MOTION_REASON_STOPPED && m->output.pending_result == MOTION_REASON_COMPLETED) {
            m->output.reason = m->output.pending_result = MOTION_REASON_STOPPED;
        }
        return; /* Never extend settling or hide an existing failure. */
    }
    if (!active(m->output.state)) {
        m->output.state = MOTION_DISABLED; m->output.reason = reason; return;
    }
    m->output.state = MOTION_STOPPING; m->output.reason = reason;
    m->output.pending_result = reason; m->stop_ms = now;
    m->stationary_candidate = m->have_stationary_sample = false; m->output.stationary_ms = 0;
}
motion_config_t motion_defaults(const dd_geometry_t *g)
{
    motion_config_t c = {0}; c.odometry = wheel_odometry_defaults(g);
    c.nominal_rpm = 30.0f; c.stationary_rpm_max = 0.0f; c.minimum_pivot_fraction = 0.5;
    c.max_run_ms = 4000; c.max_authorization_ms = 5000; c.stationary_ms = 200;
    c.settle_timeout_ms = 1000; c.feedback_age_ms = 20; c.max_step_gap_ms = 50;
    return c;
}
bool motion_init(motion_t *m, const motion_config_t *config)
{
    if (m == NULL) return false;
    motion_config_t c = {0}; if (config != NULL) c = *config;
    *m = (motion_t){0}; m->config = c; no_output(m);
    dd_targets_t target;
    if (!wheel_odometry_init(&m->odometry,&c.odometry) ||
        !isfinite(c.nominal_rpm) || c.nominal_rpm < 20.0f || c.nominal_rpm > 30.0f ||
        !isfinite(c.stationary_rpm_max) || c.stationary_rpm_max < 0.0f || c.stationary_rpm_max >= c.nominal_rpm ||
        !isfinite(c.minimum_pivot_fraction) || c.minimum_pivot_fraction <= 0.0 || c.minimum_pivot_fraction > 1.0 ||
        !interval(c.max_run_ms) || c.max_run_ms > (c.bounded_demo ? 30000u : 4000u) ||
        !interval(c.max_authorization_ms) || c.max_authorization_ms > (c.bounded_demo ? 31000u : 5000u) ||
        !interval(c.stationary_ms) || !interval(c.settle_timeout_ms) || c.settle_timeout_ms <= c.stationary_ms ||
        !interval(c.feedback_age_ms) || c.feedback_age_ms > c.odometry.stale_ms ||
        !interval(c.max_step_gap_ms) || c.max_step_gap_ms > 50 ||
        !dd_demo_targets(&c.odometry.geometry,MOTION_INTENT_FORWARD,c.nominal_rpm,&target) ||
        target.right_rpm < 20.0f || target.left_rpm < 20.0f) {
        fault(m,MOTION_REASON_BAD_CONFIG); return false;
    }
    m->pivot_minimum_m = (c.odometry.geometry.track_m * (DD_PI / 4.0)) * c.minimum_pivot_fraction;
    if (!isfinite(m->pivot_minimum_m) || m->pivot_minimum_m <= 0.0) {
        fault(m,MOTION_REASON_BAD_CONFIG); return false;
    }
    m->configured = true; m->output.state = MOTION_DISABLED;
    return true;
}
void motion_stop(motion_t *m, uint32_t now)
{ if (m != NULL) begin_stop(m,now,MOTION_REASON_STOPPED); }
void motion_fault(motion_t *m, uint32_t code)
{ if (m != NULL) { m->output.external_fault = code; fault(m,MOTION_REASON_EXTERNAL_FAULT); } }
static bool turn_observe(motion_t *m)
{
    if (m->turn_sign == 0) return true;
    double relative = m->odometry.result.heading_rad - m->start_heading;
    double progress = (double)m->turn_sign * relative;
    if (!isfinite(relative) || !isfinite(progress)) return false;
    m->output.relative_heading_rad = relative; m->output.progress_rad = progress;
    if (progress > m->output.peak_progress_rad) m->output.peak_progress_rad = progress;
    return true;
}
static bool pivot_contributed(const motion_t *m, const wheel_feedback_t *s)
{
    int64_t r,l;
    if (!subtract(s->right_a.position,m->start_right_count,&r) ||
        !subtract(s->left_b.position,m->start_left_count,&l)) return false;
    double r_m = (double)m->turn_sign * (double)r * m->odometry.scale_right;
    double l_m = -(double)m->turn_sign * (double)l * m->odometry.scale_left;
    return isfinite(r_m) && isfinite(l_m) && r_m >= m->pivot_minimum_m && l_m >= m->pivot_minimum_m;
}
void motion_step(motion_t *m, const motion_inputs_t *in, motion_output_t *out)
{
    if (m == NULL) {
        if (out != NULL) { *out = (motion_output_t){0}; out->state = MOTION_FAULT; out->reason = MOTION_REASON_BAD_CONFIG; out->require_pi_stop = true; }
        return;
    }
    if (!m->configured || (unsigned)m->output.state > (unsigned)MOTION_FAULT) {
        fault(m,MOTION_REASON_BAD_CONFIG); goto done;
    }
    if (in == NULL) { fault(m,MOTION_REASON_FEEDBACK); goto done; }
    uint32_t now = in->now_ms, gap = now - m->last_now;
    /* Restriction before odometry, completion or any new request. */
    if (in->stop) motion_stop(m,now);
    if (in->external_fault != 0) motion_fault(m,in->external_fault);
    if (m->have_time && gap >= HALF_TIME) {
        m->last_now = now; m->stationary_candidate = m->have_stationary_sample = false;
        m->output.stationary_ms = 0; fault(m,MOTION_REASON_CLOCK); goto done;
    }
    if (active(m->output.state) && gap > m->config.max_step_gap_ms) fault(m,MOTION_REASON_CLOCK);
    m->last_now = now; m->have_time = true;
    if (m->output.state == MOTION_ARMED_IDLE || active(m->output.state)) {
        if (!authority_good(m,in)) begin_stop(m,now,MOTION_REASON_AUTH_LOST);
    }
    if (m->odometry.result.reason == ODOM_NO_REFERENCE && m->output.state == MOTION_DISABLED) {
        if (raw_fresh(m,in)) (void)wheel_odometry_reset(&m->odometry,&in->feedback,now);
    } else {
        odom_reason_t r = wheel_odometry_update(&m->odometry,&in->feedback,now);
        if (r != ODOM_OK && r != ODOM_DUPLICATE && r != ODOM_REFERENCE && m->output.state != MOTION_FAULT)
            fault(m,MOTION_REASON_ODOMETRY);
    }
    stationary(m,in); /* Also observe stable feedback for explicit fault recovery. */
    if ((m->output.state == MOTION_ARMED_IDLE || active(m->output.state) || m->output.state == MOTION_STOPPING) &&
        !feedback_good(m,in)) fault(m,MOTION_REASON_FEEDBACK);
    if (m->output.state == MOTION_FAULT) goto done;
    if (!turn_observe(m)) { fault(m,MOTION_REASON_ODOMETRY); goto done; }
    if (active(m->output.state)) {
        if (!m->continuous_hand && (uint32_t)(now - m->start_ms) >= m->duration_ms) begin_stop(m,now,MOTION_REASON_TIMEOUT);
        else if (m->turn_sign != 0 && m->output.progress_rad >= DD_PI / 2.0) {
            m->output.turn_crossed = true;
            m->output.crossing_relative_heading_rad = m->output.relative_heading_rad;
            begin_stop(m,now,pivot_contributed(m,&in->feedback) ? MOTION_REASON_COMPLETED : MOTION_REASON_PIVOT_INCOMPLETE);
        }
    }
    if (m->output.state == MOTION_STOPPING) {
        if (m->output.pending_result == MOTION_REASON_COMPLETED && !authority_good(m,in))
            m->output.reason = m->output.pending_result = MOTION_REASON_AUTH_LOST;
        if ((uint32_t)(now - m->stop_ms) >= m->config.settle_timeout_ms) fault(m,MOTION_REASON_SETTLE_TIMEOUT);
        else if (m->output.stationary_ms >= m->config.stationary_ms) {
            m->output.final_relative_heading_rad = m->output.relative_heading_rad;
            m->output.overshoot_rad = m->turn_sign != 0 ? m->output.progress_rad - DD_PI / 2.0 : 0.0;
            m->output.final_heading_valid = m->odometry.result.valid;
            motion_reason_t r = m->output.pending_result;
            if (r == MOTION_REASON_COMPLETED &&
                (m->output.progress_rad < DD_PI / 2.0 || !pivot_contributed(m,&in->feedback))) {
                r = MOTION_REASON_PIVOT_INCOMPLETE; m->output.pending_result = r;
            }
            m->output.state = (r == MOTION_REASON_STOPPED || r == MOTION_REASON_COMPLETED ||
                (r == MOTION_REASON_TIMEOUT && m->normal_duration_end)) ? MOTION_DISABLED : MOTION_FAULT;
            m->output.reason = r;
        }
    }
done:
    if (!active(m->output.state)) no_output(m);
    if (out != NULL) *out = m->output;
}
bool motion_arm(motion_t *m, const motion_inputs_t *in)
{
    if (m == NULL || in == NULL) return false;
    motion_step(m,in,NULL);
    uint32_t remaining = in->authorization_deadline_ms - in->now_ms;
    if (!m->configured || m->output.state != MOTION_DISABLED || in->stop || in->external_fault != 0 ||
        !m->odometry.result.valid || !feedback_good(m,in) || m->output.stationary_ms < m->config.stationary_ms ||
        !in->authorized || in->authorization_generation == 0 || !interval(remaining) || remaining > m->config.max_authorization_ms ||
        (m->have_authorization && !newer(in->authorization_generation,m->last_authorization))) return false;
    m->authorization_generation = m->last_authorization = in->authorization_generation;
    m->authorization_deadline = in->authorization_deadline_ms; m->have_authorization = true;
    m->output.state = MOTION_ARMED_IDLE; m->output.reason = MOTION_REASON_ARMED; no_output(m);
    return true;
}
static bool start_request(motion_t *m, const motion_request_t *request, const motion_inputs_t *in,
                          bool normal_duration_end)
{
    if (m == NULL || in == NULL) return false;
    motion_step(m,in,NULL);
    if (in->stop || in->external_fault != 0 || m->output.state == MOTION_FAULT || m->output.state == MOTION_STOPPING) return false;
    if (active(m->output.state)) { begin_stop(m,in->now_ms,MOTION_REASON_BAD_REQUEST); return false; }
    if (m->output.state != MOTION_ARMED_IDLE) return false;
    uint32_t remaining = m->authorization_deadline - in->now_ms;
    dd_targets_t targets;
    if (request == NULL || request->intent == MOTION_INTENT_STOP || !authority_good(m,in) ||
        !interval(request->duration_ms) || request->duration_ms > m->config.max_run_ms || request->duration_ms > remaining ||
        (normal_duration_end && !m->config.bounded_demo) || (!normal_duration_end && request->duration_ms > 4000u) ||
        request->request_id == 0 || (m->have_request && !newer(request->request_id,m->last_request)) ||
        m->output.stationary_ms < m->config.stationary_ms || !feedback_good(m,in) ||
        !dd_demo_targets(&m->config.odometry.geometry,request->intent,m->config.nominal_rpm,&targets) ||
        fabsf(targets.right_rpm) < 20.0f || fabsf(targets.left_rpm) < 20.0f) {
        fault(m,MOTION_REASON_BAD_REQUEST); return false;
    }
    if (m->output.run_generation == UINT32_MAX) { fault(m,MOTION_REASON_SEQUENCE); return false; }
    uint32_t generation = m->output.run_generation + 1u;
    m->output = (motion_output_t){0}; m->output.run_generation = generation;
    m->output.request_id = m->last_request = request->request_id; m->have_request = true;
    m->output.targets = targets; m->output.drive_permit = true; m->output.reason = MOTION_REASON_STARTED;
    switch (request->intent) {
    case MOTION_INTENT_FORWARD: m->output.state = MOTION_FORWARD; break;
    case MOTION_INTENT_BACKWARD: m->output.state = MOTION_BACKWARD; break;
    case MOTION_INTENT_TURN_LEFT: m->output.state = MOTION_TURN_LEFT; break;
    case MOTION_INTENT_TURN_RIGHT: m->output.state = MOTION_TURN_RIGHT; break;
    default: fault(m,MOTION_REASON_BAD_REQUEST); return false;
    }
    m->turn_sign = request->intent == MOTION_INTENT_TURN_LEFT ? 1 : request->intent == MOTION_INTENT_TURN_RIGHT ? -1 : 0;
    m->start_heading = m->odometry.result.heading_rad;
    m->start_right_count = in->feedback.right_a.position; m->start_left_count = in->feedback.left_b.position;
    m->start_ms = in->now_ms; m->duration_ms = request->duration_ms;
    m->normal_duration_end=normal_duration_end;
    m->stationary_candidate = m->have_stationary_sample = false;
    return true;
}
bool motion_start(motion_t *m, const motion_request_t *request, const motion_inputs_t *in)
{ return start_request(m,request,in,false); }
bool motion_start_bounded(motion_t *m, const motion_request_t *request, const motion_inputs_t *in)
{ return start_request(m,request,in,true); }
bool motion_start_hand_continuous(motion_t *m,const motion_request_t *request,const motion_inputs_t *in)
{
    if(!m||!in||!request||!in->hand_live||!m->config.bounded_demo||
       (request->intent!=MOTION_INTENT_FORWARD && request->intent!=MOTION_INTENT_BACKWARD))return false;
    /* Initial stationary/finite ARM authorization validation is unchanged.
     * Only the successfully started source-scoped run uses per-step live proof. */
    if(!start_request(m,request,in,true))return false;
    m->continuous_hand=true;return true;
}
bool motion_reset_fault(motion_t *m, const motion_inputs_t *in)
{
    if (m == NULL || in == NULL) return false;
    motion_step(m,in,NULL);
    if (!m->configured || m->output.state != MOTION_FAULT || in->stop || in->external_fault != 0 ||
        !feedback_good(m,in) || m->output.stationary_ms < m->config.stationary_ms ||
        !wheel_odometry_reset(&m->odometry,&in->feedback,in->now_ms)) return false;
    uint32_t gen = m->output.run_generation;
    m->output = (motion_output_t){0}; m->output.run_generation = gen;
    m->output.state = MOTION_DISABLED; m->turn_sign = 0;
    m->authorization_generation = m->authorization_deadline = 0;
    m->stationary_candidate = m->have_stationary_sample = false; no_output(m);
    return true;
}
bool motion_get(const motion_t *m, motion_output_t *out)
{
    if (out == NULL) return false;
    if (m == NULL || !m->configured) { *out = (motion_output_t){0}; out->state = MOTION_FAULT; out->reason = MOTION_REASON_BAD_CONFIG; out->require_pi_stop = true; return false; }
    *out = m->output; return m->configured;
}

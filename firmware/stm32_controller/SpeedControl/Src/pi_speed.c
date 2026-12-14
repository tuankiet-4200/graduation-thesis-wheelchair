#include "pi_speed.h"
#include <math.h>
#include <stddef.h>

static bool valid_config(const pi_speed_config_t *c)
{
    return c != NULL && isfinite(c->kp) && c->kp >= 0.0f &&
        isfinite(c->ki) && c->ki >= 0.0f && c->max_duty_permille >= 1 &&
        c->max_duty_permille <= PI_SPEED_DUTY_CAP && c->max_dt_ms >= 1 &&
        c->max_dt_ms <= PI_SPEED_MAX_DT_MS;
}
static void off(pi_speed_t *p, pi_speed_reason_t reason)
{
    pi_speed_reason_t fault = p->result.fault;
    p->result = (pi_speed_result_t){0};
    p->result.reason = reason; p->result.fault = fault;
}
static pi_speed_reason_t fault(pi_speed_t *p, pi_speed_reason_t reason)
{
    /* Keep finite attempted inputs as diagnostics, never a substitute for valid
     * feedback. Rejected nonfinite inputs use0 with validity/usable flags false. */
    float target = p->result.target_rpm, measured = p->result.measured_rpm;
    uint32_t target_valid = p->result.target_valid, usable = p->result.feedback_usable;
    uint32_t dt = p->result.elapsed_ms;
    off(p, reason); p->result.fault = reason;
    p->result.target_rpm = isfinite(target) ? target : 0.0f;
    p->result.measured_rpm = isfinite(measured) ? measured : 0.0f;
    p->result.target_valid = isfinite(target) ? target_valid : 0;
    p->result.feedback_usable = isfinite(measured) ? usable : 0;
    p->result.elapsed_ms = dt;
    return reason;
}
static bool configured(pi_speed_t *p)
{
    if (!p->configured) {
        off(p, p->result.fault == PI_BAD_CONFIG ? PI_BAD_CONFIG : PI_UNINITIALIZED);
        return false;
    }
    if (!valid_config(&p->config)) {
        p->config = (pi_speed_config_t){0}; p->configured = false;
        (void)fault(p, PI_BAD_CONFIG); return false;
    }
    return true;
}
bool pi_speed_init(pi_speed_t *p, const pi_speed_config_t *config)
{
    if (p == NULL) return false;
    bool ok = valid_config(config);
    pi_speed_config_t copy = {0};
    if (ok) copy = *config; /* Safe when reinitializing with &p->config. */
    *p = (pi_speed_t){0}; p->config = copy; p->configured = ok;
    p->result.reason = ok ? PI_DISABLED : PI_BAD_CONFIG;
    p->result.fault = ok ? PI_OK : PI_BAD_CONFIG;
    return ok;
}
pi_speed_reason_t pi_speed_enable(pi_speed_t *p, int32_t direction)
{
    if (p == NULL) return PI_ARGUMENT;
    if (!configured(p)) return p->result.reason;
    if (p->result.fault != PI_OK) return p->result.fault;
    if (p->result.enabled != 0) return fault(p, PI_BAD_STATE);
    if (direction != -1 && direction != 1) return fault(p, PI_BAD_DIRECTION);
    off(p, PI_ENABLED); p->result.enabled = 1; p->result.permitted_direction = direction;
    return PI_ENABLED;
}
void pi_speed_stop(pi_speed_t *p) { if (p != NULL) off(p, PI_STOPPED); }
void pi_speed_disable(pi_speed_t *p) { if (p != NULL) off(p, PI_DISABLED); }
void pi_speed_reset(pi_speed_t *p)
{
    if (p == NULL) return;
    if (!configured(p)) return;
    p->result = (pi_speed_result_t){0}; p->result.reason = PI_RESET;
}
static float clamp_integral(float value, float limit)
{
    return value < 0.0f ? 0.0f : value > limit ? limit : value;
}
static pi_speed_reason_t update(pi_speed_t *p, float target,
                                const pi_speed_feedback_t *f, uint32_t elapsed_ms,
                                bool hold_integral)
{
    if (p == NULL) return PI_ARGUMENT;
    if (!configured(p)) return p->result.reason;
    if (p->result.fault != PI_OK) {
        pi_speed_reason_t reason = p->result.fault;
        off(p, reason); return reason; /* Never auto-resume on good feedback. */
    }
    if (p->result.enabled == 0) {
        pi_speed_reason_t reason = p->result.reason;
        off(p, reason); return reason; /* No input consumed or effort retained while disarmed. */
    }
    float limit = (float)p->config.max_duty_permille;
    if (p->result.enabled != 1 || (p->result.permitted_direction != -1 && p->result.permitted_direction != 1) ||
        !isfinite(p->result.integral_permille) || p->result.integral_permille < 0.0f || p->result.integral_permille > limit)
        return fault(p, PI_BAD_STATE);
    p->result.target_valid = isfinite(target) ? 1u : 0u;
    p->result.target_rpm = p->result.target_valid != 0 ? target : 0.0f;
    p->result.feedback_usable = f != NULL && f->valid == 1 && f->fresh == 1 && isfinite(f->measured_rpm) ? 1u : 0u;
    p->result.measured_rpm = f != NULL && isfinite(f->measured_rpm) ? f->measured_rpm : 0.0f;
    p->result.elapsed_ms = elapsed_ms;
    if (p->result.target_valid == 0) return fault(p, PI_BAD_TARGET);
    if (p->result.feedback_usable == 0) return fault(p, PI_BAD_FEEDBACK);
    if ((!hold_integral && elapsed_ms == 0) || elapsed_ms > p->config.max_dt_ms) return fault(p, PI_BAD_DT);
    if (target == 0.0f) { off(p, PI_ZERO_TARGET); return PI_ZERO_TARGET; }
    int32_t direction = target > 0.0f ? 1 : -1;
    if (direction != p->result.permitted_direction) {
        off(p, PI_DIRECTION_CHANGE); return PI_DIRECTION_CHANGE;
    }
    float directional_feedback = (float)direction * f->measured_rpm;
    float error = fabsf(target) - directional_feedback;
    float proportional = p->config.kp * error;
    float ki_dt = p->config.ki * ((float)elapsed_ms * 0.001f);
    float increment = ki_dt * error;
    float unbounded_candidate = p->result.integral_permille + increment;
    if (!isfinite(error) || !isfinite(proportional) || !isfinite(ki_dt) ||
        !isfinite(increment) || !isfinite(unbounded_candidate)) return fault(p, PI_ARITHMETIC);
    float candidate = clamp_integral(unbounded_candidate, limit);
    float candidate_output = proportional + candidate;
    if (!isfinite(candidate_output)) return fault(p, PI_ARITHMETIC);
    float previous = p->result.integral_permille;
    bool blocked = (candidate_output > limit && candidate > previous) ||
                   (candidate_output < 0.0f && candidate < previous);
    float integral = (blocked || hold_integral) ? previous : candidate;
    float raw = proportional + integral; /* Recompute after acceptance/rejection. */
    if (!isfinite(raw)) return fault(p, PI_ARITHMETIC);
    float magnitude = raw <= 0.0f ? 0.0f : raw >= limit ? limit : raw;
    /* Only finite0..200 is converted. Truncate magnitude toward zero, then sign. */
    int32_t duty = (int32_t)magnitude;
    p->result.error_rpm = error; p->result.p_permille = proportional;
    p->result.integral_permille = integral; p->result.unsaturated_permille = raw;
    p->result.integration_blocked = (blocked || hold_integral) ? 1u : 0u;
    p->result.integral_limited = candidate != unbounded_candidate ? 1u : 0u;
    p->result.saturation = raw <= 0.0f ? PI_SAT_LOWER : raw >= limit ? PI_SAT_UPPER : PI_SAT_NONE;
    p->result.signed_duty_permille = direction * duty; p->result.reason = PI_OK;
    return PI_OK;
}
pi_speed_reason_t pi_speed_update(pi_speed_t *p, float target,
                                const pi_speed_feedback_t *f, uint32_t elapsed_ms)
{ return update(p,target,f,elapsed_ms,false); }
pi_speed_reason_t pi_speed_update_hold_integral(pi_speed_t *p, float target,
                                const pi_speed_feedback_t *f, uint32_t elapsed_ms)
{ return update(p,target,f,elapsed_ms,true); }
bool pi_speed_get(const pi_speed_t *p, pi_speed_result_t *out)
{
    if (p == NULL || out == NULL) return false;
    *out = p->result;
    if (!p->configured && out->fault != PI_BAD_CONFIG) out->reason = PI_UNINITIALIZED;
    return true;
}

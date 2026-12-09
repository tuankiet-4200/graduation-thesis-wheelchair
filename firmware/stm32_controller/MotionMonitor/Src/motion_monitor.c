#include "motion_monitor.h"
#include <limits.h>
#include <math.h>
#include <stddef.h>
#include <string.h>

#define HALF_TICK UINT32_C(0x80000000)
#define MAX_SAMPLE_GAP_MS 100u /* existing acquisition gap contract */
static bool duration(uint32_t t) { return t > 0u && t < HALF_TICK; }
static bool config_ok(const mm_config_t *c)
{
    return c != NULL && isfinite(c->startup_rpm) && c->startup_rpm > 0.0f &&
        c->startup_rpm <= MM_TARGET_MIN_RPM && isfinite(c->running_min_rpm) &&
        c->running_min_rpm >= 0.0f && c->running_min_rpm < c->startup_rpm &&
        isfinite(c->mismatch_rpm) && c->mismatch_rpm >= 0.0f &&
        isfinite(c->wrong_rpm) && c->wrong_rpm >= 0.0f &&
        duration(c->period_ms) && duration(c->startup_timeout_ms) &&
        duration(c->startup_confirm_ms) && c->startup_confirm_ms <= c->startup_timeout_ms &&
        c->startup_confirm_counts > 0u && duration(c->running_persist_ms) &&
        c->mismatch_grace_ms < HALF_TICK && duration(c->mismatch_persist_ms) &&
        c->mismatch_grace_ms < HALF_TICK - c->mismatch_persist_ms &&
        duration(c->wrong_persist_ms) && c->wrong_counts > 0u &&
        duration(c->recovery_stationary_ms) && duration(c->feedback_age_ms) &&
        c->feedback_age_ms <= 20u && duration(c->max_service_gap_ms) &&
        c->max_service_gap_ms <= 50u && c->period_ms <= c->max_service_gap_ms;
}
mm_config_t mm_defaults(void)
{
    return (mm_config_t){.startup_rpm=5.0f,.running_min_rpm=2.0f,.mismatch_rpm=8.0f,
        .wrong_rpm=2.0f,.period_ms=20u,.startup_timeout_ms=440u,.startup_confirm_ms=60u,
        .startup_confirm_counts=6u,.running_persist_ms=200u,.mismatch_grace_ms=1000u,
        .mismatch_persist_ms=300u,.wrong_persist_ms=100u,.wrong_counts=4u,
        .recovery_stationary_ms=200u,.feedback_age_ms=20u,.max_service_gap_ms=50u};
}
static mm_output_t safe_output(mm_status_t s)
{
    return (mm_output_t){.state=MM_FAULT_LATCHED,.status=s,.wheel_mask=MM_BOTH,.inhibit=true};
}
bool mm_init(mm_t *m, const mm_config_t *config)
{
    if (m == NULL) return false;
    /* Copy first, allowing mm_init(&m,&m.config). Reinit is MCU/init-only, not recovery. */
    mm_config_t c = {0};
    if (config != NULL) c = *config;
    *m = (mm_t){0};
    m->output = safe_output(MM_BAD_CONFIG);
    if (!config_ok(config != NULL ? &c : NULL)) return false;
    m->config = c; m->configured = true;
    m->output = (mm_output_t){.state=MM_INACTIVE,.inhibit=true};
    return true;
}
static mm_status_t reject(mm_t *m, mm_status_t s, uint32_t now)
{
    if (m->output.state != MM_FAULT_LATCHED) {
        m->output.state=MM_FAULT_LATCHED; m->output.status=s;
        m->output.reason=MM_NONE; m->output.wheel_mask=MM_BOTH; m->output.trip_ms=now;
    }
    m->output.inhibit=true; m->recovery_ready=false;
    return m->output.status;
}
static bool feedback_ok(const mm_t *m, const mm_input_t *in)
{
    if (!in->upstream_feedback_ok || in->acquisition_epoch == 0u ||
        in->sample_id[0] != in->sample_id[1] || in->sample_ms[0] != in->sample_ms[1]) return false;
    for (unsigned i=0;i<2u;++i) {
        if (!isfinite(in->measured_rpm[i]) ||
            in->now_ms - in->sample_ms[i] > m->config.feedback_age_ms) return false;
    }
    return true;
}
static bool targets_ok(const mm_input_t *in)
{
    bool any=false;
    for (unsigned i=0;i<2u;++i) {
        float t=in->target_rpm[i];
        if (!isfinite(t)) return false;
        if (t == 0.0f) continue;
        float a=fabsf(t);
        if (a < MM_TARGET_MIN_RPM || a > MM_TARGET_MAX_RPM) return false;
        any=true;
    }
    return any;
}
bool mm_begin(mm_t *m, const mm_input_t *in)
{
    if (m == NULL || !m->configured || m->output.state != MM_INACTIVE) return false;
    if (in == NULL) { (void)reject(m,MM_BAD_INPUT,0u); return false; }
    if (!in->drive_permit || !feedback_ok(m,in) || !targets_ok(in) || in->run_generation == 0u) {
        (void)reject(m,MM_BAD_INPUT,in->now_ms); return false;
    }
    if (m->have_generation) {
        uint32_t step=in->run_generation-m->last_generation;
        if (step == 0u || step >= HALF_TICK) return false;
    }
    m->output=(mm_output_t){.state=MM_STARTUP,.start_ms=in->now_ms};
    memset(m->wheel,0,sizeof(m->wheel));
    m->previous=*in; m->last_now=in->now_ms; m->have_previous=false;
    m->last_generation=in->run_generation; m->have_generation=true;
    m->mismatch_candidate=false; m->recovery_ready=false;
    return true;
}
void mm_disarm(mm_t *m)
{
    if (m == NULL) return;
    for (unsigned i=0;i<2u;++i) {
        m->wheel[i].startup_candidate=false; m->wheel[i].low_candidate=false;
        m->wheel[i].wrong_candidate=false;
    }
    m->mismatch_candidate=false; m->recovery_ready=false;
    m->output.inhibit=true;
    if (m->configured && m->output.state != MM_FAULT_LATCHED) m->output.state=MM_INACTIVE;
}
/* Exact subtraction without signed overflow, including INT64_MIN endpoints. */
static bool subtract(int64_t a, int64_t b, int64_t *out)
{
    if ((b > 0 && a < INT64_MIN+b) || (b < 0 && a > INT64_MAX+b)) return false;
    *out=a-b; return true;
}
static bool directed_delta(int64_t now, int64_t anchor, float target, int64_t *out)
{
    if (!subtract(now,anchor,out)) return false;
    if (target < 0.0f) {
        if (*out == INT64_MIN) return false;
        *out = -*out;
    }
    return true;
}
static mm_status_t continuity(mm_t *m, const mm_input_t *in, bool *fresh)
{
    if (!feedback_ok(m,in)) return MM_BAD_INPUT;
    uint32_t elapsed=in->now_ms-m->last_now;
    if (elapsed >= HALF_TICK || elapsed > m->config.max_service_gap_ms ||
        in->now_ms-m->output.start_ms >= HALF_TICK) return MM_BAD_TIME;
    if (in->run_generation != m->last_generation ||
        in->acquisition_epoch != m->previous.acquisition_epoch || !targets_ok(in)) return MM_BAD_INPUT;
    for (unsigned i=0;i<2u;++i)
        if (in->target_rpm[i] != m->previous.target_rpm[i]) return MM_BAD_INPUT;
    *fresh=true;
    uint32_t ids=in->sample_id[0]-m->previous.sample_id[0];
    uint32_t dt=in->sample_ms[0]-m->previous.sample_ms[0];
    if (ids == 0u) {
        if (dt != 0u) return MM_BAD_INPUT;
        for (unsigned i=0;i<2u;++i)
            if (in->position[i] != m->previous.position[i] ||
                in->measured_rpm[i] != m->previous.measured_rpm[i]) return MM_BAD_INPUT;
        *fresh=!m->have_previous; /* Process the accepted START sample exactly once. */
    } else if (ids >= HALF_TICK || dt == 0u || dt >= HALF_TICK || dt > MAX_SAMPLE_GAP_MS) return MM_BAD_TIME;
    if (*fresh) {
        int64_t delta;
        for (unsigned i=0;i<2u;++i)
            if (!subtract(in->position[i],m->previous.position[i],&delta)) return MM_BAD_INPUT;
    }
    return MM_OK;
}
static void trip(mm_t *m, mm_reason_t reason, uint32_t mask, uint32_t now)
{
    m->output.state=MM_FAULT_LATCHED; m->output.reason=reason;
    m->output.wheel_mask=mask; m->output.trip_ms=now; m->output.inhibit=true;
    m->recovery_ready=false;
}
static mm_status_t evaluate(mm_t *m, const mm_input_t *in, bool fresh)
{
    mm_output_t *o=&m->output; const mm_config_t *c=&m->config;
    uint32_t now=in->now_ms-o->start_ms;
    uint32_t sample=in->sample_ms[0]-o->start_ms;
    if (sample >= HALF_TICK) sample=0u; /* START may occur between acquisitions. */
    uint32_t commanded=0u,wrong=0u,low=0u;
    bool mismatch_trip=false;
    for (unsigned i=0;i<2u;++i) {
        float target=in->target_rpm[i]; uint32_t bit=1u<<i; mm_wheel_t *w=&m->wheel[i];
        float q=(target < 0.0f ? -1.0f : target > 0.0f ? 1.0f : 0.0f)*in->measured_rpm[i];
        o->directional_rpm[i]=q;
        if (target == 0.0f) continue;
        commanded|=bit;
        if (!fresh) continue;
        o->bad_span_ms[i]=0u;
        if ((o->confirmed_mask & bit) == 0u) {
            if (q >= c->startup_rpm) {
                if (!w->startup_candidate) {
                    w->startup_candidate=true; w->startup_since=sample; w->startup_position=in->position[i];
                }
                int64_t delta;
                if (!directed_delta(in->position[i],w->startup_position,target,&delta)) return MM_BAD_INPUT;
                if (sample-w->startup_since >= c->startup_confirm_ms &&
                    delta >= (int64_t)c->startup_confirm_counts && now <= c->startup_timeout_ms) {
                    o->confirmed_mask|=bit; w->confirmed_ms=now;
                }
            } else w->startup_candidate=false;
        }
        if (q < -c->wrong_rpm) {
            if (!w->wrong_candidate) {
                w->wrong_candidate=true; w->wrong_since=sample; w->wrong_position=in->position[i];
            }
            int64_t delta;
            if (!directed_delta(in->position[i],w->wrong_position,target,&delta)) return MM_BAD_INPUT;
            uint32_t span=sample-w->wrong_since;
            o->bad_span_ms[i]=span;
            /* Compare negative delta directly: no negation of INT64_MIN. */
            if (span >= c->wrong_persist_ms && delta <= -(int64_t)c->wrong_counts) wrong|=bit;
        } else w->wrong_candidate=false;
        if ((o->confirmed_mask & bit) != 0u) {
            if (q < c->running_min_rpm) {
                if (!w->low_candidate) { w->low_candidate=true; w->low_since=sample; }
                uint32_t span=sample-w->low_since;
                o->bad_span_ms[i]=span;
                if (span >= c->running_persist_ms) low|=bit;
            } else w->low_candidate=false;
        }
    }
    if (fresh && commanded == MM_BOTH && o->confirmed_mask == MM_BOTH && now >= c->mismatch_grace_ms) {
        float ur=fabsf(in->target_rpm[0]),ul=fabsf(in->target_rpm[1]);
        /* Products of arbitrary finite measured inputs may still overflow. */
        float a=o->directional_rpm[0]*ul,b=o->directional_rpm[1]*ur;
        if (!isfinite(a) || !isfinite(b) || !isfinite(a-b)) return MM_BAD_INPUT;
        o->mismatch_rpm=fabsf(a-b)/fmaxf(ur,ul);
        if (o->mismatch_rpm > c->mismatch_rpm) {
            if (!m->mismatch_candidate) {
                m->mismatch_candidate=true;
                m->mismatch_since=sample > c->mismatch_grace_ms ? sample : c->mismatch_grace_ms;
            }
            /* Acquisition may be just before the wall-clock grace boundary. */
            uint32_t span=sample >= m->mismatch_since ? sample-m->mismatch_since : 0u;
            if (span >= c->mismatch_persist_ms) mismatch_trip=true;
        } else m->mismatch_candidate=false;
    }
    uint32_t pending=commanded & ~o->confirmed_mask;
    /* Wrong -> startup -> running -> pair mismatch; OR wheels of chosen reason. */
    if (wrong != 0u) trip(m,MM_WRONG_DIRECTION,wrong,in->now_ms);
    else if (pending != 0u && now >= c->startup_timeout_ms) trip(m,MM_STARTUP_FAILURE,pending,in->now_ms);
    else if (low != 0u) trip(m,MM_RUNNING_NO_MOTION,low,in->now_ms);
    else if (mismatch_trip) trip(m,MM_SPEED_MISMATCH,MM_BOTH,in->now_ms);
    else { o->state=pending != 0u ? MM_STARTUP : MM_RUNNING; o->inhibit=false; }
    return MM_OK;
}
mm_status_t mm_update(mm_t *m, const mm_input_t *in, mm_output_t *out)
{
    if (m == NULL) { if (out != NULL) *out=safe_output(MM_BAD_INPUT); return MM_BAD_INPUT; }
    mm_status_t status=MM_OK;
    if (!m->configured) { m->output=safe_output(MM_BAD_CONFIG); status=MM_BAD_CONFIG; }
    else if (in == NULL) status=reject(m,MM_BAD_INPUT,m->last_now);
    else if (!in->drive_permit) {
        /* STOP, revoke, deadline and completion preempt new detector faults. */
        mm_disarm(m);
        m->recovery_ready=feedback_ok(m,in) && in->owner_stationary_ms >= m->config.recovery_stationary_ms &&
            in->measured_rpm[0] == 0.0f && in->measured_rpm[1] == 0.0f;
        status=m->output.status;
    } else if (m->output.state == MM_FAULT_LATCHED) { m->recovery_ready=false; status=m->output.status; }
    else if (m->output.state == MM_INACTIVE) status=reject(m,MM_BAD_INPUT,in->now_ms);
    else {
        bool fresh=false;
        status=continuity(m,in,&fresh);
        if (status == MM_OK) status=evaluate(m,in,fresh);
        if (status != MM_OK) status=reject(m,status,in->now_ms);
        else { m->previous=*in; m->last_now=in->now_ms; m->have_previous=true; }
    }
    if (out != NULL) *out=m->output;
    return status;
}
bool mm_clear_fault(mm_t *m, bool owner_recovery_approved)
{
    if (m == NULL || !m->configured || m->output.state != MM_FAULT_LATCHED ||
        !owner_recovery_approved || !m->recovery_ready) return false;
    m->output=(mm_output_t){.state=MM_INACTIVE,.inhibit=true};
    memset(&m->previous,0,sizeof(m->previous)); memset(m->wheel,0,sizeof(m->wheel));
    m->have_previous=false; m->mismatch_candidate=false; m->recovery_ready=false;
    return true;
}
bool mm_get(const mm_t *m, mm_output_t *out)
{
    if (out == NULL) return false;
    *out=m != NULL && m->configured ? m->output : safe_output(MM_BAD_INPUT);
    return m != NULL && m->configured;
}

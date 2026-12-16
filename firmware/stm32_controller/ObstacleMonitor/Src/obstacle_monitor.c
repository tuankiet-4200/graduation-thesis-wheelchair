#include "obstacle_monitor.h"
#include <limits.h>
#include <stddef.h>

#define OM_GUARD UINT32_C(0x4f4d3233)
#define OM_HALF UINT32_C(0x80000000)

static bool config_ok(const om_config_t *c)
{
    if (c == NULL || c->max_service_gap_ms == 0 || c->max_service_gap_ms >= OM_HALF ||
        c->sensor[0].sensor_id == c->sensor[1].sensor_id ||
        (c->availability_policy != OM_POLICY_FAIL_CLOSED && c->availability_policy != OM_POLICY_DEMO_DEGRADED)) return false;
    for (unsigned i = 0; i < 2; ++i) {
        const om_sensor_config_t *s = &c->sensor[i];
        if (s->clear_distance_mm <= s->block_distance_mm || s->stale_timeout_ms == 0 ||
            s->stale_timeout_ms >= OM_HALF || s->clear_confirmation_count == 0) return false;
    }
    return true;
}
static uint32_t policy(const om_t *m)
{
    if (!m->configured || m->output.incident_reasons != 0) return OM_INHIBIT_ALL;
    om_state_t f = m->source[0].output.state, r = m->source[1].output.state;
    if (m->config.availability_policy == OM_POLICY_FAIL_CLOSED &&
        ((f != OM_CLEAR && f != OM_BLOCKED) || (r != OM_CLEAR && r != OM_BLOCKED)))
        return OM_INHIBIT_ALL;
    /* DEMO_DEGRADED ignores unavailable sensor restrictions, never global
     * context/time/service faults. No synthetic CLEAR is published. */
    uint32_t mask = 0;
    if (f == OM_BLOCKED) mask |= OM_INHIBIT_FORWARD;
    if (r == OM_BLOCKED) mask |= OM_INHIBIT_BACKWARD;
    return mask;
}
static uint32_t reasons(const om_t *m)
{
    uint32_t r = m->output.incident_reasons;
    for (unsigned i = 0; i < 2; ++i) r |= m->source[i].output.reasons;
    return r;
}
static void publish(om_t *m)
{
    for (unsigned i = 0; i < 2; ++i) m->output.sensor[i] = m->source[i].output;
    m->output.policy_inhibit_mask = policy(m);
    m->output.inhibit_mask = m->output.stop_required ? OM_INHIBIT_ALL : m->output.policy_inhibit_mask;
}
static void fail_output(om_output_t *out)
{
    if (out == NULL) return;
    *out = (om_output_t){.status = OM_NOT_INITIALIZED, .stop_required = true,
        .policy_inhibit_mask = OM_INHIBIT_ALL, .inhibit_mask = OM_INHIBIT_ALL,
        .incident_reasons = OM_R_CONTEXT, .stop_reasons = OM_R_CONTEXT};
    for (unsigned i = 0; i < 2; ++i) {
        out->sensor[i].state = OM_SENSOR_FAULT; out->sensor[i].reasons = OM_R_CONTEXT;
    }
}
static void trip(om_t *m, uint32_t why)
{
    if (!m->output.stop_required) {
        if (m->output.stop_id == UINT32_MAX) {
            m->output.incident_reasons |= OM_R_ID_EXHAUSTED;
            why |= OM_R_ID_EXHAUSTED;
        } else ++m->output.stop_id;
        m->output.stop_required = true;
    }
    m->output.stop_reasons |= why;
}
static bool motion_ok(om_motion_context_t c)
{
    return c.motion_possible ? c.intent >= MOTION_INTENT_FORWARD && c.intent <= MOTION_INTENT_TURN_RIGHT :
        c.intent == MOTION_INTENT_STOP;
}
static void restrict_motion(om_t *m)
{
    if (!motion_ok(m->last_motion)) { trip(m, OM_R_BAD_INPUT); return; }
    if (!m->last_motion.motion_possible) return;
    uint32_t bit = 0;
    switch (m->last_motion.intent) {
    case MOTION_INTENT_FORWARD: bit = OM_INHIBIT_FORWARD; break;
    case MOTION_INTENT_BACKWARD: bit = OM_INHIBIT_BACKWARD; break;
    case MOTION_INTENT_TURN_LEFT: bit = OM_INHIBIT_LEFT; break;
    case MOTION_INTENT_TURN_RIGHT: bit = OM_INHIBIT_RIGHT; break;
    default: bit = OM_INHIBIT_ALL; break;
    }
    if ((policy(m) & bit) != 0) trip(m, reasons(m));
}
static void disrupt(om_t *m, unsigned i, uint32_t why, om_state_t state, uint32_t now)
{
    om_sensor_storage_t *s = &m->source[i];
    s->output.state = state; s->output.reasons |= why;
    s->output.clear_count = 0;
    s->output.barrier_active = true; s->output.barrier_ms = now; s->barrier_age_ms = 0;
}
static void sensor_fault(om_t *m, unsigned i, uint32_t why, uint32_t now)
{
    m->source[i].latched_reasons |= why;
    disrupt(m, i, why, OM_SENSOR_FAULT, now);
}
static bool coherent(const om_t *m)
{
    if (m->guard != OM_GUARD || !m->configured || !config_ok(&m->config) ||
        m->output.context_generation == 0 || (unsigned)m->output.status > (unsigned)OM_ID_EXHAUSTED)
        return false;
    for (unsigned i = 0; i < 2; ++i) {
        const om_sensor_output_t *s = &m->source[i].output;
        if ((unsigned)s->state > (unsigned)OM_SENSOR_FAULT ||
            s->clear_count > m->config.sensor[i].clear_confirmation_count ||
            m->output.sensor[i].state != s->state || m->output.sensor[i].reasons != s->reasons ||
            m->output.sensor[i].clear_count != s->clear_count ||
            m->output.sensor[i].barrier_active != s->barrier_active ||
            m->output.sensor[i].barrier_ms != s->barrier_ms ||
            ((s->state == OM_CLEAR || s->state == OM_BLOCKED) && !s->measurement.valid) ||
            (m->source[i].latched_reasons != 0 && s->state != OM_SENSOR_FAULT))
            return false;
    }
    return m->output.policy_inhibit_mask == policy(m) && m->output.inhibit_mask ==
        (m->output.stop_required ? OM_INHIBIT_ALL : policy(m));
}
static void core_init(om_t *m, unsigned i, uint32_t now)
{
    sm_config_t c = {.sensor_id = m->config.sensor[i].sensor_id,
        .stale_ms = m->config.sensor[i].stale_timeout_ms};
    (void)sm_init(&m->core[i], &c);
    (void)sm_get(&m->core[i], now, &m->source[i].output.measurement);
}
bool om_init(om_t *m, const om_config_t *config, uint32_t now, uint64_t generation)
{
    if (m == NULL) return false;
    om_config_t c = {0};
    bool good = config_ok(config) && generation != 0;
    if (good) c = *config;
    *m = (om_t){0}; m->guard = OM_GUARD; m->config = c;
    m->configured = good; m->clock_valid = good; m->last_now_ms = now;
    m->output.context_generation = generation; m->output.evaluated_at_ms = now;
    m->last_motion.intent = MOTION_INTENT_STOP;
    for (unsigned i = 0; i < 2; ++i) {
        m->source[i].output.state = good ? OM_UNKNOWN : OM_SENSOR_FAULT;
        m->source[i].output.reasons = good ? OM_R_NO_SAMPLE : OM_R_BAD_CONFIG;
        if (good) { core_init(m, i, now); disrupt(m, i, OM_R_NO_SAMPLE, OM_UNKNOWN, now); }
    }
    m->output.status = good ? OM_OK : OM_BAD_CONFIG;
    if (!good) { m->output.incident_reasons = OM_R_BAD_CONFIG; trip(m, OM_R_BAD_CONFIG); }
    publish(m); return good;
}
static void age(om_t *m, uint32_t now, uint32_t dt)
{
    for (unsigned i = 0; i < 2; ++i) {
        om_sensor_storage_t *s = &m->source[i];
        if (s->output.barrier_active && s->barrier_age_ms < OM_HALF) {
            if (dt >= OM_HALF - s->barrier_age_ms) {
                s->barrier_age_ms = OM_HALF; s->latched_reasons |= OM_R_BARRIER_EXPIRED;
                s->output.state = OM_SENSOR_FAULT; s->output.clear_count = 0;
                s->output.reasons |= OM_R_BARRIER_EXPIRED;
            } else s->barrier_age_ms += dt;
        }
        sm_status_t r = sm_get(&m->core[i], now, &s->output.measurement);
        if (r != SM_OK || !s->output.measurement.configured || !s->output.measurement.clock_valid) {
            m->output.incident_reasons |= OM_R_CONTEXT; continue;
        }
        if (s->output.measurement.have_good && !s->output.measurement.good_fresh && !s->expired) {
            s->expired = true; disrupt(m, i, OM_R_STALE, OM_SENSOR_FAULT, now);
        }
    }
}
static int sensor_index(const om_t *m, uint8_t id)
{
    for (int i = 0; i < 2; ++i) if (m->config.sensor[i].sensor_id == id) return i;
    return -1;
}
static void classify(om_t *m, unsigned i, uint32_t distance)
{
    om_sensor_output_t *s = &m->source[i].output;
    const om_sensor_config_t *c = &m->config.sensor[i];
    if (distance <= c->block_distance_mm) {
        s->state = OM_BLOCKED; s->reasons = OM_R_BLOCKED; s->clear_count = 0;
    } else if (distance >= c->clear_distance_mm) {
        if (s->clear_count < c->clear_confirmation_count) ++s->clear_count;
        if (s->clear_count >= c->clear_confirmation_count || s->state == OM_CLEAR) {
            s->state = OM_CLEAR; s->reasons = 0;
        } else {
            if (s->state != OM_BLOCKED) s->state = OM_UNKNOWN;
            s->reasons = (s->state == OM_BLOCKED ? OM_R_BLOCKED : 0) | OM_R_CLEAR_PENDING;
        }
    } else {
        s->clear_count = 0;
        if (s->state != OM_CLEAR && s->state != OM_BLOCKED) s->state = OM_UNKNOWN;
        s->reasons = s->state == OM_BLOCKED ? OM_R_BLOCKED :
            (s->state == OM_UNKNOWN ? OM_R_CLEAR_PENDING : 0);
    }
}
static om_status_t measurement(om_t *m, unsigned i, const sm_measurement_t *v, uint32_t now)
{
    om_sensor_storage_t *s = &m->source[i];
    if ((v->status != SM_MEAS_VALID && v->status != SM_MEAS_INVALID) ||
        (v->status == SM_MEAS_VALID && v->error != 0) || (uint32_t)(now - v->acquired_ms) >= OM_HALF) {
        sensor_fault(m, i, OM_R_BAD_INPUT, now); return OM_BAD_INPUT;
    }
    if (s->latched_reasons != 0) return OM_RESTRICTED;
    if (s->output.barrier_active &&
        (uint32_t)(now - v->acquired_ms) >= s->barrier_age_ms) return OM_BACKLOG;
    sm_status_t r = sm_update(&m->core[i], v, now);
    (void)sm_get(&m->core[i], now, &s->output.measurement);
    switch (r) {
    case SM_OK:
        if (!s->output.measurement.valid) { sensor_fault(m, i, OM_R_CONTEXT, now); return OM_BAD_INPUT; }
        s->output.barrier_active = false; s->expired = false;
        classify(m, i, v->distance_mm); return OM_OK;
    case SM_DUPLICATE: return OM_DUPLICATE;
    case SM_OUT_OF_ORDER: return OM_OUT_OF_ORDER;
    case SM_INVALID_SAMPLE:
        disrupt(m, i, OM_R_INVALID, OM_UNKNOWN, now); return OM_INVALID_SAMPLE;
    case SM_STALE_SAMPLE:
        disrupt(m, i, OM_R_STALE, OM_SENSOR_FAULT, now); return OM_STALE_SAMPLE;
    default:
        sensor_fault(m, i, OM_R_BAD_INPUT, now); return OM_BAD_INPUT;
    }
}
static om_status_t event(om_t *m, const om_event_t *e, uint32_t now)
{
    if (e->type == OM_EVENT_NONE) return OM_OK;
    if (e->type == OM_EVENT_CONTINUITY_LOST) {
        uint32_t mask = e->continuity_mask;
        if (mask == 0 || (mask & ~(OM_SOURCE_FRONT | OM_SOURCE_REAR | OM_SOURCE_GLOBAL)) != 0) {
            m->output.incident_reasons |= OM_R_BAD_INPUT; return OM_BAD_INPUT;
        }
        if ((mask & OM_SOURCE_GLOBAL) != 0) {
            m->output.incident_reasons |= OM_R_CONTINUITY; mask |= OM_SOURCE_FRONT | OM_SOURCE_REAR;
        }
        for (unsigned i = 0; i < 2; ++i)
            if ((mask & (UINT32_C(1) << i)) != 0) sensor_fault(m, i, OM_R_CONTINUITY, now);
        return OM_RESTRICTED;
    }
    if (e->type != OM_EVENT_MEASUREMENT && e->type != OM_EVENT_READ_ERROR && e->type != OM_EVENT_STREAM_RESET) {
        m->output.incident_reasons |= OM_R_BAD_INPUT; return OM_BAD_INPUT;
    }
    int index = sensor_index(m, e->sensor_id);
    if (index < 0 || (e->type == OM_EVENT_MEASUREMENT && e->measurement.sensor_id != e->sensor_id)) {
        m->output.incident_reasons |= OM_R_BAD_INPUT; return OM_BAD_INPUT;
    }
    unsigned i = (unsigned)index;
    if (e->type == OM_EVENT_MEASUREMENT) return measurement(m, i, &e->measurement, now);
    if (e->type == OM_EVENT_STREAM_RESET) {
        if (!e->owner_recovery_approved) {
            sensor_fault(m, i, OM_R_BAD_INPUT, now); return OM_BAD_INPUT;
        }
        m->source[i] = (om_sensor_storage_t){0}; core_init(m, i, now);
        disrupt(m, i, OM_R_STREAM_RESET, OM_UNKNOWN, now); return OM_OK;
    }
    if (e->error == 0) { sensor_fault(m, i, OM_R_BAD_INPUT, now); return OM_BAD_INPUT; }
    sm_status_t r = sm_read_error(&m->core[i], e->error, now);
    (void)sm_get(&m->core[i], now, &m->source[i].output.measurement);
    if (r != SM_OK) { sensor_fault(m, i, OM_R_CONTEXT, now); return OM_BAD_INPUT; }
    disrupt(m, i, OM_R_READ_ERROR, OM_SENSOR_FAULT, now); return OM_OK;
}
om_status_t om_update(om_t *m, const om_input_t *input, om_output_t *out)
{
    om_input_t in = {0};
    if (input != NULL) in = *input;
    if (m == NULL || m->guard != OM_GUARD) { fail_output(out); return OM_NOT_INITIALIZED; }
    m->off_evaluation = false;
    if (!m->configured) {
        trip(m, m->output.incident_reasons); publish(m);
        if (out != NULL) *out = m->output;
        return m->output.status;
    }
    if (!coherent(m)) {
        m->output.incident_reasons |= OM_R_CONTEXT;
        for (unsigned i = 0; i < 2; ++i) {
            m->source[i].output.state = OM_SENSOR_FAULT;
            m->source[i].output.reasons = OM_R_CONTEXT; m->source[i].output.clear_count = 0;
        }
        trip(m, OM_R_CONTEXT); m->output.status = OM_RESTRICTED;
        publish(m); if (out != NULL) *out = m->output;
        return OM_RESTRICTED;
    }
    if (m->output.evaluation_id == UINT32_MAX) {
        m->output.incident_reasons |= OM_R_ID_EXHAUSTED; trip(m, OM_R_ID_EXHAUSTED);
        m->output.status = OM_ID_EXHAUSTED; publish(m);
        if (out != NULL) *out = m->output;
        return OM_ID_EXHAUSTED;
    }
    ++m->output.evaluation_id;
    om_status_t status = OM_OK;
    if (input == NULL || out == NULL) {
        m->output.incident_reasons |= OM_R_BAD_INPUT; trip(m, OM_R_BAD_INPUT); status = OM_BAD_INPUT;
    } else {
        m->last_motion = in.motion; m->output.evaluated_at_ms = in.now_ms;
        bool bad_motion = !motion_ok(in.motion);
        if (bad_motion) { m->output.incident_reasons |= OM_R_BAD_INPUT; trip(m, OM_R_BAD_INPUT); }
        uint32_t dt = in.now_ms - m->last_now_ms;
        if (!m->clock_valid || dt >= OM_HALF) {
            m->clock_valid = false; m->output.incident_reasons |= OM_R_BAD_TIME; status = OM_BAD_TIME;
        } else {
            m->last_now_ms = in.now_ms; age(m, in.now_ms, dt);
            if (dt > m->config.max_service_gap_ms) {
                m->output.incident_reasons |= OM_R_SERVICE_GAP;
                for (unsigned i = 0; i < 2; ++i) disrupt(m, i, OM_R_SERVICE_GAP, OM_SENSOR_FAULT, in.now_ms);
            }
            restrict_motion(m); /* Expiry/discontinuity BEFORE a new event. */
            status = event(m, &in.event, in.now_ms);
            if (bad_motion) status = OM_BAD_INPUT;
            m->off_evaluation = !bad_motion && !in.motion.motion_possible && in.event.type == OM_EVENT_NONE;
        }
        restrict_motion(m);
    }
    if (status == OM_OK && m->output.incident_reasons != 0) status = OM_RESTRICTED;
    m->output.status = status; publish(m);
    if (out != NULL) *out = m->output;
    return status;
}
bool om_get(const om_t *m, om_output_t *out)
{
    if (out == NULL) return false;
    if (m == NULL || !coherent(m)) { fail_output(out); return false; }
    *out = m->output; return true;
}
bool om_ack_stopped(om_t *m, const om_stop_proof_t *proof, uint32_t now, om_output_t *out)
{
    if (out == NULL) return false;
    if (m == NULL || !coherent(m)) { fail_output(out); return false; }
    om_stop_proof_t p = {0};
    if (proof != NULL) p = *proof;
    bool good = proof != NULL && m->clock_valid && m->off_evaluation && m->output.stop_required &&
        m->output.evaluation_id != 0 && m->output.evaluation_id != UINT32_MAX &&
        m->output.stop_id != UINT32_MAX && p.context_generation == m->output.context_generation &&
        p.stop_id == m->output.stop_id && p.evaluation_id == m->output.evaluation_id &&
        p.verified_at_ms == now && now == m->output.evaluated_at_ms &&
        p.output_safe_off && p.pi_safe_off && p.authority_revoked && p.stationary_qualified &&
        p.no_motion_active && p.no_motion_queued && motion_ok(m->last_motion) && !m->last_motion.motion_possible;
    if (good) { m->output.stop_required = false; m->output.stop_reasons = 0; publish(m); }
    *out = m->output; return good;
}

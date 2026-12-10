#include "mock_provider.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned checks, groups;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x); exit(1); } } while (0)
#define GROUP(s) do { ++groups; puts(s); } while (0)
#define HALF UINT32_C(0x80000000)
static om_t m;
static om_output_t out;
static om_motion_context_t motion;
/* All values here are synthetic fixtures, NOT operating recommendations. */
static om_config_t config(uint32_t count)
{
    om_config_t c = {.max_service_gap_ms = 100, .pivot_coverage_verified = true};
    c.sensor[0] = (om_sensor_config_t){.sensor_id = 7, .block_distance_mm = 100,
        .clear_distance_mm = 200, .stale_timeout_ms = 50, .clear_confirmation_count = count};
    c.sensor[1] = c.sensor[0]; c.sensor[1].sensor_id = 9; return c;
}
static void init_config(om_config_t c, uint32_t now, uint64_t generation)
{
    motion = (om_motion_context_t){.intent = MOTION_INTENT_STOP};
    CHECK(om_init(&m, &c, now, generation)); CHECK(om_get(&m, &out));
}
static void start(uint32_t count) { init_config(config(count), 0, 1); }
static om_status_t send(om_event_t e, uint32_t now)
{
    om_input_t in = {.now_ms = now, .event = e, .motion = motion};
    return om_update(&m, &in, &out);
}
static om_status_t tick(uint32_t now) { return send((om_event_t){0}, now); }
static om_event_t sample(unsigned side, uint32_t id, uint32_t at, uint32_t mm)
{
    uint8_t sid = side == OM_FRONT ? 7 : 9;
    return (om_event_t){.type = OM_EVENT_MEASUREMENT, .sensor_id = sid,
        .measurement = {.sensor_id = sid, .distance_mm = mm, .sample_id = id,
            .acquired_ms = at, .status = SM_MEAS_VALID}};
}
static om_status_t feed(unsigned side, uint32_t id, uint32_t at, uint32_t mm, uint32_t now)
{ return send(sample(side, id, at, mm), now); }
static void pair(uint32_t id, uint32_t now, uint32_t front, uint32_t rear)
{
    CHECK(feed(OM_FRONT, id, now, front, now) == OM_OK);
    CHECK(feed(OM_REAR, id, now, rear, now) == OM_OK);
}
static om_status_t reset(unsigned side, uint32_t now)
{
    return send((om_event_t){.type = OM_EVENT_STREAM_RESET, .sensor_id = side == OM_FRONT ? 7 : 9,
        .owner_recovery_approved = true}, now);
}
static om_status_t error(unsigned side, uint32_t now)
{ return send((om_event_t){.type = OM_EVENT_READ_ERROR, .sensor_id = side == OM_FRONT ? 7 : 9, .error = 33}, now); }
static void moving(motion_intent_t intent) { motion = (om_motion_context_t){.intent = intent, .motion_possible = true}; }
static void idle(void) { motion = (om_motion_context_t){.intent = MOTION_INTENT_STOP}; }
static om_stop_proof_t proof(void)
{
    return (om_stop_proof_t){.context_generation = out.context_generation, .stop_id = out.stop_id,
        .evaluation_id = out.evaluation_id, .verified_at_ms = out.evaluated_at_ms,
        .output_safe_off = true, .pi_safe_off = true, .authority_revoked = true,
        .stationary_qualified = true, .no_motion_active = true, .no_motion_queued = true};
}
static void ack(uint32_t now)
{
    idle(); CHECK(tick(now) == (out.incident_reasons ? OM_RESTRICTED : OM_OK));
    om_stop_proof_t p = proof(); uint32_t eval = out.evaluation_id;
    CHECK(om_ack_stopped(&m, &p, now, &out)); CHECK(out.evaluation_id == eval);
    CHECK(!out.stop_required);
}

static void initialization(void)
{
    GROUP("initialization/configuration");
    start(2); CHECK(out.inhibit_mask == OM_INHIBIT_ALL && !out.stop_required);
    CHECK(out.sensor[0].state == OM_UNKNOWN && out.sensor[1].state == OM_UNKNOWN);
    CHECK(feed(0, 1, 0, 999, 0) == OM_BACKLOG);
    for (unsigned n = 0; n < 9; ++n) {
        om_config_t c = config(2);
        switch (n) {
        case 0: c.sensor[0].clear_distance_mm = 100; break;
        case 1: c.sensor[1].clear_distance_mm = 99; break;
        case 2: c.sensor[0].stale_timeout_ms = 0; break;
        case 3: c.sensor[1].stale_timeout_ms = HALF; break;
        case 4: c.sensor[0].clear_confirmation_count = 0; break;
        case 5: c.sensor[1].sensor_id = 7; break;
        case 6: c.max_service_gap_ms = 0; break;
        case 7: c.max_service_gap_ms = HALF; break;
        default: c.max_service_gap_ms = UINT32_MAX; break;
        }
        CHECK(!om_init(&m, &c, 0, 1));
        CHECK(send((om_event_t){0}, 0) == OM_BAD_CONFIG);
        CHECK(out.stop_required && out.inhibit_mask == OM_INHIBIT_ALL);
    }
    om_config_t c = config(1);
    CHECK(!om_init(&m, &c, 0, 0)); CHECK(!om_init(&m, NULL, 0, 1));
    CHECK(!om_init(NULL, &c, 0, 1));
    c.sensor[0].sensor_id = 0; c.sensor[1].sensor_id = UINT8_MAX;
    c.sensor[0].block_distance_mm = UINT32_MAX - 1; c.sensor[0].clear_distance_mm = UINT32_MAX;
    c.sensor[0].clear_confirmation_count = UINT32_MAX;
    c.sensor[1].stale_timeout_ms = HALF - 1; c.max_service_gap_ms = HALF - 1;
    CHECK(om_init(&m, &c, 0, UINT64_MAX));
}
static void directional(void)
{
    GROUP("front/rear directional policy");
    start(1); pair(0, 1, 300, 300); CHECK(out.inhibit_mask == 0);
    CHECK(feed(0, 1, 2, 100, 2) == OM_OK);
    CHECK(out.policy_inhibit_mask == (OM_INHIBIT_FORWARD | OM_INHIBIT_PIVOT));
    CHECK(feed(1, 1, 2, 100, 2) == OM_OK); CHECK(out.inhibit_mask == OM_INHIBIT_ALL);
    CHECK(feed(0, 2, 3, 200, 3) == OM_OK);
    CHECK(out.inhibit_mask == (OM_INHIBIT_BACKWARD | OM_INHIBIT_PIVOT));
    CHECK(feed(1, 2, 3, 200, 3) == OM_OK); CHECK(out.inhibit_mask == 0);
    moving(MOTION_INTENT_BACKWARD); CHECK(feed(0, 3, 4, 0, 4) == OM_OK);
    CHECK(!out.stop_required); /* Healthy rear allows a NEW backwards run. */
}
static void hysteresis(void)
{
    GROUP("threshold boundaries/hysteresis");
    start(2); CHECK(feed(0, 0, 1, 150, 1) == OM_OK); CHECK(out.sensor[0].state == OM_UNKNOWN);
    pair(1, 2, 100, 100); CHECK(out.sensor[0].state == OM_BLOCKED);
    pair(2, 3, 200, 200); CHECK(out.sensor[0].state == OM_BLOCKED && out.sensor[0].clear_count == 1);
    pair(3, 4, 199, 101); CHECK(out.sensor[0].clear_count == 0 && out.sensor[1].state == OM_BLOCKED);
    pair(4, 5, 200, 200); pair(5, 6, 200, 200); CHECK(out.inhibit_mask == 0);
    pair(6, 7, 101, 199); CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[0].clear_count == 0);
    pair(7, 8, UINT32_MAX, UINT32_MAX); CHECK(out.inhibit_mask == 0);
    pair(8, 9, 0, 0); CHECK(out.inhibit_mask == OM_INHIBIT_ALL);
}
static void confirmation(void)
{
    GROUP("confirmation counts only new acquisitions");
    start(3); pair(10, 1, 200, 200);
    CHECK(tick(2) == OM_OK); CHECK(out.sensor[0].clear_count == 1);
    CHECK(feed(0, 10, 2, 999, 2) == OM_DUPLICATE); CHECK(out.sensor[0].clear_count == 1);
    CHECK(feed(0, 9, 2, 999, 2) == OM_OUT_OF_ORDER); CHECK(out.sensor[0].clear_count == 1);
    pair(11, 3, 200, 200); CHECK(out.sensor[0].state == OM_UNKNOWN);
    pair(12, 3, 200, 200); CHECK(out.inhibit_mask == 0); /* New IDs, same ms. */
    CHECK(out.sensor[0].clear_count == 3);
    CHECK(tick(4) == OM_OK); CHECK(out.sensor[0].clear_count == 3);
}
static void duplicate_order(void)
{
    GROUP("duplicate/reorder cannot overwrite or refresh");
    start(1); pair(10, 1, 300, 300);
    CHECK(feed(0, 10, 5, 1, 5) == OM_DUPLICATE);
    CHECK(feed(0, 9, 6, 1, 6) == OM_OUT_OF_ORDER);
    CHECK(feed(0, 10 + HALF, 7, 1, 7) == OM_OUT_OF_ORDER);
    CHECK(out.sensor[0].measurement.last_good.acquired_ms == 1);
    CHECK(out.sensor[0].measurement.last_good.distance_mm == 300);
    CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[0].measurement.good_age_ms == 6);
    CHECK(error(0, 8) == OM_OK);
    CHECK(feed(0, 10, 9, 900, 9) == OM_DUPLICATE);
    CHECK(out.sensor[0].state == OM_SENSOR_FAULT && !out.sensor[0].measurement.valid);
}
static void invalid_and_errors(void)
{
    GROUP("invalid measurements/read errors");
    start(2); pair(0, 1, 300, 300); pair(1, 2, 300, 300);
    om_event_t e = sample(0, 2, 3, 999); e.measurement.status = SM_MEAS_INVALID; e.measurement.error = 4;
    CHECK(send(e, 3) == OM_INVALID_SAMPLE);
    CHECK(out.sensor[0].state == OM_UNKNOWN && out.sensor[0].clear_count == 0);
    CHECK(out.sensor[0].measurement.good_fresh && !out.sensor[0].measurement.valid);
    CHECK(feed(0, 3, 4, 150, 4) == OM_OK); CHECK(out.sensor[0].state == OM_UNKNOWN);
    CHECK(error(0, 5) == OM_OK);
    CHECK(out.sensor[0].state == OM_SENSOR_FAULT && out.sensor[0].measurement.error == 33);
    CHECK(feed(0, 4, 6, 300, 6) == OM_OK); CHECK(out.sensor[0].state == OM_UNKNOWN);
    CHECK(feed(0, 5, 7, 300, 7) == OM_OK); CHECK(out.inhibit_mask == 0);
    start(1); CHECK(error(1, 1) == OM_OK);
    CHECK(out.sensor[1].measurement.state == SM_NOT_READY && out.sensor[1].state == OM_SENSOR_FAULT);
    CHECK(feed(1, 0, 2, 100, 2) == OM_OK); CHECK(out.sensor[1].state == OM_BLOCKED);
}
static void stale_none(void)
{
    GROUP("periodic NONE expiry boundary and asymmetric timeouts");
    om_config_t c = config(1); c.sensor[0].stale_timeout_ms = 10;
    init_config(c, 0, 1); pair(0, 1, 300, 300);
    CHECK(tick(10) == OM_OK); CHECK(out.sensor[0].state == OM_CLEAR);
    moving(MOTION_INTENT_FORWARD); CHECK(tick(11) == OM_OK);
    CHECK(out.stop_required && out.sensor[0].state == OM_SENSOR_FAULT && out.sensor[1].state == OM_CLEAR);
    uint32_t barrier = out.sensor[0].barrier_ms;
    CHECK(tick(12) == OM_OK); CHECK(out.sensor[0].barrier_ms == barrier);
    CHECK(tick(51) == OM_OK); CHECK(out.sensor[1].state == OM_SENSOR_FAULT);
}
static void age_before_ingest(void)
{
    GROUP("expiry cannot be hidden by an arriving sample");
    start(1); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
    CHECK(feed(0, 1, 51, 300, 51) == OM_BACKLOG);
    CHECK(out.stop_required && out.sensor[0].barrier_ms == 51);
    CHECK(out.sensor[1].state == OM_SENSOR_FAULT);
    pair(1, 52, 300, 300); CHECK(out.policy_inhibit_mask == 0 && out.stop_required);
    CHECK(out.inhibit_mask == OM_INHIBIT_ALL);
}
static void barriers(void)
{
    GROUP("recovery barrier/backlog");
    start(2); pair(0, 1, 300, 300); pair(1, 2, 300, 300);
    CHECK(error(0, 5) == OM_OK);
    CHECK(feed(0, 2, 4, 900, 6) == OM_BACKLOG);
    CHECK(feed(0, 3, 5, 900, 6) == OM_BACKLOG);
    CHECK(out.sensor[0].measurement.last_good.sample_id == 1 && out.sensor[0].barrier_ms == 5);
    CHECK(feed(0, 2, 6, 300, 6) == OM_OK); CHECK(out.sensor[0].clear_count == 1);
    CHECK(feed(0, 3, 7, 300, 7) == OM_OK); CHECK(out.sensor[0].state == OM_CLEAR);
    /* Rejected backlog did not poison ordering watermark. */
}
static void continuity(void)
{
    GROUP("sensor continuity latch and explicit reset");
    start(1); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
    CHECK(send((om_event_t){.type = OM_EVENT_CONTINUITY_LOST, .continuity_mask = OM_SOURCE_REAR}, 2) == OM_RESTRICTED);
    CHECK(out.stop_required && out.sensor[1].state == OM_SENSOR_FAULT);
    CHECK(feed(1, 1, 3, 300, 3) == OM_RESTRICTED);
    CHECK(send((om_event_t){.type = OM_EVENT_STREAM_RESET, .sensor_id = 9}, 4) == OM_BAD_INPUT);
    CHECK(reset(1, 5) == OM_OK); CHECK(out.context_generation == 1 && out.stop_required);
    CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[1].state == OM_UNKNOWN);
    CHECK(feed(1, 0, 5, 300, 5) == OM_BACKLOG);
    CHECK(feed(1, 0, 6, 300, 6) == OM_OK); CHECK(out.policy_inhibit_mask == 0 && out.stop_required);
    ack(6);
}
static void global_continuity(void)
{
    GROUP("global continuity cannot be cleared by source resets");
    start(1); pair(0, 1, 300, 300);
    CHECK(send((om_event_t){.type = OM_EVENT_CONTINUITY_LOST, .continuity_mask = OM_SOURCE_GLOBAL}, 2) == OM_RESTRICTED);
    CHECK(reset(0, 3) == OM_RESTRICTED); CHECK(reset(1, 3) == OM_RESTRICTED);
    CHECK(feed(0, 0, 4, 300, 4) == OM_RESTRICTED); CHECK(feed(1, 0, 4, 300, 4) == OM_RESTRICTED);
    CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[1].state == OM_CLEAR);
    CHECK(out.inhibit_mask == OM_INHIBIT_ALL && (out.incident_reasons & OM_R_CONTINUITY));
    init_config(config(1), 5, 2); pair(0, 6, 300, 300); CHECK(out.inhibit_mask == 0);
}
static void service_gap(void)
{
    GROUP("service-gap latch/reinit");
    om_config_t c = config(1); c.max_service_gap_ms = 10;
    init_config(c, 0, 1); pair(0, 1, 300, 300);
    CHECK(tick(11) == OM_OK); /* Exact maximum is allowed. */
    moving(MOTION_INTENT_FORWARD); CHECK(feed(0, 1, 22, 300, 22) == OM_BACKLOG);
    CHECK(out.incident_reasons & OM_R_SERVICE_GAP); CHECK(out.stop_required);
    CHECK(out.sensor[0].clear_count == 0 && out.sensor[1].barrier_ms == 22);
    CHECK(tick(23) == OM_RESTRICTED); CHECK(out.sensor[0].barrier_ms == 22);
    CHECK(feed(0, 1, 24, 300, 24) == OM_RESTRICTED); CHECK(feed(1, 1, 24, 300, 24) == OM_RESTRICTED);
    CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[1].state == OM_CLEAR);
    ack(24); CHECK(out.inhibit_mask == OM_INHIBIT_ALL);
    init_config(c, 25, 2); CHECK(out.sensor[0].state == OM_UNKNOWN);
    pair(0, 26, 300, 300); CHECK(out.inhibit_mask == 0);
}
static void wraps(void)
{
    GROUP("sequence/time wrap and half-range");
    init_config(config(1), UINT32_MAX - 5, 1);
    pair(UINT32_MAX, UINT32_MAX - 4, 300, 300); pair(0, 1, 300, 300);
    CHECK(out.inhibit_mask == 0 && out.sensor[0].measurement.last_good.sample_id == 0);
    CHECK(feed(0, HALF, 2, 1, 2) == OM_OUT_OF_ORDER);
    CHECK(error(0, 3) == OM_OK); CHECK(feed(0, 1, 4, 300, 4) == OM_OK);
    init_config(config(1), UINT32_MAX - 20, 2);
    CHECK(error(0, UINT32_MAX - 15) == OM_OK);
    CHECK(feed(0, 0, 4, 300, 16) == OM_OK); CHECK(out.sensor[0].state == OM_CLEAR);
    start(1); CHECK(feed(0, 0, 0, 300, HALF) == OM_BAD_TIME);
    CHECK(out.incident_reasons & OM_R_BAD_TIME);
    start(1); CHECK(feed(0, 0, 1 - HALF, 300, 1) == OM_BAD_INPUT);
    CHECK(out.sensor[0].state == OM_SENSOR_FAULT);
    start(1); pair(0, 2, 300, 300); CHECK(tick(1) == OM_BAD_TIME);
    CHECK(tick(3) == OM_BAD_TIME); /* Clock fault requires full reinit. */
}
static void barrier_expiry(void)
{
    GROUP("barrier lifetime cannot wrap into freshness");
    om_config_t c = config(1); c.max_service_gap_ms = HALF - 1;
    init_config(c, 0, 1); CHECK(tick(HALF - 1) == OM_OK); CHECK(tick(HALF) == OM_OK);
    CHECK(out.sensor[0].reasons & OM_R_BARRIER_EXPIRED);
    CHECK(feed(0, 0, HALF + 1, 300, HALF + 1) == OM_RESTRICTED);
    CHECK(reset(0, HALF + 2) == OM_OK);
    CHECK(feed(0, 0, HALF + 3, 300, HALF + 3) == OM_OK);
    CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[1].state == OM_SENSOR_FAULT);
}
static void pivots(void)
{
    GROUP("pivot coverage and both-source restriction");
    for (unsigned intent = MOTION_INTENT_TURN_LEFT; intent <= MOTION_INTENT_TURN_RIGHT; ++intent) {
        om_config_t c = config(1); c.pivot_coverage_verified = false;
        init_config(c, 0, 1); pair(0, 1, 300, 300);
        CHECK(out.policy_inhibit_mask == OM_INHIBIT_PIVOT);
        moving((motion_intent_t)intent); CHECK(tick(2) == OM_OK);
        CHECK(out.stop_required && (out.stop_reasons & OM_R_COVERAGE));
        start(1); pair(0, 1, 300, 300); moving((motion_intent_t)intent); CHECK(tick(2) == OM_OK);
        CHECK(!out.stop_required); CHECK(feed(1, 1, 3, 100, 3) == OM_OK); CHECK(out.stop_required);
    }
}
static void stop_conditions(void)
{
    GROUP("STOP for every affected restriction during motion");
    for (unsigned kind = 0; kind < 8; ++kind) {
        start(1); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
        switch (kind) {
        case 0: CHECK(feed(0, 1, 2, 100, 2) == OM_OK); break;
        case 1: CHECK(error(1, 2) == OM_OK); break; /* Rear fault blocks forward too. */
        case 2: { om_event_t e = sample(0, 1, 2, 300); e.measurement.status = SM_MEAS_INVALID;
                  CHECK(send(e, 2) == OM_INVALID_SAMPLE); break; }
        case 3: CHECK(tick(51) == OM_OK); break;
        case 4: CHECK(send((om_event_t){.type = (om_event_type_t)99}, 2) == OM_BAD_INPUT); break;
        case 5: CHECK(tick(0) == OM_BAD_TIME); break;
        case 6: CHECK(reset(0, 2) == OM_OK); break;
        default: CHECK(tick(102) == OM_RESTRICTED); break;
        }
        CHECK(out.stop_required && out.stop_id == 1 && out.inhibit_mask == OM_INHIBIT_ALL);
        CHECK(out.stop_reasons != 0);
    }
    start(1); moving(MOTION_INTENT_FORWARD); CHECK(tick(1) == OM_OK); CHECK(out.stop_required);
    start(1); CHECK(error(0, 1) == OM_OK); CHECK(!out.stop_required); /* Idle fault restricts only. */
}
static void acknowledgement(void)
{
    GROUP("STOP proof identity/freshness/off-state");
    start(1); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
    CHECK(feed(0, 1, 2, 100, 2) == OM_OK);
    om_stop_proof_t p = proof(); CHECK(!om_ack_stopped(&m, &p, 2, &out)); /* Still active. */
    idle(); CHECK(tick(3) == OM_OK); p = proof();
    for (unsigned k = 0; k < 10; ++k) {
        om_stop_proof_t bad = p;
        switch (k) {
        case 0: ++bad.context_generation; break;
        case 1: ++bad.stop_id; break;
        case 2: --bad.evaluation_id; break;
        case 3: --bad.verified_at_ms; break;
        case 4: bad.output_safe_off = false; break;
        case 5: bad.pi_safe_off = false; break;
        case 6: bad.authority_revoked = false; break;
        case 7: bad.stationary_qualified = false; break;
        case 8: bad.no_motion_active = false; break;
        default: bad.no_motion_queued = false; break;
        }
        CHECK(!om_ack_stopped(&m, &bad, 3, &out)); CHECK(out.stop_required);
        CHECK(out.evaluation_id == p.evaluation_id);
    }
    CHECK(!om_ack_stopped(&m, NULL, 3, &out));
    CHECK(!om_ack_stopped(&m, &p, 4, &out)); CHECK(out.sensor[0].measurement.good_age_ms == 1);
    CHECK(!om_ack_stopped(&m, &p, 3, NULL));
    CHECK(om_ack_stopped(&m, &p, 3, &out)); CHECK(out.evaluation_id == p.evaluation_id);
    CHECK(out.inhibit_mask == (OM_INHIBIT_FORWARD | OM_INHIBIT_PIVOT));
    CHECK(!om_ack_stopped(&m, &p, 3, &out));
    CHECK(feed(0, 2, 4, 300, 4) == OM_OK); CHECK(out.inhibit_mask == 0 && !out.stop_required);
}
static void persistence_and_replay(void)
{
    GROUP("STOP persistence/no automatic resume/lifecycle replay");
    start(1); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
    CHECK(feed(0, 1, 2, 100, 2) == OM_OK); idle(); CHECK(tick(3) == OM_OK);
    om_stop_proof_t old = proof();
    om_stop_proof_t lifecycle_old = old;
    CHECK(feed(0, 2, 4, 300, 4) == OM_OK); CHECK(out.stop_required && out.policy_inhibit_mask == 0);
    CHECK(!om_ack_stopped(&m, &old, 4, &out)); ack(4);
    moving(MOTION_INTENT_FORWARD); CHECK(feed(0, 3, 5, 100, 5) == OM_OK);
    CHECK(out.stop_id == 2); idle(); CHECK(tick(6) == OM_OK);
    old = proof(); CHECK(om_ack_stopped(&m, &old, 6, &out));
    /* Deliberately reproduce the ID/time values; generation alone rejects old proof. */
    init_config(config(1), 0, 2); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
    CHECK(feed(0, 1, 2, 100, 2) == OM_OK); idle(); CHECK(tick(3) == OM_OK);
    om_stop_proof_t current = proof();
    CHECK(lifecycle_old.stop_id == current.stop_id && lifecycle_old.evaluation_id == current.evaluation_id);
    CHECK(lifecycle_old.verified_at_ms == current.verified_at_ms);
    CHECK(!om_ack_stopped(&m, &lifecycle_old, 3, &out)); CHECK(om_ack_stopped(&m, &current, 3, &out));
    CHECK(out.inhibit_mask != 0); /* ACK did not clear obstacle. */
}
static void invalid_inputs(void)
{
    GROUP("malformed input latches until explicit recovery");
    for (unsigned k = 0; k < 5; ++k) {
        start(1); pair(0, 1, 300, 300); om_event_t e = sample(0, 1, 2, 300);
        switch (k) {
        case 0: e.measurement.status = SM_MEAS_UNKNOWN; break;
        case 1: e.measurement.status = (sm_measurement_status_t)99; break;
        case 2: e.measurement.error = 1; break;
        case 3: e.measurement.acquired_ms = 3; break;
        default: e.type = OM_EVENT_READ_ERROR; e.error = 0; break;
        }
        CHECK(send(e, 2) == OM_BAD_INPUT); CHECK(out.sensor[0].state == OM_SENSOR_FAULT);
        CHECK(feed(0, 2, 3, 300, 3) == OM_RESTRICTED);
        CHECK(reset(0, 4) == OM_OK); CHECK(feed(0, 0, 5, 300, 5) == OM_OK);
        CHECK(out.inhibit_mask == 0);
    }
    for (unsigned k = 0; k < 5; ++k) {
        start(1); pair(0, 1, 300, 300); om_event_t e = sample(0, 1, 2, 300);
        switch (k) {
        case 0: e.sensor_id = 250; break;
        case 1: e.measurement.sensor_id = 9; break;
        case 2: e.type = (om_event_type_t)-1; break;
        case 3: e.type = OM_EVENT_CONTINUITY_LOST; e.continuity_mask = 0; break;
        default: e.type = OM_EVENT_CONTINUITY_LOST; e.continuity_mask = 8; break;
        }
        CHECK(send(e, 2) == OM_BAD_INPUT); CHECK(out.incident_reasons & OM_R_BAD_INPUT);
        CHECK(tick(3) == OM_RESTRICTED); CHECK(reset(0, 4) == OM_RESTRICTED);
        CHECK(out.inhibit_mask == OM_INHIBIT_ALL);
    }
    start(1); pair(0, 1, 300, 300);
    motion = (om_motion_context_t){.intent = MOTION_INTENT_STOP, .motion_possible = true};
    CHECK(tick(2) == OM_BAD_INPUT); CHECK(out.stop_required);
    start(1); motion.intent = (motion_intent_t)99;
    CHECK(tick(1) == OM_BAD_INPUT); CHECK(out.stop_required);
    start(1); pair(0, 2, 300, 300);
    CHECK(feed(0, 1, 1, 300, 3) == OM_BAD_INPUT); /* New ID, acquisition regresses. */
    CHECK(out.sensor[0].state == OM_SENSOR_FAULT);
}
static void bad_storage_and_limits(void)
{
    GROUP("null/inconsistent output and counter boundaries");
    om_t zero = {0}; CHECK(!om_get(&zero, &out)); CHECK(out.stop_required && out.inhibit_mask == OM_INHIBIT_ALL);
    CHECK(!om_get(NULL, &out)); CHECK(!om_get(NULL, NULL));
    CHECK(om_update(NULL, NULL, &out) == OM_NOT_INITIALIZED);
    CHECK(!om_ack_stopped(NULL, NULL, 0, &out));
    start(1); CHECK(om_update(&m, NULL, &out) == OM_BAD_INPUT); CHECK(out.stop_required);
    om_stop_proof_t rejected = proof();
    CHECK(!om_ack_stopped(&m, &rejected, out.evaluated_at_ms, &out));
    start(1); om_input_t in = {.now_ms = 1};
    CHECK(om_update(&m, &in, NULL) == OM_BAD_INPUT); CHECK(om_get(&m, &out)); CHECK(out.stop_required);
    start(1); pair(0, 1, 300, 300); m.output.inhibit_mask = OM_INHIBIT_ALL;
    CHECK(!om_get(&m, &out)); CHECK(tick(2) == OM_RESTRICTED); CHECK(out.stop_required);
    CHECK(out.incident_reasons & OM_R_CONTEXT);
    start(1); m.source[0].output.state = (om_state_t)99;
    CHECK(tick(1) == OM_RESTRICTED); CHECK(out.inhibit_mask == OM_INHIBIT_ALL);
    /* White-box fault injection only into monitor storage, never sm_t internals. */
    start(1); m.output.evaluation_id = UINT32_MAX;
    CHECK(tick(1) == OM_ID_EXHAUSTED); CHECK(out.stop_required);
    start(1); pair(0, 1, 300, 300); m.output.stop_id = UINT32_MAX;
    moving(MOTION_INTENT_FORWARD); CHECK(feed(0, 1, 2, 0, 2) == OM_RESTRICTED);
    CHECK(out.stop_id == UINT32_MAX && (out.incident_reasons & OM_R_ID_EXHAUSTED));
    om_config_t c = config(UINT32_MAX); init_config(c, 0, 2);
    m.source[0].output.clear_count = UINT32_MAX - 1;
    m.output.sensor[0].clear_count = UINT32_MAX - 1;
    CHECK(feed(0, 0, 1, UINT32_MAX, 1) == OM_OK);
    CHECK(out.sensor[0].state == OM_CLEAR && out.sensor[0].clear_count == UINT32_MAX);
}
static void delayed_and_no_deferred_ack(void)
{
    GROUP("delayed stale delivery and no deferred ACK");
    start(1); CHECK(feed(0, 0, 1, 300, 51) == OM_STALE_SAMPLE);
    CHECK(out.sensor[0].state == OM_SENSOR_FAULT && !out.sensor[0].measurement.have_good);
    CHECK(feed(0, 1, 52, 300, 52) == OM_OK); CHECK(out.sensor[0].state == OM_CLEAR);
    start(1); pair(0, 1, 300, 300); moving(MOTION_INTENT_FORWARD);
    CHECK(error(0, 2) == OM_OK);
    om_stop_proof_t early = proof(); early.stationary_qualified = false;
    CHECK(!om_ack_stopped(&m, &early, 2, &out));
    idle(); CHECK(tick(3) == OM_OK); early.stationary_qualified = true;
    CHECK(!om_ack_stopped(&m, &early, 3, &out)); CHECK(out.stop_required);
    om_stop_proof_t p = proof(); CHECK(om_ack_stopped(&m, &p, 3, &out));
    CHECK(out.inhibit_mask == OM_INHIBIT_ALL); /* Fault survives STOP acknowledgement. */
    CHECK(feed(0, 1, 4, 300, 4) == OM_OK);
    CHECK(!out.stop_required && out.inhibit_mask == 0); /* Eligibility only, never authority. */
    moving(MOTION_INTENT_FORWARD); CHECK(tick(5) == OM_OK); CHECK(!out.stop_required);
    CHECK(error(0, 6) == OM_OK); idle(); CHECK(tick(7) == OM_OK); p = proof();
    CHECK(tick(6) == OM_BAD_TIME); CHECK(!om_ack_stopped(&m, &p, 7, &out));
}
static void provider_boundary(void)
{
    GROUP("mock FIFO/sticky continuity notification race");
    om_mock_provider_t p = {0};
    om_event_t read = {.type = OM_EVENT_READ_ERROR, .sensor_id = 7, .error = 33};
    CHECK(om_mock_push(&p, read, OM_SOURCE_FRONT));
    CHECK(om_mock_push(&p, sample(0, 0, 1, 300), OM_SOURCE_FRONT));
    start(1); CHECK(send(om_mock_claim(&p), 2) == OM_OK);
    CHECK(send(om_mock_claim(&p), 3) == OM_BACKLOG); CHECK(out.sensor[0].state == OM_SENSOR_FAULT);
    om_mock_loss(&p, OM_SOURCE_FRONT);
    om_event_t notification = om_mock_claim(&p);
    om_mock_loss(&p, OM_SOURCE_FRONT); /* New overflow while old notification is processed. */
    CHECK(send(notification, 4) == OM_RESTRICTED);
    CHECK(p.sticky == OM_SOURCE_FRONT);
    CHECK(om_mock_claim(&p).continuity_mask == OM_SOURCE_FRONT);
    for (unsigned i = 0; i < 4; ++i) CHECK(om_mock_push(&p, sample(1, i, 5, 300), OM_SOURCE_REAR));
    CHECK(!om_mock_push(&p, sample(1, 5, 5, 300), OM_SOURCE_REAR));
    CHECK(p.sticky == OM_SOURCE_REAR && p.count == 4);
    CHECK(!om_mock_push(&p, read, OM_SOURCE_FRONT)); /* Caller retains read, explicit failure. */
    CHECK(om_mock_claim(&p).continuity_mask == (OM_SOURCE_REAR | OM_SOURCE_GLOBAL));
    for (unsigned i = 0; i < 4; ++i) CHECK(om_mock_claim(&p).measurement.sample_id == i);
    CHECK(om_mock_push(&p, read, OM_SOURCE_FRONT)); CHECK(om_mock_claim(&p).type == OM_EVENT_READ_ERROR);
    CHECK(om_mock_claim(&p).type == OM_EVENT_NONE);
}
int main(void)
{
    initialization(); directional(); hysteresis(); confirmation(); duplicate_order();
    invalid_and_errors(); stale_none(); age_before_ingest(); barriers(); continuity();
    global_continuity(); service_gap(); wraps(); barrier_expiry(); pivots();
    stop_conditions(); acknowledgement(); persistence_and_replay(); invalid_inputs();
    bad_storage_and_limits(); delayed_and_no_deferred_ack(); provider_boundary();
    printf("PASS obstacle_monitor: %u groups / %u checks (synthetic host fixtures only)\n", groups, checks);
    return 0;
}

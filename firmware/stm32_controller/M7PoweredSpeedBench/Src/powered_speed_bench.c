#include "powered_speed_bench.h"
volatile powered_speed_status_t g_m71c_status, g_m71c_snapshot;
volatile uint32_t g_m71c_snapshot_request;
volatile powered_speed_trace_t g_m71c_trace;

static uint32_t begin_sequence(volatile uint32_t *p)
{
    uint32_t n = *p;
    if ((n & 1u) == 0) ++n;
    *p = n; __DMB(); return n;
}
static void end_sequence(volatile uint32_t *p, uint32_t n) { __DMB(); *p = n + 1u; }
static void publish(volatile powered_speed_status_t *out, const powered_speed_status_t *s, uint32_t id)
{
    uint32_t seq = begin_sequence(&out->motor.base.publish_seq);
    /* Character copies are alias-safe. Never overwrite the in-progress sequence. */
    volatile unsigned char *dst = (volatile unsigned char *)out;
    const unsigned char *src = (const unsigned char *)s;
    const size_t off = offsetof(powered_speed_status_t, motor.base.publish_seq);
    for (size_t i = 0; i < sizeof(*out); ++i)
        if (i < off || i >= off + sizeof(uint32_t)) dst[i] = src[i];
    out->motor.base.snapshot_id = id;
    end_sequence(&out->motor.base.publish_seq, seq);
}
static void speeds(powered_speed_bench_t *b, uint32_t now, bool force)
{
    encoder_speed_t *estimators[2] = {&b->wheels.right_a, &b->wheels.left_b};
    for (unsigned i = 0; i < 2; ++i) {
        const dual_encoder_status_t *r = &b->execution.status.base.encoder[i];
        /* New producer samples only; invalid/fatal state must invalidate at once. */
        if (force || r->samples != b->last_samples[i] || r->valid != 1 || r->error != 0 || r->faults != 0) {
            encoder_speed_sample_t s = {r->position,r->delta,r->tick_ms,r->samples,r->valid,r->error,r->faults};
            (void)encoder_speed_update(estimators[i], &s);
            b->last_samples[i] = r->samples;
        }
    }
    wheel_speed_result_t result;
    wheel_speed_get(&b->wheels, now, &result);
    b->status.right_a = result.right_a; b->status.left_b = result.left_b;
    b->status.motor = b->execution.status;
    b->status.motor.base.version = PS_VERSION; b->status.motor.base.profile_id = PS_PROFILE;
    b->status.motor.base.allow_vm = 1;
}
static void record(powered_speed_bench_t *b, uint32_t now)
{
    volatile powered_speed_trace_t *t = &g_m71c_trace;
    uint32_t seq = begin_sequence(&t->publish_seq);
    if (t->count < PS_TRACE_CAPACITY) {
        powered_speed_record_t r = {
            now, b->status.motor.base.state, b->status.motor.active_motor, b->status.motor.run_sequence,
            b->status.motor.termination_reason, b->status.motor.base.faults,
            b->status.motor.base.compare_a, b->status.motor.base.compare_b,
            b->status.motor.base.encoder[0].position, b->status.motor.base.encoder[1].position,
            b->status.right_a, b->status.left_b
        };
        t->records[t->count] = r; ++t->count;
    } else ++t->dropped; /* Never overwrite old evidence or affect motor execution. */
    t->end_ms = now;
    end_sequence(&t->publish_seq, seq);
    b->trace_last_ms = now; b->trace_state = b->status.motor.base.state;
}
static void trace(powered_speed_bench_t *b, uint32_t now)
{
    volatile powered_speed_trace_t *t = &g_m71c_trace;
    const calibration_status_t *s = &b->status.motor;
    if (s->run_started != 0 && s->run_sequence != b->last_run) {
        b->last_run = s->run_sequence; b->tracing = true; b->terminated = false;
        uint32_t seq = begin_sequence(&t->publish_seq);
        ++t->generation; if (t->generation == 0) ++t->generation;
        t->run_sequence = s->run_sequence; t->count = t->complete = t->dropped = 0;
        t->start_ms = s->run_start_ms; t->end_ms = now;
        t->termination_ms = t->termination_reason = 0;
        end_sequence(&t->publish_seq, seq);
        record(b, now); /* Capture accepted RUNNING state without a probe delay. */
    }
    if (!b->tracing) return;
    bool ended = s->run_ended != 0 && !b->terminated;
    if (ended) {
        uint32_t seq = begin_sequence(&t->publish_seq);
        t->termination_ms = s->run_end_ms; t->termination_reason = s->termination_reason;
        end_sequence(&t->publish_seq, seq); b->terminated = true;
    }
    if (ended || b->trace_state != s->base.state || (uint32_t)(now - b->trace_last_ms) >= PS_TRACE_PERIOD_MS)
        record(b, now);
    if (b->terminated && (uint32_t)(now - t->termination_ms) >= PS_TRACE_POST_MS) {
        uint32_t seq = begin_sequence(&t->publish_seq);
        t->complete = 1; end_sequence(&t->publish_seq, seq); b->tracing = false;
    }
}
static void diagnostics(powered_speed_bench_t *b)
{
    b->status.trace_generation = g_m71c_trace.generation;
    b->status.trace_count = g_m71c_trace.count; b->status.trace_complete = g_m71c_trace.complete;
    b->status.trace_dropped = g_m71c_trace.dropped;
    publish(&g_m71c_status, &b->status, 0);
    uint32_t id = g_m71c_snapshot_request;
    if (id != 0 && id != b->last_snapshot) {
        b->last_snapshot = id; publish(&g_m71c_snapshot, &b->status, id);
    }
}
bool powered_speed_init(powered_speed_bench_t *b, uint32_t now)
{
    dual_hw_force_safe();
    if (b == NULL) return false;
    *b = (powered_speed_bench_t){0};
    g_m71c_status = (powered_speed_status_t){0}; g_m71c_snapshot = (powered_speed_status_t){0};
    g_m71c_snapshot_request = 0;
    /* No large temporary zero-initializer on the small embedded stack. Old records
       are inaccessible: count=0. Header publication is guarded at initialization. */
    uint32_t seq = begin_sequence(&g_m71c_trace.publish_seq);
    g_m71c_trace.version = PS_VERSION; g_m71c_trace.profile_id = PS_PROFILE; g_m71c_trace.allow_vm = 1;
    g_m71c_trace.generation = g_m71c_trace.run_sequence = g_m71c_trace.count = g_m71c_trace.complete = 0;
    g_m71c_trace.capacity = PS_TRACE_CAPACITY; g_m71c_trace.period_ms = PS_TRACE_PERIOD_MS;
    g_m71c_trace.start_ms = g_m71c_trace.end_ms = g_m71c_trace.termination_ms = 0;
    g_m71c_trace.termination_reason = g_m71c_trace.dropped = g_m71c_trace.reserved = 0;
    end_sequence(&g_m71c_trace.publish_seq, seq);
    wheel_speed_config_t c = wheel_speed_defaults();
    c.right_a.max_gap_ms = c.left_b.max_gap_ms = DUAL_MAX_GAP_MS;
    c.right_a.stale_ms = c.left_b.stale_ms = DUAL_MAX_GAP_MS;
    bool ok = wheel_speed_init(&b->wheels, &c);
    bool hardware = calibration_init(&b->execution, now); /* Tested engine, no automatic enable/run. */
    if (!ok) calibration_fatal(&b->execution, now);
    b->status.init_state = ok && hardware ? 1u : 0u;
    b->status.trace_capacity = PS_TRACE_CAPACITY; b->status.trace_period_ms = PS_TRACE_PERIOD_MS;
    speeds(b, now, true); diagnostics(b); return b->status.init_state == 1;
}
void powered_speed_step(powered_speed_bench_t *b, uint32_t now)
{
    if (b == NULL) { dual_hw_force_safe(); return; }
    calibration_step(&b->execution, now); /* STOP/deadlines/faults FIRST; no new motor logic. */
    speeds(b, now, false); trace(b, now); diagnostics(b);
}
void powered_speed_fatal(powered_speed_bench_t *b, uint32_t now)
{
    if (b == NULL) { dual_hw_force_safe(); return; }
    calibration_fatal(&b->execution, now); speeds(b, now, true); trace(b, now); diagnostics(b);
}

#include "speed_bench.h"
volatile speed_bench_status_t g_m71b_status, g_m71b_snapshot;
volatile uint32_t g_m71b_snapshot_request;

static encoder_speed_sample_t input(const dual_encoder_status_t *r)
{
    encoder_speed_sample_t s = {r->position,r->delta,r->tick_ms,r->samples,r->valid,r->error,r->faults};
    return s;
}
static void update(speed_bench_t *b)
{
    encoder_speed_sample_t a = input(&b->status.raw[0]), c = input(&b->status.raw[1]);
    wheel_speed_update(&b->wheels, &a, &c);
}
static void encoder_fault(speed_bench_t *b, unsigned i)
{
    dual_encoder_status_t *r = &b->status.raw[i];
    r->valid = 0; r->delta = 0;
    r->faults |= r->error == D_GAP_ERROR ? DE_GAP : r->error >= D_HW_ERROR ? DE_HW : DE_ARITH;
    b->status.faults |= i == 0 ? DF_ENCODER_A : DF_ENCODER_B;
}
static void publish(volatile speed_bench_status_t *out, const speed_bench_status_t *s, uint32_t id)
{
    uint32_t seq = out->publish_seq;
    if ((seq & 1u) == 0) ++seq;
    out->publish_seq = seq; __DMB();
    out->version = SPEED_VERSION; out->profile_id = 1; out->allow_vm = 0;
    out->init_state = s->init_state; out->snapshot_id = id; out->tick_ms = s->tick_ms;
    out->motor_disabled = s->motor_disabled; out->compare_a = s->compare_a; out->compare_b = s->compare_b;
    out->faults = s->faults; out->poll_ms = s->poll_ms; out->window_ms = s->window_ms;
    out->cpr_a = s->cpr_a; out->cpr_b = s->cpr_b; out->reserved = 0;
    out->raw[0] = s->raw[0]; out->raw[1] = s->raw[1];
    out->right_a = s->right_a; out->left_b = s->left_b;
    __DMB(); out->publish_seq = seq + 1u;
}
static void diagnostics(speed_bench_t *b, uint32_t now)
{
    wheel_speed_result_t result;
    wheel_speed_get(&b->wheels, now, &result);
    b->status.right_a = result.right_a; b->status.left_b = result.left_b;
    b->status.tick_ms = now;
    /* Commanded software state, NOT physical STBY/current feedback. */
    b->status.motor_disabled = !b->motor.enabled && !b->motor.running ? 1u : 0u;
    b->status.compare_a = TIM4->CCR1; b->status.compare_b = TIM4->CCR2;
    publish(&g_m71b_status, &b->status, 0);
    uint32_t id = g_m71b_snapshot_request;
    if (id != 0 && id != b->last_snapshot) {
        b->last_snapshot = id; publish(&g_m71b_snapshot, &b->status, id);
    }
}
bool speed_bench_init(speed_bench_t *b, uint32_t now)
{
    dual_hw_force_safe();
    if (b == NULL) return false;
    *b = (speed_bench_t){0}; b->last_poll = now;
    g_m71b_status = (speed_bench_status_t){0}; g_m71b_snapshot = (speed_bench_status_t){0};
    g_m71b_snapshot_request = 0;
    wheel_speed_config_t c = wheel_speed_defaults();
    /* Share the established acquisition limits, not a new competing policy. */
    c.right_a.max_gap_ms = c.left_b.max_gap_ms = DUAL_MAX_GAP_MS;
    c.right_a.stale_ms = c.left_b.stale_ms = DUAL_MAX_GAP_MS;
    if (!wheel_speed_init(&b->wheels, &c)) b->status.faults |= DF_PLATFORM;
    b->status.poll_ms = DUAL_POLL_MS; b->status.window_ms = c.right_a.window_ms;
    b->status.cpr_a = c.right_a.cpr; b->status.cpr_b = c.left_b.cpr;
    if (!dual_motor_init(&b->motor, false)) b->status.faults |= DF_MOTOR;
    dual_motor_disable(&b->motor);
    for (unsigned i = 0; i < 2; ++i) {
        dual_encoder_status_t *r = &b->status.raw[i]; r->tick_ms = now;
        se_error_t error = i == 0 ? stm32_encoder_init(&b->adapters[i]) : dual_encoder_b_init(&b->adapters[i]);
        if (error != SE_OK) r->error = D_HW_ERROR | (uint32_t)error;
        else if (!stm32_encoder_read(&b->adapters[i], &r->raw)) r->error = D_HW_ERROR;
        else r->error = (uint32_t)encoder_count_reset(&b->counters[i], i == 0 ? 32 : 16, r->raw);
        r->valid = r->error == 0 ? 1u : 0u;
        if (r->error != 0) encoder_fault(b, i);
    }
    update(b); b->status.init_state = b->status.faults == 0 ? 1u : 0u;
    diagnostics(b, now); return b->status.init_state == 1;
}
static void sample(speed_bench_t *b, uint32_t now)
{
    uint32_t gap = now - b->last_poll;
    if (gap < DUAL_POLL_MS) return;
    b->last_poll = now;
    for (unsigned i = 0; i < 2; ++i) {
        dual_encoder_status_t *r = &b->status.raw[i];
        ++r->samples; r->tick_ms = now; r->gap_ms = gap; r->delta = 0;
        if (!b->adapters[i].ready || !stm32_encoder_read(&b->adapters[i], &r->raw)) {
            if (r->error == 0) r->error = D_HW_ERROR;
        } else if (r->error == 0) {
            r->error = gap > DUAL_MAX_GAP_MS ? D_GAP_ERROR :
                (uint32_t)encoder_count_sample(&b->counters[i], r->raw);
            r->position = b->counters[i].position;
            if (r->error == 0) r->delta = b->counters[i].delta;
        }
        r->valid = r->error == 0 ? 1u : 0u;
        if (r->error != 0) encoder_fault(b, i);
    }
    update(b); /* Encoder faults stay latched, matching the existing bench policy. */
}
void speed_bench_step(speed_bench_t *b, uint32_t now)
{
    if (b == NULL) { dual_hw_force_safe(); return; }
    dual_motor_disable(&b->motor); /* Always OFF, even while counts keep arriving. */
    sample(b, now); diagnostics(b, now);
}
void speed_bench_fatal(speed_bench_t *b, uint32_t now)
{
    dual_hw_force_safe();
    if (b == NULL) return;
    dual_motor_disable(&b->motor); b->status.faults |= DF_PLATFORM;
    for (unsigned i = 0; i < 2; ++i) {
        b->status.raw[i].error = D_PLATFORM_ERROR;
        b->status.raw[i].faults |= DE_PLATFORM;
        encoder_fault(b, i);
    }
    update(b); diagnostics(b, now);
}

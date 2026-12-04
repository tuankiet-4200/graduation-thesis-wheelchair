#include "dual_bench.h"
m6_mailbox_t g_m64_input;
volatile dual_status_t g_m64_status, g_m64_snapshot;
volatile uint32_t g_m64_snapshot_request;

static void off(dual_bench_t *b, uint32_t state, uint32_t reason)
{
    dual_motor_disable(&b->motor);
    b->status.state = state;
    b->status.reason = reason;
}

static void fault(dual_bench_t *b, uint32_t flags)
{
    b->status.faults |= flags;
    off(b, M6_FAULT, M6_HW_ERROR);
}

static void encoder_fault(dual_bench_t *b, unsigned i)
{
    dual_encoder_status_t *e = &b->status.encoder[i];
    e->valid = 0;
    e->delta = 0;
    e->faults |= e->error == D_GAP_ERROR ? DE_GAP : e->error >= D_HW_ERROR ? DE_HW : DE_ARITH;
    fault(b, i == 0 ? DF_ENCODER_A : DF_ENCODER_B);
}

static void publish(volatile dual_status_t *out, const dual_status_t *s, uint32_t id)
{
    uint32_t seq = out->publish_seq;
    if ((seq & 1u) == 0) ++seq;
    out->publish_seq = seq;
    __DMB();
    out->version = s->version; out->profile_id = s->profile_id; out->allow_vm = s->allow_vm;
    out->state = s->state; out->reason = s->reason;
    out->acknowledged = s->acknowledged; out->last_sequence = s->last_sequence;
    out->enabled = s->enabled; out->running = s->running;
    out->requested_a = s->requested_a; out->requested_b = s->requested_b;
    out->compare_a = s->compare_a; out->compare_b = s->compare_b; out->tick_ms = s->tick_ms;
    out->encoder[0] = s->encoder[0]; out->encoder[1] = s->encoder[1];
    out->faults = s->faults; out->motor_faults = s->motor_faults; out->snapshot_id = id;
    __DMB();
    out->publish_seq = seq + 1u;
}

static void diagnostics(dual_bench_t *b, uint32_t now)
{
    dual_status_t *s = &b->status;
    s->version = DUAL_VERSION; s->profile_id = M6_DUAL_PROFILE; s->allow_vm = M6_DUAL_ALLOW_VM;
    s->enabled = b->motor.enabled; s->running = b->motor.running;
    s->compare_a = TIM4->CCR1; s->compare_b = TIM4->CCR2; s->tick_ms = now;
    publish(&g_m64_status, s, 0);
    uint32_t request = g_m64_snapshot_request;
    if (request != 0 && request != b->last_snapshot) {
        b->last_snapshot = request;
        publish(&g_m64_snapshot, s, request);
    }
}

bool dual_bench_init(dual_bench_t *b, uint32_t now)
{
    dual_hw_force_safe();
    if (b == NULL) return false;
    *b = (dual_bench_t){0};
    g_m64_input.stop = 1; g_m64_input.request = 0; g_m64_snapshot_request = 0;
    g_m64_status = (dual_status_t){0}; g_m64_snapshot = (dual_status_t){0};
    b->since_ms = b->last_poll = now;
    off(b, M6_DISABLED, M6_BOOT);
    if (!dual_motor_init(&b->motor, M6_DUAL_ALLOW_VM != 0)) {
        b->status.motor_faults = 1;
        fault(b, DF_MOTOR);
    }
    for (unsigned i = 0; i < 2; ++i) {
        dual_encoder_status_t *e = &b->status.encoder[i];
        e->tick_ms = now;
        se_error_t err = i == 0 ? stm32_encoder_init(&b->adapters[i]) : dual_encoder_b_init(&b->adapters[i]);
        if (err != SE_OK) e->error = D_HW_ERROR | (uint32_t)err;
        else if (!stm32_encoder_read(&b->adapters[i], &e->raw)) e->error = D_HW_ERROR;
        else e->error = (uint32_t)encoder_count_reset(&b->counters[i], i == 0 ? 32 : 16, e->raw);
        e->valid = e->error == 0 ? 1u : 0u;
        if (e->error != 0) encoder_fault(b, i);
    }
    diagnostics(b, now);
    return b->status.faults == 0;
}

static bool motion(uint32_t command, int32_t *a, int32_t *c)
{
    switch (command) {
    case D_A_FORWARD: *a = 1; *c = 0; break;
    case D_A_REVERSE: *a = -1; *c = 0; break;
    case D_B_FORWARD: *a = 0; *c = 1; break;
    case D_B_REVERSE: *a = 0; *c = -1; break;
    case D_BOTH_PP: *a = 1; *c = 1; break;
    case D_BOTH_NN: *a = -1; *c = -1; break;
    case D_BOTH_PN: *a = 1; *c = -1; break;
    case D_BOTH_NP: *a = -1; *c = 1; break;
    default: return false;
    }
    return true;
}

static bool expired(const dual_bench_t *b, uint32_t now)
{
    return (b->status.state == M6_PULSE && (uint32_t)(now - b->since_ms) >= M6_PULSE_MS) ||
           (b->status.state == M6_ENABLED && (uint32_t)(now - b->since_ms) >= M6_ENABLE_MS);
}

static void motor_step(dual_bench_t *b, uint32_t now, uint32_t stop, uint32_t request)
{
    dual_status_t *s = &b->status;
    uint32_t sequence = request >> 8, command = request & 255u;
    bool fresh = sequence > s->last_sequence;
    if (fresh) s->last_sequence = sequence;
    if (s->state > M6_FAULT) { s->motor_faults |= 2; fault(b, DF_MOTOR); return; }
    if (stop != 0 || command == D_STOP || command == D_DISABLE) {
        off(b, s->faults != 0 ? M6_FAULT : M6_DISABLED, M6_STOPPED);
        s->acknowledged = request;
        return;
    }
    if (expired(b, now)) { off(b, M6_DISABLED, M6_EXPIRED); s->acknowledged = request; return; }
    if (!fresh) return;
    s->acknowledged = request;
    if (s->faults != 0 || s->state == M6_FAULT) return;
    if (command == D_ENABLE && s->state == M6_DISABLED) {
        if (!dual_motor_enable(&b->motor)) { s->motor_faults |= 1; fault(b, DF_MOTOR); return; }
        s->state = M6_ENABLED;
        s->requested_a = s->requested_b = 0;
    } else {
        int32_t a = 0, c = 0;
        bool valid_motion = motion(command, &a, &c);
        if (!valid_motion || s->state != M6_ENABLED) {
            off(b, M6_DISABLED, command >= D_ENABLE && command <= D_BOTH_NP ? M6_NOT_ENABLED : M6_INVALID);
            return;
        }
        if (!dual_motor_run(&b->motor, a, c, a == 0 ? 0 : M6_DUTY_PERMILLE, c == 0 ? 0 : M6_DUTY_PERMILLE)) {
            s->motor_faults |= 1; fault(b, DF_MOTOR); return;
        }
        s->requested_a = a; s->requested_b = c; s->state = M6_PULSE;
    }
    s->reason = M6_OK; b->since_ms = now;
}

void dual_bench_step(dual_bench_t *b, uint32_t now)
{
    if (b == NULL) { dual_hw_force_safe(); return; }
    uint32_t stop = g_m64_input.stop, request = g_m64_input.request, command = request & 255u;
    bool priority = stop != 0 || command == D_STOP || command == D_DISABLE ||
                    expired(b, now) || b->status.state > M6_FAULT;
    if (priority) motor_step(b, now, stop, request);
    uint32_t gap = now - b->last_poll;
    if (gap >= DUAL_POLL_MS) {
        b->last_poll = now;
        for (unsigned i = 0; i < 2; ++i) {
            dual_encoder_status_t *e = &b->status.encoder[i];
            e->samples++; e->tick_ms = now; e->gap_ms = gap; e->delta = 0;
            if (b->adapters[i].ready) {
                if (!stm32_encoder_read(&b->adapters[i], &e->raw)) {
                    if (e->error == 0) e->error = D_HW_ERROR;
                } else if (e->error == 0) {
                    if (gap > DUAL_MAX_GAP_MS) e->error = D_GAP_ERROR;
                    else e->error = (uint32_t)encoder_count_sample(&b->counters[i], e->raw);
                    e->position = b->counters[i].position;
                    if (e->error == 0) e->delta = b->counters[i].delta;
                }
            }
            e->valid = e->error == 0 && b->adapters[i].ready ? 1u : 0u;
            if (e->error != 0) encoder_fault(b, i); /* Disable BOTH immediately. */
        }
    }
    if (!priority) motor_step(b, now, stop, request);
    diagnostics(b, now);
}

void dual_bench_fatal(dual_bench_t *b, uint32_t now)
{
    dual_hw_force_safe();
    if (b == NULL) return;
    for (unsigned i = 0; i < 2; ++i) {
        b->status.encoder[i].valid = 0; b->status.encoder[i].delta = 0;
        b->status.encoder[i].error = D_PLATFORM_ERROR;
        b->status.encoder[i].faults |= DE_PLATFORM;
    }
    b->status.motor_faults |= 4;
    fault(b, DF_PLATFORM);
    diagnostics(b, now);
}

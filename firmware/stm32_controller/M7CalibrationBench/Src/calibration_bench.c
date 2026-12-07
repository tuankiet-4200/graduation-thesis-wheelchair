#include "calibration_bench.h"
calibration_mailbox_t g_m71_input;
volatile calibration_status_t g_m71_status, g_m71_snapshot;
volatile uint32_t g_m71_snapshot_request;

static void off(calibration_bench_t *b, uint32_t now, uint32_t state, uint32_t reason)
{
    dual_motor_disable(&b->motor); /* Shared STBY FIRST, then CCR/directions zero. */
    calibration_status_t *s = &b->status;
    if (s->base.state == M6_PULSE && s->run_started != 0 && s->run_ended == 0) {
        s->run_end_ms = now; s->run_ended = 1; s->termination_reason = reason;
    }
    s->active_motor = 0; s->base.state = state; s->base.reason = reason;
}

static void fault(calibration_bench_t *b, uint32_t now, uint32_t flags)
{
    b->status.base.faults |= flags;
    b->status.command_result = CAL_FAULTED;
    off(b, now, M6_FAULT, M6_HW_ERROR);
}

static void encoder_fault(calibration_bench_t *b, uint32_t now, unsigned i)
{
    dual_encoder_status_t *e = &b->status.base.encoder[i];
    e->valid = 0; e->delta = 0;
    e->faults |= e->error == D_GAP_ERROR ? DE_GAP : e->error >= D_HW_ERROR ? DE_HW : DE_ARITH;
    fault(b, now, i == 0 ? DF_ENCODER_A : DF_ENCODER_B);
}

static void publish(volatile calibration_status_t *out, const calibration_status_t *s, uint32_t id)
{
    uint32_t seq = out->base.publish_seq;
    if ((seq & 1u) == 0) ++seq;
    out->base.publish_seq = seq; __DMB();
    /* Do NOT struct-assign base: that would clear the in-progress sequence. */
    out->base.version = CAL_VERSION; out->base.profile_id = M7_PROFILE_ID;
    out->base.allow_vm = M7_BENCH_ALLOW_VM;
    out->base.state = s->base.state; out->base.reason = s->base.reason;
    out->base.acknowledged = s->base.acknowledged; out->base.last_sequence = s->base.last_sequence;
    out->base.enabled = s->base.enabled; out->base.running = s->base.running;
    out->base.requested_a = s->base.requested_a; out->base.requested_b = s->base.requested_b;
    out->base.compare_a = s->base.compare_a; out->base.compare_b = s->base.compare_b;
    out->base.tick_ms = s->base.tick_ms;
    out->base.encoder[0] = s->base.encoder[0]; out->base.encoder[1] = s->base.encoder[1];
    out->base.faults = s->base.faults; out->base.motor_faults = s->base.motor_faults;
    out->base.snapshot_id = id;
    out->active_motor = s->active_motor; out->requested_motor = s->requested_motor;
    out->requested_direction = s->requested_direction; out->requested_duty = s->requested_duty;
    out->duration_ms = s->duration_ms; out->run_start_ms = s->run_start_ms;
    out->run_end_ms = s->run_end_ms; out->run_deadline_ms = s->run_deadline_ms;
    out->enable_deadline_ms = s->enable_deadline_ms; out->run_started = s->run_started;
    out->run_ended = s->run_ended; out->run_sequence = s->run_sequence;
    out->termination_reason = s->termination_reason; out->command_result = s->command_result;
    __DMB(); out->base.publish_seq = seq + 1u;
}

static void diagnostics(calibration_bench_t *b, uint32_t now)
{
    b->status.base.enabled = b->motor.enabled; b->status.base.running = b->motor.running;
    b->status.base.compare_a = TIM4->CCR1; b->status.base.compare_b = TIM4->CCR2;
    b->status.base.tick_ms = now;
    publish(&g_m71_status, &b->status, 0);
    uint32_t id = g_m71_snapshot_request;
    if (id != 0 && id != b->last_snapshot) {
        b->last_snapshot = id; publish(&g_m71_snapshot, &b->status, id);
    }
}

bool calibration_init(calibration_bench_t *b, uint32_t now)
{
    dual_hw_force_safe();
    if (b == NULL) return false;
    *b = (calibration_bench_t){0};
    g_m71_input = (calibration_mailbox_t){1,0,CAL_DEFAULT_MS,CAL_MAX_DUTY,0};
    g_m71_status = (calibration_status_t){0}; g_m71_snapshot = (calibration_status_t){0};
    g_m71_snapshot_request = 0; b->last_poll = now;
    b->status.requested_duty = CAL_MAX_DUTY; b->status.duration_ms = CAL_DEFAULT_MS;
    off(b, now, M6_DISABLED, M6_BOOT);
    if (!dual_motor_init(&b->motor, M7_BENCH_ALLOW_VM != 0)) {
        b->status.base.motor_faults = 1; fault(b, now, DF_MOTOR);
    }
    for (unsigned i = 0; i < 2; ++i) {
        dual_encoder_status_t *e = &b->status.base.encoder[i]; e->tick_ms = now;
        se_error_t err = i == 0 ? stm32_encoder_init(&b->adapters[i]) : dual_encoder_b_init(&b->adapters[i]);
        if (err != SE_OK) e->error = D_HW_ERROR | (uint32_t)err;
        else if (!stm32_encoder_read(&b->adapters[i], &e->raw)) e->error = D_HW_ERROR;
        else e->error = (uint32_t)encoder_count_reset(&b->counters[i], i == 0 ? 32 : 16, e->raw);
        e->valid = e->error == 0 ? 1u : 0u;
        if (e->error != 0) encoder_fault(b, now, i);
    }
    diagnostics(b, now); return b->status.base.faults == 0;
}

static void sample(calibration_bench_t *b, uint32_t now)
{
    uint32_t gap = now - b->last_poll;
    if (gap < DUAL_POLL_MS) return;
    b->last_poll = now;
    for (unsigned i = 0; i < 2; ++i) {
        dual_encoder_status_t *e = &b->status.base.encoder[i];
        e->samples++; e->tick_ms = now; e->gap_ms = gap; e->delta = 0;
        if (!b->adapters[i].ready) { if (e->error == 0) e->error = D_HW_ERROR; }
        else if (!stm32_encoder_read(&b->adapters[i], &e->raw)) {
            if (e->error == 0) e->error = D_HW_ERROR;
        } else if (e->error == 0) {
            e->error = gap > DUAL_MAX_GAP_MS ? D_GAP_ERROR :
                       (uint32_t)encoder_count_sample(&b->counters[i], e->raw);
            e->position = b->counters[i].position;
            if (e->error == 0) e->delta = b->counters[i].delta;
        }
        e->valid = e->error == 0 ? 1u : 0u;
        if (e->error != 0) encoder_fault(b, now, i);
    }
}

void calibration_step(calibration_bench_t *b, uint32_t now)
{
    if (b == NULL) { dual_hw_force_safe(); return; }
    calibration_status_t *s = &b->status;
    uint32_t request = g_m71_input.request, code = request & 255u, seq = request >> 8;
    bool changed = request != b->last_request;
    bool fresh = changed && seq > s->base.last_sequence;
    if (changed) { b->last_request = request; s->base.acknowledged = request; }
    if (fresh) s->base.last_sequence = seq;
    bool bad_state = s->base.state > M6_FAULT ||
        (s->base.state == M6_ENABLED && (!b->motor.enabled || b->motor.running)) ||
        ((s->base.state == M6_DISABLED || s->base.state == M6_FAULT) &&
         (b->motor.enabled || b->motor.running || TIM4->CCR1 != 0 || TIM4->CCR2 != 0)) ||
        (s->base.state == M6_PULSE && (!b->motor.enabled || !b->motor.running || s->active_motor < 1 || s->active_motor > 2));
    bool stop = g_m71_input.stop != 0 || code == D_STOP || code == D_DISABLE;
    bool armed = s->base.state == M6_ENABLED || s->base.state == M6_PULSE;
    bool lease_end = armed && (uint32_t)(now - b->armed_ms) >= CAL_ARM_MS;
    bool run_end = s->base.state == M6_PULSE && (uint32_t)(now - s->run_start_ms) >= s->duration_ms;
    bool priority = bad_state || stop || lease_end || run_end;
    if (bad_state) { s->base.motor_faults |= 2; fault(b, now, DF_MOTOR); }
    else if (stop) {
        off(b, now, s->base.faults != 0 ? M6_FAULT : M6_DISABLED, M6_STOPPED);
        if (changed) s->command_result = CAL_STOP_HELD;
    } else if (lease_end || run_end) {
        off(b, now, M6_DISABLED, M6_EXPIRED); s->command_result = CAL_DEADLINE;
    }
    sample(b, now); /* Faults stop BOTH before any new authorization. */
    if (!priority && changed && s->base.faults == 0) {
        if (!fresh) {
            off(b, now, M6_DISABLED, M6_INVALID); s->command_result = CAL_STALE;
        } else if (code == D_ENABLE && s->base.state == M6_DISABLED) {
            if (!dual_motor_enable(&b->motor)) { s->base.motor_faults |= 1; fault(b, now, DF_MOTOR); }
            else {
                b->armed_ms = now; s->enable_deadline_ms = now + CAL_ARM_MS;
                s->base.state = M6_ENABLED; s->base.reason = M6_OK;
                s->base.requested_a = s->base.requested_b = 0; s->command_result = CAL_ACCEPTED;
            }
        } else {
            uint32_t duration = g_m71_input.duration_ms, duty = g_m71_input.duty_permille;
            uint32_t binding = g_m71_input.binding; __DMB();
            bool valid = code >= D_A_FORWARD && code <= D_B_REVERSE &&
                duration > 0 && duration <= CAL_MAX_MS && duty >= CAL_MIN_DUTY && duty <= CAL_MAX_DUTY &&
                binding == request && g_m71_input.request == request && g_m71_input.binding == binding;
            uint32_t elapsed = now - b->armed_ms;
            bool authorized = s->base.state == M6_ENABLED && elapsed < CAL_ARM_MS && duration <= CAL_ARM_MS - elapsed;
            if (!valid || !authorized || g_m71_input.stop != 0) {
                off(b, now, M6_DISABLED, !valid ? M6_INVALID : M6_NOT_ENABLED);
                s->command_result = CAL_REJECTED;
            } else {
                uint32_t motor = code <= D_A_REVERSE ? 1u : 2u;
                int32_t direction = (code == D_A_FORWARD || code == D_B_FORWARD) ? 1 : -1;
                if (!dual_motor_run(&b->motor, motor == 1 ? direction : 0, motor == 2 ? direction : 0,
                                    motor == 1 ? (uint16_t)duty : 0, motor == 2 ? (uint16_t)duty : 0)) {
                    s->base.motor_faults |= 1; fault(b, now, DF_MOTOR);
                } else {
                    s->active_motor = s->requested_motor = motor; s->requested_direction = direction;
                    s->requested_duty = duty; s->duration_ms = duration;
                    s->run_start_ms = now; s->run_end_ms = 0; s->run_deadline_ms = now + duration;
                    s->run_started = 1; s->run_ended = 0; s->run_sequence = seq; s->termination_reason = M6_OK;
                    s->base.requested_a = motor == 1 ? direction : 0;
                    s->base.requested_b = motor == 2 ? direction : 0;
                    s->base.state = M6_PULSE; s->base.reason = M6_OK; s->command_result = CAL_ACCEPTED;
                }
            }
        }
    }
    diagnostics(b, now);
}

void calibration_fatal(calibration_bench_t *b, uint32_t now)
{
    dual_hw_force_safe(); if (b == NULL) return;
    for (unsigned i = 0; i < 2; ++i) {
        b->status.base.encoder[i].valid = 0; b->status.base.encoder[i].delta = 0;
        b->status.base.encoder[i].error = D_PLATFORM_ERROR; b->status.base.encoder[i].faults |= DE_PLATFORM;
    }
    b->status.base.motor_faults |= 4; fault(b, now, DF_PLATFORM); diagnostics(b, now);
}

#include "m6_bench.h"

static void off(m6_bench_t *b, m6_state_t state, m6_reason_t reason)
{
    tb_motor_disable(&b->motor);
    b->state = state;
    b->reason = reason;
}

bool m6_bench_init(m6_bench_t *b, bool allow_vm, uint32_t now)
{
    if (b == NULL) { tb_motor_force_safe(); return false; }
    *b = (m6_bench_t){0};
    b->since_ms = now;
    if (!tb_motor_init(&b->motor, allow_vm)) {
        off(b, M6_FAULT, M6_HW_ERROR);
        return false;
    }
    off(b, M6_DISABLED, M6_BOOT);
    return true;
}

void m6_bench_step(m6_bench_t *b, uint32_t now, uint32_t stop, uint32_t request)
{
    if (b == NULL) { tb_motor_force_safe(); return; }
    if (b->state != M6_DISABLED && b->state != M6_ENABLED &&
        b->state != M6_PULSE && b->state != M6_FAULT) {
        off(b, M6_FAULT, M6_INVALID);
        return;
    }
    uint32_t sequence = request >> 8;
    uint32_t command = request & UINT32_C(255);
    bool fresh = sequence > b->last_sequence;
    /* Consume observed sequences even at STOP/expiry/fault: releasing STOP
     * cannot replay a pending direction/enable. Sequence never wraps; reset
     * to start a new debug session after 0xFFFFFF. */
    if (fresh) b->last_sequence = sequence;
    bool expired = (b->state == M6_PULSE && (uint32_t)(now-b->since_ms) >= M6_PULSE_MS) ||
                   (b->state == M6_ENABLED && (uint32_t)(now-b->since_ms) >= M6_ENABLE_MS);
    bool stop_command = command == M6_STOP || command == M6_DISABLE;
    if (stop != 0 || stop_command) {
        off(b, b->state == M6_FAULT ? M6_FAULT : M6_DISABLED, M6_STOPPED);
        b->acknowledged = request;
        return;
    }
    if (expired) {
        off(b, M6_DISABLED, M6_EXPIRED);
        b->acknowledged = request;
        return;
    }
    if (!fresh) return;
    b->acknowledged = request;
    if (b->state == M6_FAULT) return; /* Reset/re-init, never a mailbox ACK. */
    if (command == M6_ENABLE && b->state == M6_DISABLED) {
        if (!tb_motor_enable(&b->motor)) { off(b,M6_FAULT,M6_HW_ERROR); return; }
        b->state = M6_ENABLED;
    } else if ((command == M6_FORWARD || command == M6_REVERSE) && b->state == M6_ENABLED) {
        tb_direction_t direction = command == M6_FORWARD ? TB_FORWARD : TB_REVERSE;
        if (!tb_motor_run(&b->motor,direction,M6_DUTY_PERMILLE)) {
            off(b,M6_FAULT,M6_HW_ERROR); return;
        }
        b->state = M6_PULSE;
    } else {
        off(b,M6_DISABLED,command >= M6_ENABLE && command <= M6_DISABLE ? M6_NOT_ENABLED : M6_INVALID);
        return;
    }
    b->since_ms = now;
    b->reason = M6_OK;
}

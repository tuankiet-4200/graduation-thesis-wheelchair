#include "motor_encoder_bench.h"
#include "encoder_count.h"
#include "stm32_encoder.h"

m6_mailbox_t g_m6_me_input;
volatile motor_encoder_status_t g_m6_me_status, g_m6_me_snapshot;
volatile uint32_t g_m6_me_snapshot_request;
static m6_bench_t motor;
static stm32_encoder_t encoder;
static encoder_count_t counter;
static motor_encoder_status_t current;
static uint32_t last_poll, last_snapshot;

void motor_encoder_force_safe(void)
{
    tb_motor_force_safe(); /* STBY LOW first, as in the M6.1 driver. */
    TIM4->CCR2 = 0;
    TIM4->EGR = TIM_EGR_UG;
}

static void latch_fault(uint32_t fault)
{
    current.faults |= fault;
    tb_motor_disable(&motor.motor);
    motor_encoder_force_safe();
    motor.state = M6_FAULT;
    motor.reason = M6_HW_ERROR;
}

static void publish(volatile motor_encoder_status_t *out, uint32_t id)
{
    uint32_t seq = out->publish_seq;
    if ((seq & 1u) == 0) ++seq;
    out->publish_seq = seq;
    __DMB();
    out->motor = current.motor;
    out->raw_count = current.raw_count;
    out->delta_count = current.delta_count;
    out->position_count = current.position_count;
    out->sample_count = current.sample_count;
    out->sample_gap_ms = current.sample_gap_ms;
    out->encoder_error = current.encoder_error;
    out->position_valid = current.position_valid;
    out->faults = current.faults;
    out->snapshot_id = id;
    out->sample_tick_ms = current.sample_tick_ms;
    __DMB();
    out->publish_seq = seq + 1u;
}

static void diagnostics(uint32_t now)
{
    current.motor = (m6_status_t){
        .version = UINT32_C(0x00060301), .state = (uint32_t)motor.state,
        .reason = (uint32_t)motor.reason, .acknowledged = motor.acknowledged,
        .last_sequence = motor.last_sequence, .enabled = motor.motor.enabled,
        .running = motor.motor.running, .allow_vm = M6_BENCH_ALLOW_VM,
        .compare = TIM4->CCR1, .tick_ms = now
    };
    publish(&g_m6_me_status, 0);
    uint32_t request = g_m6_me_snapshot_request;
    if (request != 0 && request != last_snapshot) {
        last_snapshot = request;
        publish(&g_m6_me_snapshot, request);
    }
}

bool motor_encoder_bench_init(uint32_t now)
{
    motor_encoder_force_safe();
    g_m6_me_input.stop = 1; /* Explicit release, then fresh ENABLE required. */
    g_m6_me_input.request = 0;
    g_m6_me_snapshot_request = 0;
    g_m6_me_status = (motor_encoder_status_t){0};
    g_m6_me_snapshot = (motor_encoder_status_t){0};
    current = (motor_encoder_status_t){0};
    counter = (encoder_count_t){0};
    last_poll = current.sample_tick_ms = now;
    last_snapshot = 0;
    bool motor_ok = m6_bench_init(&motor, M6_BENCH_ALLOW_VM != 0, now);
    se_error_t error = stm32_encoder_init(&encoder);
    if (error != SE_OK) current.encoder_error = ME_ENCODER_IO | (uint32_t)error;
    else if (!stm32_encoder_read(&encoder, &current.raw_count)) current.encoder_error = ME_ENCODER_IO;
    else current.encoder_error = (uint32_t)encoder_count_reset(&counter, 32, current.raw_count);
    current.position_valid = current.encoder_error == 0 ? 1u : 0u;
    if (!motor_ok) latch_fault(ME_MOTOR_FAULT);
    if (current.encoder_error != 0) latch_fault(ME_ENCODER_FAULT);
    diagnostics(now);
    return current.faults == 0;
}

void motor_encoder_bench_step(uint32_t now)
{
    uint32_t stop = g_m6_me_input.stop;
    uint32_t request = g_m6_me_input.request;
    uint32_t command = request & UINT32_C(255);
    bool priority = stop != 0 || command == M6_STOP || command == M6_DISABLE ||
        (motor.state == M6_PULSE && (uint32_t)(now - motor.since_ms) >= M6_PULSE_MS) ||
        (motor.state == M6_ENABLED && (uint32_t)(now - motor.since_ms) >= M6_ENABLE_MS);
    /* Use the original state machine exactly once per turn. Priority requests
     * consume sequences before sampling; expiry cannot rearm in the same turn. */
    if (priority) m6_bench_step(&motor, now, stop, request);
    uint32_t gap = now - last_poll;
    if (gap >= ME_POLL_MS) {
        last_poll = current.sample_tick_ms = now;
        current.sample_gap_ms = gap;
        ++current.sample_count;
        current.delta_count = 0;
        if (encoder.ready) {
            uint32_t raw;
            if (!stm32_encoder_read(&encoder, &raw)) {
                if (current.encoder_error == 0) current.encoder_error = ME_ENCODER_IO;
            } else {
                current.raw_count = raw;
                if (current.encoder_error == 0) {
                    if (gap > ME_MAX_GAP_MS) current.encoder_error = ME_SAMPLE_GAP;
                    else current.encoder_error = (uint32_t)encoder_count_sample(&counter, raw);
                    current.position_count = counter.position;
                    if (current.encoder_error == 0) current.delta_count = counter.delta;
                }
            }
        }
        current.position_valid = current.encoder_error == 0 && encoder.ready ? 1u : 0u;
    }
    /* Check before accepting new authorization. A fault can never be cleared
     * by STOP, ENABLE, snapshot capture or later valid samples. */
    if (current.encoder_error != 0) latch_fault(ME_ENCODER_FAULT);
    if (!priority) m6_bench_step(&motor, now, stop, request);
    if (motor.state == M6_FAULT && current.faults == 0) latch_fault(ME_MOTOR_FAULT);
    diagnostics(now);
}

void motor_encoder_bench_fatal(uint32_t now)
{
    current.encoder_error = ME_PLATFORM;
    current.position_valid = 0;
    current.delta_count = 0;
    latch_fault(ME_PLATFORM_FAULT);
    diagnostics(now);
}

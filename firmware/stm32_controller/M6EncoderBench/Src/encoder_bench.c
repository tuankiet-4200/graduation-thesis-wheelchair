#include "encoder_bench.h"
#include "encoder_count.h"
#include "stm32_encoder.h"
#include "tb6612_motor.h"

volatile encoder_bench_status_t g_m6_encoder_status;
volatile encoder_bench_status_t g_m6_encoder_snapshot;
volatile uint32_t g_m6_encoder_snapshot_request;
static encoder_bench_status_t current;
static encoder_count_t counter;
static stm32_encoder_t encoder;
static tb_motor_t motor;
static uint32_t last_poll, last_snapshot;

void encoder_bench_force_safe(void)
{
    tb_motor_force_safe();
    TIM4->CCR2 = 0;
    TIM4->EGR = TIM_EGR_UG;
}

static void publish(volatile encoder_bench_status_t *destination, uint32_t id)
{
    uint32_t sequence = destination->publish_seq;
    if ((sequence & 1u) == 0) ++sequence;
    destination->publish_seq = sequence;
    __DMB();
    /* Retain odd sequence during all multiword writes. Do not copy the whole
     * struct (that would prematurely publish the live sequence in snapshots). */
    destination->version = current.version;
    destination->init_state = current.init_state;
    destination->raw_count = current.raw_count;
    destination->delta_count = current.delta_count;
    destination->tick_ms = current.tick_ms;
    destination->position_count = current.position_count;
    destination->sample_count = current.sample_count;
    destination->error = current.error;
    destination->sample_gap_ms = current.sample_gap_ms;
    destination->position_valid = current.position_valid;
    destination->motor_disabled = 1;
    destination->snapshot_id = id;
    __DMB();
    destination->publish_seq = sequence + 1u;
}

bool encoder_bench_init(uint32_t now)
{
    encoder_bench_force_safe();
    current = (encoder_bench_status_t){0};
    current.version = UINT32_C(0x00060201);
    current.tick_ms = now;
    current.motor_disabled = 1;
    counter = (encoder_count_t){0};
    encoder = (stm32_encoder_t){0};
    g_m6_encoder_status = (encoder_bench_status_t){0};
    g_m6_encoder_snapshot = (encoder_bench_status_t){0};
    g_m6_encoder_snapshot_request = 0;
    last_snapshot = 0;
    last_poll = now;
    /* Same safe GPIO/PWM initialization as M6.1, hardwired false. No calls to
     * enable/run, no mailbox and no movement command path in this application. */
    if (!tb_motor_init(&motor, false)) current.error = EB_MOTOR_INIT;
    else {
        se_error_t error = stm32_encoder_init(&encoder);
        if (error != SE_OK) current.error = EB_HW_ERROR | (uint32_t)error;
        else if (!stm32_encoder_read(&encoder, &current.raw_count)) current.error = EB_HW_ERROR;
        else current.error = (uint32_t)encoder_count_reset(&counter, 32, current.raw_count);
    }
    encoder_bench_force_safe();
    current.init_state = current.error == 0 ? EB_READY : EB_INIT_FAILED;
    current.position_valid = current.error == 0 ? 1u : 0u;
    publish(&g_m6_encoder_status, 0);
    return current.error == 0;
}

void encoder_bench_step(uint32_t now)
{
    encoder_bench_force_safe(); /* Also on early return and error paths. */
    uint32_t gap = now - last_poll;
    if (gap >= ENCODER_POLL_MS) {
        last_poll = now;
        current.tick_ms = now;
        current.sample_gap_ms = gap;
        ++current.sample_count;
        current.delta_count = 0;
        if (current.init_state == EB_READY) {
            if (!stm32_encoder_read(&encoder, &current.raw_count)) current.error = EB_HW_ERROR;
            else if (current.error == 0) {
                if (gap > ENCODER_MAX_GAP_MS) current.error = EB_SAMPLE_GAP;
                else current.error = (uint32_t)encoder_count_sample(&counter, current.raw_count);
                current.delta_count = counter.delta;
                if (current.error != 0) current.delta_count = 0;
                current.position_count = counter.position;
            }
        }
        current.position_valid = current.error == 0 && current.init_state == EB_READY ? 1u : 0u;
        publish(&g_m6_encoder_status, 0);
    }
    uint32_t request = g_m6_encoder_snapshot_request;
    if (request != 0 && request != last_snapshot) {
        last_snapshot = request;
        publish(&g_m6_encoder_snapshot, request);
    }
}

void encoder_bench_fatal(uint32_t now)
{
    encoder_bench_force_safe();
    current.version = UINT32_C(0x00060201);
    current.tick_ms = now;
    current.delta_count = 0;
    current.error = EB_PLATFORM_ERROR;
    current.position_valid = 0;
    current.init_state = EB_INIT_FAILED;
    publish(&g_m6_encoder_status, 0);
}

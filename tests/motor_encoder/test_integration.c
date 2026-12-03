#include "motor_encoder_bench.h"
#include "encoder_count.h"
#include "stm32_encoder.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

GPIO_TypeDef fake_gpiod, fake_gpioa;
TIM_TypeDef fake_tim4, fake_tim2;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock = 16000000;
static uint32_t checks, pwm_calls, enc_calls, fail_pwm, fail_encoder, sequence;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
void fake_tim2_reset(void) { fake_tim2 = (TIM_TypeDef){0}; }
void HAL_GPIO_WritePin(GPIO_TypeDef *port, uint16_t pins, GPIO_PinState value)
{
    CHECK(port == GPIOD);
    if (value == GPIO_PIN_SET) {
        CHECK((GPIOD->output & GPIO_PIN_2) == 0); /* Never live-reverse. */
        if ((pins & GPIO_PIN_2) != 0) {
            CHECK(M6_BENCH_ALLOW_VM == 1);
            CHECK(TIM4->CCR1 == 160);
            CHECK((GPIOD->output & (GPIO_PIN_0|GPIO_PIN_1)) != 0);
        }
        port->output |= pins;
    } else {
        /* STBY must be killed before direction/other output writes. */
        if ((pins & GPIO_PIN_2) == 0) CHECK((GPIOD->output & GPIO_PIN_2) == 0);
        port->output &= ~(uint32_t)pins;
    }
}
void HAL_GPIO_Init(GPIO_TypeDef *port, const GPIO_InitTypeDef *gpio)
{
    CHECK((GPIOD->output & GPIO_PIN_2) == 0 && TIM4->CCR1 == 0);
    if (port == GPIOA) {
        CHECK(gpio->Pin == (GPIO_PIN_0|GPIO_PIN_1));
        CHECK(gpio->Mode == GPIO_MODE_AF_PP && gpio->Alternate == GPIO_AF1_TIM2);
        CHECK(gpio->Pull == GPIO_PULLUP);
    } else { CHECK(port == GPIOD && gpio->Pull == GPIO_PULLDOWN); }
}
uint32_t HAL_RCC_GetPCLK1Freq(void) { return 16000000; }
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef *t)
{
    CHECK(t->Instance == TIM4 && t->Init.Prescaler == 0 && t->Init.Period == 799);
    return ++pwm_calls == fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef *t, const TIM_OC_InitTypeDef *oc, uint32_t ch)
{
    CHECK(t->Instance == TIM4 && ch == TIM_CHANNEL_1 && oc->Pulse == 0);
    return ++pwm_calls == fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *t, uint32_t ch)
{
    CHECK(t->Instance == TIM4 && ch == TIM_CHANNEL_1 && TIM4->CCR1 == 0);
    return ++pwm_calls == fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_Encoder_Init(TIM_HandleTypeDef *t, const TIM_Encoder_InitTypeDef *c)
{
    CHECK(t->Instance == TIM2 && t->Init.Prescaler == 0 && t->Init.Period == UINT32_MAX);
    CHECK(c->EncoderMode == TIM_ENCODERMODE_TI12 && c->IC1Filter == 0 && c->IC2Filter == 0);
    return ++enc_calls == fail_encoder ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_Encoder_Start(TIM_HandleTypeDef *t, uint32_t ch)
{
    CHECK(t->Instance == TIM2 && ch == TIM_CHANNEL_ALL);
    return ++enc_calls == fail_encoder ? HAL_ERROR : HAL_OK;
}
static void safe(void)
{
    CHECK((GPIOD->output & (GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_2|GPIO_PIN_3|GPIO_PIN_4|GPIO_PIN_13)) == 0);
    CHECK(TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
    CHECK(g_m6_me_status.motor.enabled == 0 && g_m6_me_status.motor.running == 0);
}
static void reset_hal(void)
{
    fake_gpiod.output = fake_gpioa.output = fake_rcc.CFGR = 0;
    fake_tim2 = fake_tim4 = (TIM_TypeDef){0};
    SystemCoreClock = 16000000;
    pwm_calls = enc_calls = fail_pwm = fail_encoder = sequence = 0;
}
static void init(uint32_t now)
{
    reset_hal();
    CHECK(motor_encoder_bench_init(now));
    safe();
    CHECK(g_m6_me_input.stop == 1 && g_m6_me_input.request == 0);
    CHECK(g_m6_me_status.position_valid == 1 && g_m6_me_status.faults == 0);
    CHECK(g_m6_me_status.motor.allow_vm == M6_BENCH_ALLOW_VM);
}
static void command(uint32_t now, uint32_t code)
{
    g_m6_me_input.request = (++sequence << 8) | code;
    motor_encoder_bench_step(now);
}
static void pulse(uint32_t now, uint32_t direction)
{
    g_m6_me_input.stop = 0;
    command(now, M6_ENABLE);
    CHECK(g_m6_me_status.motor.state == M6_ENABLED && TIM4->CCR1 == 0);
    command(now + 1u, direction);
    CHECK(g_m6_me_status.motor.state == M6_PULSE && TIM4->CCR1 == 160);
    uint32_t expected_pin = direction == M6_FORWARD ? GPIO_PIN_0 : GPIO_PIN_1;
    CHECK((GPIOD->output & (GPIO_PIN_0|GPIO_PIN_1)) == expected_pin);
    CHECK(((GPIOD->output & GPIO_PIN_2) != 0) == (M6_BENCH_ALLOW_VM != 0));
}
int main(void)
{
    reset_hal(); motor_encoder_bench_fatal(0); safe();
    CHECK(g_m6_me_status.motor.version == 0x00060301 && g_m6_me_status.faults == ME_PLATFORM_FAULT);
    init(0);
    command(0, M6_ENABLE); safe(); /* held STOP consumes ENABLE */
    g_m6_me_input.stop = 0; motor_encoder_bench_step(0); safe();
    command(1, M6_FORWARD); safe(); /* no fresh ENABLE */
    init(0); pulse(0, M6_FORWARD);
    TIM2->CNT = 4; motor_encoder_bench_step(10);
    CHECK(g_m6_me_status.delta_count == 4 && g_m6_me_status.position_count == 4);
    CHECK(g_m6_me_status.motor.running == 1 && TIM4->CCR1 == 160); /* no encoder-only force-safe */
    TIM2->CNT = 2; motor_encoder_bench_step(20);
    CHECK(g_m6_me_status.delta_count == -2 && g_m6_me_status.position_count == 2);
    CHECK(g_m6_me_status.sample_count == 2 && g_m6_me_status.sample_gap_ms == 10);
    g_m6_me_snapshot_request = 7; motor_encoder_bench_step(21);
    motor_encoder_status_t frozen = g_m6_me_snapshot;
    CHECK(frozen.snapshot_id == 7 && frozen.position_count == 2 && frozen.motor.running == 1);
    CHECK((frozen.publish_seq & 1u) == 0);
    g_m6_me_input.stop = 1; TIM2->CNT = 3; motor_encoder_bench_step(30); safe();
    CHECK(g_m6_me_status.motor.reason == M6_STOPPED && g_m6_me_status.position_count == 3);
    CHECK(g_m6_me_snapshot.position_count == 2 && g_m6_me_snapshot.publish_seq == frozen.publish_seq);
    motor_encoder_status_t observed = g_m6_me_snapshot;
    CHECK(memcmp(&observed, &frozen, sizeof frozen) == 0);
    g_m6_me_input.stop = 0; motor_encoder_bench_step(40); safe();
    TIM2->CNT = 7; motor_encoder_bench_step(50); safe();
    CHECK(g_m6_me_status.position_count == 7 && g_m6_me_status.delta_count == 4); /* idle counting */
    g_m6_me_snapshot_request = 8; motor_encoder_bench_step(51);
    CHECK(g_m6_me_snapshot.snapshot_id == 8 && g_m6_me_snapshot.position_count == 7);
    CHECK(g_m6_me_snapshot.motor.running == 0 && g_m6_me_snapshot.sample_tick_ms == 50);
    CHECK(g_m6_me_status.motor.last_sequence == sequence); /* capture is not movement */
    /* Counter survives fresh pulses; snapshot request cannot replay motion. */
    pulse(51, M6_REVERSE);
    TIM2->CNT = 5; motor_encoder_bench_step(60);
    CHECK(g_m6_me_status.position_count == 5 && g_m6_me_status.delta_count == -2);
    motor_encoder_bench_step(150); CHECK(g_m6_me_status.motor.running == 1);
    motor_encoder_bench_step(152); safe();
    CHECK(g_m6_me_status.motor.reason == M6_EXPIRED && g_m6_me_status.position_count == 5);
    motor_encoder_bench_step(153); safe(); /* held direction cannot repeat */
    CHECK(g_m6_me_snapshot.snapshot_id == 8 && g_m6_me_snapshot.position_count == 7);
    init(0); pulse(0, M6_REVERSE);
    TIM2->CNT = UINT32_MAX; motor_encoder_bench_step(10);
    CHECK(g_m6_me_status.delta_count == -1 && g_m6_me_status.position_count == -1);
    TIM2->CNT = 1; motor_encoder_bench_step(20);
    CHECK(g_m6_me_status.delta_count == 2 && g_m6_me_status.position_count == 1);
    motor_encoder_bench_step(100); CHECK(g_m6_me_status.motor.running == 1);
    command(101, M6_ENABLE); safe(); /* expiry wins simultaneous fresh ENABLE */
    CHECK(g_m6_me_status.motor.reason == M6_EXPIRED);
    motor_encoder_bench_step(102); safe();
    command(103, M6_FORWARD); safe();
    init(0); pulse(0, M6_FORWARD);
    command(2, M6_REVERSE); safe(); /* no live reversal, disarms */
    init(0); pulse(0, M6_FORWARD);
    g_m6_me_input.request = M6_STOP; motor_encoder_bench_step(2); safe(); /* stale STOP wins */
    init(0); pulse(0, M6_FORWARD);
    TIM2->CNT = 0x80000000u; motor_encoder_bench_step(10); safe();
    CHECK(g_m6_me_status.encoder_error == EC_HALF_RANGE && g_m6_me_status.position_valid == 0);
    CHECK(g_m6_me_status.motor.state == M6_FAULT && g_m6_me_status.faults == ME_ENCODER_FAULT);
    TIM2->CNT = 1; command(20, M6_ENABLE); safe();
    command(21, M6_FORWARD); safe();
    command(22, M6_STOP); safe();
    command(23, M6_ENABLE); safe();
    CHECK(g_m6_me_status.encoder_error == EC_HALF_RANGE && g_m6_me_status.motor.state == M6_FAULT);
    CHECK(g_m6_me_status.position_count == 0 && g_m6_me_status.raw_count == 1);
    init(0); pulse(0, M6_FORWARD);
    TIM2->CNT = 4; command(102, M6_ENABLE); safe();
    CHECK(g_m6_me_status.encoder_error == ME_SAMPLE_GAP && g_m6_me_status.motor.state == M6_FAULT);
    CHECK(g_m6_me_status.position_count == 0 && g_m6_me_status.position_valid == 0);
    init(0); g_m6_me_input.stop = 0; command(101, M6_ENABLE); safe(); /* overdue sample blocks authorization */
    CHECK(g_m6_me_status.motor.state == M6_FAULT && g_m6_me_status.encoder_error == ME_SAMPLE_GAP);
    init(UINT32_MAX - 5u); pulse(UINT32_MAX - 5u, M6_FORWARD);
    TIM2->CNT = 2; motor_encoder_bench_step(4);
    CHECK(g_m6_me_status.delta_count == 2 && g_m6_me_status.sample_tick_ms == 4);
    motor_encoder_bench_step(95); safe(); /* pulse expiry across tick wrap */
    init(0); g_m6_me_input.stop = 0; command(0, M6_ENABLE);
    for (uint32_t t = 10; t < 5000; t += 10) motor_encoder_bench_step(t);
    command(5000, M6_FORWARD); safe(); CHECK(g_m6_me_status.motor.reason == M6_EXPIRED);
    for (uint32_t fail = 1; fail <= 2; ++fail) {
        reset_hal(); fail_encoder = fail;
        CHECK(!motor_encoder_bench_init(0)); safe();
        CHECK(g_m6_me_status.encoder_error == (ME_ENCODER_IO | (fail == 1 ? SE_INIT : SE_START)));
        g_m6_me_input.stop = 0; command(0, M6_ENABLE); command(1, M6_FORWARD); safe();
        CHECK(g_m6_me_status.motor.state == M6_FAULT && g_m6_me_status.position_valid == 0);
    }
    reset_hal(); fail_pwm = 1;
    CHECK(!motor_encoder_bench_init(0)); safe();
    CHECK(g_m6_me_status.faults == ME_MOTOR_FAULT);
    init(0); pulse(0, M6_FORWARD); motor_encoder_bench_fatal(2); safe();
    CHECK(g_m6_me_status.faults == ME_PLATFORM_FAULT && g_m6_me_status.position_valid == 0);
    puts("PASS safe boot/default inhibit, concurrent encoder/motor, idle counts, STOP/expiry priority, fault latch/no restart, frozen snapshots");
    printf("RESULT: motor encoder integration PASS, VM=%u (FAKE HAL ONLY), %u checks\n", (unsigned)M6_BENCH_ALLOW_VM, checks);
    return 0;
}

#include "calibration_bench.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
GPIO_TypeDef fake_gpiod, fake_gpioa;
TIM_TypeDef fake_tim4, fake_tim2, fake_tim3;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock = 16000000;
static uint32_t checks, pwm_calls, enc_calls, fail_pwm, fail_enc, pclk = 16000000;
static uint32_t sequence, want_a, want_b, releases;
static bool expect_clear;
static uint32_t old_a, old_b;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
void fake_tim2_reset(void) { fake_tim2 = (TIM_TypeDef){0}; }
void fake_tim3_reset(void) { fake_tim3 = (TIM_TypeDef){0}; }
uint32_t HAL_RCC_GetPCLK1Freq(void) { return pclk; }
void HAL_GPIO_WritePin(GPIO_TypeDef *p, uint16_t pins, GPIO_PinState state)
{
    CHECK(p == GPIOD);
    if (state == GPIO_PIN_SET) {
        CHECK((p->output & GPIO_PIN_2) == 0);
        if ((pins & GPIO_PIN_2) != 0) {
            CHECK(M7_BENCH_ALLOW_VM == 1);
            CHECK(TIM4->CCR1 == want_a && TIM4->CCR2 == want_b);
            CHECK((p->output & (GPIO_PIN_0|GPIO_PIN_1)) != (GPIO_PIN_0|GPIO_PIN_1));
            CHECK((p->output & (GPIO_PIN_3|GPIO_PIN_4)) != (GPIO_PIN_3|GPIO_PIN_4));
            CHECK((want_a == 0) == ((p->output & (GPIO_PIN_0|GPIO_PIN_1)) == 0));
            CHECK((want_b == 0) == ((p->output & (GPIO_PIN_3|GPIO_PIN_4)) == 0));
            ++releases;
        } else {
            CHECK(TIM4->CCR1 == 0 && TIM4->CCR2 == 0); /* Directions before compares. */
        }
        p->output |= pins;
    } else {
        if ((pins & GPIO_PIN_2) != 0 && expect_clear) {
            CHECK(TIM4->CCR1 == old_a && TIM4->CCR2 == old_b); /* STBY FIRST. */
            expect_clear = false;
        }
        if ((pins & GPIO_PIN_2) == 0) CHECK((p->output & GPIO_PIN_2) == 0);
        p->output &= ~(uint32_t)pins;
    }
}
void HAL_GPIO_Init(GPIO_TypeDef *p, const GPIO_InitTypeDef *g)
{
    CHECK((GPIOD->output & GPIO_PIN_2) == 0 && TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
    if (p == GPIOA) {
        CHECK(g->Mode == GPIO_MODE_AF_PP && g->Pull == GPIO_PULLUP);
        CHECK((g->Pin == (GPIO_PIN_0|GPIO_PIN_1) && g->Alternate == GPIO_AF1_TIM2) ||
              (g->Pin == (GPIO_PIN_6|GPIO_PIN_7) && g->Alternate == GPIO_AF2_TIM3));
    } else {
        CHECK(p == GPIOD && g->Pull == GPIO_PULLDOWN);
        if (g->Mode == GPIO_MODE_AF_PP) CHECK(g->Pin == (GPIO_PIN_12|GPIO_PIN_13) && g->Alternate == GPIO_AF2_TIM4);
    }
}
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef *t)
{
    CHECK(t->Instance == TIM4 && t->Init.Prescaler == 0 && t->Init.Period == 799);
    return ++pwm_calls == fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef *t,const TIM_OC_InitTypeDef *o,uint32_t ch)
{
    CHECK(t->Instance == TIM4 && o->Pulse == 0 && (ch == TIM_CHANNEL_1 || ch == TIM_CHANNEL_2));
    return ++pwm_calls == fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *t,uint32_t ch)
{
    CHECK(t->Instance == TIM4 && (ch == TIM_CHANNEL_1 || ch == TIM_CHANNEL_2));
    CHECK(TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
    return ++pwm_calls == fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_Encoder_Init(TIM_HandleTypeDef *t,const TIM_Encoder_InitTypeDef *c)
{
    CHECK((t->Instance == TIM2 && t->Init.Period == UINT32_MAX) ||
          (t->Instance == TIM3 && t->Init.Period == UINT16_MAX));
    CHECK(t->Init.Prescaler == 0 && c->EncoderMode == TIM_ENCODERMODE_TI12);
    CHECK(c->IC1Polarity == TIM_ICPOLARITY_RISING && c->IC2Polarity == TIM_ICPOLARITY_RISING);
    CHECK(c->IC1Selection == TIM_ICSELECTION_DIRECTTI && c->IC2Selection == TIM_ICSELECTION_DIRECTTI);
    CHECK(c->IC1Prescaler == TIM_ICPSC_DIV1 && c->IC2Prescaler == TIM_ICPSC_DIV1);
    CHECK(c->IC1Filter == 0 && c->IC2Filter == 0);
    return ++enc_calls == fail_enc ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_Encoder_Start(TIM_HandleTypeDef *t,uint32_t ch)
{
    CHECK((t->Instance == TIM2 || t->Instance == TIM3) && ch == TIM_CHANNEL_ALL);
    return ++enc_calls == fail_enc ? HAL_ERROR : HAL_OK;
}
static calibration_bench_t bench;
static uint32_t now;
static void safe(void)
{
    CHECK((GPIOD->output & 31u) == 0);
    CHECK(TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
    CHECK(!bench.motor.enabled && !bench.motor.running && !expect_clear);
    CHECK(bench.status.active_motor == 0);
}
static void init_at(uint32_t tick)
{
    fake_gpiod.output = fake_gpioa.output = fake_rcc.CFGR = 0;
    fake_tim4 = fake_tim2 = fake_tim3 = (TIM_TypeDef){0};
    SystemCoreClock = pclk = 16000000;
    pwm_calls = enc_calls = fail_pwm = fail_enc = sequence = releases = 0;
    want_a = want_b = 0; expect_clear = false; now = tick;
    CHECK(calibration_init(&bench,now)); safe();
    CHECK(g_m71_input.stop == 1 && g_m71_input.request == 0);
    CHECK(g_m71_input.duration_ms == 100 && g_m71_input.duty_permille == 200 && g_m71_input.binding == 0);
    CHECK(g_m71_status.base.version == CAL_VERSION && g_m71_status.base.profile_id == M7_PROFILE_ID);
    CHECK(g_m71_status.base.allow_vm == M7_BENCH_ALLOW_VM && bench.status.base.faults == 0);
}
static void advance(uint32_t ms)
{
    while (ms != 0) { uint32_t part = ms > 10 ? 10 : ms; now += part; ms -= part; calibration_step(&bench,now); }
}
static void command(uint32_t code,uint32_t duration,uint32_t duty)
{
    ++sequence; uint32_t word = (sequence << 8)|code;
    g_m71_input.duration_ms = duration; g_m71_input.duty_permille = duty;
    g_m71_input.binding = word; g_m71_input.request = word;
    want_a = code == D_A_FORWARD || code == D_A_REVERSE ? 800u*duty/1000u : 0;
    want_b = code == D_B_FORWARD || code == D_B_REVERSE ? 800u*duty/1000u : 0;
    calibration_step(&bench,++now);
}
static void arm(void)
{
    g_m71_input.stop = 0; command(D_ENABLE,100,200);
    CHECK(bench.status.base.state == M6_ENABLED && bench.motor.enabled);
    CHECK(!bench.motor.running && TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
}
static void stop(void)
{
    old_a = TIM4->CCR1; old_b = TIM4->CCR2; expect_clear = true;
    g_m71_input.stop = 1; calibration_step(&bench,++now); safe();
}
static void valid_runs(void)
{
    const uint32_t codes[] = {D_A_FORWARD,D_A_REVERSE,D_B_FORWARD,D_B_REVERSE};
    const uint32_t durations[] = {1,100,4000};
    for (unsigned c=0;c<4;++c) for (unsigned d=0;d<3;++d) {
        init_at(0); arm(); uint32_t duty = d == 0 ? 2u : 200u;
        command(codes[c],durations[d],duty);
        CHECK(bench.status.base.state == M6_PULSE && bench.status.run_started == 1 && bench.status.run_ended == 0);
        CHECK(bench.status.active_motor == (c < 2 ? 1u : 2u));
        CHECK(TIM4->CCR1 == want_a && TIM4->CCR2 == want_b);
        CHECK(releases == (M7_BENCH_ALLOW_VM ? 1u : 0u));
        CHECK(((GPIOD->output & GPIO_PIN_2) != 0) == (M7_BENCH_ALLOW_VM != 0));
        CHECK(bench.status.run_deadline_ms == now+durations[d]);
        advance(durations[d]-1); CHECK(bench.motor.running);
        advance(1); safe(); CHECK(bench.status.termination_reason == M6_EXPIRED);
        CHECK(bench.status.run_ended == 1 && bench.status.run_end_ms-bench.status.run_start_ms == durations[d]);
        uint32_t ended = bench.status.run_end_ms; advance(30); safe(); CHECK(bench.status.run_end_ms == ended);
        command(codes[c],100,200); safe(); CHECK(bench.status.base.reason == M6_NOT_ENABLED);
    }
}
static void invalid_requests(void)
{
    const uint32_t bad_duration[] = {0,4001,UINT32_MAX,0x80000000u};
    const uint32_t bad_duty[] = {0,1,201,UINT32_MAX};
    for (unsigned i=0;i<4;++i) {
        init_at(0); arm(); command(D_A_FORWARD,bad_duration[i],200); safe();
        CHECK(bench.status.base.reason == M6_INVALID && releases == 0);
        init_at(0); arm(); command(D_B_REVERSE,100,bad_duty[i]); safe(); CHECK(releases == 0);
    }
    for (uint32_t c=8;c<=11;++c) { init_at(0);arm();command(c,100,200);safe();CHECK(bench.status.base.reason==M6_INVALID); }
    init_at(0);g_m71_input.stop=0;command(D_A_FORWARD,100,200);safe();CHECK(bench.status.base.reason==M6_NOT_ENABLED);
    init_at(0);arm();g_m71_input.request=(++sequence<<8)|D_A_FORWARD;g_m71_input.binding=0;
    calibration_step(&bench,++now);safe();CHECK(bench.status.base.reason==M6_INVALID);
    init_at(0);arm();command(D_A_FORWARD,1000,200);g_m71_input.request=(1u<<8)|D_B_FORWARD;
    calibration_step(&bench,++now);safe();CHECK(bench.status.command_result==CAL_STALE);
    init_at(0);arm();command(D_A_FORWARD,1000,200);command(D_ENABLE,100,200);safe();
    CHECK(bench.status.base.reason==M6_INVALID); /* No implicit live restart/rearm. */
}
static void deadlines_and_stop(void)
{
    init_at(0);arm();advance(4999);CHECK(bench.motor.enabled);advance(1);safe();
    CHECK(bench.status.command_result==CAL_DEADLINE);
    init_at(0);arm();advance(1100);command(D_B_FORWARD,4000,200);safe(); /* Can't extend original lease. */
    init_at(0);arm();advance(999);command(D_B_FORWARD,4000,200);
    CHECK(bench.motor.running && bench.status.run_deadline_ms==bench.status.enable_deadline_ms);
    advance(4000);safe();CHECK(bench.status.termination_reason==M6_EXPIRED);
    init_at(0);arm();command(D_A_FORWARD,4000,200);advance(200);stop();
    CHECK(bench.status.termination_reason==M6_STOPPED && bench.status.run_ended==1);
    uint32_t ended=bench.status.run_end_ms;command(D_B_FORWARD,100,200);safe();
    CHECK(bench.status.command_result==CAL_STOP_HELD && bench.status.run_end_ms==ended);
    g_m71_input.stop=0;advance(10);safe(); /* Held command cannot restart. */
    init_at(0);arm();command(D_A_FORWARD,100,200);advance(99);
    g_m71_input.stop=1;command(D_B_FORWARD,100,200);safe();CHECK(bench.status.termination_reason==M6_STOPPED);
    init_at(0);arm();command(D_A_FORWARD,100,200);advance(99);
    command(D_B_FORWARD,100,200);safe();CHECK(bench.status.termination_reason==M6_EXPIRED);
    init_at(UINT32_MAX-50u);arm();command(D_B_REVERSE,100,200);advance(100);safe();
    CHECK(bench.status.run_end_ms-bench.status.run_start_ms==100 && bench.status.run_end_ms<100);
    init_at(UINT32_MAX-50u);arm();advance(5000);safe();CHECK(bench.status.base.reason==M6_EXPIRED);
}
static void encoders_and_faults(void)
{
    init_at(0);arm();command(D_A_FORWARD,100,200);TIM2->CNT=100;advance(100);safe();
    CHECK(bench.status.base.encoder[0].position==100);
    TIM2->CNT=105;TIM3->CNT=3;advance(30);CHECK(bench.status.base.encoder[0].position==105);
    CHECK(bench.status.base.encoder[1].position==3); /* Coast-down/idle samples retained. */
    g_m71_input.stop=0;arm();command(D_B_REVERSE,100,200);stop();
    CHECK(bench.status.base.encoder[0].position==105 && bench.status.base.encoder[1].position==3);
    init_at(0);TIM2->CNT=UINT32_MAX-5u;TIM3->CNT=65530;advance(10);
    CHECK(bench.status.base.encoder[0].position==-6 && bench.status.base.encoder[1].position==-6);
    TIM2->CNT=TIM3->CNT=4;advance(10);
    CHECK(bench.status.base.encoder[0].position==4 && bench.status.base.encoder[1].position==4);
    TIM2->CNT=UINT32_MAX-5u;TIM3->CNT=65530;advance(10);
    CHECK(bench.status.base.encoder[0].delta==-10 && bench.status.base.encoder[1].delta==-10);
    for (unsigned i=0;i<2;++i) {
        init_at(0);arm();command(D_A_FORWARD,4000,200);
        if (i==0) TIM2->CNT=0x80000000u; else TIM3->CNT=0x8000u;
        advance(10);safe();CHECK(bench.status.base.state==M6_FAULT && !bench.status.base.encoder[i].valid);
        command(D_ENABLE,100,200);safe();CHECK(bench.status.base.state==M6_FAULT);
        init_at(0);arm();command(D_B_FORWARD,4000,200);
        bench.counters[i].position=INT64_MAX;
        if(i==0)TIM2->CNT=1;else TIM3->CNT=1;
        advance(10);safe();CHECK(bench.status.base.encoder[i].error==EC_POSITION_OVERFLOW);
    }
    init_at(0);arm();command(D_B_FORWARD,4000,200);now+=101;calibration_step(&bench,now);safe();
    CHECK(bench.status.base.encoder[0].error==D_GAP_ERROR && bench.status.base.encoder[1].error==D_GAP_ERROR);
    init_at(0);arm();command(D_B_FORWARD,4000,200);bench.motor.running=false;advance(1);safe();
    CHECK(bench.status.base.state==M6_FAULT);
    init_at(0);arm();command(D_A_FORWARD,4000,200);calibration_fatal(&bench,++now);safe();
    CHECK(bench.status.base.faults & DF_PLATFORM);
    init_at(0);fail_pwm=1;pwm_calls=0;CHECK(!calibration_init(&bench,now));safe();
    CHECK(bench.status.base.state==M6_FAULT);
}
static void captures(void)
{
    init_at(0);g_m71_snapshot_request=1;advance(1);
    CHECK(sizeof(g_m71_snapshot)==208 && g_m71_snapshot.base.snapshot_id==1 && g_m71_snapshot.base.publish_seq==2);
    calibration_status_t saved=g_m71_snapshot;TIM2->CNT=9;advance(20);
    CHECK(memcmp(&saved,(const void *)&g_m71_snapshot,sizeof(saved))==0);
    arm();command(D_A_FORWARD,100,200);g_m71_snapshot_request=2;advance(1);
    CHECK(g_m71_snapshot.base.publish_seq==4 && g_m71_snapshot.active_motor==1 && g_m71_snapshot.run_started==1);
    CHECK(g_m71_snapshot.duration_ms==100 && g_m71_snapshot.requested_duty==200);
    stop();g_m71_snapshot_request=3;advance(1);
    CHECK(g_m71_snapshot.base.publish_seq==6 && g_m71_snapshot.run_ended==1);
    CHECK(g_m71_snapshot.termination_reason==M6_STOPPED && g_m71_snapshot.base.encoder[0].position==9);
    CHECK((g_m71_snapshot.base.publish_seq & 1u)==0);
}
int main(void)
{
    valid_runs();invalid_requests();deadlines_and_stop();encoders_and_faults();captures();
    printf("RESULT: calibration VM=%u FAKE HAL ONLY PASS, %u checks\n",(unsigned)M7_BENCH_ALLOW_VM,(unsigned)checks);
    return 0;
}

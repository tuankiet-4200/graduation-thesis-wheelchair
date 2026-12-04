#include "dual_bench.h"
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
            CHECK(M6_DUAL_ALLOW_VM == 1);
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
static dual_bench_t bench;
static void safe(void)
{
    CHECK((GPIOD->output & (GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_2|GPIO_PIN_3|GPIO_PIN_4)) == 0);
    CHECK(TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
    CHECK(!bench.motor.enabled && !bench.motor.running && !expect_clear);
}
static void reset_hal(void)
{
    fake_gpiod.output = fake_gpioa.output = fake_rcc.CFGR = 0;
    fake_tim4 = fake_tim2 = fake_tim3 = (TIM_TypeDef){0};
    SystemCoreClock = pclk = 16000000;
    pwm_calls = enc_calls = fail_pwm = fail_enc = sequence = releases = 0;
    want_a = want_b = 0; expect_clear = false;
}
static void init(uint32_t now)
{
    reset_hal(); CHECK(dual_bench_init(&bench, now)); safe();
    CHECK(g_m64_input.stop == 1 && g_m64_input.request == 0);
    CHECK(g_m64_status.version == DUAL_VERSION && g_m64_status.profile_id == M6_DUAL_PROFILE);
    CHECK(g_m64_status.allow_vm == M6_DUAL_ALLOW_VM && g_m64_status.faults == 0);
    CHECK(bench.counters[0].width == 32 && bench.counters[1].width == 16);
}
static void command(uint32_t now,uint32_t code)
{
    g_m64_input.request = (++sequence << 8) | code; dual_bench_step(&bench, now);
}
static void pulse(uint32_t now,uint32_t code,int a,int b)
{
    g_m64_input.stop = 0; command(now, D_ENABLE);
    CHECK(g_m64_status.state == M6_ENABLED && TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
    want_a = a == 0 ? 0u : 160u; want_b = b == 0 ? 0u : 160u;
    command(now + 1u, code);
    CHECK(g_m64_status.state == M6_PULSE && bench.motor.running);
    CHECK(TIM4->CCR1 == want_a && TIM4->CCR2 == want_b);
    CHECK(g_m64_status.requested_a == a && g_m64_status.requested_b == b);
    uint32_t pins = (a == 0 ? 0u : a > 0 ? GPIO_PIN_0 : GPIO_PIN_1) |
                    (b == 0 ? 0u : b > 0 ? GPIO_PIN_3 : GPIO_PIN_4);
    CHECK((GPIOD->output & (GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_3|GPIO_PIN_4)) == pins);
    CHECK(((GPIOD->output & GPIO_PIN_2) != 0) == (M6_DUAL_ALLOW_VM != 0));
}
static void expect_stop(void) { expect_clear = true; old_a = TIM4->CCR1; old_b = TIM4->CCR2; }
static void count_tests(void)
{
    encoder_count_t a, b;
    CHECK(encoder_count_reset(&a,32,UINT32_MAX-5u) == EC_OK);
    CHECK(encoder_count_reset(&b,16,65530) == EC_OK);
    CHECK(encoder_count_sample(&a,4) == EC_OK && a.delta == 10);
    CHECK(encoder_count_sample(&b,4) == EC_OK && b.delta == 10);
    CHECK(encoder_count_sample(&a,UINT32_MAX-5u) == EC_OK && a.delta == -10 && a.position == 0);
    CHECK(encoder_count_sample(&b,65530) == EC_OK && b.delta == -10 && b.position == 0);
    CHECK(encoder_count_reset(&b,16,0) == EC_OK);
    CHECK(encoder_count_sample(&b,32768) == EC_HALF_RANGE && b.delta == 0);
    CHECK(encoder_count_reset(&a,32,0) == EC_OK);
    CHECK(encoder_count_sample(&a,0x80000000u) == EC_HALF_RANGE);
    for (uint8_t width=16; width<=32; width=(uint8_t)(width+16u)) {
        CHECK(encoder_count_reset(&a,width,100) == EC_OK);
        a.position = INT64_MAX; CHECK(encoder_count_sample(&a,101) == EC_POSITION_OVERFLOW);
        CHECK(a.position == INT64_MAX && a.delta == 0);
        CHECK(encoder_count_reset(&a,width,100) == EC_OK);
        a.position = INT64_MIN; CHECK(encoder_count_sample(&a,99) == EC_POSITION_OVERFLOW);
        CHECK(a.position == INT64_MIN && a.delta == 0);
    }
}
int main(void)
{
    count_tests(); reset_hal(); dual_bench_fatal(&bench,0); safe();
    CHECK(g_m64_status.faults == DF_PLATFORM && g_m64_status.version == DUAL_VERSION);
    CHECK(!dual_bench_init(NULL,0)); dual_bench_step(NULL,0); dual_bench_fatal(NULL,0);
    for (uint32_t code=D_A_FORWARD;code<=D_BOTH_NP;++code) {
        static const int a[]={1,-1,0,0,1,-1,1,-1}, b[]={0,0,1,-1,1,-1,-1,1};
        init(0); pulse(0,code,a[code-D_A_FORWARD],b[code-D_A_FORWARD]);
        TIM2->CNT = 7; TIM3->CNT = 65530; dual_bench_step(&bench,10);
        CHECK(g_m64_status.encoder[0].position == 7 && g_m64_status.encoder[1].position == -6);
        CHECK(bench.motor.running && TIM4->CCR1 == want_a && TIM4->CCR2 == want_b);
        TIM2->CNT = 4; TIM3->CNT = 4; dual_bench_step(&bench,20);
        CHECK(g_m64_status.encoder[0].delta == -3 && g_m64_status.encoder[1].delta == 10);
        CHECK(g_m64_status.encoder[0].position == 4 && g_m64_status.encoder[1].position == 4);
        g_m64_snapshot_request = 7; dual_bench_step(&bench,21);
        dual_status_t frozen = g_m64_snapshot;
        CHECK(frozen.snapshot_id == 7 && !(frozen.publish_seq & 1u));
        expect_stop(); command(30,D_STOP); safe();
        CHECK(g_m64_status.reason == M6_STOPPED && g_m64_status.acknowledged == g_m64_input.request);
        TIM2->CNT=8; TIM3->CNT=2; dual_bench_step(&bench,40); safe();
        CHECK(g_m64_status.encoder[0].position == 8 && g_m64_status.encoder[1].position == 2);
        dual_status_t still = g_m64_snapshot; CHECK(memcmp(&still,&frozen,sizeof frozen) == 0);
        g_m64_snapshot_request=8; dual_bench_step(&bench,41);
        CHECK(g_m64_snapshot.encoder[0].position == 8 && g_m64_snapshot.encoder[1].position == 2);
        CHECK(g_m64_snapshot.snapshot_id == 8 && g_m64_status.last_sequence == sequence);
        CHECK(releases == (M6_DUAL_ALLOW_VM ? 1u : 0u));
    }
    init(0); command(0,D_ENABLE); safe(); /* Held STOP consumes sequence. */
    g_m64_input.stop=0; dual_bench_step(&bench,1); safe(); command(2,D_BOTH_PP); safe();
    init(0); pulse(0,D_BOTH_PP,1,1); dual_bench_step(&bench,100); CHECK(bench.motor.running);
    expect_stop(); command(101,D_ENABLE); safe(); CHECK(g_m64_status.reason == M6_EXPIRED);
    dual_bench_step(&bench,102); safe(); command(103,D_BOTH_PP); safe();
    init(0); pulse(0,D_BOTH_PN,1,-1); expect_stop(); command(2,D_BOTH_NP); safe();
    CHECK(g_m64_status.reason == M6_NOT_ENABLED); /* No live reversal. */
    init(0); pulse(0,D_BOTH_PP,1,1); expect_stop(); g_m64_input.request=D_DISABLE;
    dual_bench_step(&bench,2); safe(); /* Old-sequence disable still wins. */
    init(0); pulse(0,D_BOTH_PP,1,1); expect_stop(); g_m64_input.stop=1;
    command(2,D_ENABLE); safe(); g_m64_input.stop=0; dual_bench_step(&bench,3); safe();
    init(0); pulse(0,D_BOTH_PP,1,1); expect_stop(); command(2,255); safe();
    CHECK(g_m64_status.reason == M6_INVALID);
    init(0); pulse(0,D_BOTH_PP,1,1);
    for (uint32_t t=10;t<=100;t+=10) dual_bench_step(&bench,t);
    expect_stop(); dual_bench_step(&bench,101); safe(); dual_bench_step(&bench,102); safe(); /* no repeats */
    init(0);pulse(0,D_BOTH_PP,1,1);g_m64_input.request=(1u<<8)|D_BOTH_NN;
    dual_bench_step(&bench,10);CHECK(g_m64_status.state==M6_PULSE && g_m64_status.requested_a==1 && g_m64_status.last_sequence==2);
    expect_stop();dual_bench_step(&bench,101);safe(); /* Reordered direction cannot reverse or extend. */
    init(0);bench.status.last_sequence=0xFFFFFFu;g_m64_input.stop=0;command(0,D_ENABLE);safe();
    init(0);pulse(0,D_BOTH_PP,1,1);bench.status.state=99;expect_stop();dual_bench_step(&bench,2);safe();
    CHECK(g_m64_status.state==M6_FAULT && g_m64_status.motor_faults==2 && g_m64_status.faults==DF_MOTOR);
    for (unsigned bad=0;bad<2;++bad) {
        init(0); pulse(0,D_BOTH_PP,1,1); expect_stop();
        if(bad==0) TIM2->CNT=0x80000000u; else TIM3->CNT=32768;
        dual_bench_step(&bench,10); safe();
        CHECK(g_m64_status.state == M6_FAULT && g_m64_status.faults == (bad==0?DF_ENCODER_A:DF_ENCODER_B));
        CHECK(g_m64_status.encoder[bad].error == EC_HALF_RANGE && g_m64_status.encoder[1u-bad].valid == 1);
        TIM2->CNT=9;TIM3->CNT=11;command(20,D_ENABLE);safe();command(21,D_A_FORWARD);safe();
        command(22,D_STOP);command(23,D_ENABLE);safe();CHECK(g_m64_status.state==M6_FAULT);
    }
    for(unsigned bad=0;bad<2;++bad) {
        init(0);pulse(0,D_BOTH_PP,1,1);
        bench.counters[bad].position=INT64_MAX;bench.status.encoder[bad].position=INT64_MAX;
        if(bad==0)TIM2->CNT=1;else TIM3->CNT=1;
        expect_stop();dual_bench_step(&bench,10);safe();
        CHECK(g_m64_status.encoder[bad].error==EC_POSITION_OVERFLOW && g_m64_status.encoder[bad].position==INT64_MAX);
    }
    init(0);pulse(0,D_BOTH_PP,1,1);expect_stop();dual_bench_step(&bench,102);safe();
    CHECK(g_m64_status.faults==(DF_ENCODER_A|DF_ENCODER_B) && g_m64_status.encoder[1].error==D_GAP_ERROR);
    init(0);g_m64_input.stop=0;command(101,D_ENABLE);safe();CHECK(g_m64_status.state==M6_FAULT);
    init(UINT32_MAX-5u);pulse(UINT32_MAX-5u,D_BOTH_PP,1,1);TIM3->CNT=1;dual_bench_step(&bench,4);
    CHECK(g_m64_status.encoder[1].delta==1);expect_stop();dual_bench_step(&bench,95);safe();
    init(0);g_m64_input.stop=0;command(0,D_ENABLE);
    for(uint32_t t=10;t<5000;t+=10)dual_bench_step(&bench,t);
    expect_stop();command(5000,D_BOTH_PP);safe();CHECK(g_m64_status.reason==M6_EXPIRED);
    for(uint32_t fail=1;fail<=5;++fail) {
        reset_hal();fail_pwm=fail;CHECK(!dual_bench_init(&bench,0));safe();CHECK(g_m64_status.faults&DF_MOTOR);
    }
    for(uint32_t fail=1;fail<=4;++fail) {
        reset_hal();fail_enc=fail;CHECK(!dual_bench_init(&bench,0));safe();
        CHECK(g_m64_status.faults&(fail<=2?DF_ENCODER_A:DF_ENCODER_B));
        g_m64_input.stop=0;command(0,D_ENABLE);command(1,D_BOTH_PP);safe();CHECK(g_m64_status.state==M6_FAULT);
    }
    for(unsigned clock=0;clock<3;++clock) {
        reset_hal();if(clock==0)SystemCoreClock=8000000;else if(clock==1)pclk=8000000;else fake_rcc.CFGR=4u<<10;
        CHECK(!dual_bench_init(&bench,0));safe();
    }
    init(0); CHECK(dual_motor_enable(&bench.motor));want_a=80;want_b=160;
    CHECK(dual_motor_run(&bench.motor,1,-1,100,200));expect_stop();dual_motor_disable(&bench.motor);safe();
    const int32_t dirs[][2]={{2,1},{1,-2},{0,0},{0,1},{1,0},{1,1},{1,1},{1,1},{1,1}};
    const uint16_t duties[][2]={{100,100},{100,100},{0,0},{1,100},{100,1},{201,100},{100,201},{0,100},{100,0}};
    for(unsigned i=0;i<sizeof dirs/sizeof dirs[0];++i) {
        CHECK(dual_motor_enable(&bench.motor));CHECK(!dual_motor_run(&bench.motor,dirs[i][0],dirs[i][1],duties[i][0],duties[i][1]));safe();
    }
    init(0);pulse(0,D_BOTH_PP,1,1);expect_stop();dual_bench_fatal(&bench,2);safe();
    CHECK(g_m64_status.faults==DF_PLATFORM && !g_m64_status.encoder[0].valid && !g_m64_status.encoder[1].valid);
    puts("PASS dual directions/STBY ordering, width32/16 wrap/overflow, independent samples, global faults/no restart, snapshots");
    printf("RESULT: dual VM=%u FAKE HAL ONLY PASS, %u checks\n",(unsigned)M6_DUAL_ALLOW_VM,checks);
    return 0;
}

#include "speed_bench.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
GPIO_TypeDef fake_gpiod, fake_gpioa;
TIM_TypeDef fake_tim4, fake_tim2, fake_tim3;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock = 16000000;
static uint32_t checks, pwm_calls, enc_calls, fail_pwm, fail_enc, pclk = 16000000;
static uint32_t releases;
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
            CHECK(0 /* No output release is allowed in this observation profile. */);
            CHECK(TIM4->CCR1 == 0 && TIM4->CCR2 == 0);
            CHECK((p->output & (GPIO_PIN_0|GPIO_PIN_1)) != (GPIO_PIN_0|GPIO_PIN_1));
            CHECK((p->output & (GPIO_PIN_3|GPIO_PIN_4)) != (GPIO_PIN_3|GPIO_PIN_4));
            CHECK((p->output & (GPIO_PIN_0|GPIO_PIN_1)) == 0);
            CHECK((p->output & (GPIO_PIN_3|GPIO_PIN_4)) == 0);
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
static speed_bench_t bench;
static void safe(void)
{
    CHECK((GPIOD->output&31u)==0 && TIM4->CCR1==0 && TIM4->CCR2==0);
    CHECK(!bench.motor.enabled && !bench.motor.running && !bench.motor.allow_output);
    CHECK(g_m71b_status.motor_disabled==1 && g_m71b_status.allow_vm==0 && releases==0);
}
static void init_at(uint32_t now)
{
    fake_gpiod.output=fake_gpioa.output=fake_rcc.CFGR=0;
    fake_tim4=fake_tim2=fake_tim3=(TIM_TypeDef){0};
    SystemCoreClock=pclk=16000000; pwm_calls=enc_calls=fail_pwm=fail_enc=releases=0;
    expect_clear=false; CHECK(speed_bench_init(&bench,now)); safe();
    CHECK(g_m71b_status.version==SPEED_VERSION && g_m71b_status.init_state==1);
    CHECK(g_m71b_status.raw[0].valid==1 && g_m71b_status.raw[1].valid==1);
    CHECK(!g_m71b_status.right_a.valid && !g_m71b_status.left_b.valid);
}
static void tick(uint32_t t,uint32_t a,uint32_t b)
{
    TIM2->CNT=a;TIM3->CNT=b;speed_bench_step(&bench,t);safe();
    CHECK((g_m71b_status.publish_seq&1u)==0);
}
int main(void)
{
    init_at(0);
    for(uint32_t t=1;t<=1000;++t) tick(t,0,0);
    CHECK(g_m71b_status.raw[0].samples==100 && g_m71b_status.raw[1].samples==100);
    CHECK(g_m71b_status.right_a.valid&&g_m71b_status.left_b.valid);
    CHECK(g_m71b_status.right_a.rpm==0&&g_m71b_status.left_b.linear_mps==0);
    init_at(0);
    for(uint32_t t=10;t<=400;t+=10) tick(t,0u-t*14u/10u,t*28u/10u);
    CHECK(bench.status.raw[0].position==-560 && bench.status.raw[1].position==1120);
    CHECK(g_m71b_status.right_a.rpm==60 && g_m71b_status.left_b.rpm==120);
    CHECK(g_m71b_status.right_a.delta_counts==140 && g_m71b_status.left_b.delta_counts==280);
    CHECK(g_m71b_snapshot.publish_seq==0);
    g_m71b_snapshot_request=7;tick(401,TIM2->CNT,TIM3->CNT);
    speed_bench_status_t snapshot=g_m71b_snapshot;
    CHECK(snapshot.snapshot_id==7 && snapshot.publish_seq==2 && snapshot.tick_ms==401);
    for(uint32_t t=410;t<=600;t+=10)tick(t,TIM2->CNT,TIM3->CNT);
    CHECK(memcmp(&snapshot,(const void *)&g_m71b_snapshot,sizeof snapshot)==0);
    g_m71b_snapshot_request=8;tick(601,TIM2->CNT,TIM3->CNT);
    CHECK(g_m71b_snapshot.snapshot_id==8 && g_m71b_snapshot.publish_seq==4);
    CHECK(g_m71b_snapshot.right_a.valid && g_m71b_snapshot.right_a.rpm==0);
    /* Deliberately corrupted previous PWM is cleared STBY-first on each step. */
    TIM4->CCR1=160;TIM4->CCR2=160;old_a=old_b=160;expect_clear=true;
    tick(602,TIM2->CNT,TIM3->CNT);CHECK(!expect_clear);
    init_at(UINT32_MAX-49u);
    for(uint32_t i=1;i<=10;++i)tick(UINT32_MAX-49u+i*10u,0u-i*14u,i*14u);
    CHECK(g_m71b_status.right_a.valid&&g_m71b_status.right_a.rpm==60);
    /* B16bit and A32bit wrap go through the existing counter module. */
    init_at(0);CHECK(encoder_count_reset(&bench.counters[0],32,UINT32_MAX-2u)==EC_OK);
    CHECK(encoder_count_reset(&bench.counters[1],16,UINT16_MAX-2u)==EC_OK);
    tick(10,1,1);CHECK(bench.status.raw[0].position==4&&bench.status.raw[1].position==4);
    tick(20,UINT32_MAX-2u,UINT16_MAX-2u);CHECK(bench.status.raw[0].position==0&&bench.status.raw[1].position==0);
    init_at(0);
    for(uint32_t t=10;t<=100;t+=10)tick(t,0u-t,t);
    bench.adapters[0].ready=false;tick(110,0,110);
    CHECK(!g_m71b_status.right_a.valid&&g_m71b_status.left_b.valid);
    CHECK(g_m71b_status.raw[0].faults&&g_m71b_status.right_a.status==ES_BAD_SAMPLE);
    bench.adapters[0].ready=true;tick(120,0,120);CHECK(!g_m71b_status.right_a.valid); /* Latched producer. */
    init_at(0);tick(101,0,0);
    CHECK(g_m71b_status.raw[0].error==D_GAP_ERROR&&g_m71b_status.raw[1].error==D_GAP_ERROR);
    tick(111,0,0);CHECK(!g_m71b_status.right_a.valid&&!g_m71b_status.left_b.valid);
    init_at(0);tick(100,UINT32_C(0x80000000),0);
    CHECK(g_m71b_status.raw[0].error==EC_HALF_RANGE&&!g_m71b_status.right_a.valid);
    init_at(0);speed_bench_fatal(&bench,1);safe();
    CHECK(g_m71b_status.faults&DF_PLATFORM);CHECK(!g_m71b_status.right_a.valid&&!g_m71b_status.left_b.valid);
    speed_bench_step(NULL,0);speed_bench_fatal(NULL,0);CHECK(!speed_bench_init(NULL,0));
    for(unsigned i=1;i<=4;++i) {
        init_at(0);enc_calls=0;fail_enc=i;CHECK(!speed_bench_init(&bench,0));safe();
        CHECK(g_m71b_status.faults&(i<=2?DF_ENCODER_A:DF_ENCODER_B));
    }
    for(unsigned i=1;i<=5;++i) {
        init_at(0);pwm_calls=0;fail_pwm=i;CHECK(!speed_bench_init(&bench,0));safe();CHECK(g_m71b_status.faults&DF_MOTOR);
    }
    init_at(0);pclk=8000000;CHECK(!speed_bench_init(&bench,0));safe();
    init_at(0);fake_rcc.CFGR=0x1000;CHECK(!speed_bench_init(&bench,0));safe();
    printf("RESULT: speed VM-OFF bench %u checks PASS; frame=%zu context=%zu bytes\n",checks,sizeof(speed_bench_status_t),sizeof(speed_bench_t));return 0;
}

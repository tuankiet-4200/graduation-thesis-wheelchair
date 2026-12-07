#include "powered_speed_bench.h"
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
#include <math.h>
static powered_speed_bench_t bench;
static uint32_t now;
static void safe(void)
{
    CHECK((GPIOD->output&31u)==0 && TIM4->CCR1==0 && TIM4->CCR2==0);
    CHECK(!bench.execution.motor.enabled&&!bench.execution.motor.running);
    CHECK(bench.status.motor.active_motor==0);
}
static void init_at(uint32_t tick)
{
    fake_gpiod.output=fake_gpioa.output=fake_rcc.CFGR=0;
    fake_tim4=fake_tim2=fake_tim3=(TIM_TypeDef){0};
    SystemCoreClock=pclk=16000000;
    pwm_calls=enc_calls=fail_pwm=fail_enc=sequence=releases=0;
    want_a=want_b=0;expect_clear=false;now=tick;
    CHECK(powered_speed_init(&bench,now));safe();
    CHECK(g_m71_input.stop==1&&g_m71_input.request==0);
    CHECK(g_m71c_status.motor.base.version==PS_VERSION&&g_m71c_status.motor.base.profile_id==3);
    CHECK(g_m71c_status.motor.base.allow_vm==1&&g_m71c_status.init_state==1);
    CHECK(g_m71c_trace.count==0&&g_m71c_trace.generation==0);
}
static void tick(uint32_t ms,int32_t da,int32_t db)
{
    now+=ms;TIM2->CNT+=(uint32_t)da;TIM3->CNT=(TIM3->CNT+(uint32_t)db)&UINT16_MAX;
    powered_speed_step(&bench,now);
    CHECK((g_m71c_status.motor.base.publish_seq&1u)==0);
}
static void advance(uint32_t duration,int32_t da,int32_t db)
{ for(uint32_t i=0;i<duration;i+=10)tick(10,da,db); }
static void command(uint32_t code,uint32_t ms,uint32_t duty)
{
    uint32_t word=(++sequence<<8)|code;
    g_m71_input.duration_ms=ms;g_m71_input.duty_permille=duty;g_m71_input.binding=word;g_m71_input.request=word;
    want_a=code==D_A_FORWARD||code==D_A_REVERSE?800u*duty/1000u:0;
    want_b=code==D_B_FORWARD||code==D_B_REVERSE?800u*duty/1000u:0;
    tick(1,0,0);
}
static void arm(void)
{
    g_m71_input.stop=0;command(D_ENABLE,100,200);
    CHECK(bench.status.motor.base.state==M6_ENABLED&&bench.execution.motor.enabled);
}
static void stop(void)
{
    old_a=TIM4->CCR1;old_b=TIM4->CCR2;expect_clear=true;
    g_m71_input.stop=1;tick(1,0,0);safe();CHECK(!expect_clear);
}
static void movements(void)
{
    const uint32_t commands[]={D_A_FORWARD,D_A_REVERSE,D_B_FORWARD,D_B_REVERSE};
    for(unsigned i=0;i<4;++i) {
        init_at(0);advance(200,0,0);
        CHECK(bench.status.right_a.valid&&bench.status.left_b.valid);
        CHECK(bench.status.right_a.rpm==0&&bench.status.left_b.rpm==0);
        arm();command(commands[i],1000,200);
        CHECK(bench.status.motor.base.state==M6_PULSE&&g_m71c_trace.count==1);
        int32_t rawsign=(i%2u==0)?14:-14;
        advance(200,i<2?rawsign:0,i>=2?rawsign:0);
        const encoder_speed_result_t *moving=i<2?&bench.status.right_a:&bench.status.left_b;
        const encoder_speed_result_t *idle=i<2?&bench.status.left_b:&bench.status.right_a;
        float expected=(i==0||i==3)?-60.0f:60.0f;
        CHECK(moving->valid&&fabsf(moving->rpm-expected)<0.001f);
        CHECK(idle->valid&&idle->rpm==0);
        CHECK(bench.status.motor.base.running==1&&bench.status.motor.active_motor==(i<2?1u:2u));
        g_m71c_snapshot_request=1;tick(1,0,0);
        powered_speed_status_t frozen=g_m71c_snapshot;
        CHECK(frozen.motor.base.snapshot_id==1&&frozen.motor.base.publish_seq==2);
        CHECK(frozen.motor.base.state==M6_PULSE);
        int64_t before=bench.status.motor.base.encoder[i<2?0:1].position;
        stop();CHECK(bench.status.motor.termination_reason==M6_STOPPED);
        CHECK(moving->valid&&moving->rpm!=0); /* STOP does not invent zero. */
        advance(30,i<2?rawsign:0,i>=2?rawsign:0);
        CHECK(bench.status.motor.base.encoder[i<2?0:1].position!=before);
        CHECK(moving->valid&&moving->rpm!=0);safe();
        advance(100,0,0);CHECK(moving->valid&&moving->fresh&&moving->rpm==0);safe();
        CHECK(memcmp(&frozen,(const void *)&g_m71c_snapshot,sizeof frozen)==0);
        advance(400,0,0);CHECK(g_m71c_trace.complete==1&&g_m71c_trace.dropped==0);
        CHECK(g_m71c_trace.termination_reason==M6_STOPPED&&g_m71c_trace.run_sequence==2);
        bool running=false,coast=false,zero=false;
        for(uint32_t j=0;j<g_m71c_trace.count;++j) {
            powered_speed_record_t r=g_m71c_trace.records[j];
            encoder_speed_result_t s=i<2?r.right_a:r.left_b;
            if(r.state==M6_PULSE&&s.valid&&s.rpm!=0)running=true;
            if(r.state==M6_DISABLED&&s.valid&&s.rpm!=0)coast=true;
            if(r.state==M6_DISABLED&&s.valid&&s.rpm==0)zero=true;
        }
        CHECK(running&&coast&&zero);
        uint32_t count=g_m71c_trace.count,seq=g_m71c_trace.publish_seq;
        advance(200,0,0);CHECK(g_m71c_trace.count==count&&g_m71c_trace.publish_seq==seq);safe();
    }
}
static void limits_faults(void)
{
    init_at(0);arm();command(D_A_FORWARD,4000,200);
    advance(3990,1,0);CHECK(bench.execution.motor.running);advance(10,1,0);safe();
    CHECK(bench.status.motor.termination_reason==M6_EXPIRED);
    CHECK(bench.status.motor.run_end_ms-bench.status.motor.run_start_ms==4000);
    advance(500,0,0);CHECK(g_m71c_trace.complete&&g_m71c_trace.count<=PS_TRACE_CAPACITY&&g_m71c_trace.dropped==0);
    uint32_t generation=g_m71c_trace.generation;arm();command(D_B_REVERSE,100,200);CHECK(g_m71c_trace.generation==generation+1);stop();
    const uint32_t durations[]={0,4001,100};const uint32_t duties[]={200,200,201};
    for(unsigned i=0;i<3;++i){init_at(0);arm();command(D_A_FORWARD,durations[i],duties[i]);safe();CHECK(bench.status.motor.command_result==CAL_REJECTED);}
    for(uint32_t code=D_BOTH_PP;code<=D_BOTH_NP;++code){init_at(0);arm();command(code,100,200);safe();}
    init_at(0);command(D_A_FORWARD,100,200);safe(); /* STOP held at boot. */
    init_at(0);arm();advance(1010,0,0);command(D_A_FORWARD,4000,200);safe(); /* unchanged5000 lease */
    init_at(0);arm();advance(5000,0,0);safe();
    init_at(0);advance(100,0,0);arm();command(D_B_FORWARD,1000,200);tick(101,0,0);safe();
    CHECK(bench.status.motor.base.faults&& !bench.status.right_a.valid&&!bench.status.left_b.valid);
    CHECK(isnan(bench.status.right_a.rpm)&&isnan(bench.status.left_b.rpm));
    advance(100,0,0);safe();CHECK(!bench.status.left_b.valid); /* No fault auto-recovery. */
    init_at(0);arm();command(D_A_FORWARD,1000,200);
    bench.execution.adapters[0].ready=false;tick(10,0,0);safe();CHECK(!bench.status.right_a.valid);
    init_at(0);advance(100,0,0);
    wheel_speed_result_t r;wheel_speed_get(&bench.wheels,now+101,&r);
    CHECK(!r.right_a.valid&&!r.right_a.fresh&&r.right_a.status==ES_STALE&&isnan(r.right_a.rpm));
    init_at(UINT32_MAX-49u);arm();command(D_B_REVERSE,100,200);advance(100,0,-1);safe();
    advance(500,0,0);CHECK(g_m71c_trace.complete&&g_m71c_trace.dropped==0);
    init_at(0);arm();command(D_A_FORWARD,1000,200);powered_speed_fatal(&bench,++now);safe();
    CHECK(bench.status.motor.base.faults&DF_PLATFORM);CHECK(!bench.status.right_a.valid);
    init_at(0);arm();command(D_A_FORWARD,1000,200);
    g_m71c_trace.count=PS_TRACE_CAPACITY; /* Inject a full trace to check drop/never-overwrite. */
    powered_speed_record_t last=g_m71c_trace.records[PS_TRACE_CAPACITY-1u];
    tick(20,1,0);CHECK(g_m71c_trace.count==PS_TRACE_CAPACITY&&g_m71c_trace.dropped==1);
    CHECK(memcmp(&last,(const void *)&g_m71c_trace.records[PS_TRACE_CAPACITY-1u],sizeof last)==0);
    stop();
    powered_speed_step(NULL,0);powered_speed_fatal(NULL,0);CHECK(!powered_speed_init(NULL,0));
    init_at(0);enc_calls=0;fail_enc=1;CHECK(!powered_speed_init(&bench,0));safe();
    init_at(0);pwm_calls=0;fail_pwm=1;CHECK(!powered_speed_init(&bench,0));safe();
    init_at(0);advance(1000,0,0);safe();CHECK(!g_m71c_trace.count); /* No automatic restart. */
}
int main(void)
{
    movements();limits_faults();
    printf("RESULT: powered speed FAKE HAL ONLY %u checks PASS; frame=%zu trace=%zu context=%zu bytes\n",checks,sizeof(powered_speed_status_t),sizeof(powered_speed_trace_t),sizeof(powered_speed_bench_t));return 0;
}

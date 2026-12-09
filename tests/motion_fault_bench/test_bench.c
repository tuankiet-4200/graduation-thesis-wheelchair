#include "motion_bench.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
GPIO_TypeDef fake_gpiod, fake_gpioa;
TIM_TypeDef fake_tim4, fake_tim2, fake_tim3;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock = 16000000;
static uint32_t checks, pwm_calls, enc_calls, fail_pwm, fail_enc, pclk = 16000000;
static uint32_t sequence, releases;
static bool expect_clear;
static uint32_t old_a, old_b;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
void fake_tim2_reset(void) { fake_tim2 = (TIM_TypeDef){0}; }
void fake_tim3_reset(void) { fake_tim3 = (TIM_TypeDef){0}; }
uint32_t HAL_RCC_GetPCLK1Freq(void) { return pclk; }
void HAL_GPIO_WritePin(GPIO_TypeDef *p,uint16_t pins,GPIO_PinState state)
{
    CHECK(p==GPIOD);
    if(state==GPIO_PIN_SET) {
        CHECK(M74_ALLOW_VM==1);
        if(pins&GPIO_PIN_2) {CHECK(TIM4->CCR1<=160&&TIM4->CCR2<=160);CHECK(TIM4->CCR1||TIM4->CCR2);++releases;}
        else CHECK((p->output&GPIO_PIN_2)==0&&TIM4->CCR1==0&&TIM4->CCR2==0);
        p->output|=pins;
    } else {
        if((pins&GPIO_PIN_2)&&expect_clear){CHECK(TIM4->CCR1==old_a&&TIM4->CCR2==old_b);expect_clear=false;}
        if(!(pins&GPIO_PIN_2))CHECK(!(p->output&GPIO_PIN_2));
        p->output&=~(uint32_t)pins;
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
static m74_bench_t bench;
static uint32_t now,raw_a,raw_b,fake_cycles,late_hook;
uint32_t m74_cycle_now(void){fake_cycles+=160u;return fake_cycles;}
uint32_t m74_now_ms(void){return now;}
bool m74_cycle_available(void){return true;}
void m74_before_apply_hook(void){if(late_hook==1)g_m74_input.stop=1;if(late_hook==2)g_m74_input.binding^=1;if(late_hook==3)now+=1000;late_hook=0;}
static void off(void)
{
    CHECK((GPIOD->output&31u)==0&&TIM4->CCR1==0&&TIM4->CCR2==0);
    CHECK(!bench.motor.enabled&&!bench.stby);
    for(unsigned i=0;i<2;++i)CHECK(!bench.pi[i].result.enabled&&bench.pi[i].result.signed_duty_permille==0&&bench.pi[i].result.integral_permille==0);
}
static void tick(uint32_t ms,int32_t right,int32_t left)
{
    now+=ms;raw_a+=(uint32_t)(-(int64_t)right);raw_b=(raw_b+(uint32_t)left)&UINT16_MAX;
    TIM2->CNT=raw_a;TIM3->CNT=raw_b;m74_bench_step(&bench,now);
    CHECK(!(g_m74_status.publish_seq&1u));CHECK(TIM4->CCR1<=160&&TIM4->CCR2<=160);CHECK(!(TIM4->CR1&TIM_CR1_UDIS));
    if(!M74_ALLOW_VM)CHECK(!(GPIOD->output&31u)&&TIM4->CCR1==0&&TIM4->CCR2==0&&!bench.stby);
}
static void advance(uint32_t ms,int32_t dr,int32_t dl)
{for(uint32_t t=0;t<ms;t+=10)tick(10,dr,dl);}
static void init_at(uint32_t start)
{
    fake_tim4=fake_tim2=fake_tim3=(TIM_TypeDef){0};fake_gpiod.output=fake_gpioa.output=fake_rcc.CFGR=0;
    pwm_calls=enc_calls=fail_pwm=fail_enc=sequence=releases=late_hook=0;SystemCoreClock=pclk=16000000;expect_clear=false;
    now=start;raw_a=raw_b=0;g_m74_input.stop=0;g_m74_input.request=0x12340a;
    CHECK(m74_bench_init(&bench,now));off();CHECK(g_m74_input.stop==1&&g_m74_input.request==0);
    CHECK(g_m74_status.version==M74_VERSION&&g_m74_status.init_state==1&&g_m74_status.record.state==MOTION_DISABLED);
    CHECK(!g_m74_status.record.wheel[0].compare&&!g_m74_status.record.wheel[1].compare);
    advance(400,0,0);CHECK(bench.input.right_speed.valid==1&&bench.input.left_speed.valid==1);
    CHECK(bench.input.right_speed.rpm==0&&bench.input.left_speed.rpm==0);off();
}
static void cmd(uint32_t code,uint32_t duration)
{
    uint32_t request=(++sequence<<8)|code;
    g_m74_input.duration_ms=duration;g_m74_input.binding=request;g_m74_input.request=request;tick(1,0,0);
}
static void arm(void){g_m74_input.stop=0;cmd(M74_ARM,3000);}
static void start(uint32_t code,uint32_t duration)
{arm();CHECK(bench.motion.output.state==MOTION_ARMED_IDLE);cmd(code,duration);CHECK(bench.motion.output.drive_permit&&g_m74_trace.generation);}
static void stop(void)
{
    old_a=TIM4->CCR1;old_b=TIM4->CCR2;expect_clear=true;
    g_m74_input.stop=1;tick(1,0,0);off();CHECK(!expect_clear);
}
#if M74_INJECTION_ENABLED
static void ack(void){CHECK(g_m74_trace.complete==1);g_m74_input.trace_ack=g_m74_trace.generation;tick(1,0,0);}
static void scenario(uint32_t n)
{g_m74_input.injection=n;tick(10,0,0);advance(400,0,0);CHECK(bench.injection==n);}
#endif
static void run_steps(uint32_t ms)
{for(uint32_t i=0;i<ms;i+=10)tick(10,M74_ALLOW_VM?7:0,M74_ALLOW_VM?7:0);}
#if M74_INJECTION_ENABLED
static void global_fault(uint32_t reason,uint32_t mask)
{
    off();CHECK(!bench.authorized&&!bench.input.authorized&&!bench.motion.output.drive_permit);
    CHECK(bench.faults&M74_F_MONITOR);CHECK(bench.monitor.output.state==MM_FAULT_LATCHED);
    CHECK(bench.monitor.output.reason==(mm_reason_t)reason&&bench.monitor.output.wheel_mask==mask);
    CHECK(bench.monitor_off_ms==bench.monitor.output.trip_ms);
    CHECK(g_m74_status.record.monitor.pi_enabled_mask==0);
}
#endif
static void injected(void)
{
#if M74_INJECTION_ENABLED
    for(uint32_t n=2;n<=5;++n){
        init_at(0);scenario(n);start(M74_FORWARD,3000);uint32_t start_ms=bench.motion.start_ms;
        for(unsigned j=0;j<200&&bench.motion.output.drive_permit;++j)tick(10,0,0);
        uint32_t reason=n==2?MM_STARTUP_FAILURE:n==3?MM_RUNNING_NO_MOTION:n==4?MM_SPEED_MISMATCH:MM_WRONG_DIRECTION;
        global_fault(reason,n==4?MM_BOTH:MM_WHEEL_A);
        if(n==2)CHECK(bench.monitor.output.trip_ms-start_ms==440);
        if(n==4)CHECK(bench.monitor.output.trip_ms-start_ms>=1300);
        printf("SIMULATED scenario=%u reason=%u mask=%u activation_ms=%u shutdown_ms=%u CCR1=%u CCR2=%u STBY=%u authorization=%u PI_mask=%u\n",
            n,reason,bench.monitor.output.wheel_mask,bench.monitor.output.trip_ms-start_ms,
            bench.monitor_off_ms-start_ms,(unsigned)TIM4->CCR1,(unsigned)TIM4->CCR2,
            bench.stby?1u:0u,bench.authorized?1u:0u,bench.status.record.monitor.pi_enabled_mask);
        uint32_t trip=bench.monitor.output.trip_ms;
        cmd(M74_CLEAR,3000);CHECK(bench.clear_count==0&&bench.clear_rejected==1);global_fault(reason,n==4?3:1);
        cmd(M74_FORWARD,3000);off();CHECK(!bench.authorized&&bench.monitor.output.trip_ms==trip);
        advance(1000,0,0);ack();g_m74_input.stop=1;cmd(M74_CLEAR,3000);CHECK(bench.clear_count==0);
        g_m74_input.stop=0;cmd(M74_CLEAR,3000);
        CHECK(bench.clear_count==1&&bench.faults==0&&bench.motion.output.state==MOTION_DISABLED);
        off();CHECK(bench.monitor.output.state==MM_INACTIVE&&bench.monitor.output.inhibit);
        advance(400,0,0);off();scenario(1);start(M74_FORWARD,1000);advance(200,0,0);
        CHECK(bench.monitor.output.state==MM_RUNNING);stop();advance(1000,0,0);ack();
        CHECK(!(bench.faults&M74_F_MONITOR));
    }
    init_at(0);scenario(1);start(M74_LEFT,3000);
    for(unsigned i=0;i<300&&bench.motion.output.drive_permit;++i)tick(10,0,0);
    CHECK(bench.motion.output.turn_crossed&&bench.motion.output.pending_result==MOTION_REASON_COMPLETED);
    off();advance(1000,0,0);CHECK(bench.motion.output.state==MOTION_DISABLED&&bench.faults==0);
    g_m74_snapshot_request=77;tick(1,0,0);
    FILE *f=fopen("build/status.bin","wb");CHECK(f!=NULL);CHECK(fwrite((const void*)&g_m74_snapshot,1,sizeof(g_m74_snapshot),f)==sizeof(g_m74_snapshot));CHECK(fclose(f)==0);
    f=fopen("build/trace.bin","wb");CHECK(f!=NULL);size_t len=208u+(size_t)g_m74_trace.count*sizeof(m74_record_t);
    CHECK(fwrite((const void*)&g_m74_trace,1,len,f)==len);CHECK(fclose(f)==0);
#else
    init_at(0);g_m74_input.injection=1;tick(10,0,0);CHECK(bench.faults&M74_F_CONFIG);off();CHECK(bench.injection==0);
#endif
}
static void real_path(void)
{
    init_at(0);start(M74_FORWARD,1000);run_steps(200);
    if(M74_ALLOW_VM)CHECK(bench.monitor.output.state==MM_RUNNING);
    stop();CHECK(!(bench.faults&M74_F_MONITOR));
    init_at(0);start(M74_FORWARD,1000);run_steps(200);
    late_hook=1;tick(20,M74_ALLOW_VM?14:0,M74_ALLOW_VM?14:0);off();CHECK(!(bench.faults&M74_F_MONITOR));
    init_at(0);start(M74_FORWARD,300);run_steps(300);off();CHECK(bench.motion.output.pending_result==MOTION_REASON_TIMEOUT);
    CHECK(!(bench.faults&M74_F_MONITOR));
    init_at(0);start(M74_FORWARD,1000);g_m74_input.revoke=1;tick(1,0,0);off();CHECK(!(bench.faults&M74_F_MONITOR));
    init_at(0);start(M74_FORWARD,1000);uint32_t began=bench.motion.start_ms;tick(20,0,0);cmd(M74_FORWARD,1000);
    off();CHECK(bench.motion.start_ms==began&&!bench.authorized);
    init_at(0);start(M74_FORWARD,1000);late_hook=3;tick(20,0,0);off();CHECK(bench.faults&M74_F_TIMING);
    init_at(0);start(M74_FORWARD,1000);g_m74_input.injection=1;tick(10,0,0);off();CHECK(bench.faults&M74_F_CONFIG);
}
int main(void)
{
    injected();real_path();
    printf("PASS M74 integration VM=%u injection=%u: %u checks;context=%zu status=%zu record=%zu trace=%zu bytes;FAKE HAL ONLY\n",M74_ALLOW_VM,M74_INJECTION_ENABLED,checks,sizeof(bench),sizeof(m74_status_t),sizeof(m74_record_t),sizeof(m74_trace_t));return 0;
}

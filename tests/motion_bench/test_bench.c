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
        CHECK(M73_ALLOW_VM==1);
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
static m73_bench_t bench;
static uint32_t now,raw_a,raw_b,fake_cycles,late_hook;
uint32_t m73_cycle_now(void){fake_cycles+=160u;return fake_cycles;}
uint32_t m73_now_ms(void){return now;}
bool m73_cycle_available(void){return true;}
void m73_before_apply_hook(void){if(late_hook==1)g_m73_input.stop=1;if(late_hook==2)g_m73_input.binding^=1;if(late_hook==3)now+=1000;late_hook=0;}
static bool allowed(void)
{return !M73_ALLOW_VM||(M73_GEOMETRY_KIND==2&&M73_GEOMETRY_CONFIRMED==1&&(M73_MEASURED_MASK&1u)&&M73_TRACK_M>0);}
static void off(void)
{
    CHECK((GPIOD->output&31u)==0&&TIM4->CCR1==0&&TIM4->CCR2==0);
    CHECK(!bench.motor.enabled&&!bench.stby);
    for(unsigned i=0;i<2;++i)CHECK(!bench.pi[i].result.enabled&&bench.pi[i].result.signed_duty_permille==0&&bench.pi[i].result.integral_permille==0);
}
static void tick(uint32_t ms,int32_t right,int32_t left)
{
    now+=ms;raw_a+=(uint32_t)(-(int64_t)right);raw_b=(raw_b+(uint32_t)left)&UINT16_MAX;
    TIM2->CNT=raw_a;TIM3->CNT=raw_b;m73_bench_step(&bench,now);
    CHECK(!(g_m73_status.publish_seq&1u));CHECK(TIM4->CCR1<=160&&TIM4->CCR2<=160);CHECK(!(TIM4->CR1&TIM_CR1_UDIS));
    if(!M73_ALLOW_VM)CHECK(!(GPIOD->output&31u)&&TIM4->CCR1==0&&TIM4->CCR2==0&&!bench.stby);
}
static void advance(uint32_t ms,int32_t dr,int32_t dl)
{for(uint32_t t=0;t<ms;t+=10)tick(10,dr,dl);}
static void init_at(uint32_t start)
{
    fake_tim4=fake_tim2=fake_tim3=(TIM_TypeDef){0};fake_gpiod.output=fake_gpioa.output=fake_rcc.CFGR=0;
    pwm_calls=enc_calls=fail_pwm=fail_enc=sequence=releases=late_hook=0;SystemCoreClock=pclk=16000000;expect_clear=false;
    now=start;raw_a=raw_b=0;g_m73_input.stop=0;g_m73_input.request=0x12340a;
    CHECK(m73_bench_init(&bench,now));off();CHECK(g_m73_input.stop==1&&g_m73_input.request==0);
    CHECK(g_m73_status.version==M73_VERSION&&g_m73_status.init_state==1&&g_m73_status.record.state==MOTION_DISABLED);
    CHECK(!g_m73_status.record.wheel[0].compare&&!g_m73_status.record.wheel[1].compare);
    advance(400,0,0);CHECK(bench.input.right_speed.valid==1&&bench.input.left_speed.valid==1);
    CHECK(bench.input.right_speed.rpm==0&&bench.input.left_speed.rpm==0);off();
}
static void cmd(uint32_t code,uint32_t duration)
{
    uint32_t request=(++sequence<<8)|code;
    g_m73_input.duration_ms=duration;g_m73_input.binding=request;g_m73_input.request=request;tick(1,0,0);
}
static void arm(void){g_m73_input.stop=0;cmd(M73_ARM,3000);}
static void start(uint32_t code,uint32_t duration)
{arm();CHECK(bench.motion.output.state==MOTION_ARMED_IDLE);cmd(code,duration);CHECK(bench.motion.output.drive_permit&&g_m73_trace.generation);}
static void stop(void)
{
    old_a=TIM4->CCR1;old_b=TIM4->CCR2;expect_clear=true;
    g_m73_input.stop=1;tick(1,0,0);off();CHECK(!expect_clear);
}
static void boot_geometry(void)
{
    init_at(0);CHECK(bench.geometry_gate==allowed());
    if(!allowed()){
        arm();CHECK(bench.status.reject_reason==M73_R_GEOMETRY);off();
        for(uint32_t code=M73_FORWARD;code<=M73_RIGHT;++code){cmd(code,3000);off();CHECK(!g_m73_trace.generation);}
        CHECK(!bench.motion.output.drive_permit);
    }else{
        CHECK(g_m73_status.geometry_valid==1&&bench.motion.output.stationary_ms>=200);
        double expected=ceil(1000.0*DD_PI*M73_TRACK_M/(4.0*DD_PI*0.5*M73_DIAMETER_RIGHT_M)+M73_TURN_RESERVE_MS);
        CHECK(bench.status.min_turn_ms==(uint32_t)expected);
#ifdef M73_TEST_PHYSICAL
        CHECK(M73_TRACK_M==0.120&&M73_GEOMETRY_KIND==2&&M73_GEOMETRY_CONFIRMED==1&&M73_MEASURED_MASK==1&&M73_GEOMETRY_REVISION==2);
        CHECK(bench.status.min_turn_ms==1896&&bench.status.powered_geometry_allowed==1);
        CHECK(M73_DIAMETER_RIGHT_M==0.043&&M73_DIAMETER_LEFT_M==0.043&&M73_CPR_RIGHT==1400&&M73_CPR_LEFT==1400);
#endif
        arm();CHECK(bench.motion.output.state==MOTION_ARMED_IDLE);off();
        advance(100,0,0);off();CHECK(bench.status.pi_enable_count_a==0&&bench.status.pi_enable_count_b==0);
    }
}
static void directions(void)
{
    const uint32_t codes[]={M73_FORWARD,M73_BACKWARD,M73_LEFT,M73_RIGHT};
    const int32_t right[]={1,-1,1,-1},left[]={1,-1,-1,1};
    for(unsigned i=0;i<4;++i){
        init_at(0);start(codes[i],3000);CHECK(bench.status.pi_enable_count_a==1&&bench.status.pi_enable_count_b==1);
        CHECK(bench.pi[0].result.permitted_direction==right[i]&&bench.pi[1].result.permitted_direction==left[i]);
        tick(20,0,0);CHECK(bench.status.record.control_dt_ms==20);CHECK(bench.logical_duty[0]==right[i]*126&&bench.logical_duty[1]==left[i]*126);
        CHECK(TIM4->CCR1==(M73_ALLOW_VM?100u:0u)&&TIM4->CCR2==(M73_ALLOW_VM?100u:0u));
        if(M73_ALLOW_VM){CHECK(GPIOD->output&(right[i]>0?GPIO_PIN_1:GPIO_PIN_0));CHECK(GPIOD->output&(left[i]>0?GPIO_PIN_3:GPIO_PIN_4));}
        advance(200,right[i]*7,left[i]*7);CHECK(bench.motion.output.drive_permit);
        CHECK(bench.counters[0].position==-(int64_t)right[i]*140&&bench.counters[1].position==(int64_t)left[i]*140);
        CHECK(bench.input.feedback.right_a.position==(int64_t)right[i]*140&&bench.input.feedback.left_b.position==(int64_t)left[i]*140);
        CHECK(bench.input.right_speed.rpm*(float)right[i]>29&&bench.input.left_speed.rpm*(float)left[i]>29);
        CHECK(bench.status.record.wheel[0].electrical_duty==-bench.logical_duty[0]&&bench.status.record.wheel[1].electrical_duty==bench.logical_duty[1]);
        CHECK(bench.status.pi_enable_count_a==1&&bench.status.pi_enable_count_b==1&&releases==(M73_ALLOW_VM?1u:0u));
        g_m73_snapshot_request=7;tick(1,0,0);m73_status_t frozen=g_m73_snapshot;CHECK(frozen.snapshot_id==7&&!(frozen.publish_seq&1u));
        tick(10,right[i]*7,left[i]*7);CHECK(memcmp((const void *)&g_m73_snapshot,&frozen,sizeof(frozen))==0);
        stop();CHECK(bench.motion.output.state==MOTION_STOPPING);advance(1000,0,0);CHECK(g_m73_trace.complete==1&&g_m73_trace.dropped==0);
        unsigned char saved[208];memcpy(saved,(const void *)&g_m73_trace,sizeof(saved));
        arm();CHECK(bench.status.reject_reason==M73_R_TRACE_BUSY);off();CHECK(!memcmp(saved,(const void *)&g_m73_trace,sizeof(saved)));
        g_m73_input.trace_ack=g_m73_trace.generation;tick(1,0,0);CHECK(bench.status.trace_acknowledged==g_m73_trace.generation);
        CHECK(!memcmp(saved,(const void *)&g_m73_trace,sizeof(saved)));g_m73_input.stop=0;cmd(M73_ARM,3000);CHECK(bench.motion.output.state==MOTION_ARMED_IDLE);
    }
}
static void pivot(void)
{
    for(unsigned side=0;side<2;++side){
        init_at(0);int32_t q=side? -1:1;start(side?M73_RIGHT:M73_LEFT,3000);
        for(unsigned i=0;i<210&&bench.motion.output.drive_permit;++i)tick(10,q*7,-q*7);
        CHECK(bench.motion.output.state==MOTION_STOPPING&&bench.motion.output.turn_crossed);off();
        CHECK(bench.motion.output.pending_result==MOTION_REASON_COMPLETED);double crossing=bench.motion.output.crossing_relative_heading_rad;
        advance(30,q*7,-q*7);off();advance(1000,0,0);off();
        CHECK(bench.motion.output.state==MOTION_DISABLED&&bench.motion.output.reason==MOTION_REASON_COMPLETED&&bench.motion.output.final_heading_valid);
        CHECK(bench.motion.output.overshoot_rad>0&&bench.motion.output.crossing_relative_heading_rad==crossing);
        CHECK(g_m73_trace.complete==1&&g_m73_trace.dropped==0&&g_m73_trace.count<300);
        CHECK(bench.status.record.wheel[0].contribution_m>=bench.motion.pivot_minimum_m&&bench.status.record.wheel[1].contribution_m>=bench.motion.pivot_minimum_m);
        if(side==0){
            const char *tag=M73_ALLOW_VM?"powered":"logic";char path[80];
            g_m73_snapshot_request=99;tick(1,0,0);
            (void)snprintf(path,sizeof(path),"build/%s_status.bin",tag);FILE *f=fopen(path,"wb");CHECK(f!=NULL);CHECK(fwrite((const void *)&g_m73_snapshot,1,464,f)==464);CHECK(fclose(f)==0);
            (void)snprintf(path,sizeof(path),"build/%s_trace.bin",tag);f=fopen(path,"wb");CHECK(f!=NULL);
            size_t n=208u+(size_t)g_m73_trace.count*272u;CHECK(fwrite((const void *)&g_m73_trace,1,n,f)==n);CHECK(fclose(f)==0);
        }
    }
    init_at(0);start(M73_LEFT,3000);tick(10,2801,0);CHECK(bench.motion.output.pending_result==MOTION_REASON_PIVOT_INCOMPLETE);off();
    advance(1000,0,0);CHECK(bench.motion.output.state==MOTION_FAULT&&bench.motion.output.reason==MOTION_REASON_PIVOT_INCOMPLETE);off();
}
static void restrictions(void)
{
    init_at(0);start(M73_FORWARD,1000);tick(20,0,0);late_hook=1;tick(20,0,0);off();CHECK(bench.motion.output.reason==MOTION_REASON_STOPPED);
    init_at(0);start(M73_FORWARD,1000);late_hook=3;tick(20,0,0);off();CHECK(bench.faults&M73_F_TIMING);
    init_at(0);start(M73_FORWARD,1000);late_hook=2;tick(20,0,0);off();CHECK(bench.faults&M73_F_MAILBOX);
    init_at(0);start(M73_FORWARD,1000);g_m73_input.revoke=1;tick(1,0,0);off();CHECK(bench.motion.output.pending_result==MOTION_REASON_AUTH_LOST);
    init_at(0);start(M73_FORWARD,1000);tick(51,0,0);off();CHECK(bench.faults&M73_F_TIMING);
    init_at(0);start(M73_FORWARD,1000);bench.acquisition_epoch=2;tick(10,0,0);off();CHECK(bench.motion.output.state==MOTION_FAULT);
    init_at(0);start(M73_FORWARD,1000);bench.motion.config.odometry.geometry.track_m=.2;tick(1,0,0);g_m73_snapshot_request=1;tick(1,0,0);off();CHECK(bench.faults&M73_F_CONFIG);
    init_at(0);arm();cmd(M73_LEFT,1000);off();CHECK(bench.status.reject_reason==M73_R_FEASIBILITY&&bench.motion.output.state==MOTION_DISABLED);
    init_at(0);start(M73_FORWARD,1000);cmd(M73_BACKWARD,1000);off();CHECK(!bench.motion.output.drive_permit);
    init_at(UINT32_MAX-500u);start(M73_FORWARD,100);advance(100,7,7);off();CHECK(bench.motion.output.pending_result==MOTION_REASON_TIMEOUT);
    init_at(0);start(M73_FORWARD,1000);bench.counters[0].position=INT64_MIN;tick(10,0,0);off();CHECK(bench.faults&M73_F_NORMALIZE);
    init_at(0);start(M73_LEFT,3000);g_m73_input.stop=1;tick(10,2801,-2801);off();CHECK(bench.motion.output.pending_result==MOTION_REASON_STOPPED&&!bench.motion.output.turn_crossed);
}
static void recorder_and_failures(void)
{
    init_at(0);start(M73_FORWARD,4000-10);advance(4000,7,7);off();CHECK(bench.motion.output.state==MOTION_STOPPING);
    advance(1000,1,1);off();CHECK(bench.motion.output.state==MOTION_FAULT&&bench.motion.output.reason==MOTION_REASON_SETTLE_TIMEOUT);
    advance(500,0,0);CHECK(g_m73_trace.complete==1&&!g_m73_trace.dropped&&g_m73_trace.count<=300);
    init_at(0);start(M73_FORWARD,1000);g_m73_trace.count=M73_CAPACITY;tick(20,0,0);off();CHECK(g_m73_trace.dropped==1&&g_m73_trace.complete==1&&(bench.faults&M73_F_RECORDER));
    init_at(0);start(M73_FORWARD,1000);for(unsigned i=0;i<100;++i)tick(10,0,7);off();CHECK(bench.motion.output.pending_result==MOTION_REASON_TIMEOUT);
    CHECK(bench.counters[0].position==0&&bench.counters[1].position==700); /* SYNTHETIC gen9-like pattern,not early no-motion detection. */
    init_at(0);enc_calls=0;fail_enc=1;CHECK(!m73_bench_init(&bench,0));off();
    init_at(0);pwm_calls=0;fail_pwm=1;CHECK(!m73_bench_init(&bench,0));off();
}
int main(void)
{
    boot_geometry();if(allowed()){directions();pivot();restrictions();recorder_and_failures();}
    printf("PASS M73 integrated VM=%u geometry_kind=%u: %u checks (FAKE HAL ONLY)\n",M73_ALLOW_VM,(unsigned)M73_GEOMETRY_KIND,checks);return 0;
}

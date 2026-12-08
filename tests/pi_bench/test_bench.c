#include "pi_bench.h"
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
        CHECK(M72_ALLOW_VM==1);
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
static pi_bench_t bench;
static uint32_t now,raw_a,raw_b;
static void off(void)
{
    if(bench.motor.enabled||bench.stby||TIM4->CCR1||TIM4->CCR2)fprintf(stderr,"off check now=%u state=%u reason=%u faults=%u request=%u start=%u end=%u\n",now,bench.status.state,bench.status.reason,bench.status.faults,g_m72_input.request,bench.status.run_start_ms,bench.status.run_end_ms);
    CHECK((GPIOD->output&31u)==0&&TIM4->CCR1==0&&TIM4->CCR2==0);
    CHECK(!bench.motor.enabled&&!bench.stby);
    for(unsigned i=0;i<2;++i)CHECK(!bench.status.pi[i].enabled&&bench.status.pi[i].signed_duty_permille==0&&bench.status.pi[i].integral_permille==0);
}
static void tick(uint32_t ms,int32_t da,int32_t db)
{
    now+=ms;raw_a+=(uint32_t)da;raw_b=(raw_b+(uint32_t)db)&UINT16_MAX;
    TIM2->CNT=raw_a;TIM3->CNT=raw_b;pi_bench_step(&bench,now);
    CHECK((g_m72_status.publish_seq&1u)==0);
    CHECK(TIM4->CCR1<=160&&TIM4->CCR2<=160);
    if(!M72_ALLOW_VM)CHECK(!bench.stby&&TIM4->CCR1==0&&TIM4->CCR2==0&&(GPIOD->output&31u)==0);
}
static void advance(uint32_t ms,int32_t da,int32_t db)
{ for(uint32_t i=0;i<ms;i+=10)tick(10,da,db); }
static void init_at(uint32_t start)
{
    fake_tim4=fake_tim2=fake_tim3=(TIM_TypeDef){0};fake_gpiod.output=fake_gpioa.output=fake_rcc.CFGR=0;
    SystemCoreClock=pclk=16000000;pwm_calls=enc_calls=fail_pwm=fail_enc=sequence=releases=0;
    expect_clear=false;now=start;raw_a=raw_b=0;
    g_m72_input=(pi_bench_mailbox_t){0,0xffff010a,4000,30,0xffff010a}; /* Stale RAM is not a boot command. */
    CHECK(pi_bench_init(&bench,now));off();
    CHECK(g_m72_input.stop==1&&g_m72_input.request==0&&g_m72_input.duration_ms==100&&g_m72_input.target_rpm==30);
    CHECK(g_m72_status.version==M72_VERSION&&g_m72_status.profile_id==M72_PROFILE&&g_m72_status.allow_vm==M72_ALLOW_VM);
    CHECK(g_m72_status.init_state==1&&g_m72_status.state==MB_DISABLED&&!g_m72_status.faults);
}
static void command(uint32_t code,uint32_t duration,uint32_t rpm)
{
    uint32_t word=(++sequence<<8)|code;
    g_m72_input.duration_ms=duration;g_m72_input.target_rpm=rpm;g_m72_input.binding=word;g_m72_input.request=word;
    tick(1,0,0);
}
static void ready(void)
{advance(400,0,0);CHECK(bench.status.stationary==1);off();}
static void arm(void)
{g_m72_input.stop=0;command(MC_ENABLE,100,30);CHECK(bench.status.state==MB_ARMED);CHECK(!bench.motor.enabled);}
static void stop(void)
{old_a=TIM4->CCR1;old_b=TIM4->CCR2;expect_clear=true;g_m72_input.stop=1;tick(1,0,0);off();CHECK(!expect_clear);}
static void commands(void)
{
    const uint32_t codes[]={MC_RIGHT_FORWARD,MC_RIGHT_BACKWARD,MC_LEFT_FORWARD,MC_LEFT_BACKWARD,MC_BOTH_FORWARD,MC_BOTH_BACKWARD};
    const int32_t rdir[]={1,-1,0,0,1,-1},ldir[]={0,0,1,-1,1,-1};
    for(unsigned c=0;c<6;++c){
        init_at(0);ready();arm();command(codes[c],1000,30);
        CHECK(bench.status.state==MB_RUNNING&&bench.status.run_sequence==2&&g_m72_trace.count==1);
        CHECK(bench.status.pi[0].enabled==(rdir[c]!=0?1u:0u)&&bench.status.pi[1].enabled==(ldir[c]!=0?1u:0u));
        tick(20,0,0);CHECK(bench.status.control_dt_ms==20);
        CHECK(bench.status.logical_duty[0]==rdir[c]*126&&bench.status.logical_duty[1]==ldir[c]*126);
        CHECK(bench.status.electrical_duty[0]==-rdir[c]*126&&bench.status.electrical_duty[1]==ldir[c]*126);
        CHECK(TIM4->CCR1==(M72_ALLOW_VM&&rdir[c]?100u:0u)&&TIM4->CCR2==(M72_ALLOW_VM&&ldir[c]?100u:0u));
        advance(200,-rdir[c]*4,ldir[c]*8);
        CHECK(bench.status.state==MB_RUNNING&&!bench.status.faults);
        CHECK(bench.controllers[0].result.enabled==(rdir[c]!=0?1u:0u));
        if(rdir[c]&&ldir[c])CHECK(abs(bench.status.logical_duty[0])!=abs(bench.status.logical_duty[1]));
        if(rdir[c])CHECK(bench.status.logical_duty[0]*rdir[c]>=0);
        if(ldir[c])CHECK(bench.status.logical_duty[1]*ldir[c]>=0);
        CHECK(releases==(M72_ALLOW_VM?1u:0u)); /* No re-enable on every20ms update. */
        g_m72_snapshot_request=7;tick(1,0,0);pi_bench_status_t frozen=g_m72_snapshot;
        CHECK(frozen.snapshot_id==7&&frozen.publish_seq==2);
        int64_t before=bench.status.raw[0].position;stop();CHECK(bench.status.run_reason==MR_STOP);
        advance(40,-rdir[c]*2,ldir[c]*2);off();
        if(rdir[c])CHECK(bench.status.raw[0].position!=before&&bench.status.speed[0].rpm!=0);
        advance(100,0,0);off();CHECK(bench.status.speed[0].valid&&bench.status.speed[0].rpm==0&&bench.status.speed[1].valid&&bench.status.speed[1].rpm==0);
        CHECK(memcmp(&frozen,(const void *)&g_m72_snapshot,sizeof frozen)==0);
        advance(400,0,0);CHECK(g_m72_trace.complete&&g_m72_trace.dropped==0);
        uint32_t count=g_m72_trace.count,seq=g_m72_trace.publish_seq;advance(200,0,0);
        CHECK(g_m72_trace.count==count&&g_m72_trace.publish_seq==seq);off();
    }
}
static void rejection(void)
{
    const uint32_t durations[]={0,4001,100,100,100},rpms[]={30,30,19,31,UINT32_MAX};
    for(unsigned i=0;i<5;++i){init_at(0);ready();arm();command(MC_BOTH_FORWARD,durations[i],rpms[i]);off();CHECK(bench.status.reason==MR_REJECTED);}
    init_at(0);ready();arm();command(16,100,30);off();
    init_at(0);ready();arm();advance(1020,0,0);command(MC_RIGHT_FORWARD,4000,30);off();CHECK(bench.status.reason==MR_REJECTED);
    init_at(0);ready();arm();advance(5000,0,0);off();CHECK(bench.status.reason==MR_LEASE);
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);tick(20,0,0);
    uint32_t request=g_m72_input.request;g_m72_input.request=(1u<<8)|MC_RIGHT_BACKWARD;tick(1,0,0);off();CHECK(bench.status.reason==MR_REJECTED);
    g_m72_input.request=request;tick(1,0,0);off(); /* Old sequence does not restart. */
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);command(MC_RIGHT_BACKWARD,1000,30);off();
    init_at(0);ready();arm();stop();CHECK(bench.status.state==MB_DISABLED);stop();off();
}
static void timing(void)
{
    init_at(0);ready();arm();command(MC_BOTH_FORWARD,4000,30);
    advance(3990,0,0);CHECK(bench.status.state==MB_RUNNING);tick(10,0,0);off();
    CHECK(bench.status.run_reason==MR_DEADLINE&&bench.status.run_end_ms-bench.status.run_start_ms==4000);
    advance(500,0,0);CHECK(g_m72_trace.complete&&g_m72_trace.count<=232&&g_m72_trace.dropped==0);
    bool start=false,end=false;
    for(uint32_t i=0;i<g_m72_trace.count;++i){pi_bench_record_t r=g_m72_trace.records[i];if(r.tick_ms==bench.status.run_start_ms&&r.state==MB_RUNNING)start=true;if(r.tick_ms==bench.status.run_end_ms&&r.state==MB_DISABLED)end=true;}
    CHECK(start&&end);
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,21,30);tick(20,0,0);tick(1,0,0);off();CHECK(bench.status.run_reason==MR_DEADLINE); /* Not PI due. */
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);tick(25,0,0);CHECK(bench.status.control_dt_ms==25);CHECK(bench.status.logical_duty[0]==127);
    tick(50,0,0);CHECK(bench.status.control_dt_ms==50&&bench.status.state==MB_RUNNING);
    tick(51,0,0);off();CHECK(bench.status.faults&MF_TIMING);tick(20,0,0);off();CHECK(bench.status.state==MB_FAULT);
    init_at(UINT32_MAX-450u);ready();arm();command(MC_BOTH_BACKWARD,100,30);advance(100,0,0);off();CHECK(bench.status.run_reason==MR_DEADLINE);
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);tick(20,0,0);stop();off(); /* STOP at21ms, not due. */
}
static void reversal(void)
{
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);
    advance(60,-4,0);stop();uint32_t generation=g_m72_trace.generation;
    g_m72_input.stop=0;command(MC_ENABLE,100,30);off(); /* Tail is still active. */
    advance(600,-2,0);CHECK(g_m72_trace.complete&&!bench.status.stationary);
    command(MC_ENABLE,100,30);off(); /* Still moving in software observations. */
    advance(400,0,0);CHECK(bench.status.stationary);off();
    arm();command(MC_RIGHT_BACKWARD,100,30);tick(20,0,0);
    CHECK(bench.status.state==MB_RUNNING&&bench.status.logical_duty[0]<0);
    CHECK(g_m72_trace.generation==generation+1&&bench.status.pi[1].enabled==0);
    stop();off();
}
static void faults(void)
{
    init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);tick(20,0,0);
    bench.controllers[1].result.integral_permille=NAN;uint32_t releases_before=releases;
    old_a=TIM4->CCR1;old_b=TIM4->CCR2;expect_clear=true;
    tick(20,0,0);off();
    CHECK(!expect_clear);CHECK(bench.status.faults&MF_PI_B);CHECK(releases==releases_before);CHECK(bench.status.pi_failure[1]==PI_BAD_STATE);
    advance(600,0,0);g_m72_input.stop=0;command(MC_ENABLE,100,30);off();CHECK(bench.status.state==MB_FAULT);
    for(unsigned i=0;i<2;++i){
        init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);tick(20,0,0);bench.adapters[i].ready=false;tick(10,0,0);off();CHECK(bench.status.faults&(i==0?MF_RAW_A:MF_RAW_B));
        init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);tick(20,0,0);bench.status.control_samples[i]=bench.status.speed[i].sample_count+1;tick(20,0,0);off();CHECK(bench.status.faults&MF_TIMING);
        init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);tick(20,0,0);
        encoder_speed_t *e=i==0?&bench.speeds.right_a:&bench.speeds.left_b;e->result.valid=0;e->result.status=ES_ARITHMETIC;
        tick(1,0,0);off();CHECK(bench.status.faults&(i==0?MF_SPEED_A:MF_SPEED_B));
    }
    init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);g_m72_input.target_rpm=21;tick(1,0,0);off();CHECK(bench.status.faults&MF_STATE);
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);bench.controllers[0].config.kp=5;tick(1,0,0);off();CHECK(bench.status.faults&MF_STATE);
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);tick(20,0,0);bench.motor.ready=false;tick(1,0,0);off();CHECK(bench.status.faults&MF_STATE);
    init_at(0);ready();arm();command(MC_RIGHT_FORWARD,1000,30);tick(20,0,0);pi_bench_fatal(&bench,++now);off();CHECK(bench.status.faults&MF_PLATFORM);
    for(unsigned i=0;i<2;++i) {
        init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);tick(20,0,0);
        encoder_speed_t *e=i==0?&bench.speeds.right_a:&bench.speeds.left_b;
        e->result.timestamp_ms=now-21u;tick(1,0,0);off();CHECK(bench.status.faults&(i==0?MF_SPEED_A:MF_SPEED_B));
    }
    init_at(0);g_m72_input.stop=0;command(MC_ENABLE,100,30);off();CHECK(bench.status.reason==MR_REJECTED);
    init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);tick(20,0,0);TIM4->CCR1=161;tick(1,0,0);off();CHECK(bench.status.faults&MF_STATE);
    init_at(0);ready();arm();command(MC_BOTH_FORWARD,1000,30);g_m72_trace.count=M72_TRACE_CAPACITY;
    pi_bench_record_t retained=g_m72_trace.records[M72_TRACE_CAPACITY-1u];tick(20,0,0);
    CHECK(g_m72_trace.count==M72_TRACE_CAPACITY&&g_m72_trace.dropped==1);
    CHECK(memcmp(&retained,(const void *)&g_m72_trace.records[M72_TRACE_CAPACITY-1u],sizeof retained)==0);stop();
    init_at(0);enc_calls=0;fail_enc=3;CHECK(!pi_bench_init(&bench,now));off();CHECK(bench.status.faults&MF_RAW_B);
    init_at(0);pwm_calls=0;fail_pwm=1;CHECK(!pi_bench_init(&bench,now));off();CHECK(bench.status.faults&MF_DRIVER);
    pi_bench_step(NULL,0);pi_bench_fatal(NULL,0);CHECK(!pi_bench_init(NULL,0));
}
static void export_fixtures(void)
{
    init_at(0);ready();arm();command(MC_BOTH_FORWARD,100,30);advance(100,-2,3);advance(500,0,0);
    g_m72_snapshot_request=99;tick(1,0,0);
    pi_bench_status_t snapshot=g_m72_snapshot;
    FILE *f=fopen(M72_ALLOW_VM?"build/powered_status.bin":"build/logic_status.bin","wb");CHECK(f!=NULL);
    CHECK(fwrite(&snapshot,1,sizeof snapshot,f)==sizeof snapshot);CHECK(fclose(f)==0);
    f=fopen(M72_ALLOW_VM?"build/powered_trace.bin":"build/logic_trace.bin","wb");CHECK(f!=NULL);
    size_t bytes=96u+(size_t)g_m72_trace.count*sizeof(pi_bench_record_t);
    CHECK(fwrite((const void *)&g_m72_trace,1,bytes,f)==bytes);CHECK(fclose(f)==0);
}
int main(void)
{
    commands();rejection();timing();reversal();faults();export_fixtures();
    init_at(0);advance(1000,0,0);off();CHECK(!g_m72_trace.count);
    printf("RESULT: M72 PI bench VM=%d FAKE HAL ONLY %u checks PASS; status=%zu record=%zu trace=%zu context=%zu\n",M72_ALLOW_VM,checks,sizeof(pi_bench_status_t),sizeof(pi_bench_record_t),sizeof(pi_bench_trace_t),sizeof(pi_bench_t));return 0;
}

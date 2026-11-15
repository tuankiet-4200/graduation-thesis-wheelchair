#include "stm32_runtime.h"
#include "uart_profile.h"
#include "stm32f4xx_hal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
USART_TypeDef test_usart2;
RNG_TypeDef test_rng;
RCC_TypeDef test_rcc;
DWT_Type test_dwt;
CoreDebug_Type test_debug;
SysTick_Type test_systick;
SCB_Type test_scb;
RNG_HandleTypeDef hrng;
uint32_t SystemCoreClock=16000000;
static uint32_t tick, init_calls, tick_freq=1;
static bool init_error;
static uint32_t sample_cycles, barriers;
static uint32_t ipsr, primask;
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
uint32_t HAL_GetTick(void) { test_dwt.CYCCNT+=sample_cycles; return tick; }
uint32_t HAL_GetTickFreq(void) { return tick_freq; }
void __DSB(void) { }
void __ISB(void) { }
void __DMB(void) { ++barriers; }
uint32_t __get_IPSR(void) { return ipsr; }
uint32_t __get_PRIMASK(void) { return primask; }
HAL_StatusTypeDef HAL_RNG_Init(RNG_HandleTypeDef *h)
{
    CHECK(h==&hrng && h->Instance==RNG); ++init_calls;
    if(init_error) return HAL_ERROR;
    h->State=HAL_RNG_STATE_READY; h->Instance->CR=1; return HAL_OK;
}
static void step(void)
{
    ++tick; test_dwt.CYCCNT+=16000; stm32_runtime_step();
    CHECK((g_stm32_runtime_status.publish_seq&1u)==0);
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.armed==0);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
    CHECK((g_stm32_app_status.active_faults&SF_FAULT_TRANSPORT)!=0);
}

static rt_work_bound_t test_bound(void)
{
    /* Synthetic, not a production table or hardware WCET assertion. */
    return (rt_work_bound_t){.unit_cycles=2000,.exit_cycles=1000,.dispatch_cycles=100,
        .irq_margin_cycles=500,.control_cycles=4000,.verified=true};
}
static void seed_for_scheduler(void)
{
    const uint32_t words[]={0xaabbccddu,0x11223344u,0x88776655u};
    for (unsigned i=0;i<3;++i) { test_rng.SR=RNG_SR_DRDY; test_rng.DR=words[i]; step(); }
    CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_OK && g_stm32_runtime_status.runtime.active_epoch!=0);
}
static int scheduler_test(bool jitter)
{
    seed_for_scheduler();
    CHECK(g_stm32_runtime_status.scheduler.version==2 && g_stm32_runtime_status.scheduler.enabled==1);
    CHECK(g_stm32_runtime_status.scheduler.period_ms==4 && g_stm32_runtime_status.scheduler.deadline_ms==5);
    uint32_t steps=g_stm32_app_status.steps;
    if (jitter) {
        tick=4; test_dwt.CYCCNT=64000; sample_cycles=1;
        rt_time_check_t c=stm32_runtime_checkpoint();
        CHECK(c.control_due && c.safety_age_cycles==64001 && c.fault_bits==0);
        CHECK(g_stm32_runtime_status.runtime.safety_runs==0 && g_stm32_app_status.steps==steps);
        stm32_runtime_step(); sample_cycles=0;
        CHECK(g_stm32_runtime_status.scheduler.control_stamp_cycles==64003);
        CHECK(g_stm32_runtime_status.scheduler.service.starts==1 &&
              g_stm32_runtime_status.scheduler.service.entry_cycles==64003 &&
              g_stm32_runtime_status.scheduler.service.last_duration_cycles==1);
        CHECK(g_stm32_runtime_status.runtime.safety_runs==1 && g_stm32_runtime_status.runtime.time_faults==0);
        CHECK(g_stm32_runtime_status.runtime.max_safety_ms==4 && !g_stm32_runtime_status.runtime.first_deadline.valid);
        puts("MODEL: HAL4ms service dispatch sample64003 cycles; headroom is not an ARM timing guarantee");
    } else {
        CHECK(stm32_runtime_admit((rt_work_bound_t){0}).result==RT_ADMIT_UNSCHEDULABLE);
        CHECK(g_stm32_runtime_status.scheduler.unschedulable==1);
        CHECK(stm32_runtime_admit(test_bound()).result==RT_ADMIT_ALLOW);
        test_scb.ICSR=SCB_ICSR_PENDSTSET_Msk;
        CHECK(stm32_runtime_admit(test_bound()).result==RT_ADMIT_DEFER);
        CHECK(g_stm32_runtime_status.scheduler.pending_systick_defers==1);
        test_scb.ICSR=0;
        tick=3; test_dwt.CYCCNT=62400;
        CHECK(!stm32_runtime_checkpoint().control_due);
        CHECK(stm32_runtime_admit(test_bound()).result==RT_ADMIT_DEFER);
        CHECK(g_stm32_runtime_status.runtime.safety_runs==0 && g_stm32_app_status.steps==steps);
        uint32_t seq=g_stm32_runtime_status.publish_seq;
        ipsr=16;
        CHECK(!stm32_runtime_checkpoint().available && stm32_runtime_admit(test_bound()).result==RT_ADMIT_FAULT);
        ipsr=0; primask=1;
        CHECK(!stm32_runtime_checkpoint().available && stm32_runtime_admit(test_bound()).result==RT_ADMIT_FAULT);
        primask=0;
        CHECK(g_stm32_runtime_status.publish_seq==seq);
        tick=4; test_dwt.CYCCNT=64000;
        CHECK(stm32_runtime_checkpoint().control_due);
        CHECK(stm32_runtime_admit(test_bound()).result==RT_ADMIT_CONTROL_DUE);
        CHECK(g_stm32_app_status.steps==steps && g_stm32_runtime_status.runtime.safety_runs==0);
        stm32_runtime_step();
        CHECK(g_stm32_runtime_status.runtime.safety_runs==1 && g_stm32_runtime_status.scheduler.control_stamp_ms==4);
        for (unsigned i=0;i<10;++i) CHECK(!stm32_runtime_checkpoint().control_due);
        CHECK(g_stm32_app_status.steps==steps+1u);
        tick=6; test_dwt.CYCCNT=96000;
#if STM32_UART_PROFILE
        up_uart_begin(); up_uart_end();
#endif
        stm32_runtime_note_uart(6,95989); /* Literal11 cycles of modeled previous work. */
        tick=11; test_dwt.CYCCNT=176000;
        CHECK((stm32_runtime_checkpoint().fault_bits&RT_TIME_DEADLINE)!=0);
        CHECK(g_stm32_runtime_status.runtime.time_faults==RT_TIME_DEADLINE && g_stm32_runtime_status.runtime.active_epoch==0);
        CHECK(g_stm32_runtime_status.runtime.missed_deadlines==1 && g_stm32_runtime_status.first_deadline_work.last_uart_cycles==11);
        CHECK(g_stm32_runtime_status.scheduler.checkpoints.first_deadline_from_checkpoint==1);
#if STM32_UART_PROFILE
        CHECK(g_uart_profile.first_deadline.valid && g_uart_profile.first_deadline.previous_uart_valid);
        CHECK(g_uart_profile.first_deadline.uart.sequence==1 && g_uart_profile.first_deadline.deadline_entry.ms==11);
#endif
        rt_deadline_snapshot_t first=g_stm32_runtime_status.runtime.first_deadline;
        steps=g_stm32_app_status.steps;
        for (unsigned i=0;i<10;++i) (void)stm32_runtime_checkpoint();
        CHECK(g_stm32_app_status.steps==steps && g_stm32_runtime_status.runtime.missed_deadlines==1);
        CHECK(g_stm32_runtime_status.scheduler.checkpoints.fault_notifications==1);
        stm32_runtime_step();
        CHECK(g_stm32_runtime_status.runtime.missed_deadlines==1 && g_stm32_runtime_status.runtime.safety_runs==2);
        tick=12; test_dwt.CYCCNT=192000;
        CHECK(stm32_runtime_admit(test_bound()).result==RT_ADMIT_ALLOW);
        CHECK(stm32_runtime_commit_clock(NULL,12)==UT_CLOCK_FAULT); /* Admission is NOT authority. */
        CHECK(g_stm32_runtime_status.runtime.time_faults==RT_TIME_DEADLINE && g_stm32_runtime_status.runtime.active_epoch==0);
        rt_deadline_snapshot_t after=g_stm32_runtime_status.runtime.first_deadline;
        CHECK(memcmp(&first,&after,sizeof first)==0);
    }
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
    CHECK((g_stm32_runtime_status.publish_seq&1u)==0);
    printf("RESULT: 1 platform %s profile=%d passed, 0 failed, %u checks (synthetic timing)\n",
           jitter?"scheduler-jitter":"scheduler",STM32_UART_PROFILE,checks);
    return 0;
}
static uint32_t work_lock(void *p) { (void)p; uint32_t key=primask; primask=1; return key; }
static void work_unlock(void *p,uint32_t key) { (void)p; primask=key; }
static uint32_t work_now(void *p) { (void)p; return tick; }
static ut_port_result_t work_tx(void *p,const uint8_t *b,size_t n,uint64_t id)
{ (void)p; (void)b; (void)n; (void)id; return UT_PORT_OK; }
static ut_port_result_t work_ok(void *p) { (void)p; return UT_PORT_OK; }
static bool work_pending(void *p) { (void)p; return false; }
static int experimental_work_test(bool mandatory)
{
    seed_for_scheduler();
    uart_transport_t u;
    ut_port_t port={NULL,work_lock,work_unlock,work_now,work_tx,work_ok,work_ok,work_pending};
    CHECK(ut_init(&u,&port,NULL,NULL)==UT_OK && stm32_app_attach_uart(&u));
    work_hooks_t h=stm32_runtime_work_hooks();
    CHECK(h.begin!=NULL && g_stm32_work_status.experimental==1 && !g_stm32_work_status.disabled);
    CHECK(g_stm32_work_status.version==2 && WB_GL_POST==13 && WB_GL_POST_MAINTENANCE==14);
    CHECK(g_stm32_work_status.phase[WB_GL_POST].budget_cycles==12000 &&
        g_stm32_work_status.phase[WB_GL_POST_MAINTENANCE].budget_cycles==12000);
    CHECK(g_stm32_work_status.phase[WB_RX_FRAME].kind==WB_ENGINEERING);
    CHECK(h.begin(h.context,WB_RX_FRAME)==WB_DEFER); /* age3, only1ms left */
    uint32_t seq=g_stm32_work_status.publish_seq;
    ipsr=16; CHECK(h.begin(h.context,WB_RX_BYTE)==WB_FAULT && g_stm32_work_status.publish_seq==seq);
    ipsr=0; primask=1; CHECK(h.begin(h.context,WB_RX_BYTE)==WB_FAULT && g_stm32_work_status.publish_seq==seq);
    primask=0; test_scb.ICSR=SCB_ICSR_PENDSTSET_Msk;
    CHECK(h.begin(h.context,WB_RX_BYTE)==WB_DEFER);
    test_scb.ICSR=0;
    tick=4; test_dwt.CYCCNT=64000; stm32_runtime_step();
    CHECK(g_stm32_work_status.phase[WB_UART_PUBLISH].budget_cycles==6000 &&
          g_stm32_work_status.irq_cycles==2000);
    CHECK(h.begin(h.context,WB_GL_POST_MAINTENANCE)==WB_ALLOW);
    CHECK(g_stm32_work_status.required_cycles==17000 && h.end(h.context,WB_GL_POST_MAINTENANCE));
    wb_phase_t phase=mandatory?WB_RX_BYTE:WB_UART_PUBLISH;
    uint32_t limit=mandatory?3600u:8000u; /* unit1600/6000 + IRQ2000 */
    CHECK(h.begin(h.context,phase)==WB_ALLOW);
    test_dwt.CYCCNT+=limit;
    CHECK(h.end(h.context,phase));
    CHECK(g_stm32_runtime_status.runtime.time_faults==0);
    CHECK(h.begin(h.context,phase)==WB_ALLOW);
    tick=5; test_dwt.CYCCNT+=limit+1u;
    CHECK(!h.end(h.context,phase));
    CHECK(g_stm32_work_status.first_fault.valid && g_stm32_work_status.first_fault.phase==(uint32_t)phase);
    CHECK(g_stm32_work_status.first_fault.elapsed_cycles==limit+1u &&
          g_stm32_work_status.phase[phase].overruns==1);
    CHECK(g_stm32_work_status.first_fault.reason==WB_UNIT_OVERRUN &&
        g_stm32_work_status.first_fault.kind==WB_ENGINEERING);
    CHECK(g_stm32_runtime_status.runtime.time_faults==RT_TIME_WORK_BUDGET);
    CHECK(g_stm32_runtime_status.runtime.missed_deadlines==0 && g_stm32_runtime_status.runtime.active_epoch==0);
    CHECK(g_stm32_app_status.motor_output_inhibited && !g_stm32_app_status.motor_enabled &&
        !g_stm32_app_status.left_setpoint && !g_stm32_app_status.right_setpoint);
    rt_admission_t a=stm32_runtime_admit((rt_work_bound_t){.unit_cycles=100,.control_cycles=100});
    CHECK(a.result==RT_ADMIT_UNSCHEDULABLE); /* P1 unverified API was NOT weakened. */
    printf("RESULT: 1 experimental work binding phase=%u profile=%d passed, 0 failed, %u checks (synthetic cycles)\n",
        (unsigned)phase,STM32_UART_PROFILE,checks);
    return 0;
}

int main(int argc,char **argv)
{
    const char *mode=argc==2?argv[1]:"ok";
    test_rcc=(RCC_TypeDef){RCC_CR_HSIRDY|RCC_CR_PLLON|RCC_CR_PLLRDY,16u|(192u<<6)|(4u<<24),0};
    test_systick=(SysTick_Type){7,15999};
    CHECK(stm32_runtime_commit_clock(NULL,0)==UT_CLOCK_FAULT);
    if (strcmp(mode,"scheduler")==0) {
        CHECK(!stm32_runtime_checkpoint().available);
        CHECK(stm32_runtime_admit(test_bound()).result==RT_ADMIT_FAULT && barriers==0);
    }
    stm32_app_init(0);
    if(strcmp(mode,"init-error")==0) init_error=true;
    if(strcmp(mode,"pll-error")==0) test_rcc.PLLCFGR^=RCC_PLLCFGR_PLLSRC;
    if(strcmp(mode,"tick-error")==0) tick_freq=10;
    stm32_runtime_init();
    CHECK(g_stm32_runtime_status.initialized==1 && g_stm32_runtime_status.platform_fatal==0);
    CHECK(g_stm32_runtime_status.version==2 && (g_stm32_runtime_status.publish_seq&1u)==0);
    CHECK(strcmp(g_stm32_runtime_status.build_tag,"M4.1_UART_SLICING_EXPERIMENT_V1")==0);
    if (!STM32_UART_DIAGNOSTIC_MODE && strcmp(mode,"work")==0) return experimental_work_test(false);
    if (!STM32_UART_DIAGNOSTIC_MODE && strcmp(mode,"work-mandatory")==0) return experimental_work_test(true);
#if STM32_UART_PROFILE
    CHECK(barriers>=2);
    if (strcmp(mode,"profile-deadline")==0) {
        const uint32_t words[]={0xaabbccddu,0x11223344u,0x88776655u};
        for (unsigned i=0;i<3;++i) { test_rng.SR=RNG_SR_DRDY; test_rng.DR=words[i]; step(); }
        /* UART starts at poll tick3, before first Safety release. */
        uint32_t start=test_dwt.CYCCNT;
        CHECK(tick==3 && start==48000);
        up_uart_begin(); up_span_begin(UP_GL); up_span_begin(UP_UT);
        tick=4; test_dwt.CYCCNT=64000; up_irq_begin(0);
        test_dwt.CYCCNT+=200; up_irq_end();
        tick=5; test_dwt.CYCCNT=80000; (void)up_span_end(UP_UT);
        (void)up_span_end(UP_GL); up_span_begin(UP_PUBLISH);
        tick=7; test_dwt.CYCCNT=112000; (void)up_span_end(UP_PUBLISH); up_uart_end();
        stm32_runtime_note_uart(3,start);
        CHECK(!g_uart_profile.first_deadline.valid);
        stm32_runtime_step(); /* Real production freeze path, not a direct up_freeze call. */
        up_deadline_t first=g_uart_profile.first_deadline;
        CHECK(first.valid && first.previous_uart_valid && first.uart.sequence==1);
        CHECK(first.deadline_entry.ms==7 && first.deadline_entry.cycles==112000);
        CHECK(first.uart.step_cycles==64000 && first.uart.usart_irq_count==1);
        CHECK(first.uart.usart_irq_cycles==200 && first.uart.gl_outside_ut_cycles==0);
        CHECK(first.uart.outer_ms==4 && first.uart.outer_cycles==64000);
        CHECK(g_stm32_runtime_status.runtime.first_deadline.now_ms==first.deadline_entry.ms);
        CHECK(g_stm32_runtime_status.first_deadline_work.last_uart_cycles==64000);
        CHECK(g_stm32_runtime_status.runtime.time_faults==RT_TIME_DEADLINE);
        CHECK(g_stm32_runtime_status.runtime.active_epoch==0 && g_stm32_app_status.motor_output_inhibited==1);
        for (unsigned i=0;i<3;++i) { up_uart_begin(); up_uart_end(); }
        tick=9; test_dwt.CYCCNT=144000; test_usart2.SR=USART_SR_FE;
        up_irq_begin(0); up_irq_end();
        stm32_runtime_step();
        up_deadline_t after=g_uart_profile.first_deadline;
        CHECK(memcmp(&first,&after,sizeof first)==0);
        CHECK(g_uart_profile.first_fe.at.ms>first.deadline_entry.ms);
        printf("RESULT: 1 platform profile-deadline passed, 0 failed, %u checks (fake cycles)\n",checks);
        return 0;
    }
#else
    CHECK(barriers==2);
#endif
    if (!STM32_UART_DIAGNOSTIC_MODE && strcmp(mode,"scheduler")==0) return scheduler_test(false);
    if (!STM32_UART_DIAGNOSTIC_MODE && strcmp(mode,"scheduler-jitter")==0) return scheduler_test(true);
    if (!STM32_UART_DIAGNOSTIC_MODE && strcmp(mode,"ok")==0) {
        CHECK(stm32_runtime_commit_clock(NULL,0)==UT_CLOCK_VALID);
        test_scb.ICSR=SCB_ICSR_PENDSTSET_Msk;
        CHECK(stm32_runtime_commit_clock(NULL,0)==UT_CLOCK_RETRY);
        test_scb.ICSR=0;
        CHECK(stm32_runtime_commit_clock(NULL,6)==UT_CLOCK_FAULT);
        test_dwt.CTRL|=DWT_CTRL_NOCYCCNT_Msk;
        CHECK(stm32_runtime_commit_clock(NULL,0)==UT_CLOCK_FAULT);
        test_dwt.CTRL&=~DWT_CTRL_NOCYCCNT_Msk;
        CHECK(g_stm32_runtime_status.runtime.first_deadline.valid==0 &&
              g_stm32_runtime_status.runtime.time_faults==0); /* read-only gate probe */
    }
    if(STM32_UART_DIAGNOSTIC_MODE) {
        CHECK(init_calls==0 && stm32_app_uart_tests_allowed());
        uint32_t prior=g_stm32_app_status.steps;
        CHECK(g_stm32_runtime_status.scheduler.version==2 && g_stm32_runtime_status.scheduler.enabled==0);
        CHECK(!stm32_runtime_checkpoint().available && stm32_runtime_admit(test_bound()).result==RT_ADMIT_FAULT);
        CHECK(g_stm32_app_status.steps==prior && init_calls==0);
        stm32_runtime_init(); step();
        CHECK(init_calls==0 && g_stm32_app_status.epoch==0 && g_stm32_app_status.reason==SAFE_RNG);
        CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_DISABLED &&
            g_stm32_runtime_status.runtime.motor_disabled==1 && g_stm32_runtime_status.runtime.fault_mask==12);
    } else {
        CHECK(!stm32_app_uart_tests_allowed());
        if(strcmp(mode,"ok")==0 || strcmp(mode,"fatal")==0 || strcmp(mode,"seed-error")==0 || strcmp(mode,"timeout")==0 || strcmp(mode,"deadline")==0) {
            CHECK(init_calls==1 && g_stm32_runtime_status.rng_hal_init_result==HAL_OK);
            if(strcmp(mode,"seed-error")==0) { test_rng.SR=RNG_SR_SEIS|RNG_SR_DRDY; test_rng.DR=0x55; step(); }
            else if(strcmp(mode,"timeout")==0) { for(unsigned i=0;i<10;++i) step(); }
            else {
                const uint32_t words[]={0xaabbccddu,0x11223344u,0x88776655u};
                for(unsigned i=0;i<3;++i) { test_rng.SR=RNG_SR_DRDY; test_rng.DR=words[i]; step(); }
                CHECK(g_stm32_runtime_status.runtime.seed_material==UINT64_C(0x8877665511223344));
                CHECK(g_stm32_runtime_status.runtime.active_epoch==UINT64_C(0x8877665511223345));
                CHECK(test_rng.CR==0 && g_stm32_runtime_status.runtime.epoch_result==RT_OK);
                if(strcmp(mode,"deadline")==0) {
                    sample_cycles=37; stm32_runtime_step(); /* tick3, non-due */
                    CHECK(g_stm32_runtime_status.work.last_poll_cycles==37);
                    /* Model one UART service (including preemptions), not a
                     * measurement: 3->9 ms, exactly 96000 CPU cycles. */
                    uint32_t uart_start=test_dwt.CYCCNT;
                    tick=9; test_dwt.CYCCNT+=96000;
                    sample_cycles=0;
                    stm32_runtime_note_uart(3,uart_start);
                    CHECK(g_stm32_runtime_status.work.last_uart_ms==6);
                    CHECK(g_stm32_runtime_status.work.last_uart_cycles==96000);
                    CHECK((g_stm32_runtime_status.publish_seq&1u)==0);
                    stm32_runtime_step();
                    rt_deadline_snapshot_t first=g_stm32_runtime_status.runtime.first_deadline;
                    CHECK(first.valid==1 && first.now_ms==9 && first.last_safety_tick_ms==0);
                    CHECK(first.safety_interval_ms==9 && first.poll_delta_ms==6);
                    CHECK(first.poll_delta_cycles==96000 && first.safety_delta_cycles==144037);
                    CHECK(first.fault_bits==RT_TIME_DEADLINE && first.words_read==3);
                    CHECK(g_stm32_runtime_status.first_deadline_work.last_poll_cycles==37);
                    CHECK(g_stm32_runtime_status.first_deadline_work.last_uart_ms==6 &&
                          g_stm32_runtime_status.first_deadline_work.last_uart_cycles==96000);
                    CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_OK &&
                          g_stm32_runtime_status.runtime.active_epoch==0 &&
                          g_stm32_runtime_status.runtime.fault_mask==20);
                    tick=16; test_dwt.CYCCNT+=112000; stm32_runtime_step();
                    rt_deadline_snapshot_t after=g_stm32_runtime_status.runtime.first_deadline;
                    CHECK(memcmp(&first,&after,sizeof first)==0);
                    CHECK(g_stm32_runtime_status.first_deadline_work.last_uart_ms==6 &&
                          g_stm32_runtime_status.runtime.missed_deadlines==2);
                } else if(strcmp(mode,"fatal")==0) {
                    stm32_runtime_fatal();
                    CHECK(g_stm32_runtime_status.platform_fatal==1 && g_stm32_runtime_status.runtime.active_epoch==0);
                    CHECK(g_stm32_runtime_status.runtime.seed_material==0 && test_rng.CR==0);
                } else {
                    stm32_runtime_init();
                    CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_REINIT_ERROR && init_calls==1);
                }
            }
        } else if(strcmp(mode,"init-error")==0) {
            CHECK(g_stm32_runtime_status.rng_hal_init_result==HAL_ERROR && init_calls==1);
            CHECK(g_stm32_runtime_status.runtime.rng_init==RT_INIT_ERROR);
        } else if(strcmp(mode,"pll-error")==0) CHECK(init_calls==0 && g_stm32_runtime_status.clock_config_valid==0);
        else if(strcmp(mode,"tick-error")==0) CHECK(init_calls==0 && (g_stm32_runtime_status.runtime.time_faults&RT_TIME_INVALID)!=0);
        else CHECK(false);
        if(strcmp(mode,"seed-error")==0) CHECK(g_stm32_runtime_status.rng_error_flags==RNG_SR_SEIS);
        if(strcmp(mode,"timeout")==0) CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_RNG_TIMEOUT);
        CHECK(g_stm32_app_status.epoch==0 && g_stm32_runtime_status.runtime.motor_disabled==1);
    }
    CHECK((g_stm32_runtime_status.publish_seq&1u)==0 && barriers>=2);
    printf("RESULT: 1 platform scenario %s mode=%d passed, 0 failed, %u checks\n",mode,STM32_UART_DIAGNOSTIC_MODE,checks);
    return 0;
}

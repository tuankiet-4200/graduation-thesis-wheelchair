#include "stm32_runtime.h"
#include "stm32f4xx_hal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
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
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
uint32_t HAL_GetTick(void) { test_dwt.CYCCNT+=sample_cycles; return tick; }
uint32_t HAL_GetTickFreq(void) { return tick_freq; }
void __DSB(void) { }
void __ISB(void) { }
void __DMB(void) { ++barriers; }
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
int main(int argc,char **argv)
{
    const char *mode=argc==2?argv[1]:"ok";
    test_rcc=(RCC_TypeDef){RCC_CR_HSIRDY|RCC_CR_PLLON|RCC_CR_PLLRDY,16u|(192u<<6)|(4u<<24),0};
    test_systick=(SysTick_Type){7,15999};
    CHECK(stm32_runtime_commit_clock(NULL,0)==UT_CLOCK_FAULT);
    stm32_app_init(0);
    if(strcmp(mode,"init-error")==0) init_error=true;
    if(strcmp(mode,"pll-error")==0) test_rcc.PLLCFGR^=RCC_PLLCFGR_PLLSRC;
    if(strcmp(mode,"tick-error")==0) tick_freq=10;
    stm32_runtime_init();
    CHECK(g_stm32_runtime_status.initialized==1 && g_stm32_runtime_status.platform_fatal==0);
    CHECK(g_stm32_runtime_status.version==2 && (g_stm32_runtime_status.publish_seq&1u)==0);
    CHECK(strcmp(g_stm32_runtime_status.build_tag,"M3.3C_ATOMIC_INHIBIT_V1")==0 && barriers==2);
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
                    sample_cycles=37; step(); /* tick4, no scheduled tick yet */
                    CHECK(g_stm32_runtime_status.work.last_poll_cycles==37);
                    /* Model one UART service (including preemptions), not a
                     * measurement: 4->7 ms, exactly 48000 CPU cycles. */
                    uint32_t uart_start=test_dwt.CYCCNT;
                    tick=7; test_dwt.CYCCNT+=48000;
                    sample_cycles=0;
                    stm32_runtime_note_uart(4,uart_start);
                    CHECK(g_stm32_runtime_status.work.last_uart_ms==3);
                    CHECK(g_stm32_runtime_status.work.last_uart_cycles==48000);
                    CHECK((g_stm32_runtime_status.publish_seq&1u)==0);
                    stm32_runtime_step();
                    rt_deadline_snapshot_t first=g_stm32_runtime_status.runtime.first_deadline;
                    CHECK(first.valid==1 && first.now_ms==7 && first.last_safety_tick_ms==0);
                    CHECK(first.safety_interval_ms==7 && first.poll_delta_ms==3);
                    CHECK(first.poll_delta_cycles==48000 && first.safety_delta_cycles==112037);
                    CHECK(first.fault_bits==RT_TIME_DEADLINE && first.words_read==3);
                    CHECK(g_stm32_runtime_status.first_deadline_work.last_poll_cycles==37);
                    CHECK(g_stm32_runtime_status.first_deadline_work.last_uart_ms==3 &&
                          g_stm32_runtime_status.first_deadline_work.last_uart_cycles==48000);
                    CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_OK &&
                          g_stm32_runtime_status.runtime.active_epoch==0 &&
                          g_stm32_runtime_status.runtime.fault_mask==20);
                    tick=14; test_dwt.CYCCNT+=112000; stm32_runtime_step();
                    rt_deadline_snapshot_t after=g_stm32_runtime_status.runtime.first_deadline;
                    CHECK(memcmp(&first,&after,sizeof first)==0);
                    CHECK(g_stm32_runtime_status.first_deadline_work.last_uart_ms==3 &&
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

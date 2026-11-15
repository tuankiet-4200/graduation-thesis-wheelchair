#include "uart_profile.h"
#include "stm32f4xx_hal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

USART_TypeDef test_usart2;
DWT_Type test_dwt;
uint32_t SystemCoreClock=16000000;
static uint32_t tick;
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
uint32_t HAL_GetTick(void) { return tick; }
void __DMB(void) { }
static void at(uint32_t ms, uint32_t cycles) { tick=ms; test_dwt.CYCCNT=cycles; }
static up_uart_t last(void) { return g_uart_profile.bank[g_uart_profile.last_index]; }

static void accounting(void)
{
    at(19,1000); up_uart_begin();
    at(19,1100); up_span_begin(UP_GL);
    at(19,1200); up_span_begin(UP_UT); up_ut_path(1);
    at(19,2000); up_irq_begin(0);
    at(19,2200); up_irq_end();
    at(22,51200); CHECK(up_span_end(UP_UT)==50000);
    at(23,71100); CHECK(up_span_end(UP_GL)==70000);
    at(23,72000); up_span_begin(UP_PUBLISH);
    at(24,82000); CHECK(up_span_end(UP_PUBLISH)==10000);
    at(24,86555); up_uart_end();
    up_outer_note(19,900,5,85655);
    up_uart_t p=last();
    CHECK(p.valid && p.accounting_valid && p.sequence==1);
    CHECK(p.step_cycles==85555 && p.usart_irq_count==1 && p.usart_irq_cycles==200);
    CHECK(p.step_minus_usart_irq_cycles==85355 && p.span_irq_cycles[UP_GL]==200);
    CHECK(p.gl_outside_ut_cycles==20000 && p.uart_other_cycles==5555 && p.ut_path==1);
    CHECK(p.outer_valid && p.outer_ms==5 && p.outer_cycles==85655);
    at(24,87000); up_freeze(24,86600);
    up_deadline_t frozen=g_uart_profile.first_deadline;
    CHECK(frozen.valid && frozen.previous_uart_valid && frozen.uart.sequence==1);
    CHECK(frozen.deadline_entry.cycles==86600 && frozen.frozen_at.cycles==87000);
    for (unsigned i=0;i<4;++i) { at(30+i,90000+i*1000); up_uart_begin(); up_uart_end(); }
    up_freeze(999,999);
    up_deadline_t after=g_uart_profile.first_deadline;
    CHECK(memcmp(&frozen,&after,sizeof frozen)==0);
    CHECK(g_uart_profile.publish_seq%2u==0);
}
static void fe(void)
{
    test_usart2=(USART_TypeDef){0x2au,0x123u,0x456u,0x8bu};
    at(2,321); up_stage(UP_HW_INIT); up_irq_begin(7);
    at(2,400); up_irq_end();
    up_fe_t first=g_uart_profile.first_fe;
    CHECK(first.at.seen && first.at.ms==2 && first.at.cycles==321 && first.at.cycles_valid);
    CHECK(first.sr==0x2a && first.cr1==0x123 && first.cr3==0x456 && first.brr==0x8b);
    CHECK(first.recoveries==7 && first.stage==UP_HW_INIT && first.service_sequence==0);
    test_usart2=(USART_TypeDef){2,1,1,1}; at(9,1000); up_irq_begin(9); up_irq_end();
    up_fe_t after=g_uart_profile.first_fe;
    CHECK(memcmp(&first,&after,sizeof first)==0);
    CHECK(g_uart_profile.irq.count==2 && g_uart_profile.irq.cycles==79);
}
static void recovery(void)
{
    at(3,100); up_uart_begin(); up_span_begin(UP_UT); up_recovery_begin(4,8);
    up_span_begin(UP_QUIESCE); up_span_begin(UP_HAL_ABORT);
    at(3,120); CHECK(up_span_end(UP_HAL_ABORT)==20);
    at(3,130); up_quiesce_end(1); /* BUSY: first recovery stays open */
    up_recovery_end(4,0); (void)up_span_end(UP_UT); up_uart_end();
    CHECK(g_uart_profile.first_recovery.event.exit.seen==0);
    at(4,200); up_uart_begin(); up_span_begin(UP_UT); up_recovery_begin(4,8);
    up_span_begin(UP_QUIESCE); up_span_begin(UP_HAL_INIT);
    at(4,250); CHECK(up_span_end(UP_HAL_INIT)==50); up_quiesce_end(0);
    up_arm_begin(); at(4,260); up_arm_end(HAL_OK);
    up_recovery_end(5,0); (void)up_span_end(UP_UT); up_uart_end();
    up_recovery_t p=g_uart_profile.first_recovery;
    CHECK(p.event.enter.cycles==100 && p.event.exit.cycles==260 && p.event.status==1);
    CHECK(p.recoveries_before==4 && p.recoveries_after==5 && p.faults==8);
    CHECK(p.quiesce_calls==2 && p.quiesce_cycles==80 && p.abort_cycles==20 && p.init_cycles==50);
    CHECK(p.rearm.enter.cycles==250 && p.rearm.exit.cycles==260 && p.rearm.status==HAL_OK);
    at(8,400); up_recovery_begin(5,16); up_recovery_end(6,0);
    up_recovery_t after=g_uart_profile.first_recovery;
    CHECK(memcmp(&p,&after,sizeof p)==0);
}
static void lifecycle(void)
{
    test_dwt.CTRL=0; at(1,0); up_hw_init_begin(); at(2,0); up_hw_init_end();
    CHECK(g_uart_profile.hw_init.enter.cycles_valid==0 && g_uart_profile.hw_init.exit.ms==2);
    test_dwt.CTRL=1; at(3,100); up_runtime_ready(); up_adapter_begin(); up_arm_begin();
    at(3,120); up_arm_end(2); /* HAL_BUSY: first attempt != first ready */
    at(4,200); up_arm_begin(); up_arm_end(0); up_adapter_end();
    CHECK(g_uart_profile.first_rx_arm.status==2 && g_uart_profile.first_rx_arm.exit.cycles==120);
    CHECK(g_uart_profile.first_rx_ready.cycles==200 && g_uart_profile.core_hz==16000000);
    at(7,500); up_hello(UINT64_C(0x8877665544332211));
    up_hello(2); CHECK(g_uart_profile.first_hello.bridge_id==UINT64_C(0x8877665544332211));
    CHECK(g_uart_profile.first_hello.at.ms==7 && g_uart_profile.stage==UP_IDLE);
}
static void offline(void)
{
    at(3,100); up_uart_begin(); up_span_begin(UP_UT); up_recovery_begin(0,8);
    up_span_begin(UP_QUIESCE);
    at(3,130); up_quiesce_end(2); up_recovery_end(0,1);
    (void)up_span_end(UP_UT); up_uart_end();
    CHECK(g_uart_profile.first_recovery.event.exit.seen && g_uart_profile.first_recovery.event.status==2);
    CHECK(g_uart_profile.first_recovery.recoveries_after==0 && !g_uart_profile.first_recovery.rearm.enter.seen);
    CHECK(last().accounting_valid && g_uart_profile.stage==UP_IDLE);
}
static void wrap(void)
{
    at(UINT32_MAX,UINT32_MAX-9u); up_uart_begin(); up_span_begin(UP_UT);
    at(0,5); up_irq_begin(0); at(0,8); up_irq_end();
    at(0,10); CHECK(up_span_end(UP_UT)==20); up_uart_end();
    up_uart_t p=last(); CHECK(p.step_cycles==20 && p.usart_irq_cycles==3 && p.accounting_valid);
}
static void invalid(void)
{
    test_dwt.CTRL=0; at(1,1); up_uart_begin(); up_irq_begin(0); up_irq_end(); up_uart_end();
    CHECK(!last().accounting_valid && g_uart_profile.irq.invalid_cycles==1);
    test_dwt.CTRL=1; at(2,20); up_uart_begin(); up_span_begin(UP_GL); up_uart_end();
    CHECK(!last().accounting_valid); /* open span invalidates accounting */
    g_uart_profile.irq.seq=1; up_uart_begin(); up_uart_end();
    CHECK(!last().irq_sample_valid && !last().accounting_valid); /* bounded retry */
}
static void empty(void)
{
    at(6,100); up_freeze(6,90);
    CHECK(g_uart_profile.first_deadline.valid && !g_uart_profile.first_deadline.previous_uart_valid);
    test_usart2.SR=USART_SR_FE; at(9,200); up_irq_begin(0); up_irq_end();
    CHECK(g_uart_profile.first_fe.at.ms>g_uart_profile.first_deadline.deadline_entry.ms);
}
int main(int argc, char **argv)
{
    CHECK(argc==2); test_dwt.CTRL=1;
    if (!strcmp(argv[1],"accounting")) accounting();
    else if (!strcmp(argv[1],"fe")) fe();
    else if (!strcmp(argv[1],"recovery")) recovery();
    else if (!strcmp(argv[1],"offline")) offline();
    else if (!strcmp(argv[1],"lifecycle")) lifecycle();
    else if (!strcmp(argv[1],"wrap")) wrap();
    else if (!strcmp(argv[1],"invalid")) invalid();
    else if (!strcmp(argv[1],"empty")) empty();
    else CHECK(0);
    printf("RESULT: profile %s PASS, %u checks (synthetic cycles, NOT ARM WCET)\n",argv[1],checks);
    return 0;
}

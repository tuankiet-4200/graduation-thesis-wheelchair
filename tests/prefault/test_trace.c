#define _POSIX_C_SOURCE 200809L
#include "prefault_trace.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static unsigned checks;
#define C(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL trace:%d %s\n",__LINE__,#x); exit(1); } } while(0)
static uint32_t tick,cycles,read_increment=1;
static uint32_t clock_cycles(void *p) { (void)p; cycles+=read_increment; return cycles; }
static uint32_t clock_ms(void *p) { (void)p; return tick; }
static void event(uint32_t at,uint32_t e)
{ tick=at; PFT_CALL(pft_event(at,cycles,e)); }
static bool recent(volatile pft_record_t *r,uint32_t now)
{ return r->valid && (uint32_t)(now-r->at_ms)<16u; }
static void history(void)
{
    for(uint32_t i=0;i<40;++i) event(i,PFT_UART);
    for(unsigned i=0;i<16;++i) C(recent(&g_prefault_trace.records[i],39));
    C(g_prefault_trace.records[24u%16].at_ms==24);
    event(39,PFT_SKIP); event(39,PFT_EARLY);
    C(g_prefault_trace.records[7].samples==3 && g_prefault_trace.records[7].coalesced==2);
    C(g_prefault_trace.records[7].events==(PFT_UART|PFT_SKIP|PFT_EARLY));
    event(42,PFT_DONE);
    for(unsigned i=0;i<16;++i) C(!(recent(&g_prefault_trace.records[i],42) &&
        (g_prefault_trace.records[i].at_ms==40 || g_prefault_trace.records[i].at_ms==41)));
    event(41,PFT_UART); C(g_prefault_trace.regressions==1);
}
static void wrap(void)
{
    for(uint32_t i=0;i<32;++i) event(UINT32_MAX-20u+i,PFT_UART);
    for(unsigned i=0;i<16;++i) C(recent(&g_prefault_trace.records[i],10));
    event(10,PFT_EARLY); C(g_prefault_trace.records[10].coalesced==1);
    cycles=UINT32_MAX; event(11,PFT_DONE); C(g_prefault_trace.cost_last_cycles==1);
}
static void saturation(void)
{
    event(2,PFT_UART); volatile pft_record_t *r=&g_prefault_trace.records[2];
    r->samples=UINT16_MAX; r->coalesced=UINT16_MAX; g_prefault_trace.samples=UINT32_MAX;
    event(2,PFT_UART); C(r->samples==UINT16_MAX && r->coalesced==UINT16_MAX);
    C(g_prefault_trace.samples==UINT32_MAX && g_prefault_trace.saturated==2);
    g_prefault_trace.cost_total_cycles=UINT64_MAX; event(2,PFT_UART);
    C(g_prefault_trace.cost_total_cycles==UINT64_MAX);
}
static rt_time_check_t inspect(void *p)
{
    (void)p; return (rt_time_check_t){.available=true,.at={tick,cycles,true,false},
        .safety_age_ms=2,.safety_age_cycles=41489,.period_cycles=64000,.deadline_cycles=80000};
}
static bool context_valid(void *p) { (void)p; return true; }
static unsigned faults;
static void fault_callback(void *p,wb_reason_t reason,wb_phase_t phase)
{
    (void)p; C(g_prefault_trace.frozen && (g_prefault_trace.publish_seq&1u)==0);
    C(g_prefault_trace.freeze_reason==(uint32_t)reason && g_prefault_trace.freeze_phase==(uint32_t)phase);
    C(g_prefault_trace.freeze_ms==tick); ++faults;
    /* Simulate Runtime/Safety invalidation AFTER capture. */
    tick+=10;
}
static void frozen(void)
{
    work_budget_t b={0}; wb_status_t s={0};
    C(wb_init(&b,(wb_port_t){NULL,inspect,context_valid,fault_callback},&s,true));
    b.policy[WB_GL_CLOSE]=(wb_policy_t){20000,WB_ENGINEERING};
    b.exit_cycles=b.dispatch_cycles=b.sampling_cycles=1000; b.irq_cycles=2000;
    b.control_cycles=24000; b.defer_limit_ms=8;
    tick=7249; C(wb_begin(&b,WB_GL_CLOSE)==WB_DEFER);
    tick=7264; C(wb_begin(&b,WB_GL_CLOSE)==WB_FAULT);
    C(faults==1 && s.first_fault.reason==WB_STARVATION && b.disabled);
    C(g_prefault_trace.records[0].at_ms==7264 && (g_prefault_trace.records[0].events&PFT_FREEZE));
    C(g_prefault_trace.records[1].at_ms==7249); /*15ms start is retained. */
    pft_status_t first=g_prefault_trace; unsigned side_effect=0;
    PFT_CALL(++side_effect; pft_event(tick,cycles,PFT_UART));
    C(!side_effect && wb_begin(&b,WB_GL_CLOSE)==WB_FAULT);
    pft_status_t after=g_prefault_trace; C(memcmp(&first,&after,sizeof first)==0);
    pft_init((pft_port_t){clock_cycles,clock_ms,NULL}); after=g_prefault_trace;
    C(memcmp(&first,&after,sizeof first)==0);
}
static void reasons(void)
{
    work_budget_t b={0}; wb_status_t s={0}; b.status=&s;
    b.policy[WB_GL_CLOSE].unit_cycles=20000; b.exit_cycles=b.dispatch_cycles=b.sampling_cycles=1000; b.irq_cycles=2000;
    rt_time_check_t c=inspect(NULL); c.at.ms=1;
    PFT_CALL(pft_admission(&b,WB_GL_CLOSE,WB_DEFER,c));
    C(g_prefault_trace.records[1].defer_reasons==PFT_BUDGET);
    c.at.ms=2; c.safety_age_cycles=1000; c.control_due=true;
    PFT_CALL(pft_admission(&b,WB_GL_CLOSE,WB_DEFER,c));
    C(g_prefault_trace.records[2].defer_reasons==PFT_DUE);
    c.at.ms=3; PFT_CALL(pft_systick(true));
    PFT_CALL(pft_admission(&b,WB_GL_CLOSE,WB_DEFER,c));
    C(g_prefault_trace.records[3].defer_reasons==(PFT_DUE|PFT_SYSTICK));
    c.at.ms=4; c.control_due=false; PFT_CALL(pft_systick(false));
    PFT_CALL(pft_admission(&b,WB_GL_CLOSE,WB_ALLOW,c));
    C(g_prefault_trace.records[4].defer_reasons==0 && g_prefault_trace.records[4].close_allow==1);
    c.control_due=true; c.safety_age_cycles=50000;
    PFT_CALL(pft_admission(&b,WB_GL_PRE,WB_DEFER,c));
    C(g_prefault_trace.records[4].close_defer_reasons==0);
    C(g_prefault_trace.records[4].age_cycles==1000 && g_prefault_trace.records[4].required_cycles==25000);
    C(g_prefault_trace.records[4].blocking_phases==(1u<<WB_GL_PRE));
}
static void transport(void)
{
    uart_transport_t u={0}; u.ready=true; u.head=10; u.tail=2; u.parser.used=3; u.rx_generation=1;
    u.tx_state=UT_TX_TERMINAL; ut_rx_cut_t cut={.bytes_pending=true}; tick=7;
    PFT_CALL(pft_state(&u,PFT_YIELD,PFT_INTENT|PFT_BATCH,&cut));
    volatile pft_record_t *r=&g_prefault_trace.records[7];
    C(r->occupancy_max==8 && r->parser_used==3 && r->tx_state==UT_TX_TERMINAL);
    C((r->flags&(PFT_PARTIAL|PFT_RX_PENDING|PFT_CUT_VALID|PFT_STATE_VALID))==(PFT_PARTIAL|PFT_RX_PENDING|PFT_CUT_VALID|PFT_STATE_VALID));
    PFT_CALL(pft_cancel(&u,&cut,3,5));
    u.active_fault_reasons=128; u.recovering=true; u.ready=false;
    PFT_CALL(pft_state(&u,PFT_REC_BEGIN,0,NULL));
    u.stats.recoveries=1; u.rx_generation=2; u.tail=u.head; u.parser.used=0; u.recovering=false; u.ready=true;
    PFT_CALL(pft_state(&u,PFT_REC_END,0,NULL));
    C(r->first_generation==1 && r->generation==2 && r->first_recoveries==0 && r->recoveries==1);
    C(r->cancel_origins==8 && r->backlog_since_ms==5 && (r->flags_seen&PFT_PARTIAL));
    C((r->events&(PFT_REC_BEGIN|PFT_REC_END))==(PFT_REC_BEGIN|PFT_REC_END));
    rt_clock_t a={7,100,true,false},z={7,900,true,false};
    PFT_CALL(pft_service(a,z)); C(r->service_cycles==800);
}
static uint64_t ns(void)
{ struct timespec t; C(clock_gettime(CLOCK_MONOTONIC,&t)==0); return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec; }
static void overhead(void)
{
    read_increment=5;
    for(unsigned i=0;i<100;++i) event(0,PFT_UART);
    C(g_prefault_trace.cost_max_cycles==5); /*Injected DWT reader, not ARM measurement. */
    uint64_t start=ns();
    for(uint32_t i=0;i<100000;++i) event(i/100u,PFT_UART);
    uint64_t duration=ns()-start;
    printf("HOST measurement: 100000 trace event hooks = %llu ns; injected DWT max=%u; NOT ARM WCET\n",
        (unsigned long long)duration,g_prefault_trace.cost_max_cycles);
    printf("RAM: record=%zu status=%zu bytes; records=%u\n",sizeof(pft_record_t),sizeof(pft_status_t),PFT_CAPACITY);
}
int main(int argc,char **argv)
{
    C(argc==2); PFT_INIT(((pft_port_t){clock_cycles,clock_ms,NULL}));
    if(strcmp(argv[1],"history")==0) history();
    else if(strcmp(argv[1],"wrap")==0) wrap();
    else if(strcmp(argv[1],"saturation")==0) saturation();
    else if(strcmp(argv[1],"freeze")==0) frozen();
    else if(strcmp(argv[1],"reasons")==0) reasons();
    else if(strcmp(argv[1],"transport")==0) transport();
    else if(strcmp(argv[1],"overhead")==0) overhead();
    else C(false);
    C((g_prefault_trace.publish_seq&1u)==0);
    printf("RESULT: pre-fault trace %s PASS, %u checks\n",argv[1],checks); return 0;
}

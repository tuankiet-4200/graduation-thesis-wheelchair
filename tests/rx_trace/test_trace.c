#define _POSIX_C_SOURCE 200809L
/* Reuse actual M1/M2/UT/GL fake-port fixture, without adding target test APIs. */
#define main original_grant_suite_main
#include "../grant_link/test_grant_link.c"
#undef main
#include "rx_backlog_trace.h"
#include "work_budget.h"
#include <time.h>

static uint8_t hello_wire[PROTO_UART_MAX];
static uint32_t fake_cycles;
static rbt_stamp_t trace_clock(void *p)
{
    sim_t *s=p;
    return (rbt_stamp_t){s->io.now,s->io.now*16000u+(++fake_cycles),1};
}
static void trace_hw(void *p,rbt_hardware_t *h)
{
    sim_t *s=p; CHECK(s->io.locked==1); /* Same lock as the frozen RX fields. */
    *h=(rbt_hardware_t){1,0x20,0x123,0x456,0x8b,1};
}
static void setup44(sim_t *s,void *work)
{
    rbt_reset(); /* Before the simulated application/transport boot. */
    init_at(s,44); fake_cycles=0;
    rbt_init(&s->uart,work,(rbt_port_t){s,trace_clock,trace_hw});
    poll(s,44);
    proto_packet_t h=hello(BRIDGE); size_t n=0;
    CHECK(proto_uart_encode(&h,hello_wire,sizeof hello_wire,&n)==PROTO_OK && n==29);
}
static void startup_reset_and_bind(void)
{
    /* A previous simulated boot may have frozen a nonempty trace. The early
     * reset must be independent of all port/UART/work state. */
    g_stm32_rx_trace.frozen=1;
    g_stm32_rx_trace.records[RBT_CAPACITY-1u].serial=123;
    rbt_reset();
    CHECK(g_stm32_rx_trace.enabled==0 && g_stm32_rx_trace.frozen==0);
    CHECK(g_stm32_rx_trace.version==1 && g_stm32_rx_trace.capacity==RBT_CAPACITY);
    CHECK(g_stm32_rx_trace.records[RBT_CAPACITY-1u].serial==0);
    sim_t s; init_at(&s,44); fake_cycles=0;
    /* A canary catches bulk clearing at late binding, even when normal boot
     * storage would still be zero. stamp() increments fake_cycles if called. */
    g_stm32_rx_trace.records[RBT_CAPACITY-1u].serial=456;
    rbt_init(&s.uart,NULL,(rbt_port_t){&s,trace_clock,trace_hw});
    CHECK(g_stm32_rx_trace.records[RBT_CAPACITY-1u].serial==456);
    CHECK(fake_cycles==0 && s.io.now==44);
    CHECK(g_stm32_rx_trace.enabled==1 && g_stm32_rx_trace.publish_seq==0);
    s.io.now=46; rbt_arm(&s.uart,46);
    CHECK(g_stm32_rx_trace.count>0 && !g_stm32_rx_trace.frozen);
    s.io.now=57; rbt_freeze(&s.uart,57,46);
    CHECK(g_stm32_rx_trace.frozen && g_stm32_rx_trace.cancel.valid);
    CHECK(g_stm32_rx_trace.cancel.check_at_ms==57);
    puts("TRACE startup: reset before simulated boot; late bind preserves RAM, samples no clock/HW; capture/freeze works");
}
static void slices(sim_t *s)
{
    bytes(s,hello_wire,10,46); poll(s,46);
    bytes(s,hello_wire+10,10,47); poll(s,47);
    bytes(s,hello_wire+20,9,48); tick(s,48); poll(s,49);
    CHECK(s->uart.head==29 && s->uart.tail==24 && s->uart.parser.used==23);
}
static bool event_seen(rbt_event_t event,rbt_stage_t stage)
{
    for(unsigned i=0;i<g_stm32_rx_trace.count;++i)
        if(g_stm32_rx_trace.records[i].event==(uint32_t)event &&
           g_stm32_rx_trace.records[i].stage==(uint32_t)stage) return true;
    return false;
}
static void frozen(sim_t *s,uint32_t at,uint32_t since)
{
    CHECK(g_stm32_rx_trace.frozen && g_stm32_rx_trace.cancel.valid);
    CHECK((g_stm32_rx_trace.publish_seq&1u)==0);
    CHECK(g_stm32_rx_trace.cancel.check_at_ms==at && g_stm32_rx_trace.cancel.backlog_since_ms==since);
    CHECK(g_stm32_rx_trace.cancel.hardware.valid && g_stm32_rx_trace.cancel.hardware.sr==0x20);
    CHECK(g_stm32_rx_trace.cancel.hardware.cr1==0x123 && g_stm32_rx_trace.cancel.hardware.cr3==0x456);
    CHECK(g_stm32_rx_trace.cancel.hardware.brr==0x8b && g_stm32_rx_trace.cancel.hardware.nvic_pending==1);
    rbt_status_t before=g_stm32_rx_trace;
    for(unsigned i=0;i<5;++i) poll(s,at+1u+i);
    rbt_status_t after=g_stm32_rx_trace;
    CHECK(memcmp(&before,&after,sizeof before)==0); /* No writes after freeze. */
    safe(s);
}
static wb_result_t starving_begin(void *p,wb_phase_t phase)
{
    work_t *w=p;
    if(phase==WB_RX_FRAME) {
        /* Deliberately injected admission input, not a model of ARM CPU cost. */
        rbt_systick_pending(false);
        rbt_admission(w,phase,WB_DEFER,w->s->io.now,w->s->io.now*16000u,
                      40000,29000,24000,false);
    }
    return begin_work(p,phase);
}
static void starvation_A(void)
{
    sim_t s; work_t w={.s=&s,.deny=WB_RX_FRAME}; setup44(&s,&w);
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,starving_begin,end_work});
    slices(&s); poll(&s,50); poll(&s,53); tick(&s,56); poll(&s,57);
    CHECK(s.link.cancel.first.at_ms==57 && s.link.cancel.first.backlog_since_ms==46);
    CHECK(g_stm32_rx_trace.clean_observations==0 && g_stm32_rx_trace.first_frame_defer_valid);
    rbt_record_t first=g_stm32_rx_trace.first_frame_defer;
    CHECK(first.at.ms==50 && first.rx.head==29 && first.rx.tail==28 && first.rx.used==27);
    CHECK((first.rx.flags&RBT_NEXT_VALID)!=0 && first.rx.next_byte==0 && first.rx.next_at_ms==48);
    CHECK(first.admission.valid && first.admission.phase==WB_RX_FRAME);
    CHECK(first.admission.safety_age_cycles==40000 && first.admission.required_cycles==29000);
    CHECK(first.admission.remaining_cycles==24000 && first.admission.pending_systick_valid);
    CHECK(first.admission.pending_systick==0 && g_stm32_rx_trace.exits[RBT_EXIT_RX_FRAME_DEFER]==3);
    CHECK(g_stm32_rx_trace.exits[RBT_EXIT_BYTE_CAP]==3);
    CHECK(g_stm32_rx_trace.cancel.record.rx.head==29 && g_stm32_rx_trace.cancel.record.rx.tail==28);
    frozen(&s,57,46);
    puts("TRACE A: ingress46..48, delimiter queued48; FRAME defer50/53/57; clean=0; head29/tail28/used27; freeze57/since46");
}
typedef struct { sim_t *s; wb_phase_t active; bool tail,post; } tail_t;
static wb_result_t tail_begin(void *p,wb_phase_t phase)
{
    tail_t *t=p; CHECK(t->active==WB_NONE && t->s->io.locked==0);
    if(t->tail && phase==WB_UT_TAIL) { t->post=true; return WB_DEFER; }
    if(t->post && phase==WB_GL_PRE) return WB_DEFER;
    t->active=phase; return WB_ALLOW;
}
static bool tail_end(void *p,wb_phase_t phase)
{ tail_t *t=p; CHECK(t->active==phase); t->active=WB_NONE; return true; }
static void missed_tail_B(void)
{
    sim_t s; tail_t t={.s=&s}; setup44(&s,&t);
    ut_set_work_hooks(&s.uart,(work_hooks_t){&t,tail_begin,tail_end});
    slices(&s); t.tail=true; poll(&s,50);
    CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.rx_backlog_since==46);
    CHECK(s.link.cancel.last_clean.at_ms==44 && g_stm32_rx_trace.clean_observations>0);
    CHECK(g_stm32_rx_trace.first_clean.at.ms==50 && g_stm32_rx_trace.first_clean.rx.head==29);
    CHECK(g_stm32_rx_trace.first_clean.rx.tail==29 && g_stm32_rx_trace.first_clean.rx.used==0);
    CHECK(g_stm32_rx_trace.exits[RBT_EXIT_TAIL_DEFER]==1);
    CHECK(event_seen(RBT_GL_DEFER,RBT_GL_RECONCILE));
    t.tail=t.post=false;
    const uint8_t partial[]={0,2,1}; bytes(&s,partial,sizeof partial,53); poll(&s,53); poll(&s,57);
    CHECK(s.link.cancel.first.at_ms==57 && g_stm32_rx_trace.first_frame_defer_valid==0);
    frozen(&s,57,46);
    puts("TRACE B: raw clean50 AFTER callback; TAIL YIELD + reconciliation PRE defer; GL last_clean44; new obstruction53 inherits46 -> freeze57");
}
static void done_irq_B(void)
{
    sim_t s; work_t w={.s=&s,.deny=WB_GL_POST}; setup44(&s,&w);
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    slices(&s); w.dirty_after_ut=1; poll(&s,50);
    CHECK(s.link.status.last_ut==UT_POLL_DONE && s.uart.head==30 && s.uart.tail==29);
    /* D1 now retires old46 using UT's certified boundary50, then arms the
     * new window50. D2's TAIL-YIELD case above intentionally stays unchanged. */
    CHECK(s.link.cancel.last_clean.at_ms==50 && s.link.rx_backlog_since==50);
    CHECK(g_stm32_rx_trace.previous_clean.valid && g_stm32_rx_trace.previous_clean.at.ms==50);
    CHECK(g_stm32_rx_trace.previous_clean.rx.head==29 && g_stm32_rx_trace.previous_clean.rx.tail==29);
    CHECK(event_seen(RBT_GL_DEFER,RBT_GL_POST));
    w.deny=WB_RX_BYTE; poll(&s,53); poll(&s,57);
    CHECK(!g_stm32_rx_trace.frozen && s.link.cancel.count[3]==0);
    poll(&s,60); frozen(&s,60,50);
    puts("TRACE D1 IRQ: certified final clean50 retires46, IRQ starts50, no CANCEL57; CANCEL60; fresh authority still rejected");
}
static void peripheral_pending(void)
{
    sim_t s; work_t w={.s=&s,.deny=WB_GL_TX}; setup44(&s,&w);
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    bytes(&s,hello_wire,4,46); s.io.pending=true; poll(&s,46); poll(&s,53); poll(&s,57);
    rbt_rx_t c=g_stm32_rx_trace.cancel.record.rx;
    CHECK(c.head==c.tail && c.used==3 && (c.flags&RBT_PENDING)!=0 && (c.flags&RBT_NEXT_VALID)==0);
    CHECK(g_stm32_rx_trace.clean_observations==0 && s.uart.parser.stats.gap_errors==0);
    frozen(&s,57,46);
    puts("TRACE peripheral: ring4/4 empty but combined pending + partial; HW SR/CR/NVIC frozen, no DR access");
}
typedef struct { uint32_t age; bool pending; } budget_clock_t;
static rt_time_check_t budget_inspect(void *p)
{
    budget_clock_t *c=p; rbt_systick_pending(c->pending);
    return (rt_time_check_t){.available=true,.at={50,800000,true,false},
        .safety_age_cycles=c->age,.period_cycles=64000,.deadline_cycles=80000,.control_due=c->pending};
}
static bool budget_context(void *p) { (void)p; return true; }
static void budget_fault(void *p,wb_reason_t reason,wb_phase_t phase)
{ (void)p; (void)reason; (void)phase; CHECK(false); }
static void actual_admission_and_capacity(void)
{
    sim_t s; work_budget_t b={0}; wb_status_t bs={0}; budget_clock_t c={40000,true};
    setup44(&s,&b);
    CHECK(wb_init(&b,(wb_port_t){&c,budget_inspect,budget_context,budget_fault},&bs,true));
    b.policy[WB_RX_FRAME]=(wb_policy_t){24000,WB_ENGINEERING};
    b.exit_cycles=b.dispatch_cycles=b.sampling_cycles=1000; b.irq_cycles=2000;
    b.control_cycles=24000; b.defer_limit_ms=8;
    s.io.now=46; rbt_arm(&s.uart,46); s.io.now=50;
    CHECK(wb_begin(&b,WB_RX_FRAME)==WB_DEFER); rbt_sample(&s.uart,RBT_GL_FRESH);
    rbt_record_t record=g_stm32_rx_trace.records[g_stm32_rx_trace.next-1u];
    CHECK(record.admission.required_cycles==29000 && record.admission.remaining_cycles==24000);
    CHECK(record.admission.pending_systick_valid && record.admission.pending_systick && record.admission.control_due);
    /* POST may defer after GL acknowledged clean. Keep that exact admission,
     * rather than accidentally attaching the previous FRAME decision. */
    rbt_gl_fresh_result(&s.uart,true); rbt_stage(&s.uart,RBT_GL_POST);
    b.policy[WB_GL_POST]=(wb_policy_t){12000,WB_ENGINEERING};
    CHECK(wb_begin(&b,WB_GL_POST)==WB_DEFER);
    rbt_gl_defer(&s.uart,WB_GL_POST,WB_DEFER);
    record=g_stm32_rx_trace.records[(g_stm32_rx_trace.next+RBT_CAPACITY-1u)%RBT_CAPACITY];
    CHECK(record.admission.phase==WB_GL_POST && record.admission.required_cycles==17000);
    CHECK(record.admission.pending_systick && record.event==RBT_GL_DEFER);
    rbt_stage(&s.uart,RBT_GL_ENTRY); rbt_arm(&s.uart,50);
    for(unsigned i=0;i<RBT_CAPACITY+10;++i) {
        rbt_stage(&s.uart,i%2u?RBT_GL_ENTRY:RBT_GL_RECONCILE); rbt_sample(&s.uart,RBT_RECONCILE_ENTER);
    }
    CHECK(g_stm32_rx_trace.count==RBT_CAPACITY && g_stm32_rx_trace.dropped>0);
    rbt_sample(&s.uart,RBT_RECONCILE_ENTER);
    CHECK(g_stm32_rx_trace.coalesced>0 && g_stm32_rx_trace.first_clean.valid);
    s.io.now=57; rbt_freeze(&s.uart,57,50); CHECK(g_stm32_rx_trace.frozen && (g_stm32_rx_trace.publish_seq&1u)==0);
    CHECK(g_stm32_rx_trace.capture_calls>0 && g_stm32_rx_trace.capture_max_cycles>0);
    puts("TRACE real wb_begin metadata/pending SysTick; bounded ring/drop/coalesce; clean latch survives overwritten records");
}
static wb_result_t fail_service(void *p,wb_phase_t phase)
{ return phase==WB_UT_SERVICE?WB_FAULT:begin_work(p,phase); }
static void exit_coverage(void)
{
    sim_t s; work_t w={.s=&s,.deny=WB_RX_BYTE}; setup44(&s,&w);
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    bytes(&s,hello_wire,29,46); poll(&s,46);
    CHECK(s.uart.tail==0 && g_stm32_rx_trace.exits[RBT_EXIT_RX_BYTE_DEFER]==1);
    setup44(&s,&w); w=(work_t){.s=&s};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,fail_service,end_work});
    bytes(&s,hello_wire,29,46); poll(&s,46);
    CHECK(s.uart.fault && g_stm32_rx_trace.exits[RBT_EXIT_FAULT]==1);
    setup44(&s,&w); w=(work_t){.s=&s,.deny=WB_GL_POST};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    slices(&s); poll(&s,50);
    CHECK(g_stm32_rx_trace.exits[RBT_EXIT_DONE]==1 && !s.link.rx_backlog_active);
    CHECK(!g_stm32_rx_trace.episode_open && event_seen(RBT_GL_DEFER,RBT_GL_POST));
    CHECK(s.link.cancel.count[3]==0 && s.link.cancel.post_defer_after_clean==1);
    setup44(&s,&w); s.io.now=46; s.io.pending=true; rbt_arm(&s.uart,46);
    CHECK(g_stm32_rx_trace.clean_observations==0);
    s.io.now=57; s.io.pending=false; rbt_freeze(&s.uart,57,46);
    CHECK((g_stm32_rx_trace.cancel.record.rx.flags&RBT_CLEAN)!=0);
    CHECK(g_stm32_rx_trace.clean_observations==0 && !g_stm32_rx_trace.first_clean.valid);
    /* The final register/cut snapshot occurs after the cancellation decision. */
    puts("TRACE exit coverage: RX_BYTE defer without dequeue, fault exit, DONE clean + deferred POST preserve existing behavior");
}
typedef struct { ut_stats_t uart; uint64_t logical[16]; } functional_t;
static functional_t run_behavior(bool tracing)
{
    sim_t s; work_t w={.s=&s,.deny=WB_RX_FRAME}; setup44(&s,&w);
    if(!tracing) rbt_init(NULL,NULL,(rbt_port_t){0});
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,starving_begin,end_work});
    slices(&s); poll(&s,50); poll(&s,53); poll(&s,57); poll(&s,58);
    functional_t f={0}; f.uart=s.uart.stats;
    const sf_core_t *core=sf_current(&s.sf);
    uint64_t values[16]={s.link.status.rx_hello,s.link.status.offers,s.link.status.starts,
        s.link.status.completions,s.link.status.cancelled,s.link.status.backlog_events,
        s.link.status.recovery_sessions,s.link.cancel.count[3],s.uart.rx_generation,
        core->grants.epoch,(uint64_t)core->state,s.sf.active_faults,
        s.sf.motor.output.enabled?1u:0u,s.sf.output_inhibited?1u:0u,
        core->commands.have_armed?1u:0u,s.link.status.commit.accepted};
    memcpy(f.logical,values,sizeof values); return f;
}
static void diagnostic_equivalence(void)
{
    functional_t off=run_behavior(false),on=run_behavior(true);
    CHECK(memcmp(&off.uart,&on.uart,sizeof off.uart)==0);
    CHECK(memcmp(off.logical,on.logical,sizeof off.logical)==0);
    puts("TRACE enabled/disabled equivalence: RX/TX/recovery counters, epoch/FSM/permission/commit unchanged under identical injected events");
}
static uint64_t monotonic_ns(void)
{
    struct timespec t; CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
}
static int benchmark(void)
{
    sim_t s; work_t w={.s=&s}; setup44(&s,&w);
    const unsigned n=20000;
    rbt_init(NULL,NULL,(rbt_port_t){0});
    uint64_t a=monotonic_ns();
    for(unsigned i=0;i<n;++i) rbt_sample(&s.uart,RBT_RECONCILE_ENTER);
    uint64_t disabled=monotonic_ns()-a;
    rbt_init(&s.uart,&w,(rbt_port_t){&s,trace_clock,trace_hw}); s.io.now=46; rbt_arm(&s.uart,46);
    a=monotonic_ns();
    for(unsigned i=0;i<n;++i) rbt_sample(&s.uart,RBT_RECONCILE_ENTER);
    uint64_t enabled=monotonic_ns()-a;
    printf("HOST BENCH: %u sample calls, disabled=%llu ns, enabled=%llu ns, enabled mean=%llu ns/call; host fixture + capture/coalesce, NOT ARM WCET\n",
        n,(unsigned long long)disabled,(unsigned long long)enabled,(unsigned long long)(enabled/n));
    return 0;
}
int main(int argc,char **argv)
{
    if(argc==2 && strcmp(argv[1],"--bench")==0) return benchmark();
    startup_reset_and_bind();
    starvation_A(); missed_tail_B(); done_irq_B(); peripheral_pending(); actual_admission_and_capacity();
    exit_coverage(); diagnostic_equivalence();
    printf("RESULT: 8 RX trace scenarios PASS, 0 failed, %u checks (synthetic clock/admission, NOT hardware)\n",checks);
    return 0;
}

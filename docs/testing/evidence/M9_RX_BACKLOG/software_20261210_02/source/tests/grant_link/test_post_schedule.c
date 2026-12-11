/* Actual GL/UT/M2 plus real work-budget admission. Costs below are injected
 * scheduling inputs, not STM32 measurements or verified WCET. */
#define main original_grant_suite_main
#include "test_grant_link.c"
#undef main
#include "work_budget.h"
#include "rx_backlog_trace.h"
#include "prefault_trace.h"
#if STM32_PREFAULT_TRACE
static uint32_t trace_test_ms,trace_test_cycles;
static uint32_t trace_cycles(void *unused) { (void)unused; return trace_test_cycles; }
static uint32_t trace_ms(void *unused) { (void)unused; return trace_test_ms; }
#endif

typedef struct {
    sim_t *sim;
    work_budget_t budget;
    wb_status_t status;
    uint32_t origin, cycles, costs[WB_PHASES], faults;
    bool pending_tick, post_tick;
    wb_phase_t tick_phase;
} post_budget_t;
#if STM32_RX_BACKLOG_TRACE
static rbt_stamp_t post_stamp(void *context)
{
    post_budget_t *p=context;
    return (rbt_stamp_t){p->sim->io.now,p->cycles,1};
}
#endif
static void post_advance(post_budget_t *p,uint32_t cycles)
{
    p->cycles+=cycles;
    p->sim->io.now=p->cycles/16000u;
#if STM32_PREFAULT_TRACE
    trace_test_ms=p->sim->io.now; trace_test_cycles=p->cycles;
#endif
}
static rt_time_check_t post_inspect(void *context)
{
    post_budget_t *p=context; uint32_t age=p->cycles-p->origin;
    return (rt_time_check_t){.available=true,.at={p->sim->io.now,p->cycles,true,false},
        .safety_age_ms=age/16000u,.safety_age_cycles=age,.period_cycles=64000,
        .deadline_cycles=80000,.control_due=p->pending_tick || age>=64000};
}
static bool post_context(void *context)
{
    post_budget_t *p=context;
    return p->sim->io.locked==0 && !p->sim->sf.prepared;
}
static void post_fault(void *context,wb_reason_t why,wb_phase_t phase)
{
    post_budget_t *p=context; (void)why; (void)phase; ++p->faults;
    gl_safety_tick(&p->sim->link,SF_FAULT_TIMEBASE);
}
static wb_result_t post_begin(void *context,wb_phase_t phase)
{
    post_budget_t *p=context; bool previous=p->pending_tick;
    if ((phase==WB_GL_POST || phase==WB_GL_POST_MAINTENANCE) && p->post_tick)
        p->pending_tick=true;
    if (phase==p->tick_phase) p->pending_tick=true;
    wb_result_t result=wb_begin(&p->budget,phase);
    p->pending_tick=previous; return result;
}
static bool post_end(void *context,wb_phase_t phase)
{
    post_budget_t *p=context; post_advance(p,p->costs[phase]);
    return wb_end(&p->budget,phase);
}
static void post_setup(sim_t *s,post_budget_t *p,uint32_t at)
{
    RBT_CALL(rbt_reset());
    init_at(s,at); memset(p,0,sizeof *p); p->sim=s;
    p->origin=p->cycles=at*16000u;
    post_advance(p,0);
    PFT_INIT(((pft_port_t){trace_cycles,trace_ms,NULL}));
    CHECK(wb_init(&p->budget,(wb_port_t){p,post_inspect,post_context,post_fault},&p->status,true));
    static const uint32_t policy[WB_PHASES]={0,2000,1600,24000,4000,16000,
        12000,20000,12000,6000,3000,6000,5000,12000,12000};
    for(unsigned i=1;i<WB_PHASES;++i) p->budget.policy[i]=(wb_policy_t){policy[i],WB_ENGINEERING};
    p->budget.exit_cycles=p->budget.dispatch_cycles=p->budget.sampling_cycles=1000;
    p->budget.irq_cycles=2000; p->budget.control_cycles=24000; p->budget.defer_limit_ms=8;
    ut_set_work_hooks(&s->uart,(work_hooks_t){p,post_begin,post_end});
    RBT_CALL(rbt_init(&s->uart,&p->budget,(rbt_port_t){p,post_stamp,NULL}));
}
static void post_release(post_budget_t *p,uint32_t at,uint32_t entry_age)
{
    /* A nominal Safety release every4ms. entry_age includes earlier main work;
     * all GL/UT phase costs remain at or below the configured unit quotas. */
    p->origin=p->cycles=at*16000u; p->sim->io.now=at;
    gl_safety_tick(&p->sim->link,0);
    post_advance(p,entry_age); gl_poll(&p->sim->link); safe(p->sim);
}
static void prefix_liveness(void)
{
    sim_t s; post_budget_t p; post_setup(&s,&p,93);
    p.costs[WB_GL_PRE]=12000; p.costs[WB_UT_SERVICE]=2000;
    p.costs[WB_UT_TAIL]=4000; p.costs[WB_GL_POST_MAINTENANCE]=12000;
    /* POST requires17000 and can start only at age<47000. Replaying the
     * PRE+UT prefix at age30000 reaches48000 on EVERY otherwise healthy
     * release. Original source faults at104ms, while Safety releases93/97/101. */
    for(uint32_t at=93;at<=101;at+=4) post_release(&p,at,30000);
    printf("TRACE GL_POST prefix: completed=%u deferred=%u faults=%u first_at=%u reason=%u; synthetic cadence4/max5\n",
        p.status.phase[WB_GL_POST_MAINTENANCE].completed,p.status.phase[WB_GL_POST_MAINTENANCE].deferred,p.faults,
        p.status.first_fault.at_ms,p.status.first_fault.reason);
    CHECK(p.faults==0 && !p.status.disabled);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].completed>=1 &&
        p.status.phase[WB_GL_POST_MAINTENANCE].deferred>=1);
    CHECK(p.status.phase[WB_GL_POST].allowed==0 && p.status.phase[WB_GL_POST].deferred==0);
    CHECK(p.status.overruns==0 && s.uart.stats.hal_errors==0 && s.io.starts==0);
    for(uint32_t at=105;at<505;at+=4) post_release(&p,at,30000);
    CHECK(p.faults==0 && p.status.phase[WB_GL_POST_MAINTENANCE].completed>=50);
    CHECK(s.uart.slice.slices>=50 && p.status.overruns==0);
}
static void admission_reasons(void)
{
    sim_t s; post_budget_t p; post_setup(&s,&p,0);
    post_advance(&p,47000); /* Equality remains DEFER, not a positive margin. */
    CHECK(wb_begin(&p.budget,WB_GL_POST)==WB_DEFER);
    CHECK(p.status.required_cycles==17000 && p.status.remaining_cycles==17000);
    CHECK(!post_inspect(&p).control_due);
    post_setup(&s,&p,0); post_advance(&p,46999);
    CHECK(wb_begin(&p.budget,WB_GL_POST)==WB_ALLOW && wb_end(&p.budget,WB_GL_POST));
    post_setup(&s,&p,0); post_advance(&p,1000); p.pending_tick=true;
    CHECK(wb_begin(&p.budget,WB_GL_POST)==WB_DEFER);
    CHECK(p.status.remaining_cycles>p.status.required_cycles);
    post_setup(&s,&p,0); post_advance(&p,64000);
    CHECK(post_inspect(&p).control_due && wb_begin(&p.budget,WB_GL_POST)==WB_DEFER);
    CHECK(p.faults==0);
}
static void post_prime(sim_t *s,post_budget_t *p)
{
    post_setup(s,p,0); p->post_tick=true;
    inject(s,hello(BRIDGE),0);
    for(unsigned i=0;i<4;++i) gl_poll(&s->link);
    CHECK(s->link.status.rx_hello==1 && s->link.post_pending);
    CHECK(s->uart.head==s->uart.tail && s->link.status.commit.attempts==0);
    CHECK(s->link.status.offers==0 && !s->sf.prepared);
    CHECK(p->status.phase[WB_GL_POST].waiting && p->status.required_cycles==17000);
    p->post_tick=false; safe(s);
}
static void idle_continuation(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p);
    uint32_t slices=s.uart.slice.slices;
    gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices && p.status.phase[WB_GL_POST].completed==1);
    CHECK(!s.link.post_pending && s.link.status.commit.attempts==1);
    CHECK(s.link.status.offers==1 && s.uart.pending_valid && s.io.starts==0);
    gl_poll(&s.link); /* Queued TX still receives normal UT service. */
    CHECK(s.io.starts==1 && s.link.status.starts==1);
    CHECK(p.faults==0); safe(&s);
}
static void stop_and_peripheral_pending(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p);
    uint32_t slices=s.uart.slice.slices;
    inject(&s,stop(),0); gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices+1u && s.link.post_pending);
    CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.status.commit.attempts==0);
    for(unsigned i=0;i<4 && s.uart.head!=s.uart.tail;++i) gl_poll(&s.link);
    CHECK(s.link.status.rx_stop==1 && sf_current(&s.sf)->command==PROTO_STOP);
    /* STOP restricts motion; M2 may still offer a non-motion PROBE afterward. */
    CHECK(s.sf.staged_count==0 && !sf_current(&s.sf)->commands.have_armed); safe(&s);
    post_prime(&s,&p); slices=s.uart.slice.slices; s.io.pending=true;
    gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices+1u && s.link.post_pending);
    CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.rx_backlog_active);
    CHECK(s.link.status.commit.attempts==0 && s.link.status.offers==0);
    CHECK(p.status.phase[WB_GL_POST].waiting); /* No timer refresh on progress. */
    s.io.pending=false; gl_poll(&s.link);
    CHECK(s.link.status.commit.attempts==1 && p.faults==0); safe(&s);
}
static void fault_and_generation(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p);
    uint32_t slices=s.uart.slice.slices;
    ut_error_isr(&s.uart,4); gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices+1u && s.uart.stats.recoveries==1);
    CHECK(!s.link.have_hello && !s.link.post_pending && s.link.status.offers==0);
    CHECK(s.link.status.recovery_sessions==1 && s.uart.stats.hal_errors==1); safe(&s);
    post_prime(&s,&p);
    ++s.uart.rx_generation; /* Defensive corruption, not a normal ISR action. */
    gl_poll(&s.link);
    CHECK(s.link.cancel.count[GL_CANCEL_GENERATION_MISMATCH]==1);
    CHECK(s.uart.fault && s.link.status.commit.attempts==0 && s.link.status.offers==0);
    CHECK(!s.link.post_pending); safe(&s);
}
static void tx_service_and_late_callback(void)
{
    for(unsigned timeout=0;timeout<2;++timeout) {
        sim_t s; post_budget_t p; post_prime(&s,&p);
        gl_poll(&s.link); CHECK(s.uart.pending_valid && s.io.starts==0);
        p.post_tick=true; gl_poll(&s.link); /* START, followed by POST DEFER. */
        CHECK(s.link.post_pending && s.uart.tx_state==UT_TX_ACTIVE && s.io.starts==1);
        uint64_t old_id=s.io.id; uint32_t slices=s.uart.slice.slices;
        p.post_tick=false;
        if (!timeout) {
            complete(&s,1); post_advance(&p,16000); gl_poll(&s.link);
            CHECK(s.link.status.completions==1 && s.uart.stats.recoveries==0);
        } else {
            /* Safety release8, UT service at10 catches the unchanged TX limit. */
            post_release(&p,8,32000);
            CHECK(s.uart.stats.recoveries==1 && s.uart.slice.active_timeouts==1);
            CHECK(!s.link.have_hello && s.link.status.offers==1);
            uint32_t stale=s.uart.stats.stale_callbacks;
            ut_tx_tc_isr(&s.uart,old_id,11);
            CHECK(s.uart.stats.stale_callbacks==stale+1u && s.link.status.completions==0);
        }
        CHECK(s.uart.slice.slices==slices+1u && !s.link.post_pending);
        CHECK(p.faults==0); safe(&s);
    }
}
static void irq_after_idle_observation(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p);
    uint32_t slices=s.uart.slice.slices;
    /* Existing fake lock injects an RX IRQ just AFTER idle's locked pending
     * sample. POST must inspect a fresh cut and must not prepare/offer. */
    s.io.dirty_next_pending=1; gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices && s.uart.head==30 && s.uart.tail==29);
    CHECK(s.link.status.commit.attempts==0 && s.link.status.offers==0);
    CHECK(!s.link.post_pending && s.link.rx_backlog_active);
    gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices+1u && s.link.status.last_ut==UT_POLL_YIELD);
    CHECK(s.link.status.commit.attempts==0 && p.faults==0); safe(&s);
}
static void starvation_remains_effective(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p); p.post_tick=true;
    post_release(&p,4,1000); CHECK(p.faults==0 && s.link.post_pending);
    post_release(&p,8,1000);
    CHECK(p.faults==1 && p.status.first_fault.phase==WB_GL_POST);
    CHECK(p.status.first_fault.reason==WB_STARVATION && p.status.disabled);
    CHECK(p.status.phase[WB_GL_POST].deferred_at==0 && p.status.first_fault.at_ms==8);
    CHECK(p.status.first_fault.elapsed_cycles==0 && p.status.overruns==0);
    CHECK((s.sf.active_faults&SF_FAULT_TIMEBASE)!=0 && sf_current(&s.sf)->grants.epoch==0);
    CHECK(!s.link.post_pending && s.link.status.offers==0); safe(&s);
}
static void maintenance_during_valid_tx(void)
{
    sim_t s; post_budget_t p; post_setup(&s,&p,0);
    inject(&s,hello(BRIDGE),0);
    for(unsigned i=0;i<4;++i) gl_poll(&s.link);
    CHECK(s.uart.pending_valid && !s.sf.batch_open && !s.sf.blocked);
    uint32_t closures=p.status.phase[WB_GL_POST].completed;
    p.costs[WB_GL_PRE]=12000; p.costs[WB_UT_SERVICE]=2000;
    p.costs[WB_UT_TAIL]=4000; p.costs[WB_GL_POST_MAINTENANCE]=12000;
    post_release(&p,0,30000); /* START2, maintenance DEFER3; no closure pending. */
    CHECK(s.uart.tx_state==UT_TX_ACTIVE && s.uart.started_at_ms==2);
    post_release(&p,4,30000); post_release(&p,8,30000);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].deferred==3);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].deferred_at==3);
    CHECK(s.io.now==11 && s.io.now-s.uart.started_at_ms==9);
    CHECK(p.faults==0 && !p.status.disabled && p.status.overruns==0);
    CHECK(!s.sf.batch_open && !s.sf.blocked && s.sf.staged_count==0);
    CHECK(p.status.phase[WB_GL_POST].completed==closures);
    CHECK(s.uart.slice.active_timeouts==0 && s.uart.stats.recoveries==0);
    /* Timely TC at TX age9 remains valid when history drains at12. */
    complete(&s,11); memset(p.costs,0,sizeof p.costs); post_release(&p,12,0);
    CHECK(s.link.status.completions==1 && p.status.phase[WB_GL_POST_MAINTENANCE].completed>0);
    CHECK(p.faults==0 && !p.status.phase[WB_GL_POST_MAINTENANCE].waiting); safe(&s);
    puts("TRACE maintenance wait3..11, TX age9<10: no Work fault; TC11 drained12; closure counters unchanged");
}
static void maintenance_to_closure(void)
{
    sim_t s; post_budget_t p; post_setup(&s,&p,0); p.post_tick=true;
    gl_poll(&s.link); post_release(&p,4,1000); post_release(&p,8,1000);
    CHECK(p.faults==0 && p.status.phase[WB_GL_POST_MAINTENANCE].waiting);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].deferred_at==0);
    CHECK(!p.status.phase[WB_GL_POST].waiting && !s.sf.batch_open && !s.sf.blocked);
    inject(&s,hello(BRIDGE),12); post_release(&p,12,0);
    for(unsigned i=0;i<3;++i) gl_poll(&s.link);
    CHECK(s.link.status.rx_hello==1 && p.status.phase[WB_GL_POST].waiting);
    CHECK(p.status.phase[WB_GL_POST].deferred_at==12 && p.faults==0);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].deferred_at==0);
    post_release(&p,16,1000); CHECK(p.faults==0);
    post_release(&p,20,1000);
    CHECK(p.faults==1 && p.status.first_fault.phase==WB_GL_POST);
    CHECK(p.status.first_fault.reason==WB_STARVATION && p.status.first_fault.at_ms==20);
    safe(&s);
    puts("TRACE maintenance since0 does not leak: closure starts12, faults20 (8ms), not12");
}
static void closure_to_maintenance(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p);
    gl_poll(&s.link); /* Real POST -> prepare -> gate -> finish closes batch. */
    CHECK(s.link.status.commit.accepted==1 && !s.sf.batch_open && !s.sf.blocked);
    CHECK(!p.status.phase[WB_GL_POST].waiting);
    uint32_t closure_runs=p.status.phase[WB_GL_POST].completed;
    p.post_tick=true; gl_poll(&s.link); /* START; independent maintenance wait. */
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].waiting);
    post_release(&p,4,1000); post_release(&p,8,1000);
    CHECK(p.faults==0 && !p.status.disabled);
    CHECK(p.status.phase[WB_GL_POST].completed==closure_runs);
    CHECK(!p.status.phase[WB_GL_POST].waiting && s.link.status.commit.accepted==1);
    safe(&s);
}
static void unfinished_close_stays_mandatory(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p); p.tick_phase=WB_GL_CLOSE;
    gl_poll(&s.link); /* POST ALLOW cannot retire the uncommitted M2 batch. */
    CHECK(s.sf.batch_open && s.link.status.commit.attempts==0);
    CHECK(p.status.phase[WB_GL_CLOSE].waiting && !s.link.post_pending);
    post_release(&p,4,1000); CHECK(p.faults==0 && s.sf.batch_open);
    post_release(&p,8,1000);
    CHECK(p.faults==1 && p.status.first_fault.phase==WB_GL_CLOSE);
    CHECK(p.status.first_fault.reason==WB_STARVATION && p.status.first_fault.at_ms==8);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].allowed==0 &&
        p.status.phase[WB_GL_POST_MAINTENANCE].deferred==0);
    CHECK(p.status.disabled && (s.sf.active_faults&SF_FAULT_TIMEBASE)!=0);
    CHECK(sf_current(&s.sf)->grants.epoch==0 && !s.sf.prepared); safe(&s);
}
static void close_prefix_liveness(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p); p.tick_phase=WB_GL_CLOSE;
    gl_poll(&s.link); /* Establish CLOSE DEFER without preparing any bank. */
    CHECK(p.status.phase[WB_GL_CLOSE].waiting && !s.sf.prepared);
    p.tick_phase=WB_NONE;
    p.costs[WB_GL_PRE]=12000; p.costs[WB_UT_SERVICE]=2000;
    p.costs[WB_UT_TAIL]=4000; p.costs[WB_GL_POST]=12000;
    p.costs[WB_GL_CLOSE]=8000;
    /* At entry age20000 CLOSE fits. Replaying PRE/UT/POST reaches50000,
     * where its unchanged25000 reservation does not fit. */
    uint32_t pre=p.status.phase[WB_GL_PRE].completed, slices=s.uart.slice.slices;
    post_release(&p,4,20000);
    CHECK(p.status.phase[WB_GL_CLOSE].completed==1);
    CHECK(p.status.phase[WB_GL_PRE].completed==pre && s.uart.slice.slices==slices);
    CHECK(s.link.status.commit.accepted==1 && !s.sf.prepared);
    CHECK(!p.status.phase[WB_GL_CLOSE].waiting && p.faults==0);
    safe(&s);
}
static void close_prime(sim_t *s,post_budget_t *p)
{
    post_prime(s,p); p->tick_phase=WB_GL_CLOSE; gl_poll(&s->link);
    CHECK(s->link.close_pending && p->status.phase[WB_GL_CLOSE].waiting);
    CHECK(!s->sf.prepared && s->link.status.commit.attempts==0);
    p->tick_phase=WB_NONE;
}
static void close_rx_and_irq(void)
{
    for(unsigned mode=0;mode<3;++mode) {
        sim_t s; post_budget_t p; close_prime(&s,&p);
        uint32_t slices=s.uart.slice.slices;
        if(mode==0) inject(&s,stop(),0);
        else if(mode==1) s.io.pending=true;
        else s.io.dirty_next_pending=1; /* IRQ after idle's sample. */
        gl_poll(&s.link);
        CHECK(s.link.status.commit.attempts==0 && s.link.status.offers==0);
        CHECK(!s.sf.prepared && s.link.close_pending);
        CHECK(s.uart.slice.slices==slices+(mode==2?0u:1u));
        if(mode==0) {
            for(unsigned i=0;i<4 && s.uart.head!=s.uart.tail;++i) gl_poll(&s.link);
            CHECK(s.link.status.rx_stop==1 && s.sf.staged_count==0);
        }
        else if(mode==1) s.io.pending=false;
        else { const uint8_t delimiter=0; bytes(&s,&delimiter,1,0); }
        for(unsigned i=0;i<3 && s.link.close_pending;++i) gl_poll(&s.link);
        CHECK(!s.link.close_pending && s.link.status.commit.accepted==1);
        CHECK(p.faults==0); safe(&s);
    }
}
static void close_fault_generation_recovery(void)
{
    for(unsigned mode=0;mode<5;++mode) {
        sim_t s; post_budget_t p; close_prime(&s,&p);
        if(mode==0) ut_error_isr(&s.uart,4);
        else if(mode==1) ++s.uart.rx_generation;
        else if(mode==2) ut_request_recovery(&s.uart,UT_FAULT_CANCEL);
        else if(mode==3) s.io.dirty_next_pending=4; /* Fault IRQ after idle sample. */
        else s.io.dirty_next_pending=7; /* Generation changes after idle sample. */
        gl_poll(&s.link);
        printf("TRACE CLOSE invalidation mode=%u attempts=%u accepted=%u offers=%u recoveries=%u\n",
            mode,s.link.status.commit.attempts,s.link.status.commit.accepted,s.link.status.offers,s.uart.stats.recoveries);
        CHECK(s.link.status.offers==0 && s.sf.staged_count==0);
        CHECK(!s.sf.prepared && (s.link.close_pending==(mode==3)));
        if(mode==0 || mode==2) {
            /* Normal path may close the NEW empty recovery batch. This is
             * fresh reconciliation, never a commit of pre-recovery data. */
            CHECK(s.link.status.commit.accepted==1);
            CHECK(s.uart.stats.recoveries==1 && s.link.status.recovery_sessions==1);
            CHECK(!s.link.have_hello && !p.status.phase[WB_GL_CLOSE].waiting);
        }
        else CHECK(s.link.status.commit.attempts==0);
        if(mode==1 || mode==4) CHECK(s.link.cancel.count[GL_CANCEL_GENERATION_MISMATCH]==1 && s.uart.fault);
        if(mode==3) {
            CHECK(s.uart.fault && !s.uart.ready);
            gl_poll(&s.link); /* Certified recovery retires the interrupted intent. */
            CHECK(!s.link.close_pending && s.uart.stats.recoveries==1 && !s.link.have_hello);
        }
        CHECK(p.faults==0); safe(&s);
    }
}
static void close_pending_tx_priority(void)
{
    sim_t s; post_budget_t p; close_prime(&s,&p);
    /* Use the existing single UT slot to model work queued before continuation.
     * No RX permission is inferred from this synthetic adapter-only ticket. */
    ut_ticket_t ticket; proto_packet_t packet=hello(BRIDGE);
    CHECK(ut_send(&s.uart,&packet,7,&ticket)==UT_OK);
    uint32_t slices=s.uart.slice.slices;
    gl_poll(&s.link);
    CHECK(s.io.starts==1 && s.uart.slice.slices==slices+1u);
    CHECK(!s.sf.prepared && p.faults==0); safe(&s);
}
static void either_closure_flag_is_required(void)
{
    for(unsigned blocked_only=0;blocked_only<2;++blocked_only) {
        sim_t s; post_budget_t p; post_setup(&s,&p,0); p.post_tick=true;
        /* Isolated main-owned M2 states test each OR branch, not hardware. */
        s.sf.batch_open=blocked_only==0; s.sf.blocked=blocked_only!=0;
        gl_poll(&s.link);
        CHECK(p.status.phase[WB_GL_POST].deferred==1 && p.status.phase[WB_GL_POST].waiting);
        CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].allowed==0 &&
            p.status.phase[WB_GL_POST_MAINTENANCE].deferred==0);
        CHECK(!s.sf.prepared && s.link.status.offers==0); safe(&s);
    }
}
static void closure_progress_retains_wait(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p); p.post_tick=true;
    const uint8_t partial[]={0,2,1}; bytes(&s,partial,sizeof partial,2);
    post_advance(&p,32000); gl_poll(&s.link); /* RX progress between Safety releases0/4. */
    CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.sf.batch_open && s.sf.blocked);
    CHECK(p.status.phase[WB_GL_POST].waiting && p.status.phase[WB_GL_POST].deferred_at==0);
    const uint8_t byte=1; bytes(&s,&byte,1,4); post_release(&p,4,0);
    CHECK(s.link.status.last_ut==UT_POLL_YIELD && p.status.phase[WB_GL_POST].deferred_at==0);
    CHECK(p.status.phase[WB_GL_POST].waiting && p.faults==0);
    const uint8_t delimiter=0; bytes(&s,&delimiter,1,8); post_release(&p,8,0);
    CHECK(p.faults==1 && p.status.first_fault.phase==WB_GL_POST);
    CHECK(p.status.first_fault.reason==WB_STARVATION && p.status.first_fault.at_ms==8);
    CHECK(s.uart.stats.rx_rejected==1 && s.link.status.backlog_events==0);
    CHECK(p.status.phase[WB_GL_POST_MAINTENANCE].deferred==0); safe(&s);
}
static void maintenance_elapsed_checks_remain(void)
{
    sim_t s; post_budget_t p; post_setup(&s,&p,0);
    CHECK(WB_GL_POST==13 && WB_GL_POST_MAINTENANCE==14 && p.status.version==2);
    CHECK(wb_begin(&p.budget,WB_GL_POST_MAINTENANCE)==WB_ALLOW);
    CHECK(p.status.required_cycles==17000 && p.status.phase[WB_GL_POST_MAINTENANCE].budget_cycles==12000);
    post_advance(&p,14000); CHECK(wb_end(&p.budget,WB_GL_POST_MAINTENANCE));
    CHECK(p.faults==0);
    CHECK(wb_begin(&p.budget,WB_GL_POST_MAINTENANCE)==WB_ALLOW);
    post_advance(&p,14001); CHECK(!wb_end(&p.budget,WB_GL_POST_MAINTENANCE));
    CHECK(p.faults==1 && p.status.first_fault.phase==WB_GL_POST_MAINTENANCE);
    CHECK(p.status.first_fault.reason==WB_UNIT_OVERRUN && p.status.overruns==1);
    CHECK((s.sf.active_faults&SF_FAULT_TIMEBASE)!=0 && sf_current(&s.sf)->grants.epoch==0);
    safe(&s);
}
static void v2_rx_slices(void)
{
    sim_t s; post_budget_t p; close_prime(&s,&p);
    uint32_t since=p.status.phase[WB_GL_CLOSE].deferred_at;
    uint32_t post=p.status.phase[WB_GL_POST].completed;
    inject(&s,hello(BRIDGE),0); p.post_tick=true;
    gl_poll(&s.link); /* Still needs RX slices; no permission to close. */
    CHECK(s.link.close_pending && s.uart.head!=s.uart.tail);
    CHECK(p.status.phase[WB_GL_CLOSE].waiting && p.status.phase[WB_GL_CLOSE].deferred_at==since);
    for(unsigned i=0;i<4 && s.uart.head!=s.uart.tail;++i) gl_poll(&s.link);
    CHECK(s.link.status.rx_hello==2 && s.link.status.commit.accepted==1);
    CHECK(p.status.phase[WB_GL_POST].completed==post); /* Bypass optional repeated prefix, not admission. */
    CHECK(!s.link.close_pending && !p.status.phase[WB_GL_CLOSE].waiting);
    CHECK(p.faults==0); safe(&s);
}
static void v2_pre_defer(void)
{
    sim_t s; post_budget_t p; close_prime(&s,&p);
    const uint8_t delimiter=0; bytes(&s,&delimiter,1,0);
    p.tick_phase=WB_GL_PRE; gl_poll(&s.link);
    CHECK(s.link.close_pending && s.uart.head!=s.uart.tail);
    CHECK(p.status.phase[WB_GL_CLOSE].waiting && p.status.phase[WB_GL_CLOSE].deferred_at==0);
    CHECK(s.link.status.commit.attempts==0);
    p.tick_phase=WB_NONE; p.post_tick=true; gl_poll(&s.link);
    CHECK(s.link.status.commit.accepted==1 && !s.link.close_pending && p.faults==0); safe(&s);
}
static void v2_terminal_service(void)
{
    sim_t s; post_budget_t p; close_prime(&s,&p);
    ut_ticket_t ticket; proto_packet_t packet=hello(BRIDGE);
    CHECK(ut_send(&s.uart,&packet,7,&ticket)==UT_OK);
    p.tick_phase=WB_GL_CLOSE; gl_poll(&s.link);
    CHECK(s.uart.tx_state==UT_TX_ACTIVE && s.link.close_pending);
    complete(&s,1); post_advance(&p,16000); gl_safety_tick(&s.link,0);
    CHECK(s.uart.tx_state==UT_TX_TERMINAL && s.uart.event_head==s.uart.event_tail);
    uint32_t slices=s.uart.slice.slices;
    p.tick_phase=WB_NONE; p.post_tick=true; gl_poll(&s.link);
    CHECK(s.uart.slice.slices==slices+1 && s.uart.tx_state==UT_TX_IDLE);
    CHECK(s.link.status.commit.accepted==1 && !s.link.close_pending && p.faults==0); safe(&s);
}
static void v2_delayed_retry_17ms(void)
{
    sim_t s; post_budget_t p; post_setup(&s,&p,2728); p.post_tick=true;
    inject(&s,hello(BRIDGE),2728);
    for(unsigned i=0;i<4;++i) gl_poll(&s.link);
    CHECK(s.link.post_pending);
    p.post_tick=false; p.tick_phase=WB_GL_CLOSE; gl_poll(&s.link);
    CHECK(s.link.close_pending && p.status.phase[WB_GL_CLOSE].deferred_at==2728);
    /* No CLOSE call until2745: threshold is checked on retry, not a timer ISR. */
    p.tick_phase=WB_NONE;
    post_release(&p,2743,44411); /* 2ms into this dispatch sample => HAL2745. */
    CHECK(p.status.first_fault.phase==WB_GL_CLOSE && p.status.first_fault.reason==WB_STARVATION);
    CHECK(p.status.first_fault.at_ms==2745 && p.status.disabled && p.faults==1);
    CHECK(p.status.phase[WB_GL_CLOSE].deferred_at==2728 && sf_current(&s.sf)->grants.epoch==0);
    printf("TRACE delayed CLOSE: since=%u detected=%u age_cycles=%u reason=%u disabled=%u\n",
        p.status.phase[WB_GL_CLOSE].deferred_at,p.status.first_fault.at_ms,
        p.status.first_fault.safety_age_cycles,p.status.first_fault.reason,p.status.disabled);
    safe(&s);
}
static void v2_gate_retry(void)
{
    sim_t s; post_budget_t p; close_prime(&s,&p);
    s.io.clock_state=UT_CLOCK_RETRY; p.post_tick=true;
    gl_poll(&s.link);
    CHECK(s.link.close_pending && s.link.status.commit.attempts==1 && s.link.status.commit.accepted==0);
    CHECK(s.link.status.commit.reason==RC_CLOCK_RETRY && !s.sf.prepared && !s.link.status.offers);
    uint32_t post=p.status.phase[WB_GL_POST].completed;
    s.io.clock_state=UT_CLOCK_VALID; gl_poll(&s.link);
    CHECK(s.link.status.commit.accepted==1 && !s.link.close_pending);
    CHECK(p.status.phase[WB_GL_POST].completed==post && !s.sf.prepared && p.faults==0);
    safe(&s);
}
static void post_intent_lifecycle(void)
{
    sim_t s; post_budget_t p; post_prime(&s,&p);
    uint32_t since=p.status.phase[WB_GL_POST].deferred_at;
    inject(&s,hello(BRIDGE),0); p.tick_phase=WB_GL_PRE;
    gl_poll(&s.link);
    CHECK(s.link.post_pending && p.status.phase[WB_GL_POST].waiting);
    CHECK(p.status.phase[WB_GL_POST].deferred_at==since && !s.sf.prepared);
    p.tick_phase=WB_NONE;
    for(unsigned i=0;i<3;++i) {
        gl_poll(&s.link);
        CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.post_pending);
        CHECK(p.status.phase[WB_GL_POST].deferred_at==since);
    }
    gl_poll(&s.link);
    CHECK(s.link.status.commit.accepted==1 && !s.link.post_pending);
    CHECK(!p.status.phase[WB_GL_POST].waiting && !s.sf.prepared); safe(&s);
    /* Real recovery invalidates the hint, but must not retire waiting merely
     * by certificate. Delay the NEW POST to observe the preserved origin. */
    post_prime(&s,&p); since=p.status.phase[WB_GL_POST].deferred_at;
    ut_error_isr(&s.uart,4); p.post_tick=true; gl_poll(&s.link);
    CHECK(s.uart.stats.recoveries==1 && p.status.phase[WB_GL_POST].waiting);
    /* POST deferred before health could reconcile the certificate. Runtime's
     * next scheduled Safety service also performs that reconciliation. */
    post_advance(&p,64000); p.origin=p.cycles;
    gl_safety_tick(&s.link,0);
    printf("TRACE POST recovery certificate: recoveries=%u sessions=%u ut=%u faults=%u phase=%u reason=%u\n",
        s.uart.stats.recoveries,s.link.status.recovery_sessions,(unsigned)s.link.status.last_ut,
        p.faults,p.status.first_fault.phase,p.status.first_fault.reason);
    CHECK(s.uart.stats.recoveries==1 && s.link.status.recovery_sessions==1);
    CHECK(!s.link.post_pending);
    CHECK(p.status.phase[WB_GL_POST].waiting && p.status.phase[WB_GL_POST].deferred_at==since);
    CHECK(s.link.status.offers==0 && s.sf.staged_count==0 && !s.sf.prepared); safe(&s);
}
int main(int argc,char **argv)
{
    if(argc==2 && strcmp(argv[1],"--post-intent")==0) {
        post_intent_lifecycle(); puts("PASS POST intention lifecycle"); return 0;
    }
    if(argc==2) {
        if(strcmp(argv[1],"--v2-rx")==0) v2_rx_slices();
        else if(strcmp(argv[1],"--v2-pre")==0) v2_pre_defer();
        else if(strcmp(argv[1],"--v2-tx")==0) v2_terminal_service();
        else if(strcmp(argv[1],"--v2-delay")==0) v2_delayed_retry_17ms();
        else CHECK(false);
#if STM32_PREFAULT_TRACE
        CHECK(g_prefault_trace.enabled && g_prefault_trace.samples!=0);
#endif
        puts("PASS selected CLOSE V2 regression"); return 0;
    }
    run("deferred GL_POST gets an early opportunity instead of replaying PRE+UT",prefix_liveness);
    run("unchanged17000 reservation, exact boundary, control due and pending tick",admission_reasons);
    run("idle continuation closes HELLO batch through existing atomic gate",idle_continuation);
    run("new STOP and peripheral pending receive normal UT priority",stop_and_peripheral_pending);
    run("HAL fault and generation change invalidate the old continuation",fault_and_generation);
    run("active/terminal TX receives UT service; timeout and late callback stay effective",tx_service_and_late_callback);
    run("IRQ after idle snapshot cannot prepare, commit or offer",irq_after_idle_observation);
    run("unavoidable pending-tick starvation still faults at8ms and invalidates epoch",starvation_remains_effective);
    run("maintenance DEFER8ms with valid TX9ms does not fault",maintenance_during_valid_tx);
    run("maintenance-to-closure starts an independent8ms wait",maintenance_to_closure);
    run("closed transaction can enter maintenance without a stale closure wait",closure_to_maintenance);
    run("POST ALLOW cannot relabel an unfinished CLOSE as maintenance",unfinished_close_stays_mandatory);
    run("deferred CLOSE gets the fresh window before repeating PRE/UT/POST",close_prefix_liveness);
    run("pending CLOSE yields to new STOP/RXNE and IRQ after idle observation",close_rx_and_irq);
    run("pending CLOSE revalidates errors, recovery and generation",close_fault_generation_recovery);
    run("pending CLOSE never bypasses queued transport TX service",close_pending_tx_priority);
    run("either batch_open or blocked requires closure POST",either_closure_flag_is_required);
    run("partial RX, byte progress, malformed delimiter and YIELD cannot refresh closure wait",closure_progress_retains_wait);
    run("maintenance keeps reservation/quota/IRQ checks and TIMEBASE overrun latch",maintenance_elapsed_checks_remain);
    run("V2 retains CLOSE through new RX slices and bypasses repeated POST",v2_rx_slices);
    run("V2 retains CLOSE through GL_PRE DEFER",v2_pre_defer);
    run("V2 gives CLOSE priority after mandatory terminal TX service",v2_terminal_service);
    run("V2 keeps delayed-retry starvation fail-closed",v2_delayed_retry_17ms);
    run("V2 rebuilds a fresh trial after atomic clock RETRY",v2_gate_retry);
    run("POST intention survives PRE/RX YIELD, clears on closure; recovery retains WB origin",post_intent_lifecycle);
    printf("RESULT: %u GL_POST scheduling tests passed, 0 failed, %u checks (trace=%u, synthetic costs, NOT WCET)\n",
        tests,checks,(unsigned)STM32_RX_BACKLOG_TRACE);
    return 0;
}

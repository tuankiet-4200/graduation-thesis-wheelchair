#include "work_budget.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned tests,checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
typedef struct {
    uint32_t now,origin,ms,faults,clock_faults;
    bool valid,allowed,pending;
    wb_reason_t reason;
} fake_t;
typedef struct { work_budget_t b; wb_status_t s; fake_t f; } sim_t;
static rt_time_check_t inspect(void *p)
{
    fake_t *f=p; uint32_t age=f->now-f->origin;
    return (rt_time_check_t){.at={f->ms+age/16000u,f->now,f->valid,false},
        .available=true,.fault_bits=f->clock_faults,.safety_age_ms=age/16000u,
        .safety_age_cycles=age,.period_cycles=64000,.deadline_cycles=80000,
        .control_due=age/16000u>=4u || f->pending};
}
static bool context_valid(void *p) { return ((fake_t *)p)->allowed; }
static void fault(void *p, wb_reason_t why, wb_phase_t phase)
{ fake_t *f=p; CHECK(phase>WB_NONE && phase<WB_PHASES); ++f->faults; f->reason=why; }
static void setup(sim_t *s, bool experimental)
{
    memset(s,0,sizeof *s); s->f.valid=s->f.allowed=true;
    wb_port_t p={&s->f,inspect,context_valid,fault};
    CHECK(wb_init(&s->b,p,&s->s,experimental));
    for (unsigned i=1;i<WB_PHASES;++i) s->b.policy[i]=(wb_policy_t){2000,WB_ENGINEERING};
    s->b.exit_cycles=100; s->b.dispatch_cycles=100;
    s->b.irq_cycles=100; s->b.sampling_cycles=100;
    s->b.control_cycles=500; s->b.defer_limit_ms=8;
}
static void boundaries(void)
{
    sim_t s; setup(&s,true);
    s.f.now=61600; /* age + unit2000 + four disjoint margins400 = 64000 */
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_DEFER);
    CHECK(s.s.required_cycles==2400 && s.s.remaining_cycles==2400);
    s.f.now=61599;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_ALLOW && wb_end(&s.b,WB_RX_BYTE));
    CHECK(s.f.faults==0 && s.s.phase[WB_RX_BYTE].kind==WB_ENGINEERING);
    setup(&s,true); s.b.policy[WB_RX_FRAME].unit_cycles=23735;
    s.f.now=62400; /* 3.9ms, only1600 cycles remain. No unit executes. */
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_DEFER && s.b.active==WB_NONE);
    CHECK(s.s.phase[WB_RX_FRAME].completed==0);
    s.f.now=64000; CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_DEFER); /* control due */
    s.f.origin=s.f.now; s.f.ms=4;
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_ALLOW);
    s.f.now+=23735;
    CHECK(wb_end(&s.b,WB_RX_FRAME) && s.s.phase[WB_RX_FRAME].max_cycles==23735);
}
static void provenance(void)
{
    sim_t s; setup(&s,false);
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT && s.f.reason==WB_UNSCHEDULABLE);
    CHECK(s.s.disabled && s.s.first_fault.kind==WB_ENGINEERING);
    setup(&s,true); s.b.policy[WB_RX_BYTE].kind=WB_UNAVAILABLE;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT);
    setup(&s,true); s.b.policy[WB_RX_BYTE].kind=(wb_kind_t)-1;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT);
    setup(&s,false); s.b.policy[WB_RX_BYTE].kind=WB_VERIFIED; /* synthetic attestation */
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_ALLOW && wb_end(&s.b,WB_RX_BYTE));
    setup(&s,true); s.b.policy[WB_RX_BYTE].unit_cycles=UINT32_MAX;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT && s.s.unschedulable==1);
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT && s.f.faults==1); /* no retry storm */
}
static void overrun_and_snapshot(void)
{
    sim_t s; setup(&s,true);
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_ALLOW);
    s.f.now=2100; CHECK(wb_end(&s.b,WB_RX_FRAME)); /* includes IRQ allowance ONCE */
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_ALLOW);
    s.f.now+=2101; CHECK(!wb_end(&s.b,WB_RX_FRAME));
    CHECK(s.f.reason==WB_UNIT_OVERRUN && s.s.first_fault.elapsed_cycles==2101);
    CHECK(s.s.first_fault.start_cycles==2100 && s.s.first_fault.kind==WB_ENGINEERING);
    wb_fault_snapshot_t first=s.s.first_fault;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_ALLOW);
    s.f.now+=2101; CHECK(!wb_end(&s.b,WB_RX_BYTE));
    CHECK(memcmp(&first,&s.s.first_fault,sizeof first)==0 && s.s.overruns==2);
    CHECK(s.s.active==0 && (s.s.publish_seq&1u)==0);
}
static void clock_context_and_pending(void)
{
    sim_t s; setup(&s,true); s.f.allowed=false;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT && s.s.allowed==0 && s.f.faults==0);
    s.f.allowed=true; s.f.pending=true;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_DEFER);
    s.f.pending=false; s.f.clock_faults=RT_TIME_INVALID;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT && s.f.reason==WB_CLOCK);
    setup(&s,true); s.f.now=80001;
    CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_FAULT && s.f.reason==WB_INTERVAL);
    setup(&s,true); CHECK(wb_begin(&s.b,WB_RX_BYTE)==WB_ALLOW);
    CHECK(wb_begin(&s.b,WB_GL_TX)==WB_FAULT && s.f.reason==WB_CONTEXT && s.s.disabled);
}
static void starvation_and_recovery(void)
{
    sim_t s; setup(&s,true); s.f.now=62400;
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_DEFER);
    uint32_t since=s.s.phase[WB_RX_FRAME].deferred_at;
    s.f.ms=4; s.f.origin=64000; s.f.now=126400;
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_DEFER && s.s.phase[WB_RX_FRAME].deferred_at==since);
    s.f.ms=8; s.f.origin=128000; s.f.now=190400;
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_FAULT && s.f.reason==WB_STARVATION);
    setup(&s,true); CHECK(wb_begin(&s.b,WB_RECOVERY)==WB_ALLOW);
    s.f.now=2101; CHECK(!wb_end(&s.b,WB_RECOVERY) && s.s.disabled);
    unsigned calls=s.f.faults;
    for (unsigned i=0;i<100;++i) CHECK(wb_begin(&s.b,WB_RECOVERY)==WB_FAULT);
    CHECK(s.f.faults==calls); /* no synchronous abort/reinit loop */
}
static void synthetic_load_and_wrap(void)
{
    sim_t s; setup(&s,true); s.b.policy[WB_RX_FRAME].unit_cycles=23735;
    s.b.control_cycles=4000;
    s.f.origin=s.f.now=UINT32_MAX-10000u; s.f.ms=UINT32_MAX-2u;
    unsigned units=0,runs=0; uint32_t max_interval=0;
    for (unsigned i=0;i<3000;++i) {
        rt_time_check_t c=inspect(&s.f);
        if (c.control_due) {
            CHECK(c.safety_age_cycles>=64000 && c.safety_age_cycles<80000);
            if (c.safety_age_cycles>max_interval) max_interval=c.safety_age_cycles;
            s.f.ms=c.at.ms; s.f.origin=s.f.now; s.f.now+=4000; ++runs;
        }
        wb_result_t r=wb_begin(&s.b,WB_RX_FRAME);
        if (r==WB_ALLOW) { s.f.now+=23735; CHECK(wb_end(&s.b,WB_RX_FRAME)); ++units; }
        else { CHECK(r==WB_DEFER); s.f.now+=1000; }
    }
    CHECK(units>100 && runs>100 && s.s.deferred>0 && s.f.faults==0 && max_interval<80000);
    printf("TRACE synthetic UART1.48ms, control0.25ms: units=%u services=%u max_interval=%u cycles; NOT ARM timing\n",units,runs,max_interval);
}
static void optional_and_retired_waits(void)
{
    sim_t s; setup(&s,true); s.f.now=62400;
    CHECK(wb_begin(&s.b,WB_MAIN_AUX)==WB_DEFER);
    s.f.ms=8; s.f.origin=128000; s.f.now=190400;
    CHECK(wb_begin(&s.b,WB_MAIN_AUX)==WB_DEFER && s.f.faults==0);
    s.f.origin=s.f.now; s.f.ms=11;
    CHECK(wb_begin(&s.b,WB_MAIN_AUX)==WB_ALLOW && wb_end(&s.b,WB_MAIN_AUX));
    setup(&s,true); s.f.now=62400;
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_DEFER);
    s.f.origin=s.f.now=64000; s.f.ms=4;
    CHECK(wb_begin(&s.b,WB_RECOVERY)==WB_ALLOW && wb_end(&s.b,WB_RECOVERY));
    CHECK(!s.s.phase[WB_RX_FRAME].waiting);
    s.f.ms=8; s.f.origin=128000; s.f.now=190400;
    CHECK(wb_begin(&s.b,WB_RX_FRAME)==WB_DEFER && s.f.faults==0);
}
static void run(const char *name,void (*fn)(void)) { fn(); ++tests; printf("PASS %s\n",name); }
int main(void)
{
    run("whole-cost admission/exact boundary/age3.9ms plus UART1.48ms",boundaries);
    run("engineering/verified/unavailable provenance, overflow and terminal rejection",provenance);
    run("elapsed IRQ counted once; first overrun immutable",overrun_and_snapshot);
    run("main context, pending tick, clock and nested rejection",clock_context_and_pending);
    run("absolute defer limit and no recovery-overrun retry storm",starvation_and_recovery);
    run("continuous synthetic UART fairness, cadence4/max5 and HAL/DWT wrap",synthetic_load_and_wrap);
    run("optional diagnostics skip; old stream budget waits retire during recovery",optional_and_retired_waits);
    printf("RESULT: %u budget tests passed, 0 failed, %u checks (synthetic costs, NOT WCET)\n",tests,checks);
    return 0;
}

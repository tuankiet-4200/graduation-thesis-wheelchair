#include "runtime_foundation.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Synthetic work costs, never target WCET measurements or a target policy. */
static unsigned checks, tests;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
typedef struct { rt_clock_t time; uint32_t reads; bool busy; } fake_t;
static rt_clock_t clock_read(void *p) { return ((fake_t *)p)->time; }
static rt_io_t rng_init(void *p) { (void)p; return RT_IO_OK; }
static rt_io_t rng_word(void *p, uint32_t *word)
{
    static const uint32_t words[]={0xaabbccddu,0x11223344u,0x88776655u};
    fake_t *f=p;
    if (f->busy) return RT_IO_BUSY;
    CHECK(f->reads<3); *word=words[f->reads++]; return RT_IO_OK;
}
static void rng_stop(void *p) { (void)p; }
static void setup(runtime_foundation_t *r, fake_t *f)
{
    *r=(runtime_foundation_t){0}; *f=(fake_t){.time={0,0,true,false}};
    stm32_app_init(0);
    rt_port_t p={f,clock_read,rng_init,rng_word,rng_stop};
    CHECK(rt_start(r,&p,rt_default_config()));
    CHECK(r->config.period_ms==4 && r->config.max_safety_interval_ms==5);
}
static void at(fake_t *f, uint32_t ms, uint32_t cycles) { f->time.ms=ms; f->time.cycles=cycles; }
static void seeded(runtime_foundation_t *r, fake_t *f)
{
    setup(r,f);
    for (uint32_t ms=1;ms<=3;++ms) { at(f,ms,ms*16000u); rt_poll(r); }
    CHECK(r->status.epoch_result==RT_OK && r->status.active_epoch!=0 && f->reads==3);
}
static rt_work_bound_t bound(void)
{
    return (rt_work_bound_t){.unit_cycles=23735,.exit_cycles=1000,.dispatch_cycles=100,
        .irq_margin_cycles=500,.control_cycles=4000,.verified=true};
}
static void safe(void)
{
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
}
static void checkpoint_cadence(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f);
    uint32_t steps=g_stm32_app_status.steps;
    for (uint32_t cycles=48000;cycles<64000;cycles+=100) {
        at(&f,cycles/16000u,cycles);
        rt_time_check_t c=rt_checkpoint(&r);
        CHECK(c.available && !c.control_due && c.fault_bits==0);
    }
    CHECK(r.status.safety_runs==0 && g_stm32_app_status.steps==steps && f.reads==3);
    CHECK(r.last_safety_tick==0 && r.last_safety_cycles==0);
    at(&f,4,64000);
    CHECK(rt_checkpoint(&r).control_due);
    CHECK(r.status.safety_runs==0 && g_stm32_app_status.steps==steps);
    rt_poll(&r);
    CHECK(r.status.safety_runs==1 && r.last_safety_tick==4);
    for (unsigned i=0;i<10;++i) { CHECK(!rt_checkpoint(&r).control_due); rt_poll(&r); }
    CHECK(r.status.safety_runs==1 && g_stm32_app_status.steps==steps+1u);
    safe();
}
static void exact_admission(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f);
    rt_work_bound_t b={.unit_cycles=2000,.exit_cycles=100,.dispatch_cycles=100,
        .irq_margin_cycles=100,.control_cycles=500,.verified=true};
    at(&f,3,61700); /* Remaining2300 = full requested2300: DEFER. */
    runtime_foundation_t before=r;
    rt_admission_t a=rt_admit(&r,b);
    CHECK(a.result==RT_ADMIT_DEFER && a.required_cycles==2300 && a.remaining_cycles==2300);
    CHECK(memcmp(&r,&before,sizeof r)==0);
    at(&f,3,61699); CHECK(rt_admit(&r,b).result==RT_ADMIT_ALLOW);
    b.verified=false; CHECK(rt_admit(&r,b).result==RT_ADMIT_UNSCHEDULABLE);
    b.verified=true; b.unit_cycles=UINT32_MAX; b.exit_cycles=UINT32_MAX;
    CHECK(rt_admit(&r,b).result==RT_ADMIT_UNSCHEDULABLE);
    b=bound(); b.control_cycles=80000;
    CHECK(rt_admit(&r,b).result==RT_ADMIT_UNSCHEDULABLE);
    b=bound(); b.unit_cycles=0; CHECK(rt_admit(&r,b).result==RT_ADMIT_UNSCHEDULABLE);
    b=bound(); at(&f,3,64000); a=rt_admit(&r,b);
    CHECK(a.result==RT_ADMIT_DEFER && a.remaining_cycles==0);
    at(&f,4,64000); CHECK(rt_admit(&r,b).result==RT_ADMIT_CONTROL_DUE);
}
static void observed_uart_case(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f);
    at(&f,3,62400);
    rt_admission_t a=rt_admit(&r,bound());
    CHECK(a.result==RT_ADMIT_DEFER && a.remaining_cycles==1600 && a.required_cycles==25335);
    CHECK(r.last_safety_tick==0 && r.status.safety_runs==0 && f.reads==3);
    /* Driver receives DEFER, does NOT execute the 23735-cycle work. */
    at(&f,4,64000); CHECK(rt_checkpoint(&r).control_due); rt_poll(&r);
    at(&f,4,68000); a=rt_admit(&r,bound());
    CHECK(a.result==RT_ADMIT_ALLOW && a.remaining_cycles==60000);
    CHECK(r.status.safety_runs==1 && r.status.time_faults==0);
    puts("TRACE synthetic age3.9ms + UART23735 + exit/dispatch/IRQ1600: DEFER; control at4ms then ALLOW; no worker is integrated");
}
static void wrap(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f);
    /* A fresh independent context whose origin straddles both clocks. */
    r=(runtime_foundation_t){0}; f.busy=true;
    at(&f,UINT32_MAX-2u,UINT32_MAX-20000u);
    rt_port_t p={&f,clock_read,rng_init,rng_word,rng_stop};
    CHECK(rt_start(&r,&p,rt_default_config()));
    uint32_t origin_ms=f.time.ms, origin_cycles=f.time.cycles;
    at(&f,origin_ms+3u,origin_cycles+48000u);
    rt_work_bound_t b={.unit_cycles=1000,.exit_cycles=100,.dispatch_cycles=100,
        .irq_margin_cycles=100,.control_cycles=500,.verified=true};
    rt_admission_t a=rt_admit(&r,b);
    CHECK(a.result==RT_ADMIT_ALLOW && a.time.safety_age_ms==3 && a.time.safety_age_cycles==48000);
    at(&f,origin_ms+4u,origin_cycles+64000u);
    CHECK(rt_checkpoint(&r).control_due); rt_poll(&r);
    CHECK(r.status.safety_runs==1 && r.status.time_faults==0);
}
static void fault_once(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f); at(&f,6,96000);
    CHECK(rt_admit(&r,bound()).result==RT_ADMIT_FAULT);
    CHECK(r.status.active_epoch!=0); /* Admission is pure. */
    CHECK((rt_checkpoint(&r).fault_bits&RT_TIME_DEADLINE)!=0);
    CHECK(r.status.time_faults==RT_TIME_DEADLINE && r.status.active_epoch==0);
    CHECK(r.status.missed_deadlines==1 && r.status.max_safety_ms==6 && r.status.safety_runs==0);
    CHECK(r.checkpoints.first_deadline_from_checkpoint==1);
    rt_deadline_snapshot_t first=r.status.first_deadline;
    uint32_t steps=g_stm32_app_status.steps;
    for (unsigned i=0;i<20;++i) (void)rt_checkpoint(&r);
    CHECK(r.checkpoints.fault_notifications==1 && g_stm32_app_status.steps==steps);
    CHECK(r.status.missed_deadlines==1 && r.last_safety_tick==0);
    rt_poll(&r); CHECK(r.status.missed_deadlines==1 && r.status.safety_runs==1);
    at(&f,12,192000); (void)rt_checkpoint(&r);
    CHECK(r.status.missed_deadlines==2 && r.checkpoints.fault_notifications==1);
    CHECK(memcmp(&first,&r.status.first_deadline,sizeof first)==0);
    safe();
}
static void historical_fault(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f);
    at(&f,6,96000); (void)rt_checkpoint(&r); rt_poll(&r);
    at(&f,7,112000);
    uint32_t steps=g_stm32_app_status.steps;
    CHECK(rt_admit(&r,bound()).result==RT_ADMIT_ALLOW);
    CHECK(r.status.time_faults==RT_TIME_DEADLINE && r.status.active_epoch==0);
    CHECK(g_stm32_app_status.steps==steps); safe();
}
static void invalid_clock(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f);
    f.time.valid=false; CHECK(rt_admit(&r,bound()).result==RT_ADMIT_FAULT);
    f.time.valid=true; at(&f,2,32000);
    CHECK((rt_inspect_time(&r).fault_bits&RT_TIME_REGRESSION)!=0);
    seeded(&r,&f); at(&f,3,208000);
    CHECK((rt_inspect_time(&r).fault_bits&RT_TIME_DRIFT)!=0);
    runtime_foundation_t zero={0};
    CHECK(!rt_inspect_time(&zero).available && rt_admit(&zero,bound()).result==RT_ADMIT_FAULT);
    CHECK(!rt_checkpoint(NULL).available);
}
static void delayed_dispatch_observation(void)
{
    runtime_foundation_t r; fake_t f; seeded(&r,&f);
    at(&f,5,80001); /* Dispatch late despite cadence4; HAL-ms policy is NOT a DWT guarantee. */
    rt_time_check_t c=rt_checkpoint(&r);
    CHECK(c.control_due && c.fault_bits==0 && c.deadline_cycles==80000);
    CHECK(c.safety_age_cycles==80001 && r.status.safety_runs==0);
    rt_poll(&r);
    CHECK(r.last_safety_cycles==80001 && r.status.safety_runs==1 && r.status.max_safety_ms==5);
    CHECK(r.status.time_faults==0); /* Existing HAL guard is preserved. */
    puts("OBSERVATION: cadence4 still permits late dispatch; HAL5ms is not an actual <=5ms proof");
}
static void run(const char *name, void (*fn)(void)) { fn(); ++tests; printf("PASS admission %s\n",name); }
int main(void)
{
    run("checkpoint does not dispatch or seed; control cadence4ms, maximum5ms",checkpoint_cadence);
    run("whole cost, exact boundary, overflow and unverified fail-closed",exact_admission);
    run("age3.9ms plus recorded UART cost",observed_uart_case);
    run("HAL/DWT wrap",wrap);
    run("fault before timestamp; one missed gap; immutable snapshot",fault_once);
    run("bounded maintenance allowed with historical TIMEBASE still latched",historical_fault);
    run("invalid clock, regression, drift and unavailable context",invalid_clock);
    run("cadence4 is not a physical5ms guarantee",delayed_dispatch_observation);
    printf("RESULT: %u admission/checkpoint tests passed, 0 failed, %u checks (synthetic costs, NOT target WCET)\n",tests,checks);
    return 0;
}

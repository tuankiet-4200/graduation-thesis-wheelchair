#include "runtime_foundation.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned tests, checks;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
typedef struct {
    rt_clock_t time;
    rt_io_t init, read;
    uint32_t words[3], init_calls, read_calls, stop_calls;
    uint32_t read_delay_ms, expect_runs;
    runtime_foundation_t *owner;
    uint32_t service_delay_ms, seen_runs;
} fake_t;
static rt_clock_t clock_read(void *p)
{
    fake_t *f=p;
    if (f->owner!=NULL && f->owner->status.safety_runs!=f->seen_runs) {
        f->seen_runs=f->owner->status.safety_runs;
        f->time.ms+=f->service_delay_ms;
        f->time.cycles+=f->service_delay_ms*16000u;
    }
    return f->time;
}
static rt_io_t rng_init(void *p) { fake_t *f=p; ++f->init_calls; return f->init; }
static rt_io_t rng_read(void *p,uint32_t *word)
{
    fake_t *f=p; uint32_t index=f->read_calls++;
    if (f->owner!=NULL) CHECK(f->owner->status.safety_runs==f->expect_runs);
    f->time.ms+=f->read_delay_ms;
    f->time.cycles+=f->read_delay_ms*16000u;
    if(f->read==RT_IO_OK) { CHECK(index<3); *word=f->words[index]; }
    return f->read;
}
static void rng_stop(void *p) { ++((fake_t *)p)->stop_calls; }
static rt_port_t port(fake_t *f) { return (rt_port_t){f,clock_read,rng_init,rng_read,rng_stop}; }
static void safe(void)
{
    CHECK(g_stm32_app_status.state==SF_FAULT_LATCHED);
    CHECK((g_stm32_app_status.active_faults & SF_FAULT_TRANSPORT)!=0);
    CHECK(g_stm32_app_status.armed==0 && g_stm32_app_status.reserved_grants==0);
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
    CHECK(!stm32_app_uart_tests_allowed());
}
static void setup(runtime_foundation_t *r,fake_t *f)
{
    memset(r,0,sizeof *r);
    *f=(fake_t){.time={0,0,true,false},.words={0xaabbccddu,0x11223344u,0x88776655u}};
    stm32_app_init(0); CHECK(stm32_app_uart_tests_allowed());
}
static bool start(runtime_foundation_t *r,fake_t *f) { rt_port_t p=port(f); return rt_start(r,&p,rt_default_config()); }
static void advance(runtime_foundation_t *r,fake_t *f,uint32_t ms)
{
    f->time.ms+=ms; f->time.cycles+=ms*16000u; rt_poll(r); safe();
}
static void seed_ready(runtime_foundation_t *r,fake_t *f)
{
    CHECK(start(r,f));
    for(unsigned i=0;i<3;++i) advance(r,f,1);
    CHECK(r->status.rng_init==RT_OK && r->status.epoch_result==RT_OK);
    CHECK(r->status.seed_material==UINT64_C(0x8877665511223344));
    /* M2 latching transport revokes the initial epoch once. No fabricated ACK. */
    CHECK(r->status.active_epoch==UINT64_C(0x8877665511223345));
    CHECK(r->status.safety_init==SF_OK && r->status.boot_result==SF_NOT_READY);
    CHECK(r->status.fault_mask==SF_FAULT_TRANSPORT && r->status.reason==SAFE_TX_UNCERTAIN);
    CHECK(f->init_calls==1 && f->read_calls==3 && f->stop_calls==1);
}
static void cadence(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); seed_ready(&r,&f);
    for(unsigned i=3;i<10000;++i) advance(&r,&f,1);
    CHECK(r.status.safety_runs==2500 && r.status.max_safety_ms==4 && r.status.max_step_ms==1);
    CHECK(r.status.elapsed_ms==10000 && r.status.time_faults==0 && f.read_calls==3);
    CHECK(r.status.motor_disabled==1);
    CHECK(r.service.starts==2500 && r.service.last_interval_ms==4);
    CHECK(r.service.max_interval_cycles==64000 && r.service.over_max_cycles==0);
    puts("TRACE seed=8877665511223344 active_epoch=8877665511223345, transport retained, 2500 scheduled ticks in 10000 simulated ms");
}
static void rng_errors(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); f.init=RT_IO_ERROR;
    CHECK(!start(&r,&f) && r.status.rng_init==RT_INIT_ERROR && r.status.epoch_result==RT_INIT_ERROR);
    CHECK(f.stop_calls==1 && f.read_calls==0); safe();
    setup(&r,&f); CHECK(start(&r,&f)); advance(&r,&f,1); f.read=RT_IO_ERROR;
    advance(&r,&f,1);
    CHECK(r.status.rng_init==RT_OK && r.status.epoch_result==RT_READ_ERROR && r.status.active_epoch==0);
    CHECK(r.status.seed_material==0 && f.stop_calls==1 && r.low_word==0);
    for(unsigned i=0;i<20;++i) advance(&r,&f,1);
    CHECK(f.read_calls==2 && r.status.epoch_result==RT_READ_ERROR);
}
static void rng_timeout(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); f.read=RT_IO_BUSY; CHECK(start(&r,&f));
    for(unsigned i=0;i<9;++i) advance(&r,&f,1);
    CHECK(r.status.epoch_result==RT_PENDING && f.read_calls==9);
    f.read=RT_IO_OK; advance(&r,&f,1);
    CHECK(r.status.epoch_result==RT_RNG_TIMEOUT && f.read_calls==9 && r.status.active_epoch==0);
    setup(&r,&f); CHECK(start(&r,&f)); advance(&r,&f,7); /* deadline fault intentionally blocks seed */
    CHECK((r.status.time_faults&RT_TIME_DEADLINE)!=0 && r.status.active_epoch==0);
    /* Healthy polling with BUSY until 6 ms, then three words at 7/8/9 ms. */
    setup(&r,&f); f.read=RT_IO_BUSY; CHECK(start(&r,&f));
    for(unsigned i=0;i<6;++i) advance(&r,&f,1);
    f.read_calls=0; f.read=RT_IO_OK;
    for(unsigned i=0;i<3;++i) advance(&r,&f,1);
    CHECK(r.status.epoch_result==RT_OK && r.status.tick_ms==9);
}
static void invalid_material(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); f.words[1]=f.words[2]=0; CHECK(start(&r,&f));
    for(unsigned i=0;i<3;++i) advance(&r,&f,1);
    CHECK(r.status.epoch_result==RT_ZERO_SEED && r.status.seed_material==0 && r.status.active_epoch==0);
    setup(&r,&f); f.words[1]=f.words[0]; CHECK(start(&r,&f));
    advance(&r,&f,1); advance(&r,&f,1);
    CHECK(r.status.epoch_result==RT_REPEATED_WORD && f.read_calls==2 && f.stop_calls==1);
    setup(&r,&f); f.words[2]=f.words[1]; CHECK(start(&r,&f));
    for(unsigned i=0;i<3;++i) advance(&r,&f,1);
    CHECK(r.status.epoch_result==RT_REPEATED_WORD && r.status.active_epoch==0);
}
static void wraps_regression(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f);
    f.time.ms=UINT32_MAX-2u; f.time.cycles=UINT32_MAX-20000u;
    CHECK(start(&r,&f)); for(unsigned i=0;i<12;++i) advance(&r,&f,1);
    CHECK(r.status.time_faults==0 && r.status.epoch_result==RT_OK && r.status.safety_runs==3);
    --f.time.ms; rt_poll(&r); safe();
    CHECK((r.status.time_faults&RT_TIME_REGRESSION)!=0 && r.status.active_epoch==0);
    CHECK((r.status.fault_mask&SF_FAULT_TIMEBASE)!=0);
}
static void stall_drift(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); f.read=RT_IO_BUSY; CHECK(start(&r,&f));
    for(unsigned i=0;i<20;++i) rt_poll(&r); /* same tick is normal for a fast superloop */
    CHECK(r.status.time_faults==0);
    f.time.cycles=160000; rt_poll(&r); safe();
    CHECK((r.status.time_faults&RT_TIME_STALL)!=0 && r.status.epoch_result==RT_CLOCK_ERROR);
    setup(&r,&f); CHECK(start(&r,&f));
    for(unsigned i=0;i<5;++i) { ++f.time.ms; f.time.cycles+=32000; rt_poll(&r); }
    safe(); CHECK((r.status.time_faults&RT_TIME_DRIFT)!=0 && r.status.active_epoch==0);
    setup(&r,&f); CHECK(start(&r,&f)); f.time.ms=10; rt_poll(&r); safe();
    CHECK((r.status.time_faults&RT_TIME_DRIFT)!=0); /* DWT did not advance */
}
static void missed_no_catchup(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); seed_ready(&r,&f);
    advance(&r,&f,3); CHECK(r.status.missed_deadlines==1 && r.status.safety_runs==1 && r.status.max_safety_ms==6);
    CHECK((r.status.time_faults&RT_TIME_DEADLINE)!=0 && r.status.active_epoch==0);
    advance(&r,&f,50); CHECK(r.status.safety_runs==2 && r.status.missed_deadlines==2);
    for(unsigned i=0;i<30;++i) advance(&r,&f,1);
    CHECK(r.status.active_epoch==0 && (r.status.fault_mask&(SF_FAULT_TRANSPORT|SF_FAULT_TIMEBASE))==(SF_FAULT_TRANSPORT|SF_FAULT_TIMEBASE));
}
static void reset_reinit(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); seed_ready(&r,&f);
    rt_port_t p=port(&f); CHECK(!rt_start(&r,&p,rt_default_config())); safe();
    CHECK(r.status.reinit_rejected==1 && r.status.epoch_result==RT_REINIT_ERROR && r.status.active_epoch==0);
    CHECK(f.init_calls==1 && f.read_calls==3); /* no stale/automatic reseed */
    /* Simulated MCU reset: new zero-initialized runtime, freshly supplied words. */
    setup(&r,&f); f.words[2]=0x99887766u; CHECK(start(&r,&f));
    for(unsigned i=0;i<3;++i) advance(&r,&f,1);
    CHECK(r.status.seed_material==UINT64_C(0x9988776611223344) && r.status.reinit_rejected==0);
    stm32_app_runtime_tick(f.time.ms,SF_FAULT_RX_STREAM);
    stm32_app_runtime_tick(f.time.ms,0);
    CHECK((g_stm32_app_status.active_faults&(SF_FAULT_TRANSPORT|SF_FAULT_RX_STREAM))==(SF_FAULT_TRANSPORT|SF_FAULT_RX_STREAM));
    safe();
}
static void config_debug_invalid(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); rt_port_t p=port(&f); rt_config_t c=rt_default_config();
    CHECK(!rt_start(NULL,&p,c) && !rt_start(&r,NULL,c));
    c.period_ms=0; CHECK(!rt_start(&r,&p,c));
    c=rt_default_config(); c.max_safety_interval_ms=3; CHECK(!rt_start(&r,&p,c));
    rt_poll(NULL); rt_poll(&r); CHECK(f.init_calls==0);
    f.time.valid=false; CHECK(!start(&r,&f)); safe();
    CHECK(r.status.rng_init==RT_CLOCK_ERROR && f.init_calls==0 && (r.status.time_faults&RT_TIME_INVALID)!=0);
    setup(&r,&f); f.time.debug_attached=true; CHECK(start(&r,&f));
    for(unsigned i=0;i<3;++i) advance(&r,&f,1);
    CHECK(r.status.debug_attached==1 && r.status.time_faults==0);
    f.time.valid=false; rt_poll(&r); safe(); CHECK(r.status.active_epoch==0);
}
static void configurable_period(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); rt_port_t p=port(&f);
    rt_config_t c=rt_default_config(); c.period_ms=2; c.max_safety_interval_ms=3;
    CHECK(rt_start(&r,&p,c));
    for(unsigned i=0;i<12;++i) advance(&r,&f,1);
    CHECK(r.status.safety_runs==6 && r.status.max_safety_ms==2 && r.status.time_faults==0);
}
static void rng_safety_priority(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f);
    f.read=RT_IO_BUSY; CHECK(start(&r,&f));
    f.owner=&r; f.expect_runs=1; f.read_delay_ms=2;
    f.time.ms=4; f.time.cycles=64000; rt_poll(&r);
    /* The callback itself asserts that due Safety ran BEFORE housekeeping. */
    CHECK(f.read_calls==1 && r.service.entry_ms==4 && f.time.ms==6);
    CHECK(r.status.safety_runs==1 && r.status.time_faults==0);
    f.expect_runs=2; f.read_delay_ms=6;
    f.time.ms=8; f.time.cycles=128000; rt_poll(&r);
    CHECK(r.status.safety_runs==3 && r.service.entry_ms==14);
    CHECK(r.status.first_deadline.last_safety_tick_ms==8 && r.status.first_deadline.now_ms==14);
    CHECK(r.status.first_deadline.safety_interval_ms==6 && r.status.missed_deadlines==1);
    CHECK(r.status.time_faults==RT_TIME_DEADLINE && r.status.active_epoch==0);
    CHECK(r.status.epoch_result==RT_CLOCK_ERROR && r.service.over_max_cycles==1);
    safe();
    /* A callback crossing the release, but not maximum, is serviced before
     * rt_poll returns to the UART caller. No periodic work at a false stamp. */
    setup(&r,&f); f.read=RT_IO_BUSY; CHECK(start(&r,&f));
    f.time.ms=3; f.time.cycles=48000; f.read_delay_ms=1; rt_poll(&r);
    CHECK(r.status.safety_runs==1 && r.last_safety_tick==4 && r.service.entry_cycles==64000);
    CHECK(r.status.time_faults==0);
    safe();
    /* Synthetic 4ms service costs can defer every RNG read. The expired
     * startup attempt must still fail closed instead of staying PENDING. */
    setup(&r,&f); f.read=RT_IO_BUSY; CHECK(start(&r,&f));
    f.owner=&r; f.service_delay_ms=4;
    f.time.ms=4; f.time.cycles=64000; rt_poll(&r); rt_poll(&r);
    CHECK(f.read_calls==0 && r.status.epoch_result==RT_RNG_TIMEOUT);
    CHECK(r.status.active_epoch==0 && r.status.time_faults==0);
    safe();
}
static void service_timing_observation(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); seed_ready(&r,&f);
    advance(&r,&f,1); /* first periodic service at HAL4 / DWT64000 */
    CHECK(r.service.starts==1 && r.service.last_interval_cycles==0);
    f.time.ms=9; f.time.cycles=144001; rt_poll(&r);
    CHECK(r.service.last_interval_ms==5 && r.service.last_interval_cycles==80001);
    CHECK(r.service.over_max_cycles==1 && r.status.time_faults==0 && r.status.missed_deadlines==0);
    f.time.ms=15; f.time.cycles=240001; rt_poll(&r);
    CHECK(r.service.last_interval_ms==6 && r.service.max_interval_cycles==96000);
    CHECK(r.service.over_max_cycles==2 && r.status.time_faults==RT_TIME_DEADLINE);
    safe();
    setup(&r,&f); f.read=RT_IO_BUSY;
    f.time.ms=UINT32_MAX-5u; f.time.cycles=UINT32_MAX-90000u;
    CHECK(start(&r,&f)); advance(&r,&f,4); advance(&r,&f,4);
    CHECK(r.service.starts==2 && r.service.last_interval_ms==4 && r.service.last_interval_cycles==64000);
    CHECK(r.service.max_interval_cycles==64000 && r.status.time_faults==0);
    safe();
}
static void first_deadline_boundaries(void)
{
    runtime_foundation_t r; fake_t f;
    /* Independent literal boundary oracle: interval5 accepted, 6/7 rejected. */
    for(uint32_t interval=5;interval<=7;++interval) {
        setup(&r,&f); seed_ready(&r,&f); f.time.debug_attached=true;
        advance(&r,&f,interval-3u);
        CHECK(r.status.last_safety_ms==interval && r.status.max_safety_ms==interval);
        if(interval==5) {
            CHECK(r.status.missed_deadlines==0 && r.status.first_deadline.valid==0);
            CHECK(r.status.active_epoch==UINT64_C(0x8877665511223345));
        } else {
            rt_deadline_snapshot_t first=r.status.first_deadline;
            CHECK(first.valid==1 && first.fault_bits==RT_TIME_DEADLINE);
            CHECK(first.safety_interval_ms==interval && first.now_ms==interval);
            CHECK(first.last_safety_tick_ms==0 && first.last_safety_cycles==0);
            CHECK(first.poll_delta_ms==interval-3u && first.poll_delta_cycles==(interval-3u)*16000u);
            CHECK(first.safety_delta_cycles==interval*16000u && first.now_cycles==interval*16000u);
            CHECK(first.period_ms==4 && first.deadline_ms==5 && first.poll_number==4);
            CHECK(first.safety_runs_before==0 && first.words_read==3 && first.debug_attached==1);
            CHECK(r.status.missed_deadlines==1 && r.status.time_faults==16);
            CHECK(r.status.epoch_result==RT_OK && r.status.active_epoch==0 && r.status.fault_mask==20);
            advance(&r,&f,50);
            CHECK(memcmp(&first,&r.status.first_deadline,sizeof first)==0);
            CHECK(r.status.missed_deadlines==2 && r.status.max_safety_ms==50);
            for(unsigned i=0;i<10;++i) advance(&r,&f,1);
            CHECK(memcmp(&first,&r.status.first_deadline,sizeof first)==0);
        }
    }
    setup(&r,&f); CHECK(r.status.first_deadline.valid==0); /* reset only */
    puts("TRACE deadline boundary: 5ms accepted; 6/7ms latch TIMEBASE, epoch0; first snapshot immutable");
}
static void quantized_gap_and_dwt_wrap(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); seed_ready(&r,&f);
    f.time.cycles=62400; rt_poll(&r); /* poll at HAL3, before cadence4 */
    f.time.ms=6; f.time.cycles=6u*16000u; rt_poll(&r); safe();
    CHECK(r.status.first_deadline.safety_interval_ms==6 && r.status.first_deadline.poll_delta_ms==3);
    CHECK(r.status.first_deadline.poll_delta_cycles==33600 && r.status.max_safety_ms==6);
    /* Raw modulo timestamp oracle across both tick and cycle wraps. */
    setup(&r,&f); f.time.ms=UINT32_MAX-2u; f.time.cycles=UINT32_MAX-100u;
    CHECK(start(&r,&f)); advance(&r,&f,3); advance(&r,&f,4);
    rt_deadline_snapshot_t first=r.status.first_deadline;
    CHECK(first.now_ms==4 && first.last_safety_tick_ms==UINT32_MAX-2u);
    CHECK(first.safety_interval_ms==7 && first.poll_delta_ms==4);
    CHECK(first.now_cycles==111899 && first.last_safety_cycles==UINT32_MAX-100u);
    CHECK(first.poll_delta_cycles==64000 && first.safety_delta_cycles==112000);
    /* A later deadline must refer to the previous scheduled sample, not boot. */
    setup(&r,&f); seed_ready(&r,&f); advance(&r,&f,1); advance(&r,&f,3); advance(&r,&f,3);
    CHECK(r.status.first_deadline.last_safety_tick_ms==4 && r.status.first_deadline.now_ms==10);
    CHECK(r.status.first_deadline.safety_interval_ms==6 && r.status.first_deadline.poll_delta_ms==3);
    CHECK(r.status.first_deadline.safety_runs_before==1 && r.status.first_deadline.last_safety_cycles==64000);
}
static void deadline_with_drift(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); CHECK(start(&r,&f));
    f.time.ms=10; f.time.cycles=16000; rt_poll(&r); safe();
    CHECK(r.status.first_deadline.valid==1);
    CHECK(r.status.first_deadline.fault_bits==(RT_TIME_DRIFT|RT_TIME_DEADLINE));
    CHECK(r.status.first_deadline.poll_delta_ms==10 && r.status.first_deadline.poll_delta_cycles==16000);
    CHECK(r.status.first_deadline.words_read==0 && r.status.first_deadline.safety_interval_ms==10);
    CHECK(r.status.epoch_result==RT_CLOCK_ERROR && r.status.active_epoch==0);
    /* Debug attachment alone is diagnostic, never a deadline exemption. */
    setup(&r,&f); f.time.debug_attached=true; CHECK(start(&r,&f)); advance(&r,&f,7);
    CHECK(r.status.time_faults==RT_TIME_DEADLINE && r.status.first_deadline.debug_attached==1);
}
typedef struct { fake_t *clock; uint32_t locked, starts; uint64_t id; } link_io_t;
static uint32_t link_lock(void *p) { link_io_t *io=p; CHECK(io->locked==0); io->locked=1; return 0; }
static void link_unlock(void *p,uint32_t k) { CHECK(k==0); ((link_io_t *)p)->locked=0; }
static uint32_t link_now(void *p) { return ((link_io_t *)p)->clock->time.ms; }
static ut_clock_state_t link_commit_clock(void *p,uint32_t at) { (void)p; (void)at; return UT_CLOCK_VALID; }
static uint32_t link_cycles(void *p) { return ((link_io_t *)p)->clock->time.cycles; }
static ut_port_result_t link_tx(void *p,const uint8_t *b,size_t n,uint64_t id)
{
    link_io_t *io=p; CHECK(io->locked==1 && b!=NULL && n==30);
    ++io->starts; io->id=id; return UT_PORT_OK;
}
static ut_port_result_t link_arm(void *p) { CHECK(((link_io_t *)p)->locked==1); return UT_PORT_OK; }
static ut_port_result_t link_quiesce(void *p) { CHECK(((link_io_t *)p)->locked==0); return UT_PORT_OK; }
static bool link_pending(void *p) { (void)p; return false; }
static void attached_uart_foundation(void)
{
    runtime_foundation_t r; fake_t f; setup(&r,&f); seed_ready(&r,&f);
    uart_transport_t u; link_io_t io={.clock=&f};
    ut_port_t p={&io,link_lock,link_unlock,link_now,link_tx,link_arm,link_quiesce,link_pending};
    CHECK(ut_init(&u,&p,NULL,NULL)==UT_OK);
    ut_configure_commit_clock(&u,link_commit_clock,link_cycles);
    CHECK(stm32_app_attach_uart(&u));
    proto_packet_t hello={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    hello.body.hello.bridge_boot_id=UINT64_C(0x1112131415161718);
    uint8_t wire[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&hello,wire,sizeof wire,&n)==PROTO_OK);
    for(size_t i=0;i<n;++i) CHECK(ut_rx_isr(&u,wire[i],3));
    CHECK(stm32_app_runtime_uart_step());
    for(unsigned t=4;t<=10;++t) {
        f.time.ms=t; f.time.cycles=t*16000u;
        if(t==7) ut_tx_tc_isr(&u,io.id,t);
        rt_poll(&r); CHECK(stm32_app_runtime_uart_step());
        CHECK(r.status.motor_disabled==1 && g_stm32_app_status.motor_enabled==0);
    }
    CHECK(io.starts==1 && g_stm32_app_status.reserved_grants==1);
    CHECK(r.status.time_faults==0 && r.status.safety_runs==2 && r.status.max_safety_ms==4);
    CHECK(g_stm32_grant_status.starts==1 && g_stm32_grant_status.completions==1);
    CHECK(g_stm32_app_status.active_faults==36 && g_stm32_app_status.armed==0);
    f.time.ms=15; f.time.cycles=240000; rt_poll(&r);
    CHECK(r.status.first_deadline.valid==1 && r.status.first_deadline.safety_interval_ms==7);
    CHECK(r.status.first_deadline.poll_delta_ms==5 && r.status.first_deadline.poll_delta_cycles==80000);
    CHECK(r.status.active_epoch==0 && r.status.epoch_result==RT_OK && r.status.motor_disabled==1);
    CHECK(g_stm32_app_status.active_faults==52);
    puts("TRACE foundation+app+UT: 4ms owner, PROBE reserve1 with motor_disabled1; gap7 latches TIMEBASE, epoch0");
}
static void run(const char *name,void(*test)(void)) { test(); ++tests; printf("PASS %s\n",name); }
int main(void)
{
    puts("M3.3A fake RNG and HAL-ms/core-cycle clock; no hardware measurements");
    run("RNG discard/continuous test, seed contract, nominal4ms/max5ms cadence",cadence);
    run("RNG init/read failures and no automatic retry",rng_errors);
    run("RNG deadline 9/10ms, no late data acceptance",rng_timeout);
    run("zero epoch and repeated adjacent RNG words",invalid_material);
    run("HAL tick and cycle wrap, regression",wraps_regression);
    run("same tick vs true stall, slow HAL and stopped cycle counter",stall_drift);
    run("missed deadline, one scheduled run/no catch-up, sticky faults",missed_no_catchup);
    run("reinitialization refused, reset requires fresh words, transport retained",reset_reinit);
    run("invalid configuration/clock and debugger-labelled diagnostics",config_debug_invalid);
    run("configurable period and lateness limit",configurable_period);
    run("due Safety before RNG; post-housekeeping release/deadline check",rng_safety_priority);
    run("periodic dispatch HAL/DWT intervals, quantization and wrap",service_timing_observation);
    run("5/6/7ms first-deadline snapshot, safe epoch and immutable evidence",first_deadline_boundaries);
    run("poll3.9->6, raw DWT/HAL wrap and previous Safety sample",quantized_gap_and_dwt_wrap);
    run("snapshot retains simultaneous drift and debugger has no exemption",deadline_with_drift);
    run("M3.3B attached UART keeps one Safety cadence and first-fault evidence",attached_uart_foundation);
    printf("RESULT: %u runtime tests passed, 0 failed, %u checks\n",tests,checks);
    return 0;
}

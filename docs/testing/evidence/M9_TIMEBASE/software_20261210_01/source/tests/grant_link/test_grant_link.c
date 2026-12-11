#include "grant_link.h"
#include "cobs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned tests, checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
#define BRIDGE UINT64_C(0x1112131415161718)
#define SEED UINT64_C(0x0102030405060708)
typedef struct {
    uint32_t now, locked, starts, aborts;
    ut_port_result_t tx_result, recovery_result;
    bool pending;
    const uint8_t *wire;
    size_t length;
    uint64_t id;
    uint32_t start_times[64];
    uart_transport_t *uart;
    uint32_t commit_clock_calls;
    bool error_after_commit, error_on_unlock;
    ut_clock_state_t clock_state;
    /* One-shot test injection after UT's return-cut sample, before GL samples
     * again. BYTE/FAULT model IRQ events; other kinds are defensive contract
     * corruption tests, not claims that an ISR owns parser/main state. */
    unsigned dirty_next_pending, dirty_on_unlock;
} fake_t;
typedef struct { safety_fsm_t sf; uart_transport_t uart; grant_link_t link; fake_t io; } sim_t;
static uint32_t lock(void *p) { fake_t *f=p; CHECK(f->locked==0); f->locked=1; return 0; }
static void unlock(void *p,uint32_t k)
{
    fake_t *f=p; CHECK(k==0 && f->locked==1); f->locked=0;
    if(f->error_on_unlock) {
        f->error_on_unlock=false;
        ut_error_isr(f->uart,8);
    }
    unsigned dirty=f->dirty_on_unlock; f->dirty_on_unlock=0;
    switch(dirty) {
    case 0: break;
    case 1: CHECK(ut_rx_isr(f->uart,1,f->now)); break;
    case 2: f->uart->parser.used=1; break;
    case 3: f->uart->discard_partial=true; break;
    case 4: ut_error_isr(f->uart,8); break;
    case 5: f->uart->ready=false; break;
    case 6: f->uart->offline=true; break;
    case 7: ++f->uart->rx_generation; break;
    case 8: ++f->uart->stats.recoveries; break;
    case 9: f->pending=true; break; /* RXNE/NVIC pending before ISR delivery. */
    default: CHECK(false); break;
    }
}
static uint32_t now(void *p) { return ((fake_t *)p)->now; }
static ut_clock_state_t commit_clock(void *p,uint32_t at)
{
    fake_t *f=p; (void)at; ++f->commit_clock_calls;
    if(f->error_after_commit && f->commit_clock_calls==2) f->error_on_unlock=true;
    return f->clock_state;
}
static uint32_t cycles(void *p) { return ((fake_t *)p)->now*16000u; }
static ut_port_result_t tx(void *p,const uint8_t *data,size_t n,uint64_t id)
{
    fake_t *f=p; CHECK(f->locked==1 && n>0 && n<=PROTO_UART_MAX);
    if (f->tx_result!=UT_PORT_OK) return f->tx_result;
    CHECK(f->wire==NULL && f->starts<64);
    f->start_times[f->starts++]=f->now; f->wire=data; f->length=n; f->id=id;
    return UT_PORT_OK;
}
static ut_port_result_t arm(void *p) { CHECK(((fake_t *)p)->locked==1); return UT_PORT_OK; }
static ut_port_result_t recover(void *p)
{
    fake_t *f=p; CHECK(f->locked==0); ++f->aborts;
    if (f->recovery_result==UT_PORT_OK) { f->wire=NULL; f->pending=false; }
    return f->recovery_result;
}
static bool pending(void *p)
{
    fake_t *f=p; CHECK(f->locked==1);
    if(f->dirty_next_pending) { f->dirty_on_unlock=f->dirty_next_pending; f->dirty_next_pending=0; }
    return f->pending;
}
static void safe(sim_t *s)
{
    CHECK(s->io.locked==0 && sf_current(&s->sf)->state==SF_FAULT_LATCHED);
    CHECK((s->sf.active_faults&(SF_FAULT_GUARD|SF_FAULT_TRANSPORT))==36);
    CHECK(!s->sf.motor.output.enabled && s->sf.motor.output.left==0 && s->sf.motor.output.right==0);
    CHECK(!sf_current(&s->sf)->commands.have_armed && sf_current(&s->sf)->commands.armed_at==0);
    CHECK(s->sf.output_inhibited && !s->sf.prepared);
    for(size_t i=0;i<s->sf.motor.count;++i) CHECK(!s->sf.motor.history[i].enabled);
}
static void init_at(sim_t *s,uint32_t at)
{
    memset(s,0,sizeof *s); s->io.now=at;
    s->io.uart=&s->uart;
    CHECK(sf_init(&s->sf,SEED,at)==SF_OK);
    sf_set_faults(&s->sf,SF_FAULT_TRANSPORT,at);
    ut_port_t p={&s->io,lock,unlock,now,tx,arm,recover,pending};
    CHECK(ut_init(&s->uart,&p,NULL,NULL)==UT_OK);
    ut_configure_commit_clock(&s->uart,commit_clock,cycles);
    CHECK(gl_init(&s->link,&s->sf,&s->uart)); safe(s);
}
static void poll(sim_t *s,uint32_t at) { s->io.now=at; gl_poll(&s->link); safe(s); }
static void tick(sim_t *s,uint32_t at) { s->io.now=at; gl_safety_tick(&s->link,0); safe(s); }
static proto_packet_t hello(uint64_t id)
{
    proto_packet_t p={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    p.body.hello.bridge_boot_id=id; return p;
}
static proto_packet_t report(sim_t *s,uint8_t command,uint8_t flags)
{
    proto_packet_t p={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,
        .epoch=s->link.status.last_token.epoch,.seq=s->link.status.last_token.seq};
    p.body.report.tx_boot_id=UINT64_C(0x2122232425262728);
    p.body.report.command_id=command; p.body.report.flags=flags; return p;
}
static proto_packet_t stop(void)
{
    return (proto_packet_t){.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
}
static void bytes(sim_t *s,const uint8_t *b,size_t n,uint32_t at)
{
    for(size_t i=0;i<n;++i) CHECK(ut_rx_isr(&s->uart,b[i],at));
}
static void inject(sim_t *s,proto_packet_t p,uint32_t at)
{
    uint8_t b[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&p,b,sizeof b,&n)==PROTO_OK); bytes(s,b,n,at);
}
static void complete(sim_t *s,uint32_t at)
{
    CHECK(s->io.wire!=NULL); s->io.wire=NULL;
    ut_tx_tc_isr(&s->uart,s->io.id,at);
}
static void grant(sim_t *s)
{
    inject(s,hello(BRIDGE),0); poll(s,0); CHECK(s->link.status.queued==1 && s->io.starts==0);
    CHECK(sf_current(&s->sf)->grants.created.state==GE_CREATED && !sf_current(&s->sf)->grants.tx_busy);
    poll(s,1); CHECK(s->link.status.starts==1 && sf_current(&s->sf)->grants.tx_busy);
}
static void no_peer(void)
{
    sim_t s; init_at(&s,0);
    for(uint32_t t=0;t<=500;++t) { if(t%5u==0) tick(&s,t); poll(&s,t); }
    CHECK(s.io.starts==0 && s.link.status.offers==0 && sf_current(&s.sf)->commands.bridge_id==0);
    CHECK(!sf_current(&s.sf)->commands.have_neutral && !sf_current(&s.sf)->commands.have_watermark);
    puts("TRACE no peer 0..500ms: no HELLO, no GRANT, no freshness, guard+transport remain active");
}
static void period_and_tickets(void)
{
    sim_t s; init_at(&s,0); grant(&s);
    CHECK(s.link.ticket.application_generation==sf_current(&s.sf)->grants.in_flight.generation);
    CHECK(s.link.ticket.epoch==SEED+1 && s.link.ticket.seq==0 && s.link.ticket.transfer_id==1);
    complete(&s,4); poll(&s,4);
    CHECK(s.link.status.completions==1 && sf_current(&s.sf)->grants.issued[0].wire_done);
    poll(&s,20); CHECK(s.link.status.queued==1);
    poll(&s,21); CHECK(s.link.status.queued==2 && s.io.starts==1);
    poll(&s,22); CHECK(s.io.starts==2 && s.io.start_times[1]-s.io.start_times[0]==21);
    CHECK(s.link.ticket.transfer_id==2 && s.link.ticket.application_generation==2 && s.link.ticket.seq==1);
    puts("TRACE enqueue0 != START1; TC4 marks wire_done; next enqueue21/START22, token gen1->2, transfer1->2");
}
static void silent_hand_bounded_table(void)
{
    sim_t s; init_at(&s,0); inject(&s,hello(BRIDGE),0);
    for(uint32_t t=0;t<=220;++t) {
        if(s.io.wire!=NULL && t-s.io.start_times[s.io.starts-1u]==3u) complete(&s,t);
        if(t%5u==0) tick(&s,t);
        poll(&s,t);
        unsigned issued=0;
        for(size_t i=0;i<GE_SLOTS;++i) if(sf_current(&s.sf)->grants.issued[i].state==GE_ISSUED) ++issued;
        CHECK(issued<=4 && s.link.status.dispatch_errors==0);
    }
    CHECK(s.io.starts==11 && s.link.status.completions==11 && sf_current(&s.sf)->grants.reserved==11);
    for(unsigned i=0;i<11;++i) CHECK(s.io.start_times[i]==1u+21u*i);
    CHECK(s.link.status.reports_staged==0 && !sf_current(&s.sf)->commands.have_armed && !sf_current(&s.sf)->commands.have_neutral);
    puts("TRACE HELLO once, silent Hand220ms: 11 PROBE START/TC, <=4 ISSUED, TTL pruning, no armed freshness");
}
static void tc_before_report(void)
{
    sim_t s; init_at(&s,0); grant(&s);
    inject(&s,report(&s,PROTO_STOP,0),2); poll(&s,2);
    CHECK(s.link.status.reports_staged==0 && s.link.status.reports_rejected==1);
    complete(&s,4);
    inject(&s,report(&s,PROTO_STOP,0),5); poll(&s,6);
    CHECK(s.link.status.completions==1 && s.link.status.reports_staged==1);
    CHECK(s.link.status.rx_at_ms==5 && s.link.status.decision_at_ms==6 && s.link.status.max_rx_age_ms==1);
    CHECK(s.link.status.batches_discarded==1 && !s.sf.batch_open && s.sf.staged_count==0);
    CHECK(!sf_current(&s.sf)->commands.have_neutral && !sf_current(&s.sf)->commands.have_watermark && sf_current(&s.sf)->commands.tx_id==0);
    CHECK(sf_current(&s.sf)->grants.issued[0].state==GE_ISSUED); /* no consumption without gate */
}
static void timely_tc_delayed_drain(void)
{
    sim_t s; init_at(&s,0); grant(&s); complete(&s,4);
    tick(&s,11); /* history processed before current-time 10ms drain timeout */
    CHECK(s.link.status.completions==1 && sf_current(&s.sf)->grants.transport_ok);
    CHECK(sf_current(&s.sf)->grants.issued[0].wire_done && s.link.status.failures==0);
}
static void report_waiting_before_tc(void)
{
    sim_t s; init_at(&s,0); grant(&s);
    inject(&s,report(&s,PROTO_STOP,0),2); /* whole REPORT waited in RX before TC4 */
    complete(&s,4); poll(&s,5);
    CHECK(s.link.status.completions==1 && s.link.status.reports_staged==0);
    CHECK(s.link.status.reports_rejected==1 && sf_current(&s.sf)->grants.issued[0].wire_done_at==4);
    inject(&s,report(&s,PROTO_STOP,0),4); poll(&s,6);
    CHECK(s.link.status.reports_staged==0 && s.link.status.reports_rejected==2);
    inject(&s,report(&s,PROTO_STOP,0),5); poll(&s,7);
    CHECK(s.link.status.reports_staged==1);
    puts("TRACE REPORT RX2/4, TC4: reject before/equal tick; RX5, decision7: stage then discard");
}
static void busy_and_queue_expiry(void)
{
    sim_t s; init_at(&s,0); s.io.tx_result=UT_PORT_BUSY;
    inject(&s,hello(BRIDGE),0); poll(&s,0);
    for(uint32_t t=1;t<20;++t) poll(&s,t);
    CHECK(s.io.starts==0 && s.link.status.starts==0 && !sf_current(&s.sf)->grants.tx_busy);
    poll(&s,20);
    CHECK(s.link.status.failures==1 && sf_current(&s.sf)->grants.last_terminal.state==GE_CANCELLED);
    s.io.tx_result=UT_PORT_OK; poll(&s,21); poll(&s,22);
    CHECK(s.io.starts==1 && s.link.ticket.transfer_id>1 && s.link.ticket.application_generation>1);
}
static void tx_failure_and_timeout(void)
{
    sim_t s; init_at(&s,0); s.io.tx_result=UT_PORT_ERROR;
    inject(&s,hello(BRIDGE),0); poll(&s,0); poll(&s,1);
    CHECK(s.link.status.failures==1 && s.link.status.starts==0 && sf_current(&s.sf)->grants.last_terminal.state==GE_SEND_FAILED);
    poll(&s,2); CHECK(s.uart.stats.recoveries==1 && !s.link.have_hello);
    init_at(&s,0); grant(&s); uint64_t old=s.io.id;
    poll(&s,10); CHECK(s.link.status.failures==0); /* START1, age9 */
    poll(&s,11); CHECK(s.link.status.failures==1 && s.uart.stats.recoveries==1);
    ut_tx_tc_isr(&s.uart,old,12); poll(&s,12);
    CHECK(s.uart.stats.stale_callbacks==1 && s.link.status.completions==0);
    CHECK(!s.link.have_hello && sf_current(&s.sf)->grants.epoch==SEED+2);
}
static void stop_priority(void)
{
    for(unsigned order=0;order<2;++order) {
        sim_t s; init_at(&s,0); grant(&s); complete(&s,4); poll(&s,4);
        proto_packet_t r=report(&s,PROTO_FORWARD,PROTO_ENABLE_HELD);
        inject(&s,order==0?r:stop(),5); inject(&s,order==0?stop():r,5); poll(&s,5);
        CHECK(s.link.status.rx_stop==1 && s.sf.staged_count==0 && !sf_current(&s.sf)->commands.have_armed);
        CHECK(s.sf.output_inhibited && !sf_current(&s.sf)->commands.have_neutral);
    }
    sim_t s; init_at(&s,0); inject(&s,stop(),0); poll(&s,0);
    CHECK(s.link.status.rx_stop==1 && s.io.starts==0); /* independent of identity/grant */
}
static void schema_crc_ingress(void)
{
    sim_t s; init_at(&s,0); grant(&s); complete(&s,4); poll(&s,4);
    proto_packet_t r=report(&s,PROTO_STOP,0); uint8_t b[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&r,b,sizeof b,&n)==PROTO_OK);
    b[n-2u]^=1; bytes(&s,b,n,5); poll(&s,5);
    const uint8_t malformed[]={0,255,1,0}; bytes(&s,malformed,sizeof malformed,6); poll(&s,6);
    CHECK(s.uart.stats.rx_rejected==2 && s.link.status.reports_staged==0);
    /* CRC-valid wrong version/schema/source/length are encoded as raw fixtures. */
    uint8_t raw[PROTO_RAW_MAX]; size_t len;
    CHECK(proto_raw_encode(&r,raw,sizeof raw,&len)==PROTO_OK);
    for(unsigned kind=0;kind<4;++kind) {
        uint8_t bad[PROTO_RAW_MAX]; memcpy(bad,raw,len);
        if(kind==0) bad[0]=2;
        if(kind==1) bad[2]=PROTO_BRIDGE;
        if(kind==2) bad[25]=0x80;
        if(kind==3) bad[3]=9;
        uint16_t crc; CHECK(proto_crc16(bad,len-2u,&crc)==PROTO_OK);
        bad[len-2u]=(uint8_t)crc; bad[len-1u]=(uint8_t)(crc>>8);
        /* COBS fixture helper in the test only, never production re-encoding. */
        b[0]=0; size_t encoded;
        CHECK(proto_cobs_encode(bad,len,b+1,sizeof b-2u,&encoded)==PROTO_OK);
        b[encoded+1u]=0; bytes(&s,b,encoded+2u,7); poll(&s,7);
    }
    CHECK(s.uart.stats.rx_rejected==6);
    proto_packet_t wrong_epoch=r; ++wrong_epoch.epoch; inject(&s,wrong_epoch,8);
    proto_packet_t wrong_seq=r; ++wrong_seq.seq; inject(&s,wrong_seq,8); poll(&s,8);
    CHECK(s.link.status.reports_rejected==2 && s.link.status.reports_staged==0);
    inject(&s,r,9); poll(&s,9); CHECK(s.link.status.reports_staged==1);
}
static void ttl_and_duplicate(void)
{
    sim_t s; init_at(&s,0); grant(&s); complete(&s,4); poll(&s,4);
    proto_packet_t r=report(&s,PROTO_STOP,0);
    inject(&s,r,5); inject(&s,r,5); poll(&s,5);
    CHECK(s.link.status.reports_staged==1 && s.link.status.reports_rejected==1);
    inject(&s,r,80); poll(&s,80); /* issued1 -> age79 */
    CHECK(s.link.status.reports_staged==2);
    inject(&s,r,81); poll(&s,81); /* age80 */
    CHECK(s.link.status.reports_rejected==2);
    CHECK(!sf_current(&s.sf)->commands.have_watermark && !sf_current(&s.sf)->commands.have_armed);
}
static void stream_recovery(void)
{
    sim_t s; init_at(&s,0); grant(&s); complete(&s,4); poll(&s,4);
    proto_packet_t old=report(&s,PROTO_STOP,0);
    for(unsigned i=0;i<256;++i) CHECK(ut_rx_isr(&s.uart,1,5));
    CHECK(!ut_rx_isr(&s.uart,1,5)); poll(&s,5);
    CHECK(s.uart.stats.rx_overflow==1 && s.uart.stats.recoveries==1);
    CHECK(sf_current(&s.sf)->grants.epoch==SEED+2 && !s.link.have_hello && !s.sf.batch_open);
    CHECK(ut_rx_cut(&s.uart).stream_fault && !ut_rx_cut(&s.uart).active_fault);
    inject(&s,old,6); poll(&s,6); CHECK(s.link.status.reports_rejected==1);
    for(uint32_t i=0;i<8;++i) {
        inject(&s,hello(BRIDGE),20+i*25u); poll(&s,20+i*25u);
        poll(&s,21+i*25u);
        ut_error_isr(&s.uart,8); poll(&s,22+i*25u);
        CHECK(!s.link.mapped && !s.uart.pending_valid && !s.link.have_hello);
    }
    CHECK(s.uart.stats.recoveries==9 && s.link.status.recovery_sessions==9);
    CHECK(sf_current(&s.sf)->grants.epoch==SEED+10);
    puts("TRACE overflow + 8 HAL-error cycles: 9 repaired sessions, old REPORT rejected, latch+guard retained");
}
static void backlog_and_gap(void)
{
    sim_t s; init_at(&s,0);
    uint8_t b[]={0,2,1}; bytes(&s,b,sizeof b,0); poll(&s,0);
    CHECK(s.link.rx_backlog_active && s.uart.parser.used!=0);
    CHECK(!s.sf.prepared && s.link.status.commit.attempts==0 && s.link.status.last_ut==UT_POLL_YIELD);
    poll(&s,9); CHECK(s.uart.parser.stats.gap_errors==0);
    poll(&s,10); CHECK(s.uart.parser.stats.gap_errors==1 && !s.sf.blocked);
    inject(&s,hello(BRIDGE),11); poll(&s,11); CHECK(s.link.have_hello);
    init_at(&s,0); s.io.pending=true; poll(&s,0);
    for(uint32_t t=1;t<=10;++t) poll(&s,t);
    CHECK(s.link.status.backlog_events==1 && s.uart.fault && !s.link.have_hello);
    poll(&s,11); CHECK(s.uart.stats.recoveries==1 && !s.sf.blocked);
    CHECK(s.io.starts==0);
}
static void binding_change_cancels(void)
{
    sim_t s; init_at(&s,0); inject(&s,hello(BRIDGE),0); poll(&s,0);
    inject(&s,hello(BRIDGE+1u),1); poll(&s,1);
    CHECK(s.io.starts==0 && s.uart.fault && s.link.status.cancelled==1);
    poll(&s,2); CHECK(s.link.status.failures==1 && !s.link.mapped);
    init_at(&s,0); grant(&s); uint64_t id=s.io.id;
    inject(&s,hello(BRIDGE+1u),2); poll(&s,2);
    ut_tx_tc_isr(&s.uart,id,3); poll(&s,3);
    CHECK(s.link.status.completions==0 && s.link.status.failures==1 && s.uart.stats.stale_callbacks==1);
}
static void reset_reseed_time_fault(void)
{
    sim_t s; init_at(&s,0); grant(&s);
    uint64_t old=s.io.id, gen=s.link.status.last_token.generation;
    CHECK(sf_reset(&s.sf,SEED+100u,2)==SF_OK);
    CHECK(sf_boot_complete(&s.sf,true,2)==SF_NOT_READY);
    poll(&s,2); poll(&s,3); CHECK(!s.link.have_hello && !s.link.mapped);
    ut_tx_tc_isr(&s.uart,old,4);
    inject(&s,hello(BRIDGE),4); poll(&s,4); poll(&s,5);
    CHECK(s.link.ticket.transfer_id>old && s.link.ticket.application_generation>gen);
    CHECK(s.link.ticket.epoch!=SEED+1);
    s.io.now=6; gl_safety_tick(&s.link,SF_FAULT_TIMEBASE); safe(&s);
    CHECK(sf_current(&s.sf)->grants.epoch==0 && (s.sf.active_faults&SF_FAULT_TIMEBASE)!=0);
    poll(&s,7); poll(&s,8); CHECK(sf_current(&s.sf)->grants.epoch==0 && !s.link.mapped);
}
static void tick_wrap_and_loopback(void)
{
    sim_t s; init_at(&s,UINT32_MAX-4u);
    inject(&s,hello(BRIDGE),s.io.now); poll(&s,s.io.now); poll(&s,UINT32_MAX-3u);
    uint8_t b[PROTO_UART_MAX]; size_t n=s.io.length; memcpy(b,s.io.wire,n);
    complete(&s,UINT32_MAX-1u); bytes(&s,b,n,UINT32_MAX-1u); poll(&s,0);
    CHECK(s.uart.stats.rx_rejected==1 && s.link.status.rx_hello==1 && s.link.status.reports_staged==0);
    poll(&s,15); CHECK(s.io.starts==1);
    poll(&s,16); poll(&s,17); CHECK(s.io.starts==2);
    CHECK(s.io.start_times[1]-s.io.start_times[0]==21);
}
static void invalid_api_and_guard(void)
{
    sim_t s; init_at(&s,0);
    CHECK(!gl_init(NULL,&s.sf,&s.uart) && !gl_init(&s.link,&s.sf,&s.uart));
    gl_poll(NULL); gl_safety_tick(NULL,0); ut_set_frame_handler(NULL,NULL,NULL);
    CHECK(sf_discard_rx(NULL,(sf_rx_cut_t){0},0)==SF_ARGUMENT);
    /* Even a local ACK level cannot escape the compiled integration faults. */
    sf_ack_input(&s.sf,true,0); poll(&s,0);
    CHECK(!s.sf.ack_pending && sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    CHECK(!gl_init(&(grant_link_t){0},NULL,&s.uart));
}
static void post_unlock_fault_health(void)
{
    sim_t s; init_at(&s,0); s.io.error_after_commit=true;
    inject(&s,hello(BRIDGE),0); poll(&s,0);
    CHECK(s.link.status.commit.accepted==1 && s.uart.stats.hal_errors==1);
    CHECK(s.uart.fault && !s.uart.ready && (s.sf.active_faults&SF_FAULT_RX_STREAM)!=0);
    CHECK(s.link.status.offers==0 && s.io.starts==0); /* health before offer */
    s.io.error_after_commit=false;
    poll(&s,1);
    ut_rx_cut_t cut=ut_rx_cut(&s.uart);
    CHECK(cut.ready && !cut.active_fault && cut.stream_fault && cut.recoveries==1);
    CHECK(s.link.status.recovery_sessions==1 && !s.link.have_hello && !s.link.mapped);
    CHECK(s.sf.active_faults==36 && sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    CHECK(!sf_current(&s.sf)->commands.have_neutral && s.link.status.offers==0);
    inject(&s,hello(BRIDGE),2); poll(&s,2);
    CHECK(s.link.status.offers==1 && s.link.status.queued==1 && s.io.starts==0);
    puts("TRACE post-unlock UART fault: health blocks offer; certified repair keeps history/latch and requires fresh HELLO");
}
static void time_fault_no_recovery_storm(void)
{
    sim_t s; init_at(&s,0);
    ut_error_isr(&s.uart,4); poll(&s,0); /* One FE, exactly one physical repair. */
    CHECK(s.uart.stats.hal_errors==1 && s.uart.stats.recoveries==1);
    s.io.clock_state=UT_CLOCK_FAULT;
    s.io.now=1; gl_safety_tick(&s.link,SF_FAULT_TIMEBASE);
    inject(&s,hello(BRIDGE),1); poll(&s,1);
    CHECK(s.link.status.commit.reason==RC_TIMEBASE && s.sf.blocked);
    for(uint32_t t=2;t<=40;++t) poll(&s,t); /* No new byte/error/TC. */
    printf("TRACE one FE + latched TIMEBASE + clean RX: HAL=%u recoveries=%u backlog_requests=%u aborts=%u\n",
        s.uart.stats.hal_errors,s.uart.stats.recoveries,s.link.status.backlog_events,s.io.aborts);
    CHECK(s.uart.stats.recoveries==1 && s.link.status.recovery_sessions==1);
    CHECK(s.link.status.backlog_events==0 && s.io.aborts==1);
    CHECK(sf_current(&s.sf)->grants.epoch==0 && (s.sf.active_faults&SF_FAULT_TIMEBASE)!=0);
    CHECK(s.link.status.offers==0 && s.link.status.commit.accepted==0);
}
static void clock_retry_is_not_rx_backlog(void)
{
    sim_t s; init_at(&s,0); s.io.clock_state=UT_CLOCK_RETRY;
    inject(&s,hello(BRIDGE),0);
    for(uint32_t t=0;t<=40;++t) poll(&s,t);
    CHECK(s.link.status.commit.reason==RC_CLOCK_RETRY && s.sf.blocked);
    CHECK(s.uart.stats.hal_errors==0 && s.uart.stats.recoveries==0 && s.io.aborts==0);
    CHECK(s.link.status.backlog_events==0 && s.link.status.offers==0);
    CHECK((s.sf.active_faults&SF_FAULT_TIMEBASE)==0);
}
static void fresh_rx_backlog_after_time_fault(void)
{
    for(unsigned wrap=0;wrap<2;++wrap) {
        uint32_t base=wrap ? UINT32_MAX-104u : 0u;
        sim_t s; init_at(&s,base); s.io.clock_state=UT_CLOCK_FAULT;
        s.io.now=base; gl_safety_tick(&s.link,SF_FAULT_TIMEBASE);
        inject(&s,hello(BRIDGE),base); poll(&s,base);
        for(uint32_t d=1;d<100;++d) poll(&s,base+d);
        CHECK(s.uart.stats.recoveries==0);
        /* New real RX pending must get its own 9/10ms timer, not inherit
         * the age of M2's unrelated, already-blocked timebase transaction. */
        s.io.pending=true; poll(&s,base+100u); poll(&s,base+109u);
        CHECK(s.link.status.backlog_events==0 && !s.uart.fault);
        poll(&s,base+110u);
        CHECK(s.link.status.backlog_events==1 && s.uart.fault);
        poll(&s,base+111u);
        CHECK(s.uart.stats.recoveries==1 && !s.io.pending);
        for(uint32_t d=112;d<=160;++d) poll(&s,base+d);
        CHECK(s.uart.stats.recoveries==1 && s.link.status.backlog_events==1);
        CHECK(s.uart.stats.hal_errors==0 && s.io.aborts==1);
    }
}
typedef struct {
    sim_t *s; wb_phase_t active,deny; unsigned closes, dirty_after_ut;
    bool pending_at_post, byte_before_final;
} work_t;
static wb_result_t begin_work(void *p, wb_phase_t phase)
{
    work_t *w=p; CHECK(w->s->io.locked==0 && w->active==WB_NONE && !w->s->sf.prepared);
    if (phase==WB_GL_POST && w->pending_at_post) { w->s->io.pending=true; w->pending_at_post=false; }
    if (phase==w->deny) return WB_DEFER;
    w->active=phase; return WB_ALLOW;
}
static bool end_work(void *p, wb_phase_t phase)
{
    work_t *w=p; CHECK(w->s->io.locked==0 && w->active==phase && !w->s->sf.prepared);
    if (phase==WB_GL_CLOSE) ++w->closes;
    if (phase==WB_UT_TAIL && w->dirty_after_ut) {
        w->s->io.dirty_next_pending=w->dirty_after_ut; w->dirty_after_ut=0;
    }
    if (phase==WB_UT_TAIL && w->byte_before_final) {
        w->byte_before_final=false;
        CHECK(ut_rx_isr(&w->s->uart,1,w->s->io.now));
    }
    w->active=WB_NONE; return true;
}
static void sliced_stop_report_orders(void)
{
    for (unsigned order=0;order<2;++order) {
        sim_t s; init_at(&s,0); work_t w={.s=&s};
        ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
        inject(&s,hello(BRIDGE),0);
        for (unsigned i=0;i<3;++i) {
            poll(&s,0); CHECK(s.link.status.last_ut==UT_POLL_YIELD);
            CHECK(s.link.status.commit.attempts==0 && s.link.status.offers==0);
        }
        poll(&s,0); CHECK(s.link.status.rx_hello==1 && s.link.status.offers==1);
        poll(&s,0); complete(&s,1); poll(&s,1);
        uint32_t commits=s.link.status.commit.attempts;
        proto_packet_t r=report(&s,PROTO_STOP,0);
        inject(&s,order==0?r:stop(),2); inject(&s,order==0?stop():r,2);
        for (unsigned i=0;i<20 && s.uart.head!=s.uart.tail;++i) {
            poll(&s,2);
            if (s.link.status.last_ut==UT_POLL_YIELD) CHECK(s.link.status.commit.attempts==commits);
            CHECK(!sf_current(&s.sf)->commands.have_watermark && !s.sf.prepared);
        }
        CHECK(s.uart.head==s.uart.tail && s.link.status.rx_stop==1);
        CHECK(!sf_current(&s.sf)->commands.have_neutral && s.sf.staged_count==0);
        CHECK(s.uart.slice.max_bytes<=8 && s.uart.slice.last_frames<=1 && w.active==WB_NONE);
        safe(&s);
    }
}
static void sliced_transaction_and_backlog(void)
{
    sim_t s; init_at(&s,0); work_t w={.s=&s,.deny=WB_GL_CLOSE};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    inject(&s,hello(BRIDGE),0);
    for (unsigned i=0;i<8;++i) poll(&s,0);
    CHECK(s.sf.batch_open && !s.sf.prepared && s.link.status.commit.attempts==0 && s.link.status.offers==0);
    w.deny=WB_NONE; poll(&s,0);
    CHECK(w.closes==1 && s.link.status.commit.attempts==1 && s.link.status.offers==1);
    /* Let TX complete before exercising idle partial-frame expiry. */
    poll(&s,1); complete(&s,2); poll(&s,2);
    const uint8_t partial[]={2,1}; bytes(&s,partial,sizeof partial,5);
    poll(&s,5); CHECK(s.link.rx_backlog_active && s.link.rx_backlog_since==5);
    for (uint32_t t=6;t<=14;++t) { poll(&s,t); CHECK(s.link.rx_backlog_since==5 && s.link.status.backlog_events==0); }
    poll(&s,15); CHECK(s.uart.parser.stats.gap_errors==1 && s.uart.stats.recoveries==0);
    s.io.pending=true; poll(&s,20); poll(&s,29);
    CHECK(s.link.status.backlog_events==0 && s.link.rx_backlog_since==20);
    poll(&s,30); CHECK(s.link.status.backlog_events==1 && s.uart.fault);
    poll(&s,31); CHECK(s.uart.stats.recoveries==1 && !s.link.have_hello);
    tick(&s,32); s.io.now=32; gl_safety_tick(&s.link,SF_FAULT_TIMEBASE);
    for (uint32_t t=33;t<100;++t) poll(&s,t);
    CHECK(s.uart.stats.recoveries==1 && s.link.status.backlog_events==1);
    CHECK(sf_current(&s.sf)->grants.epoch==0);
}

static void cancel_origins(void)
{
    for (unsigned after=0;after<2;++after) {
        for (unsigned origin=0;origin<GL_CANCEL_ORIGINS;++origin) {
            sim_t s; init_at(&s,0);
            uint32_t at=2;
            if (origin==GL_CANCEL_START_REJECTED) {
                inject(&s,hello(BRIDGE),0); poll(&s,0);
                s.io.now=1; (void)ut_poll(&s.uart,1,0); /* START queued, not yet routed to M2. */
                CHECK(s.io.starts==1 && !s.link.started);
                if (!after) {
                    CHECK(sf_reset(&s.sf,SEED+100u,2)==SF_OK);
                    CHECK(sf_boot_complete(&s.sf,true,2)==SF_NOT_READY);
                }
                s.io.now=at; gl_safety_tick(&s.link,after?SF_FAULT_TIMEBASE:0);
                /* Existing policy also cancels the now-dead mapping; neither
                 * request is hidden/coalesced by the diagnostics. */
                CHECK(s.link.cancel.count[GL_CANCEL_TICKET_NOT_LIVE]==1);
            } else if (origin==GL_CANCEL_TICKET_NOT_LIVE) {
                grant(&s);
                if (!after) {
                    CHECK(sf_reset(&s.sf,SEED+100u,2)==SF_OK);
                    CHECK(sf_boot_complete(&s.sf,true,2)==SF_NOT_READY);
                }
                s.io.now=at; gl_safety_tick(&s.link,after?SF_FAULT_TIMEBASE:0);
            } else {
                if (after) { s.io.now=1; gl_safety_tick(&s.link,SF_FAULT_TIMEBASE); }
                if (origin==GL_CANCEL_GENERATION_MISMATCH) {
                    /* Actual producer cursor-wrap path, without recovery cert. */
                    s.uart.head=s.uart.tail=UINT32_MAX;
                    CHECK(ut_rx_isr(&s.uart,0,at));
                    s.io.now=at; gl_safety_tick(&s.link,0);
                } else {
                    at=12; s.io.pending=true;
                    poll(&s,2); poll(&s,11);
                    CHECK(s.link.cancel.count[GL_CANCEL_RX_BACKLOG]==0);
                    poll(&s,at);
                }
            }
            safe(&s);
            CHECK(s.link.cancel.version==2 && (s.link.cancel.publish_seq&1u)==0);
            CHECK(s.link.cancel.count[origin]==1);
            gl_cancel_snapshot_t first=s.link.cancel.first;
            CHECK(first.valid && first.at_ms==at && first.origin==origin);
            CHECK(first.timebase_latched==after && ((first.fault_mask&SF_FAULT_TIMEBASE)!=0)==(after!=0));
            CHECK(first.cut.recoveries==0 && first.link_recoveries==0);
            CHECK(first.link_generation==1 && first.cut.generation==
                  (origin==GL_CANCEL_GENERATION_MISMATCH?2u:1u));
            if (origin==GL_CANCEL_START_REJECTED || origin==GL_CANCEL_TICKET_NOT_LIVE) {
                CHECK(first.mapped && first.started && !first.cancellation_requested);
                CHECK(first.ticket.transfer_id==1 && first.ticket.epoch==SEED+1);
                CHECK(first.ticket.application_generation==1 && first.ticket.seq==0);
            }
            if (origin==GL_CANCEL_START_REJECTED) CHECK(first.start_result!=GE_OK && first.event_at_ms==1);
            if (origin==GL_CANCEL_RX_BACKLOG) CHECK(first.backlog_since_ms==2 && first.cut.bytes_pending);
            if (after) CHECK(first.safety_epoch==0);
            for (unsigned i=0;i<GL_CANCEL_ORIGINS;++i) {
                uint32_t expected=i==origin || (origin==GL_CANCEL_START_REJECTED && i==GL_CANCEL_TICKET_NOT_LIVE)?1u:0u;
                CHECK(s.link.cancel.count[i]==expected);
                CHECK(s.link.cancel.before_timebase[i]==(after?0u:expected));
                CHECK(s.link.cancel.after_timebase[i]==(after?expected:0u));
            }
            poll(&s,at+1u); poll(&s,at+2u);
            CHECK(s.uart.stats.recoveries==1 && s.uart.slice.recovery_causes[7]==1);
            CHECK(s.link.cancel.count[origin]==1); /* Requests != recovery episodes. */
            /* A distinct new physical obstruction after TIMEBASE is still
             * counted and recovered, but cannot overwrite first evidence. */
            s.io.now=at+3u; gl_safety_tick(&s.link,SF_FAULT_TIMEBASE);
            s.io.pending=true; poll(&s,at+4u); poll(&s,at+14u); poll(&s,at+15u);
            gl_cancel_snapshot_t retained=s.link.cancel.first;
            CHECK(memcmp(&retained,&first,sizeof first)==0);
            CHECK(s.link.cancel.after_timebase[GL_CANCEL_RX_BACKLOG]>=1);
            CHECK(s.uart.stats.recoveries==2 && s.uart.slice.recovery_causes[7]==2);
            CHECK(sf_current(&s.sf)->grants.epoch==0);
        }
    }
    puts("TRACE CANCEL origins0..3 before/after TIMEBASE; START rejection can request two CANCELs for one recovery; immutable first snapshot");
}

static void two_completed_hellos(sim_t *s)
{
    init_at(s,0); grant(s); complete(s,4); poll(s,4);
    inject(s,hello(BRIDGE),100); poll(s,100); poll(s,101);
    complete(s,104); poll(s,104);
    CHECK(s->uart.head==58 && !s->link.mapped && s->link.started);
}
static void clean_done_before_deferred_post(void)
{
    sim_t s; two_completed_hellos(&s);
    work_t w={.s=&s,.deny=WB_GL_POST};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    uint32_t accepted=s.link.status.commit.accepted, offers=s.link.status.offers;
    inject(&s,hello(BRIDGE),243);
    for(uint32_t t=243;t<=245;++t) {
        poll(&s,t); CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.rx_backlog_since==243);
    }
    uint32_t clean=s.link.cancel.clean_before_post;
    poll(&s,246);
    CHECK(s.link.status.last_ut==UT_POLL_DONE && !s.link.rx_backlog_active);
    CHECK(s.link.cancel.clean_before_post==clean+1u && s.link.cancel.post_defer_after_clean==1);
    CHECK(s.link.cancel.last_clean.valid && s.link.cancel.last_clean.at_ms==246);
    CHECK(s.link.cancel.last_clean.cursor==87 && s.link.cancel.last_clean.generation==1);
    CHECK(s.sf.batch_open && s.sf.blocked && s.sf.blocked_at==243 && !s.sf.prepared);
    CHECK(s.link.status.commit.accepted==accepted && s.link.status.offers==offers);
    /* Clean observation is bookkeeping only; POST/transaction stayed deferred. */
    s.io.pending=true; poll(&s,252); poll(&s,253);
    CHECK(s.link.rx_backlog_active && s.link.rx_backlog_since==252);
    CHECK(s.link.cancel.count[3]==0 && s.uart.stats.recoveries==0);
    poll(&s,261); CHECK(s.link.cancel.count[3]==0);
    poll(&s,262); CHECK(s.link.cancel.count[3]==1 && s.uart.fault);
    gl_cancel_snapshot_t first=s.link.cancel.first;
    CHECK(first.at_ms==262 && first.backlog_since_ms==252);
    CHECK(first.last_clean.valid && first.last_clean.at_ms==246 && first.last_clean.cursor==87);
    poll(&s,263); CHECK(s.uart.stats.recoveries==1);
    gl_cancel_snapshot_t retained=s.link.cancel.first;
    CHECK(memcmp(&first,&retained,sizeof first)==0);
    CHECK((s.link.cancel.publish_seq&1u)==0);
    puts("TRACE clean DONE246 + POST defer -> pending252: CANCEL253 absent, CANCEL262 present; M2 blocked_at243 retained");
}
static void continuous_obstruction_not_progress(void)
{
    sim_t s; two_completed_hellos(&s);
    work_t w={.s=&s,.deny=WB_RX_FRAME};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    uint32_t clean=s.link.cancel.clean_before_post;
    inject(&s,hello(BRIDGE),243);
    for(uint32_t t=243;t<=253;++t) {
        poll(&s,t);
        CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.rx_backlog_since==243);
        if(t<253) CHECK(s.link.cancel.count[3]==0);
    }
    CHECK(s.uart.tail==86 && s.uart.head==87 && s.uart.parser.used==27);
    CHECK(s.link.cancel.count[3]==1 && s.link.cancel.first.at_ms==253);
    CHECK(s.link.cancel.first.backlog_since_ms==243 && s.link.cancel.first.cut.parser_partial);
    CHECK(s.link.cancel.clean_before_post==clean && s.link.cancel.post_defer_after_clean==0);
    CHECK(s.uart.stats.hal_errors==0 && s.uart.stats.rx_overflow==0);
    poll(&s,254); CHECK(s.uart.stats.recoveries==1);
    for(uint32_t t=255;t<=300;++t) poll(&s,t);
    CHECK(s.link.cancel.count[3]==1 && s.uart.stats.recoveries==1);
    /* Invalid-frame rejection and ongoing byte progress are not clean cuts. */
    init_at(&s,0); w=(work_t){.s=&s,.deny=WB_GL_TX};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    const uint8_t bad[]={0,5,1,0,2,1}; bytes(&s,bad,sizeof bad,243);
    for(uint32_t t=243;t<=253;++t) {
        if(t>243) { const uint8_t b=1; bytes(&s,&b,1,t); }
        poll(&s,t); CHECK(s.link.rx_backlog_since==243);
    }
    CHECK(s.uart.stats.rx_rejected==1 && s.link.cancel.count[3]==1);
    CHECK(s.link.cancel.first.at_ms==253 && s.link.cancel.clean_before_post==0);
    puts("TRACE continuous243..253: byte progress, YIELD and invalid traffic cannot restart absolute10ms timer");
}
static void final_clean_followed_by_irq_case(bool defer_post)
{
    sim_t s; two_completed_hellos(&s);
    work_t w={.s=&s,.deny=defer_post?WB_GL_POST:WB_NONE};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    inject(&s,hello(BRIDGE),243);
    for(uint32_t t=243;t<=245;++t) poll(&s,t);
    uint32_t accepted=s.link.status.commit.accepted, offers=s.link.status.offers;
    /* pending() schedules a real RX ISR on unlock of UT's FINAL cut, after
     * the clean snapshot but before GL can take its next cut. */
    w.dirty_after_ut=1; poll(&s,246);
    CHECK(s.link.status.last_ut==UT_POLL_DONE && s.uart.head==88 && s.uart.tail==87);
    printf("D1 observed after clean246/IRQ: active=%u since=%u last_clean=%u\n",
           s.link.rx_backlog_active?1u:0u,s.link.rx_backlog_since,s.link.cancel.last_clean.at_ms);
    CHECK(s.link.status.commit.accepted==accepted && s.link.status.offers==offers && !s.sf.prepared);
    CHECK(s.sf.batch_open && s.sf.blocked && s.sf.blocked_at==243);
    /* Keep the NEW byte queued by denying RX_BYTE, then allow POST. The old
     * implementation wrongly cancels at253, using the OLD start243. */
    w.deny=WB_RX_BYTE;
    poll(&s,252); poll(&s,253);
    printf("D1 observed at253: cancels=%u since=%u\n",s.link.cancel.count[3],s.link.rx_backlog_since);
    CHECK(s.link.cancel.count[3]==0);
    CHECK(s.link.rx_backlog_active && s.link.rx_backlog_since==246);
    CHECK(s.link.cancel.last_clean.at_ms==246 && s.link.cancel.last_clean.cursor==87);
    CHECK(s.link.cancel.post_defer_after_clean==(defer_post?1u:0u));
    CHECK(s.link.status.commit.accepted==accepted && s.link.status.offers==offers && !s.sf.prepared);
    poll(&s,255); CHECK(s.link.cancel.count[3]==0);
    poll(&s,256); CHECK(s.link.cancel.count[3]==1);
    CHECK(s.link.cancel.first.at_ms==256 && s.link.cancel.first.backlog_since_ms==246);
    CHECK(s.link.cancel.first.cut.cursor==88 && s.link.cancel.first.cut.bytes_pending);
    CHECK(s.link.cancel.first.last_clean.cursor==87);
    poll(&s,257); CHECK(s.uart.stats.recoveries==1);
    puts("TRACE D1: final clean246, IRQ byte246, POST defer -> no CANCEL253; new continuous episode expires256");
}
static void final_clean_followed_by_irq(void)
{
    final_clean_followed_by_irq_case(false);
    final_clean_followed_by_irq_case(true);
}
static void byte_before_final_still_continuous(void)
{
    sim_t s; two_completed_hellos(&s);
    work_t w={.s=&s,.deny=WB_GL_POST};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    inject(&s,hello(BRIDGE),243);
    for(uint32_t t=243;t<=245;++t) poll(&s,t);
    uint32_t clean=s.link.cancel.clean_before_post;
    w.byte_before_final=true; poll(&s,246);
    CHECK(s.link.status.last_ut==UT_POLL_YIELD && s.link.rx_backlog_since==243);
    CHECK(s.link.cancel.clean_before_post==clean && s.link.cancel.last_clean.at_ms==104);
    w.deny=WB_RX_BYTE; poll(&s,252); poll(&s,253);
    CHECK(s.link.cancel.first.valid && s.link.cancel.first.at_ms==253);
    CHECK(s.link.cancel.first.backlog_since_ms==243);
    puts("TRACE byte BEFORE final cut: nonclean YIELD cannot retire243, CANCEL253 remains effective (D2 not changed)");
}
static void peripheral_pending_after_final(void)
{
    sim_t s; two_completed_hellos(&s);
    work_t w={.s=&s,.deny=WB_GL_POST};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    inject(&s,hello(BRIDGE),243);
    for(uint32_t t=243;t<=245;++t) poll(&s,t);
    uint32_t accepted=s.link.status.commit.accepted, offers=s.link.status.offers;
    w.dirty_after_ut=9; poll(&s,246);
    CHECK(s.link.status.last_ut==UT_POLL_DONE && s.uart.head==87 && s.uart.tail==87);
    CHECK(s.link.rx_backlog_since==246 && s.link.cancel.last_clean.cursor==87);
    poll(&s,253); CHECK(s.link.cancel.count[3]==0);
    poll(&s,256); CHECK(s.link.cancel.first.at_ms==256);
    CHECK(s.link.cancel.first.cut.bytes_pending && s.link.cancel.first.backlog_since_ms==246);
    CHECK(s.link.status.commit.accepted==accepted && s.link.status.offers==offers && !s.sf.prepared);
    puts("TRACE peripheral pending AFTER final cut: new246 timer despite unchanged cursor; no stale-cut authority");
}
static void done_requires_fresh_clean_evidence(void)
{
    for(unsigned dirty=1;dirty<=8;++dirty) {
        sim_t s; two_completed_hellos(&s);
        work_t w={.s=&s,.deny=WB_GL_POST};
        ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
        inject(&s,hello(BRIDGE),243);
        for(uint32_t t=243;t<=245;++t) poll(&s,t);
        uint32_t clean=s.link.cancel.clean_before_post;
        w.dirty_after_ut=dirty; poll(&s,246);
        CHECK(s.link.status.last_ut==UT_POLL_DONE); /* Old snapshot precedes injection. */
        /* Byte/partial/discard after a certified boundary start a new episode;
         * none authorizes commit. Fault or changed ownership rejects it. */
        bool boundary=dirty<=3;
        CHECK(s.link.rx_backlog_active && s.link.rx_backlog_since==(boundary?246u:243u));
        CHECK(s.link.cancel.clean_before_post==clean+(boundary?1u:0u));
        CHECK(s.link.cancel.post_defer_after_clean==(boundary?1u:0u));
        CHECK(s.link.cancel.last_clean.at_ms==(boundary?246u:104u));
        CHECK(s.sf.blocked && s.sf.batch_open && !s.sf.prepared);
    }
    /* Data arriving after the new clean observation still blocks commit/offer. */
    sim_t s; two_completed_hellos(&s); work_t w={.s=&s,.deny=WB_GL_POST};
    ut_set_work_hooks(&s.uart,(work_hooks_t){&w,begin_work,end_work});
    inject(&s,hello(BRIDGE),243);
    for(uint32_t t=243;t<=245;++t) poll(&s,t);
    uint32_t accepted=s.link.status.commit.accepted, offers=s.link.status.offers;
    w.deny=WB_NONE; w.pending_at_post=true; poll(&s,246);
    CHECK(s.link.cancel.last_clean.at_ms==246 && s.link.rx_backlog_since==246);
    CHECK(s.link.rx_backlog_active && s.link.status.commit.accepted==accepted && s.link.status.offers==offers);
    CHECK(s.link.cancel.post_defer_after_clean==0 && !s.sf.prepared);
    /* A certified healthy recovery may retain historical stream_fault. */
    s.io.pending=false; ut_error_isr(&s.uart,8); poll(&s,247);
    ut_rx_cut_t c=ut_rx_cut(&s.uart);
    CHECK(c.stream_fault && c.ready && !c.active_fault);
    poll(&s,248);
    CHECK(s.link.cancel.last_clean.at_ms==248 && s.link.cancel.last_clean.recoveries==1);
    CHECK(s.link.cancel.last_clean.generation==s.link.generation);
    puts("TRACE final clean only retires physical episodes; current fault/ownership rejected; fresh RX always blocks authority");
}

static wb_result_t rx_policy_allow(void *p,wb_phase_t phase)
{ (void)phase; CHECK(((fake_t *)p)->locked==0); return WB_ALLOW; }
static bool rx_policy_end(void *p,wb_phase_t phase)
{ (void)phase; CHECK(((fake_t *)p)->locked==0); return true; }
static void rx_policy_same(sim_t *a,sim_t *b)
{
    const sf_core_t *ca=sf_current(&a->sf),*cb=sf_current(&b->sf);
#define SAME(field) CHECK(a->field==b->field)
    SAME(uart.head); SAME(uart.tail); SAME(uart.parser.used); SAME(uart.rx_generation);
    SAME(uart.tx_state); SAME(uart.active_ticket.transfer_id);
    SAME(link.status.rx_hello); SAME(link.status.rx_stop); SAME(link.status.reports_staged);
    SAME(link.status.reports_rejected); SAME(link.status.offers); SAME(link.status.completions);
    SAME(link.status.commit.accepted); SAME(link.status.commit.rejected);
    SAME(link.status.recovery_sessions); SAME(sf.active_faults); SAME(sf.staged_count);
#undef SAME
    CHECK(ca->state==cb->state && ca->command==cb->command && ca->reason==cb->reason);
    CHECK(ca->grants.epoch==cb->grants.epoch && ca->grants.reserved==cb->grants.reserved);
    CHECK(ca->commands.bridge_id==cb->commands.bridge_id && ca->commands.tx_id==cb->commands.tx_id);
    CHECK(ca->commands.have_armed==cb->commands.have_armed && ca->commands.armed_at==cb->commands.armed_at);
    CHECK(ca->commands.have_watermark==cb->commands.have_watermark && ca->commands.watermark==cb->commands.watermark);
    CHECK(memcmp(&a->uart.stats,&b->uart.stats,sizeof a->uart.stats)==0);
    CHECK(memcmp(&a->uart.slice,&b->uart.slice,sizeof a->uart.slice)==0);
    CHECK(b->uart.work.begin==NULL && b->uart.work.end==NULL);
    CHECK(b->uart.slice.last_bytes<=8 && b->uart.slice.last_frames<=1);
    safe(a); safe(b);
}
static void explicit_rx_policy_m2_equivalence(void)
{
    for(unsigned stop_first=0;stop_first<2;++stop_first) {
        sim_t a,b; init_at(&a,0); init_at(&b,0);
        ut_set_work_hooks(&a.uart,(work_hooks_t){&a.io,rx_policy_allow,rx_policy_end});
        CHECK(ut_set_rx_policy(&b.uart,UT_RX_BOUNDED)==UT_OK);
        inject(&a,hello(BRIDGE),0); inject(&b,hello(BRIDGE),0);
        for(uint32_t at=0;at<=4;++at) { poll(&a,at); poll(&b,at); rx_policy_same(&a,&b); }
        CHECK(a.io.starts==1 && b.io.starts==1); complete(&a,7); complete(&b,7);
        poll(&a,7); poll(&b,7); rx_policy_same(&a,&b);
        proto_packet_t r=report(&a,PROTO_STOP,0);
        if(stop_first) { inject(&a,stop(),8); inject(&b,stop(),8); }
        inject(&a,r,8); inject(&b,r,8);
        if(!stop_first) { inject(&a,stop(),8); inject(&b,stop(),8); }
        for(uint32_t at=8;at<=14;++at) { poll(&a,at); poll(&b,at); rx_policy_same(&a,&b); }
        CHECK(a.link.status.rx_stop==1 && b.link.status.rx_stop==1);
        ut_error_isr(&a.uart,4); ut_error_isr(&b.uart,4);
        poll(&a,15); poll(&b,15); rx_policy_same(&a,&b);
        CHECK(a.uart.stats.recoveries==1 && b.uart.rx_policy==UT_RX_BOUNDED);
        inject(&a,hello(BRIDGE+1),16); inject(&b,hello(BRIDGE+1),16);
        for(uint32_t at=16;at<=19;++at) { poll(&a,at); poll(&b,at); rx_policy_same(&a,&b); }
        gl_safety_tick(&a.link,SF_FAULT_TIMEBASE); gl_safety_tick(&b.link,SF_FAULT_TIMEBASE);
        rx_policy_same(&a,&b); CHECK(sf_current(&b.sf)->grants.epoch==0);
    }
}
static void run(const char *name,void (*fn)(void)) { fn(); ++tests; printf("PASS %s\n",name); }
int main(void)
{
    puts("M3.3B actual M1/M2/UT/link with fake UART/clock; NO board timing measurements");
    run("missing peer and 199/200ms+ silence remain non-authoritative",no_peer);
    run("M2 20ms cadence and exact ticket/token START/TC ownership",period_and_tickets);
    run("silent Hand beyond200ms, continued PROBE with bounded M2 slots",silent_hand_bounded_table);
    run("REPORT before/after TC, raw timestamp, discard without authority",tc_before_report);
    run("timely TC history precedes delayed current-time Safety evaluation",timely_tc_delayed_drain);
    run("buffered REPORT received before TC cannot gain later eligibility",report_waiting_before_tc);
    run("HAL BUSY preserves CREATED until queue deadline, no token reuse",busy_and_queue_expiry);
    run("START failure, TX age9/10ms, late callback after recovery",tx_failure_and_timeout);
    run("STOP/REPORT both batch orders and STOP without grant/identity",stop_priority);
    run("CRC/COBS/version/source/schema/length/epoch/sequence rejection",schema_crc_ingress);
    run("same-batch duplicate and grant TTL79/80, no freshness",ttl_and_duplicate);
    run("overflow, stale data and repeated HAL-error recoveries",stream_recovery);
    run("parser gap9/10 and continuous RX pending backlog",backlog_and_gap);
    run("Bridge change cancels pending/active TX before late callback",binding_change_cancels);
    run("reset/new seed retains generations, time fault invalidates epoch",reset_reseed_time_fault);
    run("tick wrap and electrical GRANT loopback is not peer traffic",tick_wrap_and_loopback);
    run("invalid APIs and local ACK cannot bypass guard",invalid_api_and_guard);
    run("post-unlock error is propagated before offer, historical faults stay diagnostic",post_unlock_fault_health);
    run("one FE plus latched time fault cannot repeat clean-RX HAL recovery",time_fault_no_recovery_storm);
    run("clock retry with clean RX is not transport backlog",clock_retry_is_not_rx_backlog);
    run("new RX pending gets its own9/10ms timer after time fault, including wrap",fresh_rx_backlog_after_time_fault);
    run("sliced HELLO and STOP/REPORT orders never commit an unfinished cut",sliced_stop_report_orders);
    run("transaction defer, partial expiry, retained backlog timer and one recovery",sliced_transaction_and_backlog);
    run("four CANCEL callsites before/after TIMEBASE, request vs episode and immutable first snapshot",cancel_origins);
    run("clean DONE246 is retained before POST defer; new252 episode expires262",clean_done_before_deferred_post);
    run("continuous obstruction243..253, YIELD, invalid traffic and progress retain deadline",continuous_obstruction_not_progress);
    run("D1 final clean then IRQ starts a new backlog episode; never permission",final_clean_followed_by_irq);
    run("byte before final cut keeps old continuous backlog deadline",byte_before_final_still_continuous);
    run("peripheral pending after final clean starts new timer without authority",peripheral_pending_after_final);
    run("certified boundary vs fresh authority; fault/generation/recovery checks",done_requires_fresh_clean_evidence);
    run("explicit bounded RX/no hooks matches advanced slicing for STOP/REPORT, TX, recovery and M2",explicit_rx_policy_m2_equivalence);
    printf("RESULT: %u grant-link tests passed, 0 failed, %u checks\n",tests,checks);
    return 0;
}

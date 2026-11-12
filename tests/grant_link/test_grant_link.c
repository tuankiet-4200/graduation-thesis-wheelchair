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
}
static uint32_t now(void *p) { return ((fake_t *)p)->now; }
static ut_clock_state_t commit_clock(void *p,uint32_t at)
{
    fake_t *f=p; (void)at; ++f->commit_clock_calls;
    if(f->error_after_commit && f->commit_clock_calls==2) f->error_on_unlock=true;
    return UT_CLOCK_VALID;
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
static bool pending(void *p) { CHECK(((fake_t *)p)->locked==1); return ((fake_t *)p)->pending; }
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
    CHECK(s.sf.blocked && s.uart.parser.used!=0);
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
    printf("RESULT: %u grant-link tests passed, 0 failed, %u checks\n",tests,checks);
    return 0;
}

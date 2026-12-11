#include "rx_commit.h"
#include "cobs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BRIDGE UINT64_C(0xb001)
#define HAND UINT64_C(0xa001)
#define SEED UINT64_C(0x1234)
static unsigned tests, checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
typedef enum { NO_HOOK, BEFORE_LOCK, DURING_CLOCK, ON_UNLOCK, TICK_DURING_CLOCK,
               ERROR_ON_UNLOCK } hook_t;
typedef struct {
    uint32_t now, mask, cycles, clock_calls, writes_before, starts;
    bool gate_active, pending, deferred_stop;
    hook_t hook;
    ut_clock_state_t clock_state;
    const uint8_t *wire;
    uint64_t id;
} fake_t;
typedef struct {
    safety_fsm_t sf;
    uart_transport_t uart;
    rx_commit_t commit;
    rc_status_t status;
    fake_t io;
    sf_result_t last_rx;
} sim_t;

static proto_packet_t stop_packet(void)
{ return (proto_packet_t){.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE}; }
static void safe(const sim_t *s)
{
    CHECK(s->sf.output_inhibited && !s->sf.motor.output.enabled);
    CHECK(s->sf.motor.output.left==0 && s->sf.motor.output.right==0);
    for(size_t i=0;i<s->sf.motor.count;++i) CHECK(!s->sf.motor.history[i].enabled);
}
static void inject(sim_t *s,proto_packet_t p,uint32_t at)
{
    CHECK(s->io.mask==0);
    uint8_t b[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&p,b,sizeof b,&n)==PROTO_OK);
    for(size_t i=0;i<n;++i) CHECK(ut_rx_isr(&s->uart,b[i],at));
}
static uint32_t lock(void *context)
{
    sim_t *s=context; uint32_t saved=s->io.mask; s->io.mask=1; s->io.cycles+=2;
    return saved;
}
static void unlock(void *context,uint32_t key)
{
    sim_t *s=context;
    if(s->io.gate_active) CHECK(s->sf.motor.writes==s->io.writes_before);
    s->io.cycles+=2; s->io.mask=key;
    if(key==0 && s->io.gate_active && s->io.hook==ERROR_ON_UNLOCK) {
        s->io.hook=NO_HOOK;
        ut_error_isr(&s->uart,8); /* Error ISR after C1, before RC finish. */
    }
    if(key==0 && (s->io.deferred_stop || (s->io.gate_active && s->io.hook==ON_UNLOCK))) {
        s->io.deferred_stop=false; s->io.pending=false; s->io.hook=NO_HOOK;
        inject(s,stop_packet(),s->io.now); /* ISR runs only after PRIMASK restore. */
    }
}
static uint32_t now(void *context) { return ((sim_t *)context)->io.now; }
static uint32_t cycles(void *context)
{
    sim_t *s=context;
    if(s->io.gate_active && s->io.hook==BEFORE_LOCK && s->io.mask==0) {
        s->io.hook=NO_HOOK; inject(s,stop_packet(),s->io.now);
    }
    return s->io.cycles;
}
static ut_clock_state_t clock_state(void *context,uint32_t at)
{
    sim_t *s=context; CHECK(s->io.mask==1 && at==s->io.now);
    s->io.cycles+=3; ++s->io.clock_calls;
    if(s->io.hook==DURING_CLOCK && s->io.clock_calls==2) {
        s->io.pending=true; s->io.deferred_stop=true; s->io.hook=NO_HOOK;
    }
    if(s->io.hook==TICK_DURING_CLOCK && s->io.clock_calls==2) return UT_CLOCK_RETRY;
    return s->io.clock_state;
}
static ut_port_result_t tx(void *context,const uint8_t *b,size_t n,uint64_t id)
{
    sim_t *s=context; CHECK(s->io.mask==1 && n>0 && b!=NULL && s->io.wire==NULL);
    s->io.wire=b; s->io.id=id; ++s->io.starts; return UT_PORT_OK;
}
static ut_port_result_t arm(void *context) { CHECK(((sim_t *)context)->io.mask==1); return UT_PORT_OK; }
static ut_port_result_t quiesce(void *context)
{
    sim_t *s=context; CHECK(s->io.mask==0); s->io.wire=NULL; s->io.pending=false; return UT_PORT_OK;
}
static bool pending(void *context) { CHECK(((sim_t *)context)->io.mask==1); return ((sim_t *)context)->io.pending; }
static ge_token_t ticket_token(ut_ticket_t t) { return (ge_token_t){t.epoch,t.application_generation,t.seq}; }
static void drain(sim_t *s)
{
    ut_tx_event_t e;
    for(unsigned i=0;i<UT_TX_EVENTS && ut_take_tx_event(&s->uart,&e);++i) {
        ge_result_t result=e.type==UT_EVENT_START ? sf_tx_start(&s->sf,ticket_token(e.ticket),e.at_ms,GE_START_ACCEPTED) :
            e.type==UT_EVENT_TC ? sf_tx_tc(&s->sf,ticket_token(e.ticket),e.at_ms) : sf_tx_fail(&s->sf,ticket_token(e.ticket),e.at_ms);
        CHECK(result==GE_OK || result==GE_TX_UNCERTAIN || result==GE_STALE);
    }
}
static void frame(void *context,const ut_frame_t *f)
{
    sim_t *s=context; CHECK(s->io.mask==0);
    drain(s);
    s->last_rx=rc_receive(&s->commit,f->raw,f->length,f->ingress,f->at_ms,s->io.now);
}
static void poll(sim_t *s,uint32_t at)
{
    s->io.now=at; drain(s); ut_poll(&s->uart,at,UT_RX_BUDGET); drain(s); safe(s);
}
static sf_result_t commit_now(sim_t *s)
{
    s->io.clock_calls=0; s->io.gate_active=true; s->io.writes_before=s->sf.motor.writes;
    sf_result_t result=rc_commit(&s->commit);
    s->io.gate_active=false;
    safe(s); return result;
}
static void close_batch(sim_t *s)
{ CHECK(rc_prepare(&s->commit)==SF_OK); CHECK(commit_now(s)==SF_OK); }
static void init_at(sim_t *s,uint32_t at)
{
    memset(s,0,sizeof *s); s->io.now=at;
    CHECK(sf_init(&s->sf,SEED,at)==SF_OK && sf_boot_complete(&s->sf,true,at)==SF_OK);
    ut_port_t p={s,lock,unlock,now,tx,arm,quiesce,pending};
    CHECK(ut_init(&s->uart,&p,NULL,NULL)==UT_OK);
    ut_configure_commit_clock(&s->uart,clock_state,cycles);
    CHECK(rc_init(&s->commit,&s->sf,&s->uart,&s->status));
    ut_set_frame_handler(&s->uart,frame,s);
    /* Explicitly trusted mock UART peer, HOST ONLY. No production permission API. */
    proto_packet_t h={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    h.body.hello.bridge_boot_id=BRIDGE; inject(s,h,at); poll(s,at); close_batch(s);
    CHECK(sf_current(&s->sf)->state==SF_WAIT_NEUTRAL && s->sf.active_faults==0);
}
static ge_token_t issue(sim_t *s,uint32_t at)
{
    s->io.now=at;
    ge_token_t t; proto_packet_t p;
    CHECK(sf_offer_grant(&s->sf,at,&t,&p)==GE_OK);
    ut_ticket_t ticket; CHECK(ut_send(&s->uart,&p,t.generation,&ticket)==UT_OK);
    poll(s,at); CHECK(sf_current(&s->sf)->grants.tx_busy);
    return t;
}
static void tc(sim_t *s,uint32_t at)
{ CHECK(s->io.wire!=NULL); s->io.wire=NULL; ut_tx_tc_isr(&s->uart,s->io.id,at); }
static proto_packet_t report(ge_token_t t,uint8_t command,uint8_t flags)
{
    proto_packet_t p={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,.epoch=t.epoch,.seq=t.seq};
    p.body.report.tx_boot_id=HAND; p.body.report.command_id=command; p.body.report.flags=flags;
    return p;
}
static void response(sim_t *s,ge_token_t t,uint32_t at,uint8_t command,uint8_t flags)
{ inject(s,report(t,command,flags),at); poll(s,at); CHECK(s->last_rx==SF_STAGED); }
static ge_token_t pending_neutral(sim_t *s)
{
    init_at(s,0); ge_token_t t=issue(s,0); tc(s,3); poll(s,3);
    response(s,t,4,PROTO_STOP,0); CHECK(rc_prepare(&s->commit)==SF_OK);
    CHECK(sf_current(&s->sf)->state==SF_WAIT_NEUTRAL && sf_current(&s->sf)->commands.tx_id==0);
    return t;
}
static void armed(sim_t *s)
{
    (void)pending_neutral(s); CHECK(commit_now(s)==SF_OK);
    ge_token_t t=issue(s,20); tc(s,23); poll(s,23);
    response(s,t,24,PROTO_STOP,PROTO_ARM_EDGE); close_batch(s);
    CHECK(sf_current(&s->sf)->state==SF_ARMED_IDLE && sf_current(&s->sf)->commands.armed_at==20);
}
static ge_token_t moving(sim_t *s)
{
    armed(s); ge_token_t t=issue(s,40); tc(s,43); poll(s,43);
    response(s,t,44,PROTO_FORWARD,PROTO_ENABLE_HELD); close_batch(s);
    CHECK(sf_current(&s->sf)->state==SF_MOVING && sf_current(&s->sf)->commands.armed_at==40);
    return t;
}
static void valid_commit_inhibited(void)
{
    sim_t s; (void)moving(&s);
    CHECK(sf_current(&s.sf)->commands.tx_id==HAND && sf_current(&s.sf)->commands.watermark==2);
    CHECK(s.status.accepted==4 && s.status.rejected==0 && s.sf.committed==4);
    CHECK(s.status.decision_ms==44);
    CHECK(s.status.output_inhibited==1 && s.status.state==SF_MOVING);
    puts("TRACE mock peer: neutral->ARM edge->RUN commit, internal MOVING, watermark2, physical output=(0,0,0)");
}
static void stop_before_prepare(void)
{
    for(unsigned order=0;order<2;++order) {
        sim_t s; init_at(&s,0); ge_token_t t=issue(&s,0); tc(&s,3); poll(&s,3);
        inject(&s,order==0?report(t,PROTO_STOP,0):stop_packet(),4);
        inject(&s,order==0?stop_packet():report(t,PROTO_STOP,0),4); poll(&s,4); close_batch(&s);
        CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && !sf_current(&s.sf)->commands.have_neutral);
        CHECK(s.status.stop_events==1 && sf_current(&s.sf)->commands.tx_id==0);
    }
}
static void stop_after_prepare(void)
{
    sim_t s; (void)pending_neutral(&s); uint32_t accepted=s.status.accepted;
    inject(&s,stop_packet(),5); s.io.now=5;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_RX_CHANGED && s.status.accepted==accepted);
    poll(&s,5); close_batch(&s);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && s.status.stop_events==1);
    (void)pending_neutral(&s);
    uint8_t raw[PROTO_RAW_MAX]; size_t len; proto_packet_t stop=stop_packet();
    CHECK(proto_raw_encode(&stop,raw,sizeof raw,&len)==PROTO_OK);
    CHECK(rc_receive(&s.commit,raw,len,PROTO_STM32_FROM_BRIDGE_UART,5,5)==SF_RESTRICTED);
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_PREPARED_CHANGED);
}
static void stop_beyond_rx_budget(void)
{
    sim_t s; init_at(&s,0); ge_token_t t=issue(&s,0); tc(&s,3); poll(&s,3);
    for(unsigned i=0;i<4;++i) inject(&s,report(t,PROTO_STOP,0),4);
    inject(&s,stop_packet(),4); poll(&s,4); /* 145 bytes total, first slice128. */
    CHECK(s.uart.head-s.uart.tail==17 && s.sf.staged_count==1);
    CHECK(rc_prepare(&s.commit)==SF_NOT_CLOSED && s.status.accepted==1);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && sf_current(&s.sf)->commands.tx_id==0);
    poll(&s,4); close_batch(&s);
    CHECK(s.status.stop_events==1 && sf_current(&s.sf)->commands.tx_id==0);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && !sf_current(&s.sf)->commands.have_neutral);
}
static void uart_error_after_prepare(void)
{
    sim_t s; (void)pending_neutral(&s); ut_error_isr(&s.uart,8);
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_STREAM && s.status.transport_races==1);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && (s.sf.active_faults&SF_FAULT_RX_STREAM)!=0);
    CHECK(!sf_current(&s.sf)->commands.have_neutral);
}
static void overflow_after_prepare(void)
{
    sim_t s; (void)pending_neutral(&s);
    for(unsigned i=0;i<256;++i) CHECK(ut_rx_isr(&s.uart,1,5));
    CHECK(!ut_rx_isr(&s.uart,1,5)); CHECK(commit_now(&s)==SF_RETRY);
    CHECK(s.uart.stats.rx_overflow==1 && s.status.reason==RC_STREAM && s.status.accepted==1);
}
static void recovery_after_prepare(void)
{
    sim_t s; (void)pending_neutral(&s); ut_error_isr(&s.uart,8); poll(&s,5);
    CHECK(s.uart.stats.recoveries==1 && s.uart.ready && s.uart.rx_generation==2);
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_GENERATION);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && !sf_current(&s.sf)->commands.have_neutral);
    sf_transport_recovered(&s.sf,5); sf_set_faults(&s.sf,0,5);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED); /* repair/clear is never ACK */
}
static void ttl_at_commit(void)
{
    for(uint32_t decision=79;decision<=80;++decision) {
        sim_t s; init_at(&s,0); ge_token_t t=issue(&s,0); tc(&s,3); poll(&s,3);
        response(&s,t,78,PROTO_STOP,0); CHECK(rc_prepare(&s.commit)==SF_OK);
        s.io.now=decision; sf_result_t result=commit_now(&s);
        if(decision==79) CHECK(result==SF_OK && sf_current(&s.sf)->state==SF_WAIT_ARM);
        else CHECK(result==SF_RETRY && s.status.reason==RC_DEADLINE && !sf_current(&s.sf)->commands.have_neutral);
    }
    puts("TRACE TTL decision79 accepted, decision80 rejected; no receive-time freshness extension");
}
static void safety_timeout_before_commit(void)
{
    sim_t s; armed(&s); ge_token_t t=issue(&s,180); tc(&s,183); poll(&s,183);
    response(&s,t,219,PROTO_FORWARD,PROTO_ENABLE_HELD); CHECK(rc_prepare(&s.commit)==SF_OK);
    s.io.now=220; CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_DEADLINE);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && sf_current(&s.sf)->reason==SAFE_LINK_TIMEOUT);
    CHECK(s.status.deadline_rejects==1 && !sf_current(&s.sf)->commands.have_armed);
}
static void before_equal_after_tc(void)
{
    for(uint32_t receive=2;receive<=4;++receive) {
        sim_t s; init_at(&s,0); ge_token_t t=issue(&s,0);
        inject(&s,report(t,PROTO_STOP,0),receive); tc(&s,3); poll(&s,5);
        if(receive<=3) CHECK(s.last_rx==SF_REJECT_TOKEN && s.sf.staged_count==0);
        else CHECK(s.last_rx==SF_STAGED);
        close_batch(&s);
        CHECK(sf_current(&s.sf)->state==(receive<=3?SF_WAIT_NEUTRAL:SF_WAIT_ARM));
    }
}
static void expired_duplicate_replay(void)
{
    sim_t s; ge_token_t t=pending_neutral(&s); CHECK(commit_now(&s)==SF_OK);
    inject(&s,report(t,PROTO_STOP,0),5); poll(&s,5); CHECK(s.last_rx==SF_REJECT_TOKEN);
    proto_packet_t bad=report(t,PROTO_STOP,0); ++bad.epoch; inject(&s,bad,6); poll(&s,6);
    bad=report(t,PROTO_STOP,0); ++bad.seq; inject(&s,bad,6); poll(&s,6);
    CHECK(s.status.token_or_replay_rejects==3 && sf_current(&s.sf)->commands.watermark==0);
    init_at(&s,0); t=issue(&s,0); tc(&s,3); poll(&s,3);
    inject(&s,report(t,PROTO_STOP,0),80); poll(&s,80);
    CHECK(s.last_rx==SF_REJECT_TOKEN && s.status.token_or_replay_rejects==1);
    CHECK(!sf_current(&s.sf)->commands.have_neutral);
}
static void invalid_wire_and_stop_source(void)
{
    sim_t s; init_at(&s,0);
    uint8_t raw[PROTO_RAW_MAX]; size_t n; proto_packet_t stop=stop_packet();
    CHECK(proto_raw_encode(&stop,raw,sizeof raw,&n)==PROTO_OK);
    for(unsigned kind=0;kind<4;++kind) {
        uint8_t bad[PROTO_RAW_MAX]; memcpy(bad,raw,n);
        if(kind==0) bad[n-1u]^=1; /* broken CRC */
        else {
            if(kind==1) bad[2]=PROTO_BRIDGE;
            if(kind==2) bad[0]=2;
            if(kind==3) bad[3]=1;
            uint16_t crc; CHECK(proto_crc16(bad,n-2u,&crc)==PROTO_OK);
            bad[n-2u]=(uint8_t)crc; bad[n-1u]=(uint8_t)(crc>>8);
        }
        uint8_t b[PROTO_UART_MAX]; size_t len; b[0]=0;
        CHECK(proto_cobs_encode(bad,n,b+1,sizeof b-2u,&len)==PROTO_OK); b[len+1u]=0;
        for(size_t i=0;i<len+2u;++i) CHECK(ut_rx_isr(&s.uart,b[i],4));
        poll(&s,4);
    }
    CHECK(s.uart.stats.rx_rejected==4 && s.status.stop_events==0 && s.uart.stats.hal_errors==0);
    CHECK(rc_receive(&s.commit,raw,n,PROTO_BRIDGE_FROM_HAND_RF,4,4)==SF_REJECT_WIRE);
    CHECK(s.status.stop_events==0 && sf_current(&s.sf)->state==SF_WAIT_NEUTRAL);
}
static void reset_reseed_pending(void)
{
    sim_t s; ge_token_t old=pending_neutral(&s);
    CHECK(sf_reset(&s.sf,SEED+100,5)==SF_OK && sf_boot_complete(&s.sf,true,5)==SF_OK);
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_PREPARED_CHANGED);
    CHECK(s.sf.output_inhibited && s.sf.atomic_commit && sf_current(&s.sf)->commands.bridge_id==0);
    CHECK(sf_current(&s.sf)->grants.epoch==SEED+100);
    inject(&s,report(old,PROTO_STOP,0),6); poll(&s,6); CHECK(s.last_rx==SF_REJECT_TOKEN);
}
static void critical_races(void)
{
    for(unsigned kind=BEFORE_LOCK;kind<=DURING_CLOCK;++kind) {
        sim_t s; (void)pending_neutral(&s); s.io.hook=(hook_t)kind;
        CHECK(commit_now(&s)==SF_RETRY);
        CHECK(s.status.reason==(kind==BEFORE_LOCK?RC_RX_CHANGED:RC_NOT_CLOSED));
        CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL);
        poll(&s,4); close_batch(&s); CHECK(s.status.stop_events==1);
    }
    sim_t s; (void)pending_neutral(&s); s.io.hook=ON_UNLOCK;
    CHECK(commit_now(&s)==SF_OK && sf_current(&s.sf)->state==SF_WAIT_ARM);
    CHECK(s.uart.head!=s.uart.tail); poll(&s,4); close_batch(&s);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && s.status.stop_events==1);
    puts("TRACE ISR pending before/final cut rejects; arrival on unlock belongs next cut, STOP still disables at same tick");
}
static void unavailable_inconsistent_snapshot(void)
{
    sim_t s; (void)pending_neutral(&s); ut_configure_commit_clock(&s.uart,NULL,NULL);
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_NOT_CONFIGURED);
    CHECK(sf_current(&s.sf)->commands.tx_id==0);
    (void)pending_neutral(&s); s.io.pending=true;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_NOT_CLOSED);
    s.io.pending=false;
    (void)pending_neutral(&s); s.io.mask=1;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_CONTEXT && s.io.mask==1);
    s.io.mask=0; CHECK(!s.sf.prepared);
}
static void error_immediately_after_unlock(void)
{
    sim_t s; (void)moving(&s);
    ge_token_t t=issue(&s,80); tc(&s,83); poll(&s,83);
    response(&s,t,84,PROTO_REVERSE,PROTO_ENABLE_HELD);
    CHECK(rc_prepare(&s.commit)==SF_OK);
    s.io.hook=ERROR_ON_UNLOCK;
    CHECK(commit_now(&s)==SF_OK); /* Valid at C1, error is a later event. */
    CHECK(s.uart.fault && !s.uart.ready && s.uart.stats.hal_errors==1);
    CHECK(sf_current(&s.sf)->state==SF_MOVING && sf_current(&s.sf)->command==PROTO_REVERSE);
    CHECK(s.status.accepted==5 && !s.sf.finish_pending);
    /* Match the GL post-unlock health propagation, outside the producer lock. */
    sf_set_faults(&s.sf,s.sf.active_faults|SF_FAULT_RX_STREAM,85);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    CHECK(!sf_current(&s.sf)->commands.have_armed);
    safe(&s);
    puts("TRACE error on unlock: valid C1 decision, inhibited finish, then fault revokes authority; no output pulse");
}
static void finish_after_restrictive_event(void)
{
    sim_t s; (void)moving(&s);
    ge_token_t t=issue(&s,80); tc(&s,83); poll(&s,83);
    response(&s,t,84,PROTO_REVERSE,PROTO_ENABLE_HELD);
    CHECK(rc_prepare(&s.commit)==SF_OK);
    uint32_t bank=s.sf.live_bank, writes=s.sf.motor.writes;
    CHECK(sf_commit_validate(&s.sf,s.sf.prepared_cut,84)==SF_COMMIT_VALID);
    CHECK(sf_commit_publish(&s.sf,84)==SF_OK);
    CHECK(s.sf.live_bank==(bank^1u) && s.sf.motor.writes==writes);
    CHECK(sf_current(&s.sf)->command==PROTO_REVERSE);
    sf_set_faults(&s.sf,SF_FAULT_ESTOP,84);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    sf_commit_finish(&s.sf,84);
    CHECK(s.sf.motor.output.reason==sf_current(&s.sf)->reason && !s.sf.finish_pending);
    writes=s.sf.motor.writes;
    sf_commit_finish(&s.sf,84); /* A completed finish cannot replay a trial. */
    CHECK(s.sf.motor.writes==writes && sf_current(&s.sf)->command==PROTO_STOP);
    safe(&s);
}
static void clock_retry_fault_regression(void)
{
    sim_t s; (void)pending_neutral(&s); s.io.clock_state=UT_CLOCK_RETRY;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_CLOCK_RETRY && s.sf.active_faults==0);
    (void)pending_neutral(&s); s.io.clock_state=UT_CLOCK_FAULT;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_TIMEBASE && sf_current(&s.sf)->grants.epoch==0);
    (void)pending_neutral(&s); s.io.now=3;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_TIMEBASE && sf_current(&s.sf)->grants.epoch==0);
}
static void pending_tx_event(void)
{
    sim_t s; init_at(&s,0); ge_token_t first=issue(&s,0); tc(&s,3); poll(&s,3);
    (void)issue(&s,20); response(&s,first,21,PROTO_STOP,0); CHECK(rc_prepare(&s.commit)==SF_OK);
    tc(&s,23); s.io.now=23;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_TX_EVENTS);
    poll(&s,23); close_batch(&s); CHECK(sf_current(&s.sf)->state==SF_WAIT_ARM);
}
static void tick_pending_during_gate(void)
{
    sim_t s; (void)pending_neutral(&s); s.io.hook=TICK_DURING_CLOCK;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_CLOCK_RETRY);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && s.sf.active_faults==0);
    CHECK(s.io.clock_calls==2 && s.status.accepted==1);
}
static void external_fault_after_prepare(void)
{
    sim_t s; (void)pending_neutral(&s);
    sf_set_faults(&s.sf,SF_FAULT_ESTOP,5); s.io.now=5;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_PREPARED_CHANGED);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && s.sf.active_faults==SF_FAULT_ESTOP);
    CHECK(!sf_current(&s.sf)->commands.have_neutral);
}
static void tx_and_backlog_deadline(void)
{
    sim_t s; init_at(&s,0); (void)issue(&s,0);
    CHECK(rc_prepare(&s.commit)==SF_OK); s.io.now=10;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_DEADLINE);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && !sf_current(&s.sf)->grants.transport_ok);
    init_at(&s,0); ge_token_t t=issue(&s,0); tc(&s,3); poll(&s,3);
    s.io.pending=true; s.io.now=4; CHECK(rc_prepare(&s.commit)==SF_NOT_CLOSED);
    s.io.pending=false; response(&s,t,13,PROTO_STOP,0); CHECK(rc_prepare(&s.commit)==SF_OK);
    s.io.now=14; CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_DEADLINE);
    CHECK(sf_current(&s.sf)->reason==SAFE_RX_BACKLOG && sf_current(&s.sf)->state==SF_FAULT_LATCHED);
}
static void ack_neutral_expires_at_commit(void)
{
    sim_t s; init_at(&s,0); sf_set_faults(&s.sf,SF_FAULT_ESTOP,0); sf_set_faults(&s.sf,0,0);
    close_batch(&s);
    ge_token_t t=issue(&s,0); tc(&s,3); poll(&s,3); response(&s,t,4,PROTO_STOP,0); close_batch(&s);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && sf_current(&s.sf)->commands.have_neutral);
    s.io.now=79; sf_ack_input(&s.sf,true,79); CHECK(s.sf.ack_pending);
    uint64_t epoch=sf_current(&s.sf)->grants.epoch;
    CHECK(rc_prepare(&s.commit)==SF_OK); s.io.now=80;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_DEADLINE);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && sf_current(&s.sf)->grants.epoch==epoch);
    close_batch(&s); CHECK(!s.sf.ack_pending);
}
static void invalid_traffic_cannot_refresh(void)
{
    sim_t s; ge_token_t t=moving(&s);
    proto_packet_t p=report(t,PROTO_FORWARD,PROTO_ENABLE_HELD);
    uint8_t raw[PROTO_RAW_MAX],wire[PROTO_UART_MAX]; size_t n,encoded;
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); raw[n-1u]^=1;
    wire[0]=0; CHECK(proto_cobs_encode(raw,n,wire+1,sizeof wire-2u,&encoded)==PROTO_OK);
    wire[encoded+1u]=0;
    for(uint32_t at=45;at<=240;at+=5) {
        for(size_t i=0;i<encoded+2u;++i) CHECK(ut_rx_isr(&s.uart,wire[i],at));
        poll(&s,at); sf_tick(&s.sf,at); /* sole simulated periodic Safety owner */
        if(at<240) CHECK(sf_current(&s.sf)->commands.armed_at==40 && sf_current(&s.sf)->state==SF_MOVING);
        safe(&s);
    }
    CHECK(s.uart.stats.rx_rejected==40 && sf_current(&s.sf)->reason==SAFE_LINK_TIMEOUT);
    CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED && !sf_current(&s.sf)->commands.have_armed);
}
static void fault_latch_ack_rearm(void)
{
    sim_t s; ge_token_t old=moving(&s);
    sf_set_faults(&s.sf,SF_FAULT_ESTOP,45); s.io.now=45;
    sf_ack_input(&s.sf,true,45); close_batch(&s);
    sf_set_faults(&s.sf,0,46); CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    ge_token_t probe=issue(&s,60); tc(&s,63); poll(&s,63);
    response(&s,probe,64,PROTO_STOP,0); close_batch(&s);
    sf_ack_input(&s.sf,true,64); close_batch(&s); CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    s.io.now=65; sf_ack_input(&s.sf,false,65); close_batch(&s);
    s.io.now=66; sf_ack_input(&s.sf,true,66); close_batch(&s);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL && !sf_current(&s.sf)->commands.have_neutral);
    inject(&s,report(old,PROTO_FORWARD,PROTO_ENABLE_HELD),67); poll(&s,67); CHECK(s.last_rx==SF_REJECT_TOKEN);
    close_batch(&s); /* Even a rejected frame opens an RX classification batch. */
    probe=issue(&s,80); tc(&s,83); poll(&s,83);
    response(&s,probe,84,PROTO_STOP,PROTO_ARM_EDGE); close_batch(&s);
    CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL); /* old/held ARM on PROBE cannot rearm */
    probe=issue(&s,100); tc(&s,103); poll(&s,103); response(&s,probe,104,PROTO_STOP,0); close_batch(&s);
    probe=issue(&s,120); tc(&s,123); poll(&s,123); response(&s,probe,124,PROTO_STOP,PROTO_ARM_EDGE); close_batch(&s);
    CHECK(sf_current(&s.sf)->state==SF_ARMED_IDLE && sf_current(&s.sf)->command==PROTO_STOP);
    puts("TRACE latch survives fault-clear/early-held ACK; fresh neutral + released/new ACK -> WAIT_NEUTRAL; new neutral/ARM required");
}
static void tick_cycle_wrap_and_measurement(void)
{
    sim_t s; uint32_t base=UINT32_MAX-2u; init_at(&s,base); ge_token_t t=issue(&s,base);
    tc(&s,0); poll(&s,0); response(&s,t,1,PROTO_STOP,0); CHECK(rc_prepare(&s.commit)==SF_OK);
    s.io.now=2; s.io.cycles=UINT32_MAX-3u;
    CHECK(commit_now(&s)==SF_OK && sf_current(&s.sf)->state==SF_WAIT_ARM);
    CHECK(s.status.last_body_cycles==6 && s.status.last_bracket_cycles==10 && s.status.timing_valid==1);
    puts("TRACE fake port costs: masked body6 cycles, inclusive bracket10 cycles across wrap; NOT ARM WCET");
}
static void invalid_api(void)
{
    sim_t s; init_at(&s,0);
    CHECK(!rc_init(NULL,&s.sf,&s.uart,&s.status) && !rc_init(&s.commit,&s.sf,&s.uart,&s.status));
    CHECK(rc_prepare(NULL)==SF_ARGUMENT && rc_commit(NULL)==SF_ARGUMENT);
    CHECK(rc_receive(NULL,NULL,0,PROTO_STM32_FROM_BRIDGE_UART,0,0)==SF_ARGUMENT);
    CHECK(sf_commit_publish(&s.sf,0)==SF_RETRY && sf_commit_validate(NULL,(sf_rx_cut_t){0},0)==SF_COMMIT_MODE);
    CHECK(ut_commit_gate(NULL,(ut_rx_cut_t){0},NULL,NULL,NULL).result==UT_GATE_DISABLED);
    sf_commit_cancel(NULL); sf_commit_abort(NULL,0); sf_commit_finish(NULL,0); sf_inhibit_output(NULL,0);
    (void)pending_neutral(&s); s.sf.atomic_commit=false;
    CHECK(commit_now(&s)==SF_RETRY && s.status.reason==RC_MODE);
}
static void run(const char *name,void (*fn)(void)) { fn(); ++tests; printf("PASS %s\n",name); }
int main(void)
{
    puts("M3.3C isolated authorized MOCK peer, actual M1/M2/UT/gate, physical inhibit always ON");
    run("valid neutral/ARM/RUN commits with internal MOVING and output zero",valid_commit_inhibited);
    run("STOP before prepare in both wire orders",stop_before_prepare);
    run("STOP in RX or classified after prepare prevents activation",stop_after_prepare);
    run("STOP beyond128-byte RX slice blocks ordinary commit until classified",stop_beyond_rx_budget);
    run("UART error after prepare",uart_error_after_prepare);
    run("RX ring overflow after prepare",overflow_after_prepare);
    run("quiescent recovery/generation change before commit",recovery_after_prepare);
    run("TTL79/80 at exact commit, no receive-time refresh",ttl_at_commit);
    run("old armed199/200ms deadline beats fresh trial REPORT",safety_timeout_before_commit);
    run("buffered REPORT before/equal/after TC timestamp",before_equal_after_tc);
    run("duplicate, epoch/seq/token replay and expired REPORT",expired_duplicate_replay);
    run("CRC/schema/version/source/ingress cannot create STOP",invalid_wire_and_stop_source);
    run("reset/reseed invalidates pending decision and preserves inhibit",reset_reseed_pending);
    run("masked ISR arrival, final cut and post-cut same-tick STOP",critical_races);
    run("UART error on commit unlock cannot produce an output pulse",error_immediately_after_unlock);
    run("finish reads current restricted bank, never a stale trial",finish_after_restrictive_event);
    run("missing clock, inconsistent pending snapshot, nested mask fail closed",unavailable_inconsistent_snapshot);
    run("SysTick-style retry, invalid clock and regression fail closed",clock_retry_fault_regression);
    run("TC queued after prepare must be drained before commit",pending_tx_event);
    run("SysTick becomes pending after initial time check, before activation",tick_pending_during_gate);
    run("external Safety fault after prepare preserves latch",external_fault_after_prepare);
    run("TX10ms and RX backlog10ms deadline budgets survive preparation",tx_and_backlog_deadline);
    run("ACK neutral79/80ms expires at final decision",ack_neutral_expires_at_commit);
    run("continuous CRC-invalid traffic cannot postpone armed timeout",invalid_traffic_cannot_refresh);
    run("persistent latch, early/held ACK and explicit rearm",fault_latch_ack_rearm);
    run("HAL/cycle wrap and bounded fake critical timing oracle",tick_cycle_wrap_and_measurement);
    run("invalid APIs and no publish without M2 validation lease",invalid_api);
    printf("RESULT: %u atomic RX tests passed, 0 failed, %u checks\n",tests,checks);
    return 0;
}

/* Actual Hand/Bridge/STM32 wire3 core; raw input/radio and clock are modeled. */
#define main retained_v1_main
#include "test_lite.c"
#undef main
static void neutral(void)
{
    gesture=0;valid=true;transition=false;step(1);
    CHECK(h.active && !r.authorized && r.hand_control && r.hand_neutral);
}
static void select_direction(uint8_t d)
{
    valid=false;transition=true;step(120);CHECK(h.active && !r.authorized);
    valid=true;transition=false;gesture=d;step(21);
    CHECK(h.active && r.authorized && r.command==d && r.hand_control);
}
int main(void)
{
    CASE("qualified press Neutral is published urgently at every20ms slot phase");
    for(unsigned phase=0;phase<20;++phase){
        boot();step(phase);high=false;gesture=0;step(21);
        CHECK(h.active && r.hand_control && r.hand_neutral);
        select_direction(1);CHECK(r.authorized && r.starts==1);
    }
    CASE("initial released Neutral/debounce then continuous held four directions");
    boot();start(1);uint64_t session=r.session;
    for(uint8_t d=2;d<=4;++d){uint32_t n=r.starts;neutral();CHECK(r.session==session);select_direction(d);CHECK(r.starts==n+1);}
    neutral();select_direction(1);CHECK(r.starts==5);
    CASE("Neutral is urgent, no manual500ms dwell; failed recognition does not resume old motion");
    uint32_t n=r.starts;valid=false;transition=true;step(1);CHECK(!r.authorized && h.active);
    valid=true;transition=false;step(80);CHECK(!r.authorized && r.starts==n);
    neutral();select_direction(2);CHECK(r.starts==n+1);
    CASE("first HIGH revokes control even while transitioning");
    valid=false;transition=true;step(1);high=true;step(1);CHECK(!h.active && !r.authorized && !r.hand_control);
    valid=true;transition=false;gesture=0;high=false;step(100);gesture=1;step(100);CHECK(!r.authorized);
    release();start(1);
    CASE("direct unqualified change inhibits, fresh Neutral recovers same hold");
    n=r.starts;session=r.session;gesture=2;step(21);
    CHECK(h.active && h.need_neutral && !r.authorized && r.hand_control && r.session==session);
    gesture=1;step(100);CHECK(!r.authorized && r.starts==n);
    neutral();select_direction(3);CHECK(r.starts==n+1 && r.session==session);
    release();start(1);
    CASE("true invalid sensor input revokes rather than preserving control");
    valid=false;transition=false;step(1);CHECK(!h.active && !r.authorized && !r.hand_control);
    valid=true;step(100);CHECK(!r.authorized);release();start(1);
    CASE("communication loss and reconnect while held cannot reauthorize");
    n=r.starts;up_h=false;step(201);CHECK(!r.authorized && !r.hand_control && r.comm_soft);
    up_h=true;gesture=0;step(100);gesture=2;step(100);CHECK(!h.active && !r.authorized && r.starts==n);
    release();start(2);
    CASE("explicit STOP/mode/timeout terminal session rotation requires fresh press");
    for(unsigned k=0;k<3;++k){
        n=r.starts;if(k==1)icr_mode(&r,ICR_VOICE);else icr_stop_local(&r);
        step(80);gesture=0;step(40);gesture=1;step(40);CHECK(!h.active && !r.authorized && !r.hand_control && r.starts==n);
        if(k==1){icr_mode(&r,ICR_HAND);step(80);}release();start(1);
    }
    CASE("old/duplicate/reordered Neutral and directional proof cannot restore intent");
    icr_packet_t stale={.type=ICR_COMMAND,.source=ICR_HAND,.bridge=b.id,.hand=h.id,.session=r.session,
        .seq=r.seq,.intent=r.intent,.beacon=now,.flags=7,.command=0};
    n=r.starts;CHECK(!icr_receive(&r,&stale,now));CHECK(r.authorized && r.starts==n);
    neutral();stale.seq=r.seq;stale.command=1;CHECK(!icr_receive(&r,&stale,now));CHECK(!r.authorized);
    select_direction(3);
    stale.seq=r.seq+1u;stale.beacon=now;stale.intent=r.intent-1u;
    CHECK(!icr_receive(&r,&stale,now));CHECK(!r.authorized && !r.hand_neutral);
    icr_fault(&r,ICR_MOTION);step(80);CHECK(!r.hand_control && !r.authorized && !h.active);
    CASE("intent exhaustion cannot wrap into reusable authority");
    boot();start(1);h.intent=UINT32_MAX;gesture=0;step(1);CHECK(!h.active && !r.authorized);
    CASE("communication diagnostic records first cause without changing retirement or deadlines");
    for(uint32_t cause=1;cause<=5;++cause){
        boot();start(1);uint32_t rx=r.last_rx,beacon=r.beacon;session=r.session;
        icr_comm_observe(&r,now,cause);
        CHECK(r.comm_cause==cause && r.comm_at==now && r.comm_rx_age==now-rx && r.comm_beacon_age==now-beacon);
        CHECK(!r.authorized && !r.hand_control && r.session==session+1 && r.comm_soft==1);
        icr_comm_observe(&r,now+1,0);CHECK(r.comm_cause==cause && r.comm_soft==1);
        step(200);CHECK(!h.active && !r.authorized);release();start(1);
    }
    printf("PASS HAND V2 actual core: %u cases/%u checks, wire unchanged, no500ms Neutral wait\n",cases,checks);
    return 0;
}

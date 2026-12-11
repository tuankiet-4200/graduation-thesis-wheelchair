#include "icr.h"
#include "protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned checks,groups;
#define CHECK(c) do { ++checks;if(!(c)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#c);assert(0); } } while(0)
static icr_runtime_t r;
static icr_hand_t h;
static icr_bridge_t b;
static uint32_t now,acquired;
static bool valid=true,high=true,transition;
static uint8_t gesture;
static icr_packet_t command(uint8_t c,bool enabled,uint32_t seq,uint32_t intent)
{
    return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=r.session,.bridge=r.bridge,.hand=r.hand,
        .seq=seq,.intent=intent,.beacon=now,.command=c,.flags=ICR_VALID|(enabled?(ICR_ENABLE|ICR_PRESS):0)};
}
static void session(void)
{
    icr_packet_t p={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=20};
    CHECK(icr_receive(&r,&p,now));p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.bridge=r.bridge,.session=r.session,.hand=30};
    CHECK(icr_receive(&r,&p,now));CHECK(r.state==ICR_IDLE && !r.authorized);
}
static void boot(void)
{
    transition=false;now=1000;icr_init(&r,10);CHECK(r.state==ICR_IDLE && !r.authorized && r.output_inhibited);session();
}
static void release_state(void)
{ icr_packet_t p=command(0,false,r.have_seq?r.seq+1u:1u,0);CHECK(icr_receive(&r,&p,now));CHECK(r.released); }
static void run(uint8_t direction)
{ release_state();icr_packet_t p=command(direction,true,r.seq+1u,1);CHECK(icr_receive(&r,&p,now));CHECK(r.authorized && r.command==direction && r.output_inhibited); }
static void route_status(void)
{
    icr_packet_t p=icr_status(&r,now);icr_bridge_status(&b,&p,now);icr_hand_status(&h,&p,now);
}
static void exchange(void)
{
    acquired=now;
    icr_hand_input(&h,high,valid,transition,gesture,acquired,now);
    icr_packet_t p,q;
    if(icr_hand_take(&h,now,acquired,valid,&p)) {
        uint8_t raw[ICR_RAW_SIZE];CHECK(icr_encode(&p,raw));CHECK(icr_decode(raw,sizeof raw,&q));
        if(icr_bridge_receive(&b,&q,now,now) && icr_bridge_take(&b,now,&q)) (void)icr_receive(&r,&q,now);
    }
    icr_tick(&r,now);CHECK(r.output_inhibited);
}
static void step(unsigned ms)
{
    for(unsigned i=0;i<ms;++i) { ++now;if(now%ICR_STATUS_MS==0) route_status();exchange(); }
}
static void end_to_end_setup(void)
{
    boot();icr_hand_init(&h,30);icr_bridge_init(&b,20);high=true;gesture=0;valid=true;
    route_status();step(60);CHECK(h.connected && h.qualified && r.state==ICR_READY);
    high=false;step(40);CHECK(h.active && h.intent==1 && !r.authorized);
}
static void bootstrap_reconnect(void)
{
    ++groups;now=1000;icr_init(&r,10);icr_hand_init(&h,30);icr_bridge_init(&b,20);
    icr_packet_t hello={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=20};
    CHECK(icr_receive(&r,&hello,now));route_status();high=true;gesture=0;valid=true;
    step(80);CHECK(r.hand==30 && h.connected && h.qualified && r.state==ICR_READY);
    high=false;step(40);gesture=1;step(40);CHECK(r.authorized);
    // Reboot Bridge while dead-man remains held: old stream loses authority.
    hello.bridge=21;CHECK(icr_receive(&r,&hello,now));icr_bridge_init(&b,21);route_status();
    gesture=0;step(120);CHECK(h.connected && !h.active && !r.authorized);
    gesture=2;step(60);CHECK(!h.active && !r.authorized);
    high=true;gesture=0;step(60);high=false;step(40);gesture=2;step(40);CHECK(r.authorized);
}
static void k0_session_recovery(void)
{
    ++groups;boot();icr_hand_init(&h,30);icr_bridge_init(&b,20);
    high=true;gesture=0;valid=true;route_status();step(80);
    icr_fault(&r,ICR_TRANSPORT);route_status();step(80);
    CHECK(r.fault==ICR_TRANSPORT && r.released && !r.authorized && !h.active);
    uint64_t prior=r.session;
    CHECK(icr_recover(&r,true,true,now));CHECK(r.session==prior+1u && r.state==ICR_IDLE);
    route_status();step(80);CHECK(r.state==ICR_READY && !r.fault && !h.active);
    icr_packet_t old=command(1,true,r.seq+1u,1);old.session=prior;
    CHECK(!icr_bridge_receive(&b,&old,now,now));CHECK(!icr_receive(&r,&old,now));
    uint64_t ready_session=r.session;
    CHECK(!icr_recover(&r,true,true,now));CHECK(r.session==ready_session && r.state==ICR_READY);
    step(300);CHECK(!r.fault && !r.authorized && !r.starts && !b.fault && r.session==ready_session);
    CHECK(h.connected && h.qualified && !h.active);
    high=false;step(40);gesture=1;step(40);CHECK(r.authorized && r.starts==1);
    // A genuine Hand loss still reaches the same beacon/watchdog fault.
    now+=ICR_TIMEOUT_MS;icr_tick(&r,now);CHECK(r.fault==ICR_LINK_TIMEOUT && !r.authorized);
}
static void normal(void)
{
    ++groups;end_to_end_setup();
    for(uint8_t c=1;c<=4;++c) { gesture=c;step(40);CHECK(r.authorized && r.command==c); }
    uint32_t starts=r.starts;step(400);CHECK(r.starts==starts && r.authorized);
    high=true;step(1);CHECK(!h.active && !r.authorized && r.command==0);
    route_status();gesture=1;high=false;step(80);CHECK(!r.authorized && !h.active);
    gesture=0;high=true;step(60);high=false;step(40);gesture=2;step(40);CHECK(r.authorized);
    gesture=0;step(1);CHECK(!h.active && !r.authorized);
    route_status();gesture=1;step(100);CHECK(!h.active && !r.authorized);
}
static void codec_parser(void)
{
    ++groups;boot();icr_packet_t p=command(1,true,9,8),q={0};uint8_t raw[ICR_RAW_SIZE],frame[ICR_FRAME_SIZE];
    CHECK(icr_encode(&p,raw));CHECK(raw[0]==2 && raw[1]==ICR_COMMAND && raw[42]==1);
    CHECK(icr_decode(raw,sizeof raw,&q));CHECK(q.seq==9 && q.hand==30 && q.session==r.session);
    uint8_t original=raw[10];raw[10]^=1;CHECK(!icr_decode(raw,sizeof raw,&q));raw[10]=original;
    CHECK(!icr_decode(raw,sizeof raw-1,&q));raw[0]=1;CHECK(!icr_decode(raw,sizeof raw,&q));
    CHECK(icr_encode(&p,raw));raw[3]=0x80;uint16_t crc=0;(void)proto_crc16(raw,44,&crc);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);
    CHECK(!icr_decode(raw,sizeof raw,&q));
    p.source=ICR_VOICE;CHECK(!icr_encode(&p,raw));p.source=ICR_HAND;p.age=41;CHECK(!icr_encode(&p,raw));p.age=0;
    size_t n=icr_frame(&p,frame);CHECK(n==ICR_FRAME_SIZE);
    icr_parser_t parser={0};int packets=0;
    for(size_t i=0;i<n;++i) if(icr_parse(&parser,frame[i],now,&q)>0) ++packets;
    CHECK(packets==1 && q.seq==p.seq);
    (void)icr_parse(&parser,0,now,&q);(void)icr_parse(&parser,5,now,&q);
    CHECK(icr_expire(&parser,now+10)<0);
    for(size_t i=0;i<n;++i) (void)icr_parse(&parser,frame[i],now+11,&q);
    CHECK(parser.packets==2);
    frame[15]^=1;int rejected=0;
    for(size_t i=0;i<n;++i) if(icr_parse(&parser,frame[i],now+12,&q)<0) ++rejected;
    CHECK(rejected>0);frame[15]^=1;
    for(unsigned i=0;i<80;++i) (void)icr_parse(&parser,1,now+13,&q);
    for(size_t i=0;i<n;++i) (void)icr_parse(&parser,frame[i],now+14,&q);
    CHECK(parser.packets==3);
}
static void sequence_freshness(void)
{
    ++groups;boot();run(1);uint32_t last=r.last_rx;
    icr_packet_t p=command(2,true,r.seq,1);now+=20;CHECK(!icr_receive(&r,&p,now));CHECK(r.last_rx==last && r.command==1);
    p.seq=0;CHECK(!icr_receive(&r,&p,now));CHECK(r.last_rx==last);
    p.seq=20;p.session--;CHECK(!icr_receive(&r,&p,now));p.session=r.session;
    p.beacon=now-121;CHECK(!icr_receive(&r,&p,now));CHECK(r.last_rx==last);
    p.beacon=now+1;CHECK(!icr_receive(&r,&p,now));
    p.beacon=now;p.age=41;CHECK(!icr_receive(&r,&p,now));p.age=0;p.flags=0;p.command=0;CHECK(icr_receive(&r,&p,now));CHECK(!r.authorized && !r.intent && r.state==ICR_IDLE);
    boot();run(1);
    p=command(3,true,UINT32_MAX,1);CHECK(icr_receive(&r,&p,now));p.seq=0;CHECK(!icr_receive(&r,&p,now));
    CHECK(r.command==3);now+=ICR_DEADLINE_MS;icr_tick(&r,now);CHECK(!r.authorized && r.fault==ICR_LINK_TIMEOUT);
    icr_runtime_t q;icr_init(&q,0);CHECK(q.fault==ICR_EXHAUSTED && !q.authorized);
    icr_init(&q,UINT64_MAX);CHECK(q.fault==ICR_EXHAUSTED);
}
static void stop_priority(void)
{
    ++groups;boot();run(1);icr_bridge_init(&b,20);route_status();
    icr_packet_t dir=command(2,true,r.seq+1,1);CHECK(icr_bridge_receive(&b,&dir,now,now));
    icr_packet_t stop={.type=ICR_STOP,.source=ICR_HAND,.session=1,.seq=0},out;
    CHECK(icr_bridge_receive(&b,&stop,now-200,now));
    CHECK(!icr_bridge_receive(&b,&dir,now,now));CHECK(b.have_stop && !b.have_pending);
    CHECK(icr_bridge_take(&b,now,&out) && out.type==ICR_STOP);CHECK(icr_receive(&r,&out,now));CHECK(!r.authorized);
    CHECK(!icr_receive(&r,&dir,now));CHECK(!r.authorized);CHECK(!icr_bridge_take(&b,now,&out));
    // Complete direction and STOP in one processing slice; final sink stays off.
    boot();release_state();dir=command(1,true,2,1);CHECK(icr_receive(&r,&dir,now));CHECK(icr_receive(&r,&stop,now));CHECK(!r.authorized);
    // Disabled state also clears an intent that was waiting at Neutral.
    boot();release_state();dir=command(0,true,2,1);CHECK(icr_receive(&r,&dir,now));CHECK(r.intent==1);
    dir=command(0,false,3,1);CHECK(icr_receive(&r,&dir,now));CHECK(!r.intent && !r.released);
}
static void reset_recovery_mode(void)
{
    ++groups;boot();run(1);icr_packet_t old=command(1,true,r.seq+1,1);
    icr_init(&r,100);session();CHECK(!icr_receive(&r,&old,now));CHECK(!r.authorized);
    run(2);icr_packet_t hello={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=21};
    CHECK(icr_receive(&r,&hello,now));CHECK(!r.authorized && !r.hand && r.bridge==21);
    boot();run(3);hello=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=r.session,.bridge=r.bridge,.hand=31};
    CHECK(icr_receive(&r,&hello,now));CHECK(!r.authorized && r.hand==31);
    boot();run(1);icr_fault(&r,ICR_TRANSPORT);CHECK(r.state==ICR_FAULT && !r.authorized);
    CHECK(!icr_recover(&r,true,true,now));release_state();CHECK(!icr_recover(&r,false,true,now));CHECK(!icr_recover(&r,true,false,now));
    CHECK(icr_recover(&r,true,true,now));CHECK(r.state==ICR_IDLE && !r.authorized && !r.released);
    old=command(1,true,1,1);CHECK(!icr_receive(&r,&old,now));CHECK(!r.authorized);
    run(1);icr_mode(&r,ICR_VOICE);CHECK(!r.authorized && r.state==ICR_IDLE);
    old=command(1,true,1,2);old.source=ICR_VOICE;CHECK(!icr_receive(&r,&old,now));
    icr_mode(&r,ICR_HAND);CHECK(!r.authorized && !r.released);run(4);
    icr_fault(&r,ICR_TRANSPORT);release_state();old=command(1,true,r.seq+1,2);CHECK(!icr_receive(&r,&old,now));CHECK(!icr_recover(&r,true,true,now));
}
static void held_invalid_timeout(void)
{
    ++groups;boot();icr_hand_init(&h,30);icr_bridge_init(&b,20);route_status();high=false;gesture=0;valid=true;
    step(100);gesture=1;step(80);CHECK(!h.active && !r.authorized);
    high=true;gesture=0;step(60);high=false;step(40);gesture=1;step(40);CHECK(r.authorized);
    valid=false;step(1);CHECK(!h.active && !r.authorized);
    valid=true;route_status();step(100);CHECK(!h.active && !r.authorized);
    high=true;gesture=0;step(60);high=false;step(40);gesture=1;step(40);CHECK(r.authorized);
    // Actual stale acquisition, not just invalid flag.
    icr_hand_input(&h,false,true,false,1,now-41,now);CHECK(!h.active && h.stop_pending);
    exchange();CHECK(!r.authorized);
    end_to_end_setup();gesture=1;step(40);CHECK(r.authorized);
    now+=ICR_TIMEOUT_MS;icr_tick(&r,now);icr_hand_input(&h,false,true,false,1,now,now);
    CHECK(!r.authorized && r.state==ICR_FAULT && !h.active);
    route_status();step(80);CHECK(!r.authorized && !h.active);
}
static void bridge_cache(void)
{
    ++groups;boot();icr_bridge_init(&b,20);route_status();release_state();
    icr_packet_t p=command(1,true,2,1),out;CHECK(icr_bridge_receive(&b,&p,now,now));
    CHECK(!icr_bridge_receive(&b,&p,now,now));CHECK(icr_bridge_take(&b,now,&out));CHECK(out.seq==p.seq && out.beacon==p.beacon);
    CHECK(icr_receive(&r,&out,now));CHECK(!icr_bridge_take(&b,now+1,&out));
    p.seq=3;CHECK(!icr_bridge_receive(&b,&p,now-21,now));
    CHECK(icr_bridge_receive(&b,&p,now,now));CHECK(!icr_bridge_take(&b,now+21,&out));
    now+=160;icr_tick(&r,now);CHECK(!r.authorized);
    icr_bridge_fault(&b);CHECK(icr_bridge_take(&b,now,&out));CHECK(out.type==ICR_LINK_FAULT);CHECK(icr_receive(&r,&out,now));CHECK(r.state==ICR_FAULT);
    CHECK(!icr_bridge_receive(&b,&p,now,now));
}
static void wrap_and_renewal(void)
{
    ++groups;now=UINT32_MAX-40;icr_init(&r,10);session();run(1);icr_packet_t p=command(1,true,r.seq+1,1);
    now+=80;CHECK(icr_receive(&r,&p,now));CHECK(r.authorized);now+=80;icr_tick(&r,now);CHECK(!r.authorized);
    end_to_end_setup();h.seq=UINT32_MAX;icr_packet_t out;CHECK(icr_hand_take(&h,now,now,true,&out));CHECK(out.type==ICR_STOP && !h.active);
    CHECK(icr_receive(&r,&out,now));route_status();step(100);CHECK(!h.active && !r.authorized);
    icr_init(&r,UINT64_MAX-1);icr_packet_t stop={.type=ICR_STOP,.source=ICR_BRIDGE};CHECK(icr_receive(&r,&stop,now));
    CHECK(icr_receive(&r,&stop,now));CHECK(r.fault==ICR_EXHAUSTED && !r.session);
}
static void sustained_bounded(void)
{
    ++groups;boot();release_state();icr_parser_t parser={0};icr_packet_t p=command(1,true,2,1),out;uint8_t frame[ICR_FRAME_SIZE];
    size_t n=icr_frame(&p,frame),offset=0;unsigned slice=0;
    for(unsigned frame_count=0;frame_count<1000;++frame_count) {
        p.seq=frame_count+2;p.beacon=now;n=icr_frame(&p,frame);
        for(offset=0;offset<n;) {
            slice=0;while(offset<n && slice<ICR_UART_SLICE) {
                int result=icr_parse(&parser,frame[offset++],now,&out);++slice;
                if(result>0) CHECK(icr_receive(&r,&out,now));
                icr_tick(&r,now);
            }
            CHECK(slice<=ICR_UART_SLICE && r.output_inhibited);
        }
        now+=ICR_PERIOD_MS;
    }
    CHECK(r.starts==1 && r.authorized);
    // Invalid sustained input cannot indefinitely postpone deadline.
    uint32_t last=r.last_rx;
    for(unsigned i=0;i<300;++i) { ++now;p.beacon=now;p.source=ICR_VOICE;(void)icr_receive(&r,&p,now);icr_tick(&r,now); }
    CHECK(!r.authorized && r.state==ICR_FAULT && last==r.last_rx);
    // Physical recovery button ignores held-at-boot and requires new debounced edge.
    momentary_button_t k;mb_reset(&k);CHECK(!mb_poll(&k,false,0).pressed);CHECK(!mb_poll(&k,false,30).pressed);
    (void)mb_poll(&k,true,40);(void)mb_poll(&k,true,60);CHECK(!mb_poll(&k,false,70).pressed);CHECK(mb_poll(&k,false,90).pressed);
}

static void invalid_liveness(void)
{
    ++groups;boot();release_state();uint64_t current=r.session;
    for(unsigned i=0;i<6000;++i) {
        now+=20;icr_packet_t p=command(0,false,r.seq+1u,0);
        CHECK(icr_receive(&r,&p,now));icr_tick(&r,now);
        CHECK(!r.fault && !r.authorized && r.released && r.state==ICR_READY && r.session==current);
    }
    for(unsigned i=0;i<6000;++i) {
        now+=20;icr_packet_t p=command(0,false,r.seq+1u,0);p.flags=0;
        CHECK(icr_receive(&r,&p,now));icr_tick(&r,now);
        CHECK(!r.fault && !r.authorized && !r.released && r.state==ICR_IDLE && r.session==current);
        CHECK(r.last_rx==now && r.beacon==now);
    }
    uint32_t last=r.last_rx;icr_packet_t p=command(0,false,r.seq+1u,0);p.flags=0;
    now+=20;p.beacon=now-121;CHECK(!icr_receive(&r,&p,now));CHECK(r.last_rx==last);
    p.beacon=now;p.seq=r.seq;CHECK(!icr_receive(&r,&p,now));CHECK(r.last_rx==last);
    p.seq++;p.session--;CHECK(!icr_receive(&r,&p,now));CHECK(r.last_rx==last);
    now=last+ICR_DEADLINE_MS;icr_tick(&r,now);CHECK(r.fault==ICR_LINK_TIMEOUT && !r.authorized);
    /* INVALID cannot grant K0 release qualification, despite live packets. */
    p=command(0,false,1,0);p.flags=0;CHECK(icr_receive(&r,&p,now));CHECK(!icr_recover(&r,true,true,now));
    release_state();CHECK(icr_recover(&r,true,true,now));CHECK(!r.authorized && r.session!=current);
}
static void pending_ambiguity(void)
{
    ++groups;end_to_end_setup();CHECK(h.active && !h.moved && h.intent==1 && r.intent==1);
    valid=false;transition=true;step(400);
    CHECK(h.active && h.intent==1 && r.intent==1 && !r.authorized && !r.fault);
    valid=true;transition=false;gesture=1;step(40);CHECK(r.authorized && r.starts==1);
    valid=false;transition=true;step(1);CHECK(!h.active && !r.authorized && r.stops==1);
    valid=true;transition=false;gesture=2;step(120);CHECK(!r.authorized && !h.active);
    high=true;gesture=0;step(60);high=false;step(40);gesture=2;step(40);CHECK(r.authorized && r.starts==2);
    /* A stale sample, even marked transition, cannot preserve pending intent. */
    end_to_end_setup();icr_hand_input(&h,false,false,true,0,now-41u,now);
    CHECK(!h.active && h.stop_pending);
}
static void invalid_running_defense(void)
{
    ++groups;boot();run(1);uint64_t old_session=r.session;
    icr_packet_t movement=command(2,true,r.seq+2u,1),p=command(0,false,r.seq+1u,1);p.flags=0;
    now+=20;p.beacon=now;CHECK(icr_receive(&r,&p,now));
    CHECK(!r.authorized && !r.intent && !r.fault && r.session==old_session+1u);
    CHECK(!icr_receive(&r,&movement,now)); /* Old movement cannot resume. */
    p=command(2,true,1,1);CHECK(!icr_receive(&r,&p,now));CHECK(!r.authorized);
    release_state();p=command(2,true,r.seq+1u,1);CHECK(icr_receive(&r,&p,now) && r.authorized);
    /* Fault recovery's fresh Neutral is invalidated by a later INVALID. */
    icr_fault(&r,ICR_TRANSPORT);release_state();now+=20;p=command(0,false,r.seq+1u,0);p.flags=0;
    CHECK(icr_receive(&r,&p,now));CHECK(!icr_recover(&r,true,true,now));CHECK(r.fault==ICR_TRANSPORT);
}
static void independent_directions(void)
{
    ++groups;end_to_end_setup();
    for(uint8_t direction=1;direction<=4;++direction) {
        if(direction!=1) { high=true;gesture=0;step(80);high=false;step(40); }
        gesture=direction;step(40);CHECK(r.authorized && r.command==direction && r.starts==direction);
        if(direction&1u) { high=true;step(1); } else { gesture=0;step(1); }
        CHECK(!r.authorized && !h.active);
        gesture=direction;step(60);CHECK(!r.authorized && !h.active);
    }
}
int main(void)
{
    bootstrap_reconnect();k0_session_recovery();normal();codec_parser();sequence_freshness();stop_priority();reset_recovery_mode();held_invalid_timeout();bridge_cache();wrap_and_renewal();sustained_bounded();invalid_liveness();pending_ambiguity();invalid_running_defense();independent_directions();
    printf("ICR: %u scenario groups, %u checks PASS (synthetic host fixtures; motor always inhibited)\n",groups,checks);return 0;
}

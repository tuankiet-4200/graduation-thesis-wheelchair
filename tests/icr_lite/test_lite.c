#include "icr.h"
#include "protocol.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,cases;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL line%d %s\n",__LINE__,#x);exit(1);}}while(0)
#define CASE(s) do{++cases;printf("CASE %s\n",s);}while(0)
static icr_runtime_t r;
static icr_hand_t h;
static icr_bridge_t b;
static uint32_t now;
static bool up_h,up_b,up_s,high=true,valid=true,transition;
static uint8_t gesture;
static unsigned published,unbound;
static void wire(icr_packet_t p)
{
    uint8_t frame[ICR_FRAME_SIZE];size_t n=icr_frame(&p,frame);CHECK(n==sizeof frame);
    icr_parser_t parser={0};icr_packet_t out={0};int result=0;
    for(size_t i=0;i<n;++i)result=icr_parse(&parser,frame[i],now,&out);
    CHECK(result==1);(void)icr_receive(&r,&out,now);
}
static void step(unsigned n)
{
    for(unsigned i=0;i<n;++i){
        ++now;
        if(up_s)icr_tick(&r,now);
        if(up_s && up_b && now%ICR_STATUS_MS==0){icr_packet_t p=icr_status(&r,now);icr_bridge_status(&b,&p,now);}
        if(up_b && up_h && b.have_status && now%ICR_STATUS_MS==0)icr_hand_status(&h,&b.status,now);
        if(up_h){
            icr_hand_input(&h,high,valid,transition,gesture,now,now);
            icr_packet_t p;
            if(icr_hand_take(&h,now,now,valid,&p)){
                ++published;if(!p.session)++unbound;
                uint8_t raw[ICR_RAW_SIZE];CHECK(icr_encode(&p,raw) && raw[0]==3);icr_packet_t out;CHECK(icr_decode(raw,sizeof raw,&out));
                if(up_b)(void)icr_bridge_receive(&b,&out,now,now);
            }
        }
        if(up_b){icr_packet_t p;if(icr_bridge_take(&b,now,&p) && up_s)wire(p);}
    }
}
static void reset(void)
{
    now=0;up_h=up_b=up_s=false;high=true;valid=true;transition=false;gesture=0;published=unbound=0;
    icr_init(&r,1000);icr_hand_init(&h,30);icr_bridge_init(&b,20);
}
static void boot(void){reset();up_h=up_b=up_s=true;step(160);CHECK(r.state==ICR_READY && r.bridge==20 && r.hand==30 && r.accepted>0 && !r.authorized);}
static void start(uint8_t direction)
{
    high=false;gesture=0;step(40);CHECK(h.active && !r.authorized);
    valid=false;transition=true;step(40);CHECK(h.active && !r.authorized); /* first-direction ambiguity */
    valid=true;transition=false;gesture=direction;step(40);CHECK(r.authorized && r.command==direction && r.starts>0);
}
static void release(void){high=true;gesture=0;step(160);CHECK(!r.authorized && r.state==ICR_READY && !r.fault);}
int main(void)
{
    CASE("periodic publisher without any status/authority");reset();up_h=true;step(300);CHECK(published>=15 && published==unbound && !h.active);
    CASE("all six startup orders without HELLO/identity-echo dependency");
    const unsigned orders[6][3]={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
    for(unsigned k=0;k<6;++k){reset();for(unsigned j=0;j<3;++j){unsigned p=orders[k][j];if(p==0)up_h=true;else if(p==1)up_b=true;else up_s=true;step(90);}step(180);CHECK(r.state==ICR_READY && r.accepted>0 && !r.authorized);}
    CASE("four directions, release and Neutral STOP; fresh action only");
    for(uint8_t d=1;d<=4;++d){boot();start(d);uint32_t starts=r.starts;gesture=0;step(120);CHECK(!r.authorized);gesture=d;step(80);CHECK(!r.authorized && r.starts==starts);release();start(d);release();}
    CASE("INVALID while running revokes, not fault; no automatic resume");boot();start(1);uint32_t count=r.starts;valid=false;transition=true;step(80);CHECK(!r.authorized && !h.active && !r.fault);valid=true;transition=false;step(80);CHECK(!r.authorized && r.starts==count);release();start(1);
    CASE("source timeout inhibits at original deadline, automatic link recovery never restores held intent");
    boot();start(1);count=r.starts;up_h=false;step(201);CHECK(!r.fault && r.comm_hold && !r.authorized && r.comm_soft==1);up_h=true;step(160);CHECK(r.accepted>0 && !r.fault && !r.comm_hold && !r.authorized);CHECK(!icr_recover(&r,true,true,now));
    CHECK(r.starts==count && !h.active);release();start(1);
    CASE("held at boot cannot qualify release or START");reset();up_h=up_b=up_s=true;high=false;step(240);CHECK(!r.authorized && !r.released && !r.source_released && !h.active);release();start(1);
    CASE("Hand, Bridge, STM32 resets and old cached session rejection");
    for(unsigned peer=0;peer<3;++peer){
        boot();start(1);icr_packet_t cached={.type=ICR_COMMAND,.source=ICR_HAND,.session=r.session,.bridge=b.id,.hand=h.id,.seq=r.seq+1,.intent=h.intent,.beacon=now,.command=1,.flags=7};
        if(peer==0)icr_hand_init(&h,31);else if(peer==1)icr_bridge_init(&b,21);else icr_init(&r,2000);
        step(180);CHECK(!r.authorized && !h.active);CHECK(!icr_receive(&r,&cached,now));CHECK(!r.authorized);release();start(1);
    }
    CASE("CRC rejection, safe isolated recovery and unchanged original expiry");boot();start(1);
    uint8_t raw[ICR_RAW_SIZE];icr_packet_t p={.type=ICR_COMMAND,.source=ICR_HAND,.hand=30,.bridge=20,.session=r.session,.seq=r.seq+1,.beacon=now,.intent=1,.flags=7,.command=1};CHECK(icr_encode(&p,raw));raw[32]^=1;
    icr_packet_t untouched={.seq=123};CHECK(icr_decode_result(raw,sizeof raw,&untouched)==ICR_PARSE_CRC && untouched.seq==123);
    icr_frame_error(&r,ICR_PARSE_CRC,now);uint64_t epoch=r.session;CHECK(!r.authorized && r.comm_hold && !r.fault);step(160);CHECK(!r.fault && !r.authorized && r.session==epoch && !h.active);release();start(1);
    up_h=false;icr_frame_error(&r,ICR_PARSE_CRC,now);uint32_t deadline=r.comm_beacon+ICR_DEADLINE_MS;epoch=r.session;
    while(now+1<deadline){++now;icr_frame_error(&r,ICR_PARSE_COBS,now);CHECK(!r.fault && r.session==epoch && !r.authorized);}
    now=deadline;icr_tick(&r,now);CHECK(!r.fault && r.comm_hold && !r.authorized);
    uint32_t incidents=r.comm_soft;
    for(unsigned i=0;i<2000;++i){++now;icr_frame_error(&r,ICR_PARSE_PARTIAL,now);CHECK(!r.authorized && !r.fault && r.session==epoch && r.comm_soft==incidents);}
    up_h=true;step(160);CHECK(!r.comm_hold && !r.authorized && !h.active);release();start(1);
    CASE("isolated idle frame classifications, resync without K0; capacity/internal remain hard");
    const int recoverable[4]={ICR_PARSE_COBS,ICR_PARSE_LENGTH,ICR_PARSE_CRC,ICR_PARSE_PARTIAL};
    for(unsigned i=0;i<4;++i){boot();icr_frame_error(&r,recoverable[i],now);CHECK(!r.fault && r.comm_hold && r.comm_soft==1);step(160);CHECK(r.state==ICR_READY && !r.comm_hold && !r.authorized && !r.starts);start(2);}
    for(int code=ICR_PARSE_CAPACITY;code>=ICR_PARSE_INTERNAL;--code){boot();icr_frame_error(&r,code,now);CHECK(r.fault==ICR_TRANSPORT && r.comm_hard==1);epoch=r.session;icr_comm_interrupt(&r,now);step(200);CHECK(r.fault==ICR_TRANSPORT && r.session==epoch && r.comm_hard==1 && !r.authorized);}
    CASE("expired proof after K0 is recoverable without another K0 or token churn");
    boot();icr_fault(&r,ICR_TRANSPORT);step(120);CHECK(icr_recover(&r,true,true,now));epoch=r.session;up_h=false;step(300);CHECK(!r.fault && r.comm_hold && r.session==epoch && !r.authorized);up_h=true;step(160);CHECK(!r.fault && !r.comm_hold && r.state==ICR_READY && !r.authorized);
    CASE("hard faults cannot downgrade, source mode excludes Hand");boot();icr_frame_error(&r,ICR_PARSE_SCHEMA,now);CHECK(r.fault==ICR_TRANSPORT);epoch=r.session;icr_frame_error(&r,ICR_PARSE_CRC,now);CHECK(r.fault==ICR_TRANSPORT && r.session==epoch);step(160);CHECK(r.accepted>0 && r.fault==ICR_TRANSPORT);CHECK(icr_recover(&r,true,true,now));step(160);icr_mode(&r,ICR_VOICE);step(100);CHECK(!r.authorized && r.selected==ICR_VOICE);
    CASE("old wire version, stale, duplicate and delayed packets rejected");boot();p=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.hand=30,.bridge=20,.session=r.session,.seq=r.seq,.beacon=now,.flags=1};CHECK(!icr_receive(&r,&p,now));p.seq=r.seq+1;p.beacon=now-121;CHECK(!icr_receive(&r,&p,now));CHECK(icr_encode(&p,raw));raw[0]=2;uint16_t crc;CHECK(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);CHECK(icr_decode_result(raw,sizeof raw,&untouched)==ICR_PARSE_SCHEMA);
    CASE("gateway keeps communication independent from peer binding");icr_bridge_init(&b,20);p=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.hand=30,.flags=1};CHECK(icr_bridge_receive(&b,&p,now,now));CHECK(icr_bridge_take(&b,now,&p) && p.bridge==20 && !p.session);CHECK(!icr_bridge_receive(&b,&p,now-21,now));CHECK(icr_bridge_receive(&b,&p,now,now));CHECK(!icr_bridge_take(&b,now+21,&p));
    p=(icr_packet_t){.type=ICR_STATUS,.source=ICR_STM32,.session=900,.bridge=0,.state=ICR_FAULT};icr_bridge_status(&b,&p,now);CHECK(b.have_status && b.status.bridge==20 && b.status.state==ICR_FAULT);icr_hand_status(&h,&b.status,now);CHECK(h.context.session==900 && h.connected);
    icr_bridge_fault(&b);p=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};CHECK(icr_bridge_receive(&b,&p,now,now));CHECK(icr_bridge_take(&b,now,&p) && p.type==ICR_LINK_FAULT && b.fault);
    printf("PASS B-Lite core: %u cases/%u checks; host fixtures only\n",cases,checks);
    return 0;
}

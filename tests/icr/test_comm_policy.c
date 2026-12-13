/* Reuse the actual Hand/Bridge/core fixture, not a second protocol model. */
#define main prior_core_main
#include "test_icr.c"
#undef main
#include "cobs.h"
static void raw_frame(uint8_t *raw,int expected)
{
    uint8_t wire[ICR_FRAME_SIZE+3];size_t n=0;wire[0]=0;
    CHECK(proto_cobs_encode(raw,ICR_RAW_SIZE,wire+1,sizeof wire-2,&n)==PROTO_OK);wire[n+1]=0;
    icr_parser_t parser={0};icr_packet_t p={.seq=12345};int result=0;
    for(size_t i=0;i<n+2;++i) result=icr_parse(&parser,wire[i],now,&p);
    CHECK(result==expected && p.seq==12345 && parser.rejected==1 && parser.packets==0);
}
static void classes(void)
{
    boot();icr_packet_t p=command(1,true,1,1);uint8_t raw[ICR_RAW_SIZE];CHECK(icr_encode(&p,raw));
    raw[32]^=1;raw_frame(raw,ICR_PARSE_CRC);raw[32]^=1;
    raw[0]=3;raw_frame(raw,ICR_PARSE_CRC); // Header bit error is CRC, not valid-CRC schema.
    uint16_t crc=0;CHECK(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);
    raw_frame(raw,ICR_PARSE_SCHEMA);CHECK(icr_encode(&p,raw));raw[3]=0x80;
    CHECK(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);raw_frame(raw,ICR_PARSE_SCHEMA);
    icr_parser_t parser={0};icr_packet_t out;
    CHECK(icr_parse(&parser,0,now,&out)==0);CHECK(icr_parse(&parser,7,now,&out)==0);
    CHECK(icr_parse(&parser,0,now,&out)==ICR_PARSE_COBS);
    CHECK(icr_parse(&parser,1,now,&out)==0);CHECK(icr_parse(&parser,0,now,&out)==ICR_PARSE_LENGTH);
    CHECK(icr_parse(&parser,7,now,&out)==0);CHECK(icr_expire(&parser,now+9)==0);
    CHECK(icr_expire(&parser,now+10)==ICR_PARSE_PARTIAL);
    parser=(icr_parser_t){.collecting=true};
    for(unsigned i=0;i<47;++i) CHECK(icr_parse(&parser,1,now,&out)==0);
    CHECK(icr_parse(&parser,1,now,&out)==ICR_PARSE_CAPACITY);
    parser.used=999;CHECK(icr_parse(&parser,1,now,&out)==ICR_PARSE_INTERNAL);
    CHECK(!icr_parse_recoverable(ICR_PARSE_SCHEMA) && !icr_parse_recoverable(-99));
}
static void held_roundtrip(uint8_t dir)
{
    end_to_end_setup();gesture=dir;step(60);CHECK(r.authorized && h.active && r.starts==1);
    icr_packet_t stale=command(dir,true,r.seq+1,1);uint64_t old=r.session;
    icr_frame_error(&r,ICR_PARSE_CRC,now);CHECK(!r.fault && r.comm_hold && !r.authorized && !r.released && !r.intent && r.session==old+1);
    CHECK(!icr_receive(&r,&stale,now));route_status();step(80);
    CHECK(!r.comm_hold && r.comm_resyncs==1 && !h.active && !r.authorized);
    step(1000);CHECK(!r.fault && !r.authorized && r.starts==1); // Held cannot resume; no human160ms deadline.
    high=true;gesture=0;step(80);CHECK(h.qualified && r.state==ICR_READY);
    high=false;step(40);gesture=dir;step(40);CHECK(r.authorized && r.starts==2);
    high=true;step(1);CHECK(!r.authorized);route_status();step(80);
    CHECK(!r.authorized && r.starts==2);
}
static void deadlines(void)
{
    for(unsigned wrap=0;wrap<2;++wrap) for(unsigned leg=0;leg<2;++leg) {
        boot();now=wrap?UINT32_MAX-70u:1000u;release_state();
        if(leg) {r.beacon=now-119u;}
        uint32_t rx=r.last_rx,beacon=r.beacon;uint64_t session_id=r.session;
        now+=10;icr_frame_error(&r,ICR_PARSE_CRC,now);CHECK(r.session==session_id+1 && r.comm_hold);
        uint32_t delay=leg?41u:160u;uint32_t limit=rx+delay;
        now=limit-1;icr_tick(&r,now);CHECK(!r.fault);
        icr_packet_t stop={.type=ICR_STOP,.source=ICR_HAND};CHECK(icr_receive(&r,&stop,now));
        icr_packet_t hello={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=21};CHECK(icr_receive(&r,&hello,now));
        CHECK(r.comm_rx==rx && r.comm_beacon==beacon && r.comm_hold);
        now=limit;icr_tick(&r,now);CHECK(r.fault==ICR_LINK_TIMEOUT && !r.authorized);
    }
    boot();release_state();r.last_rx=now-199;r.beacon=now-1;icr_frame_error(&r,ICR_PARSE_CRC,now);
    ++now;icr_tick(&r,now);CHECK(r.fault==ICR_LINK_TIMEOUT); // Independent receive200ms leg.
    boot();icr_frame_error(&r,ICR_PARSE_CRC,now);CHECK(r.comm_hold && !r.comm_saved_rx);
    now+=199;icr_tick(&r,now);CHECK(!r.fault);++now;icr_tick(&r,now);CHECK(r.fault==ICR_TRANSPORT);
    boot();release_state();icr_frame_error(&r,ICR_PARSE_CRC,now);now+=160;
    icr_packet_t fresh=command(0,false,1,0);CHECK(!icr_receive(&r,&fresh,now));CHECK(r.fault==ICR_LINK_TIMEOUT); // Admission cannot beat expiry.
}
static void escalation(void)
{
    boot();r.session=UINT64_MAX;icr_frame_error(&r,ICR_PARSE_CRC,now);
    CHECK(r.fault==ICR_EXHAUSTED && !r.comm_hold && !r.authorized);
    now+=1000;icr_tick(&r,now);CHECK(!r.comm_hard && r.fault==ICR_EXHAUSTED);
    boot();r.session=UINT64_MAX-1u;icr_frame_error(&r,ICR_PARSE_CRC,now);
    CHECK(r.comm_hold && !r.fault);
    icr_packet_t exhausted_stop={.type=ICR_STOP,.source=ICR_HAND};
    CHECK(icr_receive(&r,&exhausted_stop,now));
    CHECK(r.fault==ICR_EXHAUSTED && !r.comm_hold && !r.authorized);
    now+=1000;icr_tick(&r,now);CHECK(!r.comm_hard && r.fault==ICR_EXHAUSTED);
    int codes[]={ICR_PARSE_COBS,ICR_PARSE_LENGTH,ICR_PARSE_CRC,ICR_PARSE_PARTIAL};
    for(unsigned i=0;i<sizeof codes/sizeof codes[0];++i) {
        boot();release_state();uint64_t id=r.session;icr_frame_error(&r,codes[i],now);
        CHECK(r.comm_soft==1 && r.comm_hold && !r.fault && r.session==id+1);
        icr_frame_error(&r,codes[i],now+1);CHECK(r.fault==ICR_TRANSPORT && r.comm_hard==1 && r.session==id+2);
        uint64_t fault_id=r.session;
        for(unsigned j=0;j<1000;++j) icr_frame_error(&r,codes[i],now+2+j);
        CHECK(r.session==fault_id && r.fault==ICR_TRANSPORT && !r.authorized);
    }
    int hard[]={ICR_PARSE_SCHEMA,ICR_PARSE_CAPACITY,ICR_PARSE_INTERNAL,-99};
    for(unsigned i=0;i<sizeof hard/sizeof hard[0];++i) {
        boot();run(1);icr_frame_error(&r,hard[i],now);CHECK(r.fault==ICR_TRANSPORT && r.comm_soft==0);
    }
    for(uint8_t reason=ICR_LINK_TIMEOUT;reason<=ICR_MOTION;++reason) {
        boot();icr_fault(&r,reason);uint64_t id=r.session;
        icr_frame_error(&r,ICR_PARSE_CRC,now);CHECK(r.fault==reason && r.session==id);
        release_state();if(reason!=ICR_EXHAUSTED) {CHECK(icr_recover(&r,true,true,now));CHECK(!r.fault && !r.authorized);}
    }
}
static void resync_admission(void)
{
    boot();run(1);icr_packet_t old=command(1,true,r.seq+1,1);icr_frame_error(&r,ICR_PARSE_CRC,now);
    CHECK(!icr_receive(&r,&old,now));CHECK(r.comm_hold && !r.authorized);
    icr_packet_t p=command(0,false,1,0);p.beacon=now-121;CHECK(!icr_receive(&r,&p,now));CHECK(r.comm_hold);
    p=command(0,false,1,0);p.flags=0;CHECK(icr_receive(&r,&p,now));CHECK(!r.comm_hold && !r.released && !r.authorized);
    p=command(1,true,1,1);CHECK(!icr_receive(&r,&p,now));CHECK(!r.authorized); // Duplicate.
    p=command(1,true,2,1);CHECK(!icr_receive(&r,&p,now));CHECK(!r.authorized); // No Neutral qualification.
    icr_frame_error(&r,ICR_PARSE_CRC,now);CHECK(!r.fault && r.comm_hold && r.comm_soft==2); // Separate incident after valid proof.
    p=(icr_packet_t){.type=ICR_LINK_FAULT,.source=ICR_BRIDGE};CHECK(icr_receive(&r,&p,now));CHECK(r.fault==ICR_TRANSPORT);
}
int main(void)
{
    classes();for(uint8_t d=1;d<=4;++d) held_roundtrip(d);
    deadlines();escalation();resync_admission();
    printf("PASS ICR communication policy: %u checks; actual codec/Hand/Bridge/core, host only\n",checks);return 0;
}

#include "protocol.h"
#include "cobs.h"
#include "uart_parser.h"
#include "reference_vectors.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

static unsigned tests;
static unsigned long checks;
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr,"FAIL observation:%d: %s\n",__LINE__,#x); exit(1); } } while (0)

/* Fixed reference bytes: Python struct.pack + binascii.crc_hqx, independent
 * COBS model. They are not generated from the firmware under test. */
static const char *const raw_hex[] = {
    "01 05 01 10 00 00 00 00 00 00 00 00 01 00 00 00 88 77 66 55 44 33 22 11 E8 03 00 00 02 03 0A 00 4E 31",
    "01 05 01 10 00 00 00 00 00 00 00 00 02 00 00 00 88 77 66 55 44 33 22 11 00 00 00 00 00 00 FF FF 06 9F"
};
static const char *const uart_hex[] = {
    "00 05 01 05 01 10 01 01 01 01 01 01 01 02 01 01 01 0B 88 77 66 55 44 33 22 11 E8 03 01 04 02 03 0A 03 4E 31 00",
    "00 05 01 05 01 10 01 01 01 01 01 01 01 02 02 01 01 09 88 77 66 55 44 33 22 11 01 01 01 01 01 05 FF FF 06 9F 00"
};
static size_t unhex(const char *s, uint8_t *out, size_t cap)
{
    size_t n=0;
    while (*s) {
        char *end;
        unsigned long v=strtoul(s,&end,16);
        CHECK(end!=s && v<=255 && n<cap);
        out[n++]=(uint8_t)v; s=end; while (*s==' ') ++s;
    }
    return n;
}
static proto_packet_t sample(void)
{
    proto_packet_t p={.version=PROTO_VERSION,.type=PROTO_GESTURE_OBSERVATION,
        .source=PROTO_GESTURE,.seq=1};
    p.body.observation.hand_boot_id=UINT64_C(0x1122334455667788);
    p.body.observation.sample_ms=1000;
    p.body.observation.state=PROTO_OBS_FORWARD;
    p.body.observation.status=PROTO_OBS_CALIBRATED|PROTO_OBS_READY;
    p.body.observation.sample_age_ms=10;
    return p;
}
static void equal_packet(const proto_packet_t *a, const proto_packet_t *b)
{
    CHECK(a->version==b->version && a->type==b->type && a->source==b->source);
    CHECK(a->epoch==b->epoch && a->seq==b->seq);
    CHECK(a->body.observation.hand_boot_id==b->body.observation.hand_boot_id);
    CHECK(a->body.observation.sample_ms==b->body.observation.sample_ms);
    CHECK(a->body.observation.state==b->body.observation.state);
    CHECK(a->body.observation.status==b->body.observation.status);
    CHECK(a->body.observation.sample_age_ms==b->body.observation.sample_age_ms);
}
static void fix_crc(uint8_t *raw, size_t n)
{
    uint16_t crc;
    CHECK(n>=2 && proto_crc16(raw,n-2,&crc)==PROTO_OK);
    raw[n-2]=(uint8_t)crc; raw[n-1]=(uint8_t)(crc>>8);
}
static void rejected(const uint8_t *raw, size_t n, proto_status_t reason)
{
    proto_packet_t out=sample(); uint8_t before[sizeof out];
    memcpy(before,&out,sizeof out);
    CHECK(proto_raw_decode(raw,n,&out)==reason);
    CHECK(memcmp(before,&out,sizeof out)==0);
}
static void golden_vectors(void)
{
    CHECK(PROTO_RAW_MAX==34 && PROTO_ENCODED_MAX==35 && PROTO_UART_MAX==37);
    for (unsigned i=0;i<2;++i) {
        uint8_t raw[34],wire[37],expected[37]; size_t n=999;
        proto_packet_t p=sample(),out;
        if (i==1) {
            p.seq=2; p.body.observation.sample_ms=0;
            p.body.observation.state=PROTO_OBS_INVALID; p.body.observation.status=0;
            p.body.observation.sample_age_ms=PROTO_OBS_NO_SAMPLE_AGE;
        }
        CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK && n==34);
        CHECK(unhex(raw_hex[i],expected,sizeof expected)==n);
        CHECK(memcmp(raw,expected,n)==0);
        CHECK(proto_raw_decode(raw,n,&out)==PROTO_OK);equal_packet(&p,&out);
        CHECK(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK && n==37);
        CHECK(unhex(uart_hex[i],expected,sizeof expected)==n);
        CHECK(memcmp(wire,expected,n)==0);
        size_t decoded=0;
        CHECK(proto_cobs_decode(wire+1,n-2,raw,sizeof raw,&decoded)==PROTO_OK && decoded==34);
        CHECK(proto_raw_decode(raw,decoded,&out)==PROTO_OK);equal_packet(&p,&out);
    }
    puts("  Observation golden CRC: FORWARD=314E INVALID_NO_SAMPLE=9F06");
}
static void all_states_and_endian(void)
{
    const uint8_t flags[]={1,3,3,3,3,3,1};
    const uint32_t values[]={0,1,UINT32_C(0x01020304),UINT32_MAX};
    for (unsigned state=0;state<7;++state) for (unsigned v=0;v<4;++v) {
        proto_packet_t p=sample(),out;uint8_t raw[34],wire[37];size_t n;
        p.seq=values[v];p.body.observation.sample_ms=values[3-v];
        p.body.observation.hand_boot_id=v==0?1:(v==3?UINT64_MAX:UINT64_C(0x1122334455667788));
        p.body.observation.state=(uint8_t)state;p.body.observation.status=flags[state];
        p.body.observation.sample_age_ms=99;
        CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK && n==34);
        for (unsigned b=0;b<4;++b) {
            CHECK(raw[12+b]==(uint8_t)(p.seq>>(8*b)));
            CHECK(raw[24+b]==(uint8_t)(p.body.observation.sample_ms>>(8*b)));
        }
        for (unsigned b=0;b<8;++b) CHECK(raw[16+b]==(uint8_t)(p.body.observation.hand_boot_id>>(8*b)));
        CHECK(raw[28]==state && raw[29]==flags[state] && raw[30]==99 && raw[31]==0);
        CHECK(proto_raw_decode(raw,n,&out)==PROTO_OK);equal_packet(&p,&out);
        CHECK(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK && n==37);
    }
}
static void exhaustive_schema(void)
{
    /* Independent literal truth table: bit f means flags=f is allowed. */
    const unsigned permitted[]={3,10,8,8,8,8,2};
    uint8_t raw[34],encoded[34];size_t n;
    CHECK(unhex(raw_hex[0],raw,sizeof raw)==34);
    for (unsigned state=0;state<256;++state) for (unsigned flags=0;flags<256;++flags) {
        bool allowed=state<7 && flags<4 && (permitted[state]&(1u<<flags))!=0;
        proto_status_t expected=allowed?PROTO_OK:PROTO_ERR_SCHEMA;
        proto_packet_t p=sample(),out;
        p.body.observation.state=(uint8_t)state;p.body.observation.status=(uint8_t)flags;
        CHECK(proto_packet_validate(&p)==expected);
        n=999;CHECK(proto_raw_encode(&p,encoded,sizeof encoded,&n)==expected);
        CHECK(n==(allowed?34u:0u));
        raw[28]=(uint8_t)state;raw[29]=(uint8_t)flags;fix_crc(raw,sizeof raw);
        if (allowed) { CHECK(proto_raw_decode(raw,sizeof raw,&out)==PROTO_OK);equal_packet(&p,&out); }
        else rejected(raw,sizeof raw,expected);
    }
}
static void age_and_missing_sample(void)
{
    const uint16_t ages[]={0,99,100,65534,65535};
    const uint8_t flags[]={1,3,3,3,3,3,1};
    for (unsigned state=0;state<7;++state) for (unsigned i=0;i<5;++i) {
        proto_packet_t p=sample();p.body.observation.state=(uint8_t)state;
        p.body.observation.status=flags[state];p.body.observation.sample_age_ms=ages[i];
        CHECK(proto_packet_validate(&p)==(i<2?PROTO_OK:PROTO_ERR_SCHEMA));
        uint8_t raw[34];CHECK(unhex(raw_hex[0],raw,sizeof raw)==34);
        raw[28]=(uint8_t)state;raw[29]=flags[state];
        raw[30]=(uint8_t)ages[i];raw[31]=(uint8_t)(ages[i]>>8);fix_crc(raw,sizeof raw);
        if (i<2) { proto_packet_t out;CHECK(proto_raw_decode(raw,sizeof raw,&out)==PROTO_OK);equal_packet(&p,&out); }
        else rejected(raw,sizeof raw,PROTO_ERR_SCHEMA);
        p.body.observation.sample_ms=0; /* Zero is a valid uptime, not a sentinel alone. */
        CHECK(proto_packet_validate(&p)==(i<2 || (i==4 && state==0)?PROTO_OK:PROTO_ERR_SCHEMA));
        size_t n=999;
        CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==(i<2 || (i==4 && state==0)?PROTO_OK:PROTO_ERR_SCHEMA));
    }
    for (unsigned flags_value=0;flags_value<=1;++flags_value) {
        proto_packet_t p=sample(),out;uint8_t raw[34];size_t n;
        p.body.observation.state=PROTO_OBS_INVALID;p.body.observation.status=(uint8_t)flags_value;
        p.body.observation.sample_ms=0;p.body.observation.sample_age_ms=PROTO_OBS_NO_SAMPLE_AGE;
        CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
        CHECK(proto_raw_decode(raw,n,&out)==PROTO_OK);equal_packet(&p,&out);
    }
}
static void bad_headers_and_lengths(void)
{
    uint8_t raw[34],copy[35];CHECK(unhex(raw_hex[0],raw,sizeof raw)==34);
    for (unsigned which=0;which<4;++which) {
        proto_packet_t p=sample();uint8_t encoded[34];size_t n=999;
        if (which==0) p.version=2;
        if (which==1) p.source=PROTO_BRIDGE;
        if (which==2) p.epoch=1;
        if (which==3) p.body.observation.hand_boot_id=0;
        proto_status_t expected=which==0?PROTO_ERR_VERSION:(which==1?PROTO_ERR_SOURCE:PROTO_ERR_SCHEMA);
        CHECK(proto_raw_encode(&p,encoded,sizeof encoded,&n)==expected && n==0);
    }
    for (unsigned v=0;v<256;++v) {
        if (v!=1) { memcpy(copy,raw,34);copy[0]=(uint8_t)v;fix_crc(copy,34);rejected(copy,34,PROTO_ERR_VERSION); }
        if (v!=1) { memcpy(copy,raw,34);copy[2]=(uint8_t)v;fix_crc(copy,34);rejected(copy,34,PROTO_ERR_SOURCE); }
        if (v!=16) { memcpy(copy,raw,34);copy[3]=(uint8_t)v;fix_crc(copy,34);rejected(copy,34,PROTO_ERR_LENGTH); }
    }
    for (unsigned b=0;b<8;++b) {
        memcpy(copy,raw,34);copy[4+b]=1;fix_crc(copy,34);rejected(copy,34,PROTO_ERR_SCHEMA);
    }
    memcpy(copy,raw,34);memset(copy+16,0,8);fix_crc(copy,34);rejected(copy,34,PROTO_ERR_SCHEMA);
    memcpy(copy,raw,34);copy[1]=0xff;fix_crc(copy,34);rejected(copy,34,PROTO_ERR_TYPE);
    /* Retagging observation does not yield an existing control packet. */
    for (uint8_t type=1;type<=4;++type) {
        memcpy(copy,raw,34);copy[1]=type;fix_crc(copy,34);rejected(copy,34,PROTO_ERR_LENGTH);
    }
    for (size_t len=0;len<34;++len) {
        uint8_t tail[34];uint8_t *start=tail+sizeof tail-len;
        memcpy(start,raw,len);rejected(start,len,PROTO_ERR_LENGTH);
    }
    memcpy(copy,raw,34);copy[34]=0;rejected(copy,35,PROTO_ERR_LENGTH);
    for (size_t byte=0;byte<34;++byte) for (unsigned bit=0;bit<8;++bit) {
        memcpy(copy,raw,34);copy[byte]^=(uint8_t)(1u<<bit);
        rejected(copy,34,byte==3?PROTO_ERR_LENGTH:PROTO_ERR_CRC);
    }
}
static void guarded_capacities(void)
{
    proto_packet_t p=sample();
    for (unsigned uart=0;uart<2;++uart) for (size_t cap=0;cap<=39;++cap) {
        uint8_t guarded[41];memset(guarded,0xa5,sizeof guarded);size_t n=999;
        size_t need=uart?37:34;
        proto_status_t result=uart?proto_uart_encode(&p,guarded+1,cap,&n):proto_raw_encode(&p,guarded+1,cap,&n);
        CHECK(result==(cap<need?PROTO_ERR_CAPACITY:PROTO_OK));CHECK(n==(cap<need?0:need));
        CHECK(guarded[0]==0xa5);
        for (size_t i=cap+1;i<sizeof guarded;++i) CHECK(guarded[i]==0xa5);
    }
    uint8_t out[37],before[37];memset(out,0xa5,sizeof out);memcpy(before,out,sizeof out);
    p.body.observation.status=0xff;size_t n=999;
    CHECK(proto_uart_encode(&p,out,sizeof out,&n)==PROTO_ERR_SCHEMA && n==0);
    CHECK(memcmp(out,before,sizeof out)==0);
}
static unsigned feed(proto_uart_parser_t *p,const uint8_t *wire,size_t n,uint32_t *at)
{
    unsigned packets=0;
    for (size_t i=0;i<n;++i) {
        proto_packet_t out=sample();uint8_t before[sizeof out];memcpy(before,&out,sizeof out);
        proto_uart_event_t e=proto_uart_parser_feed(p,wire[i],(*at)++,&out);
        if (e==PROTO_UART_PACKET) ++packets;
        else CHECK(memcmp(before,&out,sizeof out)==0);
    }
    return packets;
}
static void control_ingress_and_recovery(void)
{
    uint8_t obs[37],legacy[37];size_t obs_n=unhex(uart_hex[0],obs,sizeof obs);
    for (unsigned ingress=0;ingress<4;++ingress) {
        proto_packet_t p=sample();proto_uart_parser_t parser;uint32_t at=UINT32_MAX-40u;
        CHECK(proto_validate_ingress(&p,(proto_ingress_t)ingress)==PROTO_ERR_INGRESS);
        CHECK(proto_uart_parser_init(&parser,(proto_ingress_t)ingress)==PROTO_OK);
        CHECK(feed(&parser,obs,obs_n,&at)==0 && parser.last_error==PROTO_ERR_INGRESS);
        CHECK(parser.stats.packets==0 && !parser.stream_fault);
        size_t v=ingress<2?1:(ingress==2?3:0);
        size_t n=unhex(reference_vectors[v].uart,legacy,sizeof legacy);
        CHECK(feed(&parser,legacy,n,&at)==1);
        CHECK(parser.stats.packets==1);
    }
    proto_packet_t p=sample();
    CHECK(proto_validate_ingress(&p,(proto_ingress_t)99)==PROTO_ERR_ARGUMENT);
}
static void malformed_uart(void)
{
    uint8_t good[37];size_t good_n=unhex(reference_vectors[0].uart,good,sizeof good);
    for (unsigned mode=0;mode<4;++mode) {
        proto_uart_parser_t p;uint8_t bad[40]={0};size_t n=0;uint32_t at=0;
        CHECK(proto_uart_parser_init(&p,PROTO_STM32_FROM_BRIDGE_UART)==PROTO_OK);
        proto_status_t expected=PROTO_ERR_LENGTH;
        if (mode==0) { bad[0]=0;bad[1]=4;bad[2]=0x11;bad[3]=0;n=4;expected=PROTO_ERR_COBS; }
        else if (mode==1) {
            bad[0]=0;memset(bad+1,1,36);bad[37]=0;n=38;expected=PROTO_ERR_OVERSIZE;
        } else {
            uint8_t raw[34];size_t encoded;
            CHECK(unhex(raw_hex[0],raw,sizeof raw)==34);
            if (mode==2) { raw[32]^=1;expected=PROTO_ERR_CRC; }
            CHECK(proto_cobs_encode(raw,mode==2?34:33,bad+1,sizeof bad-2,&encoded)==PROTO_OK);
            n=encoded+2;bad[n-1]=0;
        }
        CHECK(feed(&p,bad,n,&at)==0 && p.last_error==expected);
        CHECK(feed(&p,good,good_n,&at)==1);
    }
    proto_uart_parser_t p;uint8_t wire[37];uint32_t at=0;
    CHECK(unhex(uart_hex[0],wire,sizeof wire)==37);
    CHECK(proto_uart_parser_init(&p,PROTO_STM32_FROM_BRIDGE_UART)==PROTO_OK);
    CHECK(feed(&p,wire,36,&at)==0); /* Missing closing delimiter. */
    CHECK(proto_uart_parser_expire(&p,at+PROTO_UART_GAP_MS)==PROTO_UART_REJECTED);
    CHECK(p.last_error==PROTO_ERR_GAP);at+=PROTO_UART_GAP_MS+1u;
    CHECK(feed(&p,good,good_n,&at)==1);
}
static void run(const char *name,void (*fn)(void)) { fn();++tests;printf("PASS observation %s\n",name); }
int main(void)
{
    run("independent golden raw/UART bytes and CRC",golden_vectors);
    run("all seven states and explicit endian boundaries",all_states_and_endian);
    run("all 256 states x 256 flags",exhaustive_schema);
    run("99/100ms and missing sample sentinel",age_and_missing_sample);
    run("headers, lengths, truncation, corruption and no output mutation",bad_headers_and_lengths);
    run("bounded encode capacities and sentinels",guarded_capacities);
    run("all legacy ingress reject observation and recover",control_ingress_and_recovery);
    run("malformed COBS/CRC/oversize/truncation/gap and UART recovery",malformed_uart);
    printf("RESULT: observation %u tests passed, 0 failed, %lu checks\n",tests,checks);
    return 0;
}

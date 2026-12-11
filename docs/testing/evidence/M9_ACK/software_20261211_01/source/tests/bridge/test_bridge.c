#include "bridge_core.h"
#include "cobs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ID UINT64_C(0x1112131415161718)
#define EPOCH UINT64_C(0x0102030405060708)
static unsigned tests,checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
typedef struct { uint8_t wire[512]; size_t used,chunk; int error; br_tx_result_t done; } fake_t;
typedef struct { bridge_core_t b; fake_t io; } sim_t;
static int push(void *ctx,const uint8_t *p,size_t n)
{
    fake_t *f=ctx; if (f->error) return -1;
    if (n>f->chunk) n=f->chunk;
    CHECK(f->used+n<=sizeof f->wire); memcpy(f->wire+f->used,p,n); f->used+=n;
    return (int)n;
}
static br_tx_result_t done(void *ctx) { return ((fake_t *)ctx)->done; }
static void init(sim_t *s,uint64_t id,uint32_t now)
{
    memset(s,0,sizeof *s); s->io.chunk=PROTO_UART_MAX; s->io.done=BR_TX_DONE;
    br_port_t p={&s->io,push,done}; CHECK(br_init(&s->b,id,&p,now));
}
static proto_packet_t grant(uint64_t id,uint64_t epoch,uint32_t seq,uint8_t phase)
{
    proto_packet_t p={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=epoch,.seq=seq};
    p.body.grant.bridge_boot_id=id; p.body.grant.phase=phase; return p;
}
static void feed(sim_t *s,proto_packet_t p,uint32_t now)
{
    uint8_t wire[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK);
    CHECK(br_rx(&s->b,wire,n,now)); br_poll(&s->b,now);
}
static size_t hex(const char *text,uint8_t *out)
{
    size_t n=0; unsigned v; int used;
    while (sscanf(text," %2x%n",&v,&used)==1) { out[n++]=(uint8_t)v; text+=used; }
    return n;
}
static void vector(void)
{
    sim_t s; init(&s,ID,0);
    uint8_t raw[34],expected[37],actual[34]; size_t raw_n,wire_n,n;
    raw_n=hex("01 04 02 08 00 00 00 00 00 00 00 00 00 00 00 00 18 17 16 15 14 13 12 11 1F 59",raw);
    wire_n=hex("00 05 01 04 02 08 01 01 01 01 01 01 01 01 01 01 01 0B 18 17 16 15 14 13 12 11 1F 59 00",expected);
    br_poll(&s.b,0); CHECK(s.io.used==29 && wire_n==29 && raw_n==26);
    CHECK(memcmp(s.io.wire,expected,wire_n)==0);
    proto_packet_t p; CHECK(proto_raw_decode(raw,raw_n,&p)==PROTO_OK);
    CHECK(p.body.hello.bridge_boot_id==ID);
    CHECK(proto_raw_encode(&p,actual,sizeof actual,&n)==PROTO_OK && n==raw_n && memcmp(raw,actual,n)==0);
    CHECK(s.b.status.hello_attempted==1 && s.b.status.hello_accepted==1 && s.b.status.hello_completed==1);
}
static void cadence_and_completion(void)
{
    sim_t s; init(&s,ID,0); s.io.done=BR_TX_WAIT;
    br_poll(&s.b,0); CHECK(s.b.status.hello_accepted==1 && s.b.status.hello_completed==0);
    s.io.done=BR_TX_DONE; br_poll(&s.b,3); br_poll(&s.b,99);
    CHECK(s.b.status.hello_attempted==1 && s.b.status.hello_completed==1);
    br_poll(&s.b,100); CHECK(s.b.status.hello_attempted==2 && s.b.status.hello_completed==2);
    CHECK(s.io.used==58 && memcmp(s.io.wire,s.io.wire+29,29)==0);
    br_poll(&s.b,450); CHECK(s.b.status.hello_attempted==3); /* no catch-up burst */
}
static void matching_probe(void)
{
    sim_t s; init(&s,ID,0); feed(&s,grant(ID,EPOCH,0,PROTO_PROBE),1);
    CHECK(s.b.status.probes==1 && s.b.status.grants==1 && !s.b.status.peer_silent);
    CHECK(s.b.status.grant_epoch==EPOCH && s.b.status.grant_seq==0 && s.b.status.grant_phase==0);
    feed(&s,grant(ID,EPOCH,1,PROTO_RUN),2);
    CHECK(s.b.status.unexpected_phase==1 && s.b.status.probes==1 && s.io.used==29);
}
static void wrong_id(void)
{
    sim_t s; init(&s,ID,0); feed(&s,grant(ID+1,EPOCH,1,PROTO_PROBE),1);
    CHECK(s.b.status.wrong_boot_id==1 && s.b.status.grants==0 && s.b.status.peer_seen==0);
}
static void raw_frame(sim_t *s,uint8_t *raw,size_t n,bool crc,uint32_t now)
{
    uint8_t wire[64]; size_t encoded; uint16_t value;
    if (crc) { CHECK(proto_crc16(raw,n-2,&value)==PROTO_OK); raw[n-2]=(uint8_t)value; raw[n-1]=(uint8_t)(value>>8); }
    CHECK(proto_cobs_encode(raw,n,wire+1,sizeof wire-2,&encoded)==PROTO_OK);
    wire[0]=wire[encoded+1]=0; CHECK(br_rx(&s->b,wire,encoded+2,now)); br_poll(&s->b,now);
}
static void bad_wire(void)
{
    sim_t s; init(&s,ID,0); uint8_t raw[34]; size_t n;
    proto_packet_t p=grant(ID,EPOCH,1,PROTO_PROBE);
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); raw[n-1]^=1;
    raw_frame(&s,raw,n,false,0); CHECK(s.b.status.crc_errors==1);
    const uint8_t cobs[]={0,5,1,0}; CHECK(br_rx(&s.b,cobs,sizeof cobs,1)); br_poll(&s.b,1);
    CHECK(s.b.status.cobs_errors==1);
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); raw[3]=8;
    raw_frame(&s,raw,n,true,2); CHECK(s.b.status.length_errors==1);
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); raw[2]=PROTO_BRIDGE;
    raw_frame(&s,raw,n,true,3); CHECK(s.b.status.schema_errors==1 && s.b.status.last_reject==PROTO_ERR_SOURCE);
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); raw[16]=3;
    raw_frame(&s,raw,n,true,4); CHECK(s.b.status.schema_errors==2);
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); raw[0]=2;
    raw_frame(&s,raw,n,true,5); CHECK(s.b.status.last_reject==PROTO_ERR_VERSION);
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK); memset(raw+17,0,8);
    raw_frame(&s,raw,n,true,6); CHECK(s.b.status.last_reject==PROTO_ERR_SCHEMA);
    CHECK(s.b.status.grants==0 && s.b.status.online==1);
    feed(&s,p,7); CHECK(s.b.status.probes==1 && s.b.status.rx_rejected==7);
}
static void ingress(void)
{
    sim_t s; init(&s,ID,0);
    proto_packet_t p={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    p.body.hello.bridge_boot_id=ID; feed(&s,p,0);
    p=(proto_packet_t){.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE}; feed(&s,p,1);
    CHECK(s.b.status.ingress_errors==2 && s.b.status.rx_frames==0 && s.b.status.grants==0);
}
static void split_frames(void)
{
    uint8_t wire[37]; size_t n; proto_packet_t p=grant(ID,EPOCH,3,PROTO_PROBE);
    CHECK(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK);
    for(size_t i=0;i<=n;++i) {
        sim_t s; init(&s,ID,0);
        CHECK(br_rx(&s.b,wire,i,0)); br_poll(&s.b,0);
        CHECK(br_rx(&s.b,wire+i,n-i,9)); br_poll(&s.b,9);
        CHECK(s.b.status.probes==1 && s.b.status.rx_rejected==0);
    }
}
static void missing_delimiter(void)
{
    sim_t s; init(&s,ID,0); uint8_t wire[37]; size_t n;
    proto_packet_t p=grant(ID,EPOCH,1,PROTO_PROBE);
    CHECK(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK);
    CHECK(br_rx(&s.b,wire,n-1,0)); br_poll(&s.b,0); br_poll(&s.b,9);
    CHECK(s.b.status.gap_errors==0); br_poll(&s.b,10);
    CHECK(s.b.status.gap_errors==1 && s.b.status.probes==0);
    feed(&s,p,11); CHECK(s.b.status.probes==1 && s.b.status.online==1);
}
static void multiple_and_budget(void)
{
    sim_t s; init(&s,ID,0);
    for(uint32_t i=0;i<6;++i) {
        uint8_t w[37]; size_t n; proto_packet_t p=grant(ID,EPOCH,i,PROTO_PROBE);
        CHECK(proto_uart_encode(&p,w,sizeof w,&n)==PROTO_OK); CHECK(br_rx(&s.b,w,n,0));
    }
    br_poll(&s.b,0); CHECK(s.b.head-s.b.tail>0 && s.b.status.grants<6);
    br_poll(&s.b,1); CHECK(s.b.head==s.b.tail && s.b.status.probes==6 && s.b.status.grant_seq==5);
}
static void oversize_and_noise(void)
{
    sim_t s; init(&s,ID,0); uint8_t w[40]; memset(w,1,sizeof w); w[0]=0;
    CHECK(br_rx(&s.b,w,sizeof w,0)); br_poll(&s.b,0);
    CHECK(s.b.status.oversize_errors==1); feed(&s,grant(ID,EPOCH,1,PROTO_PROBE),1);
    CHECK(s.b.status.probes==1);
    sim_t t; init(&t,ID,0); const uint8_t noise[]={0xa1,0x88,0x23};
    CHECK(br_rx(&t.b,noise,sizeof noise,0)); br_poll(&t.b,0);
    feed(&t,grant(ID,EPOCH,1,PROTO_PROBE),1); CHECK(t.b.status.probes==1);
}
static void overflow_and_reboot(void)
{
    sim_t s; init(&s,ID,0); uint8_t w[257]={0};
    CHECK(!br_rx(&s.b,w,sizeof w,0)); CHECK(s.b.status.fault==BR_FAULT_RX_OVERFLOW);
    CHECK(s.b.status.rx_overflows==1 && !s.b.status.online);
    br_poll(&s.b,0); CHECK(s.io.used==0 && !br_request_hello(&s.b));
    br_port_t p={&s.io,push,done}; CHECK(!br_init(&s.b,ID+1,&p,0));
    sim_t new_boot; init(&new_boot,ID+1,1);
    feed(&new_boot,grant(ID,EPOCH,1,PROTO_PROBE),1); CHECK(new_boot.b.status.wrong_boot_id==1);
    feed(&new_boot,grant(ID+1,EPOCH+1,0,PROTO_PROBE),2); CHECK(new_boot.b.status.probes==1);
}
static void no_peer(void)
{
    sim_t s; init(&s,ID,0);
    for(uint32_t t=0;t<=300;++t) br_poll(&s.b,t);
    CHECK(s.b.status.no_peer_events==1 && s.b.status.silence_events==0);
    CHECK(s.b.status.online && s.b.status.hello_completed==4 && s.b.status.grants==0);
}
static void silence_replay(void)
{
    sim_t s; init(&s,ID,0); feed(&s,grant(ID,EPOCH,9,PROTO_PROBE),1);
    feed(&s,grant(ID,EPOCH,9,PROTO_PROBE),2); feed(&s,grant(ID,EPOCH,8,PROTO_PROBE),3);
    CHECK(s.b.status.duplicates==1 && s.b.status.reordered==1 && s.b.last_grant_ms==1);
    br_poll(&s.b,300); CHECK(!s.b.status.peer_silent); br_poll(&s.b,301);
    CHECK(s.b.status.peer_silent && s.b.status.silence_events==1 && s.b.status.online);
    feed(&s,grant(ID,EPOCH,10,PROTO_PROBE),302); CHECK(s.b.status.peer_resumes==1);
}
static void epoch_and_sequence_wrap(void)
{
    sim_t s; init(&s,ID,0);
    feed(&s,grant(ID,EPOCH,UINT32_MAX,PROTO_PROBE),0); feed(&s,grant(ID,EPOCH,0,PROTO_PROBE),1);
    CHECK(s.b.status.grants==2 && s.b.status.reordered==0);
    feed(&s,grant(ID,EPOCH+1,0,PROTO_PROBE),2);
    CHECK(s.b.status.epoch_changes==1 && s.b.status.grants==3 && s.io.used==29);
}
static void coalescing(void)
{
    sim_t s; init(&s,ID,0);
    for(unsigned i=0;i<10;++i) CHECK(br_request_hello(&s.b));
    CHECK(s.b.status.hello_coalesced==9 && s.b.pending_len==29);
    br_poll(&s.b,0); CHECK(s.b.status.hello_completed==1 && s.io.used==29 && !s.b.pending_len);
}
static void partial_tx(void)
{
    sim_t s; init(&s,ID,0); s.io.chunk=7;
    for(uint32_t t=0;t<5;++t) br_poll(&s.b,t);
    CHECK(s.b.status.hello_accepted==1 && s.b.status.hello_completed==1 && s.io.used==29);
    sim_t expected; init(&expected,ID,0); br_poll(&expected.b,0);
    CHECK(memcmp(s.io.wire,expected.io.wire,29)==0);
}
static void tx_failure_timeout(void)
{
    sim_t s; init(&s,ID,0); s.io.error=1; br_poll(&s.b,0);
    CHECK(s.b.status.fault==BR_FAULT_TX_ERROR && s.b.status.tx_errors==1);
    CHECK(!s.b.status.online && s.b.status.hello_accepted==0);
    init(&s,ID,0); s.io.done=BR_TX_ERROR; br_poll(&s.b,0);
    CHECK(s.b.status.tx_errors==1 && s.b.status.hello_completed==0 && !s.b.status.online);
    init(&s,ID,0); s.io.done=BR_TX_WAIT; br_poll(&s.b,0); br_poll(&s.b,9);
    CHECK(s.b.status.online); uint8_t saved[37]; memcpy(saved,s.b.active,sizeof saved);
    br_poll(&s.b,10); CHECK(s.b.status.fault==BR_FAULT_TX_TIMEOUT && s.b.status.tx_timeouts==1);
    s.io.done=BR_TX_DONE; br_poll(&s.b,11);
    CHECK(!s.b.status.hello_completed && memcmp(saved,s.b.active,sizeof saved)==0);
    init(&s,ID,0); s.io.chunk=0; br_poll(&s.b,0); br_poll(&s.b,10);
    CHECK(s.b.status.tx_busy==1 && s.b.status.tx_timeouts==1 && !s.b.status.hello_accepted);
}
static void faults_and_time_wrap(void)
{
    for(br_fault_t f=BR_FAULT_UART_OVERFLOW;f<=BR_FAULT_CLOCK;f=(br_fault_t)(f+1)) {
        sim_t s; init(&s,ID,0); br_fault(&s.b,f); br_fault(&s.b,BR_FAULT_RX_OVERFLOW);
        CHECK(s.b.status.fault==f && s.b.status.stream_faults==1);
        /* No wire is ever generated after a stream fault. */
        br_poll(&s.b,100); CHECK(s.io.used==0);
    }
    sim_t s; init(&s,ID,UINT32_MAX-50u); br_poll(&s.b,UINT32_MAX-50u); br_poll(&s.b,49);
    CHECK(s.b.status.hello_completed==2 && s.b.status.online);
    br_poll(&s.b,48); CHECK(s.b.status.fault==BR_FAULT_CLOCK);
}
static void arguments(void)
{
    bridge_core_t b={0}; fake_t io={0}; br_port_t p={&io,push,done};
    CHECK(!br_init(NULL,ID,&p,0) && !br_init(&b,0,&p,0) && !br_init(&b,ID,NULL,0));
    CHECK(br_init(&b,ID,&p,0) && !br_init(&b,ID+1,&p,1));
    CHECK(!br_rx(&b,NULL,1,0) && br_rx(&b,NULL,0,0));
    CHECK(!br_request_hello(NULL)); br_poll(NULL,0); br_fault(NULL,BR_FAULT_CLOCK);
}
static void run(const char *name,void (*fn)(void)) { fn(); ++tests; printf("PASS %s\n",name); }
int main(void)
{
    puts("M4.1 fake clock/UART/boot ID; no physical ESP32 or UART measurements");
    run("Revision2 literal HELLO raw/UART vector",vector);
    run("100ms HELLO; accepted is not completed",cadence_and_completion);
    run("matching PROBE and unexpected RUN observation without REPORT",matching_probe);
    run("wrong boot ID cannot establish peer",wrong_id);
    run("CRC COBS length source phase version and zero ID rejection",bad_wire);
    run("HELLO/STOP wrong ingress",ingress);
    run("all split boundaries with gap9",split_frames);
    run("missing delimiter and gap9/10 recovery",missing_delimiter);
    run("multiple frames with128-byte bounded drain",multiple_and_budget);
    run("oversize/noise resynchronization",oversize_and_noise);
    run("ring overflow quarantine; reboot rejects old boot ID",overflow_and_reboot);
    run("no STM32 is expected silence, not UART failure",no_peer);
    run("duplicate/reordered cannot extend silence timer",silence_replay);
    run("epoch changes and sequence wrap",epoch_and_sequence_wrap);
    run("one pending HELLO coalesces bounded requests",coalescing);
    run("partial FIFO acceptance retains frame",partial_tx);
    run("TX start/error/timeout/late completion and BUSY",tx_failure_timeout);
    run("stream faults quarantine; time wrap/regression",faults_and_time_wrap);
    run("arguments and live reinitialization refused",arguments);
    printf("RESULT: %u bridge tests passed, 0 failed, %u checks\n",tests,checks);
    return 0;
}

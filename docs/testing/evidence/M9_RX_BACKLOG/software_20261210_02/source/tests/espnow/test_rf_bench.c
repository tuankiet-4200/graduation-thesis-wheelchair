#include "rf_bench.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned checks, tests;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__func__,__LINE__,#x); exit(1); } } while (0)
/* Synthetic host-only peer address; never put into firmware configuration. */
static const uint8_t peer[6]={2,1,2,3,4,5};
static rb_core_t init(bool hand, uint32_t now)
{
    rb_core_t b={0}; CHECK(rb_init(&b,hand,42,peer,now)); return b;
}
static size_t packet(uint8_t *raw, uint32_t seq, uint64_t id)
{
    proto_packet_t p={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,.epoch=1,.seq=seq};
    p.body.report.tx_boot_id=id;
    size_t n=0; CHECK(proto_raw_encode(&p,raw,PROTO_RAW_MAX,&n)==PROTO_OK); CHECK(n==28); return n;
}
static uint32_t take(rb_core_t *b, uint32_t now, uint8_t *copy, size_t *n)
{
    const uint8_t *raw=NULL; uint32_t ticket=0;
    CHECK(rb_take_tx(b,now,&raw,n,&ticket)); CHECK(*n==28);
    memcpy(copy,raw,*n); rb_send_result(b,true); return ticket;
}
static void mac_config(void)
{
    uint8_t m[6];
    CHECK(rb_mac_parse("02:01:02:03:04:05",m)); CHECK(memcmp(m,peer,6)==0);
    const char *bad[]={"","00:00:00:00:00:00","ff:ff:ff:ff:ff:ff","03:01:02:03:04:05",
        "02:01:02:03:04:0g","02-01:02:03:04:05","02:01:02:03:04:05x","02"};
    for (size_t i=0;i<sizeof bad/sizeof bad[0];++i) CHECK(!rb_mac_parse(bad[i],m));
    CHECK(!rb_mac_parse(NULL,m)); CHECK(!rb_mac_parse("02:01:02:03:04:05",NULL));
    rb_core_t b={0}; CHECK(!rb_init(&b,true,0,peer,0));
}
static void round_trip(void)
{
    rb_core_t h=init(true,0), b=init(false,0); uint8_t raw[34], echo[34]; size_t n,m;
    for (uint32_t i=0;i<300;++i) {
        uint32_t now=i*100;
        rb_poll(&h,now); uint32_t ht=take(&h,now,raw,&n);
        CHECK(raw[0]==1 && raw[1]==PROTO_REPORT && raw[2]==PROTO_GESTURE && raw[3]==10);
        rb_receive(&b,peer,raw,n,now+1,now+1);
        uint32_t bt=take(&b,now+2,echo,&m); CHECK(n==m && memcmp(raw,echo,n)==0);
        /* Reply may arrive before the local MAC callback. */
        rb_receive(&h,peer,echo,m,now+3,now+3);
        rb_complete(&h,ht,true); rb_complete(&b,bt,true);
        CHECK(h.status.replies==i+1 && b.status.rx_valid==i+1);
    }
    CHECK(h.status.tx_mac_ok==300 && b.status.tx_mac_ok==300);
    CHECK(h.status.fault==RB_OK && b.status.fault==RB_OK);
    CHECK(h.status.last_reply_seq==300 && b.status.last_seq==300);
}
static void validation(void)
{
    rb_core_t b=init(false,0); uint8_t raw[35], wrong[6]={4}; size_t n=packet(raw,1,42);
    rb_receive(&b,wrong,raw,n,0,0); CHECK(b.status.bad_peer==1);
    rb_receive(&b,peer,raw,0,0,0); rb_receive(&b,peer,raw,35,0,0);
    CHECK(b.status.bad_length==2);
    rb_receive(&b,peer,raw,n-1,0,0); raw[10]^=1; rb_receive(&b,peer,raw,n,0,0);
    CHECK(b.status.bad_packet==2); CHECK(b.status.rx_valid==0);
    proto_packet_t p={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    rb_receive(&b,peer,raw,n,0,0); CHECK(b.status.bad_packet==3); /* Bench accepts neutral REPORT only. */
    p=(proto_packet_t){.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,.epoch=1,.seq=1};
    p.body.report.tx_boot_id=42; p.body.report.command_id=PROTO_FORWARD;
    p.body.report.flags=PROTO_ENABLE_HELD;
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    rb_receive(&b,peer,raw,n,0,0); CHECK(b.status.bad_packet==4 && !b.pending);
    p.body.report.command_id=PROTO_STOP; p.body.report.flags=PROTO_ARM_EDGE;
    CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    rb_receive(&b,peer,raw,n,0,0); CHECK(b.status.bad_packet==5 && !b.pending);
}
static void sequence_policy(void)
{
    rb_core_t b=init(false,0); uint8_t raw[34], tx[34]; size_t n=packet(raw,UINT32_MAX,42),m;
    rb_receive(&b,peer,raw,n,0,0); uint32_t t=take(&b,0,tx,&m); rb_complete(&b,t,true);
    rb_receive(&b,peer,raw,n,1,1); CHECK(b.status.duplicate==1);
    n=packet(raw,UINT32_MAX-1,42); rb_receive(&b,peer,raw,n,2,2); CHECK(b.status.reordered==1);
    n=packet(raw,0,42); rb_receive(&b,peer,raw,n,3,3); CHECK(b.status.rx_valid==2);
    n=packet(raw,1,43); rb_receive(&b,peer,raw,n,4,4); CHECK(b.status.wrong_session==1);
    CHECK(b.status.last_seq==0 && b.status.session_id==42);
}
static void queue_overflow(void)
{
    rb_core_t b=init(false,0); uint8_t raw[34], tx[34]; size_t n=packet(raw,1,42),m;
    rb_receive(&b,peer,raw,n,0,0); uint32_t t=take(&b,0,tx,&m);
    n=packet(raw,2,42); rb_receive(&b,peer,raw,n,1,1); CHECK(b.pending && b.active);
    n=packet(raw,3,42); rb_receive(&b,peer,raw,n,2,2);
    CHECK(b.status.fault==RB_QUEUE_OVERFLOW && b.status.overflow==1);
    CHECK(memcmp(tx,b.active_raw,m)==0); rb_complete(&b,t,true);
    CHECK(b.status.stale_callbacks==1 && b.active);
}
static void tx_timeout(void)
{
    rb_core_t h=init(true,0); uint8_t raw[34]; size_t n;
    rb_poll(&h,0); uint32_t t=take(&h,0,raw,&n);
    rb_poll(&h,49); CHECK(h.status.fault==RB_OK);
    rb_poll(&h,50); CHECK(h.status.fault==RB_TX_TIMEOUT && h.active);
    rb_complete(&h,t,true); CHECK(h.status.stale_callbacks==1);
    rb_poll(&h,1000); CHECK(h.status.tx_started==1 && !h.pending);
    CHECK(memcmp(h.active_raw,raw,n)==0);
}
static void lifecycle(void)
{
    rb_core_t h=init(true,0); uint8_t raw[34]; size_t n;
    rb_poll(&h,0); uint32_t t=take(&h,0,raw,&n);
    rb_complete(&h,t+1,true); CHECK(h.status.fault==RB_CALLBACK_ERROR && h.active);
    h=init(true,0); rb_poll(&h,0); t=take(&h,0,raw,&n);
    rb_complete(&h,t,false); CHECK(h.status.tx_mac_fail==1 && !h.awaiting);
    rb_poll(&h,99); CHECK(!h.pending); rb_poll(&h,100); CHECK(h.pending);
    t=take(&h,100,raw,&n); rb_send_result(&h,false);
    CHECK(h.status.fault==RB_SEND_ERROR && h.status.send_errors==1);
    rb_complete(&h,t,true); CHECK(h.status.stale_callbacks==1);
}
static void reply_policy(void)
{
    rb_core_t h=init(true,0); uint8_t raw[34], wrong[34]; size_t n;
    rb_poll(&h,0); uint32_t t=take(&h,0,raw,&n); rb_complete(&h,t,true);
    (void)packet(wrong,2,42); rb_receive(&h,peer,wrong,n,1,1); CHECK(h.status.wrong_reply==1);
    rb_poll(&h,79); CHECK(h.awaiting); rb_poll(&h,80); CHECK(h.status.reply_timeouts==1);
    rb_receive(&h,peer,raw,n,81,81); CHECK(h.status.wrong_reply==2 && h.status.replies==0);
    rb_poll(&h,100); t=take(&h,100,raw,&n); rb_complete(&h,t,true);
    rb_receive(&h,peer,raw,n,101,101); rb_receive(&h,peer,raw,n,102,102);
    CHECK(h.status.replies==1 && h.status.wrong_reply==3);
}
static void wrap_and_age(void)
{
    uint32_t start=UINT32_MAX-10;
    rb_core_t h=init(true,start); uint8_t raw[34]; size_t n;
    rb_poll(&h,start); uint32_t t=take(&h,start,raw,&n); rb_complete(&h,t,true);
    rb_poll(&h,start+79); CHECK(h.status.reply_timeouts==0);
    rb_poll(&h,start+80); CHECK(h.status.reply_timeouts==1);
    rb_core_t b=init(false,0);
    rb_receive(&b,peer,raw,n,start,start+20); CHECK(b.status.stale_rx==1);
    rb_receive(&b,peer,raw,n,start,start+19); CHECK(b.status.rx_valid==1);
}
static void token_limit(void)
{
    rb_core_t h=init(true,0); const uint8_t *raw; size_t n; uint32_t t;
    h.ticket=UINT32_MAX; rb_poll(&h,0);
    CHECK(!rb_take_tx(&h,0,&raw,&n,&t)); CHECK(h.status.fault==RB_TICKET_EXHAUSTED);
}
static void malformed_fairness(void)
{
    rb_core_t b=init(false,0); uint8_t raw[34]={0};
    for (unsigned i=0;i<1000;++i) rb_receive(&b,peer,raw,28,i,i);
    CHECK(b.status.bad_packet==1000 && b.status.fault==RB_OK);
    size_t n=packet(raw,1,42); rb_receive(&b,peer,raw,n,1001,1001);
    CHECK(b.status.rx_valid==1 && b.pending);
}
int main(void)
{
    void (*cases[])(void)={mac_config,round_trip,validation,sequence_policy,queue_overflow,
        tx_timeout,lifecycle,reply_policy,wrap_and_age,token_limit,malformed_fairness};
    for (size_t i=0;i<sizeof cases/sizeof cases[0];++i) { cases[i](); ++tests; }
    printf("ESP-NOW bench: %u tests PASS, %u checks\n",tests,checks); return 0;
}

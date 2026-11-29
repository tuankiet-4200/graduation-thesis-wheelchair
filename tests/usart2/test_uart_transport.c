#include "uart_transport.h"
#include "usart2_loopback.h"
#include "cobs.h"
#include "../protocol/reference_vectors.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
static unsigned tests;
static unsigned long checks;
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(EXIT_FAILURE); \
} } while (0)

typedef struct {
    uint32_t now, depth, starts, arms, quiesces, packets;
    bool hw_pending;
    ut_port_result_t tx_result, rx_result, recovery_result;
    const uint8_t *tx_pointer;
    size_t tx_length;
    uint64_t tx_id;
    proto_packet_t last_packet;
} fake_t;

static uint32_t fake_lock(void *ctx)
{
    fake_t *f=ctx; uint32_t old=f->depth; ++f->depth; return old;
}
static void fake_unlock(void *ctx,uint32_t key)
{
    fake_t *f=ctx; CHECK(f->depth==key+1); f->depth=key;
}
static uint32_t fake_now(void *ctx) { return ((fake_t *)ctx)->now; }
static ut_port_result_t fake_tx(void *ctx,const uint8_t *p,size_t n,uint64_t id)
{
    fake_t *f=ctx; CHECK(f->depth!=0); CHECK(n<=PROTO_UART_MAX);
    if(f->tx_result==UT_PORT_OK) {
        ++f->starts; f->tx_pointer=p; f->tx_length=n; f->tx_id=id;
    }
    return f->tx_result;
}
static ut_port_result_t fake_rx(void *ctx)
{
    fake_t *f=ctx; CHECK(f->depth!=0); ++f->arms; return f->rx_result;
}
static ut_port_result_t fake_quiesce(void *ctx)
{
    fake_t *f=ctx; CHECK(f->depth==0); ++f->quiesces;
    if(f->recovery_result==UT_PORT_OK) { f->tx_pointer=NULL; f->tx_length=0; f->hw_pending=false; }
    return f->recovery_result;
}
static bool fake_pending(void *ctx) { fake_t *f=ctx; CHECK(f->depth!=0); return f->hw_pending; }
static void packet(void *ctx,const proto_packet_t *p)
{
    fake_t *f=ctx; CHECK(f->depth==0); ++f->packets; f->last_packet=*p;
}
static ut_port_t port(fake_t *f)
{
    return (ut_port_t){f,fake_lock,fake_unlock,fake_now,fake_tx,fake_rx,fake_quiesce,fake_pending};
}
static void init(uart_transport_t *u,fake_t *f)
{
    *f=(fake_t){0}; ut_port_t p=port(f); CHECK(ut_init(u,&p,packet,f)==UT_OK);
}
static size_t unhex(const char *hex,uint8_t *out,size_t capacity)
{
    size_t n=0;
    while(*hex) {
        char *end; unsigned long v=strtoul(hex,&end,16);
        CHECK(end!=hex && v<=255 && n<capacity); out[n++]=(uint8_t)v; hex=end;
        while(*hex==' ') ++hex;
    }
    return n;
}
static proto_packet_t fixture(size_t index)
{
    uint8_t raw[PROTO_RAW_MAX]; proto_packet_t p;
    size_t n=unhex(reference_vectors[index].raw,raw,sizeof raw);
    CHECK(proto_raw_decode(raw,n,&p)==PROTO_OK); return p;
}
static ut_ticket_t enqueue(uart_transport_t *u,size_t index)
{
    proto_packet_t p=fixture(index); ut_ticket_t t;
    CHECK(ut_send(u,&p,0,&t)==UT_OK); return t;
}
static void poll(uart_transport_t *u,fake_t *f,uint32_t now,size_t budget)
{
    f->now=now; ut_poll(u,now,budget); CHECK(f->depth==0);
    CHECK((uint32_t)(u->head-u->tail)<=UT_RX_CAPACITY);
    CHECK((uint32_t)(u->event_head-u->event_tail)<=UT_TX_EVENTS);
}
static void rx(uart_transport_t *u,const uint8_t *p,size_t n,uint32_t tick)
{
    for(size_t i=0;i<n;++i) CHECK(ut_rx_isr(u,p[i],tick));
}
static void drain(uart_transport_t *u)
{
    ut_tx_event_t e; unsigned n=0;
    while(ut_take_tx_event(u,&e)) { ++n; CHECK(n<=UT_TX_EVENTS); }
}

static void tx_lifecycle_and_storage(void)
{
    uart_transport_t u; fake_t f; ut_tx_event_t e;
    init(&u,&f); CHECK(ut_idle(&u));
    ut_ticket_t first=enqueue(&u,0);
    CHECK(u.stats.tx_start==0 && !ut_take_tx_event(&u,&e));
    poll(&u,&f,0,128);
    CHECK(u.stats.tx_start==1 && u.tx_state==UT_TX_ACTIVE);
    uint8_t expected[37],saved[37]; size_t n=unhex(reference_vectors[0].uart,expected,sizeof expected);
    CHECK(f.tx_length==n && memcmp(f.tx_pointer,expected,n)==0);
    memcpy(saved,f.tx_pointer,n);
    ut_ticket_t second=enqueue(&u,3), unused;
    proto_packet_t p=fixture(0);
    CHECK(ut_send(&u,&p,0,&unused)==UT_BUSY);
    CHECK(memcmp(f.tx_pointer,saved,n)==0);
    ut_tx_tc_isr(&u,first.transfer_id+100,2);
    CHECK(u.stats.stale_callbacks==1 && u.tx_state==UT_TX_ACTIVE);
    CHECK(memcmp(f.tx_pointer,saved,n)==0);
    ut_tx_tc_isr(&u,first.transfer_id,3);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_START && e.at_ms==0 && e.started);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_TC && e.at_ms==3 && e.started_at_ms==0);
    CHECK(!ut_take_tx_event(&u,&e));
    poll(&u,&f,3,128);
    CHECK(u.stats.tx_start==2 && u.active_ticket.transfer_id==second.transfer_id);
    ut_tx_tc_isr(&u,first.transfer_id,4);
    CHECK(u.tx_state==UT_TX_ACTIVE && u.stats.stale_callbacks==2);
    ut_tx_tc_isr(&u,second.transfer_id,5);
    drain(&u); poll(&u,&f,5,128); CHECK(ut_idle(&u));
    puts("TRACE TX: queued -> START(0) -> TC(3); active buffer stable; late ID does not retire next TX");
}

static void busy_queue_and_start_failure(void)
{
    uart_transport_t u; fake_t f; ut_tx_event_t e;
    init(&u,&f); f.tx_result=UT_PORT_BUSY; ut_ticket_t t=enqueue(&u,0);
    poll(&u,&f,0,128); CHECK(u.pending_valid && u.stats.tx_start==0 && u.stats.tx_busy==1);
    f.tx_result=UT_PORT_OK; poll(&u,&f,4,128);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_START && e.at_ms==4);
    ut_tx_tc_isr(&u,t.transfer_id,9); CHECK(u.stats.tx_tc==1);
    drain(&u); poll(&u,&f,9,128);
    init(&u,&f); f.tx_result=UT_PORT_BUSY; (void)enqueue(&u,0);
    poll(&u,&f,19,128); CHECK(u.pending_valid);
    poll(&u,&f,20,128); CHECK(!u.pending_valid && u.stats.tx_start==0);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_FAIL && !e.started && e.reason==UT_FAULT_CANCEL);
    init(&u,&f); f.tx_result=UT_PORT_ERROR; (void)enqueue(&u,0);
    poll(&u,&f,0,128); CHECK(u.tx_state==UT_TX_QUARANTINED && u.fault);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_FAIL && !e.started && e.reason==UT_FAULT_TX_START);
    CHECK(u.stats.tx_start==0);
    f.tx_result=UT_PORT_OK; poll(&u,&f,1,128);
    CHECK(u.stats.recoveries==1 && u.stats.tx_start==0 && ut_idle(&u));
}

static void timeout_abort_and_stale_generation(void)
{
    uart_transport_t u; fake_t f; ut_tx_event_t e;
    init(&u,&f); ut_ticket_t old=enqueue(&u,0); poll(&u,&f,0,128); drain(&u);
    uint8_t copy[37]; memcpy(copy,u.tx,u.tx_length); size_t n=u.tx_length;
    poll(&u,&f,9,128); CHECK(!u.fault && u.tx_state==UT_TX_ACTIVE);
    f.recovery_result=UT_PORT_BUSY;
    poll(&u,&f,10,128); CHECK(u.fault && u.tx_state==UT_TX_QUARANTINED);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_FAIL && e.started && e.reason==UT_FAULT_TX_TIMEOUT);
    CHECK(memcmp(u.tx,copy,n)==0);
    ut_tx_tc_isr(&u,old.transfer_id,11); CHECK(u.tx_state==UT_TX_QUARANTINED);
    poll(&u,&f,19,128); CHECK(!u.offline && memcmp(u.tx,copy,n)==0);
    poll(&u,&f,20,128); CHECK(u.offline && u.stats.recovery_failures==1);
    CHECK(memcmp(u.tx,copy,n)==0);
    f.recovery_result=UT_PORT_OK; ut_request_recovery(&u,UT_FAULT_CANCEL);
    poll(&u,&f,21,128); CHECK(u.ready && !u.fault && u.stats.recoveries==1);
    CHECK(ut_rx_cut(&u).stream_fault); /* Sticky diagnostic never grants permission. */
    ut_ticket_t fresh=enqueue(&u,0); CHECK(fresh.transfer_id>old.transfer_id);
    poll(&u,&f,22,128); ut_tx_tc_isr(&u,old.transfer_id,23);
    CHECK(u.tx_state==UT_TX_ACTIVE && u.stats.tx_tc==0);
    ut_tx_tc_isr(&u,fresh.transfer_id,24); drain(&u); poll(&u,&f,24,128);
    CHECK(ut_idle(&u));
    puts("TRACE TX timeout: 9 active, 10 FAIL, abort pending quarantines buffer, 20 offline, explicit recovery never reuses ID");
}

static void captured_tc_before_main_delay(void)
{
    uart_transport_t u; fake_t f; ut_tx_event_t e;
    init(&u,&f); ut_ticket_t t=enqueue(&u,0); poll(&u,&f,0,128);
    ut_tx_tc_isr(&u,t.transfer_id,9);
    poll(&u,&f,100,128); /* Clock of TC evidence, not later processing time. */
    CHECK(u.stats.tx_tc==1 && u.stats.tx_fail==0 && !u.fault);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_START);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_TC && e.at_ms==9);
    init(&u,&f); t=enqueue(&u,0); poll(&u,&f,0,128);
    ut_tx_tc_isr(&u,t.transfer_id,10); CHECK(u.fault && u.stats.tx_tc==0);
    poll(&u,&f,10,128); CHECK(u.stats.tx_fail==1);
}

static void tx_clock_wrap_and_application_token(void)
{
    for(uint32_t age=9;age<=10;++age) {
        uart_transport_t u; fake_t f; ut_tx_event_t e; init(&u,&f);
        f.now=UINT32_MAX-4u;
        proto_packet_t p=fixture(1); ut_ticket_t t;
        CHECK(ut_send(&u,&p,UINT64_C(0xabcdef1234567890),&t)==UT_OK);
        CHECK(t.application_generation==UINT64_C(0xabcdef1234567890));
        CHECK(t.epoch==UINT64_C(0x0102030405060708) && t.seq==UINT32_C(0xfffffffe));
        poll(&u,&f,UINT32_MAX-4u,128);
        CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_START);
        CHECK(e.ticket.application_generation==t.application_generation && e.at_ms==UINT32_MAX-4u);
        ut_tx_tc_isr(&u,t.transfer_id,UINT32_MAX-4u+age);
        poll(&u,&f,UINT32_MAX-4u+age,128);
        CHECK(ut_take_tx_event(&u,&e) && e.type==(age==9?UT_EVENT_TC:UT_EVENT_FAIL));
        CHECK(e.ticket.transfer_id==t.transfer_id && e.ticket.application_generation==t.application_generation);
    }
    uart_transport_t u; fake_t f; ut_tx_event_t e; init(&u,&f);
    f.now=UINT32_MAX-4u; f.tx_result=UT_PORT_BUSY;
    (void)enqueue(&u,0); poll(&u,&f,UINT32_MAX-4u+19u,128); CHECK(u.pending_valid);
    poll(&u,&f,UINT32_MAX-4u+20u,128);
    CHECK(!u.pending_valid && ut_take_tx_event(&u,&e) && e.type==UT_EVENT_FAIL && !e.started);
}

static void event_backpressure(void)
{
    uart_transport_t u; fake_t f; ut_tx_event_t e;
    init(&u,&f);
    for(uint32_t i=0;i<2;++i) {
        ut_ticket_t t=enqueue(&u,0); poll(&u,&f,i*3u,128);
        ut_tx_tc_isr(&u,t.transfer_id,i*3u+1u); poll(&u,&f,i*3u+1u,128);
    }
    CHECK(u.event_head-u.event_tail==4);
    proto_packet_t p=fixture(0); ut_ticket_t ticket;
    CHECK(ut_send(&u,&p,0,&ticket)==UT_BUSY);
    CHECK(ut_take_tx_event(&u,&e));
    (void)enqueue(&u,0); poll(&u,&f,7,128); CHECK(u.stats.tx_start==2);
    CHECK(ut_take_tx_event(&u,&e)); poll(&u,&f,8,128); CHECK(u.stats.tx_start==3);
    /* Two free entries suffice for START+terminal; credit for another pending
     * FAIL is refused until more events have been drained. */
    poll(&u,&f,9,128); CHECK(u.stats.tx_start==3);
    CHECK(ut_send(&u,&p,0,&ticket)==UT_BUSY);
    ut_error_isr(&u,8); poll(&u,&f,10,128);
    CHECK(u.stats.tx_event_overflow==0 && u.stats.tx_fail==1);
    drain(&u);
    init(&u,&f); (void)enqueue(&u,0); poll(&u,&f,0,128);
    (void)enqueue(&u,3); ut_error_isr(&u,8); poll(&u,&f,1,128);
    CHECK(u.stats.tx_fail==2);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_START);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_FAIL && e.started);
    CHECK(ut_take_tx_event(&u,&e) && e.type==UT_EVENT_FAIL && !e.started);
    CHECK(u.stats.tx_event_overflow==0);
}

static void rx_timestamp_and_budget(void)
{
    uart_transport_t u; fake_t f; uint8_t bytes[256]; size_t total=0;
    init(&u,&f);
    const size_t indices[]={0,2,3,4,5};
    for(size_t i=0;i<COUNT(indices);++i)
        total+=unhex(reference_vectors[indices[i]].uart,bytes+total,sizeof bytes-total);
    CHECK(total==143);
    rx(&u,bytes,total,5); CHECK(f.packets==0);
    poll(&u,&f,50,128); CHECK(u.head-u.tail==15 && u.parser.stats.gap_errors==0);
    CHECK(ut_rx_cut(&u).bytes_pending);
    poll(&u,&f,51,128); CHECK(f.packets==5 && u.stats.rx_packets==5 && u.stats.rx_rejected==0);
    CHECK(!ut_rx_cut(&u).bytes_pending);
    init(&u,&f);
    size_t n=unhex(reference_vectors[0].uart,bytes,sizeof bytes);
    rx(&u,bytes,10,0); poll(&u,&f,5,128);
    f.hw_pending=true; poll(&u,&f,20,128);
    CHECK(u.parser.used!=0 && u.stats.rx_rejected==0 && ut_rx_cut(&u).bytes_pending);
    f.hw_pending=false;
    rx(&u,bytes+10,n-10,9); poll(&u,&f,50,128);
    CHECK(f.packets==1 && u.stats.rx_rejected==0);
    init(&u,&f); rx(&u,bytes,10,1); f.now=1;
    ut_poll(&u,0,128); /* Main's captured tick predates a later RX ISR. */
    CHECK(u.parser.used!=0 && u.stats.rx_rejected==0);
    poll(&u,&f,10,128); CHECK(u.stats.rx_rejected==0);
    poll(&u,&f,11,128); CHECK(u.stats.rx_rejected==1);
}

static void malformed_recovery_and_gaps(void)
{
    for(unsigned mode=0;mode<5;++mode) {
        uart_transport_t u; fake_t f; uint8_t good[37],bad[64];
        init(&u,&f); size_t n=unhex(reference_vectors[0].uart,good,sizeof good);
        size_t length=n; memcpy(bad,good,n);
        if(mode==0) { bad[n-2]^=1; }
        if(mode==1) { length=10; }
        if(mode==2) { bad[0]=0; memset(bad+1,1,36); bad[37]=0; length=38; }
        if(mode==3) { bad[1]=0xff; }
        if(mode==4) { memmove(bad+6,bad+5,n-5); bad[5]=0x55; length=n+1; }
        rx(&u,bad,length,0); rx(&u,good,n,1); poll(&u,&f,1,128);
        CHECK(f.packets==1 && u.stats.rx_rejected>=1 && !u.fault);
    }
    for(uint32_t gap=9;gap<=10;++gap) {
        uart_transport_t u; fake_t f; uint8_t good[37];
        init(&u,&f); size_t n=unhex(reference_vectors[0].uart,good,sizeof good);
        rx(&u,good,10,UINT32_MAX-4u); poll(&u,&f,UINT32_MAX-4u,128);
        rx(&u,good+10,n-10,UINT32_MAX-4u+gap); poll(&u,&f,UINT32_MAX-4u+gap,128);
        CHECK(f.packets==(gap==9?1u:0u));
        rx(&u,good,n,UINT32_MAX-4u+gap+1u); poll(&u,&f,UINT32_MAX-4u+gap+1u,128);
        CHECK(f.packets==(gap==9?2u:1u));
    }
    uart_transport_t u; fake_t f; uint8_t good[37];
    init(&u,&f); size_t n=unhex(reference_vectors[0].uart,good,sizeof good);
    rx(&u,good,8,0); poll(&u,&f,0,128); poll(&u,&f,10,128);
    CHECK(u.stats.rx_rejected==1 && !ut_rx_cut(&u).parser_partial);
    rx(&u,good,n,11); poll(&u,&f,11,128); CHECK(f.packets==1);
}

static void overflow_errors_and_recovery(void)
{
    uart_transport_t u; fake_t f; uint8_t good[37];
    init(&u,&f);
    for(unsigned i=0;i<256;++i) CHECK(ut_rx_isr(&u,1,0));
    CHECK(!ut_rx_isr(&u,1,0));
    CHECK(u.stats.rx_overflow==1 && u.fault && ut_rx_cut(&u).stream_fault);
    poll(&u,&f,1,128); CHECK(u.stats.recoveries==1 && u.head==u.tail && u.rx_generation==2);
    size_t n=unhex(reference_vectors[0].uart,good,sizeof good);
    rx(&u,good,n,2); poll(&u,&f,2,128); CHECK(f.packets==1);
    ut_ticket_t t=enqueue(&u,0); poll(&u,&f,3,128); drain(&u);
    ut_error_isr(&u,8); CHECK(u.stats.hal_errors==1 && u.stats.last_hal_error==8);
    ut_tx_tc_isr(&u,t.transfer_id,4); CHECK(u.stats.tx_tc==0);
    poll(&u,&f,4,128); CHECK(u.stats.tx_fail==1 && u.stats.recoveries==2);
    drain(&u);
    ut_rx_arm_failed_isr(&u); f.rx_result=UT_PORT_ERROR;
    poll(&u,&f,5,128); CHECK(u.offline && u.stats.recovery_failures==1);
    f.rx_result=UT_PORT_OK; ut_request_recovery(&u,UT_FAULT_RX_ARM);
    poll(&u,&f,6,128); CHECK(u.ready && !u.offline);
    CHECK(ut_rx_cut(&u).stream_fault); /* HAL repair is not Safety recovery. */
}

static void cursor_and_id_boundaries(void)
{
    uart_transport_t u; fake_t f; init(&u,&f);
    u.head=u.tail=UINT32_MAX-1u;
    CHECK(ut_rx_isr(&u,0,0) && ut_rx_isr(&u,0,0));
    CHECK(u.head==0 && u.rx_generation==2);
    poll(&u,&f,0,128); CHECK(u.tail==0 && !ut_rx_cut(&u).bytes_pending);
    u.next_transfer_id=UINT64_MAX;
    proto_packet_t p=fixture(0); ut_ticket_t t;
    CHECK(ut_send(&u,&p,0,&t)==UT_NOT_READY && u.offline);
    init(&u,&f); u.head=u.tail=UINT32_MAX; u.rx_generation=UINT32_MAX;
    CHECK(!ut_rx_isr(&u,0,0) && u.offline);
    init(&u,&f); (void)enqueue(&u,0); poll(&u,&f,0,128); drain(&u);
    (void)enqueue(&u,3);
    uint8_t saved[37]; memcpy(saved,u.tx,u.tx_length);
    u.head=u.tail=UINT32_MAX; u.rx_generation=UINT32_MAX;
    CHECK(!ut_rx_isr(&u,0,0) && u.offline); poll(&u,&f,1,128);
    CHECK(u.stats.tx_fail==2 && u.tx_state==UT_TX_QUARANTINED);
    CHECK(memcmp(saved,u.tx,u.tx_length)==0 && f.quiesces==0);
}

static void loop_cycle(usart2_loopback_t *l,uart_transport_t *u,fake_t *f,uint32_t now)
{
    poll(u,f,now,128);
    ut_tx_event_t e;
    while(ut_take_tx_event(u,&e)) lb_tx_event(l,&e);
    lb_step(l,u,now);
}

static void loopback_all_vectors(void)
{
    uart_transport_t u; fake_t f; usart2_loopback_t l;
    init(&u,&f); lb_init(&l); u.on_packet=lb_packet; u.packet_context=&l;
    CHECK(l.state==LB_IDLE && f.starts==0);
    for(size_t i=0;i<6;++i) {
        uint8_t expected[34]; size_t expected_n=unhex(reference_vectors[i].raw,expected,sizeof expected),actual_n;
        const uint8_t *actual=lb_reference_raw(i,&actual_n);
        CHECK(actual_n==expected_n && memcmp(actual,expected,expected_n)==0);
    }
    CHECK(lb_start(&l,&u,0)==UT_OK);
    uint64_t echoed=0;
    for(uint32_t now=0;now<100 && l.state==LB_RUNNING;++now) {
        loop_cycle(&l,&u,&f,now);
        if(u.tx_state==UT_TX_ACTIVE && f.tx_id!=echoed) {
            uint8_t expected[37]; size_t n=unhex(reference_vectors[l.frame_index].uart,expected,sizeof expected);
            CHECK(n==f.tx_length && memcmp(expected,f.tx_pointer,n)==0);
            rx(&u,f.tx_pointer,f.tx_length,now);
            ut_tx_tc_isr(&u,f.tx_id,now);
            echoed=f.tx_id;
        }
    }
    CHECK(l.state==LB_PASS && l.error==LB_ERROR_NONE && l.verified==6 && l.verified_mask==0x3f);
    CHECK(l.tx_starts==6 && l.tx_completes==6 && u.stats.rx_packets==6 && u.stats.rx_bytes==173);
    CHECK(u.stats.rx_rejected==0 && u.stats.tx_fail==0 && u.stats.hal_errors==0);
    CHECK(u.parser.ingress==PROTO_STM32_FROM_BRIDGE_UART);
    printf("TRACE simulated loopback: verified=%u mask=%02X START=%u TC=%u RX_bytes=%u, no hardware claim\n",
           (unsigned)l.verified,(unsigned)l.verified_mask,(unsigned)l.tx_starts,(unsigned)l.tx_completes,(unsigned)u.stats.rx_bytes);
}

static void loopback_negative_cases(void)
{
    for(unsigned mode=0;mode<4;++mode) {
        uart_transport_t u; fake_t f; usart2_loopback_t l;
        init(&u,&f); lb_init(&l); u.on_packet=lb_packet; u.packet_context=&l;
        CHECK(lb_start(&l,&u,0)==UT_OK);
        loop_cycle(&l,&u,&f,0); loop_cycle(&l,&u,&f,1);
        CHECK(u.tx_state==UT_TX_ACTIVE);
        if(mode==0) { /* No echo, despite TC. */
            ut_tx_tc_isr(&u,f.tx_id,2); loop_cycle(&l,&u,&f,2); loop_cycle(&l,&u,&f,100);
            CHECK(l.state==LB_FAIL && l.error==LB_ERROR_TIMEOUT);
        } else if(mode==1) {
            uint8_t bad[37]; memcpy(bad,f.tx_pointer,f.tx_length); bad[f.tx_length-2]^=1;
            rx(&u,bad,f.tx_length,2); ut_tx_tc_isr(&u,f.tx_id,2);
            loop_cycle(&l,&u,&f,2); CHECK(l.state==LB_FAIL && l.error==LB_ERROR_STREAM);
        } else if(mode==2) {
            rx(&u,f.tx_pointer,f.tx_length,2); rx(&u,f.tx_pointer,f.tx_length,2);
            ut_tx_tc_isr(&u,f.tx_id,2); loop_cycle(&l,&u,&f,2);
            CHECK(l.state==LB_FAIL && l.error==LB_ERROR_FRAME);
        } else {
            lb_cancel(&l,&u); loop_cycle(&l,&u,&f,2);
            CHECK(l.state==LB_FAIL && l.error==LB_ERROR_CANCEL && u.stats.tx_fail==1);
        }
        CHECK(l.verified==0 && l.state!=LB_PASS);
    }
}

static void invalid_arguments(void)
{
    uart_transport_t u; fake_t f; init(&u,&f); ut_ticket_t t; proto_packet_t p=fixture(0);
    ut_port_t invalid={0}; ut_tx_event_t e;
    CHECK(ut_init(NULL,&invalid,NULL,NULL)==UT_ARGUMENT);
    CHECK(ut_init(&u,&invalid,NULL,NULL)==UT_ARGUMENT);
    CHECK(ut_send(NULL,&p,0,&t)==UT_ARGUMENT);
    CHECK(ut_send(&u,NULL,0,&t)==UT_ARGUMENT);
    CHECK(ut_send(&u,&p,0,NULL)==UT_ARGUMENT);
    p.version=99; CHECK(ut_send(&u,&p,0,&t)==UT_CODEC_ERROR);
    CHECK(!ut_take_tx_event(NULL,&e) && !ut_take_tx_event(&u,NULL));
    CHECK(!ut_rx_isr(NULL,0,0)); ut_tx_tc_isr(NULL,0,0); ut_error_isr(NULL,0);
    ut_rx_arm_failed_isr(NULL); ut_request_recovery(NULL,0); ut_poll(NULL,0,0);
    ut_snapshot(NULL,NULL); CHECK(ut_rx_cut(NULL).stream_fault && !ut_idle(NULL));
    CHECK(ut_set_ingress(NULL,PROTO_STM32_FROM_BRIDGE_UART)==UT_ARGUMENT);
    CHECK(ut_set_ingress(&u,(proto_ingress_t)99)==UT_ARGUMENT);
    CHECK(lb_reference_raw(6,NULL)==NULL); lb_init(NULL); lb_cancel(NULL,NULL);
    lb_packet(NULL,&p); lb_tx_event(NULL,&e); lb_step(NULL,NULL,0);
    CHECK(lb_start(NULL,&u,0)==UT_ARGUMENT);
}

typedef struct {
    uart_transport_t *u; fake_t *f;
    wb_phase_t active, deny, fail_end;
    unsigned limit, used, frames;
    uint32_t timestamp, generation;
    uint8_t raw[PROTO_RAW_MAX]; size_t length;
} slices_t;
static wb_result_t slice_begin(void *p, wb_phase_t phase)
{
    slices_t *s=p; CHECK(s->f->depth==0 && s->active==WB_NONE);
    if (phase==s->deny) return WB_DEFER;
    if (phase==WB_RX_BYTE || phase==WB_RX_FRAME) {
        if (s->used==s->limit) return WB_DEFER;
        ++s->used;
    }
    s->active=phase; return WB_ALLOW;
}
static bool slice_end(void *p, wb_phase_t phase)
{
    slices_t *s=p; CHECK(s->f->depth==0 && s->active==phase); s->active=WB_NONE;
    if (phase==s->fail_end) { s->fail_end=WB_NONE; return false; }
    return true;
}
static void borrowed_frame(void *p, const ut_frame_t *frame)
{
    slices_t *s=p;
    CHECK(s->f->depth==0 && s->active==WB_RX_FRAME);
    CHECK(frame->raw==s->u->parser.decoded_raw && frame->length<=sizeof s->raw);
    CHECK(frame->ingress==PROTO_STM32_FROM_BRIDGE_UART);
    proto_packet_t packet;
    CHECK(proto_raw_decode(frame->raw,frame->length,&packet)==PROTO_OK && packet.type==PROTO_BRIDGE_HELLO);
    memcpy(s->raw,frame->raw,frame->length); s->length=frame->length;
    s->timestamp=frame->at_ms; s->generation=frame->rx_generation; ++s->frames;
}
static size_t hello_wire(uint8_t *out, uint64_t id)
{
    proto_packet_t p={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    p.body.hello.bridge_boot_id=id; size_t n;
    CHECK(proto_uart_encode(&p,out,PROTO_UART_MAX,&n)==PROTO_OK); return n;
}
static void slicing_partial_and_lifetime(void)
{
    uart_transport_t u; fake_t f; init(&u,&f);
    slices_t s={.u=&u,.f=&f,.limit=3};
    ut_set_work_hooks(&u,(work_hooks_t){&s,slice_begin,slice_end});
    ut_set_frame_handler(&u,borrowed_frame,&s);
    uint8_t b[PROTO_UART_MAX]; size_t n=hello_wire(b,11);
    rx(&u,b,n,UINT32_MAX-1u); n=hello_wire(b,12); rx(&u,b,n,UINT32_MAX);
    f.now=0; /* buffered ingress crosses HAL wrap, parser uses ingress times */
    for (unsigned i=0;i<40 && s.frames<2;++i) {
        s.used=0; ut_poll_result_t r=ut_poll(&u,f.now,128);
        CHECK(u.slice.last_bytes<=3 && u.slice.last_frames<=1 && s.active==WB_NONE);
        if (s.frames<2) CHECK(r==UT_POLL_YIELD);
        else CHECK(r==UT_POLL_DONE);
    }
    CHECK(s.frames==2 && s.timestamp==UINT32_MAX && s.generation==1);
    proto_packet_t p; CHECK(proto_raw_decode(s.raw,s.length,&p)==PROTO_OK && p.body.hello.bridge_boot_id==12);
    CHECK(u.stats.rx_packets==2 && u.stats.rx_rejected==0 && u.slice.max_bytes<=8);
    CHECK(u.head==u.tail && u.slice.yields>0);
}
static void slicing_no_dequeue_and_tx_quarantine(void)
{
    uart_transport_t u; fake_t f; init(&u,&f);
    slices_t s={.u=&u,.f=&f,.limit=128,.deny=WB_RX_FRAME};
    ut_set_work_hooks(&u,(work_hooks_t){&s,slice_begin,slice_end});
    ut_set_frame_handler(&u,borrowed_frame,&s);
    ut_ticket_t ticket=enqueue(&u,0); poll(&u,&f,0,128);
    const uint8_t *active=f.tx_pointer;
    uint8_t b[PROTO_UART_MAX],saved[PROTO_UART_MAX]; memcpy(saved,active,f.tx_length);
    size_t n=hello_wire(b,99); rx(&u,b,n,5); f.now=5;
    for (unsigned i=0;i<5;++i) { s.used=0; CHECK(ut_poll(&u,5,128)==UT_POLL_YIELD); }
    CHECK(u.tail==n-1 && s.frames==0 && u.parser.used!=0);
    uint32_t tail=u.tail; s.used=0; CHECK(ut_poll(&u,5,128)==UT_POLL_YIELD && u.tail==tail);
    s.deny=WB_NONE; s.fail_end=WB_RX_FRAME; s.used=0;
    CHECK(ut_poll(&u,5,128)==UT_POLL_FAULT && s.frames==1);
    CHECK(u.fault && (u.stats.faults_latched&UT_FAULT_BUDGET)!=0 && u.tx_state==UT_TX_ACTIVE);
    CHECK(f.tx_pointer==active && memcmp(saved,active,f.tx_length)==0);
    ut_tx_tc_isr(&u,ticket.transfer_id,6); CHECK(u.stats.stale_callbacks==1);
    s.used=0; poll(&u,&f,6,128);
    CHECK(u.stats.recoveries==1 && u.slice.recovery_causes[8]==1 && f.tx_pointer==NULL);
    for (unsigned i=0;i<50;++i) { s.used=0; poll(&u,&f,6,128); }
    CHECK(u.stats.recoveries==1 && f.quiesces==1 && u.stats.tx_fail==1);
    init(&u,&f);
    s=(slices_t){.u=&u,.f=&f,.limit=128,.deny=WB_RECOVERY};
    ut_set_work_hooks(&u,(work_hooks_t){&s,slice_begin,slice_end});
    (void)enqueue(&u,0); poll(&u,&f,0,128);
    for (unsigned i=0;i<5;++i) {
        f.now=10; CHECK(ut_poll(&u,10,128)==UT_POLL_YIELD);
    }
    CHECK(u.slice.active_timeouts==1 && u.stats.recoveries==0 && f.tx_pointer!=NULL);
    s.deny=WB_NONE; poll(&u,&f,10,128);
    CHECK(u.slice.active_timeouts==1 && u.slice.recovery_causes[4]==1 && u.stats.tx_fail==1);
}
static void sliced_malformed_fairness(void)
{
    uart_transport_t u; fake_t f; init(&u,&f);
    slices_t s={.u=&u,.f=&f,.limit=128};
    ut_set_work_hooks(&u,(work_hooks_t){&s,slice_begin,slice_end});
    const uint8_t invalid[]={0,255,1,0};
    for (uint32_t t=0;t<200;++t) {
        rx(&u,invalid,sizeof invalid,t); s.used=0; poll(&u,&f,t,128);
        CHECK(u.slice.last_bytes<=8 && u.stats.rx_overflow==0);
    }
    CHECK(u.slice.bytes==800 && u.stats.rx_rejected==200 && u.head==u.tail);
    CHECK(u.stats.recoveries==0 && u.slice.last_frames==0);
}

static void final_cut_output_lifetime(void)
{
    uart_transport_t u; fake_t f; init(&u,&f);
    ut_rx_cut_t cut={.ready=true,.generation=99,.cursor=123};
    CHECK(ut_poll_with_final_cut(NULL,0,128,&cut)==UT_POLL_FAULT);
    CHECK(!cut.ready && cut.generation==0 && cut.cursor==0);
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_DONE);
    CHECK(cut.ready && cut.generation==1 && cut.recoveries==0 && !cut.bytes_pending);
    /* Result storage belongs to this call, no retained cut from an earlier
     * DONE may leak through service/tail defer, fault or recovered DONE. */
    slices_t s={.u=&u,.f=&f,.limit=128,.deny=WB_UT_SERVICE};
    ut_set_work_hooks(&u,(work_hooks_t){&s,slice_begin,slice_end});
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_YIELD && !cut.ready);
    CHECK(cut.generation==0 && cut.recoveries==0);
    s.deny=WB_UT_TAIL;
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_YIELD && !cut.ready);
    s.deny=WB_NONE; ut_error_isr(&u,4);
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_DONE && !cut.ready);
    CHECK(u.stats.recoveries==1 && u.rx_generation==2 && cut.recoveries==0);
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_DONE);
    CHECK(cut.ready && cut.generation==2 && cut.recoveries==1 && cut.stream_fault);
    ut_rx_cut_t saved=cut;
    const uint8_t partial[]={0,2,1}; rx(&u,partial,sizeof partial,0);
    CHECK(!cut.bytes_pending && cut.cursor==saved.cursor); /* Value, not live view. */
    s.deny=WB_RX_BYTE;
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_YIELD && !cut.ready);
    s.deny=WB_NONE;
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_YIELD);
    CHECK(cut.ready && cut.parser_partial && cut.cursor==3); /* DONE alone required too. */
    ut_error_isr(&u,4); s.deny=WB_RECOVERY;
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_YIELD && !cut.ready);
    s.deny=WB_NONE; f.recovery_result=UT_PORT_ERROR;
    CHECK(ut_poll_with_final_cut(&u,0,128,&cut)==UT_POLL_FAULT && !cut.ready);
    CHECK(ut_poll_with_final_cut(NULL,0,128,NULL)==UT_POLL_FAULT);
}

static wb_result_t policy_allow(void *p,wb_phase_t phase)
{ (void)phase; CHECK(((fake_t *)p)->depth==0); return WB_ALLOW; }
static bool policy_end(void *p,wb_phase_t phase)
{ (void)phase; CHECK(((fake_t *)p)->depth==0); return true; }
static void bounded_init(uart_transport_t *u,fake_t *f)
{ init(u,f); CHECK(ut_set_rx_policy(u,UT_RX_BOUNDED)==UT_OK); }
static ut_poll_result_t bounded_poll(uart_transport_t *u,fake_t *f,size_t budget)
{
    ut_poll_result_t r=ut_poll(u,f->now,budget);
    CHECK(f->depth==0 && u->slice.last_bytes<=UT_RX_SLICE_BYTES);
    CHECK(u->slice.last_frames<=1 && (uint32_t)(u->head-u->tail)<=UT_RX_CAPACITY);
    return r;
}
static void explicit_policy_selection(void)
{
    for(unsigned mode=0;mode<4;++mode) {
        uart_transport_t u; fake_t f; uint8_t b[80]; memset(b,1,sizeof b);
        init(&u,&f); CHECK(u.rx_policy==UT_RX_COMPAT);
        if(mode&1u) CHECK(ut_set_rx_policy(&u,UT_RX_BOUNDED)==UT_OK);
        if(mode&2u) ut_set_work_hooks(&u,(work_hooks_t){&f,policy_allow,policy_end});
        rx(&u,b,sizeof b,0); poll(&u,&f,0,SIZE_MAX);
        CHECK(u.slice.last_bytes==(mode==0?80u:8u));
        if(mode==3) {
            ut_set_work_hooks(&u,(work_hooks_t){0}); poll(&u,&f,0,128);
            CHECK(u.slice.last_bytes==8 && u.rx_policy==UT_RX_BOUNDED);
        }
    }
    uart_transport_t u; fake_t f; bounded_init(&u,&f);
    CHECK(ut_set_rx_policy(NULL,UT_RX_BOUNDED)==UT_ARGUMENT);
    CHECK(ut_set_rx_policy(&u,(ut_rx_policy_t)-1)==UT_ARGUMENT && u.rx_policy==UT_RX_BOUNDED);
    CHECK(ut_set_rx_policy(&u,(ut_rx_policy_t)2)==UT_ARGUMENT && u.rx_policy==UT_RX_BOUNDED);
    uint8_t b[PROTO_UART_MAX]; size_t n=hello_wire(b,11); rx(&u,b,n,0);
    CHECK(bounded_poll(&u,&f,0)==UT_POLL_YIELD && u.tail==0);
    CHECK(bounded_poll(&u,&f,3)==UT_POLL_YIELD && u.tail==3);
    /* Explicit slices must not turn an incomplete work-hook pair into ALLOW. */
    ut_set_work_hooks(&u,(work_hooks_t){&f,NULL,policy_end});
    CHECK(bounded_poll(&u,&f,128)==UT_POLL_FAULT && u.tail==3);
    CHECK((u.stats.faults_latched&UT_FAULT_BUDGET)!=0);
}
typedef struct {
    uart_transport_t *u; fake_t *f;
    unsigned count;
    uint32_t at[5],generation[5];
    uint8_t raw[5][PROTO_RAW_MAX]; size_t length[5];
} policy_frames_t;
static void policy_frame(void *p,const ut_frame_t *frame)
{
    policy_frames_t *s=p; CHECK(s->count<5 && s->f->depth==0);
    CHECK(frame->raw==s->u->parser.decoded_raw && frame->length<=PROTO_RAW_MAX);
    CHECK(frame->ingress==PROTO_STM32_FROM_BRIDGE_UART);
    proto_packet_t decoded; CHECK(proto_raw_decode(frame->raw,frame->length,&decoded)==PROTO_OK);
    unsigned i=s->count++; memcpy(s->raw[i],frame->raw,frame->length);
    s->length[i]=frame->length; s->at[i]=frame->at_ms; s->generation[i]=frame->rx_generation;
}
static void explicit_and_advanced_equivalence(void)
{
    uart_transport_t a,b; fake_t fa,fb; init(&a,&fa); bounded_init(&b,&fb);
    ut_set_work_hooks(&a,(work_hooks_t){&fa,policy_allow,policy_end});
    policy_frames_t ca={.u=&a,.f=&fa},cb={.u=&b,.f=&fb};
    ut_set_frame_handler(&a,policy_frame,&ca); ut_set_frame_handler(&b,policy_frame,&cb);
    const size_t indices[]={0,2,3,4,5};
    for(size_t i=0;i<COUNT(indices);++i) {
        uint8_t wire[PROTO_UART_MAX]; size_t n=unhex(reference_vectors[indices[i]].uart,wire,sizeof wire);
        uint32_t at=UINT32_MAX-3u+(uint32_t)i;
        rx(&a,wire,n,at); rx(&b,wire,n,at);
    }
    fa.now=fb.now=1;
    for(unsigned i=0;i<30 && cb.count<5;++i) {
        CHECK(ut_poll(&a,fa.now,128)==bounded_poll(&b,&fb,128));
        CHECK(a.head==b.head && a.tail==b.tail && a.parser.used==b.parser.used);
        CHECK(a.rx_generation==b.rx_generation && ca.count==cb.count);
        CHECK(memcmp(&a.stats,&b.stats,sizeof a.stats)==0);
        CHECK(memcmp(&a.slice,&b.slice,sizeof a.slice)==0);
    }
    CHECK(cb.count==5 && b.head==b.tail && !b.fault);
    for(size_t i=0;i<COUNT(indices);++i) {
        uint8_t raw[PROTO_RAW_MAX]; size_t n=unhex(reference_vectors[indices[i]].raw,raw,sizeof raw);
        CHECK(ca.length[i]==n && cb.length[i]==n);
        CHECK(memcmp(ca.raw[i],raw,n)==0 && memcmp(cb.raw[i],raw,n)==0);
        CHECK(ca.at[i]==cb.at[i] && cb.at[i]==UINT32_MAX-3u+(uint32_t)i);
        CHECK(ca.generation[i]==1 && cb.generation[i]==1);
    }
}
static void closing_candidate_boundary(void)
{
    uart_transport_t u; fake_t f; uint8_t b[PROTO_UART_MAX]; bounded_init(&u,&f);
    size_t n=hello_wire(b,11); rx(&u,b,n,0);
    /* Drain all but closing delimiter with smaller caller budgets. */
    for(unsigned i=0;i<10 && u.tail<n-1u;++i) {
        size_t left=n-1u-u.tail; if(left>8u) left=8u;
        CHECK(bounded_poll(&u,&f,left)==UT_POLL_YIELD);
    }
    CHECK(u.tail==n-1u && f.packets==0);
    rx(&u,b,n,0);
    CHECK(bounded_poll(&u,&f,128)==UT_POLL_YIELD);
    CHECK(u.slice.last_bytes==1 && u.slice.last_frames==1 && f.packets==1 && u.tail==n);
    CHECK(u.parser.used==0 && u.head-u.tail==n); /* Next frame not touched. */
    for(unsigned i=0;i<8 && u.head!=u.tail;++i) (void)bounded_poll(&u,&f,128);
    CHECK(f.packets==2 && ut_idle(&u));
    bounded_init(&u,&f); const uint8_t bad[]={0,0xff,0};
    rx(&u,bad,sizeof bad,0); rx(&u,b,n,0);
    CHECK(bounded_poll(&u,&f,128)==UT_POLL_YIELD && u.tail==3);
    CHECK(u.stats.rx_rejected==1 && f.packets==0 && u.slice.last_frames==0);
}
static void bounded_malformed_and_gaps(void)
{
    for(unsigned mode=0;mode<8;++mode) {
        uart_transport_t u; fake_t f; uint8_t good[PROTO_UART_MAX],bad[64]; bounded_init(&u,&f);
        size_t n=unhex(reference_vectors[0].uart,good,sizeof good),length=n; memcpy(bad,good,n);
        if(mode==0) bad[n-2]^=1;
        if(mode==1) length=10;
        if(mode==2) { bad[0]=0; memset(bad+1,1,36); bad[37]=0; length=38; }
        if(mode==3) bad[1]=0xff;
        if(mode==4) { memmove(bad+6,bad+5,n-5); bad[5]=0x55; length=n+1; }
        if(mode>=5) {
            uint8_t raw[PROTO_RAW_MAX]; size_t rn=unhex(reference_vectors[mode==7?2:0].raw,raw,sizeof raw);
            if(mode==5) memset(raw+16,0,8); /* HELLO boot ID zero, CRC still valid. */
            if(mode==6) raw[3]=9; /* Length/schema contradiction, valid CRC. */
            if(mode==7) raw[24]=0xff; /* Invalid REPORT command, valid CRC. */
            uint16_t crc; CHECK(proto_crc16(raw,rn-2u,&crc)==PROTO_OK);
            raw[rn-2u]=(uint8_t)crc; raw[rn-1u]=(uint8_t)(crc>>8);
            bad[0]=0; size_t encoded;
            CHECK(proto_cobs_encode(raw,rn,bad+1,sizeof bad-2u,&encoded)==PROTO_OK);
            bad[encoded+1u]=0; length=encoded+2u;
        }
        rx(&u,bad,length,0); rx(&u,good,n,1); f.now=1;
        for(unsigned i=0;i<32 && u.head!=u.tail;++i) (void)bounded_poll(&u,&f,128);
        CHECK(u.head==u.tail && f.packets==1 && u.stats.rx_rejected>=1 && !u.fault);
    }
    uart_transport_t u; fake_t f; uint8_t b[PROTO_UART_MAX]; bounded_init(&u,&f);
    size_t n=hello_wire(b,11); rx(&u,b,8,UINT32_MAX-4u); f.now=UINT32_MAX-4u;
    CHECK(bounded_poll(&u,&f,128)==UT_POLL_YIELD);
    f.now=4; (void)bounded_poll(&u,&f,128); CHECK(u.parser.used!=0 && u.stats.rx_rejected==0);
    f.now=5; CHECK(bounded_poll(&u,&f,128)==UT_POLL_DONE && u.stats.rx_rejected==1);
    rx(&u,b,n,6); f.now=6;
    for(unsigned i=0;i<8 && u.head!=u.tail;++i) (void)bounded_poll(&u,&f,128);
    CHECK(f.packets==1 && !u.fault);
}
static void bounded_malformed_fairness(void)
{
    uart_transport_t u; fake_t f; bounded_init(&u,&f);
    const uint8_t invalid[]={0,2,1,0,0,2,1,0};
    for(unsigned i=0;i<100;++i) {
        rx(&u,invalid,sizeof invalid,0);
        CHECK(bounded_poll(&u,&f,128)==UT_POLL_YIELD && u.slice.last_bytes==4);
        CHECK(bounded_poll(&u,&f,128)==UT_POLL_DONE && u.slice.last_bytes==4);
        CHECK(u.head==u.tail && u.stats.rx_overflow==0);
    }
    CHECK(u.slice.bytes==800 && u.stats.rx_rejected==200 && f.packets==0);
    CHECK(u.stats.recoveries==0 && u.work.begin==NULL && u.work.end==NULL);
}
static void bounded_faults_tx_and_generation(void)
{
    for(unsigned mode=0;mode<3;++mode) {
        uart_transport_t u; fake_t f; bounded_init(&u,&f);
        ut_ticket_t old=enqueue(&u,0); (void)bounded_poll(&u,&f,0);
        CHECK(u.tx_state==UT_TX_ACTIVE); drain(&u);
        if(mode<2) ut_error_isr(&u,mode==0?4u:8u);
        else {
            for(unsigned i=0;i<UT_RX_CAPACITY;++i) CHECK(ut_rx_isr(&u,1,0));
            CHECK(!ut_rx_isr(&u,1,0) && u.stats.rx_overflow==1);
        }
        ut_rx_cut_t stale=ut_rx_cut(&u); ut_tx_tc_isr(&u,old.transfer_id,1);
        f.now=1; CHECK(bounded_poll(&u,&f,128)==UT_POLL_DONE);
        CHECK(u.stats.recoveries==1 && u.rx_generation!=stale.generation && u.head==u.tail);
        CHECK(u.stats.tx_fail==1 && u.stats.tx_tc==0 && f.tx_pointer==NULL);
        CHECK(u.rx_policy==UT_RX_BOUNDED && u.work.begin==NULL && u.work.end==NULL); drain(&u);
        ut_ticket_t next=enqueue(&u,0); f.now=2; (void)bounded_poll(&u,&f,0);
        CHECK(next.transfer_id>old.transfer_id && u.tx_state==UT_TX_ACTIVE);
        ut_tx_tc_isr(&u,old.transfer_id,3); CHECK(u.tx_state==UT_TX_ACTIVE && u.stats.tx_tc==0);
        ut_tx_tc_isr(&u,next.transfer_id,3); CHECK(u.tx_state==UT_TX_TERMINAL);
        drain(&u); f.now=3; (void)bounded_poll(&u,&f,0); CHECK(ut_idle(&u));
    }
    uart_transport_t u; fake_t f; bounded_init(&u,&f);
    u.head=u.tail=UINT32_MAX-1u; const uint8_t zeros[]={0,0}; rx(&u,zeros,2,0);
    CHECK(u.rx_generation==2 && bounded_poll(&u,&f,128)==UT_POLL_DONE && u.tail==0);
    (void)enqueue(&u,0); (void)bounded_poll(&u,&f,0); drain(&u);
    f.now=10; (void)ut_poll(&u,0,0); /* BOUNDED refreshes an old caller tick. */
    CHECK(u.slice.active_timeouts==1 && u.stats.tx_fail==1 && u.slice.recovery_causes[4]==1);
}
static void run(const char *name,void (*fn)(void)) { fn(); ++tests; printf("PASS %s\n",name); }
int main(void)
{
    puts("M3.2B transport: deterministic fake port, no board connected");
    run("D1 final-cut output lifetime, early exits, recovery and historical identity",final_cut_output_lifetime);
    run("TX queue/START/TC/stable buffer/late callback",tx_lifecycle_and_storage);
    run("HAL BUSY/queue age/start failure",busy_queue_and_start_failure);
    run("drain 9/10, abort quarantine/offline/recovery/old ID",timeout_abort_and_stale_generation);
    run("TC timestamp before delayed main vs TC at 10",captured_tc_before_main_delay);
    run("TX and queue clock wrap, preserved application generation/epoch/seq",tx_clock_wrap_and_application_token);
    run("bounded TX event backpressure",event_backpressure);
    run("RX main ownership/timestamps/budget/hardware pending",rx_timestamp_and_budget);
    run("malformed/truncated/oversized/COBS/gap wrap/recovery",malformed_recovery_and_gaps);
    run("RX overflow/HAL errors/rearm/recovery/sticky cut",overflow_errors_and_recovery);
    run("cursor wrap and generation exhaustion",cursor_and_id_boundaries);
    run("six independent R2 vectors and simulated loopback",loopback_all_vectors);
    run("loopback missing echo/corruption/duplicate/cancel",loopback_negative_cases);
    run("invalid arguments",invalid_arguments);
    run("RX across slices, ingress wrap, one delimiter and borrowed callback lifetime",slicing_partial_and_lifetime);
    run("defer never dequeues; overrun quarantines accepted TX; stale TC and one recovery",slicing_no_dequeue_and_tx_quarantine);
    run("continuous malformed traffic progress with bounded slices",sliced_malformed_fairness);
    puts("D1 explicit RX policy regressions (count bounds, not WCET)");
    run("COMPAT matrix, explicit bounds survive absent hooks, limits and invalid policy",explicit_policy_selection);
    run("explicit no-hooks and advanced hooks have identical slices and R2 callbacks",explicit_and_advanced_equivalence);
    run("one closing candidate stops a slice, including rejected COBS",closing_candidate_boundary);
    run("bounded CRC/COBS/length/truncation/gap wrap and resynchronization",bounded_malformed_and_gaps);
    run("no-hook bounded malformed traffic progresses without overflow or recovery",bounded_malformed_fairness);
    run("bounded FE/ORE/overflow, TX terminal/late TC/recovery/generation/fresh clock",bounded_faults_tx_and_generation);
    printf("RESULT: %u tests passed, 0 failed, %lu checks\n",tests,checks);
    return EXIT_SUCCESS;
}

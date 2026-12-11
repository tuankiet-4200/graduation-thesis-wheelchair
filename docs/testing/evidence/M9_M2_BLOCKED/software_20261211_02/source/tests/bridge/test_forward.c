#include "bridge_core.h"
#include "hand_policy.h"
#include "safety_fsm.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,tests;
#define C(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__func__,__LINE__,#x); exit(1); } } while(0)
static const uint8_t peer[6]={2,1,2,3,4,5};
typedef struct { bridge_core_t b; uint8_t wire[512]; size_t len,limit; bool done; } fixture_t;
static int push(void *ctx,const uint8_t *raw,size_t n)
{
    fixture_t *f=ctx; if(n>f->limit)n=f->limit; C(f->len+n<=sizeof f->wire);
    memcpy(f->wire+f->len,raw,n); f->len+=n; return (int)n;
}
static br_tx_result_t done(void *ctx) { return ((fixture_t*)ctx)->done?BR_TX_DONE:BR_TX_WAIT; }
static void init(fixture_t *f)
{
    *f=(fixture_t){.limit=37,.done=true}; br_port_t port={f,push,done};
    C(br_init(&f->b,99,&port,0)); C(br_forward_enable(&f->b,peer));
    br_poll(&f->b,0); C(f->b.status.hello_completed==1); f->len=0;
}
static void grant(fixture_t *f,uint64_t epoch,uint32_t seq,uint32_t now)
{
    proto_packet_t p={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=epoch,.seq=seq};
    p.body.grant.bridge_boot_id=99; p.body.grant.phase=PROTO_PROBE;
    uint8_t wire[37]; size_t n; C(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK);
    C(br_rx(&f->b,wire,n,now)); br_poll(&f->b,now);
}
static bool report(fixture_t *f,uint64_t epoch,uint32_t seq,uint64_t id,uint32_t at,uint32_t now)
{
    proto_packet_t p={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,.epoch=epoch,.seq=seq};
    p.body.report.tx_boot_id=id; uint8_t raw[34]; size_t n;
    C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    return br_rf_receive(&f->b,peer,raw,n,at,now);
}
static void stop(fixture_t *f,uint32_t at,uint32_t now)
{
    proto_packet_t p={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
    uint8_t raw[34]; size_t n; C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    C(br_rf_receive(&f->b,peer,raw,n,at,now));
}
static unsigned decode(fixture_t *f,proto_packet_t *out)
{
    proto_uart_parser_t parser; C(proto_uart_parser_init(&parser,PROTO_STM32_FROM_BRIDGE_UART)==PROTO_OK);
    unsigned count=0;
    for(size_t i=0;i<f->len;++i) { proto_packet_t p;
        proto_uart_event_t e=proto_uart_parser_feed(&parser,f->wire[i],0,&p);
        C(e!=PROTO_UART_REJECTED); if(e==PROTO_UART_PACKET){ C(count<8); out[count++]=p; }
    }
    return count;
}
static void forwarding(void)
{
    fixture_t f; init(&f); C(!report(&f,100,1,42,0,0));
    grant(&f,100,1,1); proto_packet_t p;
    C(!report(&f,100,0,42,1,1)); /* Before first GRANT observed in this epoch. */
    C(br_take_grant(&f.b,1,&p)); C(p.epoch==100 && p.seq==1 && p.body.grant.bridge_boot_id==99);
    C(!br_take_grant(&f.b,1,&p)); C(report(&f,100,1,42,2,2)); br_poll(&f.b,2);
    proto_packet_t out[8]; C(decode(&f,out)==1); C(out[0].type==PROTO_REPORT && out[0].body.report.tx_boot_id==42);
    C(f.b.status.hello_completed==1 && f.b.status.report_completed==1);
    C(!report(&f,100,1,42,3,3)); C(!report(&f,100,0,42,3,3));
    C(!report(&f,101,2,42,3,3)); C(!report(&f,100,2,42,3,3));
    C(f.b.status.rf_duplicates==1);
}
static void priority_and_active(void)
{
    fixture_t f; init(&f); grant(&f,100,1,1); f.limit=3; f.done=false;
    C(report(&f,100,1,42,1,1)); br_poll(&f.b,1); C(f.b.tx_active && f.len==3);
    uint8_t held[37]; size_t n=f.b.active_len; memcpy(held,f.b.active,n);
    grant(&f,100,2,2); C(report(&f,100,2,42,2,2));
    stop(&f,0,3); C(!f.b.report_len && !f.b.rf_grant_pending && f.b.stop_len);
    C(memcmp(held,f.b.active,n)==0); C(!report(&f,100,2,42,3,3));
    C(br_request_hello(&f.b)); f.limit=37; f.done=true;
    br_poll(&f.b,3); br_poll(&f.b,4); br_poll(&f.b,5);
    proto_packet_t out[8]; C(decode(&f,out)==3);
    C(out[0].type==PROTO_REPORT && out[0].seq==1);
    C(out[1].type==PROTO_STOP_REQUEST && out[2].type==PROTO_BRIDGE_HELLO);
    C(f.b.status.stop_completed==1 && f.b.status.report_completed==1);
    grant(&f,101,0,6); C(report(&f,101,0,43,7,7)); /* Hand reset must reach M2, not be bound here. */
}
static void age_and_reset(void)
{
    fixture_t f; init(&f); grant(&f,100,UINT32_MAX,1);
    C(report(&f,100,UINT32_MAX,42,2,2)); br_poll(&f.b,2);
    grant(&f,100,0,3); C(report(&f,100,0,42,4,4));
    grant(&f,101,0,5); C(!f.b.report_len); C(!report(&f,100,0,42,6,6));
    C(!report(&f,101,0,42,5,25)); C(report(&f,101,0,42,5,24));
    br_poll(&f.b,25); C(!f.b.report_len && f.b.status.queue_expired==1);
    proto_packet_t p; C(!br_take_grant(&f.b,25,&p)); C(f.b.status.queue_expired==2);
    br_fault(&f.b,BR_FAULT_RF); C(!report(&f,101,1,42,26,26));
    C(!br_take_grant(&f.b,26,&p)); C(f.b.status.online==0);
}
static void no_binding_stop_and_malformed(void)
{
    fixture_t f; init(&f); stop(&f,0,300); br_poll(&f.b,300);
    C(f.b.status.stop_completed==1); uint8_t raw[35]={0},wrong[6]={4};
    C(!br_rf_receive(&f.b,peer,raw,35,300,300));
    C(!br_rf_receive(&f.b,peer,raw,18,300,300));
    C(!br_rf_receive(&f.b,wrong,raw,18,300,300));
    C(f.b.status.rf_rejected==3 && f.b.status.online);
    uint8_t huge[BR_RX_CAPACITY+1]={0}; C(!br_rx(&f.b,huge,sizeof huge,301));
    C(f.b.status.fault==BR_FAULT_RX_OVERFLOW && !f.b.report_len);
}
static void timeout_no_interleave(void)
{
    fixture_t f; init(&f); grant(&f,100,1,1); C(report(&f,100,1,42,1,1));
    f.done=false; br_poll(&f.b,1); stop(&f,2,2);
    br_poll(&f.b,10); C(f.b.status.online);
    br_poll(&f.b,11); C(!f.b.status.online && f.b.status.tx_timeouts==1);
    C(f.b.status.stop_completed==0); /* Cannot transmit STOP through a failed UART. */
}
static void m2_round(fixture_t *f,hand_policy_t *h,safety_fsm_t *sf,hp_input_t input,uint32_t now,uint8_t expected_phase)
{
    proto_packet_t p; ge_token_t token; size_t n; uint8_t wire[37],raw[34];
    C(sf_offer_grant(sf,now,&token,&p)==GE_OK); C(p.body.grant.phase==expected_phase);
    C(sf_tx_start(sf,token,now,GE_START_ACCEPTED)==GE_OK); C(sf_tx_tc(sf,token,now+1)==GE_OK);
    C(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK);
    C(br_rx(&f->b,wire,n,now+2)); br_poll(&f->b,now+2);
    C(br_take_grant(&f->b,now+2,&p)); C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    C(hp_grant(h,peer,raw,n,now+2,now+2)); hp_sample(h,input,now+2);
    hp_token_t ht; C(hp_take(h,now+2,&p,&ht));
    C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    C(br_rf_receive(&f->b,peer,raw,n,now+2,now+2)); hp_sent(h,ht,true); hp_complete(h,ht,true);
    f->len=0; br_poll(&f->b,now+3); proto_packet_t out[8]; C(decode(f,out)==1);
    C(out[0].type==PROTO_REPORT && out[0].epoch==token.epoch && out[0].seq==token.seq);
    C(proto_raw_encode(&out[0],raw,sizeof raw,&n)==PROTO_OK);
    C(sf_receive_raw_at(sf,raw,n,PROTO_STM32_FROM_BRIDGE_UART,now+4,now+4)==SF_STAGED);
    sf_rx_cut_t cut={.generation=1,.cursor=now+4};
    C(sf_prepare(sf,cut,now+4)==SF_OK); C(sf_commit(sf,cut,now+4)==SF_OK);
    C(!sf->motor.output.enabled && sf->output_inhibited);
}
static void healthy_m2_host_only(void)
{
    fixture_t f; init(&f); hand_policy_t h={0}; C(hp_init(&h,42,peer));
    safety_fsm_t sf; C(sf_init(&sf,100,0)==SF_OK); C(sf_boot_complete(&sf,true,0)==SF_OK);
    sf_inhibit_output(&sf,0); /* Host M2 only: no target integration guard is altered. */
    proto_packet_t hello={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    hello.body.hello.bridge_boot_id=99; uint8_t raw[34]; size_t n;
    C(proto_raw_encode(&hello,raw,sizeof raw,&n)==PROTO_OK);
    C(sf_receive_raw(&sf,raw,n,PROTO_STM32_FROM_BRIDGE_UART,0)==SF_OK);
    sf_rx_cut_t cut={.generation=1}; C(sf_prepare(&sf,cut,0)==SF_OK); C(sf_commit(&sf,cut,0)==SF_OK);
    hp_input_t neutral={.valid=true,.command=PROTO_STOP};
    m2_round(&f,&h,&sf,neutral,20,PROTO_PROBE);
    C(sf_current(&sf)->commands.tx_id==42 && sf_current(&sf)->state==SF_WAIT_ARM);
    m2_round(&f,&h,&sf,neutral,40,PROTO_ARM_GATE);
    hp_input_t arm=neutral; arm.arm=true;
    m2_round(&f,&h,&sf,arm,60,PROTO_ARM_GATE); C(sf_current(&sf)->state==SF_ARMED_IDLE);
    m2_round(&f,&h,&sf,neutral,80,PROTO_RUN); C(sf_current(&sf)->state==SF_ARMED_IDLE);
    uint32_t issued=sf_current(&sf)->commands.armed_at; C(issued==80);
    sf_tick(&sf,issued+199); C(sf_current(&sf)->state==SF_ARMED_IDLE);
    sf_tick(&sf,issued+200); C(sf_current(&sf)->state==SF_FAULT_LATCHED);
    C(sf.output_inhibited && !sf.motor.output.enabled);
}
int main(void)
{
    void(*cases[])(void)={forwarding,priority_and_active,age_and_reset,no_binding_stop_and_malformed,timeout_no_interleave,healthy_m2_host_only};
    for(size_t i=0;i<sizeof cases/sizeof cases[0];++i){cases[i]();++tests;}
    printf("RESULT: %u Bridge forwarding tests PASS, %u checks\n",tests,checks); return 0;
}

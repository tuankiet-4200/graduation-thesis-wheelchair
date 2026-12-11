#include "hand_policy.h"
#include "espnow_link.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks, tests;
#define C(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__func__,__LINE__,#x); exit(1); } } while(0)
static const uint8_t peer[6]={2,1,2,3,4,5}; /* Host fixture only. */
static hp_input_t neutral={.valid=true,.command=PROTO_STOP};
static hand_policy_t init(void) { hand_policy_t h={0}; C(hp_init(&h,42,peer)); return h; }
static size_t grant_raw(uint8_t *raw,uint64_t epoch,uint32_t seq,uint8_t phase,uint64_t bridge)
{
    proto_packet_t p={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=epoch,.seq=seq};
    p.body.grant.phase=phase; p.body.grant.bridge_boot_id=bridge; size_t n;
    C(proto_raw_encode(&p,raw,34,&n)==PROTO_OK); return n;
}
static bool grant(hand_policy_t *h,uint64_t epoch,uint32_t seq,uint8_t phase,uint32_t now)
{
    uint8_t raw[34]; size_t n=grant_raw(raw,epoch,seq,phase,99);
    return hp_grant(h,peer,raw,n,now,now);
}
static hp_token_t report(hand_policy_t *h,hp_input_t in,uint32_t now,uint8_t command,uint8_t flags)
{
    hp_sample(h,in,now); proto_packet_t p; hp_token_t t;
    C(hp_take(h,now,&p,&t)); C(p.type==PROTO_REPORT && p.epoch==h->status.epoch && p.seq==h->status.seq);
    C(p.body.report.tx_boot_id==42 && p.body.report.command_id==command && p.body.report.flags==flags);
    hp_sent(h,t,true); return t;
}
static void correlation(void)
{
    hand_policy_t h=init(); proto_packet_t p; hp_token_t t;
    hp_sample(&h,neutral,0); C(!hp_take(&h,0,&p,&t));
    C(grant(&h,100,1,PROTO_PROBE,1)); C(!hp_take(&h,1,&p,&t));
    t=report(&h,neutral,1,PROTO_STOP,0); hp_complete(&h,t,true);
    hp_sample(&h,neutral,2); C(!hp_take(&h,2,&p,&t));
    C(!grant(&h,100,1,PROTO_PROBE,3)); C(h.status.duplicate==1 && h.last_grant_ms==1);
    C(!grant(&h,100,0,PROTO_PROBE,4)); C(h.status.stale==1);
}
static void epoch_phase(void)
{
    hand_policy_t h=init();
    C(!grant(&h,100,1,PROTO_RUN,0)); C(!h.status.bound);
    C(grant(&h,100,1,PROTO_PROBE,0));
    C(!grant(&h,100,2,PROTO_RUN,1));
    C(grant(&h,100,2,PROTO_ARM_GATE,2));
    C(!grant(&h,100,3,PROTO_PROBE,3));
    C(!grant(&h,101,1,PROTO_ARM_GATE,4)); C(h.status.epoch==100);
    C(grant(&h,101,0,PROTO_PROBE,5)); C(h.status.locked && !h.arm_sent);
    uint8_t raw[34]; size_t n=grant_raw(raw,101,1,PROTO_PROBE,77);
    C(hp_grant(&h,peer,raw,n,6,6)); C(h.status.bridge_id==77 && h.status.locked);
}
static void armed(hand_policy_t *h)
{
    hp_input_t held=neutral; held.arm=true;
    C(grant(h,100,1,PROTO_PROBE,0)); (void)report(h,held,0,PROTO_STOP,0);
    C(grant(h,100,2,PROTO_ARM_GATE,20)); (void)report(h,held,20,PROTO_STOP,0);
    C(!h->arm_sent); C(!grant(h,100,3,PROTO_RUN,21));
    C(grant(h,100,3,PROTO_ARM_GATE,40)); (void)report(h,neutral,40,PROTO_STOP,0);
    C(grant(h,100,4,PROTO_ARM_GATE,60)); hp_token_t t=report(h,held,60,PROTO_STOP,PROTO_ARM_EDGE);
    C(h->arm_sent && h->status.locked); hp_complete(h,t,true);
    C(grant(h,100,5,PROTO_RUN,70)); C(!h->status.locked);
}
static void arm_stop_rearm(void)
{
    hand_policy_t h=init(); armed(&h);
    hp_input_t direction={.valid=true,.enable=true,.arm=true,.command=PROTO_FORWARD};
    hp_token_t old=report(&h,direction,70,PROTO_FORWARD,PROTO_ENABLE_HELD);
    hp_sample(&h,neutral,71); C(h.status.blocked && h.status.locked && !h.report_pending);
    proto_packet_t p; hp_token_t t; C(hp_take(&h,71,&p,&t)); C(p.type==PROTO_STOP_REQUEST && p.epoch==0 && p.seq==0);
    hp_complete(&h,old,true); C(h.status.late_events==1 && h.status.locked);
    C(!grant(&h,100,6,PROTO_RUN,72));
    C(grant(&h,101,0,PROTO_PROBE,73)); hp_sample(&h,direction,73); C(!hp_take(&h,73,&p,&t));
    C(grant(&h,101,1,PROTO_ARM_GATE,74));
    hp_input_t held=neutral; held.arm=true; (void)report(&h,held,74,PROTO_STOP,0); C(!h.arm_sent);
}
static void stop_without_binding(void)
{
    hand_policy_t h=init(); hp_input_t s=neutral; s.stop=true;
    hp_sample(&h,s,0); hp_sample(&h,s,1); C(h.status.stops==1);
    proto_packet_t p; hp_token_t t; C(hp_take(&h,500,&p,&t)); C(p.type==PROTO_STOP_REQUEST);
    C(!hp_take(&h,501,&p,&t));
}
static void timeout_and_queue(void)
{
    hand_policy_t h=init(); C(grant(&h,100,1,PROTO_PROBE,0)); hp_sample(&h,neutral,0);
    hp_poll(&h,19); C(h.report_pending); hp_poll(&h,20); C(!h.report_pending && h.status.expired==1);
    hp_poll(&h,79); C(!h.status.blocked); hp_poll(&h,80); C(h.status.blocked && h.status.timeouts==1);
    hp_poll(&h,1000); C(h.status.timeouts==1);
    C(grant(&h,100,2,PROTO_PROBE,1001)); C(h.status.blocked);
    C(grant(&h,101,0,PROTO_PROBE,1002)); C(!h.status.blocked && h.stop_pending);
}
static void bad_frames(void)
{
    hand_policy_t h=init(); uint8_t raw[35],wrong[6]={4}; size_t n=grant_raw(raw,100,1,PROTO_PROBE,99);
    C(!hp_grant(&h,wrong,raw,n,0,0)); C(!hp_grant(&h,peer,raw,n-1,0,0));
    C(!hp_grant(&h,peer,raw,35,0,0)); raw[8]^=1; C(!hp_grant(&h,peer,raw,n,0,0));
    C(h.status.rejected==4 && !h.status.bound);
    n=grant_raw(raw,100,1,PROTO_PROBE,99); C(!hp_grant(&h,peer,raw,n,0,20)); C(h.status.stale==1);
    C(hp_grant(&h,peer,raw,n,0,19));
}
static void wrap(void)
{
    hand_policy_t h=init(); uint32_t now=UINT32_MAX-5;
    C(grant(&h,100,UINT32_MAX,PROTO_PROBE,now)); C(grant(&h,100,0,PROTO_PROBE,now+1));
    C(!grant(&h,100,UINT32_C(0x80000000),PROTO_PROBE,now+2));
    hp_poll(&h,now+80); C(!h.status.blocked); hp_poll(&h,now+81); C(h.status.blocked);
}
static void cancelled_arm_callback(void)
{
    hand_policy_t h=init(); C(grant(&h,100,1,PROTO_PROBE,0)); (void)report(&h,neutral,0,0,0);
    C(grant(&h,100,2,PROTO_ARM_GATE,10)); (void)report(&h,neutral,10,0,0);
    C(grant(&h,100,3,PROTO_ARM_GATE,20)); hp_input_t in=neutral; in.arm=true;
    hp_sample(&h,in,20); proto_packet_t p; hp_token_t t; C(hp_take(&h,20,&p,&t));
    hp_stop(&h); hp_sent(&h,t,true); hp_complete(&h,t,true);
    C(!h.arm_sent && h.status.locked && h.status.late_events==2);
}
static void rf_tx_lifecycle(void)
{
    rl_tx_t tx={0}; uint8_t raw[34], old[34]; size_t n=grant_raw(raw,100,1,PROTO_PROBE,99);
    C(!rl_tx_start(&tx,raw,35,0)); C(rl_tx_start(&tx,raw,n,UINT32_MAX-10));
    memcpy(old,tx.raw,n); C(!rl_tx_start(&tx,raw,n,0));
    rl_tx_poll(&tx,38); C(!tx.fault); rl_tx_poll(&tx,39); C(tx.fault && tx.timeouts==1);
    C(!rl_tx_complete(&tx,1,true)); C(tx.active && memcmp(old,tx.raw,n)==0);
    C(!rl_tx_start(&tx,raw,n,100));
    tx=(rl_tx_t){0}; C(rl_tx_start(&tx,raw,n,0)); C(rl_tx_complete(&tx,1,false));
    C(tx.mac_fail==1 && !tx.fault); C(rl_tx_start(&tx,raw,n,1));
    C(!rl_tx_complete(&tx,1,true)); C(tx.fault && tx.active);
    tx=(rl_tx_t){.ticket=UINT32_MAX}; C(!rl_tx_start(&tx,raw,n,0)); C(tx.fault);
}
static void failed_arm_and_reset(void)
{
    hand_policy_t h=init(); armed(&h);
    hp_token_t arm={h.status.generation,h.arm_serial}; hp_complete(&h,arm,false);
    C(h.status.blocked && h.stop_pending && !h.arm_sent);
    hand_policy_t reset=init(); C(!grant(&reset,100,9,PROTO_RUN,100)); C(reset.status.locked);
    hp_fault(&reset); C(!grant(&reset,200,0,PROTO_PROBE,101)); C(reset.status.fault);
}
static void lost_arm_requires_new_edge(void)
{
    hand_policy_t h=init(); hp_input_t held=neutral; held.arm=true;
    C(grant(&h,100,1,PROTO_PROBE,0)); (void)report(&h,neutral,0,0,0);
    C(grant(&h,100,2,PROTO_ARM_GATE,20)); (void)report(&h,neutral,20,0,0);
    C(grant(&h,100,3,PROTO_ARM_GATE,40)); hp_token_t arm=report(&h,held,40,0,PROTO_ARM_EDGE);
    hp_complete(&h,arm,false); C(!h.arm_sent && !h.status.blocked && h.status.locked);
    C(grant(&h,100,4,PROTO_ARM_GATE,60)); (void)report(&h,held,60,0,0); C(!h.arm_sent);
    C(grant(&h,100,5,PROTO_ARM_GATE,80)); (void)report(&h,neutral,80,0,0);
    C(grant(&h,100,6,PROTO_ARM_GATE,100)); (void)report(&h,held,100,0,PROTO_ARM_EDGE); C(h.arm_sent);
}
int main(void)
{
    void (*cases[])(void)={correlation,epoch_phase,arm_stop_rearm,stop_without_binding,
        timeout_and_queue,bad_frames,wrap,cancelled_arm_callback,rf_tx_lifecycle,failed_arm_and_reset,lost_arm_requires_new_edge};
    for (size_t i=0;i<sizeof cases/sizeof cases[0];++i) { cases[i](); ++tests; }
    printf("RESULT: %u Hand/RF ownership tests PASS, %u checks\n",tests,checks); return 0;
}

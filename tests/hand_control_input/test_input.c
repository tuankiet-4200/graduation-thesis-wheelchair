#include "hand_control_input.h"
#include "bridge_core.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned checks, groups;
#define C(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__func__,__LINE__,#x); exit(1); } } while (0)
static const uint8_t peer[6]={2,1,2,3,4,5}; /* Synthetic host identity. */
typedef struct { hand_policy_t h; hand_control_input_t i; uint32_t seq; } fixture_t;
static fixture_t init(void)
{ fixture_t f={0}; C(hp_init(&f.h,42,peer)); return f; }
static void grant_id(fixture_t *f,uint8_t phase,uint32_t now,uint64_t epoch,uint64_t bridge)
{
    proto_packet_t p={.version=PROTO_VERSION,.type=PROTO_GRANT,.source=PROTO_STM32,
                      .epoch=epoch,.seq=++f->seq};
    p.body.grant.phase=phase; p.body.grant.bridge_boot_id=bridge;
    uint8_t raw[PROTO_RAW_MAX]; size_t n;
    C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    C(hp_grant(&f->h,peer,raw,n,now,now)); hc_after_grant(&f->i,&f->h,now);
}
static void grant(fixture_t *f,uint8_t phase,uint32_t now)
{ grant_id(f,phase,now,100,99); }
static hc_snapshot_t sample(hg_state_t state,uint32_t at)
{ return (hc_snapshot_t){.state=state,.acquired_ms=at,.stale_ms=100,.ready=true,.have_sample=true}; }
static void step(fixture_t *f,hg_state_t state,uint32_t at,hc_operator_t op)
{ hc_snapshot_t s=sample(state,at); hc_step(&f->i,&f->h,&s,op,at); }
static proto_packet_t take(fixture_t *f,uint32_t now)
{
    proto_packet_t p; hp_token_t t; C(hp_take(&f->h,now,&p,&t));
    hp_sent(&f->h,t,true); hp_complete(&f->h,t,true); return p;
}
static void none(fixture_t *f,uint32_t now)
{ proto_packet_t p; hp_token_t t; C(!hp_take(&f->h,now,&p,&t)); }
static void report(fixture_t *f,uint32_t now,uint8_t command,uint8_t flags)
{
    proto_packet_t p=take(f,now);
    C(p.type==PROTO_REPORT && p.epoch==f->h.status.epoch && p.seq==f->h.status.seq);
    C(p.body.report.command_id==command && p.body.report.flags==flags);
}
/* Explicit operator edges are host fixtures only; firmware has no such source. */
static fixture_t armed(uint32_t base)
{
    fixture_t f=init(); grant(&f,PROTO_PROBE,base);
    step(&f,HG_NEUTRAL,base+1u,(hc_operator_t){0}); report(&f,base+1u,PROTO_STOP,0);
    grant(&f,PROTO_ARM_GATE,base+20u);
    step(&f,HG_NEUTRAL,base+21u,(hc_operator_t){0}); report(&f,base+21u,PROTO_STOP,0);
    grant(&f,PROTO_ARM_GATE,base+40u);
    step(&f,HG_NEUTRAL,base+41u,(hc_operator_t){.arm=true});
    report(&f,base+41u,PROTO_STOP,PROTO_ARM_EDGE);
    grant(&f,PROTO_RUN,base+60u); C(!f.h.status.locked); return f;
}
static fixture_t moving(void)
{
    fixture_t f=armed(0); step(&f,HG_FORWARD,61,(hc_operator_t){.enable=true});
    report(&f,61,PROTO_FORWARD,PROTO_ENABLE_HELD); return f;
}
static void fresh_barrier(void)
{
    fixture_t f=init(); hc_snapshot_t s=sample(HG_NEUTRAL,9);
    hc_step(&f.i,&f.h,&s,(hc_operator_t){0},9); none(&f,9);
    grant(&f,PROTO_PROBE,10);
    hc_step(&f.i,&f.h,&s,(hc_operator_t){0},10); none(&f,10);
    step(&f,HG_NEUTRAL,10,(hc_operator_t){0}); none(&f,10); /* same ms unsafe */
    step(&f,HG_NEUTRAL,11,(hc_operator_t){0}); report(&f,11,PROTO_STOP,0);
    step(&f,HG_NEUTRAL,12,(hc_operator_t){0}); none(&f,12); /* one per grant */
    grant(&f,PROTO_PROBE,30); s=sample(HG_NEUTRAL,12);
    hc_step(&f.i,&f.h,&s,(hc_operator_t){0},31); none(&f,31);
    step(&f,HG_NEUTRAL,49,(hc_operator_t){0}); report(&f,49,PROTO_STOP,0);
    grant(&f,PROTO_PROBE,50); step(&f,HG_NEUTRAL,70,(hc_operator_t){0}); none(&f,70);
    C(f.h.status.expired>0); /* exact 20ms queue expiry; no extension */
    ++groups;
}
static void unbound_operator(void)
{
    fixture_t f=init(); grant(&f,PROTO_PROBE,0);
    step(&f,HG_NEUTRAL,1,(hc_operator_t){0}); report(&f,1,PROTO_STOP,0);
    for (uint32_t k=1;k<=10;++k) {
        grant(&f,PROTO_ARM_GATE,k*20u);
        step(&f,(k&1u)?HG_NEUTRAL:HG_FORWARD,k*20u+1u,(hc_operator_t){0});
        if (k&1u) report(&f,k*20u+1u,PROTO_STOP,0); else none(&f,k*20u+1u);
        C(!f.h.arm_sent && f.h.status.locked && !f.h.direction_created);
    }
    ++groups;
}
static void stop_and_release(void)
{
    fixture_t f=moving();
    hc_snapshot_t cached=sample(HG_FORWARD,61);
    hc_step(&f.i,&f.h,&cached,(hc_operator_t){0},62);
    C(f.h.status.blocked); C(take(&f,62).type==PROTO_STOP_REQUEST);
    f=moving(); grant(&f,PROTO_RUN,80);
    step(&f,HG_NEUTRAL,81,(hc_operator_t){0});
    C(take(&f,81).type==PROTO_STOP_REQUEST); none(&f,81);
    f=moving(); grant(&f,PROTO_RUN,80);
    step(&f,HG_FORWARD,81,(hc_operator_t){.enable=true}); C(f.h.report_pending);
    hc_step(&f.i,&f.h,NULL,(hc_operator_t){.stop=true},82);
    C(take(&f,1000).type==PROTO_STOP_REQUEST); none(&f,1000);
    f=init(); hc_step(&f.i,&f.h,NULL,(hc_operator_t){.stop=true},0);
    C(take(&f,0).type==PROTO_STOP_REQUEST); ++groups;
}
static void invalid_stale(void)
{
    for (unsigned k=0;k<8;++k) {
        fixture_t f=moving(); hc_snapshot_t s=sample(HG_FORWARD,62);
        switch (k) {
        case 0: s.ready=false; break;
        case 1: s.have_sample=false; break;
        case 2: s.state=HG_AMBIGUOUS; break;
        case 3: s.state=HG_INVALID; break;
        case 4: s.acquired_ms=63; break; /* future */
        case 5: s.acquired_ms=60; break; /* out of order */
        case 6: s.stale_ms=0; break;
        default: s.stale_ms=1001; break;
        }
        hc_step(&f.i,&f.h,&s,(hc_operator_t){.enable=true},62);
        C(f.h.status.blocked && !f.i.neutral_seen);
        C(take(&f,62).type==PROTO_STOP_REQUEST);
    }
    fixture_t f=moving(); hc_snapshot_t s=sample(HG_FORWARD,61);
    grant(&f,PROTO_RUN,139); /* keep grant watchdog alive, isolate sensor aging */
    hc_step(&f.i,&f.h,&s,(hc_operator_t){.enable=true},160);
    C(!f.h.status.blocked && f.h.direction_created); /* 99ms */
    hc_step(&f.i,&f.h,&s,(hc_operator_t){.enable=true},161);
    C(f.h.status.blocked && f.h.status.timeouts==0);
    C(take(&f,161).type==PROTO_STOP_REQUEST); ++groups;
}
static void session_and_callbacks(void)
{
    fixture_t f=moving(); hp_token_t old={f.h.status.generation,f.h.serial};
    grant_id(&f,PROTO_PROBE,80,101,99);
    hc_snapshot_t s=sample(HG_NEUTRAL,79);
    hc_step(&f.i,&f.h,&s,(hc_operator_t){0},81); none(&f,81);
    C(!f.i.neutral_seen && !f.h.arm_sent && f.h.status.locked);
    step(&f,HG_FORWARD,82,(hc_operator_t){.enable=true}); none(&f,82);
    hp_complete(&f.h,old,true); C(f.h.status.late_events==1 && f.h.status.locked);
    grant_id(&f,PROTO_PROBE,100,101,77); /* Bridge reset identity */
    step(&f,HG_FORWARD,101,(hc_operator_t){.enable=true}); none(&f,101);
    grant_id(&f,PROTO_PROBE,120,101,77);
    step(&f,HG_NEUTRAL,121,(hc_operator_t){0}); report(&f,121,PROTO_STOP,0);
    C(f.i.neutral_seen && !f.h.arm_sent && f.h.status.locked);
    ++groups;
}
static void held_arm_watchdog_wrap(void)
{
    fixture_t f=init(); grant(&f,PROTO_PROBE,0);
    step(&f,HG_NEUTRAL,1,(hc_operator_t){.arm=true}); report(&f,1,PROTO_STOP,0);
    grant(&f,PROTO_ARM_GATE,20);
    step(&f,HG_NEUTRAL,21,(hc_operator_t){.arm=true}); report(&f,21,PROTO_STOP,0);
    C(!f.h.arm_sent);
    hc_snapshot_t s=sample(HG_NEUTRAL,21);
    hc_step(&f.i,&f.h,&s,(hc_operator_t){0},100);
    C(f.h.status.timeouts==1 && f.h.status.blocked);
    C(take(&f,100).type==PROTO_STOP_REQUEST);
    f=init(); grant(&f,PROTO_PROBE,UINT32_MAX-1u);
    step(&f,HG_NEUTRAL,0,(hc_operator_t){0}); report(&f,0,PROTO_STOP,0);
    grant(&f,PROTO_ARM_GATE,18);
    step(&f,HG_NEUTRAL,19,(hc_operator_t){0}); report(&f,19,PROTO_STOP,0);
    C(f.i.neutral_seen); ++groups;
}
static hg_sample_t pose(float pitch,float roll)
{
    const float rad=0.017453292519943295f;
    return (hg_sample_t){.accel_g={-sinf(pitch*rad),cosf(pitch*rad)*sinf(roll*rad),
                        cosf(pitch*rad)*cosf(roll*rad)},.valid=true};
}
static void classifier_to_report(void)
{
    const hg_state_t expected[]={HG_FORWARD,HG_BACKWARD,HG_LEFT,HG_RIGHT};
    const uint8_t commands[]={PROTO_FORWARD,PROTO_REVERSE,PROTO_LEFT,PROTO_RIGHT};
    const float p[]={1,2,-22,24},r[]={-14,16,-4,-1};
    for (unsigned direction=0;direction<4;++direction) {
        hand_gesture_t g; hg_config_t c=hg_default_config();
        c.mapping_verified=true; c.forward_axis=1; c.forward_sign=-1; c.left_sign=-1;
        c.enter_deg=12; c.neutral_deg=6;
        C(hg_init(&g,c)); C(!hc_capture(&g,true,0).reference_valid); C(hg_begin_calibration(&g,0));
        uint32_t now=0;
        for (unsigned k=0;k<70;++k,now+=20u) {
            hg_sample_t x=pose(0,70); (void)hg_update(&g,&x,now,now);
        }
        C(g.state==HG_NEUTRAL && g.calibrated && !g.need_neutral);
        hc_snapshot_t s=hc_capture(&g,true,now-20u); C(s.ready && s.reference_valid && s.state==HG_NEUTRAL);
        for (unsigned k=1;k<=30;++k,now+=20u) {
            float fraction=(float)k/30.0f;
            hg_sample_t x=pose(p[direction]*fraction,70+r[direction]*fraction);
            (void)hg_update(&g,&x,now,now);
        }
        for (unsigned k=0;k<30;++k,now+=20u) {
            hg_sample_t x=pose(p[direction],70+r[direction]);
            (void)hg_update(&g,&x,now,now);
        }
        C(g.state==expected[direction]); s=hc_capture(&g,true,now-20u); C(s.ready);
        fixture_t f=armed(s.acquired_ms-61u);
        hc_step(&f.i,&f.h,&s,(hc_operator_t){.enable=true},s.acquired_ms);
        report(&f,s.acquired_ms,commands[direction],PROTO_ENABLE_HELD);
        hg_invalidate(&g,HG_IO); s=hc_capture(&g,false,0); C(!s.ready && s.reference_valid);
        hc_step(&f.i,&f.h,&s,(hc_operator_t){.enable=true},now);
        C(take(&f,now).type==PROTO_STOP_REQUEST);
        g.need_neutral=false; g.calibrated=true; g.config.mapping_verified=false;
        C(!hc_capture(&g,true,now).ready);
    }
    C(!hc_capture(NULL,false,0).ready); ++groups;
}
typedef struct { uint8_t wire[512]; size_t length; } uart_t;
static int uart_push(void *context,const uint8_t *data,size_t n)
{
    uart_t *u=context; C(u->length+n<=sizeof u->wire);
    memcpy(u->wire+u->length,data,n); u->length+=n; return (int)n;
}
static br_tx_result_t uart_done(void *context) { (void)context; return BR_TX_DONE; }
static void bridge_roundtrip(void)
{
    bridge_core_t b={0}; uart_t u={0}; br_port_t port={&u,uart_push,uart_done};
    C(br_init(&b,99,&port,0)); C(br_forward_enable(&b,peer));
    br_poll(&b,0); C(b.status.hello_completed==1); u.length=0;
    fixture_t f=init();
    for (uint32_t round=0;round<5;++round) {
        uint32_t now=round*20u; uint8_t phase=round==0?PROTO_PROBE:(round<3?PROTO_ARM_GATE:PROTO_RUN);
        proto_packet_t p={.version=PROTO_VERSION,.source=PROTO_STM32,.type=PROTO_GRANT,
                          .epoch=100,.seq=round+1u};
        p.body.grant.bridge_boot_id=99; p.body.grant.phase=phase;
        uint8_t wire[PROTO_UART_MAX],raw[PROTO_RAW_MAX]; size_t n;
        C(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK);
        C(br_rx(&b,wire,n,now)); br_poll(&b,now);
        C(br_take_grant(&b,now,&p)); C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
        C(hp_grant(&f.h,peer,raw,n,now,now)); hc_after_grant(&f.i,&f.h,now);
        bool run=round>=3;
        step(&f,run?HG_RIGHT:HG_NEUTRAL,now+1u,
             (hc_operator_t){.enable=run,.arm=round==2});
        p=take(&f,now+1u);
        C(p.body.report.flags==(run?PROTO_ENABLE_HELD:(round==2?PROTO_ARM_EDGE:0)));
        C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
        C(br_rf_receive(&b,peer,raw,n,now+1u,now+1u));
        if (round==4) {
            /* STOP discards the repeated direction REPORT before UART selection. */
            hc_step(&f.i,&f.h,NULL,(hc_operator_t){.stop=true},now+2u);
            p=take(&f,now+2u); C(p.type==PROTO_STOP_REQUEST);
            C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
            C(br_rf_receive(&b,peer,raw,n,now+2u,now+2u));
        }
        br_poll(&b,now+2u);
        proto_uart_parser_t parser; proto_packet_t received={0}; unsigned count=0;
        C(proto_uart_parser_init(&parser,PROTO_STM32_FROM_BRIDGE_UART)==PROTO_OK);
        for (size_t k=0;k<u.length;++k) {
            proto_uart_event_t event=proto_uart_parser_feed(&parser,u.wire[k],now+2u,&received);
            C(event!=PROTO_UART_REJECTED); if (event==PROTO_UART_PACKET) ++count;
        }
        C(count==1);
        if (round==4) C(received.type==PROTO_STOP_REQUEST && received.epoch==0 && received.seq==0);
        else {
            C(received.type==PROTO_REPORT && received.seq==round+1u && received.epoch==100);
            C(received.body.report.command_id==(run?PROTO_RIGHT:PROTO_STOP));
            C(received.body.report.tx_boot_id==42);
        }
        u.length=0;
    }
    C(b.status.report_completed==4 && b.status.stop_completed==1);
    ++groups;
}
#ifdef PHYSICAL_BUTTON_TEST
#include "../physical_input/hand_fixture.inc"
#endif
int main(void)
{
    fresh_barrier(); unbound_operator(); stop_and_release(); invalid_stale();
    session_and_callbacks(); held_arm_watchdog_wrap(); classifier_to_report();
    bridge_roundtrip();
#ifdef PHYSICAL_BUTTON_TEST
    button_debounce(); physical_hand_lifecycle(); physical_rejections(); physical_no_saved_press();
#endif
    printf("PASS: Hand control input %u groups / %u checks (synthetic host only)\n",groups,checks);
    return 0;
}

#include "gesture_observation.h"
#include "mpu_observation.h"
#include "bridge_core.h"
#include "cobs.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,tests;
#define C(x) do { ++checks;if(!(x)) {fprintf(stderr,"FAIL observation_rf:%d %s\n",__LINE__,#x);exit(1);} } while(0)
static const uint8_t peer[6]={2,1,2,3,4,5};
static go_receiver_t receiver(void) { go_receiver_t r={0};memcpy(r.peer,peer,6);return r; }
static bool deliver(go_receiver_t *r,const proto_packet_t *p,uint32_t at,uint32_t now)
{ uint8_t raw[34];size_t n;C(proto_raw_encode(p,raw,sizeof raw,&n)==PROTO_OK);return go_receive(r,peer,raw,n,at,now); }
static go_snapshot_t input(uint8_t state,uint32_t at)
{
    uint8_t status=state==PROTO_OBS_INVALID?0:(state==PROTO_OBS_AMBIGUOUS?1:3);
    return (go_snapshot_t){.state=state,.status=status,.have_sample=true,.sample_ms=at,.published_ms=at};
}
static void mapping_and_states(void)
{
    const hg_state_t states[]={HG_INVALID,HG_NEUTRAL,HG_FORWARD,HG_BACKWARD,HG_LEFT,HG_RIGHT,HG_AMBIGUOUS};
    const uint8_t expected[]={0,1,2,3,4,5,6};
    go_sender_t s={.boot_id=42};go_receiver_t r=receiver();
    for(unsigned i=0;i<7;++i) {
        hand_gesture_t g={.state=states[i],.calibrated=i!=0,.config={.mapping_verified=true}};
        uint32_t now=i*200u;go_snapshot_t snap=mpu_observation_sample(&g,true,now,now);proto_packet_t p;
        C(snap.state==expected[i]);C(go_prepare(&s,&snap,now,&p));C(deliver(&r,&p,now,now));
        C(r.status.packet.body.observation.state==expected[i] && p.type==0x05 && p.epoch==0);
    }
    hand_gesture_t g={.state=HG_FORWARD};
    go_snapshot_t snap=mpu_observation_sample(&g,true,1400,1400);proto_packet_t p;
    C(snap.state==PROTO_OBS_INVALID && snap.status==0);C(go_prepare(&s,&snap,1400,&p));
    g.calibrated=true;g.config.mapping_verified=true;g.need_neutral=true;
    snap=mpu_observation_sample(&g,true,1600,1600);C(snap.state==PROTO_OBS_INVALID && snap.status==1);
    snap=mpu_observation_sample(&g,false,1600,1600);C(go_prepare(&s,&snap,1600,&p));
    C(p.body.observation.sample_ms==0 && p.body.observation.sample_age_ms==0xffff);
}
static hg_sample_t pose(float p,float r)
{
    float a=p*.017453292519943295f,b=r*.017453292519943295f;
    return (hg_sample_t){{-sinf(a),cosf(a)*sinf(b),cosf(a)*cosf(b)},{-.8f,1,.1f},true};
}
static void real_classifier_pipeline(void)
{
    hand_gesture_t g;hg_config_t c=hg_default_config();c.forward_axis=1;c.forward_sign=c.left_sign=-1;
    c.enter_deg=12;c.neutral_deg=6;c.mapping_verified=true;C(hg_init(&g,c));C(hg_begin_calibration(&g,0));
    uint32_t now=0;
    for(unsigned i=0;i<68;++i,now+=20) { hg_sample_t x=pose(0,90);C(hg_update(&g,&x,now,now)<HG_FORWARD); }
    C(g.calibrated && g.state==HG_NEUTRAL);
    const float p[]={1,2,-22,24},r[]={-14,16,-4,-1};const uint8_t expect[]={2,3,4,5};
    go_sender_t s={.boot_id=123};go_receiver_t rx=receiver();
    for(unsigned d=0;d<4;++d) {
        /* Slow transitions keep the actual classifier's raw-motion checks. */
        for(unsigned i=1;i<=30;++i,now+=20) {
            hg_sample_t x=pose(p[d]*(float)i/30,90+r[d]*(float)i/30);(void)hg_update(&g,&x,now,now);
        }
        for(unsigned i=0;i<30;++i,now+=20) { hg_sample_t x=pose(p[d],90+r[d]);(void)hg_update(&g,&x,now,now); }
        go_snapshot_t snap=mpu_observation_sample(&g,true,now-20,now);proto_packet_t pkt;
        C(go_prepare(&s,&snap,now,&pkt));C(deliver(&rx,&pkt,now,now));C(rx.status.packet.body.observation.state==expect[d]);
        for(unsigned i=29;i>0;--i,now+=20) { hg_sample_t x=pose(p[d]*(float)i/30,90+r[d]*(float)i/30);(void)hg_update(&g,&x,now,now); }
        for(unsigned i=0;i<30;++i,now+=20) { hg_sample_t x=pose(0,90);(void)hg_update(&g,&x,now,now); }
        C(g.state==HG_NEUTRAL);
    }
}
static void rate_age_and_latest(void)
{
    go_sender_t s={.boot_id=42};go_snapshot_t snap=input(PROTO_OBS_FORWARD,0);proto_packet_t p;
    C(go_prepare(&s,&snap,0,&p));snap=input(PROTO_OBS_LEFT,199);C(!go_prepare(&s,&snap,199,&p));
    snap=input(PROTO_OBS_RIGHT,200);C(go_prepare(&s,&snap,200,&p));C(p.seq==1 && p.body.observation.state==5);
    /* No stored history replay: next call uses the latest snapshot only. */
    C(!go_prepare(&s,&snap,400,&p) && s.stale==1);
    snap=input(PROTO_OBS_NEUTRAL,401);C(!go_prepare(&s,&snap,401,&p));
    snap=input(PROTO_OBS_NEUTRAL,600);C(go_prepare(&s,&snap,600,&p) && p.seq==2);
    snap=input(PROTO_OBS_FORWARD,701);C(go_prepare(&s,&snap,800,&p) && p.body.observation.sample_age_ms==99);
    snap=input(PROTO_OBS_FORWARD,900);C(!go_prepare(&s,&snap,1000,&p));
    snap=input(PROTO_OBS_FORWARD,3000);C(go_prepare(&s,&snap,3000,&p));C(!go_prepare(&s,&snap,3000,&p));
    go_receiver_t r=receiver();p.body.observation.sample_age_ms=90;
    C(!deliver(&r,&p,3000,3010));p.body.observation.sample_age_ms=0;
    C(!deliver(&r,&p,3000,3020));C(deliver(&r,&p,3000,3019));
    go_poll(&r,3299);C(r.status.available);go_poll(&r,3300);C(!r.status.available);
    /* Submission lag cannot compress the physical send interval below200ms. */
    s=(go_sender_t){.boot_id=42};snap=input(PROTO_OBS_NEUTRAL,0);
    C(go_prepare(&s,&snap,0,&p));go_attempt_end(&s,13);
    snap=input(PROTO_OBS_NEUTRAL,200);C(!go_prepare(&s,&snap,200,&p));
    snap=input(PROTO_OBS_NEUTRAL,212);C(!go_prepare(&s,&snap,212,&p));
    snap=input(PROTO_OBS_NEUTRAL,213);C(go_prepare(&s,&snap,213,&p));
}
static void sessions_order_wrap_reconnect(void)
{
    go_sender_t s={.boot_id=42,.next_seq=UINT32_MAX};go_receiver_t r=receiver();proto_packet_t p,old;
    go_snapshot_t snap=input(PROTO_OBS_FORWARD,UINT32_MAX-10u);
    C(go_prepare(&s,&snap,UINT32_MAX-10u,&p));C(deliver(&r,&p,10,10));old=p;
    snap=input(PROTO_OBS_RIGHT,189);C(go_prepare(&s,&snap,189,&p) && p.seq==0);C(deliver(&r,&p,210,210));
    C(!deliver(&r,&p,211,211) && r.status.duplicate==1);C(!deliver(&r,&old,212,212) && r.status.reordered==1);
    go_poll(&r,510);C(!r.status.available);
    snap=input(PROTO_OBS_NEUTRAL,600);C(go_prepare(&s,&snap,600,&p));C(deliver(&r,&p,600,600));C(r.status.available);
    p.seq+=1;C(!deliver(&r,&p,601,601) && r.status.stale==1); /* Same sensor sample cannot become fresh. */
    p.body.observation.hand_boot_id=99;p.seq=0;p.body.observation.sample_ms=1;
    C(deliver(&r,&p,602,602) && r.status.sessions==2);
    old.seq=3;C(!deliver(&r,&old,603,603) && r.status.retired==1);
    /* Bridge reset: fresh bounded receiver; no control epoch is involved. */
    r=receiver();C(deliver(&r,&p,604,604) && r.status.sessions==1);
}
static void malformed_and_no_control_leak(void)
{
    go_receiver_t r=receiver();go_sender_t s={.boot_id=42};go_snapshot_t snap=input(2,0);proto_packet_t p;
    uint8_t raw[34];size_t n;C(go_prepare(&s,&snap,0,&p));C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    uint8_t wrong[6]={4};C(!go_receive(&r,wrong,raw,n,0,0));
    C(!go_receive(&r,peer,raw,n-1,0,0));raw[32]^=1;C(!go_receive(&r,peer,raw,n,0,0));raw[32]^=1;
    C(r.status.bad_peer==1 && r.status.malformed==2);
    for(unsigned i=0;i<4;++i) C(proto_validate_ingress(&p,(proto_ingress_t)i)==PROTO_ERR_INGRESS);
    proto_packet_t stop={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
    C(proto_raw_encode(&stop,raw,sizeof raw,&n)==PROTO_OK);C(!go_receive(&r,peer,raw,n,0,0));
    C(r.status.accepted==0); /* STOP cannot become an observation either. */
}
static unsigned uart_observations,uart_frames;
static int uart_push(void *unused,const uint8_t *wire,size_t n)
{
    (void)unused;uint8_t raw[34];size_t len;proto_packet_t p;
    C(n>=3 && proto_cobs_decode(wire+1,n-2,raw,sizeof raw,&len)==PROTO_OK);
    C(proto_raw_decode(raw,len,&p)==PROTO_OK);++uart_frames;
    if(p.type==PROTO_GESTURE_OBSERVATION) ++uart_observations;
    return (int)n;
}
static br_tx_result_t uart_done(void *unused) { (void)unused;return BR_TX_DONE; }
static void bridge_isolation(void)
{
    bridge_core_t b={0};br_port_t port={NULL,uart_push,uart_done};
    C(br_init(&b,99,&port,0));C(br_forward_enable(&b,peer));
    go_receiver_t r=receiver();go_sender_t s={.boot_id=42};proto_packet_t p;
    for(unsigned i=0;i<7;++i) {
        go_snapshot_t snap=input((uint8_t)i,i*200);C(go_prepare(&s,&snap,i*200,&p));
        C(deliver(&r,&p,i*200,i*200));
        uint8_t raw[34];size_t n;C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
        C(!br_rf_receive(&b,peer,raw,n,i*200,i*200)); /* Defense if accidentally misrouted. */
        C(b.report_len==0 && !b.report_watermark && b.status.rf_reports==0 && b.status.rf_grants==0);
        br_poll(&b,i*200);
    }
    C(uart_frames>0 && uart_observations==0);
    proto_packet_t stop={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};uint8_t raw[34];size_t n;
    C(proto_raw_encode(&stop,raw,sizeof raw,&n)==PROTO_OK);C(br_rf_receive(&b,peer,raw,n,1201,1201));
    br_poll(&b,1201);C(b.status.stop_completed==1 && b.status.rf_reports==0 && uart_observations==0);
}
static void run(const char *name,void (*fn)(void)) { fn();++tests;printf("PASS %s\n",name); }
int main(void)
{
    run("explicit classifier mapping/all states/calibration/absence",mapping_and_states);
    run("actual D4.1C classifier through codec to receiver",real_classifier_pipeline);
    run("5Hz, no catch-up, latest snapshot and age boundaries",rate_age_and_latest);
    run("boot IDs, duplicate/reorder, wrap, stale and reconnect",sessions_order_wrap_reconnect);
    run("bad peer/schema/CRC and no control ingress",malformed_and_no_control_leak);
    run("Bridge control watermarks/STOP unchanged; no UART observation",bridge_isolation);
    printf("RESULT: observation RF %u tests PASS, %u checks (host only)\n",tests,checks);return 0;
}

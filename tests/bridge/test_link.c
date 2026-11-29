#include "bridge_core.h"
#include "grant_link.h"
#include "hand_policy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ID UINT64_C(0x1112131415161718)
#define SEED UINT64_C(0x0102030405060708)
static unsigned tests,checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
typedef struct {
    safety_fsm_t sf;
    uart_transport_t uart;
    grant_link_t gl;
    bridge_core_t bridge;
    uint32_t now,locked,stm_started,bridge_started;
    uint64_t stm_id;
    uint8_t stm_wire[37],bridge_wire[37];
    size_t stm_length,bridge_length;
    bool stm_active,bridge_active,connected,hw_pending;
} sim_t;
static uint32_t lock(void *ctx) { sim_t *s=ctx; CHECK(s->locked==0); s->locked=1; return 0; }
static void unlock(void *ctx,uint32_t key) { sim_t *s=ctx; CHECK(key==0 && s->locked==1); s->locked=0; }
static uint32_t now(void *ctx) { return ((sim_t *)ctx)->now; }
static ut_clock_state_t clock_gate(void *ctx,uint32_t at) { sim_t *s=ctx; CHECK(s->locked && at==s->now); return UT_CLOCK_VALID; }
static uint32_t cycles(void *ctx) { return ((sim_t *)ctx)->now*16000u; }
static bool pending(void *ctx) { sim_t *s=ctx; CHECK(s->locked); return s->hw_pending; }
static ut_port_result_t arm(void *ctx) { CHECK(((sim_t *)ctx)->locked); return UT_PORT_OK; }
static ut_port_result_t quiesce(void *ctx) { sim_t *s=ctx; CHECK(!s->locked); s->stm_active=false; return UT_PORT_OK; }
static ut_port_result_t stm_tx(void *ctx,const uint8_t *p,size_t n,uint64_t id)
{
    sim_t *s=ctx; CHECK(s->locked && !s->stm_active && n<=sizeof s->stm_wire);
    memcpy(s->stm_wire,p,n); s->stm_length=n; s->stm_id=id;
    s->stm_started=s->now; s->stm_active=true; return UT_PORT_OK;
}
static int bridge_tx(void *ctx,const uint8_t *p,size_t n)
{
    sim_t *s=ctx; CHECK(!s->locked && !s->bridge_active && n<=sizeof s->bridge_wire);
    memcpy(s->bridge_wire,p,n); s->bridge_length=n; s->bridge_started=s->now;
    s->bridge_active=true; return (int)n;
}
static br_tx_result_t bridge_done(void *ctx) { return ((sim_t *)ctx)->bridge_active ? BR_TX_WAIT : BR_TX_DONE; }
static void safe(sim_t *s)
{
    CHECK(s->sf.output_inhibited && !s->locked && sf_current(&s->sf)->state==SF_FAULT_LATCHED);
    CHECK(s->sf.active_faults==36 && !sf_current(&s->sf)->commands.have_armed);
    CHECK(!s->sf.motor.output.enabled && s->sf.motor.output.left==0 && s->sf.motor.output.right==0);
    for(size_t i=0;i<s->sf.motor.count;++i) CHECK(!s->sf.motor.history[i].enabled);
}
static void stm_init(sim_t *s,uint64_t seed)
{
    CHECK(sf_init(&s->sf,seed,s->now)==SF_OK);
    sf_set_faults(&s->sf,SF_FAULT_TRANSPORT,s->now);
    ut_port_t port={s,lock,unlock,now,stm_tx,arm,quiesce,pending};
    CHECK(ut_init(&s->uart,&port,NULL,NULL)==UT_OK);
    ut_configure_commit_clock(&s->uart,clock_gate,cycles);
    CHECK(gl_init(&s->gl,&s->sf,&s->uart)); safe(s);
}
static void bridge_init(sim_t *s,uint64_t id)
{
    br_port_t port={s,bridge_tx,bridge_done};
    CHECK(br_init(&s->bridge,id,&port,s->now));
}
static void init(sim_t *s)
{
    memset(s,0,sizeof *s); s->connected=true; stm_init(s,SEED); bridge_init(s,ID);
}
static void step(sim_t *s,uint32_t at)
{
    s->now=at;
    if (s->bridge_active && (uint32_t)(at-s->bridge_started)>=3u) {
        if (s->connected)
            for(size_t i=0;i<s->bridge_length;++i) CHECK(ut_rx_isr(&s->uart,s->bridge_wire[i],at));
        s->bridge_active=false;
    }
    if (s->stm_active && (uint32_t)(at-s->stm_started)>=3u) {
        if (s->connected) CHECK(br_rx(&s->bridge,s->stm_wire,s->stm_length,at));
        ut_tx_tc_isr(&s->uart,s->stm_id,at); s->stm_active=false;
    }
    if (at%5u==0) gl_safety_tick(&s->gl,0);
    gl_poll(&s->gl); br_poll(&s->bridge,at); safe(s);
}
static void actual_path(void)
{
    sim_t s; init(&s); step(&s,0);
    CHECK(s.bridge.status.hello_accepted==1 && s.bridge.status.hello_completed==0 && !s.gl.status.rx_hello);
    step(&s,3);
    CHECK(s.gl.status.rx_hello==1 && sf_current(&s.sf)->commands.bridge_id==ID);
    CHECK(s.gl.status.commit.attempts==1 && s.gl.status.commit.accepted==1 && s.gl.status.commit.rejected==0);
    CHECK(s.gl.status.offers==1 && s.gl.status.starts==0 && s.bridge.status.hello_completed==1);
    step(&s,4); CHECK(s.gl.status.starts==1 && s.gl.status.completions==0);
    step(&s,7);
    CHECK(s.gl.status.completions==1 && s.bridge.status.probes==1);
    CHECK(s.bridge.status.grant_epoch==SEED+1 && s.bridge.status.grant_seq==0);
    for(uint32_t t=8;t<=320;++t) step(&s,t);
    CHECK(s.gl.status.rx_hello==4 && s.bridge.status.hello_completed==4);
    CHECK(s.bridge.status.probes>=15 && !s.bridge.status.wrong_boot_id && !s.bridge.status.epoch_changes);
    CHECK(s.gl.status.rx_stop==0 && s.gl.status.reports_staged==0 && s.gl.status.reports_rejected==0);
    CHECK(!sf_current(&s.sf)->commands.have_neutral && !sf_current(&s.sf)->commands.have_watermark);
    printf("TRACE simulated link: HELLO=%lu atomic=%lu PROBE=%lu START/TC=%lu/%lu mask=36 output=0\n",
        (unsigned long)s.gl.status.rx_hello,(unsigned long)s.gl.status.commit.accepted,
        (unsigned long)s.bridge.status.probes,(unsigned long)s.gl.status.starts,(unsigned long)s.gl.status.completions);
}
static void no_bypass_gate(void)
{
    sim_t s; init(&s); step(&s,0); s.hw_pending=true; step(&s,3);
    CHECK(s.gl.status.rx_hello==1 && s.gl.status.commit.accepted==0);
    CHECK(s.gl.status.offers==0 && s.gl.status.starts==0);
    s.hw_pending=false; step(&s,4);
    CHECK(s.gl.status.commit.accepted==1 && s.gl.status.offers==1 && s.gl.status.starts==0);
    step(&s,5); step(&s,8); CHECK(s.bridge.status.probes==1);
    puts("TRACE pending hardware blocks offer even after HELLO classification; closed atomic cut required");
}
static void resets_and_disconnect(void)
{
    sim_t s; init(&s); for(uint32_t t=0;t<=9;++t) step(&s,t);
    CHECK(s.bridge.status.probes==1);
    /* Explicit simulated full Bridge reset: driver quiescent, new process
     * storage and injected different ID. Not an in-place production shortcut. */
    CHECK(!s.bridge_active); s.now=10; memset(&s.bridge,0,sizeof s.bridge); bridge_init(&s,ID+1);
    for(uint32_t t=10;t<=40;++t) step(&s,t);
    CHECK(s.gl.status.bridge_id==ID+1 && s.bridge.status.probes>=1);
    CHECK(s.bridge.status.grant_epoch==SEED+2);
    /* Explicit simulated STM32 reset with a different seed. Old local pipe
     * flushed; Bridge's only possible TX is still a repeated HELLO. */
    s.now=41; memset(&s.sf,0,sizeof s.sf); memset(&s.uart,0,sizeof s.uart); memset(&s.gl,0,sizeof s.gl);
    s.stm_active=false; stm_init(&s,SEED+100);
    for(uint32_t t=41;t<=140;++t) step(&s,t);
    CHECK(s.gl.status.bridge_id==ID+1 && s.bridge.status.epoch_changes==1);
    CHECK(s.bridge.status.grant_epoch==SEED+101 && s.bridge.status.probes>=2);
    s.connected=false;
    for(uint32_t t=141;t<=500;++t) step(&s,t);
    CHECK(s.bridge.status.peer_silent && s.bridge.status.silence_events==1 && s.bridge.status.online);
    CHECK(s.bridge.status.tx_errors==0 && s.bridge.status.tx_timeouts==0);
    s.connected=true;
    for(uint32_t t=501;t<=640;++t) step(&s,t);
    CHECK(!s.bridge.status.peer_silent && s.bridge.status.peer_resumes==1);
    CHECK(s.gl.status.rx_stop==0 && s.gl.status.reports_staged==0);
    puts("TRACE injected bootID/epoch resets, disconnect/silence/reconnect: no Hand, no authority or re-arm");
}
static void run(const char *name,void (*fn)(void)) { fn(); ++tests; printf("PASS %s\n",name); }
static const uint8_t rf_peer[6]={2,1,2,3,4,5}; /* Fake wire only, no target configuration. */
static void rf_step(sim_t *s,hand_policy_t *h,uint32_t at)
{
    step(s,at);
    proto_packet_t p; uint8_t raw[34]; size_t n;
    if (br_take_grant(&s->bridge,at,&p)) {
        CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
        CHECK(hp_grant(h,rf_peer,raw,n,at,at));
    }
    hp_poll(h,at); hp_sample(h,(hp_input_t){.valid=true,.command=PROTO_STOP},at);
    hp_token_t token;
    if (hp_take(h,at,&p,&token)) {
        CHECK(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
        bool forwarded=br_rf_receive(&s->bridge,rf_peer,raw,n,at,at);
        if (!forwarded) {
            /* A new neutral can race the UART STOP already in flight. It
             * must not overtake STOP; the following PROBE will get a new sample. */
            CHECK(p.type==PROTO_REPORT && s->bridge.forward_blocked);
            CHECK(s->bridge.stop_len!=0 || (s->bridge.tx_active && s->bridge.active_type==PROTO_STOP_REQUEST));
        }
        hp_sent(h,token,true); hp_complete(h,token,true);
    }
    safe(s);
}
static void production_neutral_path(void)
{
    sim_t s; init(&s); hand_policy_t h={0};
    CHECK(br_forward_enable(&s.bridge,rf_peer)); CHECK(hp_init(&h,42,rf_peer));
    for(uint32_t t=0;t<=300;++t) rf_step(&s,&h,t);
    CHECK(s.bridge.status.rf_grants>=10 && s.bridge.status.report_completed>=10);
    /* Actual target barrier deliberately prevents ordinary neutral binding.
     * Received/staged/atomic != authorization. Never clear TRANSPORT to pass. */
    CHECK(sf_current(&s.sf)->commands.tx_id==0 && !sf_current(&s.sf)->commands.have_neutral);
    CHECK(s.gl.status.reports_staged>=10 && s.gl.status.commit.accepted>=10);
    CHECK(h.status.locked && !h.arm_sent && h.status.epoch==sf_current(&s.sf)->grants.epoch);
    uint64_t old_epoch=h.status.epoch;
    hp_stop(&h);
    for(uint32_t t=301;t<=420;++t) rf_step(&s,&h,t);
    CHECK(s.gl.status.rx_stop==1 && s.bridge.status.stop_completed==1);
    CHECK(h.status.epoch==old_epoch && h.status.locked && h.status.blocked);
    CHECK(s.bridge.status.report_completed>=15); /* Same-epoch PROBE still progresses after STOP. */
    printf("TRACE M4.2B fake RF/real STM32: grants=%lu reports=%lu atomic=%lu STOP=%lu boundTX=%llu motor=0 inhibit=1\n",
        (unsigned long)s.bridge.status.rf_grants,(unsigned long)s.bridge.status.report_completed,
        (unsigned long)s.gl.status.commit.accepted,(unsigned long)s.gl.status.rx_stop,
        (unsigned long long)sf_current(&s.sf)->commands.tx_id);
}
int main(void)
{
    puts("M4.1 Bridge + actual STM32 M1/M2/M3.3C code, deterministic fake UART/clock only");
    run("HELLO crosses parser/RC/atomic gate before real-code PROBE",actual_path);
    run("HELLO classification does not bypass atomic closure",no_bypass_gate);
    run("both board resets and link loss remain inhibited",resets_and_disconnect);
    run("Hand neutral REPORT and STOP cross real STM32 atomic gate; output stays inhibited",production_neutral_path);
    printf("RESULT: %u bridge/STM32 host scenarios passed, 0 failed, %u checks\n",tests,checks);
    return 0;
}

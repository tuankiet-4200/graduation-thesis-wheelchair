/* Real GL Demo + UT + RC + M2. Reuse only host port/codec helpers; no detector
 * logic is copied. Injected RETRY/IRQ schedules are hypotheses, not MCU data. */
#define main existing_rc_suite_main
#include "../rx_commit/test_rx_commit.c"
#undef main
#include "grant_link.h"
static sim_t *current;
static void checkpoint(void) { gl_safety_tick((grant_link_t *)current->uart.frame_context,0); }
static void gp(sim_t *s,grant_link_t *g,uint32_t at)
{
    s->io.now=at; current=s;
    gl_demo_poll(g,checkpoint); safe(s);
    CHECK(s->uart.slice.last_bytes<=32 && s->uart.slice.last_frames<=1);
}
static void recovery(sim_t *s,grant_link_t *g)
{
    init_at(s,144390); sf_set_faults(&s->sf,SF_FAULT_GUARD,144390);
    close_batch(s); sf_set_faults(&s->sf,0,144390);
    ge_token_t old=issue(s,144390); tc(s,144393); poll(s,144393);
    response(s,old,144394,PROTO_STOP,0); close_batch(s);
    CHECK(ut_set_rx_policy(&s->uart,UT_RX_BOUNDED)==UT_OK);
    CHECK(gl_init(g,&s->sf,&s->uart));
    proto_packet_t h={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    h.body.hello.bridge_boot_id=BRIDGE; inject(s,h,144400); gp(s,g,144400); gp(s,g,144401);
    CHECK(s->sf.active_faults==0 && sf_current(&s->sf)->state==SF_FAULT_LATCHED);
    s->io.now=144424; CHECK(gl_demo_ack_input(g,true));
    uint64_t epoch=sf_current(&s->sf)->grants.epoch; gp(s,g,144425);
    CHECK(sf_current(&s->sf)->state==SF_WAIT_NEUTRAL);
    CHECK(sf_current(&s->sf)->grants.epoch==epoch+1 && !s->sf.blocked);
    CHECK(!s->sf.ack_pending && !sf_current(&s->sf)->commands.have_armed);
    /* Finish any newly offered physical TX before the test episode. */
    for(uint32_t t=144426;t<=144430;++t) {
        if(s->io.wire!=NULL) tc(s,t);
        gp(s,g,t);
    }
}
static ge_token_t probe(sim_t *s,grant_link_t *g)
{
    proto_packet_t h={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    h.body.hello.bridge_boot_id=BRIDGE; inject(s,h,144530);
    gp(s,g,144530); gp(s,g,144531);
    if(s->io.wire!=NULL) tc(s,144533);
    gp(s,g,144533);
    CHECK(g->status.last_token.epoch==sf_current(&s->sf)->grants.epoch);
    return g->status.last_token;
}
static void partial(sim_t *s,const uint8_t *b,size_t count,uint32_t at)
{ for(size_t i=0;i<count;++i) CHECK(ut_rx_isr(&s->uart,b[i],at)); }
int main(int argc,char **argv)
{
    CHECK(argc==2); const char *mode=argv[1]; sim_t s; grant_link_t g={0};
    recovery(&s,&g); ge_token_t token=probe(&s,&g);
    uint8_t wire[PROTO_UART_MAX]; size_t n;
    proto_packet_t p=report(token,PROTO_STOP,0);
    CHECK(proto_uart_encode(&p,wire,sizeof wire,&n)==PROTO_OK && n==31);
    partial(&s,wire,15,144535); gp(&s,&g,144535);
    CHECK(s.sf.blocked && s.sf.blocked_at==144535);
    partial(&s,wire+15,n-15,144538);
    bool retry=!strcmp(mode,"retry-fault") || !strcmp(mode,"retry-resolve") || !strcmp(mode,"stop");
    bool physical=!strcmp(mode,"physical-backlog");
    CHECK(retry || physical || !strcmp(mode,"normal"));
    if(retry) s.io.clock_state=UT_CLOCK_RETRY;
    gp(&s,&g,144538);
    if(!retry) {
        CHECK(!s.sf.blocked && sf_current(&s.sf)->state==SF_WAIT_ARM);
        CHECK(sf_current(&s.sf)->grants.phase==PROTO_ARM_GATE);
    } else {
        CHECK(s.sf.blocked && s.sf.blocked_at==144535);
        CHECK(g.status.commit.reason==RC_CLOCK_RETRY);
        CHECK(s.sf.staged_count==1 && sf_current(&s.sf)->state==SF_WAIT_NEUTRAL);
        CHECK(!g.rx_backlog_active); /* Clean physical RX does not publish TRIAL. */
    }
    for(uint32_t t=144539;t<=144542;++t) gp(&s,&g,t);
    if(!strcmp(mode,"retry-resolve")) {
        s.io.clock_state=UT_CLOCK_VALID; gp(&s,&g,144543);
        CHECK(!s.sf.blocked && sf_current(&s.sf)->state==SF_WAIT_ARM);
        CHECK(g.status.commit.reason==RC_ACCEPTED);
#if STM32_M9_M2_DIAGNOSTICS
        CHECK(g_m9_m2_diag.retired>0 && !g_m9_m2_diag.episode.valid && !g_m9_m2_diag.frozen);
        CHECK(g_m9_m2_diag.episode.close_attempts==6 && g_m9_m2_diag.episode.close_ok==1);
        CHECK(g_m9_m2_diag.episode.rc_reason_counts[RC_ACCEPTED]==1);
        CHECK(g_m9_m2_diag.last_retired_stage==M9_M2_CLOSE);
#endif
        partial(&s,wire,2,144544); gp(&s,&g,144544);
        CHECK(s.sf.blocked && s.sf.blocked_at==144544);
    } else if(!strcmp(mode,"stop")) {
        inject(&s,stop_packet(),144543); gp(&s,&g,144543);
        CHECK(s.sf.staged_count==0 && !s.sf.ack_pending);
        CHECK(sf_current(&s.sf)->state==SF_WAIT_NEUTRAL);
        CHECK(sf_current(&s.sf)->grants.epoch!=token.epoch);
        CHECK(s.sf.blocked_at==144535); /* Revocation is not a clean closure. */
        s.io.clock_state=UT_CLOCK_VALID; gp(&s,&g,144544);
        CHECK(!s.sf.blocked && !sf_current(&s.sf)->commands.have_armed);
    } else if(!strcmp(mode,"retry-fault")) {
        /* A NEW physical episode after earlier clean RX/failed atomic closes. */
        partial(&s,wire,28,144543); gp(&s,&g,144543);
        CHECK(g.rx_backlog_active && g.rx_backlog_since==144543);
        gp(&s,&g,144544);
        CHECK(ut_rx_isr(&s.uart,wire[28],144546));
        s.io.now=144546; gl_safety_tick(&g,0); /* detector before next RX drain */
        CHECK(sf_current(&s.sf)->reason==SAFE_RX_BACKLOG);
        CHECK(s.sf.blocked_at==144535 && g.rx_backlog_since==144543);
        CHECK(s.uart.head-s.uart.tail==1 && s.uart.parser.used==27);
        CHECK(g.status.backlog_events==0 && s.uart.stats.recoveries==0);
        CHECK(s.uart.stats.hal_errors==0 && s.uart.stats.rx_overflow==0);
        uint32_t detected_at=s.io.now;
#if STM32_M9_M2_DIAGNOSTICS
        CHECK(g_m9_m2_diag.frozen && g_m9_m2_diag.episode.blocked_at==144535);
        CHECK(g_m9_m2_diag.episode.rc_reason_counts[RC_CLOCK_RETRY]==5);
        CHECK(g_m9_m2_diag.episode.first_retry.staged==1);
        CHECK(g_m9_m2_diag.episode.last_retry.rc_reason==RC_CLOCK_RETRY);
        CHECK(g_m9_m2_diag.episode.clean_observations>0);
        CHECK(g_m9_m2_diag.episode.terminal.physical_since==144543);
        CHECK(g_m9_m2_diag.episode.terminal.parser_used==27);
        m9_m2_diag_t frozen=g_m9_m2_diag;
        gp(&s,&g,144547);
        CHECK(memcmp(&frozen,(const void *)&g_m9_m2_diag,sizeof frozen)==0);
#endif
        printf("REPRO forced CLOCK_RETRY: M2 age=%u physical age=%u ring=%u parser=%zu retry=%u; NOT a hardware root-cause proof\n",
          detected_at-s.sf.blocked_at,detected_at-g.rx_backlog_since,1u,(size_t)27,g.status.commit.rejected);
    } else if(physical) {
        partial(&s,wire,28,144543); gp(&s,&g,144543);
        for(uint32_t t=144544;t<=144553;++t) {
            /* sustained RX prevents parser's idle expiry from retiring partial */
            CHECK(ut_rx_isr(&s.uart,1,t)); gp(&s,&g,t);
        }
        gp(&s,&g,144554);
        CHECK(g.status.backlog_events>0 && s.uart.stats.recoveries>0);
        CHECK(sf_current(&s.sf)->state==SF_FAULT_LATCHED);
    }
    CHECK(!sf_current(&s.sf)->commands.have_armed); safe(&s);
    printf("PASS M2 %s checks=%u (host scheduled events, no measured CPU time)\n",mode,checks);
    return 0;
}

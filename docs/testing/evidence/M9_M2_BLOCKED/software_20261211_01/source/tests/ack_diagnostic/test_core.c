/* Reuse the real M2 fixture, codec and Grant Engine; no copied Safety logic. */
#define main control_fixture_main
#include "../control/test_control.c"
#undef main
static test_grant_t neutral_fault(sim_t *s)
{
    init(s,0); sf_set_faults(&s->f,SF_FAULT_GUARD,s->now); close_batch(s);
    sf_set_faults(&s->f,0,s->now);
    test_grant_t g=next_grant(s);
    CHECK(send(s,report(g,TX_ID,PROTO_STOP,0))==SF_STAGED); close_batch(s);
    CHECK(s->f.live.state==SF_FAULT_LATCHED && s->f.live.commands.have_neutral);
    return g;
}
int main(int argc,char **argv)
{
    CHECK(argc==2); const char *mode=argv[1]; sim_t s;
    test_grant_t g=neutral_fault(&s); uint64_t epoch=s.f.live.grants.epoch;
    if (!strcmp(mode,"stale176")) {
        /* Staging a fresh valid neutral cannot retroactively qualify the old
         * edge. Keep the batch open: live basis is still the old issued_at. */
        at(&s,g.start+150); test_grant_t fresh=next_grant(&s);
        CHECK(send(&s,report(fresh,TX_ID,PROTO_STOP,0))==SF_STAGED);
        at(&s,g.start+176); sf_ack_input(&s.f,true,s.now);
        CHECK(!s.f.ack_pending); close_batch(&s);
        CHECK(s.f.live.state==SF_FAULT_LATCHED && s.f.live.commands.neutral_at==fresh.start);
        sf_ack_input(&s.f,true,s.now); close_batch(&s); /* Held edge not replayed. */
        CHECK(s.f.live.state==SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
        CHECK(g_sf_ack_diag.edge.neutral_age_ms==176 && g_sf_ack_diag.edge.basis_age_ms==176);
        CHECK(g_sf_ack_diag.edge.reason&(SFA_NEUTRAL_STALE|SFA_BASIS_STALE));
        CHECK(g_sf_ack_diag.neutral_staged==2 && g_sf_ack_diag.neutral_committed==2);
#endif
    } else if (!strcmp(mode,"same-batch")) {
        /* Retire old neutral, then receive without commit. */
        CHECK(send(&s,stop_packet())==SF_RESTRICTED); close_batch(&s);
        test_grant_t fresh=next_grant(&s); CHECK(send(&s,report(fresh,TX_ID,PROTO_STOP,0))==SF_STAGED);
        sf_ack_input(&s.f,true,s.now); close_batch(&s); CHECK(s.f.live.state==SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
        CHECK(g_sf_ack_diag.edge.reason&(SFA_NO_NEUTRAL|SFA_NO_BASIS));
#endif
    } else if (!strcmp(mode,"active-fault")) {
        sf_set_faults(&s.f,SF_FAULT_ESTOP,s.now); sf_ack_input(&s.f,true,s.now);
        close_batch(&s); CHECK(s.f.live.state==SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
        CHECK(g_sf_ack_diag.edge.reason&SFA_ACTIVE_FAULT);
#endif
    } else {
        sf_ack_input(&s.f,true,s.now); CHECK(s.f.ack_pending);
        if (!strcmp(mode,"stop-cancel")) {
            CHECK(send(&s,stop_packet())==SF_RESTRICTED); close_batch(&s);
            CHECK(s.f.live.state==SF_FAULT_LATCHED && !s.f.live.commands.have_neutral);
#if SF_ACK_DIAGNOSTICS
            CHECK(g_sf_ack_diag.terminal.event==SFA_CANCEL && g_sf_ack_diag.terminal.reason==SFA_STOP);
#endif
        } else if (!strcmp(mode,"session-cancel")) {
            CHECK(send(&s,hello(BRIDGE_ID+1))==SF_OK); close_batch(&s);
            CHECK(s.f.live.state==SF_FAULT_LATCHED && !s.f.live.commands.have_neutral);
#if SF_ACK_DIAGNOSTICS
            CHECK(g_sf_ack_diag.terminal.reason==SFA_SESSION);
#endif
        } else if (!strcmp(mode,"prepare-expired")) {
            at(&s,g.start+80); close_batch(&s); CHECK(s.f.live.state==SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
            CHECK(g_sf_ack_diag.edge.reason==0 && g_sf_ack_diag.prepare.reason&SFA_BASIS_STALE);
            CHECK(g_sf_ack_diag.terminal.reason==SFA_NO_RECOVERY_PUBLISH);
#endif
        } else if (!strcmp(mode,"commit-expired")) {
            at(&s,g.start+79); sf_rx_cut_t cut=clean_cut(&s);
            CHECK(sf_prepare(&s.f,cut,s.now)==SF_OK); s.now=g.start+80;
            CHECK(sf_commit(&s.f,cut,s.now)==SF_RETRY); CHECK(s.f.live.state==SF_FAULT_LATCHED);
            close_batch(&s); CHECK(s.f.live.state==SF_FAULT_LATCHED);
        } else {
            CHECK(!strcmp(mode,"fresh") || !strcmp(mode,"snapshot-freeze")); close_batch(&s);
            CHECK(s.f.live.state==SF_WAIT_NEUTRAL && s.f.live.grants.epoch==epoch+1);
            CHECK(!s.f.live.commands.have_neutral && !s.f.live.commands.have_armed);
#if SF_ACK_DIAGNOSTICS
            CHECK(g_sf_ack_diag.edge.reason==0 && g_sf_ack_diag.prepare.detail0==1);
            CHECK(g_sf_ack_diag.terminal.event==SFA_COMMIT && g_sf_ack_diag.recoveries_committed==1);
#endif
            CHECK(send(&s,report(g,TX_ID,PROTO_STOP,PROTO_ARM_EDGE))==SF_REJECT_TOKEN); close_batch(&s);
            CHECK(s.f.live.state==SF_WAIT_NEUTRAL);
        }
    }
    if (!strcmp(mode,"snapshot-freeze")) {
#if SF_ACK_DIAGNOSTICS
        sf_ack_snapshot_t first=g_sf_ack_diag.edge, terminal=g_sf_ack_diag.terminal;
#endif
        sf_ack_input(&s.f,false,s.now); close_batch(&s);
        sf_ack_input(&s.f,true,s.now); close_batch(&s); /* New edge cannot overwrite first proof. */
#if SF_ACK_DIAGNOSTICS
        sf_ack_snapshot_t after=g_sf_ack_diag.edge, ended=g_sf_ack_diag.terminal;
        CHECK(!memcmp(&first,&after,sizeof first) && !memcmp(&terminal,&ended,sizeof terminal));
#endif
    }
    CHECK(!s.f.motor.output.enabled && !s.f.live.commands.have_armed);
#if SF_ACK_DIAGNOSTICS
    CHECK(g_sf_ack_diag.edge.valid && g_sf_ack_diag.rising_edges==(!strcmp(mode,"snapshot-freeze")?2u:1u));
    printf("ACKDIAG %s edge_reason=%u edge_at=%u live_age=%u basis_age=%u terminal=%u/%u staged/committed=%u/%u\n",mode,
        g_sf_ack_diag.edge.reason,g_sf_ack_diag.edge.at_ms,g_sf_ack_diag.edge.neutral_age_ms,
        g_sf_ack_diag.edge.basis_age_ms,g_sf_ack_diag.terminal.event,g_sf_ack_diag.terminal.reason,
        g_sf_ack_diag.neutral_staged,g_sf_ack_diag.neutral_committed);
#endif
    printf("PASS M2 ACK %s diag=%u checks=%lu\n",mode,(unsigned)SF_ACK_DIAGNOSTICS,checks); return 0;
}

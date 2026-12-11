#define main demo_fixture_main
#include "../demo_runtime/test_demo.c"
#undef main
#include "rx_commit.h"
static uint32_t diag_now(void *context) { (void)context; return tick; }
static void physical_init(void)
{
    m9_test_gpioe.high=true; m9_local_ack_init(); m9_test_poll_enabled=true;
    physical_wait(true,20);
}
static void stream_case(unsigned offset)
{
    CHECK(offset<20u); session(); reply(PROTO_STOP,0); physical_init();
    uint32_t origin=tick, ack_at=origin+100u+offset;
    proto_packet_t pending={0}; bool have=false; uint32_t due=0;
    bool saw_wait=false;
    for (uint32_t t=origin+1u;t<origin+750u;++t) {
        at(t); m9_test_gpioe.high=!(t>=ack_at && t<ack_at+500u);
        if (tx_storage && (uint32_t)(tick-tx_started)>=3u) {
            tx_storage=NULL; pending=report(UINT64_C(0x2122232425262728));
            pending.body.report.command_id=PROTO_STOP; pending.body.report.flags=0;
            stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end();
            have=true; due=t+2u;
        }
        if (have && t>=due) { if (rx_storage && irq_enabled) send_packet(pending); have=false; }
        if ((t-origin)%100u==0 && rx_storage && irq_enabled)
            send_packet(hello(UINT64_C(0x1112131415161718)));
        step();
        if (g_stm32_app_status.state==SF_WAIT_NEUTRAL || g_stm32_app_status.state==SF_WAIT_ARM) saw_wait=true;
        CHECK(!g_stm32_app_status.armed && !g_stm32_app_status.decision_motion_permit);
    }
    CHECK(g_m9_ack_status.presses==1 && g_m9_ack_status.releases==1);
    CHECK(g_stm32_runtime_status.runtime.time_faults==0 && g_stm32_grant_status.backlog_events==0);
    CHECK(g_usart2_status.native_counters->hal_errors==0 && g_usart2_status.native_counters->rx_overflow==0);
#if SF_ACK_DIAGNOSTICS
    CHECK(g_sf_ack_diag.edge.valid && g_sf_ack_diag.rising_edges==1);
    printf("STREAM offset=%u edge_reason=%u terminal=%u/%u committed=%u cancel=%u age=%u saw_wait=%u recovery=%u state=%u\n",
        offset,g_sf_ack_diag.edge.reason,g_sf_ack_diag.terminal.event,g_sf_ack_diag.terminal.reason,
        g_sf_ack_diag.recoveries_committed,g_sf_ack_diag.cancelled,g_sf_ack_diag.edge.basis_age_ms,
        saw_wait?1u:0u,g_usart2_status.native_counters->recoveries,(unsigned)g_stm32_app_status.state);
#else
    printf("STREAM offset=%u saw_wait=%u recovery=%u state=%u\n",offset,saw_wait?1u:0u,
        g_usart2_status.native_counters->recoveries,(unsigned)g_stm32_app_status.state);
#endif
}
int main(int argc,char **argv)
{
    CHECK(argc==2); const char *mode=argv[1]; logical_mode=true;
    if (!strncmp(mode,"stream-",7)) { stream_case((unsigned)strtoul(mode+7,NULL,10)); return 0; }
    session(); reply(PROTO_STOP,0);
    if (!strncmp(mode,"api-",4)) {
        safety_fsm_t f; CHECK(sf_init(&f,UINT64_C(0x1234),tick)==SF_OK);
        uart_transport_t u={0}; u.port.now_ms=diag_now;
        grant_link_t g={0}; g.initialized=true; g.safety=&f; g.uart=&u;
        if (!strcmp(mode,"api-pending")) g.commit.pending=true;
        else { CHECK(!strcmp(mode,"api-prepared")); f.prepared=true; }
        CHECK(!gl_demo_ack_input(&g,true));
#if SF_ACK_DIAGNOSTICS
        CHECK(g_sf_ack_diag.api_reject.valid && g_sf_ack_diag.api_rejected==1);
        CHECK(g_sf_ack_diag.api_reject.reason==(g.commit.pending?SFA_API_PENDING:SFA_API_PREPARED));
        CHECK(g_sf_ack_diag.rising_edges==0);
#endif
    } else if (!strcmp(mode,"physical-fresh")) {
        physical_init(); wait_grant(PROTO_PROBE); reply(PROTO_STOP,0);
        physical_wait(false,20); state_is(SF_WAIT_NEUTRAL);
#if SF_ACK_DIAGNOSTICS
        CHECK(g_sf_ack_diag.physical_presses==1 && g_sf_ack_diag.edge.valid);
        CHECK(g_sf_ack_diag.physical_press_ms==g_sf_ack_diag.edge.at_ms);
        CHECK(g_sf_ack_diag.edge.reason==0 && g_sf_ack_diag.terminal.event==SFA_COMMIT);
#endif
    } else if (!strcmp(mode,"physical-stale176")) {
        uint32_t anchor=tx_started; physical_init(); advance_to(anchor+156u);
        physical_wait(false,20); state_is(SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
        CHECK(g_sf_ack_diag.edge.basis_age_ms==176 && g_sf_ack_diag.edge.reason&SFA_BASIS_STALE);
        CHECK(g_sf_ack_diag.recoveries_committed==0);
#endif
    } else {
        CHECK(stm32_app_demo_ack_input(true));
        if (!strcmp(mode,"candidate-stop")) {
            proto_packet_t stop={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
            send_packet(stop); service(8); state_is(SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
            CHECK(g_sf_ack_diag.terminal.reason==SFA_STOP);
#endif
        } else {
            CHECK(!strcmp(mode,"candidate-retry") || !strcmp(mode,"candidate-expire"));
            test_scb.ICSR=SCB_ICSR_PENDSTSET_Msk; service(1);
#if SF_ACK_DIAGNOSTICS
            CHECK(g_sf_ack_diag.retry.valid && g_sf_ack_diag.retry.reason==RC_CLOCK_RETRY);
#endif
            if (!strcmp(mode,"candidate-expire")) advance_to(tick+81u);
            test_scb.ICSR=0; service(8);
            if (!strcmp(mode,"candidate-retry")) {
                state_is(SF_WAIT_NEUTRAL);
#if SF_ACK_DIAGNOSTICS
                CHECK(g_sf_ack_diag.terminal.event==SFA_COMMIT && g_sf_ack_diag.retries>0);
#endif
            } else {
                state_is(SF_FAULT_LATCHED);
#if SF_ACK_DIAGNOSTICS
                CHECK(g_sf_ack_diag.terminal.reason==SFA_NO_RECOVERY_PUBLISH);
                CHECK(g_sf_ack_diag.terminal.detail0&SFA_BASIS_STALE);
#endif
            }
        }
    }
    CHECK(!g_stm32_app_status.armed && !g_stm32_app_status.decision_motion_permit); safe();
    printf("PASS runtime ACK %s diag=%u checks=%u (synthetic time, no hardware)\n",mode,(unsigned)SF_ACK_DIAGNOSTICS,checks); return 0;
}

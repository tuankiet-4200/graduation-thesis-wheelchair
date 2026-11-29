/* White-box publication audit: reuse the existing fake HAL fixture, and compile
 * the actual binding in this TU so no test-only API or target layout is needed.
 * Expected values below are the legacy field mapping, not publisher output. */
#include "../../firmware/stm32_controller/Core/Src/stm32_uart2.c"
#define main binding_regression_main
#include "test_stm32_uart2.c"
#undef main

static void equivalent(void)
{
    ut_stats_t s; ut_snapshot(&transport,&s);
    ut_rx_cut_t c=ut_rx_cut(&transport);
    CHECK(g_usart2_status.ready==(transport.ready?1u:0u));
    CHECK(g_usart2_status.offline==(transport.offline?1u:0u));
    CHECK(g_usart2_status.rx_generation==c.generation && g_usart2_status.rx_cursor==c.cursor);
    CHECK(g_usart2_status.rx_pending==(c.bytes_pending?1u:0u));
    CHECK(g_usart2_status.parser_partial==(c.parser_partial?1u:0u));
    CHECK(g_usart2_status.parser_discard_partial==(c.discard_partial?1u:0u));
    CHECK(g_usart2_status.tx_state==transport.tx_state);
    ut_stats_t actual=g_usart2_status.counters;
    CHECK(memcmp(&actual,&s,sizeof s)==0); /* All ut_stats_t fields are uint32_t. */
    ut_slice_status_t slice=g_usart2_status.slice;
    CHECK(memcmp(&slice,&transport.slice,sizeof slice)==0);
    CHECK(g_usart2_status.native_counters==&transport.stats && g_usart2_status.native_slice==&transport.slice);
    CHECK(g_usart2_status.loopback_state==loopback.state && g_usart2_status.loopback_error==loopback.error);
    CHECK(g_usart2_status.loopback_verified==loopback.verified && g_usart2_status.loopback_mask==loopback.verified_mask);
    CHECK(g_usart2_status.loopback_tx_start==loopback.tx_starts && g_usart2_status.loopback_tx_tc==loopback.tx_completes);
    CHECK(g_usart2_status.loopback_rx_bytes==s.rx_bytes-loopback.baseline.rx_bytes);
    CHECK(g_usart2_status.published_at_ms==clock_ms && !test_diagnostics_dirty);
#define FIELD(n) CHECK(g_usart2_fault_status.n==fault_test.status.n)
    FIELD(state); FIELD(test); FIELD(phase); FIELD(error); FIELD(run); FIELD(cycles_verified);
    FIELD(synthetic_stream_faults); FIELD(synthetic_start_failures); FIELD(unexpected_packets);
    FIELD(generation_before); FIELD(generation_after); FIELD(fault_transfer_id);
    FIELD(probe_transfer_id); FIELD(last_rejection);
#undef FIELD
    actual=g_usart2_fault_status.delta;
    CHECK(memcmp(&actual,&fault_test.status.delta,sizeof actual)==0);
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_grant_cancel_status!=NULL);
}
static unsigned publication_begins,publication_ends;
static wb_result_t observe_work(void *p,wb_phase_t phase)
{
    (void)p;
    if (phase==WB_UART_PUBLISH) ++publication_begins;
    return WB_ALLOW;
}
static bool end_work(void *p,wb_phase_t phase)
{ (void)p; if (phase==WB_UART_PUBLISH) ++publication_ends; return true; }

static void runtime_publication(void)
{
    /* This actual HAL/GL route already exercises HELLO, START/TC, STOP,
     * REPORT rejection, recovery and a fresh session without publishing. */
    CHECK(runtime_binding()==EXIT_SUCCESS);
    CHECK(g_usart2_status.publications==1 && g_usart2_status.published_at_ms==0);
    CHECK(g_usart2_status.native_counters==&transport.stats && g_usart2_status.native_slice==&transport.slice);
    ut_stats_t snapshot=g_usart2_status.counters;
    ut_slice_status_t slice=g_usart2_status.slice;
    uint32_t rx=transport.stats.rx_bytes,units=transport.slice.bytes;
    stm32_uart2_set_work_hooks((work_hooks_t){NULL,observe_work,end_work});
    receive(0); runtime_step(226);
    CHECK(g_usart2_status.native_counters->rx_bytes==rx+1u);
    CHECK(g_usart2_status.native_slice->bytes==units+1u);
    ut_stats_t copied=g_usart2_status.counters;
    ut_slice_status_t copied_slice=g_usart2_status.slice;
    CHECK(memcmp(&snapshot,&copied,sizeof snapshot)==0);
    CHECK(memcmp(&slice,&copied_slice,sizeof slice)==0);
    /* Debugger command rejections remain direct live counters, not snapshots. */
    g_usart2_fault_command=UFI_KEY_BASE+UFI_CRC; runtime_step(228);
    CHECK(test_diagnostics_dirty && fault_test.status.state==UFI_IDLE);
    g_usart2_loopback_command=LB_START_KEY; runtime_step(229);
    CHECK(g_usart2_test_diag.commands_rejected==1);
    CHECK(g_usart2_status.loopback_commands_rejected==1);
    /* Poison ONLY debugger copies. Native UART/FSM state remains untouched.
     * Successful parsing/recovery proves these fields are not control inputs. */
    g_usart2_status.ready=0; g_usart2_status.offline=1;
    g_usart2_status.tx_state=UT_TX_QUARANTINED; g_usart2_status.counters.rx_bytes=UINT32_MAX;
    proto_packet_t hello={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    hello.body.hello.bridge_boot_id=UINT64_C(0x1112131415161718);
    uint32_t hellos=g_stm32_grant_status.rx_hello;
    clock_ms=230; runtime_packet(hello);
    for(uint32_t at=230;at<=233;++at) runtime_step(at);
    CHECK(g_stm32_grant_status.rx_hello==hellos+1u && transport.ready && !transport.offline);
    uint32_t recovered=transport.stats.recoveries;
    clock_ms=234; uart.ErrorCode=HAL_UART_ERROR_ORE; fake_usart2.SR=USART_SR_ORE;
    stm32_uart2_irq_begin(); HAL_UART_ErrorCallback(&uart); stm32_uart2_irq_end(); runtime_step(234);
    CHECK(g_usart2_status.native_counters->recoveries==recovered+1u);
    CHECK(g_usart2_status.native_slice->recovery_causes[0]==2);
    CHECK(transport.ready && !transport.offline && !transport.fault);
    CHECK(g_usart2_status.ready==0 && g_usart2_status.offline==1);
    CHECK(g_usart2_status.tx_state==UT_TX_QUARANTINED && g_usart2_status.counters.rx_bytes==UINT32_MAX);
    CHECK(g_usart2_status.publications==1 && g_usart2_status.published_at_ms==0);
    CHECK(publication_begins==0 && publication_ends==0);
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_grant_cancel_status->version==2);
}
static void diagnostic_publication(void)
{
    stm32_app_init(0);
    uart=(UART_HandleTypeDef){.Instance=USART2,
        .Init={115200,UART_WORDLENGTH_8B,UART_STOPBITS_1,UART_PARITY_NONE,UART_MODE_TX_RX,UART_HWCONTROL_NONE}};
    stm32_uart2_init(&uart); equivalent();
    g_usart2_fault_status.error=UFI_ERROR_SAFE; g_usart2_status.loopback_mask=0xabcd;
    step(1); equivalent(); /* Mode1 retains unconditional full publication. */
    start_run(2); equivalent();
    uint8_t b[PROTO_UART_MAX]; size_t n=tx_size; memcpy(b,tx_storage,n);
    clock_ms=4;
    for (size_t i=0;i<n;++i) receive(b[i]);
    tc(); step(4); equivalent();
    CHECK(loopback.verified==1 && loopback.tx_starts==1 && loopback.tx_completes==1);
    g_usart2_loopback_command=LB_CANCEL_KEY; step(5); equivalent();
    CHECK(loopback.state==LB_FAIL && loopback.error==LB_ERROR_CANCEL);
    step(6); equivalent();
    g_usart2_fault_command=UFI_KEY_BASE+UFI_TX_START_FAIL; step(7); equivalent();
    CHECK(loopback.state==LB_IDLE && fault_test.status.state==UFI_RUNNING);
    step(8); equivalent();
    CHECK(fault_test.status.synthetic_start_failures==1);
    step(9); equivalent();
    g_usart2_fault_command=UFI_CANCEL_KEY; step(10); equivalent();
    CHECK(fault_test.status.state==UFI_FAIL && fault_test.status.error==UFI_ERROR_CANCEL);
}
static unsigned close_admin_calls,close_attempts;
static bool deny_admin;
static wb_result_t close_work(void *ctx,wb_phase_t phase)
{
    (void)ctx;
    if(phase==WB_UART_ADMIN) { ++close_admin_calls; return deny_admin?WB_DEFER:WB_ALLOW; }
    if(phase==WB_GL_CLOSE) { ++close_attempts; return deny_admin?WB_ALLOW:WB_DEFER; }
    return WB_ALLOW;
}
static bool close_end(void *ctx,wb_phase_t phase) { (void)ctx; (void)phase; return true; }
static void close_before_admin(void)
{
    stm32_app_init(0); sf_result_t boot;
    CHECK(stm32_app_runtime_seed(UINT64_C(0x1122334455667788),0,&boot)==SF_OK);
    uart=(UART_HandleTypeDef){.Instance=USART2,
        .Init={115200,UART_WORDLENGTH_8B,UART_STOPBITS_1,UART_PARITY_NONE,UART_MODE_TX_RX,UART_HWCONTROL_NONE}};
    stm32_uart2_init(&uart);
    stm32_uart2_set_work_hooks((work_hooks_t){NULL,close_work,close_end});
    proto_packet_t hello={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    hello.body.hello.bridge_boot_id=UINT64_C(0x1112131415161718);
    runtime_packet(hello);
    for(unsigned i=0;i<4;++i) stm32_uart2_step(0);
    CHECK(close_attempts>0 && g_stm32_grant_status.commit.attempts==0);
    CHECK(transport.head==transport.tail && !transport.fault);
    unsigned admin_before=close_admin_calls;
    deny_admin=true; clock_ms=4; stm32_app_runtime_tick(4,0);
    stm32_uart2_step(4);
    CHECK(close_admin_calls==admin_before);
    CHECK(g_stm32_grant_status.commit.accepted==1 && close_attempts>1);
    CHECK(g_stm32_app_status.motor_output_inhibited==1 && g_stm32_app_status.motor_enabled==0);
    CHECK(primask==0 && g_usart2_status.publications==1);
}
int main(int argc,char **argv)
{
    if(argc==2 && strcmp(argv[1],"--close")==0) {
        close_before_admin();
        printf("RESULT: actual UART CLOSE continuation before ADMIN PASS, %lu checks (fake HAL)\n",checks);
        return 0;
    }
    bool runtime=argc==2 && strcmp(argv[1],"--runtime")==0;
    if (runtime) runtime_publication(); else diagnostic_publication();
    printf("RESULT: UART publication %s passed, 0 failed, %lu checks\n",
           runtime?"mode0 init-only/native progress":"mode1 full snapshot/dirty events",checks);
    return 0;
}

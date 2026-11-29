/* Actual UART binding + GL/M2 + real wb_begin/end. Model costs are deterministic
 * scheduling inputs, NOT ARM measurements/WCET. Every batch starts via UART. */
#include "../../firmware/stm32_controller/Core/Src/stm32_uart2.c"
#define main original_binding_main
#include "test_stm32_uart2.c"
#undef main
#include "work_budget.h"

static work_budget_t budget;
static wb_status_t budget_status;
static uint32_t cycles, origin, costs[WB_PHASES], unit_starts[WB_PHASES];
static unsigned faults;
static bool irq_on_post, clear_pending_on_tail;
static void advance(uint32_t n) { cycles+=n; clock_ms=cycles/16000u; }
static rt_time_check_t inspect(void *ctx)
{
    (void)ctx; uint32_t age=cycles-origin;
    return (rt_time_check_t){.available=true,.at={clock_ms,cycles,true,false},
        .safety_age_ms=age/16000u,.safety_age_cycles=age,
        .period_cycles=64000,.deadline_cycles=80000,.control_due=age>=64000};
}
static bool context_ok(void *ctx) { (void)ctx; return primask==0; }
static void fault_hook(void *ctx,wb_reason_t why,wb_phase_t phase)
{
    (void)ctx; (void)why; (void)phase; ++faults;
    stm32_app_runtime_tick(clock_ms,SF_FAULT_TIMEBASE);
}
static wb_result_t begin_unit(void *ctx,wb_phase_t phase)
{
    (void)ctx;
    wb_result_t r=wb_begin(&budget,phase);
    if(r==WB_ALLOW) {
        ++unit_starts[phase];
        if(phase==WB_GL_POST && irq_on_post) { irq_on_post=false; receive(0); }
        if(phase==WB_UT_TAIL && clear_pending_on_tail) {
            clear_pending_on_tail=false; pending_irq=0;
        }
    }
    return r;
}
static bool end_unit(void *ctx,wb_phase_t phase)
{
    (void)ctx; advance(costs[phase]);
    return wb_end(&budget,phase);
}
static void safe_runtime(void)
{
    CHECK(primask==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.armed==0);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
}
static proto_packet_t bridge_hello(void)
{
    proto_packet_t p={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    p.body.hello.bridge_boot_id=UINT64_C(0x1112131415161718); return p;
}
static void setup(void)
{
    stm32_app_init(0); sf_result_t boot;
    CHECK(stm32_app_runtime_seed(UINT64_C(0x1122334455667788),0,&boot)==SF_OK);
    uart=(UART_HandleTypeDef){.Instance=USART2,
        .Init={115200,UART_WORDLENGTH_8B,UART_STOPBITS_1,UART_PARITY_NONE,UART_MODE_TX_RX,UART_HWCONTROL_NONE}};
    stm32_uart2_init(&uart);
    CHECK(wb_init(&budget,(wb_port_t){NULL,inspect,context_ok,fault_hook},&budget_status,true));
    static const uint32_t quotas[WB_PHASES]={0,2000,1600,24000,4000,16000,
        12000,20000,12000,6000,3000,6000,5000,12000,12000};
    for(unsigned i=1;i<WB_PHASES;++i) budget.policy[i]=(wb_policy_t){quotas[i],WB_ENGINEERING};
    budget.exit_cycles=budget.dispatch_cycles=budget.sampling_cycles=1000;
    budget.irq_cycles=2000; budget.control_cycles=24000; budget.defer_limit_ms=8;
    stm32_uart2_set_work_hooks((work_hooks_t){NULL,begin_unit,end_unit});
}
static void checkpoint(uint32_t at,uint32_t entry_age)
{
    cycles=origin=at*16000u; advance(0);
    stm32_app_runtime_tick(at,0); advance(entry_age);
}
static void prime_post(void)
{
    runtime_packet(bridge_hello());
    for(unsigned i=0;i<3;++i) stm32_uart2_step(clock_ms);
    CHECK(transport.tail==24 && transport.parser.used!=0);
    /* Closing delimiter admitted at age20000. Frame+TAIL reaches48000;
     * 17000 POST reservation cannot fit the remaining16000. */
    advance(20000); costs[WB_RX_FRAME]=24000; costs[WB_UT_TAIL]=4000;
    stm32_uart2_step(clock_ms);
    CHECK(budget_status.phase[WB_GL_POST].waiting);
    CHECK(budget_status.phase[WB_GL_POST].deferred_at==3 && faults==0);
    CHECK(ut_idle(&transport) && budget_status.phase[WB_GL_CLOSE].allowed==0);
    memset(costs,0,sizeof costs);
}
static void scheduling_gap(bool activity)
{
    setup(); prime_post();
    if(activity) {
        /* A second real HELLO makes the old hint encounter non-idle RX.
         * Three slices yield; its closing slice again defers POST at7ms. */
        checkpoint(4,0); runtime_packet(bridge_hello());
        for(unsigned i=0;i<3;++i) stm32_uart2_step(clock_ms);
        CHECK(transport.parser.used!=0 && budget_status.phase[WB_GL_POST].waiting);
        advance(20000); costs[WB_RX_FRAME]=24000; costs[WB_UT_TAIL]=4000;
        stm32_uart2_step(clock_ms); memset(costs,0,sizeof costs);
        CHECK(ut_idle(&transport) && faults==0);
        CHECK(budget_status.phase[WB_GL_POST].deferred_at==3);
    }
    /* Main arrives at age44500: POST fits (19500 remaining), but ADMIN's
     * legal3000 cost leaves16500. Old helper reaches POST too late. */
    costs[WB_UART_ADMIN]=3000;
    unsigned admin=unit_starts[WB_UART_ADMIN];
    uint32_t first_release=activity?8u:4u;
    for(uint32_t at=first_release;at<=12 && budget_status.phase[WB_GL_POST].completed==0 && faults==0;at+=4) {
        checkpoint(at,44500); stm32_uart2_step(clock_ms);
    }
    printf("TRACE POST opportunity activity=%u completed=%u faults=%u phase=%u reason=%u since=%u at=%u admin_delta=%u\n",
        activity?1u:0u,budget_status.phase[WB_GL_POST].completed,faults,
        budget_status.first_fault.phase,budget_status.first_fault.reason,
        budget_status.phase[WB_GL_POST].deferred_at,budget_status.first_fault.at_ms,
        unit_starts[WB_UART_ADMIN]-admin);
    CHECK(faults==0 && budget_status.phase[WB_GL_POST].completed==1);
    CHECK(unit_starts[WB_UART_ADMIN]==admin); /* Before ADMIN, not a cheaper quota. */
    CHECK(!budget_status.phase[WB_GL_POST].waiting);
    /* POST progress did not bypass CLOSE admission. Next fresh release closes. */
    CHECK(budget_status.phase[WB_GL_CLOSE].waiting && transport.pending_valid==false);
    checkpoint(first_release+4u,0); stm32_uart2_step(clock_ms);
    stm32_app_runtime_tick(clock_ms,0);
    CHECK(g_stm32_grant_status.commit.accepted==1 && g_stm32_grant_status.offers==1);
    CHECK(budget_status.phase[WB_GL_POST].completed==1);
    safe_runtime();
}
static void competing_event(const char *mode)
{
    setup(); prime_post(); checkpoint(4,0);
    unsigned service=unit_starts[WB_UT_SERVICE];
    if(strcmp(mode,"irq-idle")==0) inject_at_unlock=true;
    else if(strcmp(mode,"irq-post")==0) irq_on_post=true;
    else if(strcmp(mode,"stop")==0) {
        proto_packet_t p={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE}; runtime_packet(p);
    } else if(strcmp(mode,"error")==0) ut_error_isr(&transport,4);
    else if(strcmp(mode,"generation")==0) {
        /* Cursor generation wrap is an actual RX ISR transition. */
        transport.head=transport.tail=UINT32_MAX; receive(0);
    } else if(strcmp(mode,"epoch")==0) stm32_app_runtime_tick(clock_ms,SF_FAULT_TIMEBASE);
    else CHECK(false);
    stm32_uart2_step(clock_ms);
    if(strcmp(mode,"irq-post")==0) {
        CHECK(!irq_on_post && transport.head!=transport.tail);
        CHECK(budget_status.phase[WB_GL_CLOSE].allowed==0);
    } else if(strcmp(mode,"irq-idle")==0) {
        CHECK(!inject_at_unlock && unit_starts[WB_UT_SERVICE]>service);
    }
    memset(costs,0,sizeof costs);
    for(unsigned i=0;i<5;++i) stm32_uart2_step(clock_ms);
    stm32_app_runtime_tick(clock_ms,0);
    if(strcmp(mode,"stop")==0) CHECK(g_stm32_grant_status.rx_stop==1);
    if(strcmp(mode,"error")==0 || strcmp(mode,"generation")==0) {
        CHECK(transport.stats.recoveries==1 && g_stm32_grant_status.offers==0);
        CHECK(g_stm32_grant_status.recovery_sessions==1);
    }
    if(strcmp(mode,"epoch")==0) CHECK(g_stm32_app_status.epoch==0 && g_stm32_grant_status.offers==0);
    CHECK(faults==0); safe_runtime();
}
static void genuine_starvation(void)
{
    setup(); prime_post();
    for(uint32_t at=4;at<=8;at+=4) {
        checkpoint(at,0); pending_irq=1;
        stm32_uart2_step(clock_ms);
        CHECK(faults==0 && budget_status.phase[WB_GL_POST].waiting);
    }
    /* No idle opportunity at worker entry. Pending peripheral/IRQ condition
     * clears only during TAIL; its4000 cost leaves17000 exactly: still DEFER. */
    checkpoint(12,43000); costs[WB_UT_TAIL]=4000;
    clear_pending_on_tail=true; stm32_uart2_step(clock_ms);
    CHECK(!clear_pending_on_tail && pending_irq==0);
    CHECK(faults==1 && budget_status.disabled==1);
    CHECK(budget_status.first_fault.phase==WB_GL_POST && budget_status.first_fault.reason==WB_STARVATION);
    CHECK(budget_status.phase[WB_GL_POST].deferred_at==3);
    CHECK(g_stm32_app_status.epoch==0 && budget_status.overruns==0); safe_runtime();
}
int main(int argc,char **argv)
{
    CHECK(argc==2);
    if(strcmp(argv[1],"gap")==0) scheduling_gap(false);
    else if(strcmp(argv[1],"activity")==0) scheduling_gap(true);
    else if(strcmp(argv[1],"starvation")==0) genuine_starvation();
    else competing_event(argv[1]);
    printf("RESULT: actual UART POST continuation %s PASS, %lu checks (synthetic timing, NOT WCET)\n",argv[1],checks);
    return 0;
}

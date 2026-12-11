#include "stm32_app.h"
#if STM32_DEMO_RUNTIME
#include "stm32_runtime.h"
#include "main.h"
#endif

static safety_fsm_t control_context;
static bool initialized;
static bool runtime_mode;
static grant_link_t grant_link;
/* Native read-only diagnostic view; avoids growing/copying gl_status_t in
 * every APP_PUBLISH/Safety publication. Never an authorization input. */
const volatile gl_cancel_status_t * volatile g_stm32_grant_cancel_status;
volatile stm32_app_status_t g_stm32_app_status;
volatile gl_status_t g_stm32_grant_status;

static void publish_status(uint32_t now_ms)
{
    g_stm32_app_status.last_tick_ms = now_ms;
    g_stm32_app_status.state = sf_current(&control_context)->state;
    g_stm32_app_status.reason = sf_current(&control_context)->reason;
    g_stm32_app_status.active_faults = control_context.active_faults;
    g_stm32_app_status.epoch = sf_current(&control_context)->grants.epoch;
    g_stm32_app_status.reserved_grants = sf_current(&control_context)->grants.reserved;
    g_stm32_app_status.armed = sf_current(&control_context)->commands.have_armed ? 1u : 0u;
    g_stm32_app_status.motor_enabled = control_context.motor.output.enabled ? 1u : 0u;
    g_stm32_app_status.left_setpoint = control_context.motor.output.left;
    g_stm32_app_status.right_setpoint = control_context.motor.output.right;
    g_stm32_app_status.motor_output_inhibited=control_context.output_inhibited?1u:0u;
    g_stm32_app_status.decision_motion_permit=sf_current(&control_context)->state==SF_MOVING?1u:0u;
}

void stm32_app_init(uint32_t now_ms)
{
    initialized = false;
    runtime_mode = false;
    grant_link = (grant_link_t){0};
    /* Explicit volatile publication also retains this native view with linker
     * --gc-sections. Its contents are observation-only in both modes. */
    g_stm32_grant_cancel_status=&grant_link.cancel;
    g_stm32_grant_status = (gl_status_t){0};
    g_stm32_app_status = (stm32_app_status_t){0};
    g_stm32_app_status.version = 2;
    g_stm32_app_status.control_context_bytes = (uint32_t)sizeof control_context;
    /* Zero is an explicit invalid seed, never a fabricated runtime epoch. */
    g_stm32_app_status.init_result = sf_init(&control_context, 0, now_ms);
    sf_inhibit_output(&control_context,now_ms);
#if STM32_DEMO_RUNTIME
    sf_set_faults(&control_context, SF_FAULT_RNG | SF_FAULT_GUARD, now_ms);
#else
    sf_set_faults(&control_context, SF_FAULT_RNG | SF_FAULT_TRANSPORT, now_ms);
#endif
    initialized = true;
    publish_status(now_ms);
    /* Integration initialization completed, NOT a claim that BOOT is ready. */
    g_stm32_app_status.init_complete = 1;
}

void stm32_app_step(uint32_t now_ms)
{
    if (!initialized) return;
    sf_tick(&control_context, now_ms);
    ++g_stm32_app_status.steps;
    publish_status(now_ms);
}

sf_result_t stm32_app_runtime_seed(uint64_t seed, uint32_t now, sf_result_t *boot_result)
{
    if (!initialized) stm32_app_init(now);
    runtime_mode=true;
    /* Remove RNG only for new, checked material. Never remove transport here.
     * sf_reset keeps the fault mask; set it before reset so a stale RNG fault
     * cannot invalidate the newly installed seed during sf_boot_complete. */
    uint32_t retained=control_context.active_faults & ~(uint32_t)SF_FAULT_RNG;
#if STM32_DEMO_RUNTIME
    /* Startup is session-not-ready, not a fabricated physical TX failure.
     * Retain any real transport/critical fault already observed. */
    sf_set_faults(&control_context,retained | SF_FAULT_GUARD | (seed==0?SF_FAULT_RNG:0u),now);
#else
    sf_set_faults(&control_context,retained | SF_FAULT_TRANSPORT | (seed==0?SF_FAULT_RNG:0u),now);
#endif
    sf_result_t result=sf_reset(&control_context,seed,now);
    g_stm32_app_status.init_result=result;
    sf_result_t boot=sf_boot_complete(&control_context,result==SF_OK,now);
    if (boot_result!=NULL) *boot_result=boot;
    publish_status(now);
    return result;
}

void stm32_app_runtime_tick(uint32_t now, uint32_t additional_faults)
{
    if (!initialized || !runtime_mode) return;
    if (grant_link.initialized) {
        gl_safety_tick(&grant_link,additional_faults);
        g_stm32_grant_status=grant_link.status;
    } else {
#if STM32_DEMO_RUNTIME
        uint32_t unavailable=SF_FAULT_GUARD;
#else
        uint32_t unavailable=SF_FAULT_TRANSPORT;
#endif
        sf_set_faults(&control_context,control_context.active_faults | additional_faults | unavailable,now);
    }
    ++g_stm32_app_status.steps;
    publish_status(now);
}

bool stm32_app_uart_tests_allowed(void)
{
    return initialized && !runtime_mode;
}

bool stm32_app_attach_uart(uart_transport_t *uart)
{
    if (!initialized || !runtime_mode || !gl_init(&grant_link,&control_context,uart)) return false;
    g_stm32_grant_status=grant_link.status;
    publish_status(uart->port.now_ms(uart->port.context));
    return true;
}

bool stm32_app_runtime_uart_step(void)
{
    if (!initialized || !runtime_mode || !grant_link.initialized) return false;
#if STM32_DEMO_RUNTIME
    gl_demo_poll(&grant_link,stm32_runtime_step);
    g_stm32_grant_status=grant_link.status;
    publish_status(grant_link.uart->port.now_ms(grant_link.uart->port.context));
#else
    gl_poll(&grant_link);
    if (work_begin(&grant_link.uart->work,WB_APP_PUBLISH)==WB_ALLOW) {
        g_stm32_grant_status=grant_link.status;
        publish_status(grant_link.uart->port.now_ms(grant_link.uart->port.context));
        (void)work_end(&grant_link.uart->work,WB_APP_PUBLISH);
    }
#endif
    return true;
}

#if STM32_DEMO_RUNTIME
bool stm32_app_demo_ack_input(bool held)
{
    if (!initialized || !runtime_mode || !grant_link.initialized ||
        __get_IPSR()!=0 || __get_PRIMASK()!=0) return false;
#if STM32_M9_RX_CHECKPOINTS
    g_m9_rx_diag.timing_phase=M9_PHASE_LOCAL_ACK;
#endif
    stm32_runtime_step(); /* Actual due Safety/clock faults win over local ACK. */
    bool delivered=gl_demo_ack_input(&grant_link,held);
    g_stm32_grant_status=grant_link.status;
    publish_status(grant_link.uart->port.now_ms(grant_link.uart->port.context));
    return delivered;
}
#endif

#if !STM32_DEMO_RUNTIME
bool stm32_app_runtime_uart_continue(void)
{
    if (!initialized || !runtime_mode || !grant_link.initialized) return false;
    bool closure_post=grant_link.post_pending &&
        (control_context.batch_open || control_context.blocked);
    if ((!grant_link.close_pending && !closure_post) || !ut_idle(grant_link.uart)) return false;
    /* CLOSE keeps precedence inside gl_poll. Pending closure POST also gets
     * the idle window before ADMIN. Recheck idle and fresh health there;
     * an intervening IRQ falls back to normal RX/fault/TX service. */
    return stm32_app_runtime_uart_step();
}
#endif

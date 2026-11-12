#include "stm32_app.h"

static safety_fsm_t control_context;
static bool initialized;
volatile stm32_app_status_t g_stm32_app_status;

static void publish_status(uint32_t now_ms)
{
    g_stm32_app_status.last_tick_ms = now_ms;
    g_stm32_app_status.state = control_context.live.state;
    g_stm32_app_status.reason = control_context.live.reason;
    g_stm32_app_status.active_faults = control_context.active_faults;
    g_stm32_app_status.epoch = control_context.live.grants.epoch;
    g_stm32_app_status.reserved_grants = control_context.live.grants.reserved;
    g_stm32_app_status.armed = control_context.live.commands.have_armed ? 1u : 0u;
    g_stm32_app_status.motor_enabled = control_context.motor.output.enabled ? 1u : 0u;
    g_stm32_app_status.left_setpoint = control_context.motor.output.left;
    g_stm32_app_status.right_setpoint = control_context.motor.output.right;
}

void stm32_app_init(uint32_t now_ms)
{
    initialized = false;
    g_stm32_app_status = (stm32_app_status_t){0};
    g_stm32_app_status.version = 1;
    g_stm32_app_status.control_context_bytes = (uint32_t)sizeof control_context;
    /* Zero is an explicit invalid seed, never a fabricated runtime epoch. */
    g_stm32_app_status.init_result = sf_init(&control_context, 0, now_ms);
    sf_set_faults(&control_context, SF_FAULT_RNG | SF_FAULT_TRANSPORT, now_ms);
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

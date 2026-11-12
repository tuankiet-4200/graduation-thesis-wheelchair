#include "stm32_app.h"
#include <stdio.h>
#include <stdlib.h>

static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x); exit(EXIT_FAILURE); \
} } while (0)

static void safe_hold(void)
{
    CHECK(g_stm32_app_status.version == 2);
    CHECK(g_stm32_app_status.motor_output_inhibited==1 && g_stm32_app_status.decision_motion_permit==0);
    CHECK(g_stm32_app_status.init_complete == 1);
    CHECK(g_stm32_app_status.init_result == SF_NOT_READY);
    CHECK(g_stm32_app_status.state == SF_FAULT_LATCHED);
    CHECK(g_stm32_app_status.reason == SAFE_RNG);
    CHECK(g_stm32_app_status.active_faults == (SF_FAULT_RNG | SF_FAULT_TRANSPORT));
    CHECK(g_stm32_app_status.epoch == 0);
    CHECK(g_stm32_app_status.reserved_grants == 0);
    CHECK(g_stm32_app_status.armed == 0);
    CHECK(g_stm32_app_status.motor_enabled == 0);
    CHECK(g_stm32_app_status.left_setpoint == 0 && g_stm32_app_status.right_setpoint == 0);
    CHECK(g_stm32_app_status.control_context_bytes == sizeof(safety_fsm_t));
}

int main(void)
{
    stm32_app_step(10); /* No implicit initialization or authority. */
    CHECK(g_stm32_app_status.init_complete == 0);
    CHECK(g_stm32_app_status.steps == 0);
    puts("PASS step before explicit init has no effect");

    stm32_app_init(123);
    safe_hold();
    CHECK(g_stm32_app_status.last_tick_ms == 123 && g_stm32_app_status.steps == 0);
    puts("PASS init: FAULT_LATCHED/SAFE_RNG, epoch=0, no grants, mock disabled");

    for (uint32_t i = 0; i < 10000; ++i) {
        stm32_app_step(123 + i);
        safe_hold();
        CHECK(g_stm32_app_status.steps == i + 1);
        CHECK(g_stm32_app_status.last_tick_ms == 123 + i);
    }
    puts("PASS 10000 nonblocking steps never arm or create grants");

    stm32_app_init(UINT32_MAX - 5u);
    for (uint32_t i = 0; i < 20; ++i) {
        stm32_app_step(UINT32_MAX - 5u + i);
        safe_hold();
    }
    CHECK(g_stm32_app_status.steps == 20 && g_stm32_app_status.last_tick_ms == 13);
    puts("PASS tick wrap keeps safe hold");

    stm32_app_step(13); /* Frozen tick is not certified as healthy. */
    safe_hold();
    stm32_app_init(0);
    safe_hold();
    CHECK(g_stm32_app_status.steps == 0 && g_stm32_app_status.last_tick_ms == 0);
    puts("PASS frozen diagnostic tick/reinitialization cannot restore authority");
    printf("RESULT: 5 tests passed, 0 failed, %u checks\n", checks);
    return EXIT_SUCCESS;
}

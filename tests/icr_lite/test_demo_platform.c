/* Final demo macro + actual UART/output gate, peripheral HAL/registers fake. */
#define main retained_platform_main
#include "../icr_motion/test_platform.c"
#undef main
#include "motion_controller.h"
int main(void)
{
    icr_stm32_init(&uart);icr_stm32_step();
    frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,
        .bridge=33,.hand=44,.seq=++seq,.flags=ICR_VALID,.beacon=now});
    tick(40,0,0,0,false);command(0,true);command(1,true);tick(1,0,0,1,true);
    CHECK(g_b2_status.starts==1 && g_icr_stm32.runtime.authorized);
    uint32_t start=g_b2_status.start_ms;
    tick(2999,7,7,1,true);CHECK(g_icr_stm32.runtime.authorized && !g_b2_status.first_valid);
    tick(1,7,7,1,true);
    CHECK(!g_icr_stm32.runtime.authorized && !TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));
    CHECK(g_b2_status.stop_ms-start==30000 && !g_b2_status.faults && !g_icr_stm32.runtime.fault);
    tick(40,0,0,1,true);CHECK(g_b2_status.starts==1 && g_b2_status.motion_state==MOTION_DISABLED);
    command(0,false);tick(25,0,0,0,false);command(0,true);command(2,true);tick(1,0,0,2,true);
    CHECK(g_b2_status.starts==2 && g_icr_stm32.runtime.authorized);
    CHECK(g_b2_status.target_right_millirpm==-30000 && g_b2_status.target_left_millirpm==-30000);
    command(0,false);CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !g_icr_stm32.runtime.authorized);
    tick(30,0,0,0,false);command(0,true);command(4,true);tick(1,0,0,4,true);
    CHECK(g_b2_status.starts==3 && g_b2_status.target_right_millirpm==-30000 && g_b2_status.target_left_millirpm==30000);
    command(0,true);CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !g_icr_stm32.runtime.authorized);
    tick(30,0,0,1,true);CHECK(g_b2_status.starts==3);
    command(0,false);tick(25,0,0,0,false);command(0,true);command(3,true);tick(1,0,0,3,true);
    CHECK(g_b2_status.starts==4 && g_b2_status.target_right_millirpm==30000 && g_b2_status.target_left_millirpm==-30000);
    command(0,false);CHECK(!TIM4->CCR1 && !TIM4->CCR2);
    CHECK(!g_icr_stm32.runtime.fault && !g_b2_status.first_valid);
    printf("PASS final demo actual UART/output profile=%u HAND30/four fresh directions/Neutral/deadman/expiry: %u checks\n",B2_ALLOW_VM,checks);
    return 0;
}

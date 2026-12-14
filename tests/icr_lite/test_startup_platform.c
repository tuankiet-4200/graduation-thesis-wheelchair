/* Real UART owner/output mapping and 88-word snapshot, fake peripherals only. */
#define main retained_platform_main
#include "../icr_motion/test_platform.c"
#undef main
int main(void)
{
    icr_stm32_init(&uart);icr_stm32_step();
    frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
        .session=g_icr_stm32.runtime.session,.seq=++seq,.flags=ICR_VALID,.beacon=now});
    tick(320,0,0,0,false);
    frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,
        .session=g_icr_stm32.runtime.session,.beacon=now,.seq=1,.command=ICR_VOICE});
    CHECK(g_icr_stm32.runtime.selected==ICR_VOICE);
    frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
        .session=g_icr_stm32.runtime.session,.beacon=now,.seq=1,.flags=ICR_V_OPEN});
    CHECK(g_icr_stm32.runtime.state==ICR_READY);
    frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
        .session=g_icr_stm32.runtime.session,.beacon=now,.seq=2,.intent=2,.command=1,.flags=ICR_V_START});
    CHECK(g_icr_stm32.runtime.authorized);
    if(!g_b2_status.starts){now+=10;icr_stm32_step();}
    CHECK(g_b2_status.starts==1 && g_b2_status.duty_right==0);
    uint32_t start=g_b2_status.start_ms;
    for(unsigned i=0;i<2;++i){now+=10;icr_stm32_step();}
    CHECK(g_b2_status.starts==1 && g_b2_status.duty_right==200 && g_b2_status.duty_left==126);
    CHECK(g_b2_status.integral_right_milli==0 && g_b2_status.pi_enabled_mask==3);
    CHECK(!g_b2_status.first_valid && !g_b2_status.faults);
    CHECK(now-start==20);
    if(B2_ALLOW_VM)CHECK(TIM4->CCR1==160 && TIM4->CCR2==100 && (GPIOD->output&GPIO_PIN_2));
    else CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));
    frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});
    CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));
    CHECK(!g_icr_stm32.runtime.authorized);
    g_b2_snapshot_request=1;icr_stm32_step();
    CHECK(g_b2_snapshot.ack==1 && g_b2_snapshot.pi_enabled_mask==0);
    for(unsigned i=0;i<25;++i){now+=10;icr_stm32_step();}
    CHECK(g_b2_status.starts==1 && g_b2_status.duty_right==0);
    printf("PASS startup actual UART/output profile=%u: %u checks; fake HAL only\n",B2_ALLOW_VM,checks);
    return 0;
}

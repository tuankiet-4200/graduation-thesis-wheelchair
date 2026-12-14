#define main retained_platform_main
#define HAL_UART_Transmit_IT fixture_transmit
#include "../icr_motion/test_platform.c"
#undef HAL_UART_Transmit_IT
#undef main
static icr_packet_t reply;
static bool hold_tx;
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *p,uint8_t *data,uint16_t n)
{
    icr_parser_t parser={0};icr_packet_t value={0};
    for(unsigned i=0;i<n;++i)if(icr_parse(&parser,data[i],now,&value)>0 && value.type==ICR_RESULT)reply=value;
    return hold_tx?HAL_OK:fixture_transmit(p,data,n);
}
static void off_check(void)
{CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2 && !g_icr_stm32.runtime.authorized);}
static void voice_request(uint8_t op,uint32_t request,uint32_t active,uint8_t c)
{
    reply=(icr_packet_t){0};
    frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
        .session=g_icr_stm32.runtime.session,.beacon=now,.flags=op,.seq=request,.intent=active,.command=c});
    CHECK(reply.type==ICR_RESULT && reply.seq==request && reply.hand==99);
}
int main(void)
{
    icr_stm32_init(&uart);icr_stm32_step();
    frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
        .session=g_icr_stm32.runtime.session,.seq=++seq,.flags=ICR_VALID,.beacon=now});
    tick(40,0,0,0,false);
    frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=g_icr_stm32.runtime.session,
        .beacon=now,.seq=1,.command=ICR_VOICE});
    CHECK(reply.flags==ICR_R_MODE && reply.command==ICR_VOICE);off_check();
    voice_request(ICR_V_OPEN,1,0,0);CHECK(reply.flags==ICR_R_AUTHORIZED);off_check();
    voice_request(ICR_V_START,2,2,1);CHECK(reply.flags==ICR_R_ACCEPTED);
    now+=10;icr_stm32_step();CHECK(g_b2_status.starts==1);
    CHECK(g_b2_status.drive_permit && g_b2_status.pi_enabled_mask==3);
    for(unsigned i=0;i<10;++i){
        now+=10;TIM2->CNT-=7;TIM3->CNT+=7;
        /* Nonselected HAND packets never renew Voice; KEEP owns freshness. */
        if(i==4 || i==9)voice_request(ICR_V_KEEP,i==4?3u:4u,2,1);
        else command(4,true);
        if(!B2_ALLOW_VM)CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    }
    CHECK(g_b2_status.starts==1 && g_b2_status.pi_enables==2 && g_icr_stm32.runtime.command==1);
    frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});off_check();
    voice_request(ICR_V_KEEP,5,2,1);CHECK(reply.flags==ICR_R_REVOKED);off_check();
    voice_request(ICR_V_STOP,6,0,0);CHECK(reply.flags==ICR_R_STOPPED);off_check();
    tick(40,0,0,0,false);
    frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=g_icr_stm32.runtime.session,
        .beacon=now,.seq=2,.command=ICR_HAND});
    CHECK(reply.flags==ICR_R_MODE && reply.command==ICR_HAND);off_check();
    voice_request(ICR_V_OPEN,7,0,0);CHECK(reply.flags==ICR_R_REJECTED);off_check();
    command(0,false);command(1,true);now+=10;icr_stm32_step();CHECK(g_b2_status.starts==2);
    voice_request(ICR_V_STOP,8,0,0);CHECK(reply.flags==ICR_R_STOPPED);off_check();
    tick(40,0,0,0,false);
    frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=g_icr_stm32.runtime.session,
        .beacon=now,.seq=3,.command=ICR_VOICE});CHECK(reply.flags==ICR_R_MODE);
    hold_tx=true;
    for(unsigned i=0;i<4;++i){now+=10;icr_stm32_step();}
    reply=(icr_packet_t){0};
    frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=101,
        .session=g_icr_stm32.runtime.session,.beacon=now,.seq=1,.flags=ICR_V_OPEN});
    CHECK(reply.type==0); /* Result waits for actual UART ownership. */
    frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});off_check();
    hold_tx=false;HAL_UART_TxCpltCallback(&uart);icr_stm32_step();
    CHECK(reply.type==ICR_RESULT && reply.flags==ICR_R_REVOKED);off_check();
    printf("PASS M9.2 actual UART/output gate profile=%u: %u checks; peripherals fake\n",B2_ALLOW_VM,checks);
    return 0;
}

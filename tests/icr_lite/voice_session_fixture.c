/* Production STM32 UART owner/Motion/Monitor/PI + Bridge publisher. Fake HAL only.
 * Five-ms wire completions model49bytes@115200, not measured hardware latency. */
#define main retained_platform_main
#define HAL_UART_Transmit_IT fixture_unused_transmit
#include "../icr_motion/test_platform.c"
#undef HAL_UART_Transmit_IT
#undef main
#include "voice_b_lite.h"
#include <string.h>
static vbl_t gateway;
static bool bridge_online,uart_online,drop_results,drop_stops,hold_uart,encoder_hold;
static bool tx_pending,bridge_tx_pending;
static uint32_t tx_at,bridge_tx_at,encoder_at;
static uint32_t stm_at,stm_period=1;
static icr_packet_t tx_packet,bridge_tx;
static unsigned initialised;
static icr_packet_t decode(const uint8_t *data,size_t n)
{
    icr_parser_t parser={0};icr_packet_t p={0};
    for(size_t i=0;i<n;++i){int result=icr_parse(&parser,data[i],now,&p);if(i+1==n)CHECK(result==1);}
    return p;
}
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *p,uint8_t *data,uint16_t n)
{
    CHECK(p==&uart && n==ICR_FRAME_SIZE && !tx_pending);
    tx_packet=decode(data,n);tx_at=now+5;tx_pending=true;return HAL_OK;
}
static void deliver_tx(void)
{
    if(!tx_pending || hold_uart || (int32_t)(now-tx_at)<0)return;
    tx_pending=false;HAL_UART_TxCpltCallback(&uart);
    if(!bridge_online || !uart_online || (drop_results && tx_packet.type==ICR_RESULT))return;
    vbl_tick(&gateway,now);
    if(tx_packet.type==ICR_RESULT)vbl_result(&gateway,&tx_packet);
    else vbl_status(&gateway,&tx_packet,now);
}
void vs_tick(uint32_t at)
{
    now=at;deliver_tx();
    if(!encoder_hold && g_icr_stm32.runtime.authorized && g_b2_status.drive_permit && (uint32_t)(now-encoder_at)>=10u){
        uint8_t c=g_icr_stm32.runtime.command;int sign[4][2]={{1,1},{-1,-1},{1,-1},{-1,1}};
        if(c>=1 && c<=4){TIM2->CNT+=(uint32_t)(-sign[c-1][0]*7);TIM3->CNT=(TIM3->CNT+(uint32_t)(sign[c-1][1]*7))&UINT16_MAX;}
        encoder_at=now;
    }
    if(bridge_tx_pending && (int32_t)(now-bridge_tx_at)>=0){
        bridge_tx_pending=false;
        if(uart_online && !(drop_stops && (bridge_tx.type==ICR_STOP ||
                (bridge_tx.type==ICR_VOICE_REQUEST && (bridge_tx.flags==ICR_V_STOP || bridge_tx.flags==ICR_V_CLOSE))))){
            uint8_t bytes[ICR_FRAME_SIZE];size_t length=icr_frame(&bridge_tx,bytes);CHECK(length==ICR_FRAME_SIZE);
            for(size_t i=0;i<length;++i){CHECK(rx!=NULL);*rx=bytes[i];HAL_UART_RxCpltCallback(&uart);}
        }
    }
    if((uint32_t)(now-stm_at)>=stm_period){icr_stm32_step();stm_at=now;}
    if(bridge_online){
        vbl_tick(&gateway,now);
        if(!bridge_tx_pending && vbl_take(&gateway,now,&bridge_tx)){bridge_tx_pending=true;bridge_tx_at=now+5;}
    }
}
static void vs_released_mode_input(void)
{
    static uint32_t input_serial;
    if(g_icr_stm32.runtime.authorized || g_icr_stm32.runtime.fault)return;
    frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=55,
        .session=g_icr_stm32.runtime.session,.seq=++input_serial,.beacon=now,.flags=ICR_INPUT_VALID});
    for(unsigned i=0;i<5;++i)vs_tick(now+1u);
}
void vs_init(uint32_t at)
{
    CHECK(!initialised++);bridge_online=true;uart_online=true;
    now=at-400u;encoder_at=now;icr_stm32_init(&uart);
    vbl_init(&gateway,33);
    for(unsigned i=0;i<400;++i)vs_tick(now+1u);
    CHECK(g_b2_status.feedback_valid && !g_icr_stm32.runtime.fault);
    vs_released_mode_input();CHECK(vbl_mode(&gateway,ICR_VOICE,now));
    for(unsigned i=0;i<80;++i)vs_tick(now+1u);
    CHECK(gateway.mode==ICR_VOICE && !g_icr_stm32.runtime.authorized);
    CHECK(gateway.status.session==g_icr_stm32.runtime.session);
}
size_t vs_receive(const char *raw,size_t n,char *out,size_t cap)
{return bridge_online?vbl_receive(&gateway,raw,n,(vudp_peer_t){123,456},now,out,cap):0;}
size_t vs_poll(char *out,size_t cap)
{vudp_peer_t peer;return bridge_online?vbl_reply(&gateway,&peer,out,cap):0;}
void vs_drop_results(unsigned value){drop_results=value!=0;}
void vs_drop_stops(unsigned value){drop_stops=value!=0;}
void vs_uart(unsigned value){uart_online=value!=0;}
void vs_bridge_reset(void){vbl_init(&gateway,34);bridge_tx_pending=false;}
void vs_bridge_online(unsigned value){bridge_online=value!=0;}
void vs_hold_tx(unsigned value){hold_uart=value!=0;}
void vs_encoder_hold(unsigned value){encoder_hold=value!=0;}
void vs_service_period(unsigned value){CHECK(value>=1 && value<=20);stm_period=value;stm_at=now;}
void vs_hand_stop(void){frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});}
void vs_mode(unsigned mode){vs_released_mode_input();CHECK(vbl_mode(&gateway,(uint8_t)mode,now));}
uint32_t vs_time(void){return now;}
uint32_t vs_authorized(void){return g_icr_stm32.runtime.authorized?1u:0u;}
uint32_t vs_starts(void){return g_b2_status.starts;}
uint32_t vs_fault(void){return g_icr_stm32.runtime.fault;}
uint32_t vs_source(void){return gateway.source_at;}
uint32_t vs_arm(void){return gateway.arm_at;}
uint32_t vs_phase(void){return (uint32_t)gateway.phase;}
uint32_t vs_beacon(void){return g_icr_stm32.runtime.beacon;}
uint32_t vs_stop_time(void){return g_b2_status.stop_ms;}
uint32_t vs_start_time(void){return g_b2_status.start_ms;}
uint32_t vs_output(void){return GPIOD->output&GPIO_PIN_2?1u:0u;}
uint32_t vs_ccr(void){return TIM4->CCR1+TIM4->CCR2;}
uint32_t vs_soft(void){return g_icr_stm32.runtime.comm_soft;}
uint32_t vs_first_fault(void){return g_b2_status.first_valid;}
uint32_t vs_core_starts(void){return g_icr_stm32.runtime.starts;}
uint32_t vs_command(void){return g_icr_stm32.runtime.command;}
uint32_t vs_intent(void){return g_icr_stm32.runtime.intent;}
uint32_t vs_motion_state(void){return g_b2_status.motion_state;}
uint32_t vs_motion_reason(void){return g_b2_status.motion_reason;}
uint32_t vs_drive(void){return g_b2_status.drive_permit;}

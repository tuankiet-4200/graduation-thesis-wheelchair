/* Actual RF4-deployed STM32 source snapshot + common Hand publisher; radio,
 * registers, encoder inputs and HAL are modeled, never physical acceptance. */
#define HAL_UART_Transmit_IT fixture_transmit
#define HAND_V2_PLATFORM_MAIN retained_hand_v2_main
#include "../icr_lite/test_hand_v2_platform.c"
#undef HAND_V2_PLATFORM_MAIN
#undef HAL_UART_Transmit_IT
#include "hand_rf.h"
static icr_packet_t result;
static uint32_t mode_sequence,voice_sequence=100;
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *p,uint8_t *data,uint16_t n)
{
    icr_parser_t parser={0};icr_packet_t decoded;
    for(unsigned i=0;i<n;++i)if(icr_parse(&parser,data[i],now,&decoded)>0&&decoded.type==ICR_RESULT)result=decoded;
    return fixture_transmit(p,data,n);
}
static void outputs_off(void)
{
    stopped();++g_b2_snapshot_request;icr_stm32_step();
    CHECK(g_b2_snapshot.ack==g_b2_snapshot_request&&!g_b2_snapshot.pi_enabled_mask&&!g_b2_snapshot.drive_permit);
    CHECK(!g_icr_stm32.runtime.command&&!g_icr_stm32.runtime.intent&&!g_icr_stm32.runtime.hand_control);
    printf("OFF modeled_ms=%u snapshot=%u auth=%u PI=%u drive=%u STBY=%u CCR=%u/%u\n",now,g_b2_snapshot.tick,g_b2_snapshot.authorized,g_b2_snapshot.pi_enabled_mask,g_b2_snapshot.drive_permit,g_b2_snapshot.stby,g_b2_snapshot.ccr1,g_b2_snapshot.ccr2);
}
static void idle_boot(void)
{
    icr_stm32_init(&uart);icr_hand_init(&hand,44);icr_bridge_init(&bridge,33);
    high=true;gesture=0;advance(350,0,0);CHECK(!g_b2_status.starts&&icr_motion_hw_stationary());
}
static icr_packet_t mode_packet(uint8_t source)
{
    return (icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,
        .session=g_icr_stm32.runtime.session,.seq=++mode_sequence,.beacon=now,.command=source};
}
static void select_mode(uint8_t source,bool accepted)
{
    result=(icr_packet_t){0};uint8_t previous=g_icr_stm32.runtime.selected;
    uint64_t epoch=g_icr_stm32.runtime.session;uint32_t starts=g_icr_stm32.runtime.starts;
    icr_packet_t p=mode_packet(source);frame(p);
    CHECK(result.type==ICR_RESULT&&result.seq==p.seq);
    if(result.flags!=(accepted?ICR_R_MODE:ICR_R_REJECTED))fprintf(stderr,"MODE target%u expected%d got%u now%u stationary%d fault%u state%u\n",source,accepted,result.flags,now,icr_motion_hw_stationary(),g_icr_stm32.runtime.fault,g_icr_stm32.runtime.state);
    CHECK(result.flags==(accepted?ICR_R_MODE:ICR_R_REJECTED));
    CHECK(result.command==(accepted?source:previous)&&g_icr_stm32.runtime.selected==result.command);
    CHECK(g_icr_stm32.runtime.session==epoch+1&&result.session==epoch+1);
    CHECK(!g_icr_stm32.runtime.authorized&&g_icr_stm32.runtime.starts==starts);
    CHECK(!TIM4->CCR1&&!TIM4->CCR2&&!(GPIOD->output&GPIO_PIN_2));
    printf("MODE modeled_ms=%u request=%u target=%u selected=%u outcome=%u state=%u epoch=%llx->%llx STARTS=%u\n",now,p.seq,source,result.command,result.flags,result.state,(unsigned long long)epoch,(unsigned long long)result.session,g_icr_stm32.runtime.starts);
}
static icr_packet_t voice_packet(uint8_t operation,uint32_t active,uint8_t command_value)
{
    return (icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
        .session=g_icr_stm32.runtime.session,.beacon=now,.seq=++voice_sequence,
        .intent=active,.command=command_value,.flags=operation};
}
static icr_packet_t voice_start(void)
{
    result=(icr_packet_t){0};frame(voice_packet(ICR_V_OPEN,0,0));CHECK(result.flags==ICR_R_AUTHORIZED);
    icr_packet_t p=voice_packet(ICR_V_START,voice_sequence+1u,1);frame(p);CHECK(result.flags==ICR_R_ACCEPTED);
    advance(30,0,0);CHECK(g_icr_stm32.runtime.authorized&&g_b2_status.drive_permit);
    return p;
}
static void hand_cache_rejected(icr_packet_t old)
{
    uint32_t n=g_icr_stm32.runtime.starts;old.beacon=now;old.seq+=100;
    frame(old);CHECK(!g_icr_stm32.runtime.authorized&&g_icr_stm32.runtime.starts==n);
}
int main(int argc,char **argv)
{
    CHECK(argc==2);const char *name=argv[1];
    if(!strcmp(name,"hand_to_voice")){
        boot_v2();advance(80,7,7);CHECK(!icr_motion_hw_stationary());
        uint32_t n=g_b2_status.starts;uint64_t epoch=g_icr_stm32.runtime.session;
        icr_packet_t cache={.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
            .session=epoch,.seq=g_icr_stm32.runtime.seq+1,.intent=g_icr_stm32.runtime.intent,
            .beacon=now,.command=1,.flags=7};
        select_mode(ICR_VOICE,false);CHECK(g_icr_stm32.runtime.selected==ICR_HAND);
        outputs_off();advance(300,0,0);CHECK(g_b2_status.starts==n&&!hand.active);hand_cache_rejected(cache);
        /* Refusal is terminal for this request; no implicit mode selection/queue. */
        CHECK(g_icr_stm32.runtime.selected==ICR_HAND);
        select_mode(ICR_VOICE,true);hand_cache_rejected(cache);advance(100,0,0);CHECK(g_b2_status.starts==n);
        (void)voice_start();CHECK(g_b2_status.starts==n+1);
    }else if(!strcmp(name,"voice_to_hand")){
        idle_boot();select_mode(ICR_VOICE,true);icr_packet_t old=voice_start();
        advance(40,7,7);frame(voice_packet(ICR_V_KEEP,old.intent,1));CHECK(result.flags==ICR_R_CONTINUING);
        CHECK(!icr_motion_hw_stationary());uint32_t n=g_b2_status.starts;
        select_mode(ICR_HAND,false);outputs_off();CHECK(g_icr_stm32.runtime.selected==ICR_VOICE);
        old.beacon=now;old.seq=++voice_sequence;frame(old);CHECK(result.flags==ICR_R_REJECTED&&g_b2_status.starts==n);
        advance(500,0,0);select_mode(ICR_HAND,true);
        old.beacon=now;old.session=g_icr_stm32.runtime.session;old.seq=++voice_sequence;frame(old);
        CHECK(result.flags==ICR_R_REJECTED&&!g_icr_stm32.runtime.authorized);
        /* New mode/neutral/resume alone is not fresh manual movement authority. */
        high=false;gesture=1;advance(100,0,0);stopped();CHECK(g_b2_status.starts==n);
        high=true;gesture=0;advance(180,0,0);high=false;advance(40,0,0);
        CHECK(hand.active&&g_icr_stm32.runtime.hand_neutral);gesture=1;advance(60,0,0);
        CHECK(g_b2_status.starts==n+1&&g_icr_stm32.runtime.authorized);
    }else if(!strcmp(name,"voice_stop_hand")){
        boot_v2();advance(80,7,7);uint32_t n=g_b2_status.starts;
        frame(voice_packet(ICR_V_STOP,0,0));CHECK(result.flags==ICR_R_STOPPED);outputs_off();
        advance(300,0,0);gesture=0;advance(100,0,0);gesture=1;advance(100,0,0);
        stopped();CHECK(g_b2_status.starts==n&&!hand.active);
    }else if(!strcmp(name,"hand_stop_voice")){
        idle_boot();select_mode(ICR_VOICE,true);
        /* RF4 still projects binding context in VOICE. Local Neutral press is
         * possible, but central/Bridge wrong-mode gates grant no Hand movement. */
        high=true;gesture=0;advance(100,0,0);
        high=false;advance(40,0,0);CHECK(hand.active&&!g_b2_status.starts);
        icr_packet_t p=voice_start();uint32_t n=g_b2_status.starts;
        ++now;icr_hand_input(&hand,true,true,false,0,now,now);
        CHECK(hand.stop_pending);icr_packet_t stop_packet;
        CHECK(icr_hand_take(&hand,now,now,true,&stop_packet)&&stop_packet.type==ICR_STOP);
        hr_bridge_t rf;hr_bridge_init(&rf,33);hr_bridge_context(&rf,g_icr_stm32.runtime.session);
        hr_packet_t wire_stop={.type=HR_STOP,.session=g_icr_stm32.runtime.session,
            .bridge=33,.hand=44,.challenge=1};uint8_t raw[HR_BYTES];hr_packet_t decoded;
        CHECK(hr_encode(&wire_stop,raw)&&hr_decode(raw,sizeof raw,&decoded)>0);
        CHECK(hr_bridge_receive(&rf,&decoded,now,&stop_packet)==HR_STOP&&stop_packet.source==ICR_HAND);
        frame(stop_packet);outputs_off();
        frame(voice_packet(ICR_V_KEEP,p.intent,1));CHECK(result.flags==ICR_R_REVOKED);
        advance(300,0,0);CHECK(g_b2_status.starts==n);
        frame(voice_packet(ICR_V_START,voice_sequence+1u,1));CHECK(result.flags==ICR_R_REJECTED);
        (void)voice_start();CHECK(g_b2_status.starts==n+1);
    }else if(!strcmp(name,"stale_mode_and_recovery")){
        boot_v2();advance(60,7,7);uint32_t n=g_b2_status.starts;uint64_t epoch=g_icr_stm32.runtime.session;
        icr_packet_t stale=mode_packet(ICR_VOICE);stale.session--;
        result=(icr_packet_t){0};frame(stale);CHECK(result.flags==ICR_R_REJECTED);
        CHECK(g_icr_stm32.runtime.authorized&&g_icr_stm32.runtime.session==epoch); /* no invalid grant/selection */
        select_mode(ICR_VOICE,false);advance(300,0,0);select_mode(ICR_VOICE,true);
        result=(icr_packet_t){0};frame(stale);CHECK(result.flags==ICR_R_REJECTED&&g_b2_status.starts==n);
        frame(voice_packet(ICR_V_OPEN,0,0));CHECK(result.flags==ICR_R_AUTHORIZED);
        advance(201,0,0);stopped();frame(voice_packet(ICR_V_START,voice_sequence+1u,1));
        CHECK(result.flags==ICR_R_REJECTED&&g_b2_status.starts==n);
        (void)voice_start();CHECK(g_b2_status.starts==n+1);
    }else if(!strcmp(name,"hard_uart_recovery")){
        boot_v2();advance(80,7,7);uint32_t n=g_b2_status.starts;
        icr_packet_t old={.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
            .session=g_icr_stm32.runtime.session,.seq=g_icr_stm32.runtime.seq+1,
            .intent=g_icr_stm32.runtime.intent,.beacon=now,.flags=7,.command=1};
        uart.ErrorCode=HAL_UART_ERROR_DMA;HAL_UART_ErrorCallback(&uart);icr_stm32_step();
        CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT);outputs_off();
        advance(350,0,0);CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT&&g_b2_status.starts==n);
        high=true;gesture=0;advance(350,0,0);CHECK(g_icr_stm32.runtime.source_released);
        uint32_t recovered=g_icr_stm32.recoveries;
        k0=GPIO_PIN_RESET;advance(30,0,0);k0=GPIO_PIN_SET;advance(150,0,0);
        CHECK(!g_icr_stm32.runtime.fault&&g_icr_stm32.recoveries==recovered+1);
        CHECK(g_b2_status.starts==n&&!g_icr_stm32.runtime.authorized);hand_cache_rejected(old);
        high=false;gesture=0;advance(40,0,0);CHECK(hand.active&&g_icr_stm32.runtime.hand_neutral);
        gesture=1;advance(60,0,0);CHECK(g_b2_status.starts==n+1&&g_icr_stm32.runtime.authorized);
    }else if(!strcmp(name,"voice_fault_recovery_blocked")||!strcmp(name,"voice_monitor_recovery_blocked")){
        bool monitor_case=!strcmp(name,"voice_monitor_recovery_blocked");
        idle_boot();select_mode(ICR_VOICE,true);icr_packet_t active=voice_start();uint32_t n=g_b2_status.starts;
        if(monitor_case){
            for(unsigned i=0;i<14&&!g_icr_stm32.runtime.fault;++i){
                advance(40,0,0);
                if(!g_icr_stm32.runtime.fault)frame(voice_packet(ICR_V_KEEP,active.intent,1));
            }
        }else {uart.ErrorCode=HAL_UART_ERROR_DMA;HAL_UART_ErrorCallback(&uart);icr_stm32_step();}
        CHECK(g_icr_stm32.runtime.fault==(monitor_case?ICR_MOTION:ICR_TRANSPORT));outputs_off();
        high=true;gesture=0;advance(500,0,0);CHECK(icr_motion_hw_stationary()==!monitor_case);
        CHECK(!g_icr_stm32.runtime.source_released&&!g_icr_stm32.runtime.released);
        uint32_t recovered=g_icr_stm32.recoveries;
#if F01_CANDIDATE
        ++g_b2_snapshot_request;icr_stm32_step();uint32_t first_tick=g_b2_snapshot.first_tick;
        uint32_t fault=g_icr_stm32.runtime.fault;
        CHECK(icr_motion_hw_recovery_stationary(now));
        select_mode(ICR_HAND,true);CHECK(result.state==ICR_FAULT&&g_icr_stm32.runtime.fault==fault);
        /* MODE does not itself qualify the released source or clear anything. */
        CHECK(!g_icr_stm32.runtime.source_released&&g_icr_stm32.recoveries==recovered);
        high=false;gesture=1;advance(100,0,0);k0=GPIO_PIN_RESET;advance(30,0,0);k0=GPIO_PIN_SET;advance(30,0,0);
        CHECK(g_icr_stm32.runtime.fault==fault&&g_icr_stm32.recoveries==recovered);
        high=true;gesture=0;advance(180,0,0);CHECK(g_icr_stm32.runtime.source_released);
        k0=GPIO_PIN_RESET;advance(30,0,0);k0=GPIO_PIN_SET;advance(350,0,0);
        CHECK(!g_icr_stm32.runtime.fault&&g_icr_stm32.recoveries==recovered+1&&g_b2_status.starts==n);
        ++g_b2_snapshot_request;icr_stm32_step();CHECK(g_b2_snapshot.first_tick==first_tick);
        select_mode(ICR_VOICE,true);CHECK(!g_icr_stm32.runtime.authorized);
        (void)voice_start();CHECK(g_b2_status.starts==n+1);
        printf("F-01 CANDIDATE: fault retained through recovery HAND mode; K0/released proof required; fresh Voice authorization only\n");
#else
        select_mode(ICR_HAND,false);CHECK(g_icr_stm32.runtime.selected==ICR_VOICE);
        frame(voice_packet(ICR_V_OPEN,0,0));CHECK(result.flags==ICR_R_FAULT);
        frame(voice_packet(ICR_V_STOP,0,0));CHECK(result.flags==ICR_R_STOPPED);
        advance(100,0,0);k0=GPIO_PIN_RESET;advance(30,0,0);k0=GPIO_PIN_SET;advance(100,0,0);
        CHECK(g_icr_stm32.runtime.fault==(monitor_case?ICR_MOTION:ICR_TRANSPORT)&&g_icr_stm32.recoveries==recovered);
        CHECK(g_b2_status.starts==n&&!g_icr_stm32.runtime.authorized&&!g_icr_stm32.runtime.source_released);
        printf("FAULT modeled_ms=%u selected=%u fault=%u released=%u source_released=%u K0_recoveries_delta=%u STARTS=%u\n",now,g_icr_stm32.runtime.selected,g_icr_stm32.runtime.fault,g_icr_stm32.runtime.released,g_icr_stm32.runtime.source_released,g_icr_stm32.recoveries-recovered,g_b2_status.starts);
        printf("REPRODUCED F-01: safe-off preserved; VOICE fault cannot reach required HAND recovery proof; K0 unchanged\n");
#endif
#if F01_CANDIDATE
    }else if(!strcmp(name,"recovery_physical_gates")){
        idle_boot();select_mode(ICR_VOICE,true);(void)voice_start();
        uart.ErrorCode=HAL_UART_ERROR_DMA;HAL_UART_ErrorCallback(&uart);icr_stm32_step();advance(500,0,0);
        CHECK(icr_motion_hw_recovery_stationary(now));
        GPIOD->ODR|=GPIO_PIN_2;CHECK(!icr_motion_hw_recovery_stationary(now));GPIOD->ODR&=~(uint32_t)GPIO_PIN_2;
        TIM4->CCR1=1;CHECK(!icr_motion_hw_recovery_stationary(now));TIM4->CCR1=0;
        TIM4->CCR2=1;CHECK(!icr_motion_hw_recovery_stationary(now));TIM4->CCR2=0;
        CHECK(!icr_motion_hw_recovery_stationary(now+1000));
        advance(50,7,7);CHECK(!icr_motion_hw_recovery_stationary(now));select_mode(ICR_HAND,false);
        advance(500,0,0);CHECK(icr_motion_hw_recovery_stationary(now));select_mode(ICR_HAND,true);
        CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT&&!g_icr_stm32.runtime.authorized);
#endif
    }else CHECK(0);
#if F01_CANDIDATE
    printf("PASS F-01 UNDEPLOYED candidate transition VM=%u %s %u checks; peripherals/radio modeled\n",B2_ALLOW_VM,name,checks);
#else
    printf("PASS M10 deployed-source transition VM=%u %s %u checks; peripherals/radio modeled\n",B2_ALLOW_VM,name,checks);
#endif
    return 0;
}

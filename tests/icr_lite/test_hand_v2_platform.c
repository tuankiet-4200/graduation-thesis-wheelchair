/* Hand publisher -> actual Bridge codec/core -> real STM32 UART/Motion/Monitor/PI.
 * Only sensor pose, encoder registers, radio and HAL are modeled. */
#define main retained_v1_platform_main
#include "../icr_motion/test_platform.c"
#undef main
#include "motion_controller.h"
#include "icr_motion.h"
#include <string.h>
static icr_hand_t hand;
static icr_bridge_t bridge;
static bool high=true,valid=true,transition=false,link_up=true;
static uint8_t gesture;
static void advance(unsigned ms,int32_t a,int32_t b)
{
    for(unsigned i=0;i<ms;++i){
        ++now;
        if(now%10u==0u){TIM2->CNT+=(uint32_t)(-(int64_t)a);TIM3->CNT=(TIM3->CNT+(uint32_t)b)&UINT16_MAX;}
        icr_stm32_step();
        if(link_up && now%40u==0u){
            icr_runtime_t snapshot=g_icr_stm32.runtime;
            icr_packet_t p=icr_status(&snapshot,now);icr_bridge_status(&bridge,&p,now);
            icr_hand_status(&hand,&bridge.status,now);
        }
        icr_hand_input(&hand,high,valid,transition,gesture,now,now);
        icr_packet_t p;
        if(icr_hand_take(&hand,now,now,valid,&p) && link_up){
            uint8_t raw[ICR_RAW_SIZE];icr_packet_t decoded;
            CHECK(icr_encode(&p,raw) && icr_decode(raw,sizeof raw,&decoded));
            (void)icr_bridge_receive(&bridge,&decoded,now,now);
        }
        if(link_up && icr_bridge_take(&bridge,now,&p))frame(p);
        CHECK(!mask && TIM4->CCR1<=160 && TIM4->CCR2<=160);
        if(!B2_ALLOW_VM)CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));
    }
    /* Production capture requests a fresh diagnostic publication. Its ordinary
     * export clock and acquisition clock have independent10ms phases. */
    ++g_b2_snapshot_request;icr_stm32_step();
    CHECK(g_b2_hand_diag.version==B2_HAND_DIAG_VERSION && g_b2_hand_diag.ack==g_b2_snapshot.ack);
    CHECK(g_b2_hand_diag.tick==g_b2_snapshot.tick && g_b2_hand_diag.control==g_icr_stm32.runtime.hand_control);
}
static void stopped(void)
{CHECK(!g_icr_stm32.runtime.authorized && !TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));}
static void boot_v2(void)
{
    icr_stm32_init(&uart);icr_hand_init(&hand,44);icr_bridge_init(&bridge,33);
    advance(350,0,0);CHECK(g_icr_stm32.runtime.released && !hand.active);
    high=false;advance(40,0,0);CHECK(hand.active && g_icr_stm32.runtime.hand_control);stopped();
    gesture=1;advance(31,0,0);
    if(g_b2_status.starts!=1 || !g_b2_status.drive_permit)
        fprintf(stderr,"START fixture now=%u hactive=%u intent=%u cmd=%u core=%u auth=%u ctrl=%u neutral=%u intent=%u seq=%u bstarts=%u motion=%u stationary=%u fault=%u first=%u\n",now,hand.active,hand.intent,hand.command,g_icr_stm32.runtime.state,g_icr_stm32.runtime.authorized,g_icr_stm32.runtime.hand_control,g_icr_stm32.runtime.hand_neutral,g_icr_stm32.runtime.intent,g_icr_stm32.runtime.seq,g_b2_status.starts,g_b2_status.motion_state,g_b2_status.stationary_ms,g_b2_status.faults,g_b2_status.first_motion_reason);
    CHECK(g_b2_status.starts==1 && g_b2_status.drive_permit);
    advance(300,7,7);CHECK(!g_b2_status.first_valid && g_b2_status.monitor_state==MM_RUNNING);
}
static void neutral_v2(void)
{gesture=0;valid=true;transition=false;advance(1,0,0);stopped();CHECK(hand.active && g_icr_stm32.runtime.hand_control);}
static void fresh_again(void)
{
    high=true;gesture=0;valid=true;transition=false;advance(400,0,0);
    high=false;advance(40,0,0);gesture=1;advance(31,0,0);
    CHECK(g_b2_status.drive_permit && g_icr_stm32.runtime.authorized);
}
#ifndef HAND_V2_PLATFORM_MAIN
#define HAND_V2_PLATFORM_MAIN main
#endif
int HAND_V2_PLATFORM_MAIN(int argc,char **argv)
{
    CHECK(argc==2);const char *s=argv[1];boot_v2();uint32_t n=g_b2_status.starts;
    if(!strcmp(s,"natural")){
        for(uint8_t d=2;d<=4;++d){
            uint64_t epoch=g_icr_stm32.runtime.session;neutral_v2();uint32_t off=now;
            valid=false;transition=true;advance(120,0,0);stopped();
            valid=true;transition=false;gesture=d;advance(20,0,0);
            CHECK(g_b2_status.starts==n && !g_b2_status.drive_permit);
            while(!g_b2_status.drive_permit && (uint32_t)(now-off)<499u)advance(1,0,0);
            CHECK(g_b2_status.starts==++n && g_b2_status.drive_permit);
            CHECK(g_b2_status.start_ms-off>=200 && g_b2_status.start_ms-off<500);
            CHECK(g_icr_stm32.runtime.session==epoch && hand.active && !high);
            const int32_t a=d==2||d==4?-7:7,b=d==2||d==3?-7:7;
            advance(250,a,b);CHECK(!g_b2_status.first_valid);
        }
    }else if(!strcmp(s,"waiting_neutral") || !strcmp(s,"waiting_release")){
        neutral_v2();gesture=2;advance(30,0,0);CHECK(g_b2_status.starts==n && g_icr_stm32.runtime.authorized);
        if(!strcmp(s,"waiting_release")){high=true;advance(1,0,0);stopped();CHECK(!hand.active);}
        else{neutral_v2();advance(300,0,0);stopped();CHECK(hand.active);}
        advance(250,0,0);CHECK(g_b2_status.starts==n && !g_b2_status.first_valid);
    }else if(!strcmp(s,"ambiguous")){
        valid=false;transition=true;advance(1,0,0);stopped();CHECK(hand.active);
        valid=true;transition=false;advance(300,0,0);stopped();CHECK(g_b2_status.starts==n);
        neutral_v2();gesture=2;advance(60,0,0);CHECK(g_b2_status.starts==n+1);
    }else if(!strcmp(s,"direct")){
        uint64_t epoch=g_icr_stm32.runtime.session;
        gesture=2;advance(21,0,0);stopped();CHECK(hand.active && hand.need_neutral && g_icr_stm32.runtime.hand_control);
        gesture=1;advance(350,0,0);stopped();CHECK(g_b2_status.starts==n);
        neutral_v2();gesture=3;advance(60,0,0);
        CHECK(g_b2_status.starts==n+1 && g_icr_stm32.runtime.session==epoch && !high);
    }else if(!strcmp(s,"loss")){
        link_up=false;advance(201,7,7);stopped();CHECK(g_icr_stm32.runtime.comm_soft && !g_icr_stm32.runtime.hand_control);
        CHECK(g_b2_hand_diag.comm_cause==ICR_C_PROOF && g_b2_hand_diag.comm_beacon_age>=ICR_DEADLINE_MS);
        link_up=true;gesture=0;advance(300,0,0);gesture=2;advance(100,0,0);stopped();CHECK(g_b2_status.starts==n);fresh_again();
    }else if(!strcmp(s,"mode") || !strcmp(s,"stop") || !strcmp(s,"reset")){
        if(!strcmp(s,"mode"))frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=g_icr_stm32.runtime.session,.seq=1,.command=ICR_VOICE,.beacon=now});
        else if(!strcmp(s,"stop"))frame((icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE});
        else icr_bridge_init(&bridge,34);
        advance(250,0,0);gesture=0;advance(250,0,0);gesture=1;advance(100,0,0);stopped();CHECK(g_b2_status.starts==n && !hand.active);
    }else if(!strcmp(s,"expiry") || !strcmp(s,"expiry_neutral")){
        uint32_t start_ms=g_b2_status.start_ms;
        if(!strcmp(s,"expiry_neutral")){
            while((uint32_t)(now-start_ms)<29999u)advance(1,7,7);
            ++now;gesture=0;icr_hand_input(&hand,false,true,false,0,now,now);
            icr_packet_t p;CHECK(icr_hand_take(&hand,now,now,true,&p));frame(p);
            CHECK(!g_icr_stm32.runtime.hand_control);
        }else while((uint32_t)(now-start_ms)<30000u)advance(1,7,7);
        stopped();advance(10,0,0); /* Export is independently paced10ms. */
        CHECK(g_b2_status.stop_ms-start_ms==30000 && !g_b2_status.first_valid);
        advance(350,0,0);gesture=0;advance(40,0,0);gesture=2;advance(100,0,0);stopped();CHECK(g_b2_status.starts==n && !hand.active);fresh_again();
    }else if(!strcmp(s,"turn")){
        neutral_v2();gesture=3;advance(350,0,0);CHECK(g_b2_status.starts==n+1);
        unsigned elapsed=0;while(g_b2_status.drive_permit && elapsed++<1500)advance(1,7,-7);
        CHECK(elapsed<1500 && !g_b2_status.first_valid && g_icr_stm32.runtime.hand_control);stopped();
        advance(1100,0,0);CHECK(g_b2_status.starts==n+1 && hand.active && !g_b2_status.first_valid);
        neutral_v2();gesture=4;advance(60,0,0);CHECK(g_b2_status.starts==n+2);
    }else if(!strcmp(s,"monitor")){
        fresh_again();n=g_b2_status.starts;advance(440,0,0);stopped();
        CHECK(g_b2_status.first_valid && g_b2_status.first_origin==B2_MONITOR);
        gesture=0;advance(300,0,0);gesture=1;advance(100,0,0);CHECK(g_b2_status.starts==n && !g_icr_stm32.runtime.hand_control);
    }else if(!strcmp(s,"encoder")){
        TIM2->CNT+=UINT32_C(0x80000000);advance(20,0,0);stopped();CHECK(g_b2_status.first_valid && g_icr_stm32.runtime.fault);
    }else if(!strcmp(s,"settle")){
        neutral_v2();advance(1010,7,7);stopped();
        CHECK(g_b2_status.first_valid && g_b2_status.first_motion_reason==MOTION_REASON_SETTLE_TIMEOUT);
    }else if(!strcmp(s,"waiting_change")){
        neutral_v2();gesture=2;advance(30,0,0);CHECK(g_b2_status.starts==n && g_icr_stm32.runtime.authorized);
        gesture=3;advance(30,0,0);stopped();advance(300,0,0);CHECK(g_b2_status.starts==n);
        neutral_v2();gesture=4;advance(60,0,0);CHECK(g_b2_status.starts==n+1 && g_b2_status.command==4);
    }else if(!strcmp(s,"waiting_loss")){
        neutral_v2();gesture=2;advance(30,0,0);CHECK(g_b2_status.starts==n && g_icr_stm32.runtime.authorized);
        link_up=false;advance(201,0,0);stopped();CHECK(g_b2_status.starts==n);
        link_up=true;gesture=0;advance(300,0,0);gesture=2;advance(100,0,0);stopped();CHECK(g_b2_status.starts==n);
    }else if(!strcmp(s,"service_gap")){
        now+=21;icr_stm32_step();stopped();
        CHECK(g_icr_stm32.runtime.comm_cause==ICR_C_SERVICE && g_icr_stm32.service_gap_max>=21);
        advance(300,0,0);CHECK(!hand.active && g_b2_status.starts==n);
    }else if(!strcmp(s,"waiting_fault")){
        neutral_v2();gesture=2;advance(30,0,0);uart.ErrorCode=16;HAL_UART_ErrorCallback(&uart);icr_stm32_step();stopped();
        advance(300,0,0);CHECK(g_b2_status.starts==n && g_icr_stm32.runtime.fault==ICR_TRANSPORT && !hand.active);
    }else CHECK(0);
    printf("PASS HAND V2 actual UART/output VM=%u %s: %u checks\n",B2_ALLOW_VM,s,checks);return 0;
}

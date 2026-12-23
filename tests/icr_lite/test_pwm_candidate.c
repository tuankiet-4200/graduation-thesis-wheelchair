/* Production PI + actual register backend under retained fake HAL. */
#define main retained_platform_main
#include "../icr_motion/test_platform.c"
#undef main
/* Including the backend exposes its static guard to this focused test. Its
 * normal local `now` shadows only the fake fixture clock in this combined TU. */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wshadow"
#include "../../firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c"
#pragma GCC diagnostic pop
#include <string.h>
int main(int argc,char **argv)
{
    CHECK(argc==2);
    int32_t cap=(int32_t)PI_SPEED_DUTY_CAP;
    CHECK(cap==200 || cap==300 || cap==400 || cap==500);
    for(int sign=-1;sign<=1;sign+=2){
        pi_speed_t pi;pi_speed_config_t c={100,10,PI_SPEED_DUTY_CAP,100};
        CHECK(pi_speed_init(&pi,&c));CHECK(pi_speed_enable(&pi,sign)==PI_ENABLED);
        pi_speed_feedback_t fb={0,1,1};CHECK(pi_speed_update(&pi,(float)(sign*30),&fb,20)==PI_OK);
        CHECK(pi.result.signed_duty_permille==sign*cap);
        pi_speed_stop(&pi);CHECK(pi.result.signed_duty_permille==0);
        c.max_duty_permille=PI_SPEED_DUTY_CAP+1;CHECK(!pi_speed_init(&pi,&c));
    }
    icr_stm32_init(&uart);icr_stm32_step();
    frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
        .session=g_icr_stm32.runtime.session,.seq=++seq,.flags=ICR_VALID,.beacon=now});
    tick(40,0,0,0,false);
    if(!strcmp(argv[1],"assist")){
        frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,
            .session=g_icr_stm32.runtime.session,.beacon=now,.seq=1,.command=ICR_VOICE});
        frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
            .session=g_icr_stm32.runtime.session,.beacon=now,.seq=2,.flags=ICR_V_OPEN});
        frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
            .session=g_icr_stm32.runtime.session,.beacon=now,.seq=3,.flags=ICR_V_START,.intent=3,.command=1});
        for(unsigned i=0;i<45;++i){++now;icr_stm32_step();}
        CHECK(hw.control.startup_assist_a && hw.control.duty[0]==200 && TIM4->CCR1==160);
        frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});
        CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));
        printf("PASS PWM cap%ld assist200 retained checks%u; HOST ONLY\n",(long)cap,checks);return 0;
    }
    command(0,true);
    bool backward=!strcmp(argv[1],"negative");command(backward?2u:1u,true);tick(1,0,0,backward?2u:1u,true);
    CHECK(hw.control.active && g_icr_stm32.runtime.authorized);
    int32_t duty=backward?-cap:cap;
    CHECK(output_apply(NULL,duty,duty));
    CHECK(TIM4->CCR1==TB_PWM_COUNTS*(uint32_t)cap/1000u && TIM4->CCR2==TIM4->CCR1);
    if(!strcmp(argv[1],"overcap"))CHECK(!output_apply(NULL,cap+1,cap));
    else frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});
    CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    printf("PASS PWM cap%ld %s checks%u; HOST FAKE HAL ONLY\n",(long)cap,argv[1],checks);
    return 0;
}

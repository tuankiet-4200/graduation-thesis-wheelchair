#include "motion_bench.h"
/* M7.4-specific adapter; reuse dual_motor init/off unchanged. Mirrors the accepted
 * paired preload boundary without refactoring or relinking existing M7.2 code. */
void m74_output_off(m74_bench_t *b)
{
    dual_motor_disable(b != NULL ? &b->motor : NULL); /* Shared STBY FIRST. */
    if (b != NULL) {
        b->stby=false;b->logical_duty[0]=b->logical_duty[1]=0;
        pi_speed_stop(&b->pi[0]);pi_speed_stop(&b->pi[1]);
    }
}
bool m74_output_arm(m74_bench_t *b)
{
    if(b==NULL){dual_hw_force_safe();return false;}
    if(!b->geometry_gate||(b->directions[0]!=1&&b->directions[0]!=-1)||(b->directions[1]!=1&&b->directions[1]!=-1)||!dual_motor_enable(&b->motor)){
        m74_output_off(b);return false;
    }
    b->stby=false;
    if (M74_ALLOW_VM && b->motor.allow_output) {
        HAL_GPIO_WritePin(GPIOD,b->directions[0]>0?GPIO_PIN_1:GPIO_PIN_0,GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOD,b->directions[1]>0?GPIO_PIN_3:GPIO_PIN_4,GPIO_PIN_SET);
    }
    return true;
}
bool m74_output_apply(m74_bench_t *b,int32_t right,int32_t left)
{
    if (b==NULL) { dual_hw_force_safe();return false; }
    int32_t values[2]={right,left};
    bool ok=b->motor.ready && b->motor.enabled && b->motor.allow_output==(M74_ALLOW_VM!=0) && b->geometry_gate && !b->monitor.output.inhibit && b->authorized && b->motion.output.drive_permit;
    for(unsigned i=0;i<2;++i) {
        int32_t v=values[i];
        ok=ok && v>=-200 && v<=200 && (v==0 || (v>0?1:-1)==b->directions[i]);
    }
    if(!ok) { m74_output_off(b);return false; }
    if(!M74_ALLOW_VM || !b->motor.allow_output) { dual_hw_force_safe();b->stby=false;return true; }
    uint32_t a=(uint32_t)(right<0?-right:right),c=(uint32_t)(left<0?-left:left);
    b->motor.pwm.Instance->CR1|=TIM_CR1_UDIS;
    TIM4->CCR1=(TB_PWM_COUNTS*a)/1000u;TIM4->CCR2=(TB_PWM_COUNTS*c)/1000u;
    b->motor.pwm.Instance->CR1&=~TIM_CR1_UDIS;TIM4->EGR=TIM_EGR_UG;
    if(!b->stby && (TIM4->CCR1 || TIM4->CCR2)) { HAL_GPIO_WritePin(GPIOD,GPIO_PIN_2,GPIO_PIN_SET);b->stby=true; }
    b->motor.running=true;return true;
}

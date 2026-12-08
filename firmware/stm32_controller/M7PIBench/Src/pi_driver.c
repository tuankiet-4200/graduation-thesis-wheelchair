#include "pi_bench.h"
void pi_driver_off(pi_bench_t *b)
{
    dual_motor_disable(b != NULL ? &b->motor : NULL);
    if (b != NULL) b->stby=false;
}
bool pi_driver_arm(pi_bench_t *b)
{
    if (b==NULL || !dual_motor_enable(&b->motor)) return false;
    b->stby=false;
    if (M72_ALLOW_VM && b->motor.allow_output) {
        /* Fixed electrical directions for this entire authorized run, CCRs0. */
        if (b->direction[0]!=0) HAL_GPIO_WritePin(GPIOD,b->direction[0]>0?GPIO_PIN_1:GPIO_PIN_0,GPIO_PIN_SET);
        if (b->direction[1]!=0) HAL_GPIO_WritePin(GPIOD,b->direction[1]>0?GPIO_PIN_3:GPIO_PIN_4,GPIO_PIN_SET);
    }
    return true;
}
bool pi_driver_apply(pi_bench_t *b,int32_t right,int32_t left)
{
    if (b==NULL) { dual_hw_force_safe(); return false; }
    int32_t values[2]={right,left};
    bool ok=b->motor.ready && b->motor.enabled && b->motor.allow_output==(M72_ALLOW_VM!=0);
    for (unsigned i=0;i<2;++i) {
        int32_t v=values[i];
        ok=ok && v>=-200 && v<=200 &&
            (v==0 || (b->direction[i]==1 && v>0) || (b->direction[i]==-1 && v<0));
    }
    if (!ok) { pi_driver_off(b); return false; }
    if (!M72_ALLOW_VM || !b->motor.allow_output) { dual_hw_force_safe(); b->stby=false; return true; }
    uint32_t da=(uint32_t)(right<0?-right:right),db=(uint32_t)(left<0?-left:left);
    /* Vendor HAL enables OC1PE/OC2PE. UDIS prevents a natural timer update
       between the two preload writes; neither channel latches until both exist.
       No direction, lease, timer frequency or logical enable changes here. */
    b->motor.pwm.Instance->CR1 |= TIM_CR1_UDIS;
    TIM4->CCR1=(TB_PWM_COUNTS*da)/1000u; TIM4->CCR2=(TB_PWM_COUNTS*db)/1000u;
    b->motor.pwm.Instance->CR1 &= ~TIM_CR1_UDIS;
    TIM4->EGR=TIM_EGR_UG;
    if (!b->stby && (TIM4->CCR1!=0 || TIM4->CCR2!=0)) {
        HAL_GPIO_WritePin(GPIOD,GPIO_PIN_2,GPIO_PIN_SET); b->stby=true;
    }
    b->motor.running=true; return true;
}

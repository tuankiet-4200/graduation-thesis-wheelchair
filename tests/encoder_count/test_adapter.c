#include "encoder_bench.h"
#include "stm32_encoder.h"
#include "encoder_count.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
GPIO_TypeDef fake_gpiod, fake_gpioa;
TIM_TypeDef fake_tim4, fake_tim2;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock=16000000;
static uint32_t pclk=16000000, fail_pwm, fail_encoder, pwm_calls, enc_calls, checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
void fake_tim2_reset(void) { fake_tim2=(TIM_TypeDef){0}; }
void HAL_GPIO_WritePin(GPIO_TypeDef *port,uint16_t pins,GPIO_PinState value)
{
    CHECK(port==GPIOD);
    CHECK(value==GPIO_PIN_RESET); /* ANY direction/STBY HIGH is a test failure. */
    port->output &= ~(uint32_t)pins;
}
void HAL_GPIO_Init(GPIO_TypeDef *port,const GPIO_InitTypeDef *gpio)
{
    CHECK((GPIOD->output & GPIO_PIN_2)==0 && TIM4->CCR1==0);
    if (port==GPIOA) {
        CHECK(gpio->Pin==(GPIO_PIN_0|GPIO_PIN_1));
        CHECK(gpio->Mode==GPIO_MODE_AF_PP && gpio->Alternate==GPIO_AF1_TIM2);
        CHECK(gpio->Pull==GPIO_PULLUP);
    } else {
        CHECK(port==GPIOD);
        CHECK(gpio->Pull==GPIO_PULLDOWN);
        CHECK(gpio->Mode==GPIO_MODE_OUTPUT_PP || (gpio->Pin==GPIO_PIN_12 && gpio->Mode==GPIO_MODE_AF_PP));
    }
}
uint32_t HAL_RCC_GetPCLK1Freq(void) { return pclk; }
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef *t)
{
    CHECK(t->Instance==TIM4 && t->Init.Prescaler==0 && t->Init.Period==799);
    return ++pwm_calls==fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef *t,const TIM_OC_InitTypeDef *oc,uint32_t ch)
{
    CHECK(t->Instance==TIM4 && ch==TIM_CHANNEL_1 && oc->Pulse==0);
    return ++pwm_calls==fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *t,uint32_t ch)
{
    CHECK(t->Instance==TIM4 && ch==TIM_CHANNEL_1 && TIM4->CCR1==0);
    return ++pwm_calls==fail_pwm ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_Encoder_Init(TIM_HandleTypeDef *t,const TIM_Encoder_InitTypeDef *c)
{
    CHECK(t->Instance==TIM2 && t->Init.Prescaler==0 && t->Init.Period==UINT32_MAX);
    CHECK(t->Init.CounterMode==TIM_COUNTERMODE_UP && t->Init.ClockDivision==TIM_CLOCKDIVISION_DIV1);
    CHECK(c->EncoderMode==TIM_ENCODERMODE_TI12);
    CHECK(c->IC1Polarity==TIM_ICPOLARITY_RISING && c->IC2Polarity==TIM_ICPOLARITY_RISING);
    CHECK(c->IC1Selection==TIM_ICSELECTION_DIRECTTI && c->IC2Selection==TIM_ICSELECTION_DIRECTTI);
    CHECK(c->IC1Prescaler==TIM_ICPSC_DIV1 && c->IC2Prescaler==TIM_ICPSC_DIV1);
    CHECK(c->IC1Filter==0 && c->IC2Filter==0);
    return ++enc_calls==fail_encoder ? HAL_ERROR : HAL_OK;
}
HAL_StatusTypeDef HAL_TIM_Encoder_Start(TIM_HandleTypeDef *t,uint32_t ch)
{
    CHECK(t->Instance==TIM2 && ch==TIM_CHANNEL_ALL);
    return ++enc_calls==fail_encoder ? HAL_ERROR : HAL_OK;
}
static void reset_hal(void)
{
    fake_gpiod.output=0;fake_gpioa.output=0;fake_rcc.CFGR=0;
    fake_tim2=(TIM_TypeDef){0};fake_tim4=(TIM_TypeDef){0};
    SystemCoreClock=pclk=16000000;
    fail_pwm=fail_encoder=pwm_calls=enc_calls=0;
}
static void safe(void)
{
    CHECK((GPIOD->output & (GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_2|GPIO_PIN_3|GPIO_PIN_4|GPIO_PIN_13))==0);
    CHECK(TIM4->CCR1==0 && TIM4->CCR2==0);
}
int main(void)
{
    stm32_encoder_t e;uint32_t raw=0;
    reset_hal();encoder_bench_fatal(0);safe();
    CHECK(g_m6_encoder_status.version==0x00060201 && g_m6_encoder_status.error==EB_PLATFORM_ERROR);
    CHECK(stm32_encoder_init(NULL)==SE_ARGUMENT);
    CHECK(!stm32_encoder_read(NULL,&raw));
    reset_hal();CHECK(stm32_encoder_init(&e)==SE_OK);
    CHECK(!stm32_encoder_read(&e,NULL));
    TIM2->CNT=123;CHECK(stm32_encoder_read(&e,&raw) && raw==123);
    for (uint32_t i=0;i<3;++i) {
        reset_hal();
        if(i==0)SystemCoreClock=96000000;
        if(i==1)pclk=8000000;
        if(i==2)RCC->CFGR=4u<<10;
        CHECK(stm32_encoder_init(&e)==SE_CLOCK && !e.ready && enc_calls==0);
    }
    reset_hal();CHECK(encoder_bench_init(0));safe();
    CHECK(g_m6_encoder_status.version==0x00060201 && g_m6_encoder_status.init_state==EB_READY);
    CHECK(g_m6_encoder_status.position_valid==1 && g_m6_encoder_status.position_count==0);
    TIM2->CNT=7;
    /* Even before the next sample, accidental nonzero motor outputs are killed. */
    GPIOD->output=0x201Fu;TIM4->CCR1=TIM4->CCR2=160;
    encoder_bench_step(9);safe();CHECK(g_m6_encoder_status.sample_count==0);
    encoder_bench_step(10);safe();
    CHECK(g_m6_encoder_status.raw_count==7 && g_m6_encoder_status.delta_count==7 && g_m6_encoder_status.position_count==7);
    CHECK(g_m6_encoder_status.sample_count==1 && g_m6_encoder_status.tick_ms==10);
    TIM2->CNT=2;encoder_bench_step(20);
    CHECK(g_m6_encoder_status.delta_count==-5 && g_m6_encoder_status.position_count==2);
    g_m6_encoder_snapshot_request=17;encoder_bench_step(21);
    encoder_bench_status_t frozen=g_m6_encoder_snapshot;
    CHECK(frozen.snapshot_id==17 && frozen.position_count==2 && (frozen.publish_seq&1u)==0);
    TIM2->CNT=12;encoder_bench_step(30);
    CHECK(g_m6_encoder_status.position_count==12 && g_m6_encoder_snapshot.position_count==2);
    CHECK(g_m6_encoder_snapshot.publish_seq==frozen.publish_seq);
    encoder_bench_step(31);CHECK(g_m6_encoder_snapshot.publish_seq==frozen.publish_seq);
    g_m6_encoder_snapshot_request=18;encoder_bench_step(32);
    CHECK(g_m6_encoder_snapshot.snapshot_id==18 && g_m6_encoder_snapshot.position_count==12);
    encoder_bench_step(140);safe();
    CHECK(g_m6_encoder_status.error==EB_SAMPLE_GAP && g_m6_encoder_status.position_valid==0);
    TIM2->CNT=13;encoder_bench_step(150);
    CHECK(g_m6_encoder_status.position_count==12 && g_m6_encoder_status.delta_count==0);
    CHECK(g_m6_encoder_status.raw_count==13 && g_m6_encoder_status.error==EB_SAMPLE_GAP);
    CHECK(encoder_bench_init(UINT32_MAX-5u));
    CHECK(g_m6_encoder_snapshot_request==0 && g_m6_encoder_snapshot.snapshot_id==0);
    TIM2->CNT=1;encoder_bench_step(4);
    CHECK(g_m6_encoder_status.tick_ms==4 && g_m6_encoder_status.delta_count==1);
    CHECK(encoder_bench_init(0));TIM2->CNT=UINT32_MAX-1u;encoder_bench_step(10);
    CHECK(g_m6_encoder_status.delta_count==-2);
    TIM2->CNT=1;encoder_bench_step(20);CHECK(g_m6_encoder_status.delta_count==3);
    CHECK(encoder_bench_init(0));TIM2->CNT=0x80000000u;encoder_bench_step(10);
    CHECK(g_m6_encoder_status.error==EC_HALF_RANGE && g_m6_encoder_status.position_valid==0);
    CHECK(encoder_bench_init(0));TIM2->CNT=1;encoder_bench_step(100);
    CHECK(g_m6_encoder_status.error==0 && g_m6_encoder_status.sample_gap_ms==100);
    encoder_bench_fatal(101);safe();
    CHECK(g_m6_encoder_status.error==EB_PLATFORM_ERROR && g_m6_encoder_status.init_state==EB_INIT_FAILED);
    for (uint32_t fail=1;fail<=2;++fail) {
        reset_hal();fail_encoder=fail;CHECK(!encoder_bench_init(0));safe();
        CHECK(g_m6_encoder_status.error==(EB_HW_ERROR | (fail==1 ? SE_INIT : SE_START)));
        CHECK(g_m6_encoder_status.init_state==EB_INIT_FAILED && g_m6_encoder_status.position_valid==0);
        encoder_bench_step(10);safe();CHECK(g_m6_encoder_status.sample_count==1);
    }
    for (uint32_t fail=1;fail<=3;++fail) {
        reset_hal();fail_pwm=fail;CHECK(!encoder_bench_init(0));safe();
        CHECK(g_m6_encoder_status.error==EB_MOTOR_INIT && enc_calls==0);
    }
    CHECK(offsetof(encoder_bench_status_t,error)==36 && sizeof(encoder_bench_status_t)==56);
    puts("PASS TIM2 x4 init, PULLUP/filter0, failures, 10 ms polling/tick wrap, gap/half latch, frozen SWD snapshot, VM-OFF outputs");
    printf("RESULT: encoder adapter/app PASS, %u checks (HAL/time mocked, NOT hardware)\n",checks);
    return 0;
}

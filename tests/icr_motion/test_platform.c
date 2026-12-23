/* Actual UART owner + B2 adapter + drivers/estimators/PI/Motion/Monitor;
 * only peripheral registers and HAL are fake. Not hardware acceptance. */
#include "icr_motion_hw.h"
#include "pi_speed.h"
#include "dual_hw.h"
#include <stdio.h>
#include <stdlib.h>
GPIO_TypeDef fake_gpiod,fake_gpioa,fake_gpioe;
TIM_TypeDef fake_tim4,fake_tim2,fake_tim3;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock=16000000;
RNG_HandleTypeDef hrng;
static UART_HandleTypeDef uart;
static uint32_t now,mask,checks,seq,pwm_calls,encoder_calls,releases;
static uint32_t clock_phase,clock_countdown,last_command;
static uint8_t *rx;
static bool inject_error;
static bool uart_abort_fail,uart_rearm_fail,uart_irq_disabled;
static unsigned uart_abort_calls,uart_clear_calls,uart_arm_calls;
static GPIO_PinState k0=GPIO_PIN_SET;
#define CHECK(x) do { ++checks;if(!(x)) { fprintf(stderr,"FAIL platform line%d:%s\n",__LINE__,#x);exit(1); } } while(0)
void fake_tim2_reset(void) { fake_tim2=(TIM_TypeDef){0}; }
void fake_tim3_reset(void) { fake_tim3=(TIM_TypeDef){0}; }
uint32_t HAL_RCC_GetPCLK1Freq(void) { return SystemCoreClock; }
uint32_t __get_PRIMASK(void) { return mask; }
void __disable_irq(void) { mask=1; }
void __set_PRIMASK(uint32_t m) { mask=m; }
uint32_t HAL_GetTick(void)
{
    /* Model one real SysTick boundary at each possible unmasked clock read. */
    if(clock_countdown && !mask && --clock_countdown==0) ++now;
    if(inject_error && !mask) { inject_error=false;HAL_UART_ErrorCallback(&uart); }
    return now;
}
void HAL_GPIO_WritePin(GPIO_TypeDef *p,uint16_t pins,GPIO_PinState state)
{
    CHECK(p==GPIOD);
    if(state==GPIO_PIN_SET) {
        CHECK(B2_ALLOW_VM==1);
        if(pins&GPIO_PIN_2) { CHECK(mask==1);CHECK(TIM4->CCR1<=TB_PWM_COUNTS*PI_SPEED_DUTY_CAP/1000u && TIM4->CCR2<=TB_PWM_COUNTS*PI_SPEED_DUTY_CAP/1000u);++releases; }
        else CHECK(!(p->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
        p->output|=pins;
    } else p->output&=~(uint32_t)pins;
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef *p,uint16_t pin)
{ CHECK(p==GPIOE && pin==GPIO_PIN_4);return k0; }
void HAL_GPIO_Init(GPIO_TypeDef *p,const GPIO_InitTypeDef *g)
{
    CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    if(p==GPIOA) CHECK(g->Alternate==GPIO_AF1_TIM2 || g->Alternate==GPIO_AF2_TIM3);
}
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef *t)
{ CHECK(t->Instance==TIM4 && t->Init.Period==799 && t->Init.Prescaler==0);++pwm_calls;return HAL_OK; }
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef *t,const TIM_OC_InitTypeDef *o,uint32_t ch)
{ CHECK(t->Instance==TIM4 && o->Pulse==0 && (ch==TIM_CHANNEL_1 || ch==TIM_CHANNEL_2));return HAL_OK; }
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *t,uint32_t ch)
{ CHECK(t->Instance==TIM4 && !TIM4->CCR1 && !TIM4->CCR2);CHECK(ch==TIM_CHANNEL_1 || ch==TIM_CHANNEL_2);return HAL_OK; }
HAL_StatusTypeDef HAL_TIM_Encoder_Init(TIM_HandleTypeDef *t,const TIM_Encoder_InitTypeDef *c)
{ CHECK((t->Instance==TIM2 && t->Init.Period==UINT32_MAX) || (t->Instance==TIM3 && t->Init.Period==UINT16_MAX));CHECK(c->EncoderMode==TIM_ENCODERMODE_TI12);++encoder_calls;return HAL_OK; }
HAL_StatusTypeDef HAL_TIM_Encoder_Start(TIM_HandleTypeDef *t,uint32_t ch)
{ CHECK((t->Instance==TIM2 || t->Instance==TIM3) && ch==TIM_CHANNEL_ALL);return HAL_OK; }
void HAL_NVIC_DisableIRQ(unsigned irq) { CHECK(irq==USART2_IRQn);uart_irq_disabled=true; }
void HAL_NVIC_EnableIRQ(unsigned irq) { CHECK(irq==USART2_IRQn);uart_irq_disabled=false; }
void MX_RNG_Init(void) {}
HAL_StatusTypeDef HAL_RNG_GenerateRandomNumber(RNG_HandleTypeDef *p,uint32_t *v)
{ (void)p;*v=1234;return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *p,uint8_t *v,uint16_t n)
{ CHECK(p==&uart && n==1);++uart_arm_calls;if(uart_rearm_fail)return HAL_ERROR;p->ErrorCode=HAL_UART_ERROR_NONE;rx=v;return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *p,uint8_t *v,uint16_t n)
{ CHECK(p==&uart && v[0]==0 && n==ICR_FRAME_SIZE);HAL_UART_TxCpltCallback(p);return HAL_OK; }
HAL_StatusTypeDef HAL_UART_AbortReceive(UART_HandleTypeDef *p)
{ CHECK(p==&uart && uart_irq_disabled);CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);++uart_abort_calls;return uart_abort_fail?HAL_ERROR:HAL_OK; }
void fake_uart_clear_errors(UART_HandleTypeDef *p)
{ CHECK(p==&uart && uart_irq_disabled && uart_abort_calls>uart_clear_calls);CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);++uart_clear_calls; }
static void frame(icr_packet_t p)
{
    uint8_t wire[ICR_FRAME_SIZE];size_t n=icr_frame(&p,wire);CHECK(n==sizeof wire);
    for(size_t i=0;i<n;++i) { CHECK(rx && !mask);*rx=wire[i];HAL_UART_RxCpltCallback(&uart); }
    icr_stm32_step();
}
static void command(uint8_t c,bool active)
{
    last_command=now;
    icr_runtime_t r=g_icr_stm32.runtime;
    frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=r.bridge,.hand=r.hand,.session=r.session,
        .seq=++seq,.intent=active?1u:0u,.beacon=now,.flags=(uint8_t)(active?7:1),.command=c});
}
static void tick(unsigned count,int32_t a,int32_t b,uint8_t c,bool enabled)
{
    for(unsigned i=0;i<count;++i) {
        clock_countdown=clock_phase;
        now+=10;TIM2->CNT+=(uint32_t)(-(int64_t)a);TIM3->CNT=(TIM3->CNT+(uint32_t)b)&UINT16_MAX;
        if(now-last_command>=20u) command(c,enabled);else icr_stm32_step();
        CHECK(!mask && TIM4->CCR1<=TB_PWM_COUNTS*PI_SPEED_DUTY_CAP/1000u && TIM4->CCR2<=TB_PWM_COUNTS*PI_SPEED_DUTY_CAP/1000u);
        if(!B2_ALLOW_VM) CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    }
}
int main(int argc,char **argv)
{
    if(argc==2) { clock_phase=(uint32_t)strtoul(argv[1],NULL,10);CHECK(clock_phase>0 && clock_phase<=300); }
    icr_stm32_init(&uart);icr_stm32_step();CHECK(pwm_calls==1 && encoder_calls==2);
    CHECK(!(GPIOD->output&GPIO_PIN_2));
    frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33});
    frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,.bridge=33,.hand=44});
    tick(40,0,0,0,false);CHECK(g_b2_status.initialized && g_b2_status.feedback_valid);
    CHECK(g_b2_status.version==B2_SNAPSHOT_VERSION && !g_b2_status.first_valid);
    command(0,true);command(1,true);tick(1,0,0,1,true);
    CHECK(g_b2_status.starts==1 && g_b2_status.drive_permit);
    uint32_t start=g_b2_status.start_ms,monitor=g_b2_status.monitor_start_ms;
    tick(25,5,5,1,true);CHECK(!g_b2_status.faults && g_b2_status.refreshes>8);
    CHECK(g_b2_status.start_ms==start && g_b2_status.monitor_start_ms==monitor && g_b2_status.pi_enables==2);
    CHECK(g_b2_status.target_right_millirpm==30000 && g_b2_status.target_left_millirpm==30000);
    CHECK(g_b2_status.electrical_a<0 && g_b2_status.electrical_b>0);
    if(B2_ALLOW_VM) CHECK(releases>0 && (GPIOD->output&GPIO_PIN_2));
    /* Diagnostic request freezes data without halting/control effects. */
    g_b2_snapshot_request=1;icr_stm32_step();CHECK(g_b2_snapshot.ack==1);uint32_t frozen=g_b2_snapshot.tick;
    tick(3,5,5,1,true);CHECK(g_b2_snapshot.tick==frozen);
    /* Immediate change restriction happens at decode, not next10ms feedback slot. */
    command(2,true);CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    tick(40,0,0,2,true);CHECK(g_b2_status.starts==2 && g_b2_status.changes==1);
    CHECK(g_b2_status.target_right_millirpm==-30000 && g_b2_status.target_left_millirpm==-30000);
    tick(10,-5,-5,2,true);
    frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});
    CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2 && !g_icr_stm32.runtime.authorized);
    tick(45,0,0,0,false);uint32_t generation=g_b2_status.generation;
    CHECK(g_b2_status.starts==2 && g_b2_status.pi_enabled_mask==0);
    command(0,true);command(1,true);tick(1,0,0,1,true);tick(15,5,5,1,true);
    inject_error=true;icr_stm32_step();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT);
    CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    g_b2_snapshot_request=2;icr_stm32_step();CHECK(g_b2_snapshot.ack==2);
    CHECK(!g_b2_snapshot.authorized && !g_b2_snapshot.pi_enabled_mask && g_b2_snapshot.output_inhibited);
    CHECK(g_b2_snapshot.generation==generation+1);
    icr_stm32_fatal();CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
    printf("PASS B2 actual UART/platform VM=%d: %u checks; fake HAL only\n",B2_ALLOW_VM,checks);return 0;
}

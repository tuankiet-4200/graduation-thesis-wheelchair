/* Production UART/obstacle/HAL adapter/B2/PWM boundaries; only peripherals modeled. */
#define main original_platform_main
#define HAL_GPIO_WritePin motor_gpio_write
#define HAL_NVIC_EnableIRQ uart_enable
#define HAL_NVIC_DisableIRQ uart_disable
#define HAL_UART_Transmit_IT fixture_transmit
#include "../icr_motion/test_platform.c"
#undef HAL_GPIO_WritePin
#undef HAL_NVIC_EnableIRQ
#undef HAL_NVIC_DisableIRQ
#undef HAL_UART_Transmit_IT
#undef main
#include "obstacle_hw.h"
#include <string.h>
GPIO_TypeDef fake_gpiob,fake_gpioc;
I2C_TypeDef fake_i2c;
static uint8_t address[2]={0x29,0x29},page[2],status[2]={11,11};
static uint16_t distance[2]={90,500};
static bool unavailable[2],no_callback;
static unsigned transactions;
static icr_packet_t reply;
static I2C_HandleTypeDef *handle;
void HAL_GPIO_WritePin(GPIO_TypeDef *p,uint16_t pins,GPIO_PinState value)
{
    if(p!=GPIOC){motor_gpio_write(p,pins,value);return;}
    for(unsigned i=0;i<2;++i)if(pins&(i?GPIO_PIN_5:GPIO_PIN_4)){
        if(value==GPIO_PIN_SET)p->output|=i?GPIO_PIN_5:GPIO_PIN_4;
        else {p->output&=~(uint32_t)(i?GPIO_PIN_5:GPIO_PIN_4);address[i]=0x29;page[i]=0;}
    }
}
void HAL_NVIC_EnableIRQ(unsigned irq){if(irq==USART2_IRQn)uart_enable(irq);else CHECK(irq==I2C1_EV_IRQn||irq==I2C1_ER_IRQn);}
void HAL_NVIC_DisableIRQ(unsigned irq){if(irq==USART2_IRQn)uart_disable(irq);else CHECK(irq==I2C1_EV_IRQn||irq==I2C1_ER_IRQn);}
void HAL_NVIC_ClearPendingIRQ(unsigned irq){CHECK(irq==I2C1_EV_IRQn||irq==I2C1_ER_IRQn);}
void HAL_NVIC_SetPriority(unsigned irq,unsigned priority,unsigned sub){CHECK((irq==I2C1_EV_IRQn||irq==I2C1_ER_IRQn)&&priority==7&&sub==0);}
HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef *h){CHECK(h->Instance==I2C1&&h->Init.ClockSpeed==100000);handle=h;return HAL_OK;}
HAL_StatusTypeDef HAL_I2C_DeInit(I2C_HandleTypeDef *h){CHECK(h==handle);
    return HAL_OK;}
static int sensor(uint16_t shifted)
{
    int side=-1;
    for(unsigned i=0;i<2;++i)if((GPIOC->output&(i?GPIO_PIN_5:GPIO_PIN_4))&&!unavailable[i]&&shifted==(uint16_t)(address[i]<<1)){
        CHECK(side<0);side=(int)i;
    }return side;
}
HAL_StatusTypeDef HAL_I2C_Mem_Read_IT(I2C_HandleTypeDef *h,uint16_t addr,uint16_t reg,uint16_t mode,uint8_t *d,uint16_t n)
{
    CHECK(h==handle&&mode==1&&n<=12);++transactions;int side=sensor(addr);
    if(side<0)return HAL_ERROR;
    memset(d,0,n);
    if(reg==0xC0)d[0]=0xEE;
    if(reg==0xC2)d[0]=0x10;
    if(reg==0x91)d[0]=(uint8_t)(0x44+side);
    if(reg==0x83||reg==0x13)d[0]=7;
    if(reg==0x92)d[0]=0x85;
    if(reg==0xB0)memset(d,0xFF,n);
    if(reg==0x14){d[0]=(uint8_t)(status[side]<<3);d[10]=(uint8_t)(distance[side]>>8);d[11]=(uint8_t)distance[side];}
    if(!no_callback)HAL_I2C_MemRxCpltCallback(h);
    return HAL_OK;
}
HAL_StatusTypeDef HAL_I2C_Mem_Write_IT(I2C_HandleTypeDef *h,uint16_t addr,uint16_t reg,uint16_t mode,uint8_t *d,uint16_t n)
{
    CHECK(h==handle&&mode==1&&n<=12);++transactions;int side=sensor(addr);
    if(side<0)return HAL_ERROR;
    if(reg==0xFF)page[side]=d[0];
    if(reg==0x8A&&page[side]==0)address[side]=d[0];
    if(!no_callback)HAL_I2C_MemTxCpltCallback(h);
    return HAL_OK;
}
void HAL_I2C_EV_IRQHandler(I2C_HandleTypeDef *h){CHECK(!(h->Instance->CR1&I2C_CR1_STOP));HAL_I2C_MemRxCpltCallback(h);}
void HAL_I2C_ER_IRQHandler(I2C_HandleTypeDef *h){HAL_I2C_ErrorCallback(h);}
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *p,uint8_t *d,uint16_t n)
{
    icr_parser_t parser={0};icr_packet_t value;
    for(unsigned i=0;i<n;++i)if(icr_parse(&parser,d[i],now,&value)>0&&value.type==ICR_RESULT)reply=value;
    return fixture_transmit(p,d,n);
}
static void advance(unsigned ms,int32_t counts)
{
    for(unsigned n=0;n<ms;++n){
        ++now;
    if(now%10==0){TIM2->CNT-=(uint32_t)counts;TIM3->CNT=(TIM3->CNT+(uint32_t)counts)&UINT16_MAX;}
        icr_stm32_step();CHECK(!mask&&TIM4->CCR1<=160&&TIM4->CCR2<=160);
        if(!B2_ALLOW_VM)CHECK(!TIM4->CCR1&&!TIM4->CCR2&&!(GPIOD->output&GPIO_PIN_2));
    }
}
static void request(uint8_t op,uint32_t n,uint32_t active,uint8_t command_value)
{
    reply=(icr_packet_t){0};frame((icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.session=g_icr_stm32.runtime.session,
        .bridge=33,.hand=99,.seq=n,.intent=active,.beacon=now,.command=command_value,.flags=op});
    CHECK(reply.type==ICR_RESULT);
}
int main(int argc,char **argv)
{
    CHECK(argc==2);bool front=strcmp(argv[1],"front")==0;
    if(!front){distance[0]=500;distance[1]=90;}
    icr_stm32_init(&uart);advance(1800,0);
    CHECK(g_obstacle_status.valid[0]&&g_obstacle_status.valid[1]&&!g_obstacle_status.warning_mask);
    CHECK(g_obstacle_status.inhibit_mask==(front?1u:2u));CHECK(transactions>200);
    frame((icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=g_icr_stm32.runtime.session,.beacon=now,.seq=1,.command=ICR_VOICE});
    CHECK(reply.flags==ICR_R_MODE);
    request(ICR_V_OPEN,1,0,0);CHECK(reply.flags==ICR_R_AUTHORIZED);
    request(ICR_V_START,2,2,front?1u:2u);CHECK(reply.flags==ICR_R_REJECTED);advance(20,0);
    CHECK(g_icr_stm32.runtime.starts==0&&g_b2_status.starts==0&&!g_b2_status.stby);
    request(ICR_V_OPEN,3,0,0);CHECK(reply.flags==ICR_R_AUTHORIZED);
    uint8_t allowed=front?2u:1u;request(ICR_V_START,4,4,allowed);CHECK(reply.flags==ICR_R_ACCEPTED);advance(10,0);
    CHECK(g_b2_status.starts==1&&g_b2_status.drive_permit);
    CHECK(!icr_stm32_obstacle_reinitialize());
    for(unsigned i=0;i<3;++i){advance(40,front?-5:5);request(ICR_V_KEEP,5u+i,4,allowed);CHECK(reply.flags==ICR_R_CONTINUING);}
    if(B2_ALLOW_VM)CHECK(g_b2_status.stby);
    distance[front?1:0]=90;
    for(unsigned i=0;i<10&&g_icr_stm32.runtime.authorized;++i){advance(40,front?-5:5);request(ICR_V_KEEP,8u+i,4,allowed);}
    CHECK(!g_icr_stm32.runtime.authorized&&!g_b2_status.stby&&!TIM4->CCR1&&!TIM4->CCR2&&!g_b2_status.pi_enabled_mask);
    CHECK(reply.flags==ICR_R_REVOKED&&g_b2_status.starts==1&&!g_b2_status.faults);
    advance(400,0);distance[0]=distance[1]=500;advance(500,0);
    CHECK(g_b2_status.starts==1&&!g_icr_stm32.runtime.authorized&&g_obstacle_status.inhibit_mask==0);
    unavailable[0]=true;advance(400,0);CHECK(g_obstacle_status.warning_mask&1u);CHECK(!g_obstacle_status.valid[0]&&g_obstacle_status.valid[1]);
    unavailable[1]=true;advance(400,0);CHECK(g_obstacle_status.warning_mask==3&&g_obstacle_status.inhibit_mask==0);
    unavailable[0]=unavailable[1]=false;advance(500,0);CHECK(g_obstacle_status.warning_mask==0&&!g_icr_stm32.runtime.authorized);
    uint32_t prior_id=g_obstacle_status.sample_id[0];
    CHECK(icr_stm32_obstacle_reinitialize());advance(1600,0);
    CHECK(g_obstacle_status.valid[0]&&g_obstacle_status.valid[1]&&g_obstacle_status.sample_id[0]>prior_id);
    CHECK(!g_icr_stm32.runtime.authorized&&g_b2_status.starts==1);
    extern void I2C1_EV_IRQHandler(void);
    handle->State=HAL_I2C_STATE_BUSY_RX;handle->XferCount=1;I2C1->SR1=I2C_SR1_RXNE;I2C1->CR1=I2C_CR1_STOP;
    I2C1_EV_IRQHandler(); /* Must defer, never call modeled blocking HAL branch. */
    I2C1->CR1=0;advance(50,0);CHECK(!g_b2_status.stby&&g_b2_status.starts==1);
    printf("PASS obstacle actual UART/HAL-adapter/output profile%d %s %u checks; modeled peripherals\n",B2_ALLOW_VM,argv[1],checks);return 0;
}

#include "icr_stm32.h"
#include "momentary_button.h"
static UART_HandleTypeDef *port;
extern RNG_HandleTypeDef hrng;
extern void MX_RNG_Init(void);
static icr_runtime_t runtime;
static icr_parser_t parser;
static momentary_button_t recovery;
/* ISR producer, main consumer; every main access is protected by PRIMASK.
 * ISR only publishes transport data/error, never command or safety state. */
typedef struct { uint32_t at;uint8_t byte; } rx_entry_t;
static rx_entry_t ring[256];
static volatile uint16_t head,tail;
static volatile bool rx_error,tx_busy;
static uint8_t rx_byte,tx_frame[ICR_FRAME_SIZE];
static uint32_t status_at,last_step;
volatile icr_stm32_status_t g_icr_stm32;
const char g_icr_build[]="ICR_B1_COMMUNICATION_OUTPUT_INHIBITED";
static uint32_t lock(void) { uint32_t p=__get_PRIMASK();__disable_irq();__DMB();return p; }
static void unlock(uint32_t p) { __DMB();__set_PRIMASK(p); }
static void inhibit(void) { HAL_GPIO_WritePin(GPIOD,GPIO_PIN_2,GPIO_PIN_RESET); }
void icr_stm32_init(UART_HandleTypeDef *uart)
{
    port=uart;
    __HAL_RCC_GPIOD_CLK_ENABLE();inhibit();
    GPIO_InitTypeDef gpio={.Pin=GPIO_PIN_2,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOD,&gpio);inhibit();
    __HAL_RCC_GPIOE_CLK_ENABLE();gpio.Pin=GPIO_PIN_4;gpio.Mode=GPIO_MODE_INPUT;gpio.Pull=GPIO_PULLUP;
    HAL_GPIO_Init(GPIOE,&gpio);mb_reset(&recovery);
    MX_RNG_Init();uint32_t a=0,b=0;uint64_t seed=0;
    if(HAL_RNG_GenerateRandomNumber(&hrng,&a)==HAL_OK && HAL_RNG_GenerateRandomNumber(&hrng,&b)==HAL_OK)
        seed=((uint64_t)a<<32)|b;
    icr_init(&runtime,seed);
    g_icr_stm32.build=g_icr_build;
    if(HAL_UART_Receive_IT(port,&rx_byte,1)!=HAL_OK) rx_error=true;
    last_step=HAL_GetTick();status_at=last_step-ICR_STATUS_MS;
}
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *uart)
{
    if(uart!=port) return;
    if(port->ErrorCode!=HAL_UART_ERROR_NONE) { rx_error=true;return; }
    uint16_t next=(uint16_t)((head+1u)&255u);
    if(next==tail) { ++g_icr_stm32.overflows;rx_error=true;return; }
    ring[head]=(rx_entry_t){.at=HAL_GetTick(),.byte=rx_byte};__DMB();head=next;
    if(HAL_UART_Receive_IT(port,&rx_byte,1)!=HAL_OK) rx_error=true;
}
void HAL_UART_ErrorCallback(UART_HandleTypeDef *uart)
{ if(uart==port) { ++g_icr_stm32.uart_errors;rx_error=true; } }
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *uart) { if(uart==port) tx_busy=false; }
static void repair(void)
{
    icr_fault(&runtime,ICR_TRANSPORT);
    /* RX abort/rearm is main-only; TX status may finish independently. */
    HAL_NVIC_DisableIRQ(USART2_IRQn);
    (void)HAL_UART_AbortReceive(port);
    uint32_t mask=lock();tail=head;rx_error=false;parser=(icr_parser_t){0};unlock(mask);
    if(HAL_UART_Receive_IT(port,&rx_byte,1)!=HAL_OK) rx_error=true;
    HAL_NVIC_EnableIRQ(USART2_IRQn);
}
void icr_stm32_step(void)
{
    inhibit();
    if((uint32_t)(HAL_GetTick()-last_step)>ICR_QUEUE_MS) icr_fault(&runtime,ICR_TRANSPORT);
    last_step=HAL_GetTick();icr_tick(&runtime,last_step);
    if(rx_error) repair();
    unsigned count=0;
    for(;count<ICR_UART_SLICE;++count) {
        rx_entry_t entry;bool have;
        uint32_t mask=lock();have=tail!=head;
        if(have) { entry=ring[tail];tail=(uint16_t)((tail+1u)&255u); }unlock(mask);
        if(!have) break;
        icr_tick(&runtime,HAL_GetTick());
        if(rx_error) { icr_fault(&runtime,ICR_TRANSPORT);break; }
        if((uint32_t)(HAL_GetTick()-entry.at)>ICR_QUEUE_MS) { icr_fault(&runtime,ICR_TRANSPORT);continue; }
        icr_packet_t p;int result=icr_parse(&parser,entry.byte,entry.at,&p);
        if(result<0) { ++g_icr_stm32.parse_errors;icr_fault(&runtime,ICR_TRANSPORT); }
        if(result>0) { g_icr_stm32.last_packet=p;(void)icr_receive(&runtime,&p,HAL_GetTick()); }
    }
    /* Expire against wall clock only when no already-timestamped bytes await.
     * This is a parser timeout check, never a condition for accepting frames. */
    uint32_t mask=lock();bool empty=head==tail;unlock(mask);
    if(empty && icr_expire(&parser,HAL_GetTick())<0) { ++g_icr_stm32.parse_errors;icr_fault(&runtime,ICR_TRANSPORT); }
    mb_event_t edge=mb_poll(&recovery,HAL_GPIO_ReadPin(GPIOE,GPIO_PIN_4)==GPIO_PIN_SET,HAL_GetTick());
    if(icr_recover(&runtime,edge.pressed,!rx_error,HAL_GetTick())) ++g_icr_stm32.recoveries;
    icr_tick(&runtime,HAL_GetTick());
    if(rx_error) icr_fault(&runtime,ICR_TRANSPORT);
    inhibit(); /* B1 sink: logical authorization only; no motor/PI interface linked. */
    if(!tx_busy && (uint32_t)(HAL_GetTick()-status_at)>=ICR_STATUS_MS) {
        icr_packet_t status=icr_status(&runtime,HAL_GetTick());size_t n=icr_frame(&status,tx_frame);
        if(n) {
            tx_busy=true;
            if(HAL_UART_Transmit_IT(port,tx_frame,(uint16_t)n)!=HAL_OK) { tx_busy=false;icr_fault(&runtime,ICR_TRANSPORT); }
        }
        status_at=HAL_GetTick();
    }
    ++g_icr_stm32.publication;__DMB();
    g_icr_stm32.runtime=runtime;g_icr_stm32.tick=HAL_GetTick();++g_icr_stm32.loops;
    g_icr_stm32.rx_bytes+=count;if(count>g_icr_stm32.max_slice) g_icr_stm32.max_slice=count;
    __DMB();++g_icr_stm32.publication;
}

void icr_stm32_fatal(void)
{
    __HAL_RCC_GPIOD_CLK_ENABLE();inhibit();
    GPIO_InitTypeDef gpio={.Pin=GPIO_PIN_2,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOD,&gpio);inhibit();icr_fault(&runtime,ICR_TRANSPORT);
}

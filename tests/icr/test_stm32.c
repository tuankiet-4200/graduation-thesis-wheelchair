/* Compile the ACTUAL ICR STM32 UART/superloop adapter against a fake HAL.
 * These are deterministic software interleavings, not physical timing tests. */
#include "icr_stm32.h"
#include <assert.h>
#include <stdio.h>
static UART_HandleTypeDef uart;
RNG_HandleTypeDef hrng;
static uint32_t tick,mask,random_value=100;
static uint8_t *receive;
static unsigned stby_high,k0=GPIO_PIN_SET,checks;
static bool fail_receive,inject_error;
#define CHECK(c) do { ++checks;assert(c); } while(0)
uint32_t __get_PRIMASK(void) { return mask; }
void __disable_irq(void) { mask=1; }
void __set_PRIMASK(uint32_t v) { mask=v; }
void __DMB(void) {}
uint32_t HAL_GetTick(void)
{
    if(inject_error && !mask) { inject_error=false;HAL_UART_ErrorCallback(&uart); }
    return tick;
}
void HAL_GPIO_WritePin(unsigned port,uint32_t pin,unsigned value)
{ CHECK(port==GPIOD && pin==GPIO_PIN_2);if(value) ++stby_high; }
unsigned HAL_GPIO_ReadPin(unsigned port,uint32_t pin) { CHECK(port==GPIOE && pin==GPIO_PIN_4);return k0; }
void HAL_GPIO_Init(unsigned port,const GPIO_InitTypeDef *gpio) { (void)port;(void)gpio; }
void HAL_NVIC_DisableIRQ(unsigned irq) { CHECK(irq==USART2_IRQn); }
void HAL_NVIC_EnableIRQ(unsigned irq) { CHECK(irq==USART2_IRQn); }
void MX_RNG_Init(void) {}
HAL_StatusTypeDef HAL_RNG_GenerateRandomNumber(RNG_HandleTypeDef *rng,uint32_t *out)
{ (void)rng;*out=++random_value;return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *u,uint8_t *data,uint16_t n)
{ CHECK(u==&uart && n==1);receive=data;return fail_receive?HAL_ERROR:HAL_OK; }
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *u,uint8_t *data,uint16_t n)
{ CHECK(u==&uart && n==ICR_FRAME_SIZE && data[0]==0 && data[n-1]==0);HAL_UART_TxCpltCallback(u);return HAL_OK; }
HAL_StatusTypeDef HAL_UART_AbortReceive(UART_HandleTypeDef *u)
{ CHECK(u==&uart);return HAL_OK; }
void fake_uart_clear_errors(UART_HandleTypeDef *u)
{ CHECK(u==&uart && !stby_high); }
static void byte(uint8_t v) { CHECK(receive && !mask);*receive=v;HAL_UART_RxCpltCallback(&uart); }
static void frame(icr_packet_t p)
{
    uint8_t bytes[ICR_FRAME_SIZE];size_t n=icr_frame(&p,bytes);CHECK(n==sizeof bytes);
    for(size_t i=0;i<n;++i) byte(bytes[i]);
    icr_stm32_step();
}
static icr_packet_t command(uint8_t c,bool enabled,uint32_t seq)
{
    icr_runtime_t r=g_icr_stm32.runtime;
    return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=r.session,.bridge=r.bridge,.hand=r.hand,
        .flags=ICR_VALID|(enabled?(ICR_ENABLE|ICR_PRESS):0),.command=c,.seq=seq,.intent=enabled?1u:0u,.beacon=tick};
}
int main(void)
{
    icr_stm32_init(&uart);icr_stm32_step();CHECK(g_icr_stm32.runtime.state==ICR_IDLE && !stby_high);
    frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=20});
    frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,.bridge=20,.hand=30});
    frame(command(0,false,1));frame(command(1,true,2));CHECK(g_icr_stm32.runtime.authorized);
    // Whole movement plus STOP share one ring; STOP cannot be overwritten by direction.
    icr_packet_t p=command(2,true,3);uint8_t bytes[ICR_FRAME_SIZE];size_t n=icr_frame(&p,bytes);
    for(size_t i=0;i<n;++i) byte(bytes[i]);
    p=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};n=icr_frame(&p,bytes);
    for(size_t i=0;i<n;++i) byte(bytes[i]);
    icr_stm32_step();CHECK(g_icr_stm32.max_slice<=ICR_UART_SLICE);
    icr_stm32_step();CHECK(!g_icr_stm32.runtime.authorized && g_icr_stm32.runtime.stops==1);
    // Overflow latches; none of the queued direction bytes can escape the fault.
    for(unsigned i=0;i<256;++i) byte(0);
    icr_stm32_step();CHECK(g_icr_stm32.overflows==1 && g_icr_stm32.runtime.state==ICR_FAULT && !g_icr_stm32.runtime.authorized);
    // Local recovery requires new released Neutral, and a real debounced K0 edge.
    tick+=1;frame(command(0,false,1));icr_stm32_step();
    for(unsigned i=0;i<21;++i) { ++tick;icr_stm32_step(); }
    frame(command(0,false,2));k0=GPIO_PIN_RESET;
    for(unsigned i=0;i<21;++i) { ++tick;icr_stm32_step(); }
    CHECK(g_icr_stm32.recoveries==1 && g_icr_stm32.runtime.state==ICR_IDLE && !g_icr_stm32.runtime.authorized);
    frame(command(1,true,1));CHECK(!g_icr_stm32.runtime.authorized);
    // The actual GPIO/button adapter: a second K0 press after recovery/READY
    // must not consume another recovery, renew session or authorize movement.
    uint64_t ready_session=g_icr_stm32.runtime.session;
    k0=GPIO_PIN_SET;
    for(unsigned i=0;i<21;++i) {
        ++tick;
        if(i%10u==0) frame(command(0,false,g_icr_stm32.runtime.seq+1u));
        else icr_stm32_step();
    }
    CHECK(g_icr_stm32.runtime.state==ICR_READY);
    k0=GPIO_PIN_RESET;
    for(unsigned i=0;i<21;++i) {
        ++tick;
        if(i%10u==0) frame(command(0,false,g_icr_stm32.runtime.seq+1u));
        else icr_stm32_step();
    }
    CHECK(g_icr_stm32.recoveries==1 && g_icr_stm32.runtime.session==ready_session);
    CHECK(g_icr_stm32.runtime.state==ICR_READY && !g_icr_stm32.runtime.authorized);
    k0=GPIO_PIN_SET;
    // Stale queue and prolonged main gap fail closed, independent of a beacon.
    byte(0);tick+=21;icr_stm32_step();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT);
    // ISR error before publication; driver rearm failure cannot clear the fault.
    fail_receive=true;inject_error=true;icr_stm32_step();CHECK(!g_icr_stm32.runtime.authorized && g_icr_stm32.uart_errors>0);
    fail_receive=false;icr_stm32_step();CHECK(!g_icr_stm32.runtime.authorized);
    // Partial frame expires and parser recovers on a new delimiter/whole frame.
    byte(0);byte(8);icr_stm32_step();tick+=10;icr_stm32_step();CHECK(g_icr_stm32.parse_errors>0);
    p=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};frame(p);CHECK(g_icr_stm32.runtime.stops==2);
    icr_stm32_fatal();CHECK(!stby_high && !mask && g_icr_stm32.max_slice<=64);
    printf("ICR actual STM32 adapter: %u checks PASS (fake HAL, no hardware)\n",checks);return 0;
}

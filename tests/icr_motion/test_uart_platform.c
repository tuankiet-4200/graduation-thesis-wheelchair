/* Actual B2 UART adapter/output gate with injected HAL failures; fake peripherals. */
#define main prior_platform_main
#include "test_platform.c"
#undef main
#include <string.h>
static void quiet(unsigned n)
{for(unsigned i=0;i<n;++i){++now;icr_stm32_step();}}
static void off(void)
{
 CHECK(!g_icr_stm32.runtime.authorized && !(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
 CHECK(!g_b2_status.drive_permit && !g_b2_status.pi_enabled_mask && !g_b2_status.duty_right && !g_b2_status.duty_left);
 CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT && !uart_irq_disabled);
}
static void k0_press(uint8_t c,bool enabled)
{k0=GPIO_PIN_RESET;tick(3,0,0,c,enabled);k0=GPIO_PIN_SET;tick(3,0,0,c,enabled);}
int main(int argc,char **argv)
{
 CHECK(argc==2);const char *scenario=argv[1];
 icr_stm32_init(&uart);icr_stm32_step();
 frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33});
 frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,.bridge=33,.hand=44});
 tick(40,0,0,0,false);command(0,true);command(1,true);tick(1,0,0,1,true);tick(10,5,5,1,true);
 CHECK(g_b2_status.starts==1 && g_b2_status.drive_permit && g_b2_status.pi_enabled_mask==3);
 if(B2_ALLOW_VM)CHECK(TIM4->CCR1 && TIM4->CCR2 && (GPIOD->output&GPIO_PIN_2));
 /* A partial parser frame and a complete queued movement must both be lost. */
 *rx=0;HAL_UART_RxCpltCallback(&uart);*rx=8;HAL_UART_RxCpltCallback(&uart);icr_stm32_step();
 icr_runtime_t prior=g_icr_stm32.runtime;uint8_t cached[ICR_FRAME_SIZE];
 icr_packet_t pending={.type=ICR_COMMAND,.source=ICR_HAND,.session=prior.session,.bridge=prior.bridge,.hand=prior.hand,.seq=prior.seq+1,.intent=prior.intent,.flags=7,.command=1,.beacon=now};
 CHECK(icr_frame(&pending,cached)==sizeof cached);
 for(size_t i=0;i<sizeof cached;++i){*rx=cached[i];HAL_UART_RxCpltCallback(&uart);}
 uint64_t session=g_icr_stm32.runtime.session;unsigned arms=uart_arm_calls;
 if(!strcmp(scenario,"abort_fail"))uart_abort_fail=true;
 else if(!strcmp(scenario,"rearm_fail"))uart_rearm_fail=true;
 else CHECK(!strcmp(scenario,"recover") || !strcmp(scenario,"recurring"));
 now+=10; /* Allow the existing diagnostic publication cadence at fault entry. */
 uart.ErrorCode=8;HAL_UART_ErrorCallback(&uart);icr_stm32_step();off();
 CHECK(g_icr_stm32.runtime.accepted==prior.accepted && !g_icr_stm32.parse_errors);
 CHECK(uart_abort_calls==1 && uart_clear_calls==1 && g_icr_stm32.uart_errors==1);
 CHECK(g_icr_stm32.runtime.session==session+1 && !g_icr_stm32.runtime.comm_soft && !g_icr_stm32.runtime.comm_hard);
 if(uart_abort_fail || uart_rearm_fail) {
  quiet(100);off();CHECK(uart_abort_calls==101 && uart_clear_calls==101);
  CHECK(uart_arm_calls==arms+(uart_abort_fail?0u:101u));
  CHECK(g_icr_stm32.runtime.session==session+1 && !g_icr_stm32.recoveries && g_b2_status.starts==1);
  k0_press(0,false);off();CHECK(!g_icr_stm32.recoveries);
  uart_abort_fail=false;uart_rearm_fail=false;quiet(1);off();
 } else if(!strcmp(scenario,"recurring")) {
  for(unsigned i=0;i<100;++i){HAL_UART_ErrorCallback(&uart);quiet(1);off();}
  CHECK(g_icr_stm32.uart_errors==101 && uart_clear_calls==101 && g_icr_stm32.runtime.session==session+1);
 }
 /* A clean re-arm and restored reception cannot clear the latch or restart. */
 quiet(50);off();CHECK(!g_icr_stm32.recoveries && g_b2_status.starts==1);
 command(1,true);k0_press(1,true);off();CHECK(!g_icr_stm32.recoveries && !g_icr_stm32.runtime.released);
 tick(40,0,0,0,false);off();CHECK(g_icr_stm32.runtime.released && g_icr_stm32.runtime.have_rx);
 k0_press(0,false);CHECK(g_icr_stm32.recoveries==1 && !g_icr_stm32.runtime.fault && g_b2_status.starts==1 && !g_b2_status.drive_permit);
 tick(40,0,0,0,false);command(0,true);command(1,true);tick(1,0,0,1,true);
 CHECK(g_b2_status.starts==2 && g_b2_status.drive_permit && g_b2_status.pi_enabled_mask==3);
 if(!B2_ALLOW_VM)CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
 printf("PASS actual UART repair/output gate VM=%d %s: %u checks; fake HAL only\n",B2_ALLOW_VM,scenario,checks);return 0;
}

#define main legacy_platform_main
#include "../icr_motion/test_platform.c"
#undef main
#include <string.h>
#include "icr_motion.h"
#include "protocol.h"
#include "cobs.h"
static void boot(void)
{
 icr_stm32_init(&uart);icr_stm32_step();
 frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,.session=g_icr_stm32.runtime.session,.seq=++seq,.flags=1,.beacon=now});
 tick(40,0,0,0,false);CHECK(g_icr_stm32.runtime.state==ICR_READY && g_icr_stm32.runtime.source_released);
}
static void start(uint8_t c)
{command(0,true);command(c,true);tick(1,0,0,c,true);CHECK(g_b2_status.drive_permit && g_b2_status.pi_enabled_mask==3 && g_b2_status.starts==1);}
static void off(void)
{CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2 && !g_icr_stm32.runtime.authorized);}
int main(int argc,char **argv)
{
 CHECK(argc==2);boot();const char *s=argv[1];
 if(s[0]>='1' && s[0]<='4'){
  uint8_t c=(uint8_t)(s[0]-'0');start(c);
  const int signs[4][2]={{1,1},{-1,-1},{1,-1},{-1,1}};
  CHECK(g_b2_status.target_right_millirpm==signs[c-1][0]*30000 && g_b2_status.target_left_millirpm==signs[c-1][1]*30000);
  tick(15,signs[c-1][0]*5,signs[c-1][1]*5,c,true);
  frame((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});off();
 }else if(!strcmp(s,"timeout")){
  start(1);for(unsigned i=0;i<180;++i){++now;icr_stm32_step();}off();CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.comm_hold && g_icr_stm32.runtime.comm_soft==1);
 }else if(!strcmp(s,"crc")){
  start(1);icr_packet_t p={.type=ICR_COMMAND,.source=ICR_HAND,.hand=44,.bridge=33,.session=g_icr_stm32.runtime.session,.seq=++seq,.flags=7,.intent=1,.command=1,.beacon=now};
  uint8_t raw[ICR_RAW_SIZE],bytes[ICR_FRAME_SIZE]={0};size_t n=0;CHECK(icr_encode(&p,raw));raw[32]^=1;
  CHECK(proto_cobs_encode(raw,sizeof raw,bytes+1,sizeof bytes-2,&n)==PROTO_OK);bytes[n+1]=0;
  for(size_t i=0;i<n+2;++i){*rx=bytes[i];HAL_UART_RxCpltCallback(&uart);}icr_stm32_step();off();
  CHECK(g_icr_stm32.parse_reason==3 && g_icr_stm32.runtime.comm_soft==1 && !g_icr_stm32.runtime.fault && g_b2_status.starts==1);
  command(1,true);off();tick(20,0,0,0,false);command(0,true);command(1,true);tick(1,0,0,1,true);CHECK(g_b2_status.starts==2);
 }else if(!strcmp(s,"overflow")){
  start(1);for(unsigned i=0;i<256;++i){*rx=0;HAL_UART_RxCpltCallback(&uart);}icr_stm32_step();off();CHECK(g_icr_stm32.overflows && g_icr_stm32.runtime.fault==ICR_TRANSPORT && g_icr_stm32.runtime.comm_hard==1);
 }else if(!strcmp(s,"uart")){
  start(1);uart_abort_fail=true;uart.ErrorCode=8;HAL_UART_ErrorCallback(&uart);icr_stm32_step();off();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT && uart_clear_calls);
  uart_abort_fail=false;uart_rearm_fail=true;tick(3,0,0,0,false);off();uart_rearm_fail=false;icr_stm32_step();off();
 }else if(!strcmp(s,"uart-ok")){
  start(1);uint64_t epoch=g_icr_stm32.runtime.session;uart.ErrorCode=8;HAL_UART_ErrorCallback(&uart);
  CHECK(!icr_stm32_motion_guard(now));icr_stm32_step();off();CHECK(!g_icr_stm32.runtime.fault && uart_clear_calls && g_icr_stm32.runtime.session==epoch+1);
  command(1,true);off();tick(20,0,0,0,false);CHECK(!g_icr_stm32.runtime.comm_hold && !g_icr_stm32.runtime.fault);command(0,true);command(1,true);tick(1,0,0,1,true);CHECK(g_b2_status.starts==2);
 }else if(!strcmp(s,"uart-rearm")){
  start(1);uart_rearm_fail=true;uart.ErrorCode=8;HAL_UART_ErrorCallback(&uart);icr_stm32_step();off();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT);
  unsigned clears=uart_clear_calls;uart_rearm_fail=false;tick(10,0,0,0,false);off();CHECK(uart_clear_calls==clears && g_icr_stm32.runtime.fault==ICR_TRANSPORT);
 }else if(!strcmp(s,"uart-integrity")){
  start(1);uart.ErrorCode=16;HAL_UART_ErrorCallback(&uart);icr_stm32_step();off();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT && g_icr_stm32.runtime.comm_hard==1);
 }else if(!strcmp(s,"stale-service")){
  start(1);now+=21;icr_stm32_step();off();CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.comm_hold);command(1,true);off();
 }else if(!strcmp(s,"peer")){
  start(1);uint64_t epoch=g_icr_stm32.runtime.session;
  frame((icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=34,.hand=44,.session=epoch,.seq=1,.flags=7,.command=1,.intent=1,.beacon=now});off();CHECK(g_icr_stm32.runtime.session==epoch+1 && !g_icr_stm32.runtime.fault);
  command(1,true);off();CHECK(g_b2_status.starts==1);
 }else if(!strcmp(s,"monitor")){
  start(1);tick(44,0,0,1,true);off();CHECK(g_b2_status.first_valid && g_b2_status.first_origin==B2_MONITOR && g_b2_status.first_monitor_trip_ms-g_b2_status.first_monitor_start_ms==440);
  b2_status_t first=g_b2_status;tick(40,0,0,0,false);k0=GPIO_PIN_RESET;tick(3,0,0,0,false);k0=GPIO_PIN_SET;tick(3,0,0,0,false);CHECK(g_icr_stm32.recoveries==1 && !g_icr_stm32.runtime.fault);b2_status_t after=g_b2_status;CHECK(!memcmp(&first.first_valid,&after.first_valid,20*sizeof(uint32_t)));off();
 }else CHECK(0);
 if(!B2_ALLOW_VM)CHECK(!(GPIOD->output&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2);
 printf("PASS B-Lite actual B2 gate VM=%d %s: %u checks; fake peripherals only\n",B2_ALLOW_VM,s,checks);return 0;
}

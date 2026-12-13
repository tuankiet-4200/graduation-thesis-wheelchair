/* Actual B2 UART owner/output gate. Only HAL/registers are fake. */
#define main prior_platform_main
#include "test_platform.c"
#undef main
#include "protocol.h"
#include "icr_motion.h"
#include "cobs.h"
#include <string.h>
static void boot(void)
{
 icr_stm32_init(&uart);icr_stm32_step();
 frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33});
 frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,.bridge=33,.hand=44});
 tick(40,0,0,0,false);CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.released);
}
static void running(void)
{
 command(0,true);command(1,true);tick(1,0,0,1,true);tick(10,5,5,1,true);
 CHECK(g_b2_status.drive_permit && g_b2_status.pi_enabled_mask==3 && g_b2_status.duty_right>0);
 if(B2_ALLOW_VM) CHECK(TIM4->CCR1 && TIM4->CCR2 && GPIOD->output&GPIO_PIN_2);
}
static void wire(const uint8_t *bytes,size_t n,bool step)
{
 for(size_t i=0;i<n;++i) {CHECK(rx && !mask);*rx=bytes[i];HAL_UART_RxCpltCallback(&uart);}
 if(step)icr_stm32_step();
}
static icr_packet_t packet(void)
{icr_runtime_t r=g_icr_stm32.runtime;return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=r.session,.bridge=r.bridge,.hand=r.hand,.seq=++seq,.beacon=now,.flags=7,.command=1,.intent=1};}
static void bad(const char *kind,bool step)
{
 uint8_t raw[ICR_RAW_SIZE],bytes[ICR_FRAME_SIZE+4];size_t n=0;icr_packet_t p=packet();if(!strcmp(kind,"stop_crc")){p.type=ICR_STOP;p.flags=0;p.command=0;p.intent=0;}CHECK(icr_encode(&p,raw));
 if(!strcmp(kind,"partial")) {bytes[0]=0;bytes[1]=5;wire(bytes,2,true);now+=10;icr_stm32_step();return;}
 if(!strcmp(kind,"capacity")) {memset(bytes,1,sizeof bytes);bytes[0]=0;wire(bytes,sizeof bytes,step);return;}
 if(!strcmp(kind,"cobs")) {bytes[0]=0;bytes[1]=8;bytes[2]=0;wire(bytes,3,step);return;}
 if(!strcmp(kind,"length")) {bytes[0]=0;bytes[1]=1;bytes[2]=0;wire(bytes,3,step);return;}
 if(!strcmp(kind,"schema")) {raw[3]=0x80;uint16_t crc=0;CHECK(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);}
 else raw[32]^=1;
 bytes[0]=0;CHECK(proto_cobs_encode(raw,sizeof raw,bytes+1,sizeof bytes-2,&n)==PROTO_OK);bytes[n+1]=0;wire(bytes,n+2,step);
}
static void off(void)
{
 CHECK(!g_icr_stm32.runtime.authorized && !TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));
 ++g_b2_snapshot_request;icr_stm32_step(); /* Freeze metadata AFTER checking immediate physical inhibition. */
 CHECK(!g_b2_status.drive_permit && !g_b2_status.pi_enabled_mask && !g_b2_status.duty_right && !g_b2_status.duty_left);
}
static void silent(unsigned n)
{for(unsigned i=0;i<n;++i) {now+=1;icr_stm32_step();}}
int main(int argc,char **argv)
{
 CHECK(argc==2);boot();const char *s=argv[1];
 if(!strcmp(s,"idle")) {uint64_t id=g_icr_stm32.runtime.session;bad("crc",true);off();CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.comm_hold && g_icr_stm32.runtime.session==id+1);}
 else if(!strcmp(s,"crc") || !strcmp(s,"stop_crc") || !strcmp(s,"cobs") || !strcmp(s,"length") || !strcmp(s,"partial")) {
  running();icr_packet_t old=packet();uint32_t starts=g_b2_status.starts,controls=g_b2_status.controls,refreshes=g_b2_status.refreshes;uint64_t id=g_icr_stm32.runtime.session;
  bad(s,true);off();CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.comm_hold && g_icr_stm32.runtime.session==id+1);
  CHECK(g_b2_status.starts==starts && g_b2_status.controls==controls && g_b2_status.refreshes==refreshes && !g_b2_status.first_valid);
  frame(old);off();CHECK(g_icr_stm32.runtime.comm_hold);
  icr_packet_t invalid=packet();invalid.flags=0;invalid.command=0;invalid.intent=0;frame(invalid);
  CHECK(!g_icr_stm32.runtime.comm_hold && g_icr_stm32.runtime.comm_resyncs==1 && !g_icr_stm32.runtime.released);
  command(1,true);off();CHECK(g_b2_status.starts==starts);
  tick(50,0,0,0,false);command(0,true);command(1,true);tick(1,0,0,1,true);
  CHECK(g_b2_status.starts==starts+1 && g_b2_status.drive_permit && g_b2_status.pi_enables==4);
 }
 else if(!strcmp(s,"repeat")) {running();bad("crc",true);bad("crc",true);off();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT && g_icr_stm32.runtime.comm_hard==1);}
 else if(!strcmp(s,"deadline")) {
  running();bad("crc",true);uint32_t limit=g_icr_stm32.runtime.comm_beacon+160;silent(limit-now-1);CHECK(!g_icr_stm32.runtime.fault);silent(1);off();CHECK(g_icr_stm32.runtime.fault==ICR_LINK_TIMEOUT);
 }
 else if(!strcmp(s,"stop_batch")) {
  running();icr_packet_t old=packet();bad("crc",false);uint8_t bytes[ICR_FRAME_SIZE];size_t n=icr_frame(&old,bytes);wire(bytes,n,false);
  icr_packet_t stop={.type=ICR_STOP,.source=ICR_HAND};n=icr_frame(&stop,bytes);wire(bytes,n,false);
  for(unsigned i=0;i<3;++i) {icr_stm32_step();}
  off();CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.comm_hold && g_b2_status.starts==1);
 }
 else if(!strcmp(s,"capacity") || !strcmp(s,"schema")) {running();bad(s,true);off();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT && !g_icr_stm32.runtime.comm_soft);}
 else if(!strcmp(s,"uart") || !strcmp(s,"queue")) {
  running();if(!strcmp(s,"uart")){inject_error=true;icr_stm32_step();}else {now+=21;icr_stm32_step();}
  off();CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT);uint64_t id=g_icr_stm32.runtime.session;
  bad("crc",true);CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT && g_icr_stm32.runtime.session==id && !g_icr_stm32.runtime.comm_soft);
 }
 else if(!strcmp(s,"first_recovery")) {
  command(0,true);command(1,true);tick(1,0,0,1,true);tick(44,0,0,1,true);
  CHECK(g_b2_status.first_valid && g_b2_status.first_origin==B2_MONITOR && g_b2_status.first_monitor_trip_ms-g_b2_status.first_monitor_start_ms==440);
  b2_status_t original=g_b2_status;tick(40,0,0,0,false);k0=GPIO_PIN_RESET;silent(25);k0=GPIO_PIN_SET;silent(25);
  CHECK(g_icr_stm32.recoveries==1 && !g_icr_stm32.runtime.fault);command(0,false);
  bad("crc",true);off();CHECK(!g_icr_stm32.runtime.fault && g_icr_stm32.runtime.comm_hold);
  b2_status_t after=g_b2_status;CHECK(!memcmp(&original.first_valid,&after.first_valid,20u*sizeof(uint32_t)) && g_b2_status.starts==1);
 }
 else CHECK(0);
 CHECK(TIM4->CCR1<=160 && TIM4->CCR2<=160);
 printf("PASS actual B2 communication policy VM=%d %s: %u checks; fake peripherals, no hardware\n",B2_ALLOW_VM,s,checks);return 0;
}

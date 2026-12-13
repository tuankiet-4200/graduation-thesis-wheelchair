/* HOST ONLY: reuse fake HAL and real B2/UART owner, no target artifact or firmware edit.
 * Injected losses/corruption prove mechanisms, not the cause of recorded hardware events. */
#define main historical_platform_main
#include "tests/icr_motion/test_platform.c"
#undef main
#include <string.h>
#include "protocol.h"
#include "cobs.h"
static void boot_link(void)
{
    icr_stm32_init(&uart);icr_stm32_step();
    frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33});
    frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,.bridge=33,.hand=44});
    tick(40,0,0,0,false);CHECK(!g_icr_stm32.runtime.fault && !g_icr_stm32.parse_errors);
}
static void push_wire(const uint8_t *v,size_t n)
{ for(size_t i=0;i<n;++i) { CHECK(rx && !mask);*rx=v[i];HAL_UART_RxCpltCallback(&uart); }icr_stm32_step(); }
static icr_packet_t fresh(void)
{ icr_runtime_t r=g_icr_stm32.runtime;return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=r.session,.bridge=r.bridge,.hand=r.hand,.seq=++seq,.beacon=now,.flags=ICR_VALID}; }
int main(int argc,char **argv)
{
    CHECK(argc==2);boot_link();const char *scenario=argv[1];
    if(!strcmp(scenario,"idle_invalid")) {
        for(unsigned i=0;i<500;++i) {now+=10;icr_packet_t p=fresh();p.flags=0;frame(p);}
        CHECK(!g_icr_stm32.runtime.fault && !g_icr_stm32.parse_errors && !g_b2_status.starts);
    } else if(!strcmp(scenario,"stale_status")) {
        uint32_t beacon=now;uint64_t session=g_icr_stm32.runtime.session;uint32_t rx_before=g_icr_stm32.rx_bytes;
        for(unsigned i=0;i<16;++i) {
            now+=10;icr_packet_t p=fresh();p.beacon=beacon;frame(p);
            if(i<15) CHECK(!g_icr_stm32.runtime.fault);
        }
        CHECK(g_icr_stm32.runtime.fault==ICR_LINK_TIMEOUT && g_icr_stm32.runtime.session==session+1);
        CHECK(g_icr_stm32.rx_bytes>rx_before && !g_icr_stm32.parse_errors && !g_icr_stm32.uart_errors);
        command(0,false);CHECK(g_icr_stm32.runtime.fault==ICR_LINK_TIMEOUT && g_icr_stm32.runtime.have_rx);
    } else if(!strcmp(scenario,"hand_silence")) {
        uint32_t rx_before=g_icr_stm32.rx_bytes;
        for(unsigned i=0;i<16;++i) {now+=10;frame((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33});}
        CHECK(g_icr_stm32.runtime.fault==ICR_LINK_TIMEOUT && g_icr_stm32.rx_bytes>rx_before && !g_icr_stm32.parse_errors);
    } else if(!strcmp(scenario,"session_sequence")) {
        icr_packet_t p=fresh();frame(p);uint32_t accepted=g_icr_stm32.runtime.accepted;
        for(unsigned i=0;i<100;++i) {
            now+=10;command(0,false);icr_packet_t old=fresh();--old.session;frame(old);frame(old);
            old=fresh();old.seq=g_icr_stm32.runtime.seq;frame(old);
        }
        CHECK(!g_icr_stm32.runtime.fault && !g_icr_stm32.parse_errors && g_icr_stm32.runtime.accepted>accepted);
    } else if(!strcmp(scenario,"crc") || !strcmp(scenario,"schema") || !strcmp(scenario,"partial")) {
        uint8_t raw[ICR_RAW_SIZE],wire[ICR_FRAME_SIZE];icr_packet_t p=fresh();CHECK(icr_encode(&p,raw));
        if(!strcmp(scenario,"crc")) raw[32]^=1;
        if(!strcmp(scenario,"schema")) {
            raw[3]=0x80;uint16_t crc=0;CHECK(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);
        }
        if(!strcmp(scenario,"partial")) {
            wire[0]=0;wire[1]=8;push_wire(wire,2);
            for(unsigned i=0;i<9;++i) {++now;icr_stm32_step();}
            CHECK(!g_icr_stm32.parse_errors);++now;icr_stm32_step();
        } else {
            size_t n=0;wire[0]=0;CHECK(proto_cobs_encode(raw,sizeof raw,wire+1,sizeof wire-2,&n)==PROTO_OK);wire[n+1]=0;push_wire(wire,n+2);
        }
        CHECK(g_icr_stm32.parse_errors==1 && g_icr_stm32.runtime.fault==ICR_TRANSPORT);
        CHECK(!g_icr_stm32.uart_errors && !g_icr_stm32.overflows);
        uint64_t session=g_icr_stm32.runtime.session;command(0,false);
        CHECK(g_icr_stm32.runtime.have_rx && g_icr_stm32.runtime.seq==seq && g_icr_stm32.runtime.session==session && g_icr_stm32.runtime.fault==ICR_TRANSPORT);
    } else CHECK(0);
    CHECK(g_icr_stm32.runtime.starts==0 && !g_b2_status.authorized && !g_b2_status.drive_permit);
    CHECK(!g_b2_status.pi_enabled_mask && !g_b2_status.duty_right && !g_b2_status.duty_left);
    CHECK(g_b2_status.output_inhibited && !g_b2_status.stby && !g_b2_status.ccr1 && !g_b2_status.ccr2);
    printf("PASS host mechanism %s: %u checks (injected stimuli, NOT hardware reproduction)\n",scenario,checks);return 0;
}

/* Actual Bridge ICR entry point; all UART/RF/clock operations below are fakes.
 * One scenario per process prevents hidden reset/reuse of production statics. */
#include "../icr_bridge/idf_shim.h"
#include "icr.h"
#include "espnow_link.h"
#include <assert.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#ifndef BRIDGE_APP_INCLUDE
#define BRIDGE_APP_INCLUDE "../../firmware/esp32_bridge/main/app_b_lite.c"
#endif
#include BRIDGE_APP_INCLUDE
static jmp_buf done;
static const char *scenario;
static unsigned checks,iteration,log_count,diag_count,link_faults,commands,rf_statuses,stops,post_recovery_commands;
static uint32_t tick=1,busy_until,notice_done,log_at;
static uint64_t session=10;
static uint8_t rx[512];static size_t rx_n;
static bool injection_done,radio_healthy=true,rf_once;
static int event_kind=-1;
static int event_second=-1;
static unsigned queue_size;
static uint32_t last_rf_seq;
static uint8_t last_uart_type;
static unsigned hellos;
static unsigned bridge_stops;
static char first_log[700];
static unsigned flushes,discarded_bytes,revocations,restarts;
static icr_runtime_t controller;
static icr_hand_t publisher;
static icr_packet_t old_move;
volatile rl_status_t g_rf_link_status;
#define CHECK(x) do { ++checks;if(!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",scenario,__LINE__,#x);assert(x); } } while(0)
static bool is(const char *s) { return strcmp(scenario,s)==0; }
static bool suspension_case(void) { return strncmp(scenario,"suspend_",8)==0; }
static bool rf_contract(void) { return strcmp(scenario,"rf_contract")==0; }
static bool integration(void) { return strncmp(scenario,"recovery_",9)==0 || rf_contract(); }
static bool line_case(void) { return strncmp(scenario,"uart_",5)==0 && !is("uart_corrupt") && !is("uart_partial"); }
static bool hard_case(void)
{
    return is("rf_link") || is("first_cause") || is("event_queue") || is("fifo") || is("buffer_full") || is("line_and_fifo") ||
        is("unknown_event") || is("rx_query") || is("rx_read") || is("rx_residence") || is("tx_short") ||
        is("flush_fail") || is("flush_fail_late") || is("hard_then_line") || is("soft_then_hard");
}
int64_t esp_timer_get_time(void) { return (int64_t)tick*1000; }
void bootloader_random_enable(void) {}
void bootloader_random_disable(void) {}
void esp_fill_random(void *out,size_t n) { uint64_t id=20;CHECK(n==sizeof id);memcpy(out,&id,n); }
bool rl_init(uint8_t peer[6]) { memset(peer,2,6);return true; }
void rl_poll(uint32_t now) { (void)now; }
bool rl_healthy(void) { return radio_healthy; }
bool rl_idle(void) {
#ifdef BRIDGE_RADIO_IDLE
    return radio_healthy && BRIDGE_RADIO_IDLE();
#else
    return radio_healthy && !g_rf_link_status.tx_suspended;
#endif
}
bool rl_send_raw(const uint8_t *raw,size_t n,uint32_t now)
{ icr_packet_t p;CHECK(icr_decode(raw,n,&p) && p.type==ICR_STATUS);CHECK(p.bridge==20);++rf_statuses;
#ifdef BRIDGE_RADIO_SEND
  return BRIDGE_RADIO_SEND(raw,n,now,&p);
#else
  if(integration())icr_hand_status(&publisher,&p,now);
  return true;
#endif
}
void rl_log_diagnostics(const char *tag,const rl_status_t *s,bool *once)
{ CHECK(strcmp(tag,"ICR_BRIDGE_FIRST_FAULT")==0 && s && once);++diag_count; }
static void status_frame(bool partial,bool corrupt)
{
    icr_packet_t p={.type=ICR_STATUS,.source=ICR_STM32,.session=session,.bridge=0,.hand=0,.state=ICR_FAULT,.beacon=tick};
    if(integration())p=icr_status(&controller,tick);
    if(is("uart_stale_status"))p.beacon=1;
    uint8_t frame[ICR_FRAME_SIZE];size_t n=icr_frame(&p,frame);CHECK(n==ICR_FRAME_SIZE);
    if(corrupt) frame[20]^=1;
    if(partial) n=8;
    CHECK(rx_n+n<=sizeof rx);memcpy(rx+rx_n,frame,n);rx_n+=n;
}
bool rl_event(rl_event_t *e,uint32_t now)
{
#ifdef BRIDGE_RADIO_EVENT
    return BRIDGE_RADIO_EVENT(e,now);
#endif
    if(rf_once || !radio_healthy) return false;
    if(tick%20u!=1u && !(is("rf_schema") && iteration==5)) return false;
    rf_once=true;icr_packet_t p={.type=ICR_COMMAND,.source=ICR_HAND,.session=session,.bridge=20,.hand=30,
        .seq=++last_rf_seq,.beacon=bridge.have_status?bridge.status.beacon:now,.flags=ICR_VALID};
    if(integration()){
        CHECK(icr_hand_take(&publisher,now,now,true,&p));
        if(p.command && !old_move.session)old_move=p;
    }
    if(is("uart_no_neutral")){p.flags=ICR_VALID|ICR_ENABLE|ICR_PRESS;p.intent=1;p.command=1;}
    if(is("uart_old_beacon"))p.beacon=1;
    if(is("unbound")){p.session=0;p.bridge=0;}
    if(is("session") && iteration==90) --p.session;
    if(is("stale_duplicate") && iteration>=80 && iteration<=100) p.seq=1;
#ifdef BRIDGE_RF_PACKET_HOOK
    if(!BRIDGE_RF_PACKET_HOOK(&p,now))return false;
#endif
    *e=(rl_event_t){.length=ICR_RAW_SIZE,.at_ms=now};CHECK(icr_encode(&p,e->raw));
    if(is("rf_schema") && iteration==5) e->raw[20]^=1;
    if(is("stale_duplicate") && iteration==121) e->at_ms=now-21;
    return true;
}
esp_err_t uart_param_config(uart_port_t p,const uart_config_t *c)
{ CHECK(p==2 && c->baud_rate==115200 && c->data_bits==UART_DATA_8_BITS);return ESP_OK; }
esp_err_t uart_set_pin(uart_port_t p,int tx,int r,int rts,int cts)
{ CHECK(p==2 && tx==17 && r==16 && rts==-1 && cts==-1);return ESP_OK; }
esp_err_t uart_driver_install(uart_port_t p,int rx_size,int tx_size,int q_size,QueueHandle_t *q,int flags)
{ CHECK(p==2 && rx_size==512 && tx_size==0 && q_size==32 && flags==0);*q=(void *)&queue_size;if(!is("unbound"))status_frame(false,false);return ESP_OK; }
esp_err_t uart_set_rx_timeout(uart_port_t p,uint8_t n) { CHECK(p==2 && n==2);return ESP_OK; }
esp_err_t uart_enable_intr_mask(uart_port_t p,uint32_t n) { CHECK(p==2 && n==UART_INTR_FRAM_ERR);return ESP_OK; }
unsigned uxQueueMessagesWaiting(QueueHandle_t q) { CHECK(q==(void *)&queue_size);return queue_size; }
int xQueueReceive(QueueHandle_t q,void *e,unsigned wait)
{
    CHECK(q==(void *)&queue_size && !wait);
    if(event_kind>=0) { *(uart_event_t *)e=(uart_event_t){.type=(uart_event_type_t)event_kind};event_kind=event_second;event_second=-1;return pdTRUE; }
    queue_size=0;return 0;
}
esp_err_t uart_get_buffered_data_len(uart_port_t p,size_t *out)
{
    CHECK(p==2);*out=rx_n;
    if(is("rx_query") && iteration==5) return ESP_ERR_INVALID_STATE;
    return ESP_OK;
}
esp_err_t uart_flush_input(uart_port_t p)
{
    CHECK(p==2);++flushes;discarded_bytes+=(unsigned)rx_n;rx_n=0;
    if(is("flush_fail") || (is("flush_fail_late") && flushes==2))return ESP_ERR_INVALID_STATE;
    return ESP_OK;
}
int uart_read_bytes(uart_port_t p,void *out,uint32_t n,unsigned wait)
{
    CHECK(p==2 && n==64 && wait==0);
    if(is("rx_read") && iteration==5) return -1;
    size_t count=rx_n<n?rx_n:n;memcpy(out,rx,count);memmove(rx,rx+count,rx_n-count);rx_n-=count;return (int)count;
}
esp_err_t uart_wait_tx_done(uart_port_t p,unsigned wait)
{ CHECK(p==2 && !wait);return tick>=busy_until?ESP_OK:ESP_ERR_TIMEOUT; }
int uart_tx_chars(uart_port_t p,const char *data,uint32_t n)
{
    CHECK(p==2 && n==49);icr_parser_t wire={0};icr_packet_t packet={0};int result=0;
    for(uint32_t i=0;i<n;++i) result=icr_parse(&wire,(uint8_t)data[i],tick,&packet);
    CHECK(result==1);
    if((is("tx_short") && iteration==5) || is("tx_broken")) return (int)n-1;
    last_uart_type=packet.type;if(packet.type==ICR_HELLO)++hellos;busy_until=tick+5;
    if(packet.type==ICR_LINK_FAULT) { ++link_faults;notice_done=busy_until; }
    if(packet.type==ICR_STOP) {
        ++stops;
        if(packet.source==ICR_BRIDGE)++bridge_stops;
        if(suspension_case() && !is("suspend_no_session") && !is("suspend_missing")) { ++session;status_frame(false,false); }
    }
    if(packet.type==ICR_COMMAND) {
        if(uart_recovery.active)CHECK(packet.flags==ICR_VALID && !packet.command && !packet.intent);
        if(is("uart_delayed_stop"))CHECK(tick>=120);
        ++commands;
        if(suspension_case()) {
            /* Gateway RX forwarding does not wait for a peer-session/RF-hold clear. */
            if(iteration>95) ++post_recovery_commands;
        }
    }
#ifdef BRIDGE_UART_PACKET_HOOK
    BRIDGE_UART_PACKET_HOOK(&packet);
#endif
    if(integration()){
        bool was=controller.authorized;unsigned starts=controller.starts;
        bool deliver=!(is("recovery_stop_lost") && packet.type==ICR_STOP);
#ifdef BRIDGE_SKIP_UART
        if(BRIDGE_SKIP_UART(&packet))deliver=false;
#endif
        if(deliver)
            (void)icr_receive(&controller,&packet,tick);
        if(packet.type==ICR_STOP && deliver){
            CHECK(!controller.authorized && !controller.command);
            if(was && controller.starts==1)++revocations;
        }
        if(controller.starts>starts && controller.starts>1){if(!rf_contract())CHECK(tick>=381);++restarts;}
    }
    return (int)n;
}
void mock_log(const char *tag,const char *fmt,...)
{ CHECK(strcmp(tag,"b_lite_bridge")==0);(void)fmt;++log_count;log_at=tick;CHECK(bridge.fault);CHECK((link_faults && tick>=notice_done) || (uint32_t)(tick-fault_at)>=ICR_TIMEOUT_MS); }
void vTaskDelay(unsigned n)
{
#ifdef BRIDGE_TRACE_HOOK
    BRIDGE_TRACE_HOOK();
#endif
    CHECK(n==1);++iteration;++tick;rf_once=false;
    if(integration()){
        icr_tick(&controller,tick);
        if(!rf_contract()){
        uint32_t press=is("recovery_stop_lost")?391u:331u;
        uint32_t move=is("recovery_stop_lost")?451u:381u;
        uint32_t release=is("recovery_stop_lost")?521u:451u;
        bool high=tick<51 || (tick>=271 && tick<press) || tick>=release;
        uint8_t command=(tick>=101 && tick<271) || (tick>=move && tick<release)?1u:0u;
        icr_hand_input(&publisher,high,true,false,command,tick,tick);
        if(iteration==151){CHECK(controller.authorized && controller.starts==1);event_kind=UART_FRAME_ERR;}
        if((is("recovery_repeated") && iteration>=152 && iteration<=231) ||
           (is("recovery_persistent") && iteration>=152))event_kind=UART_PARITY_ERR;
        if(iteration>160 && iteration<381 && !(is("recovery_stop_lost") && tick<300))CHECK(!controller.authorized);
        if(iteration==300 && is("recovery_stop_lost"))CHECK(!controller.authorized && controller.comm_soft==1 && controller.session!=session);
        }
    }
#ifdef BRIDGE_RUNTIME_HOOK
    BRIDGE_RUNTIME_HOOK();
#endif
    if(iteration==5 && !injection_done) {
        injection_done=true;
        if(is("event_queue") || is("hard_then_line")) queue_size=32;
        if(line_case() || is("first_cause") || is("flush_fail") || is("flush_fail_late") || is("soft_then_hard")){
            event_kind=is("uart_parity")?UART_PARITY_ERR:is("uart_break")?UART_BREAK:
                is("uart_data_break")?UART_DATA_BREAK:UART_FRAME_ERR;
            status_frame(false,true); /* Corrupted queued bytes must be discarded. */
            bridge.pending=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=session,.bridge=20,.hand=30,
                .seq=999,.intent=99,.flags=ICR_VALID|ICR_ENABLE|ICR_PRESS,.command=1};bridge.have_pending=true;
            if(is("uart_delayed_stop"))busy_until=70;
        }
        if(is("fifo"))event_kind=UART_FIFO_OVF;
        if(is("buffer_full"))event_kind=UART_BUFFER_FULL;
        if(is("unknown_event"))event_kind=UART_PATTERN_DET;
        if(is("line_and_fifo")){event_kind=UART_FRAME_ERR;event_second=UART_FIFO_OVF;}
        if(is("rx_residence")) { tick+=21;status_frame(false,false); }
        if(is("uart_corrupt")) status_frame(false,true);
        if(is("uart_partial")) status_frame(true,false);
        if(is("rf_link")) { radio_healthy=false;g_rf_link_status.timeouts=1; }
    }
    if((is("uart_repeated") && iteration>=6 && iteration<=65) ||
       (is("uart_persistent") && iteration>=6))event_kind=UART_FRAME_ERR;
    if(is("soft_then_hard") && iteration==10)queue_size=32;
    if(is("hard_then_line") && iteration==10)event_kind=UART_FRAME_ERR;
    if(is("first_cause") && iteration==10) radio_healthy=false;
    if(suspension_case() && iteration==65) {
        g_rf_link_status.suspensions=1;g_rf_link_status.timeouts=1;
        g_rf_link_status.tx_suspended=!is("suspend_same_loop") && !is("suspend_no_session");
    }
    if(suspension_case() && iteration==95 && !is("suspend_missing")) {
        g_rf_link_status.tx_suspended=false;g_rf_link_status.recovered=1;
        if(is("suspend_integrity")) { radio_healthy=false;g_rf_link_status.overflow=1; }
    }
    if(is("suspend_repeated") && iteration==150) {
        ++g_rf_link_status.suspensions;++g_rf_link_status.timeouts;
        /* Already consumed late callback: independent source stays usable. */
        ++g_rf_link_status.recovered;
    }
    if(is("session") && iteration==90) { ++session;status_frame(false,false); }
    if(tick%40u==0 && !is("unbound") && !(is("recovery_silence") && iteration>=151)
#ifdef BRIDGE_STATUS_ALLOWED
       && BRIDGE_STATUS_ALLOWED()
#endif
       )status_frame(false,false);
    if(iteration>160 && is("recovery_stop_lost") && iteration<381 && controller.authorized)
        CHECK(tick<300); /* Genuine source timeout remains the fallback for a lost STOP. */
    if(iteration>500 && integration() && old_move.session){
        uint32_t accepted=controller.accepted;old_move.seq+=100;
        CHECK(!icr_receive(&controller,&old_move,tick));CHECK(controller.accepted==accepted);
    }
    if(iteration>=(integration()?650u:300u)) longjmp(done,1);
}
int main(int argc,char **argv)
{
    assert(argc==2);scenario=argv[1];
    if(integration()){icr_init(&controller,session);icr_hand_init(&publisher,30);}
    if(setjmp(done)==0) app_main();
    CHECK(hellos>=(is("uart_persistent")?1u:2u)); /* Persistent STOP has priority over HELLO. */
    if(hard_case()) { CHECK(bridge.fault && link_faults>=1 && log_count==1); }
    else if(is("uart_persistent") || is("uart_no_neutral") || is("uart_stale_status") || is("uart_old_beacon")){
        CHECK(!bridge.fault && !commands && uart_recovery.active && !uart_recovery.resyncs);
    }else { CHECK(!bridge.fault && commands>=5); }
    if(is("unbound"))CHECK(commands>=10 && rf_statuses==0);
    else if(is("suspend_missing"))CHECK(stops==0 && rf_statuses>0 && post_recovery_commands>0);
    else if(!hard_case() && !is("uart_persistent"))CHECK(rf_statuses>=2);
    if(is("suspend_no_session"))CHECK(stops==0 && session==10 && post_recovery_commands>0);
    if(is("uart_corrupt"))CHECK(stops>=1 && !bridge.fault);
    if(line_case()){
        CHECK(stops>=1 && flushes>=1 && discarded_bytes>=49);
        if(!is("uart_persistent") && !is("uart_no_neutral") && !is("uart_stale_status") && !is("uart_old_beacon"))CHECK(uart_recovery.resyncs==1 && flushes>=2);
    }
    if(is("hard_then_line") || is("soft_then_hard"))CHECK(fault_reason==1);
    if(is("line_and_fifo"))CHECK(fault_reason==2 && !flushes);
    if(is("first_cause"))CHECK(fault_reason==5);
    if(integration()){
        CHECK(!controller.authorized && !controller.command && !controller.fault && !bridge.fault);
        if(is("recovery_persistent") || is("recovery_silence"))CHECK(controller.starts==1 && !restarts && uart_recovery.active);
        else CHECK(controller.starts==2 && restarts==1 && !uart_recovery.active && uart_recovery.resyncs==1);
        if(!is("recovery_stop_lost"))CHECK(revocations==1);
    }
    (void)diag_count;(void)log_at;(void)last_uart_type;(void)first_log;
    printf("PASS B-Lite actual Bridge %s: %u checks HELLO=%u source=%u RFstatus=%u fault=%u\n",scenario,checks,hellos,commands,rf_statuses,bridge.fault);return 0;
}

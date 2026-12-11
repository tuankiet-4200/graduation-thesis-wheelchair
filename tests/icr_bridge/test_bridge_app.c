/* Actual Bridge ICR entry point; all UART/RF/clock operations below are fakes.
 * One scenario per process prevents hidden reset/reuse of production statics. */
#include "idf_shim.h"
#include "icr.h"
#include "espnow_link.h"
#include <assert.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "../../firmware/esp32_bridge/main/app_icr.c"
static jmp_buf done;
static const char *scenario;
static unsigned checks,iteration,log_count,diag_count,link_faults,commands,rf_statuses,stops,post_recovery_commands;
static uint32_t tick=1,busy_until,notice_done,log_at;
static uint64_t session=10;
static uint8_t rx[512];static size_t rx_n;
static bool injection_done,radio_healthy=true,rf_once;
static int event_kind=-1;
static unsigned queue_size;
static uint32_t last_rf_seq;
static uint8_t last_uart_type;
static char first_log[700];
volatile rl_status_t g_rf_link_status;
#define CHECK(x) do { ++checks;if(!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",scenario,__LINE__,#x);assert(x); } } while(0)
static bool is(const char *s) { return strcmp(scenario,s)==0; }
static bool suspension_case(void) { return strncmp(scenario,"suspend_",8)==0; }
int64_t esp_timer_get_time(void) { return (int64_t)tick*1000; }
void bootloader_random_enable(void) {}
void bootloader_random_disable(void) {}
void esp_fill_random(void *out,size_t n) { uint64_t id=20;CHECK(n==sizeof id);memcpy(out,&id,n); }
bool rl_init(uint8_t peer[6]) { memset(peer,2,6);return true; }
void rl_poll(uint32_t now) { (void)now; }
bool rl_healthy(void) { return radio_healthy; }
bool rl_idle(void) { return radio_healthy && !g_rf_link_status.tx_suspended; }
bool rl_send_raw(const uint8_t *raw,size_t n,uint32_t now)
{ (void)now;icr_packet_t p;CHECK(icr_decode(raw,n,&p) && p.type==ICR_STATUS);++rf_statuses;return true; }
void rl_log_diagnostics(const char *tag,const rl_status_t *s,bool *once)
{ CHECK(strcmp(tag,"ICR_BRIDGE_FIRST_FAULT")==0 && s && once);++diag_count; }
static void status_frame(bool partial,bool corrupt)
{
    icr_packet_t p={.type=ICR_STATUS,.source=ICR_STM32,.session=session,.bridge=20,.hand=30,.state=ICR_READY,.beacon=tick};
    uint8_t frame[ICR_FRAME_SIZE];size_t n=icr_frame(&p,frame);CHECK(n==ICR_FRAME_SIZE);
    if(corrupt) frame[20]^=1;
    if(partial) n=8;
    CHECK(rx_n+n<=sizeof rx);memcpy(rx+rx_n,frame,n);rx_n+=n;
}
bool rl_event(rl_event_t *e,uint32_t now)
{
    if(rf_once || !radio_healthy) return false;
    if(tick%20u!=1u && !(is("rf_schema") && iteration==5)) return false;
    rf_once=true;icr_packet_t p={.type=ICR_COMMAND,.source=ICR_HAND,.session=session,.bridge=20,.hand=30,
        .seq=++last_rf_seq,.beacon=now,.flags=ICR_VALID};
    if(is("session") && iteration==90) --p.session;
    if(is("stale_duplicate") && iteration>=80 && iteration<=100) p.seq=1;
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
{ CHECK(p==2 && rx_size==512 && tx_size==0 && q_size==32 && flags==0);*q=(void *)&queue_size;status_frame(false,false);return ESP_OK; }
esp_err_t uart_set_rx_timeout(uart_port_t p,uint8_t n) { CHECK(p==2 && n==2);return ESP_OK; }
esp_err_t uart_enable_intr_mask(uart_port_t p,uint32_t n) { CHECK(p==2 && n==UART_INTR_FRAM_ERR);return ESP_OK; }
unsigned uxQueueMessagesWaiting(QueueHandle_t q) { CHECK(q==(void *)&queue_size);return queue_size; }
int xQueueReceive(QueueHandle_t q,void *e,unsigned wait)
{
    CHECK(q==(void *)&queue_size && !wait);
    if(event_kind>=0) { *(uart_event_t *)e=(uart_event_t){.type=(uart_event_type_t)event_kind};event_kind=-1;return pdTRUE; }
    queue_size=0;return 0;
}
esp_err_t uart_get_buffered_data_len(uart_port_t p,size_t *out)
{
    CHECK(p==2);*out=rx_n;
    if(is("rx_query") && iteration==5) return ESP_ERR_INVALID_STATE;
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
    last_uart_type=packet.type;busy_until=tick+5;
    if(packet.type==ICR_LINK_FAULT) { ++link_faults;notice_done=busy_until; }
    if(packet.type==ICR_STOP) {
        ++stops;
        if(suspension_case() && !is("suspend_no_session")) { ++session;status_frame(false,false); }
    }
    if(packet.type==ICR_COMMAND) {
        ++commands;
        if(suspension_case()) {
            CHECK(!rf_hold && !g_rf_link_status.tx_suspended);
            if(iteration>95) ++post_recovery_commands;
        }
    }
    return (int)n;
}
void mock_log(const char *tag,const char *fmt,...)
{
    CHECK(strcmp(tag,"icr_bridge")==0);++log_count;log_at=tick;
    va_list args;va_start(args,fmt);(void)vsnprintf(first_log,sizeof first_log,fmt,args);va_end(args);
    CHECK(bridge.fault && !bridge.have_pending);
    CHECK((link_faults && tick>=notice_done) || (uint32_t)(tick-g_icr_bridge_fault.at_ms)>=ICR_TIMEOUT_MS);
}
void vTaskDelay(unsigned n)
{
    CHECK(n==1);++iteration;++tick;rf_once=false;
    if(iteration==5 && !injection_done) {
        injection_done=true;
        if(is("event_queue")) queue_size=32;
        if(is("uart_event") || is("first_cause")) event_kind=UART_FRAME_ERR;
        if(is("rx_residence")) { tick+=21;status_frame(false,false); }
        if(is("uart_corrupt")) status_frame(false,true);
        if(is("uart_partial")) status_frame(true,false);
        if(is("rf_link")) { radio_healthy=false;g_rf_link_status.timeouts=1; }
    }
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
        /* Already consumed late callback: counter must still force STOP. */
        ++g_rf_link_status.recovered;
    }
    if(is("session") && iteration==90) { ++session;status_frame(false,false); }
    if(tick%40u==0) status_frame(false,false);
    if(iteration>=300) longjmp(done,1);
}
int main(int argc,char **argv)
{
    assert(argc==2);scenario=argv[1];
    if(setjmp(done)==0) app_main();
    unsigned expected=0;
    if(is("event_queue")) expected=BF_EVENT_QUEUE;
    else if(is("uart_event") || is("first_cause")) expected=BF_UART_EVENT;
    else if(is("rx_query")) expected=BF_RX_QUERY;
    else if(is("rx_residence")) expected=BF_RX_RESIDENCE;
    else if(is("rx_read")) expected=BF_RX_READ;
    else if(is("uart_corrupt")) expected=BF_UART_FRAME;
    else if(is("uart_partial")) expected=BF_UART_PARTIAL;
    else if(is("rf_schema")) expected=BF_RF_SCHEMA;
    else if(is("rf_link") || is("suspend_integrity")) expected=BF_RF_LINK;
    else if(is("tx_short") || is("tx_broken")) expected=BF_UART_TX;
    if(expected) {
        CHECK(bridge.fault && g_icr_bridge_fault.reason==expected);
        CHECK(log_count==1 && diag_count==1);
        CHECK(strstr(first_log,"FIRST_FAULT reason=")!=NULL);
        if(is("tx_broken")) CHECK(link_faults==0 && log_at>=ICR_TIMEOUT_MS);
        else CHECK(link_faults>0 && log_at>=notice_done);
        icr_packet_t direction={.type=ICR_COMMAND,.source=ICR_HAND,.flags=7,.command=1,.intent=1,.seq=99,
            .session=session,.bridge=20,.hand=30,.beacon=tick};
        CHECK(!icr_bridge_receive(&bridge,&direction,tick,tick));
    } else {
        CHECK(!bridge.fault && !log_count && !diag_count && !link_faults);
        if(suspension_case()) {
            CHECK(stops==(is("suspend_repeated")?2u:1u));
            CHECK(commands>0 && rf_statuses>0 && !bridge.have_pending);
            if(is("suspend_missing") || is("suspend_no_session")) {
                CHECK(rf_hold && post_recovery_commands==0);
            } else CHECK(!rf_hold && post_recovery_commands>5);
        } else CHECK(commands>5 && rf_statuses>2);
        if(is("session")) CHECK(bridge.status.session==11);
        if(is("stale_duplicate")) CHECK(bridge.rejected>0);
    }
    (void)last_uart_type;
    printf("ICR actual Bridge entry %s PASS, %u checks; first_reason=%lu LINK_FAULT=%u logs=%u\n",
        scenario,checks,(unsigned long)g_icr_bridge_fault.reason,link_faults,log_count);
    return 0;
}

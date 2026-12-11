#include "sdkconfig.h"
#include "icr.h"
#include "espnow_link.h"
#include "driver/uart.h"
#include "hal/uart_ll.h"
#include "esp_random.h"
#include "bootloader_random.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if !CONFIG_ICR_ENABLED || !CONFIG_BRIDGE_BOARD_CONFIRMED || CONFIG_BRIDGE_UART_PORT != 2 || CONFIG_BRIDGE_UART_TX_GPIO != 17 || CONFIG_BRIDGE_UART_RX_GPIO != 16 || CONFIG_FREERTOS_HZ != 1000
#error ICR_requires_confirmed_Bridge_UART2_and_1000Hz_tick
#endif
static icr_bridge_t bridge;
volatile icr_bridge_t g_icr_bridge;
static icr_parser_t parser;
static QueueHandle_t events;
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
/* First cause only. Diagnostic snapshot never participates in authorization. */
enum { BF_EVENT_QUEUE=1, BF_UART_EVENT, BF_RX_QUERY, BF_RX_RESIDENCE,
       BF_RX_READ, BF_UART_FRAME, BF_UART_PARTIAL, BF_RF_SCHEMA,
       BF_RF_LINK, BF_UART_TX };
typedef struct {
    uint32_t reason, at_ms;
    int32_t detail;
    rl_status_t rf;
} icr_bridge_fault_t;
volatile icr_bridge_fault_t g_icr_bridge_fault;
static bool fault_notice_submitted, fault_reported;
/* TX interruption: one sticky STOP, then wait for the STM32 session rotation.
 * This is not a transport integrity latch. Never forward cached movement while
 * the callback is unknown or before the STOP has revoked the old session. */
static uint32_t rf_suspensions;
static uint64_t stopped_session;
static bool rf_hold, stop_submitted;
static void rf_interruption(void)
{
    uint32_t count=g_rf_link_status.suspensions;
    if(count==rf_suspensions) return;
    rf_suspensions=count;rf_hold=true;stop_submitted=false;
    bridge.have_pending=false;
    if(!bridge.fault) {
        bridge.have_stop=true;
        bridge.stop=(icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE,.bridge=bridge.id};
    }
}
static void fail(uint32_t reason,int32_t detail)
{
    if(!bridge.fault) {
        g_icr_bridge_fault=(icr_bridge_fault_t){.reason=reason,.at_ms=ms(),
            .detail=detail,.rf=g_rf_link_status};
    }
    icr_bridge_fault(&bridge);
}
static void report_fault(void)
{
    if(!bridge.fault || fault_reported) return;
    bool delivered=fault_notice_submitted && uart_wait_tx_done(UART_NUM_2,0)==ESP_OK;
    /* Do not let console output delay the first safe-off notification. If UART
     * itself is broken, allow a report only after the unchanged200ms watchdog
     * bound; no Hand movement is forwarded after the fault was latched. */
    if(!delivered && (uint32_t)(ms()-g_icr_bridge_fault.at_ms)<ICR_TIMEOUT_MS) return;
    fault_reported=true;
    icr_bridge_fault_t f=g_icr_bridge_fault;
    ESP_LOGE("icr_bridge","FIRST_FAULT reason=%lu detail=%ld at_ms=%lu notified=%u RF timeout/overflow/badcb/senderr/badlen/stale=%lu/%lu/%lu/%lu/%lu/%lu",
        (unsigned long)f.reason,(long)f.detail,(unsigned long)f.at_ms,(unsigned)delivered,
        (unsigned long)f.rf.timeouts,(unsigned long)f.rf.overflow,
        (unsigned long)f.rf.diagnostic.callback.bad,(unsigned long)f.rf.send_errors,
        (unsigned long)f.rf.bad_length,(unsigned long)f.rf.stale);
    bool logged=false;rl_log_diagnostics("ICR_BRIDGE_FIRST_FAULT",&f.rf,&logged);
}
void app_main(void)
{
    uint64_t id=0;bootloader_random_enable();
    for(unsigned i=0;i<4 && !id;++i) esp_fill_random(&id,sizeof id);
    bootloader_random_disable();if(!id) return;
    uint8_t peer[6];if(!rl_init(peer)) return;
    const uart_config_t c={.baud_rate=115200,.data_bits=UART_DATA_8_BITS,.parity=UART_PARITY_DISABLE,
        .stop_bits=UART_STOP_BITS_1,.flow_ctrl=UART_HW_FLOWCTRL_DISABLE,.source_clk=UART_SCLK_DEFAULT};
    if(uart_param_config(UART_NUM_2,&c)!=ESP_OK || uart_set_pin(UART_NUM_2,17,16,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)!=ESP_OK ||
        uart_driver_install(UART_NUM_2,512,0,32,&events,0)!=ESP_OK) return;
    if(uart_set_rx_timeout(UART_NUM_2,2)!=ESP_OK || uart_enable_intr_mask(UART_NUM_2,UART_INTR_FRAM_ERR)!=ESP_OK) return;
    icr_bridge_init(&bridge,id);
    ESP_LOGI("icr_bridge","ICR_B1_BRIDGE HAND only; boot=%016llx",(unsigned long long)id);
    uint32_t hello_at=ms()-100u,rf_at=ms()-ICR_STATUS_MS,last_service=ms();
    for(;;) {
        uint32_t now=ms();
        if(uxQueueMessagesWaiting(events)>=32u) fail(BF_EVENT_QUEUE,32);
        uart_event_t e;
        for(unsigned i=0;i<32 && xQueueReceive(events,&e,0)==pdTRUE;++i)
            if(e.type!=UART_DATA) fail(BF_UART_EVENT,(int32_t)e.type);
        size_t pending=0;
        if(uart_get_buffered_data_len(UART_NUM_2,&pending)!=ESP_OK) fail(BF_RX_QUERY,0);
        if(pending && (uint32_t)(now-last_service)>ICR_QUEUE_MS)
            fail(BF_RX_RESIDENCE,(int32_t)(now-last_service));
        last_service=now;
        uint8_t bytes[ICR_UART_SLICE];int n=uart_read_bytes(UART_NUM_2,bytes,sizeof bytes,0);
        if(n<0) fail(BF_RX_READ,n);
        for(int i=0;i<n;++i) {
            icr_packet_t p;int result=icr_parse(&parser,bytes[i],now,&p);
            if(result>0) icr_bridge_status(&bridge,&p,now);
            else if(result<0) fail(BF_UART_FRAME,result);
        }
        if(icr_expire(&parser,ms())<0) fail(BF_UART_PARTIAL,0);
        rl_poll(ms());rf_interruption();rl_event_t rf;
        for(unsigned i=0;i<RL_EVENTS && rl_event(&rf,ms());++i) {
            icr_packet_t p;
            if(!rf.tx) {
                if(icr_decode(rf.raw,rf.length,&p)) {
                    if(!rf_hold || p.type==ICR_STOP) (void)icr_bridge_receive(&bridge,&p,rf.at_ms,ms());
                    else ++bridge.rejected;
                }
                else fail(BF_RF_SCHEMA,(int32_t)rf.length);
            }
        }
        rf_interruption();
        if(!rl_healthy() && !bridge.fault) fail(BF_RF_LINK,0);
        if(rf_hold && stop_submitted && !g_rf_link_status.tx_suspended &&
            bridge.have_status && bridge.status.session!=stopped_session &&
            (uint32_t)(ms()-bridge.status_at)<ICR_TIMEOUT_MS &&
            uart_wait_tx_done(UART_NUM_2,0)==ESP_OK) rf_hold=false;
        report_fault();
        /* No TX ring/cache: only submit one whole frame when previous FIFO is idle. */
        if(uart_wait_tx_done(UART_NUM_2,0)==ESP_OK) {
            icr_packet_t p;bool send=icr_bridge_take(&bridge,ms(),&p);
            if(!send && !bridge.fault && !rf_hold && (uint32_t)(ms()-hello_at)>=100u) {
                p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=id};hello_at=ms();send=true;
            }
            if(send) {
                uint8_t frame[ICR_FRAME_SIZE];size_t length=icr_frame(&p,frame);
                if(!length || uart_tx_chars(UART_NUM_2,(const char *)frame,(uint32_t)length)!=(int)length)
                    fail(BF_UART_TX,(int32_t)length);
                else if(p.type==ICR_LINK_FAULT) fault_notice_submitted=true;
                else if(rf_hold && p.type==ICR_STOP) {
                    stopped_session=bridge.have_status?bridge.status.session:0;
                    stop_submitted=true;
                }
            }
        }
        if(bridge.have_status && !bridge.fault && (uint32_t)(ms()-bridge.status_at)<ICR_TIMEOUT_MS &&
            (uint32_t)(ms()-rf_at)>=ICR_STATUS_MS && rl_idle()) {
            uint8_t raw[ICR_RAW_SIZE];
            if(icr_encode(&bridge.status,raw)) (void)rl_send_raw(raw,sizeof raw,ms());
            rf_at=ms();
        }
        g_icr_bridge=bridge;vTaskDelay(1);
    }
}

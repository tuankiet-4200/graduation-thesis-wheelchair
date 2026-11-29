#include "rf_bench.h"
#include "sdkconfig.h"
#include "esp_idf_version.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_now.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include <string.h>

#if !CONFIG_IDF_TARGET_ESP32 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5,4,1)
#error "Audit ESP-NOW callback/ownership APIs before changing target or SDK"
#endif
volatile rb_status_t g_rf_bench_status;
static const char *TAG="rf_m42a";
#ifdef CONFIG_RF_BENCH_ENABLED
typedef struct {
    bool tx, success;
    uint8_t src[6], dest[6], channel;
    int8_t rssi;
    uint16_t length;
    uint32_t at_ms, ticket;
    uint8_t raw[PROTO_RAW_MAX];
} event_t;
static rb_core_t core;
static uint8_t local_mac[6];
static StaticQueue_t queue_control;
static uint8_t queue_storage[RB_EVENT_CAPACITY*sizeof(event_t)];
static QueueHandle_t events;
static StaticTask_t task_control;
static StackType_t task_stack[4096/sizeof(StackType_t)];
static StaticQueue_t log_control;
static uint8_t log_storage[sizeof(rb_status_t)];
static QueueHandle_t log_queue;
static StaticTask_t log_task_control;
static StackType_t log_stack[4096/sizeof(StackType_t)];
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
/* Only these callback-shared flags/ticket use mux. Codec, logging and SDK calls
 * never execute inside mux. Queue publication synchronizes copied metadata. */
static bool overflow, callback_bad, callback_waiting;
static uint32_t callback_ticket;

static uint32_t now_ms(void)
{ return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void enqueue(const event_t *e)
{
    if (xQueueSend(events,e,0)!=pdTRUE) {
        portENTER_CRITICAL(&mux); overflow=true; portEXIT_CRITICAL(&mux);
    }
}
static void receive_cb(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    event_t e={.at_ms=now_ms()};
    if (info==NULL || info->src_addr==NULL || info->des_addr==NULL) return;
    memcpy(e.src,info->src_addr,6); memcpy(e.dest,info->des_addr,6);
    if (info->rx_ctrl!=NULL) { e.rssi=info->rx_ctrl->rssi; e.channel=info->rx_ctrl->channel; }
    /* Invalid length is represented without copying untrusted-size data. */
    if (len>=PROTO_RAW_MIN && len<=PROTO_RAW_MAX && data!=NULL) {
        e.length=(uint16_t)len; memcpy(e.raw,data,(size_t)len);
    }
    enqueue(&e);
}
static void send_cb(const uint8_t *mac, esp_now_send_status_t status)
{
    event_t e={.tx=true,.success=status==ESP_NOW_SEND_SUCCESS,.at_ms=now_ms()};
    portENTER_CRITICAL(&mux);
    if (!callback_waiting || mac==NULL || memcmp(mac,core.peer,6)!=0) callback_bad=true;
    e.ticket=callback_ticket;
    callback_waiting=false;
    portEXIT_CRITICAL(&mux);
    enqueue(&e);
}
static void status_log(const rb_status_t *s)
{
    ESP_LOGI(TAG,"role=%s fault=%u TX=%lu MACok/fail=%lu/%lu RXvalid=%lu replies=%lu lastseq/reply=%lu/%lu session=%016llx",
        core.hand?"HAND":"BRIDGE",(unsigned)s->fault,(unsigned long)s->tx_started,
        (unsigned long)s->tx_mac_ok,(unsigned long)s->tx_mac_fail,
        (unsigned long)s->rx_valid,(unsigned long)s->replies,
        (unsigned long)s->last_seq,(unsigned long)s->last_reply_seq,
        (unsigned long long)s->session_id);
    ESP_LOGI(TAG,"reject peer/len/packet/dup/order/session/echo/age=%lu/%lu/%lu/%lu/%lu/%lu/%lu/%lu overflow=%lu senderr=%lu TXtimeout=%lu replytimeout=%lu stale_cb=%lu",
        (unsigned long)s->bad_peer,(unsigned long)s->bad_length,(unsigned long)s->bad_packet,
        (unsigned long)s->duplicate,(unsigned long)s->reordered,(unsigned long)s->wrong_session,
        (unsigned long)s->wrong_reply,(unsigned long)s->stale_rx,(unsigned long)s->overflow,
        (unsigned long)s->send_errors,(unsigned long)s->tx_timeouts,
        (unsigned long)s->reply_timeouts,(unsigned long)s->stale_callbacks);
}
static void logger(void *unused)
{
    (void)unused;
    rb_status_t snapshot;
    for (;;) if (xQueueReceive(log_queue,&snapshot,portMAX_DELAY)==pdTRUE) status_log(&snapshot);
}
static void owner(void *unused)
{
    (void)unused;
    uint32_t logged=now_ms();
    bool fault_logged=false;
    for (;;) {
        bool ov, bad;
        portENTER_CRITICAL(&mux); ov=overflow; bad=callback_bad; portEXIT_CRITICAL(&mux);
        if (ov && core.status.overflow==0) { ++core.status.overflow; rb_fault(&core,RB_QUEUE_OVERFLOW); }
        if (bad) rb_fault(&core,RB_CALLBACK_ERROR);
        uint32_t now=now_ms();
        /* Deadline checked before consuming delayed callbacks. Timeout cannot
         * be erased by a callback queued while owner was stalled. */
        rb_poll(&core,now);
        event_t e;
        for (unsigned i=0;i<RB_EVENT_CAPACITY && xQueueReceive(events,&e,0)==pdTRUE;++i) {
            if (e.tx) rb_complete(&core,e.ticket,e.success);
            else if (memcmp(e.dest,local_mac,6)!=0 || e.channel!=CONFIG_RF_BENCH_CHANNEL) {
                ++core.status.bad_peer;
            } else rb_receive(&core,e.src,e.raw,e.length,e.at_ms,now_ms());
        }
        const uint8_t *raw;
        size_t len;
        uint32_t ticket;
        /* Overflow/invalid callback may have arrived during the drain. */
        portENTER_CRITICAL(&mux); ov=overflow; bad=callback_bad; portEXIT_CRITICAL(&mux);
        if (ov) rb_fault(&core,RB_QUEUE_OVERFLOW);
        if (bad) rb_fault(&core,RB_CALLBACK_ERROR);
        if (rb_take_tx(&core,now_ms(),&raw,&len,&ticket)) {
            portENTER_CRITICAL(&mux);
            callback_ticket=ticket; callback_waiting=true;
            portEXIT_CRITICAL(&mux);
            esp_err_t err=esp_now_send(core.peer,raw,len);
            rb_send_result(&core,err==ESP_OK);
            /* Any immediate error quarantines this adapter. It is never
             * restarted in-place; callback ambiguity requires full reset. */
        }
        g_rf_bench_status=core.status; /* Owner only; Suspend for coherent read. */
        now=now_ms();
        if ((uint32_t)(now-logged)>=1000u || (core.status.fault!=RB_OK && !fault_logged)) {
            /* Console transmission never blocks the RF owner or UART owner. */
            (void)xQueueOverwrite(log_queue,&core.status);
            logged=now; fault_logged=core.status.fault!=RB_OK;
        }
        vTaskDelay(pdMS_TO_TICKS(1));
    }
}
#endif

void rf_bench_start(bool hand, uint64_t boot_id)
{
#ifndef CONFIG_RF_BENCH_ENABLED
    (void)hand; (void)boot_id;
    ESP_LOGI(TAG,"disabled; UART baseline unchanged");
#else
    uint8_t peer[6];
    esp_err_t err=esp_read_mac(local_mac,ESP_MAC_WIFI_STA);
    if (err!=ESP_OK) { ESP_LOGE(TAG,"MAC read failed: %s",esp_err_to_name(err)); return; }
    ESP_LOGI(TAG,"role=%s STA=" MACSTR " channel=%d UNENCRYPTED BENCH ONLY boot=%016llx",
        hand?"HAND":"BRIDGE",MAC2STR(local_mac),CONFIG_RF_BENCH_CHANNEL,(unsigned long long)boot_id);
    if (!rb_mac_parse(CONFIG_RF_BENCH_PEER_MAC,peer) || memcmp(peer,local_mac,6)==0) {
        ESP_LOGW(TAG,"peer unset/invalid/self: discovery only, no Wi-Fi TX; configure actual other STA MAC"); return;
    }
    if (!rb_init(&core,hand,boot_id,peer,now_ms())) { ESP_LOGE(TAG,"core init refused"); return; }
    events=xQueueCreateStatic(RB_EVENT_CAPACITY,sizeof(event_t),queue_storage,&queue_control);
    log_queue=xQueueCreateStatic(1,sizeof(rb_status_t),log_storage,&log_control);
    if (events==NULL || log_queue==NULL) { ESP_LOGE(TAG,"queue init failed"); return; }
    /* Caller must finish SAR entropy collection BEFORE this function starts
     * Wi-Fi. No nvs_flash_erase fallback: preserve existing board contents. */
    err=nvs_flash_init();
    if (err==ESP_OK) err=esp_netif_init();
    if (err==ESP_OK) err=esp_event_loop_create_default();
    wifi_init_config_t wifi=WIFI_INIT_CONFIG_DEFAULT();
    if (err==ESP_OK) err=esp_wifi_init(&wifi);
    if (err==ESP_OK) err=esp_wifi_set_storage(WIFI_STORAGE_RAM);
    if (err==ESP_OK) err=esp_wifi_set_mode(WIFI_MODE_STA);
    if (err==ESP_OK) err=esp_wifi_start();
    if (err==ESP_OK) err=esp_wifi_set_channel(CONFIG_RF_BENCH_CHANNEL,WIFI_SECOND_CHAN_NONE);
    if (err==ESP_OK) err=esp_wifi_set_ps(WIFI_PS_NONE);
    uint8_t channel=0;
    wifi_second_chan_t secondary=WIFI_SECOND_CHAN_NONE;
    if (err==ESP_OK) err=esp_wifi_get_channel(&channel,&secondary);
    if (err==ESP_OK && channel!=CONFIG_RF_BENCH_CHANNEL) err=ESP_ERR_INVALID_STATE;
    if (err==ESP_OK) err=esp_wifi_get_mac(WIFI_IF_STA,local_mac);
    if (err==ESP_OK) err=esp_now_init();
    esp_now_peer_info_t p={.channel=CONFIG_RF_BENCH_CHANNEL,.ifidx=WIFI_IF_STA,.encrypt=false};
    memcpy(p.peer_addr,peer,6);
    if (err==ESP_OK) err=esp_now_add_peer(&p);
    if (err==ESP_OK) err=esp_now_register_recv_cb(receive_cb);
    if (err==ESP_OK) err=esp_now_register_send_cb(send_cb);
    if (err!=ESP_OK) {
        rb_fault(&core,RB_SEND_ERROR); g_rf_bench_status=core.status;
        ESP_LOGE(TAG,"RF HOLD init=%s; reset after fixing configuration",esp_err_to_name(err)); return;
    }
    ESP_LOGI(TAG,"ready local=" MACSTR " peer=" MACSTR " STA channel=%u raw REPORT/echo only, NO UART forwarding",
             MAC2STR(local_mac),MAC2STR(peer),(unsigned)channel);
    if (xTaskCreateStatic(logger,"rf_log",sizeof log_stack,NULL,1,log_stack,&log_task_control)==NULL) {
        rb_fault(&core,RB_SEND_ERROR); g_rf_bench_status=core.status;
        ESP_LOGE(TAG,"RF HOLD logger creation failed"); return;
    }
    if (xTaskCreateStatic(owner,"rf_bench",sizeof task_stack,NULL,3,task_stack,&task_control)==NULL) {
        rb_fault(&core,RB_SEND_ERROR); g_rf_bench_status=core.status;
        ESP_LOGE(TAG,"RF HOLD owner creation failed");
    }
#endif
}

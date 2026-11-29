#include "espnow_link.h"
#include "sdkconfig.h"
#include "esp_idf_version.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_wifi.h"
#include "esp_now.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <string.h>
#if !CONFIG_IDF_TARGET_ESP32 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5,4,1)
#error "Audit target/SDK before changing ESP-NOW APIs"
#endif
#if defined(CONFIG_RF_POLICY_ENABLED) && defined(CONFIG_RF_BENCH_ENABLED)
#error "Production policy and bench echo are mutually exclusive"
#endif
volatile rl_status_t g_rf_link_status;
static rl_status_t status;
static rl_tx_t tx;
static uint8_t peer[6], local[6];
static StaticQueue_t queue_control;
static uint8_t queue_storage[RL_EVENTS*sizeof(rl_event_t)];
static QueueHandle_t queue;
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
static bool overflow, bad_callback, waiting;
static uint32_t cb_ticket, bad_peer, bad_length;
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void push(const rl_event_t *e)
{
    if (xQueueSend(queue,e,0)!=pdTRUE) {
        portENTER_CRITICAL(&mux); overflow=true; portEXIT_CRITICAL(&mux);
    }
}
static void receive_cb(const esp_now_recv_info_t *info, const uint8_t *raw, int n)
{
    if (info==NULL || info->src_addr==NULL || info->des_addr==NULL) return;
    if (memcmp(info->src_addr,peer,6)!=0 || memcmp(info->des_addr,local,6)!=0 ||
        info->rx_ctrl==NULL || info->rx_ctrl->channel!=CONFIG_RF_POLICY_CHANNEL) {
        portENTER_CRITICAL(&mux); ++bad_peer; portEXIT_CRITICAL(&mux); return;
    }
    if (raw==NULL || n<(int)PROTO_RAW_MIN || n>(int)PROTO_RAW_MAX) {
        portENTER_CRITICAL(&mux); ++bad_length; portEXIT_CRITICAL(&mux); return;
    }
    rl_event_t e={.length=(size_t)n,.at_ms=ms()};
    memcpy(e.peer,info->src_addr,6); memcpy(e.raw,raw,(size_t)n); push(&e);
}
static void sent_cb(const uint8_t *mac, esp_now_send_status_t result)
{
    rl_event_t e={.tx=true,.success=result==ESP_NOW_SEND_SUCCESS,.at_ms=ms()};
    portENTER_CRITICAL(&mux);
    if (!waiting || mac==NULL || memcmp(mac,peer,6)!=0) bad_callback=true;
    e.ticket=cb_ticket; waiting=false;
    portEXIT_CRITICAL(&mux); push(&e);
}
static bool parse_peer(const char *s)
{
    const char *digits="0123456789abcdef";
    if (strlen(s)!=17) return false;
    uint8_t any=0;
    for (unsigned i=0;i<6;++i) {
        unsigned value=0;
        for (unsigned j=0;j<2;++j) {
            char c=s[3*i+j]; if(c>='A' && c<='F') c=(char)(c-'A'+'a');
            const char *d=strchr(digits,c);
            if (c=='\0' || d==NULL) return false;
            value=value*16u+(unsigned)(d-digits);
        }
        if (i<5 && s[3*i+2]!=':') return false;
        peer[i]=(uint8_t)value; any|=peer[i];
    }
    return any && !(peer[0]&1u) && memcmp(peer,local,6)!=0;
}
bool rl_init(uint8_t out[6])
{
    if (out==NULL || queue!=NULL) return false;
    esp_err_t e=esp_read_mac(local,ESP_MAC_WIFI_STA);
    if (e!=ESP_OK) return false;
    ESP_LOGI("rf_m42b","STA=" MACSTR " channel=%d; UNENCRYPTED NO-MOTOR integration",MAC2STR(local),CONFIG_RF_POLICY_CHANNEL);
    if (!parse_peer(CONFIG_RF_POLICY_PEER_MAC)) {
        ESP_LOGW("rf_m42b","peer unset/invalid/self: HOLD; configure actual peer STA MAC"); return false;
    }
    queue=xQueueCreateStatic(RL_EVENTS,sizeof(rl_event_t),queue_storage,&queue_control);
    if (queue==NULL) return false;
    e=nvs_flash_init(); /* No automatic erase on failure. */
    if (e==ESP_OK) e=esp_netif_init();
    if (e==ESP_OK) e=esp_event_loop_create_default();
    wifi_init_config_t c=WIFI_INIT_CONFIG_DEFAULT();
    if (e==ESP_OK) e=esp_wifi_init(&c);
    if (e==ESP_OK) e=esp_wifi_set_storage(WIFI_STORAGE_RAM);
    if (e==ESP_OK) e=esp_wifi_set_mode(WIFI_MODE_STA);
    if (e==ESP_OK) e=esp_wifi_start();
    if (e==ESP_OK) e=esp_wifi_set_channel(CONFIG_RF_POLICY_CHANNEL,WIFI_SECOND_CHAN_NONE);
    if (e==ESP_OK) e=esp_wifi_set_ps(WIFI_PS_NONE);
    uint8_t channel=0; wifi_second_chan_t second=WIFI_SECOND_CHAN_NONE;
    if (e==ESP_OK) e=esp_wifi_get_channel(&channel,&second);
    if (e==ESP_OK && channel!=CONFIG_RF_POLICY_CHANNEL) e=ESP_ERR_INVALID_STATE;
    if (e==ESP_OK) e=esp_wifi_get_mac(WIFI_IF_STA,local);
    if (e==ESP_OK) e=esp_now_init();
    esp_now_peer_info_t p={.ifidx=WIFI_IF_STA,.channel=CONFIG_RF_POLICY_CHANNEL,.encrypt=false};
    memcpy(p.peer_addr,peer,6);
    if (e==ESP_OK) e=esp_now_add_peer(&p);
    if (e==ESP_OK) e=esp_now_register_recv_cb(receive_cb);
    if (e==ESP_OK) e=esp_now_register_send_cb(sent_cb);
    status.ready=e==ESP_OK; status.fault=e!=ESP_OK; g_rf_link_status=status;
    if (e!=ESP_OK) { ESP_LOGE("rf_m42b","init HOLD: %s",esp_err_to_name(e)); return false; }
    memcpy(out,peer,6);
    ESP_LOGI("rf_m42b","ready local=" MACSTR " peer=" MACSTR " channel=%u",MAC2STR(local),MAC2STR(peer),(unsigned)channel);
    return true;
}
void rl_poll(uint32_t now)
{
    portENTER_CRITICAL(&mux);
    bool lost=overflow || bad_callback;
    status.overflow=overflow?1u:0u; status.bad_peer=bad_peer; status.bad_length=bad_length;
    portEXIT_CRITICAL(&mux);
    rl_tx_poll(&tx,now);
    if (lost || tx.fault) status.fault=true;
    status.mac_ok=tx.completed; status.mac_fail=tx.mac_fail;
    status.timeouts=tx.timeouts; status.stale=tx.stale;
    g_rf_link_status=status;
}
bool rl_healthy(void) { return status.ready && !status.fault; }
bool rl_idle(void) { return rl_healthy() && !tx.active; }
bool rl_event(rl_event_t *e, uint32_t now)
{
    rl_poll(now);
    if (e==NULL || !rl_healthy() || xQueueReceive(queue,e,0)!=pdTRUE) return false;
    if (e->tx) {
        if (!rl_tx_complete(&tx,e->ticket,e->success)) status.fault=true;
    } else ++status.rx;
    rl_poll(now); return rl_healthy();
}
bool rl_send(const proto_packet_t *p, uint32_t now)
{
    uint8_t raw[PROTO_RAW_MAX]; size_t n;
    rl_poll(now);
    if (!rl_idle() || proto_raw_encode(p,raw,sizeof raw,&n)!=PROTO_OK || !rl_tx_start(&tx,raw,n,now)) return false;
    portENTER_CRITICAL(&mux); cb_ticket=tx.ticket; waiting=true; portEXIT_CRITICAL(&mux);
    ++status.sends;
    if (esp_now_send(peer,tx.raw,tx.length)!=ESP_OK) {
        ++status.send_errors; status.fault=true; tx.fault=true;
    }
    g_rf_link_status=status; return !status.fault;
}

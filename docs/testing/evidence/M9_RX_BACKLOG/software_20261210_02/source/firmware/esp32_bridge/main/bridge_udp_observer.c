#include "bridge_udp_observer.h"
#include "sdkconfig.h"
#include "esp_now.h"
#include "esp_wifi.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <string.h>

volatile go_rx_status_t g_bridge_udp_observation_status;
static go_receiver_t receiver;
static bridge_udp_rf_status_t counters;
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
static bool linked;
static uint8_t ap_channel,peer[6],local_mac[6];
static uint32_t generation;
typedef struct { uint8_t raw[PROTO_RAW_MAX]; size_t length; uint32_t at_ms,generation; } sample_t;
static StaticQueue_t queue_control;
static uint8_t queue_storage[sizeof(sample_t)];
static QueueHandle_t queue;
static bool parse_peer(const char *s)
{
    if(strlen(s)!=17) return false;
    const char *digits="0123456789abcdef";
    uint8_t any=0;
    for(unsigned i=0;i<6;++i) {
        unsigned value=0;
        for(unsigned j=0;j<2;++j) {
            char c=s[3*i+j]; if(c>='A' && c<='F') c=(char)(c-'A'+'a');
            const char *digit=strchr(digits,c);
            if(c=='\0'||digit==NULL) return false;
            value=value*16u+(unsigned)(digit-digits);
        }
        if(i<5 && s[3*i+2]!=':') return false;
        peer[i]=(uint8_t)value; any|=peer[i];
    }
    return any && !(peer[0]&1u);
}
static void receive(const esp_now_recv_info_t *info,const uint8_t *raw,int length)
{
    if(!info || !info->src_addr || !info->des_addr || !info->rx_ctrl) return;
    sample_t sample={0};
    portENTER_CRITICAL(&mux);
    if(!linked || info->rx_ctrl->channel!=ap_channel) {
        ++counters.channel_dropped; portEXIT_CRITICAL(&mux); return;
    }
    if(memcmp(info->src_addr,peer,6)!=0 || memcmp(info->des_addr,local_mac,6)!=0) {
        ++counters.bad_peer; portEXIT_CRITICAL(&mux); return;
    }
    sample.generation=generation;
    portEXIT_CRITICAL(&mux);
    if(!raw || length<(int)PROTO_RAW_MIN || length>(int)PROTO_RAW_MAX) {
        portENTER_CRITICAL(&mux); ++counters.bad_length; portEXIT_CRITICAL(&mux); return;
    }
    if(raw[1]!=PROTO_GESTURE_OBSERVATION) {
        portENTER_CRITICAL(&mux); ++counters.control_dropped; portEXIT_CRITICAL(&mux); return;
    }
    sample.length=(size_t)length; memcpy(sample.raw,raw,sample.length);
    sample.at_ms=(uint32_t)((uint64_t)esp_timer_get_time()/1000u);
    /* Latest mailbox, zero wait. CRC/schema/session/age checked in main task. */
    (void)xQueueOverwrite(queue,&sample);
}
bool bridge_udp_observer_init(void)
{
#ifndef CONFIG_BRIDGE_UDP_ESPNOW_RX
    ESP_LOGW("udp_obs","ESP-NOW RX disabled by configuration"); return false;
#endif
    if(!parse_peer(CONFIG_BRIDGE_UDP_HAND_MAC) || esp_wifi_get_mac(WIFI_IF_STA,local_mac)!=ESP_OK ||
       memcmp(peer,local_mac,6)==0) {
        ESP_LOGW("udp_obs","ESP-NOW RX HOLD: configure actual Hand STA MAC; UDP can still operate"); return false;
    }
    queue=xQueueCreateStatic(1,sizeof(sample_t),queue_storage,&queue_control);
    if(!queue) return false;
    esp_err_t e=esp_now_init();
    esp_now_peer_info_t p={.ifidx=WIFI_IF_STA,.channel=0,.encrypt=false};
    memcpy(p.peer_addr,peer,6); /* channel 0 follows current STA/AP channel. No TX. */
    if(e==ESP_OK) e=esp_now_add_peer(&p);
    if(e==ESP_OK) e=esp_now_register_recv_cb(receive);
    if(e!=ESP_OK) { ESP_LOGE("udp_obs","ESP-NOW RX HOLD: %s",esp_err_to_name(e)); return false; }
    memcpy(receiver.peer,peer,6); counters.ready=true;
    ESP_LOGW("udp_obs","RX_ONLY channel follows AP; Hand must already match; UART_FORWARD=0 APP_TX=0");
    return true;
}
void bridge_udp_observer_invalidate(void)
{
    portENTER_CRITICAL(&mux); ++generation; linked=false; ap_channel=0; portEXIT_CRITICAL(&mux);
    memset(&receiver,0,sizeof receiver); memcpy(receiver.peer,peer,6);
    g_bridge_udp_observation_status=receiver.status;
}
bridge_udp_rf_status_t bridge_udp_observer_poll(bool online,uint8_t channel,uint32_t now)
{
    bool changed;
    portENTER_CRITICAL(&mux);
    changed=linked!=online || ap_channel!=channel;
    if(changed) { ++generation; linked=online; ap_channel=channel; }
    bridge_udp_rf_status_t snapshot=counters;
    portEXIT_CRITICAL(&mux);
    if(changed) {
        memset(&receiver,0,sizeof receiver); memcpy(receiver.peer,peer,6);
    }
    sample_t sample;
    go_poll(&receiver,now);
    if(queue && xQueueReceive(queue,&sample,0)==pdTRUE && online && sample.generation==generation)
        (void)go_receive(&receiver,peer,sample.raw,sample.length,sample.at_ms,now);
    g_bridge_udp_observation_status=receiver.status;
    return snapshot;
}

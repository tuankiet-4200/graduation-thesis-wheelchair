#include "ap_sta.h"
#include "esp_mac.h"
#include "sdkconfig.h"
#include "esp_idf_version.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_log.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include <string.h>
#if !CONFIG_IDF_TARGET_ESP32 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5,4,1)
#error "V5.3.1 audited for ESP32 / ESP-IDF 5.4.1"
#endif
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
static bool started, pending, online;
static uint32_t generation, ip, retry_ms;
static bool attempted;
static uint32_t logged_generation=UINT32_MAX;
static uint32_t observed_generation=UINT32_MAX;
static uint8_t observed_channel,observed_bssid[6];
static void event(void *unused,esp_event_base_t base,int32_t id,void *data)
{
    (void)unused;
    portENTER_CRITICAL(&mux);
    if(base==WIFI_EVENT && id==WIFI_EVENT_STA_START) pending=true;
    else if(base==WIFI_EVENT && id==WIFI_EVENT_STA_DISCONNECTED) {
        online=false; ip=0; pending=true; ++generation;
    } else if(base==IP_EVENT && id==IP_EVENT_STA_GOT_IP && data) {
        const ip_event_got_ip_t *got=data;
        ip=got->ip_info.ip.addr; online=true; pending=false; ++generation;
    } else if(base==IP_EVENT && id==IP_EVENT_STA_LOST_IP) {
        online=false; ip=0; ++generation;
    }
    portEXIT_CRITICAL(&mux);
}
bool ap_sta_init(const char *ssid_text,const char *password_text)
{
    if(started || !ssid_text || !password_text) return false;
    size_t ssid=strlen(ssid_text), password=strlen(password_text);
    if(ssid==0 || ssid>32 || password>63 || (password>0 && password<8)) {
        ESP_LOGE("ap_sta","HOLD: configure SSID (1..32 bytes), password (empty or 8..63); credentials never logged");
        return false;
    }
    esp_err_t e=nvs_flash_init(); /* Preserve NVS: never automatically erase. */
    if(e==ESP_OK) e=esp_netif_init();
    if(e==ESP_OK) e=esp_event_loop_create_default();
    if(e==ESP_OK && esp_netif_create_default_wifi_sta()==NULL) e=ESP_ERR_NO_MEM;
    wifi_init_config_t init=WIFI_INIT_CONFIG_DEFAULT();
    if(e==ESP_OK) e=esp_wifi_init(&init);
    esp_event_handler_instance_t wifi_handler,ip_handler;
    if(e==ESP_OK) e=esp_event_handler_instance_register(WIFI_EVENT,ESP_EVENT_ANY_ID,event,NULL,&wifi_handler);
    if(e==ESP_OK) e=esp_event_handler_instance_register(IP_EVENT,ESP_EVENT_ANY_ID,event,NULL,&ip_handler);
    wifi_config_t config={0};
    memcpy(config.sta.ssid,ssid_text,ssid);
    memcpy(config.sta.password,password_text,password);
    config.sta.threshold.authmode=password?WIFI_AUTH_WPA2_PSK:WIFI_AUTH_OPEN;
    if(e==ESP_OK) e=esp_wifi_set_storage(WIFI_STORAGE_RAM);
    if(e==ESP_OK) e=esp_wifi_set_mode(WIFI_MODE_STA);
    if(e==ESP_OK) e=esp_wifi_set_config(WIFI_IF_STA,&config);
    if(e==ESP_OK) e=esp_wifi_start();
    if(e==ESP_OK) e=esp_wifi_set_ps(WIFI_PS_NONE);
    if(e!=ESP_OK) { ESP_LOGE("ap_sta","init HOLD: %s",esp_err_to_name(e)); return false; }
    started=true;
    ESP_LOGI("ap_sta","STA initialized, AP-selected channel; no fixed-channel call; credentials not logged");
    return true;
}
ap_sta_status_t ap_sta_poll(uint32_t now)
{
    bool connect=false;
    ap_sta_status_t s={0};
    portENTER_CRITICAL(&mux);
    if(pending && (!attempted || (uint32_t)(now-retry_ms)>=2000u)) { pending=false; connect=true; }
    s.online=online; s.generation=generation; s.ip=ip;
    portEXIT_CRITICAL(&mux);
    if(connect) {
        attempted=true; retry_ms=now;
        esp_err_t e=esp_wifi_connect();
        if(e!=ESP_OK) {
            portENTER_CRITICAL(&mux); pending=true; portEXIT_CRITICAL(&mux);
            ESP_LOGW("ap_sta","connect retry queued: %s",esp_err_to_name(e));
        }
    }
    if(s.online) {
        wifi_second_chan_t second=WIFI_SECOND_CHAN_NONE;
        wifi_ap_record_t ap={0};
        if(esp_wifi_get_channel(&s.channel,&second)!=ESP_OK || s.channel==0 ||
           esp_wifi_sta_get_ap_info(&ap)!=ESP_OK) s.online=false;
        if(s.online) {
            memcpy(s.bssid,ap.bssid,6);
            portENTER_CRITICAL(&mux);
            if(generation!=s.generation || !online) {
                s.online=false; s.generation=generation;
            } else if(observed_generation==s.generation &&
                      (observed_channel!=s.channel || memcmp(observed_bssid,s.bssid,6)!=0)) {
                s.generation=++generation; /* driver reports a live channel/roam change */
            }
            portEXIT_CRITICAL(&mux);
            if(s.online) {
                observed_generation=s.generation; observed_channel=s.channel;
                memcpy(observed_bssid,s.bssid,6);
            }
        }
    }
    if(s.generation!=logged_generation) {
        logged_generation=s.generation;
        if(s.online) {
            esp_ip4_addr_t address={.addr=s.ip};
            ESP_LOGI("ap_sta","IP=" IPSTR " channel=%u generation=%lu BSSID=" MACSTR,IP2STR(&address),
                     (unsigned)s.channel,(unsigned long)s.generation,MAC2STR(s.bssid));
            (void)address;
        } else ESP_LOGW("ap_sta","link/IP unavailable generation=%lu; link generation invalidated; retry backoff=2s",
                        (unsigned long)s.generation);
    }
    return s;
}

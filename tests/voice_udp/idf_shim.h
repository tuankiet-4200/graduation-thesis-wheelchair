/* SDK/time fixtures only. No real credentials, MACs or RF evidence. */
#ifndef VOICE_UDP_IDF_SHIM_H
#define VOICE_UDP_IDF_SHIM_H
#include "../hand/idf_shim.h"
#define CONFIG_BRIDGE_UDP_SSID "HOST_TEST_ONLY"
#define CONFIG_BRIDGE_UDP_PASSWORD "fixtureonly"
#define CONFIG_BRIDGE_UDP_HAND_MAC "02:01:02:03:04:05"
#define CONFIG_BRIDGE_UDP_ESPNOW_RX 1
#define ESP_ERR_NO_MEM 2
#define WIFI_AUTH_OPEN 0
#define WIFI_AUTH_WPA2_PSK 3
#define ESP_EVENT_ANY_ID (-1)
#define WIFI_EVENT_STA_START 1
#define WIFI_EVENT_STA_DISCONNECTED 2
#define IP_EVENT_STA_GOT_IP 3
#define IP_EVENT_STA_LOST_IP 4
typedef const char *esp_event_base_t;
extern const char *WIFI_EVENT,*IP_EVENT;
typedef void *esp_event_handler_instance_t;
typedef void (*esp_event_handler_t)(void*,esp_event_base_t,int32_t,void*);
typedef struct { uint32_t addr; } esp_ip4_addr_t;
typedef struct { struct { esp_ip4_addr_t ip; } ip_info; } ip_event_got_ip_t;
typedef struct { struct { uint8_t ssid[32],password[64]; struct { int authmode; } threshold; } sta; } wifi_config_t;
#define IPSTR "mock-ip"
#define IP2STR(p) (void)(p)
void *esp_netif_create_default_wifi_sta(void);
esp_err_t esp_event_handler_instance_register(esp_event_base_t,int32_t,esp_event_handler_t,void*,esp_event_handler_instance_t*);
esp_err_t esp_wifi_set_config(int,const wifi_config_t*);
esp_err_t esp_wifi_connect(void);
typedef struct { uint8_t bssid[6]; } wifi_ap_record_t;
esp_err_t esp_wifi_sta_get_ap_info(wifi_ap_record_t*);
const char *esp_err_to_name(esp_err_t);
#endif

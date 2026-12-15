/* Test-only SDK surface for compiling the ACTUAL espnow_link.c on host.
 * All addresses below are synthetic fixtures, never target configuration. */
#ifndef IDF_SHIM_H
#define IDF_SHIM_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#define CONFIG_IDF_TARGET_ESP32 1
#define ESP_IDF_VERSION_VAL(a,b,c) (((a)<<16)|((b)<<8)|(c))
#define ESP_IDF_VERSION ESP_IDF_VERSION_VAL(5,4,1)
#define CONFIG_RF_POLICY_CHANNEL 6
#define CONFIG_RF_POLICY_PEER_MAC "02:01:02:03:04:05"
#define ESP_LOGI(...) ((void)0)
#define ESP_LOGW(...) ((void)0)
#define ESP_LOGE(...) ((void)0)
#define MACSTR "unused"
#define MAC2STR(x) 0
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_ERR_INVALID_STATE 1
#define ESP_ERR_ESPNOW_NO_MEM 7
#define ESP_MAC_WIFI_STA 0
#define WIFI_STORAGE_RAM 0
#define WIFI_MODE_STA 1
#define WIFI_IF_STA 0
#define WIFI_PS_NONE 0
#define WIFI_SECOND_CHAN_NONE 0
typedef int wifi_second_chan_t;
typedef struct { int unused; } wifi_init_config_t;
#define WIFI_INIT_CONFIG_DEFAULT() ((wifi_init_config_t){0})
typedef struct { uint8_t channel; } wifi_pkt_rx_ctrl_t;
typedef struct { uint8_t *src_addr,*des_addr; wifi_pkt_rx_ctrl_t *rx_ctrl; } esp_now_recv_info_t;
typedef struct { uint8_t peer_addr[6],channel; int ifidx; bool encrypt; } esp_now_peer_info_t;
typedef int esp_now_send_status_t;
#define ESP_NOW_SEND_SUCCESS 0
#define ESP_NOW_SEND_FAIL 1
typedef void (*esp_now_recv_cb_t)(const esp_now_recv_info_t*,const uint8_t*,int);
typedef void (*esp_now_send_cb_t)(const uint8_t*,esp_now_send_status_t);
typedef struct { int unused; } StaticQueue_t;
typedef void *QueueHandle_t;
#define pdTRUE 1
typedef int portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED 0
void fake_lock(void);
void fake_unlock(void);
#define portENTER_CRITICAL(x) do { (void)(x); fake_lock(); } while(0)
#define portEXIT_CRITICAL(x) do { (void)(x); fake_unlock(); } while(0)
QueueHandle_t xQueueCreateStatic(unsigned,unsigned,uint8_t*,StaticQueue_t*);
int xQueueSend(QueueHandle_t,const void*,unsigned);
int xQueueReceive(QueueHandle_t,void*,unsigned);
int xQueuePeek(QueueHandle_t,void*,unsigned);
int xQueueOverwrite(QueueHandle_t,const void*);
unsigned uxQueueMessagesWaiting(QueueHandle_t);
int64_t esp_timer_get_time(void);
esp_err_t esp_read_mac(uint8_t*,int);
esp_err_t nvs_flash_init(void);
esp_err_t esp_netif_init(void);
esp_err_t esp_event_loop_create_default(void);
esp_err_t esp_wifi_init(const wifi_init_config_t*);
esp_err_t esp_wifi_set_storage(int);
esp_err_t esp_wifi_set_mode(int);
esp_err_t esp_wifi_start(void);
esp_err_t esp_wifi_set_channel(uint8_t,wifi_second_chan_t);
esp_err_t esp_wifi_set_ps(int);
esp_err_t esp_wifi_get_channel(uint8_t*,wifi_second_chan_t*);
esp_err_t esp_wifi_get_mac(int,uint8_t*);
esp_err_t esp_now_init(void);
esp_err_t esp_now_add_peer(const esp_now_peer_info_t*);
esp_err_t esp_now_register_recv_cb(esp_now_recv_cb_t);
esp_err_t esp_now_register_send_cb(esp_now_send_cb_t);
esp_err_t esp_now_send(const uint8_t*,const uint8_t*,size_t);
#endif

#ifndef BRIDGE_ISOLATION_IDF_SHIM_H
#define BRIDGE_ISOLATION_IDF_SHIM_H
#include "../hand/idf_shim.h"
#define CONFIG_RF_POLICY_ENABLED 1
#define CONFIG_RF_OBSERVATION_ENABLED 1
#define CONFIG_FREERTOS_HZ 1000
#ifndef TEST_PRODUCTION
#define CONFIG_BRIDGE_OBSERVATION_ISOLATION 1
#endif
#define pdMS_TO_TICKS(x) (x)
#define portMAX_DELAY UINT32_MAX
typedef uint32_t StackType_t;
typedef struct { int unused; } StaticTask_t;
typedef int uart_port_t;
void *xTaskCreateStatic(void (*fn)(void *),const char *,unsigned,void *,unsigned,StackType_t *,StaticTask_t *);
void vTaskPrioritySet(void *,unsigned);
void vTaskDelay(unsigned);
void esp_restart(void);
const char *esp_err_to_name(esp_err_t);
void mock_log(const char *,const char *,...) __attribute__((format(printf,2,3)));
#undef ESP_LOGI
#undef ESP_LOGW
#undef ESP_LOGE
#define ESP_LOGI(...) mock_log(__VA_ARGS__)
#define ESP_LOGW(...) mock_log(__VA_ARGS__)
#define ESP_LOGE(...) mock_log(__VA_ARGS__)
#undef MACSTR
#undef MAC2STR
#define MACSTR "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC2STR(p) (unsigned)(p)[0],(unsigned)(p)[1],(unsigned)(p)[2],(unsigned)(p)[3],(unsigned)(p)[4],(unsigned)(p)[5]
#endif

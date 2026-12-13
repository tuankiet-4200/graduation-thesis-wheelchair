#ifndef ICR_BRIDGE_IDF_SHIM_H
#define ICR_BRIDGE_IDF_SHIM_H
#include "../hand/idf_shim.h"
#define CONFIG_ICR_ENABLED 1
#define CONFIG_BRIDGE_BOARD_CONFIRMED 1
#define CONFIG_BRIDGE_UART_PORT 2
#define CONFIG_BRIDGE_UART_TX_GPIO 17
#define CONFIG_BRIDGE_UART_RX_GPIO 16
#define CONFIG_FREERTOS_HZ 1000
#define UART_NUM_2 2
#define UART_DATA_8_BITS 3
#define UART_PARITY_DISABLE 0
#define UART_STOP_BITS_1 1
#define UART_HW_FLOWCTRL_DISABLE 0
#define UART_SCLK_DEFAULT 1
#define UART_PIN_NO_CHANGE -1
#define UART_INTR_FRAM_ERR 8u
#define ESP_ERR_TIMEOUT 2
typedef int uart_port_t;
typedef struct { int baud_rate,data_bits,parity,stop_bits,flow_ctrl,source_clk; } uart_config_t;
typedef enum { UART_DATA,UART_BREAK,UART_BUFFER_FULL,UART_FIFO_OVF,UART_FRAME_ERR,
               UART_PARITY_ERR,UART_DATA_BREAK,UART_PATTERN_DET,UART_EVENT_MAX } uart_event_type_t;
typedef struct { uart_event_type_t type;size_t size;bool timeout_flag; } uart_event_t;
void bootloader_random_enable(void);
void bootloader_random_disable(void);
void esp_fill_random(void *,size_t);
esp_err_t uart_param_config(uart_port_t,const uart_config_t *);
esp_err_t uart_set_pin(uart_port_t,int,int,int,int);
esp_err_t uart_driver_install(uart_port_t,int,int,int,QueueHandle_t *,int);
esp_err_t uart_set_rx_timeout(uart_port_t,uint8_t);
esp_err_t uart_enable_intr_mask(uart_port_t,uint32_t);
esp_err_t uart_get_buffered_data_len(uart_port_t,size_t *);
esp_err_t uart_flush_input(uart_port_t);
int uart_read_bytes(uart_port_t,void *,uint32_t,unsigned);
esp_err_t uart_wait_tx_done(uart_port_t,unsigned);
int uart_tx_chars(uart_port_t,const char *,uint32_t);
void vTaskDelay(unsigned);
void mock_log(const char *,const char *,...) __attribute__((format(printf,2,3)));
#undef ESP_LOGE
#define ESP_LOGE(...) mock_log(__VA_ARGS__)
#endif

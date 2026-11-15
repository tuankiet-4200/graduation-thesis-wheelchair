#ifndef WHEELCHAIR_BRIDGE_UART_IDF_H
#define WHEELCHAIR_BRIDGE_UART_IDF_H
#include "bridge_core.h"
#include "esp_err.h"
#include "driver/uart.h"

typedef struct {
    uart_port_t port;
    QueueHandle_t events;
    bool installed;
    uint32_t last_service_ms;
} bridge_uart_idf_t;

esp_err_t bridge_uart_init(bridge_uart_idf_t *u);
br_port_t bridge_uart_port(bridge_uart_idf_t *u);
void bridge_uart_rx_service(bridge_uart_idf_t *u, bridge_core_t *b, uint32_t now);
void bridge_uart_close(bridge_uart_idf_t *u);
bool bridge_boot_id(uint64_t *id);
#endif

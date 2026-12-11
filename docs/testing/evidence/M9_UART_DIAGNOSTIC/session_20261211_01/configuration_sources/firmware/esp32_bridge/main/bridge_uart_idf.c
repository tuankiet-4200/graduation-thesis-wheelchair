#include "bridge_uart_idf.h"
#include "driver/gpio.h"
#include "hal/uart_ll.h" /* v5.4.1 interrupt enum only; no LL register access. */
#include "sdkconfig.h"

#define EVENT_CAPACITY 32u
#define DRIVER_RX_SIZE 512

esp_err_t bridge_uart_init(bridge_uart_idf_t *u)
{
    if (u==NULL || u->installed) return ESP_ERR_INVALID_STATE;
    /* -1 is deliberately rejected BEFORE uart_set_pin (where -1 would mean
     * UART_PIN_NO_CHANGE and could accidentally preserve an unknown pin). */
#ifndef CONFIG_BRIDGE_BOARD_CONFIRMED
    return ESP_ERR_INVALID_STATE;
#else
    int port=CONFIG_BRIDGE_UART_PORT, tx=CONFIG_BRIDGE_UART_TX_GPIO, rx=CONFIG_BRIDGE_UART_RX_GPIO;
    if (port<=0 || port>=UART_NUM_MAX || tx<0 || rx<0 || tx==rx ||
        !GPIO_IS_VALID_OUTPUT_GPIO(tx) || !GPIO_IS_VALID_GPIO(rx)) return ESP_ERR_INVALID_ARG;
#if defined(CONFIG_ESP_CONSOLE_UART_NUM)
    if (port==CONFIG_ESP_CONSOLE_UART_NUM) return ESP_ERR_INVALID_ARG;
#endif
    u->port=(uart_port_t)port;
    const uart_config_t c={.baud_rate=115200,.data_bits=UART_DATA_8_BITS,
        .parity=UART_PARITY_DISABLE,.stop_bits=UART_STOP_BITS_1,
        .flow_ctrl=UART_HW_FLOWCTRL_DISABLE,.source_clk=UART_SCLK_DEFAULT};
    esp_err_t e=uart_param_config(u->port,&c);
    if (e==ESP_OK) e=uart_set_pin(u->port,tx,rx,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE);
    /* TX driver ring disabled: use bounded non-waiting FIFO pushes only. */
    if (e==ESP_OK) e=uart_driver_install(u->port,DRIVER_RX_SIZE,0,(int)EVENT_CAPACITY,&u->events,0);
    if (e!=ESP_OK) return e;
    u->installed=true;
    e=uart_set_rx_timeout(u->port,2);
    if (e==ESP_OK) e=uart_enable_intr_mask(u->port,UART_INTR_FRAM_ERR);
    if (e!=ESP_OK) bridge_uart_close(u);
    return e;
#endif
}

static int push(void *ctx, const uint8_t *bytes, size_t n)
{
    bridge_uart_idf_t *u=ctx;
    if (!u->installed || n==0 || n>PROTO_UART_MAX) return -1;
    /* IDF tx_mux can wait if another writer owns it. This app has exactly
     * one UART writer; logs/console must use a different port. */
    return uart_tx_chars(u->port,(const char *)bytes,(uint32_t)n);
}

static br_tx_result_t done(void *ctx)
{
    bridge_uart_idf_t *u=ctx;
    esp_err_t e=uart_wait_tx_done(u->port,0);
    /* v5.4.1 source checks TX FSM idle or waits on TX_DONE semaphore.
     * Zero ticks does not wait for the line; API has a bounded 2us check. */
    return e==ESP_OK ? BR_TX_DONE : e==ESP_ERR_TIMEOUT ? BR_TX_WAIT : BR_TX_ERROR;
}

br_port_t bridge_uart_port(bridge_uart_idf_t *u)
{ return (br_port_t){u,push,done}; }

static bool events_ok(bridge_uart_idf_t *u, bridge_core_t *b)
{
    /* Full queue may have lost error events in IDF ISR: fail closed rather
     * than infer integrity from a later successful read. */
    if (uxQueueMessagesWaiting(u->events)>=EVENT_CAPACITY) {
        ++b->status.event_backlogs; br_fault(b,BR_FAULT_EVENT_OVERFLOW); return false;
    }
    uart_event_t event;
    for (unsigned i=0;i<EVENT_CAPACITY && xQueueReceive(u->events,&event,0)==pdTRUE;++i) {
        switch (event.type) {
        case UART_FIFO_OVF: case UART_BUFFER_FULL:
            ++b->status.uart_overflows; br_fault(b,BR_FAULT_UART_OVERFLOW); return false;
        case UART_BREAK: case UART_FRAME_ERR: case UART_PARITY_ERR:
            ++b->status.uart_errors; br_fault(b,BR_FAULT_UART_ERROR); return false;
        case UART_DATA: break;
        default: ++b->status.uart_errors; br_fault(b,BR_FAULT_UART_ERROR); return false;
        }
    }
    return true;
}

void bridge_uart_rx_service(bridge_uart_idf_t *u, bridge_core_t *b, uint32_t now)
{
    if (!u->installed || !b->status.online) return;
    uint32_t gap=now-u->last_service_ms;
    if (gap>b->status.rx_service_max_ms) b->status.rx_service_max_ms=gap;
    u->last_service_ms=now;
    if (!events_ok(u,b)) return;
    size_t pending=0;
    if (uart_get_buffered_data_len(u->port,&pending)!=ESP_OK) {
        ++b->status.uart_errors; br_fault(b,BR_FAULT_UART_ERROR); return;
    }
    if (pending!=0 && gap>=PROTO_UART_GAP_MS) {
        ++b->status.timestamp_ambiguities; br_fault(b,BR_FAULT_UART_ERROR); return;
    }
    uint8_t bytes[BR_RX_BUDGET];
    int n=uart_read_bytes(u->port,bytes,sizeof bytes,0);
    if (n<0) { ++b->status.uart_errors; br_fault(b,BR_FAULT_UART_ERROR); return; }
    if (!events_ok(u,b)) return;
    /* IDF queue/ring has no per-byte ISR timestamp. These are TASK OBSERVATION
     * timestamps, not measured wire gaps. No REPORT/authority depends on them. */
    if (n>0) (void)br_rx(b,bytes,(size_t)n,now);
}

void bridge_uart_close(bridge_uart_idf_t *u)
{
    if (u!=NULL && u->installed) {
        (void)uart_driver_delete(u->port);
        u->installed=false;
    }
}

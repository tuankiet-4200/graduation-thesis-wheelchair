#include "bridge_uart_idf.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_system.h"
#include "freertos/task.h"

#if CONFIG_FREERTOS_HZ != 1000
#error "M4.1 UART owner requires the reviewed 1000Hz RTOS tick configuration"
#endif

static const char *TAG="bridge_m41";
static bridge_core_t bridge;
static bridge_uart_idf_t uart;
/* Debugger-readable snapshot, written only by app task; halt at a completed
 * publish boundary. The logging queue makes cross-task copies synchronized. */
volatile br_status_t g_bridge_status;
static StaticQueue_t log_queue_control;
static uint8_t log_queue_storage[sizeof(br_status_t)];
static QueueHandle_t log_queue;
static StaticTask_t log_task_control;
static StackType_t log_stack[4096/sizeof(StackType_t)];

static uint32_t now_ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }

static void logger(void *unused)
{
    (void)unused;
    br_status_t s;
    for (;;) if (xQueueReceive(log_queue,&s,portMAX_DELAY)==pdTRUE) {
        ESP_LOGI(TAG,"boot=%016llx online=%lu fault=%u HELLO request/accepted/complete=%lu/%lu/%lu TXerr/timeout=%lu/%lu",
            (unsigned long long)s.boot_id,(unsigned long)s.online,(unsigned)s.fault,
            (unsigned long)s.hello_attempted,(unsigned long)s.hello_accepted,(unsigned long)s.hello_completed,
            (unsigned long)s.tx_errors,(unsigned long)s.tx_timeouts);
        ESP_LOGI(TAG,"RX=%lu frames=%lu PROBE=%lu wrongID=%lu epoch=%016llx seq=%lu phase=%lu silent=%lu nopeer=%lu silence=%lu epoch_changes=%lu",
            (unsigned long)s.rx_bytes,(unsigned long)s.rx_frames,(unsigned long)s.probes,
            (unsigned long)s.wrong_boot_id,(unsigned long long)s.grant_epoch,(unsigned long)s.grant_seq,
            (unsigned long)s.grant_phase,(unsigned long)s.peer_silent,(unsigned long)s.no_peer_events,
            (unsigned long)s.silence_events,(unsigned long)s.epoch_changes);
        ESP_LOGI(TAG,"reject=%lu CRC/COBS/length/schema/ingress/gap/oversize=%lu/%lu/%lu/%lu/%lu/%lu/%lu overflow=%lu stream=%lu",
            (unsigned long)s.rx_rejected,(unsigned long)s.crc_errors,(unsigned long)s.cobs_errors,
            (unsigned long)s.length_errors,(unsigned long)s.schema_errors,(unsigned long)s.ingress_errors,
            (unsigned long)s.gap_errors,(unsigned long)s.oversize_errors,(unsigned long)s.rx_overflows,
            (unsigned long)s.stream_faults);
        ESP_LOGI(TAG,"driver overflow/error/event_backlog/timestamp_ambiguity=%lu/%lu/%lu/%lu service_max_ms=%lu recovery_request=%lu",
            (unsigned long)s.uart_overflows,(unsigned long)s.uart_errors,(unsigned long)s.event_backlogs,
            (unsigned long)s.timestamp_ambiguities,(unsigned long)s.rx_service_max_ms,
            (unsigned long)s.recovery_requested);
    }
}

static void hold(const char *reason)
{
    ESP_LOGE(TAG,"SAFE HOLD: %s; no HELLO, reset after fixing prerequisites",reason);
    for (;;) vTaskDelay(pdMS_TO_TICKS(1000));
}

void app_main(void)
{
    /* Unset GPIO/board must not activate entropy source or a UART. */
    esp_err_t e=bridge_uart_init(&uart);
    if (e!=ESP_OK) hold("board/UART configuration or initialization failed");
    uint64_t id;
    if (!bridge_boot_id(&id)) { bridge_uart_close(&uart); hold("nonzero entropy-backed boot ID unavailable"); }
    uint32_t now=now_ms();
    br_port_t port=bridge_uart_port(&uart);
    if (!br_init(&bridge,id,&port,now)) { bridge_uart_close(&uart); hold("core initialization refused"); }
    uart.last_service_ms=now;
    log_queue=xQueueCreateStatic(1,sizeof(br_status_t),log_queue_storage,&log_queue_control);
    if (log_queue==NULL) { bridge_uart_close(&uart); hold("log queue unavailable"); }
    if (xTaskCreateStatic(logger,"bridge_log",sizeof log_stack,NULL,1,log_stack,&log_task_control)==NULL) {
        bridge_uart_close(&uart); hold("logger task unavailable");
    }
    vTaskPrioritySet(NULL,5); /* Console writes cannot hold up the UART owner. */
    uint32_t logged=now-1000u;
    for (;;) {
        now=now_ms();
        bridge_uart_rx_service(&uart,&bridge,now);
        br_poll(&bridge,now);
        g_bridge_status=bridge.status;
        if ((uint32_t)(now-logged)>=1000u || !bridge.status.online) {
            (void)xQueueOverwrite(log_queue,&bridge.status); logged=now;
        }
        if (!bridge.status.online) {
            /* No adapter/session reuse after byte loss/uncertain TX. Driver
             * quiescence plus full reset creates a fresh entropy-backed ID. */
            bridge_uart_close(&uart);
            vTaskDelay(pdMS_TO_TICKS(1000));
            esp_restart();
        }
        vTaskDelay(1); /* 1ms only with sdkconfig.defaults FREERTOS_HZ=1000. */
    }
}

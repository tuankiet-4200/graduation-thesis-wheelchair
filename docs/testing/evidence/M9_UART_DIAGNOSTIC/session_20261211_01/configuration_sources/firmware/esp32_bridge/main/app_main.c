#include "bridge_uart_idf.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_system.h"
#include "freertos/task.h"
#include "rf_bench.h"
#include "espnow_link.h"
#ifdef CONFIG_RF_OBSERVATION_ENABLED
#include "gesture_observation.h"
#include <string.h>
static go_receiver_t observation;
volatile go_rx_status_t g_bridge_observation_status;
#endif

#if CONFIG_FREERTOS_HZ != 1000
#error "M4.1 UART owner requires the reviewed 1000Hz RTOS tick configuration"
#endif

static const char *TAG="bridge_m41";
static bridge_core_t bridge;
static bridge_uart_idf_t uart;
typedef struct {
    br_status_t bridge;
#ifdef CONFIG_RF_POLICY_ENABLED
    rl_status_t rf;
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    bool observation_only;go_rx_status_t observation;
#endif
} bridge_log_t;
/* Debugger-readable snapshot, written only by app task; halt at a completed
 * publish boundary. The logging queue makes cross-task copies synchronized. */
volatile br_status_t g_bridge_status;
static StaticQueue_t log_queue_control;
static uint8_t log_queue_storage[sizeof(bridge_log_t)];
static QueueHandle_t log_queue;
static StaticTask_t log_task_control;
static StackType_t log_stack[4096/sizeof(StackType_t)];

static uint32_t now_ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }

static void logger(void *unused)
{
    (void)unused;
    br_status_t s;
    bridge_log_t snapshot;
#ifdef CONFIG_RF_POLICY_ENABLED
    bool timeout_logged=false;
#endif
    for (;;) if (xQueueReceive(log_queue,&snapshot,portMAX_DELAY)==pdTRUE) {
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        if(snapshot.observation_only) {
            const go_rx_status_t *o=&snapshot.observation;
            const proto_packet_t *p=&o->packet;
            ESP_LOGI("gesture_obs","BRIDGE OBS_ONLY boot=%016llx seq=%lu state=%s status=%u sample_ms=%lu age_ms=%lu accepted=%lu dup/reorder/stale=%lu/%lu/%lu UART_FORWARD=0",
                (unsigned long long)p->body.observation.hand_boot_id,(unsigned long)p->seq,
                go_state_name(p->body.observation.state),(unsigned)p->body.observation.status,
                (unsigned long)p->body.observation.sample_ms,(unsigned long)o->known_age_ms,
                (unsigned long)o->accepted,(unsigned long)o->duplicate,
                (unsigned long)o->reordered,(unsigned long)o->stale);
            continue;
        }
#endif
        s=snapshot.bridge;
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
#ifdef CONFIG_RF_POLICY_ENABLED
        ESP_LOGI(TAG,"forward RFgrant/REPORT/STOP=%lu/%lu/%lu UART REPORT/STOP done=%lu/%lu RF reject/duplicate/stale=%lu/%lu/%lu queue_expired=%lu",
            (unsigned long)s.rf_grants,(unsigned long)s.rf_reports,(unsigned long)s.rf_stops,
            (unsigned long)s.report_completed,(unsigned long)s.stop_completed,
            (unsigned long)s.rf_rejected,(unsigned long)s.rf_duplicates,(unsigned long)s.rf_stale,
            (unsigned long)s.queue_expired);
        ESP_LOGI(TAG,"RF ready/fault=%u/%u TX/ok/fail=%lu/%lu/%lu timeout/overflow/stale=%lu/%lu/%lu badpeer/len=%lu/%lu",
            snapshot.rf.ready,snapshot.rf.fault,(unsigned long)snapshot.rf.sends,
            (unsigned long)snapshot.rf.mac_ok,(unsigned long)snapshot.rf.mac_fail,
            (unsigned long)snapshot.rf.timeouts,(unsigned long)snapshot.rf.overflow,(unsigned long)snapshot.rf.stale,
            (unsigned long)snapshot.rf.bad_peer,(unsigned long)snapshot.rf.bad_length);
        rl_log_diagnostics("BRIDGE",&snapshot.rf,&timeout_logged);
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        ESP_LOGI("gesture_obs","BRIDGE OBS_RX accepted/malformed/stale/duplicate/reorder=%lu/%lu/%lu/%lu/%lu available=%u sessions=%lu UART_FORWARD=0",
            (unsigned long)snapshot.observation.accepted,(unsigned long)snapshot.observation.malformed,
            (unsigned long)snapshot.observation.stale,(unsigned long)snapshot.observation.duplicate,
            (unsigned long)snapshot.observation.reordered,snapshot.observation.available,
            (unsigned long)snapshot.observation.sessions);
#endif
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
    /* M4.2A RF owns a separate bounded task, never writes the UART. Wi-Fi
     * starts only after boot-ID SAR entropy collection has ended, and before
     * the UART core begins its service/timestamp interval. */
#ifdef CONFIG_RF_POLICY_ENABLED
    uint8_t rf_peer[6];
    if (!rl_init(rf_peer)) { bridge_uart_close(&uart); hold("RF peer/configuration initialization incomplete"); }
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    memcpy(observation.peer,rf_peer,6);
#endif
#else
    rf_bench_start(false,id);
#endif
    uint32_t now=now_ms();
    br_port_t port=bridge_uart_port(&uart);
    if (!br_init(&bridge,id,&port,now)) { bridge_uart_close(&uart); hold("core initialization refused"); }
#ifdef CONFIG_RF_POLICY_ENABLED
    if (!br_forward_enable(&bridge,rf_peer)) { bridge_uart_close(&uart); hold("RF forwarding refused"); }
#endif
    uart.last_service_ms=now;
    log_queue=xQueueCreateStatic(1,sizeof(bridge_log_t),log_queue_storage,&log_queue_control);
    if (log_queue==NULL) { bridge_uart_close(&uart); hold("log queue unavailable"); }
    if (xTaskCreateStatic(logger,"bridge_log",sizeof log_stack,NULL,1,log_stack,&log_task_control)==NULL) {
        bridge_uart_close(&uart); hold("logger task unavailable");
    }
    vTaskPrioritySet(NULL,5); /* Console writes cannot hold up the UART owner. */
    uint32_t logged=now-1000u;
    for (;;) {
        now=now_ms();
        bridge_uart_rx_service(&uart,&bridge,now);
#ifdef CONFIG_RF_POLICY_ENABLED
        /* Same task owns RF policy and UART core. Drain the bounded RF batch
         * before UART TX selection so a validated STOP wins over queued REPORT. */
        rl_poll(now_ms());
        rl_event_t event;
        for (unsigned i=0;i<RL_EVENTS && rl_event(&event,now_ms());++i)
            if (!event.tx) (void)br_rf_receive(&bridge,event.peer,event.raw,event.length,event.at_ms,now_ms());
        if (!rl_healthy()) br_fault(&bridge,BR_FAULT_RF);

#endif
#ifdef CONFIG_RF_POLICY_ENABLED
        /* RF handling above may cross a tick; do not age new RF data against
         * the older loop-entry timestamp. */
        br_poll(&bridge,now_ms());
        proto_packet_t grant;
        if (rl_idle() && br_take_grant(&bridge,now_ms(),&grant) && !rl_send(&grant,now_ms()))
            br_fault(&bridge,BR_FAULT_RF);
#else
        br_poll(&bridge,now);
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        /* Separate droppable mailbox, after control/STOP events. Never enter
         * br_rf_receive/report queues or UART with type 0x05 in R3. */
        bool was_available=observation.status.available;
        go_poll(&observation,now_ms());
        if(rl_observation_event(&event,now_ms())) {
            bool accepted=go_receive(&observation,event.peer,event.raw,event.length,event.at_ms,now_ms());
            g_bridge_observation_status=observation.status;
            if(accepted) {
                bridge_log_t s={.observation_only=true,.observation=observation.status};
                (void)xQueueOverwrite(log_queue,&s);
            }
        } else if(was_available!=observation.status.available)
            g_bridge_observation_status=observation.status;
#endif
        g_bridge_status=bridge.status;
        if ((uint32_t)(now-logged)>=1000u || !bridge.status.online) {
            bridge_log_t snapshot={.bridge=bridge.status};
#ifdef CONFIG_RF_POLICY_ENABLED
            snapshot.rf=g_rf_link_status;
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
            snapshot.observation=observation.status;
#endif
            (void)xQueueOverwrite(log_queue,&snapshot); logged=now;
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

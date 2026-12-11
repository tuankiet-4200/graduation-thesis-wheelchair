#include "sdkconfig.h"
#include "espnow_link.h"
#include "gesture_observation.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include <string.h>
#if !defined(CONFIG_BRIDGE_OBSERVATION_ISOLATION) || !defined(CONFIG_RF_POLICY_ENABLED) || \
    !defined(CONFIG_RF_OBSERVATION_ENABLED) || defined(CONFIG_RF_BENCH_ENABLED)
#error "Observation isolation requires explicit RX-only configuration"
#endif
#if CONFIG_FREERTOS_HZ != 1000
#error "Use the existing 1000Hz tick configuration"
#endif

static go_receiver_t observation;
volatile go_rx_status_t g_bridge_observation_status;
/* Main-only writer. No control state or motion authority in this entry point. */
volatile uint32_t g_bridge_isolation_uptime_ms, g_bridge_isolation_control_dropped;
typedef struct {
    go_rx_status_t observation;
    rl_status_t rf;
    uint32_t uptime_ms, control_dropped;
} isolation_log_t;
static StaticQueue_t log_control;
static uint8_t log_storage[sizeof(isolation_log_t)];
static QueueHandle_t logs;
static StaticTask_t log_task;
static StackType_t log_stack[4096/sizeof(StackType_t)];
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void logger(void *unused)
{
    (void)unused;isolation_log_t s;bool timeout_logged=false;
    for(;;) if(xQueueReceive(logs,&s,portMAX_DELAY)==pdTRUE) {
        ESP_LOGI("bridge_obs","ISOLATION uptime_ms=%lu RF ready/fault=%u/%u control_dropped=%lu UART=OFF APP_TX=DISABLED NO-MOTOR",
            (unsigned long)s.uptime_ms,s.rf.ready,s.rf.fault,(unsigned long)s.control_dropped);
        ESP_LOGI("gesture_obs","BRIDGE OBS_RX accepted/malformed/stale/duplicate/reorder=%lu/%lu/%lu/%lu/%lu available=%u sessions=%lu UART_FORWARD=0",
            (unsigned long)s.observation.accepted,(unsigned long)s.observation.malformed,
            (unsigned long)s.observation.stale,(unsigned long)s.observation.duplicate,
            (unsigned long)s.observation.reordered,s.observation.available,(unsigned long)s.observation.sessions);
        if(s.observation.accepted) {
            const proto_packet_t *p=&s.observation.packet;
            ESP_LOGI("gesture_obs","BRIDGE OBS_ONLY boot=%016llx seq=%lu state=%s status=%u sample_ms=%lu age_ms=%lu available=%u UART_FORWARD=0",
                (unsigned long long)p->body.observation.hand_boot_id,(unsigned long)p->seq,
                go_state_name(p->body.observation.state),(unsigned)p->body.observation.status,
                (unsigned long)p->body.observation.sample_ms,(unsigned long)s.observation.known_age_ms,
                s.observation.available);
        }
        rl_log_diagnostics("BRIDGE_ISOLATION",&s.rf,&timeout_logged);
    }
}
void app_main(void)
{
    ESP_LOGW("bridge_obs","MODE=OBSERVATION_ISOLATION UART=OFF CONTROL=DROP APP_TX=DISABLED NO-MOTOR; not a three-board control test");
    uint8_t peer[6];
    if(!rl_init(peer)) {
        ESP_LOGE("bridge_obs","RF init HOLD; no automatic restart");
        for(;;) vTaskDelay(pdMS_TO_TICKS(1000));
    }
    memcpy(observation.peer,peer,6);
    logs=xQueueCreateStatic(1,sizeof(isolation_log_t),log_storage,&log_control);
    if(!logs || !xTaskCreateStatic(logger,"obs_log",sizeof log_stack,NULL,1,log_stack,&log_task)) {
        ESP_LOGE("bridge_obs","logger HOLD; no control or UART fallback");
        for(;;) vTaskDelay(pdMS_TO_TICKS(1000));
    }
    vTaskPrioritySet(NULL,5);
    uint32_t started=ms(),logged=started-1000u;
    for(;;) {
        rl_event_t e;
        /* Drain/drop the control FIFO so it cannot starve the observation
         * mailbox. No br_rf_receive, TX selection or control token exists. */
        rl_poll(ms());
        for(unsigned i=0;i<RL_EVENTS && rl_event(&e,ms());++i)
            if(!e.tx) ++g_bridge_isolation_control_dropped;
        go_poll(&observation,ms());
        if(rl_observation_event(&e,ms()))
            (void)go_receive(&observation,e.peer,e.raw,e.length,e.at_ms,ms());
        g_bridge_observation_status=observation.status;
        uint32_t now=ms();g_bridge_isolation_uptime_ms=now-started;
        if((uint32_t)(now-logged)>=1000u) {
            isolation_log_t s={.observation=observation.status,.rf=g_rf_link_status,
                .uptime_ms=g_bridge_isolation_uptime_ms,.control_dropped=g_bridge_isolation_control_dropped};
            (void)xQueueOverwrite(logs,&s);logged=now;
        }
        /* RF integrity faults stay latched; no new RX is accepted. The last
         * observation still ages normally. No in-place RF reset or reboot. */
        vTaskDelay(1);
    }
}

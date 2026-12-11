#include "sdkconfig.h"
#ifdef CONFIG_BRIDGE_AP_STA_RECOVERY
#include "ap_sta.h"
#else
#include "bridge_wifi_sta.h"
#endif
#include "bridge_udp_observer.h"
#include "voice_udp_listener.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if !defined(CONFIG_BRIDGE_UDP_BRINGUP) || defined(CONFIG_BRIDGE_OBSERVATION_ISOLATION) || \
    defined(CONFIG_RF_POLICY_ENABLED) || defined(CONFIG_RF_BENCH_ENABLED)
#error "UDP bring-up must be selected separately from R3 or UART/control profiles"
#endif
#if CONFIG_FREERTOS_HZ != 1000
#error "Preserve the existing 1000Hz tick configuration"
#endif
static vudp_listener_t listener;
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
void app_main(void)
{
    ESP_LOGW("voice_udp","V5.2 INHIBITED UART=OFF STM32_AUTH=NOT_IMPLEMENTED NO-MOTOR; not a motion test");
#ifdef CONFIG_BRIDGE_AP_STA_RECOVERY
    bool sta_ok=ap_sta_init(CONFIG_BRIDGE_UDP_SSID,CONFIG_BRIDGE_UDP_PASSWORD);
    ESP_LOGW("voice_udp","V5.3.1 AP generation recovery, AUTHORITY=INHIBITED");
#else
    bool sta_ok=bridge_sta_init();
#endif
    if(!sta_ok) {
        ESP_LOGE("voice_udp","STA init HOLD; no control fallback or automatic NVS erase");
        for(;;) vTaskDelay(pdMS_TO_TICKS(1000));
    }
    (void)bridge_udp_observer_init();
    vudp_listener_init(&listener);
    uint32_t logged=ms()-1000u;
    uint16_t last_port=0;
#ifdef CONFIG_BRIDGE_AP_STA_RECOVERY
    uint32_t rf_generation=UINT32_MAX;
#endif
    for(;;) {
        uint32_t now=ms();
#ifdef CONFIG_BRIDGE_AP_STA_RECOVERY
        ap_sta_status_t link=ap_sta_poll(now);
        if(rf_generation!=link.generation) {
            bridge_udp_observer_invalidate(); rf_generation=link.generation;
        }
#else
        bridge_sta_status_t link=bridge_sta_poll(now);
#endif
        bridge_udp_rf_status_t rf=bridge_udp_observer_poll(link.online,link.channel,now);
        vudp_listener_poll(&listener,link.online,link.generation,now,CONFIG_BRIDGE_UDP_PORT);
        if(listener.bound_port!=last_port) {
            last_port=listener.bound_port;
            ESP_LOGI("voice_udp","UDP IPv4 port=%u (0=closed), online=%u; authority always INHIBITED",
                     (unsigned)last_port,link.online);
        }
        if((uint32_t)(now-logged)>=1000u) {
            go_rx_status_t observation=g_bridge_udp_observation_status;
            ESP_LOGI("voice_udp","rx/reply/bad/reject=%lu/%lu/%lu/%lu restarts=%lu send_errors=%lu UART_FORWARD=0",
                (unsigned long)listener.protocol.received,(unsigned long)listener.replies,
                (unsigned long)listener.protocol.malformed,(unsigned long)listener.protocol.rejected,
                (unsigned long)listener.restarts,(unsigned long)listener.send_errors);
            ESP_LOGI("udp_obs","ready=%u channel=%u accepted/duplicate/stale=%lu/%lu/%lu available=%u control_drop=%lu bad_peer/length/channel=%lu/%lu/%lu malformed/reorder=%lu/%lu seq=%lu state=%s status=%u",
                rf.ready,(unsigned)link.channel,(unsigned long)observation.accepted,
                (unsigned long)observation.duplicate,(unsigned long)observation.stale,observation.available,
                (unsigned long)rf.control_dropped,(unsigned long)rf.bad_peer,
                (unsigned long)rf.bad_length,(unsigned long)rf.channel_dropped,
                (unsigned long)observation.malformed,(unsigned long)observation.reordered,
                (unsigned long)observation.packet.seq,go_state_name(observation.packet.body.observation.state),
                (unsigned)observation.packet.body.observation.status);
            (void)rf; (void)observation; logged=now;
        }
        /* Bounded UDP batch and latest RF mailbox, yield to Wi-Fi each tick. */
        vTaskDelay(1);
    }
}

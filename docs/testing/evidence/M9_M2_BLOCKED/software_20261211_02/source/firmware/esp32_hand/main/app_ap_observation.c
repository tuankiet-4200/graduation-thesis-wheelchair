#include "sdkconfig.h"
#include "hand_ap_tx.h"
#include "mpu6050.h"
#include "mpu_observation.h"
#include "gesture_observation.h"
#include "bootloader_random.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#if !defined(CONFIG_HAND_AP_STA_OBSERVATION) || !defined(CONFIG_RF_OBSERVATION_ENABLED) || \
    !defined(CONFIG_HAND_MPU6050_ENABLED) || !defined(CONFIG_HAND_GESTURE_ENABLED)
#error "Dynamic Hand is an explicit real-IMU observation-only profile"
#endif
static go_sender_t observation;
typedef struct { ap_sta_status_t link; hat_status_t rf; proto_packet_t packet; } log_t;
static StaticQueue_t log_control;
static uint8_t log_storage[sizeof(log_t)];
static QueueHandle_t logs;
static StaticTask_t log_task;
static StackType_t log_stack[4096/sizeof(StackType_t)];
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void logger(void *unused)
{
    (void)unused; log_t s;
    for(;;) if(xQueueReceive(logs,&s,portMAX_DELAY)==pdTRUE)
        ESP_LOGI("hand_ap","online=%u channel=%u generation=%lu RF ready/fault=%u/%u tx/ok/fail/timeout=%lu/%lu/%lu/%lu boot=%016llx seq=%lu state=%s status=%u cb_bad/drop=%lu/%lu CONTROL=DISABLED NO-MOTOR",
            s.link.online,(unsigned)s.link.channel,(unsigned long)s.link.generation,s.rf.ready,s.rf.fault,
            (unsigned long)s.rf.sends,(unsigned long)s.rf.completed,(unsigned long)s.rf.failed,(unsigned long)s.rf.timeouts,
            (unsigned long long)s.packet.body.observation.hand_boot_id,(unsigned long)s.packet.seq,
            go_state_name(s.packet.body.observation.state),(unsigned)s.packet.body.observation.status,(unsigned long)s.rf.bad_callback,(unsigned long)s.rf.dropped);
}
void app_main(void)
{
    bootloader_random_enable();
    for(unsigned i=0;i<4 && !observation.boot_id;++i) esp_fill_random(&observation.boot_id,sizeof observation.boot_id);
    bootloader_random_disable();
    mpu6050_bringup_start(); /* Unchanged IMU owner/calibration task, after entropy. */
    ESP_LOGW("hand_ap","V5.3.1 AP_STA OBS_ONLY CONTROL=DISABLED NO-MOTOR; no Grant/ARM/REPORT path");
    if(!observation.boot_id || !ap_sta_init(CONFIG_HAND_AP_SSID,CONFIG_HAND_AP_PASSWORD) ||
       !hat_init(CONFIG_RF_POLICY_PEER_MAC)) {
        ESP_LOGE("hand_ap","init HOLD; check local AP credentials and Bridge STA MAC");
        for(;;) vTaskDelay(pdMS_TO_TICKS(1000));
    }
    logs=xQueueCreateStatic(1,sizeof(log_t),log_storage,&log_control);
    if(!logs || !xTaskCreateStatic(logger,"ap_obs_log",sizeof log_stack,NULL,1,log_stack,&log_task)) {
        for(;;) vTaskDelay(pdMS_TO_TICKS(1000));
    }
    vTaskPrioritySet(NULL,3);
    uint32_t logged=ms()-1000u;
    for(;;) {
        uint32_t now=ms(); ap_sta_status_t link=ap_sta_poll(now);
        hat_status_t rf=hat_poll(link,now);
        /* No retained prepared packet, user command, token or control session.
         * Reconnect uses only the current publication and its original age gate. */
        if(rf.ready && !rf.fault && hat_idle()) {
            go_snapshot_t input; proto_packet_t p;
            if(mpu6050_observation_read(&input) && go_prepare(&observation,&input,ms(),&p)) {
                (void)hat_send(&p,ms()); go_attempt_end(&observation,ms());
            }
        }
        if((uint32_t)(now-logged)>=1000u) {
            log_t s={.link=link,.rf=rf,.packet=observation.last};
            (void)xQueueOverwrite(logs,&s); logged=now;
        }
        vTaskDelay(1);
    }
}

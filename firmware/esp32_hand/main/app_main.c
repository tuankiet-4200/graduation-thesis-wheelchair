#include "rf_bench.h"
#include "esp_random.h"
#include "bootloader_random.h"
#include "esp_log.h"
#include "sdkconfig.h"
#include "espnow_link.h"
#include "hand_policy.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#ifdef CONFIG_HAND_MPU6050_ENABLED
#include "mpu6050.h"
#endif
#ifdef CONFIG_RF_POLICY_ENABLED
static hand_policy_t hand;
volatile hp_status_t g_hand_status;
typedef struct { hp_status_t hand; rl_status_t link; } snapshot_t;
static StaticQueue_t log_control;
static uint8_t log_storage[sizeof(snapshot_t)];
static QueueHandle_t logs;
static StaticTask_t log_task;
static StackType_t log_stack[4096/sizeof(StackType_t)];
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void logger(void *unused)
{
    (void)unused; snapshot_t s;
    for (;;) if (xQueueReceive(logs,&s,portMAX_DELAY)==pdTRUE) {
        ESP_LOGI("hand_m42b","epoch=%016llx bridge=%016llx seq=%lu phase=%u grant/report/stop=%lu/%lu/%lu locked/blocked/fault=%u/%u/%u",
            (unsigned long long)s.hand.epoch,(unsigned long long)s.hand.bridge_id,
            (unsigned long)s.hand.seq,(unsigned)s.hand.phase,(unsigned long)s.hand.grants,
            (unsigned long)s.hand.reports,(unsigned long)s.hand.stops,
            s.hand.locked,s.hand.blocked,s.hand.fault);
        ESP_LOGI("hand_m42b","reject/duplicate/stale/phase/expired/watchdog=%lu/%lu/%lu/%lu/%lu/%lu RF send/ok/fail/timeout/overflow=%lu/%lu/%lu/%lu/%lu",
            (unsigned long)s.hand.rejected,(unsigned long)s.hand.duplicate,(unsigned long)s.hand.stale,
            (unsigned long)s.hand.phase_errors,(unsigned long)s.hand.expired,(unsigned long)s.hand.timeouts,
            (unsigned long)s.link.sends,(unsigned long)s.link.mac_ok,(unsigned long)s.link.mac_fail,
            (unsigned long)s.link.timeouts,(unsigned long)s.link.overflow);
        ESP_LOGI("hand_m42b","RF ready/fault=%u/%u badpeer/len=%lu/%lu stale_callback=%lu",
            s.link.ready,s.link.fault,(unsigned long)s.link.bad_peer,
            (unsigned long)s.link.bad_length,(unsigned long)s.link.stale);
    }
}
static void policy_main(uint64_t id)
{
    uint8_t peer[6];
    if (!rl_init(peer) || !hp_init(&hand,id,peer)) { ESP_LOGE("hand_m42b","HOLD: peer/init not ready"); return; }
    logs=xQueueCreateStatic(1,sizeof(snapshot_t),log_storage,&log_control);
    if (logs==NULL || xTaskCreateStatic(logger,"hand_log",sizeof log_stack,NULL,1,log_stack,&log_task)==NULL) {
        hp_fault(&hand); ESP_LOGE("hand_m42b","HOLD: logger init failed"); return;
    }
    vTaskPrioritySet(NULL,3);
    hp_token_t active={0};
    uint32_t logged=ms();
    for (;;) {
        uint32_t now=ms(); hp_poll(&hand,now); rl_poll(now);
        rl_event_t e;
        for (unsigned i=0;i<RL_EVENTS && rl_event(&e,ms());++i) {
            if (e.tx) hp_complete(&hand,active,e.success);
            else (void)hp_grant(&hand,e.peer,e.raw,e.length,e.at_ms,ms());
        }
        if (!rl_healthy() && !hand.status.fault) hp_fault(&hand);
        /* Fresh neutral mock only. IMU bring-up logs have no input/motion path,
         * ARM edge, debugger motion command or periodic bench REPORT. */
        hp_sample(&hand,(hp_input_t){.valid=true,.command=PROTO_STOP},ms());
        proto_packet_t p;
        if (rl_idle() && hp_take(&hand,ms(),&p,&active)) hp_sent(&hand,active,rl_send(&p,ms()));
        g_hand_status=hand.status;
        if ((uint32_t)(ms()-logged)>=1000u) {
            snapshot_t s={hand.status,g_rf_link_status};
            (void)xQueueOverwrite(logs,&s); logged=ms();
        }
        vTaskDelay(1);
    }
}
#endif

void app_main(void)
{
    uint64_t id=0;
    /* No Wi-Fi/BT/ADC/I2S users yet. Same entropy prerequisite as Bridge. */
    bootloader_random_enable();
    for (unsigned i=0;i<4 && id==0;++i) esp_fill_random(&id,sizeof id);
    bootloader_random_disable();
#ifdef CONFIG_HAND_MPU6050_ENABLED
    mpu6050_bringup_start(); /* Separate task, after entropy; never a RF callback. */
#endif
    if (id==0) { ESP_LOGE("hand_m42a","RF HOLD: nonzero boot ID unavailable"); return; }
#ifdef CONFIG_RF_POLICY_ENABLED
    ESP_LOGI("hand_m42b","boot=%016llx NEUTRAL MOCK ONLY",(unsigned long long)id);
    policy_main(id);
#else
    rf_bench_start(true,id);
#endif
}

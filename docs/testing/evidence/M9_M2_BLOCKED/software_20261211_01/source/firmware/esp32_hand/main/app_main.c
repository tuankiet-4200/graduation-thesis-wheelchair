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
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
#if !defined(CONFIG_HAND_GESTURE_ENABLED) || !defined(CONFIG_HAND_MPU6050_ENABLED) || !defined(CONFIG_RF_POLICY_ENABLED) || defined(CONFIG_RF_OBSERVATION_ENABLED) || defined(CONFIG_HAND_AP_STA_OBSERVATION)
#error "M9 control requires real gesture + RF policy, exclusive of observation/AP"
#endif
#include "hand_control_input.h"
static hand_control_input_t control_input;
#ifdef CONFIG_HAND_CONTROL_BUTTON
#include "driver/gpio.h"
#include "hand_button.h"
static hand_button_t button;
#endif
#endif
#ifdef CONFIG_HAND_MPU6050_ENABLED
#include "mpu6050.h"
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
#if !defined(CONFIG_HAND_MPU6050_ENABLED) || !defined(CONFIG_HAND_GESTURE_ENABLED)
#error "NO-MOTOR observation requires real MPU6050 + D4.1C gesture input"
#endif
#include "mpu_observation.h"
static go_sender_t observation;
#endif
#ifdef CONFIG_RF_POLICY_ENABLED
static hand_policy_t hand;
volatile hp_status_t g_hand_status;
typedef struct { hp_status_t hand; rl_status_t link;
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
    hand_control_input_t input;
#ifdef CONFIG_HAND_CONTROL_BUTTON
    hand_button_t physical;
#endif
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    bool observation_only;proto_packet_t observation;
#endif
} snapshot_t;
static StaticQueue_t log_control;
static uint8_t log_storage[sizeof(snapshot_t)];
static QueueHandle_t logs;
static StaticTask_t log_task;
static StackType_t log_stack[4096/sizeof(StackType_t)];
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void logger(void *unused)
{
    (void)unused; snapshot_t s;bool timeout_logged=false;
    for (;;) if (xQueueReceive(logs,&s,portMAX_DELAY)==pdTRUE) {
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        if(s.observation_only) {
            const proto_packet_t *p=&s.observation;
            ESP_LOGI("gesture_obs","HAND OBS_ONLY boot=%016llx seq=%lu state=%s status=%u sample_ms=%lu age_ms=%u",
                (unsigned long long)p->body.observation.hand_boot_id,(unsigned long)p->seq,
                go_state_name(p->body.observation.state),(unsigned)p->body.observation.status,
                (unsigned long)p->body.observation.sample_ms,(unsigned)p->body.observation.sample_age_ms);
            continue;
        }
#endif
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
        rl_log_diagnostics("HAND",&s.link,&timeout_logged);
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
        ESP_LOGI("hand_m9","input accepted/rejected/waiting=%lu/%lu/%lu sample_ms=%lu neutral=%u",
            (unsigned long)s.input.accepted,(unsigned long)s.input.rejected,
            (unsigned long)s.input.waiting,(unsigned long)s.input.last_sample_ms,s.input.neutral_seen);
#ifdef CONFIG_HAND_CONTROL_BUTTON
        ESP_LOGI("hand_m9","GPIO27 state=%u presses/rejected/releases=%lu/%lu/%lu logical_arm=%u",
            (unsigned)s.physical.physical.state,(unsigned long)s.physical.presses,
            (unsigned long)s.physical.rejected,(unsigned long)s.physical.releases,s.physical.arm_level);
#endif
#endif
    }
}
static void policy_main(uint64_t id)
{
    uint8_t peer[6];
    if (!rl_init(peer) || !hp_init(&hand,id,peer)) { ESP_LOGE("hand_m42b","HOLD: peer/init not ready"); return; }
#ifdef CONFIG_HAND_CONTROL_BUTTON
    const gpio_config_t button_config={.pin_bit_mask=UINT64_C(1)<<GPIO_NUM_27,
        .mode=GPIO_MODE_INPUT,.pull_up_en=GPIO_PULLUP_ENABLE,
        .pull_down_en=GPIO_PULLDOWN_DISABLE,.intr_type=GPIO_INTR_DISABLE};
    if (gpio_config(&button_config)!=ESP_OK) {
        hp_fault(&hand); ESP_LOGE("hand_m9","HOLD: GPIO27 init failed"); return;
    }
#endif
    logs=xQueueCreateStatic(1,sizeof(snapshot_t),log_storage,&log_control);
    if (logs==NULL || xTaskCreateStatic(logger,"hand_log",sizeof log_stack,NULL,1,log_stack,&log_task)==NULL) {
        hp_fault(&hand); ESP_LOGE("hand_m42b","HOLD: logger init failed"); return;
    }
    vTaskPrioritySet(NULL,3);
    hp_token_t active={0};
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    observation.boot_id=id;
#endif
    uint32_t logged=ms();
    for (;;) {
        uint32_t now=ms(); hp_poll(&hand,now); rl_poll(now);
        rl_event_t e;
        for (unsigned i=0;i<RL_EVENTS && rl_event(&e,ms());++i) {
            if (e.tx) {
                if(e.owner==RL_CONTROL) hp_complete(&hand,active,e.success);
#ifdef CONFIG_RF_OBSERVATION_ENABLED
                else if(e.success) ++observation.completed;
                else ++observation.failed;
#endif
            }
            else if (hp_grant(&hand,e.peer,e.raw,e.length,e.at_ms,ms())) {
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
                hc_after_grant(&control_input,&hand,ms());
#endif
            }
        }
        if (!rl_healthy() && !hand.status.fault) hp_fault(&hand);
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
        hc_snapshot_t sample;
        bool available=mpu6050_control_read(&sample);
#ifdef CONFIG_HAND_CONTROL_BUTTON
        hb_step(&button,&control_input,&hand,available?&sample:NULL,
                gpio_get_level(GPIO_NUM_27)!=0,ms());
#else
        /* Prior M9 input profile intentionally keeps operator inputs unbound. */
        hc_step(&control_input,&hand,available?&sample:NULL,(hc_operator_t){0},ms());
#endif
#else
        /* Fresh neutral mock only. IMU bring-up logs have no input/motion path,
         * ARM edge, debugger motion command or periodic bench REPORT. */
        hp_sample(&hand,(hp_input_t){.valid=true,.command=PROTO_STOP},ms());
#endif
        proto_packet_t p;
        if (rl_idle() && hp_take(&hand,ms(),&p,&active)) hp_sent(&hand,active,rl_send(&p,ms()));
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        /* Control selection above always wins. Read latest IMU only with a free
         * slot; no saved prepared packet/control token across a yield. */
        if(rl_idle()) {
            go_snapshot_t input;
            if(mpu6050_observation_read(&input) && go_prepare(&observation,&input,ms(),&p)) {
                bool sent=rl_send_observation(&p,ms());
                go_attempt_end(&observation,ms());
                if(sent) {
                    snapshot_t s={.observation_only=true,.observation=p};
                    (void)xQueueOverwrite(logs,&s);
                } else ++observation.failed;
            }
        }
#endif
        g_hand_status=hand.status;
        if ((uint32_t)(ms()-logged)>=1000u) {
            snapshot_t s={.hand=hand.status,.link=g_rf_link_status};
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
            s.input=control_input;
#ifdef CONFIG_HAND_CONTROL_BUTTON
            s.physical=button;
#endif
#endif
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
#ifdef CONFIG_HAND_CONTROL_GESTURE_INPUT
#ifdef CONFIG_HAND_CONTROL_BUTTON
    ESP_LOGI("hand_m9","boot=%016llx REAL GESTURE + GPIO27 DEAD-MAN; VM OFF",
             (unsigned long long)id);
#else
    ESP_LOGI("hand_m9","boot=%016llx REAL GESTURE CONTROL; ARM/ENABLE/OPERATOR_STOP=UNBOUND; VM OFF",
             (unsigned long long)id);
#endif
#else
    ESP_LOGI("hand_m42b","boot=%016llx NEUTRAL MOCK ONLY",(unsigned long long)id);
#endif
    policy_main(id);
#else
    rf_bench_start(true,id);
#endif
}

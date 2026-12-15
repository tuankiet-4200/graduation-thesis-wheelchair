#include "sdkconfig.h"
#include "icr.h"
#include "espnow_link.h"
#include "hand_control_input.h"
#include "mpu6050.h"
#include "driver/gpio.h"
#include "esp_random.h"
#include "bootloader_random.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#ifdef HAND_RF_TWO_STAGE
#include "hand_rf.h"
#endif
#if !CONFIG_ICR_ENABLED || !CONFIG_HAND_MPU6050_ENABLED || !CONFIG_HAND_GESTURE_ENABLED || !CONFIG_HAND_GESTURE_MAPPING_VERIFIED
#error ICR_requires_verified_physical_input
#endif
static icr_hand_t hand;
volatile icr_hand_t g_icr_hand;
static StaticQueue_t diag_control;
static uint8_t diag_storage[sizeof(hc_icr_diag_t)];
static QueueHandle_t diag_queue;
bool hc_icr_diag_read(hc_icr_diag_t *out)
{ return out && diag_queue && xQueuePeek(diag_queue,out,0)==pdTRUE; }
static void publish_diag(bool high,uint32_t now,bool held)
{
    hc_icr_diag_t d={.at_ms=now,.intent=(ICR_LITE && !hand.active)?0:hand.intent,.raw_high=high,
        .debounced=(uint8_t)hand.button.state,.qualified=hand.qualified,
        .reason=held?ICR_H_RF_HOLD:hand.reason};
    if(diag_queue) (void)xQueueOverwrite(diag_queue,&d);
}
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
void app_main(void)
{
    uint64_t id=0;bootloader_random_enable();
    for(unsigned i=0;i<4 && !id;++i) esp_fill_random(&id,sizeof id);
    bootloader_random_disable();if(!id) return;
    const gpio_config_t c={.pin_bit_mask=UINT64_C(1)<<GPIO_NUM_27,.mode=GPIO_MODE_INPUT,
        .pull_up_en=GPIO_PULLUP_ENABLE,.pull_down_en=GPIO_PULLDOWN_DISABLE,.intr_type=GPIO_INTR_DISABLE};
    uint8_t peer[6];
    if(gpio_config(&c)!=ESP_OK) return;
#ifdef HAND_RF_TWO_STAGE
    if(!rl_use_latest())return;
#endif
    if(!rl_init(peer))return;
    icr_hand_init(&hand,id);
    diag_queue=xQueueCreateStatic(1,sizeof(hc_icr_diag_t),diag_storage,&diag_control);
    mpu6050_bringup_start();
#ifdef HAND_RF_TWO_STAGE
    hr_hand_t rf={0};uint32_t publish_at=ms()-ICR_PERIOD_MS;
    ESP_LOGI("icr_hand","HAND RF4 two-stage boot=%016llx",(unsigned long long)id);
    for(;;){
        rl_poll(ms());rl_event_t event;
        for(unsigned i=0;i<RL_EVENTS && rl_event(&event,ms());++i){
            hr_packet_t p;
            if(!event.tx && (uint32_t)(ms()-event.at_ms)<=ICR_QUEUE_MS && hr_decode(event.raw,event.length,&p)>0)
                (void)hr_hand_challenge(&rf,&hand,&p,event.at_ms);
        }
        hc_snapshot_t s={0};bool available=mpu6050_control_read(&s);uint32_t now=ms();
        /* Calibrated transitional samples are fresh source data, but never a
         * directional permit. Preserve V2's restrictive pause/Neutral recovery. */
        bool sensor=available && (s.ready || s.transitioning) && s.have_sample &&
            (uint32_t)(now-s.acquired_ms)<=ICR_SAMPLE_MS;
        bool valid=s.ready && sensor && s.state>=HG_NEUTRAL && s.state<=HG_RIGHT;
        uint8_t command=valid?(uint8_t)(s.state-HG_NEUTRAL):0;
        bool high=gpio_get_level(GPIO_NUM_27)!=0;
        bool link=rl_healthy() && hr_hand_fresh(&rf,now);
        if(!link)icr_hand_input(&hand,high,false,false,0,now,now);
        else icr_hand_input(&hand,high,valid,sensor && s.transitioning,command,s.acquired_ms,now);
        /* STOP may preempt a fixed slot once; all repeated/current reports use
         *20ms slots. Do not consume a press-in-Neutral publication before a
         * genuinely post-challenge sample is available. */
        if(rl_healthy() && rf.have && (hand.stop_pending ||
#if ICR_HAND_INTERACTIVE_V2
            hand.restrict_pending ||
#endif
            (uint32_t)(now-publish_at)>=ICR_PERIOD_MS)){
            if(hand.stop_pending || (sensor && hr_hand_sample(&rf,s.acquired_ms,now))){
                icr_packet_t p;hr_packet_t report;uint8_t raw[HR_BYTES];publish_at=now;
                if(icr_hand_take(&hand,now,s.acquired_ms,valid,&p)){
                    p.hand=id;
                    if(hr_hand_report(&rf,&p,s.acquired_ms,ms(),sensor,&report) && hr_encode(&report,raw))
                        (void)rl_send_latest(raw,sizeof raw,ms());
                }
            }
        }
        publish_diag(high,ms(),!link);g_icr_hand=hand;vTaskDelay(1);
    }
#else
    ESP_LOGI("icr_hand","%s boot=%016llx",ICR_LITE?"B_LITE_HAND wire3":"ICR_B1_HAND output inhibited;",(unsigned long long)id);
    uint32_t rf_suspensions=0;
    for(;;) {
        uint32_t now=ms();rl_poll(now);rl_event_t event;
        for(unsigned i=0;i<RL_EVENTS && rl_event(&event,ms());++i) {
            icr_packet_t p;
            if(!event.tx && (uint32_t)(ms()-event.at_ms)<=ICR_QUEUE_MS && icr_decode(event.raw,event.length,&p))
                icr_hand_status(&hand,&p,ms());
        }
        hc_snapshot_t s={0};bool available=mpu6050_control_read(&s);
        bool valid=available && s.ready && s.have_sample && s.state>=HG_NEUTRAL && s.state<=HG_RIGHT;
        uint8_t command=valid?(uint8_t)(s.state-HG_NEUTRAL):0;
        now=ms();
        bool high=gpio_get_level(GPIO_NUM_27)!=0;
        bool interrupted=g_rf_link_status.suspensions!=rf_suspensions;
        rf_suspensions=g_rf_link_status.suspensions;
        if(interrupted) hand.stop_pending=true;
        if(!rl_healthy() || g_rf_link_status.tx_suspended || interrupted) {
            /* No old intent survives a TX interruption, including a callback
             * recovered in this very loop. STOP precedes the next publication;
             * a new session can also revoke it. A held button cannot rearm. */
            icr_hand_input(&hand,high,false,false,0,now,now);publish_diag(high,now,true);
            g_icr_hand=hand;vTaskDelay(1);continue;
        }
        icr_hand_input(&hand,high,valid,available && s.have_sample && s.transitioning,command,s.acquired_ms,now);
        icr_packet_t p;uint8_t raw[ICR_RAW_SIZE];
        if(rl_idle() && icr_hand_take(&hand,ms(),s.acquired_ms,valid,&p) && icr_encode(&p,raw))
            (void)rl_send_raw(raw,sizeof raw,ms());
        publish_diag(high,ms(),false);g_icr_hand=hand;vTaskDelay(1);
    }
#endif
}

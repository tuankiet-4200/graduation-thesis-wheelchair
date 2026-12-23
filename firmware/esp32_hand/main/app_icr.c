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
#include "hand_mode.h"
#include "triple_click.h"
#endif
#if !CONFIG_ICR_ENABLED || !CONFIG_HAND_MPU6050_ENABLED || !CONFIG_HAND_GESTURE_ENABLED || !CONFIG_HAND_GESTURE_MAPPING_VERIFIED
#error ICR_requires_verified_physical_input
#endif
static icr_hand_t hand;
volatile icr_hand_t g_icr_hand;
#if HAND_MODE_TRIPLE_CLICK
static void mode_ui_tick(hm_hand_t *h,uint32_t now)
{
    bool pending=h->assembling || h->waiting;hm_hand_tick(h,now);
    if(pending && !h->assembling && !h->waiting && h->uncertain)
        ESP_LOGW("hand_mode","UNKNOWN gesture=%lu; next manual Triple Click queries only",
            (unsigned long)h->serial);
}
/* Diagnostic bits only; never an alternate eligibility/authorization gate.
 * bits0..9: radio, RF have, RF fresh, mailbox available, ready, have_sample,
 * sample age valid, state in range, not transitioning, zero command. */
static unsigned mode_eligibility_bits(bool radio,const hr_hand_t *rf,bool available,
                                     const hc_snapshot_t *s,uint8_t command,uint32_t now)
{
    return (radio?1u:0u)|(rf->have?2u:0u)|(hr_hand_fresh(rf,now)?4u:0u)|
        (available?8u:0u)|(s->ready?16u:0u)|(s->have_sample?32u:0u)|
        ((uint32_t)(now-s->acquired_ms)<=ICR_SAMPLE_MS?64u:0u)|
        (s->state>=HG_NEUTRAL && s->state<=HG_RIGHT?128u:0u)|
        (!s->transitioning?256u:0u)|(!command?512u:0u);
}
#endif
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
    ESP_LOGI("icr_hand","HAND RF%u two-stage boot=%016llx",HR_VERSION,(unsigned long long)id);
#if HAND_MODE_TRIPLE_CLICK
    tc_t clicks;tc_config_t click_config;tc_defaults(&click_config);
    if(!tc_init(&clicks,&click_config))return;
    hm_hand_t mode_control={0};
    momentary_button_t input_button;mb_reset(&input_button);

#ifdef CONFIG_HAND_MANUAL_CALIBRATION
    bool mode_reserved=false;
    uint32_t cal_generation=0,cal_started=0;uint8_t cal_action=HC_CAL_NONE;
    uint64_t cal_epoch=0,cal_bridge=0;
    uint32_t cal_last_low=0;
    bool cal_hold=false,cal_last_high=true,cal_cancelled=false,cal_denied=false,cal_candidate_started=false;
#endif
#endif
    for(;;){
        rl_poll(ms());rl_event_t event;
        for(unsigned i=0;i<RL_EVENTS && rl_event(&event,ms());++i){
            hr_packet_t p;
            if(!event.tx && (uint32_t)(ms()-event.at_ms)<=ICR_QUEUE_MS && hr_decode(event.raw,event.length,&p)>0){
#if HAND_MODE_TRIPLE_CLICK
                mode_ui_tick(&mode_control,ms());
                if(p.type==HR_MODE_RESULT){
                    if(hm_hand_result(&mode_control,&p,id)){
                        icr_hand_init(&hand,id); /* ACK is never movement credit. */
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
                        /* Only actual MODE success proves the central stationary
                         * gate + revocation. QUERY/refusal/cache is not this grant.
                         * PC Voice must be closed before this operator workflow. */
                        cal_epoch=p.flags==HM_CONFIRMED && p.command==ICR_VOICE?p.session:0;
                        cal_bridge=cal_epoch?p.bridge:0;
                        cal_action=HC_CAL_CANCEL;
#endif
                        ESP_LOGI("hand_mode","RESULT gesture=%lu attempt=%lu outcome=%u known=%u actual=%u epoch=%016llx",
                            (unsigned long)p.seq,(unsigned long)p.intent,p.flags,mode_control.known?1u:0u,
                            p.command,(unsigned long long)p.session);
                    }
                    continue;
                }
                uint64_t old_bridge=rf.have?rf.challenge.bridge:0;
#endif
                bool accepted=hr_hand_challenge(&rf,&hand,&p,event.at_ms);(void)accepted;
#if HAND_MODE_TRIPLE_CLICK
                if(accepted && old_bridge && old_bridge!=p.bridge){
                    (void)tc_init(&clicks,&click_config);
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
                    cal_action=HC_CAL_CANCEL;
                    cal_epoch=cal_bridge=0;
#endif
                    mode_control.assembling=mode_control.waiting=mode_control.known=false;
                    mode_control.uncertain=mode_control.serial!=0; /* Reconcile only prior mode work; ordinary boot recovery is unchanged. */
                    mode_control.bridge=p.bridge;
                }
#endif
            }
        }
        hc_snapshot_t s={0};bool available=mpu6050_control_read(&s);uint32_t now=ms();
        /* Calibrated transitional samples are fresh source data, but never a
         * directional permit. Preserve V2's restrictive pause/Neutral recovery. */
        bool sensor=available && (s.ready || s.transitioning) && s.have_sample &&
            (uint32_t)(now-s.acquired_ms)<=ICR_SAMPLE_MS;
        bool valid=s.ready && sensor && s.state>=HG_NEUTRAL && s.state<=HG_RIGHT;
        uint8_t command=valid?(uint8_t)(s.state-HG_NEUTRAL):0;
        bool high=gpio_get_level(GPIO_NUM_27)!=0;
        bool radio_healthy=rl_healthy();
        bool link=radio_healthy && hr_hand_fresh(&rf,now);
#if HAND_MODE_TRIPLE_CLICK
        mode_ui_tick(&mode_control,now);
        bool control_busy=mode_control.assembling || mode_control.waiting;
        bool control_waiting=mode_control.waiting;
        bool input_press_edge=!high && input_button.state==MB_RELEASED && !input_button.timing;
        (void)input_press_edge;
        (void)mb_poll(&input_button,high,now);
        bool input_physical=link && available && s.have_sample && s.raw_valid &&
            (uint32_t)(now-s.acquired_ms)<=ICR_SAMPLE_MS;
        /* UNKNOWN must never authorize movement, but cannot suppress genuine
         * released-Neutral proof needed by the separate F-01/K0 path. */
        bool control_hold=control_busy || (mode_control.uncertain && (!high || !valid || command));
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
        if(cal_hold && high && !clicks.clicks && !clicks.pending_release && !clicks.manual_reserved &&
           (uint32_t)(now-cal_last_low)>clicks.config.gap_max_ms)cal_hold=false;
        bool raw_physical=link && available && s.have_sample && s.raw_valid &&
            (uint32_t)(now-s.acquired_ms)<=ICR_SAMPLE_MS;
        bool cal_voice=cal_epoch && cal_bridge==rf.challenge.bridge &&
            cal_epoch==rf.challenge.session && cal_epoch==hand.context.session &&
            mode_control.known && !mode_control.uncertain && !control_busy &&
            mode_control.actual_mode==ICR_VOICE && hand.context.state==HR_OUTPUT_OFF;
        bool cal_admitted=raw_physical && !hand.moved && hand.context.state==HR_OUTPUT_OFF &&
            (!s.reference_valid || cal_voice);
        /* Reserve BEFORE the first raw LOW can qualify an ordinary press.
         * First-ever calibration is safe because no calibrated direction exists.
         * Replacement uses the epoch-bound stationary VOICE selection above. */
        if(cal_admitted && !high && !cal_last_high && !cal_hold) {
            /* A LOW already held when admission arrives is never a fresh edge. */
            cal_admitted=false;
        }
        if(cal_admitted && !high && cal_last_high && !cal_hold){
            cal_hold=true;cal_cancelled=false;cal_denied=false;cal_candidate_started=false;
            ESP_LOGI("manual_cal","ADMITTED %s; HAND reserved from first edge; VM must be disconnected, PC Voice closed",
                     s.reference_valid?"REPLACE_VOICE":"FIRST_REFERENCE");
        }
        if(cal_hold && !high)cal_last_low=now;
        /* Reserving input must not swallow a real release STOP. */
        if(cal_hold && high && !cal_last_high)hand.stop_pending=true;
        bool cal_stored=cal_candidate_started && s.calibration_generation==cal_generation && s.calibration_result==2;
        if(cal_hold && cal_candidate_started && s.calibration_generation==cal_generation && s.calibration_result==3){
            if(!cal_cancelled)ESP_LOGW("manual_cal","PREVIEW_REJECTED; long-hold calibration cancelled, short-click eligibility independent");
            cal_cancelled=true;cal_action=HC_CAL_CANCEL; /* Never resume a failed candidate while held. */
        }
        if(cal_hold && !cal_admitted && !cal_cancelled){
            cal_cancelled=true;cal_action=HC_CAL_CANCEL;
            if(!cal_stored)ESP_LOGW("manual_cal","REJECT %s; current reference retained; release required",
                !link?"RF_NOT_FRESH":!available?"MAILBOX_MISSING":!s.have_sample?"IMU_SAMPLE_MISSING":
                !s.raw_valid?"RAW_IMU_INVALID":(uint32_t)(now-s.acquired_ms)>ICR_SAMPLE_MS?"IMU_SAMPLE_STALE":
                hand.context.state!=HR_OUTPUT_OFF?"CENTRAL_OUTPUT_NOT_OFF":
                !cal_voice && s.reference_valid?"VOICE_EPOCH_OR_MODE_PROOF_LOST":"HAND_ALREADY_MOVED");
        }
        cal_last_high=high;
        /* Two completed short clicks reserve press3 BEFORE deadman processing.
         * A normal press without that prefix has no additional movement delay. */
        if(high && !clicks.clicks && !clicks.pending_release && !clicks.cooldown && !clicks.manual_reserved)mode_reserved=false;
        if(input_press_edge && !mode_reserved && raw_physical && (!valid || command))mode_reserved=true;
        control_hold=control_hold || cal_hold || mode_reserved || clicks.clicks>0 || clicks.manual_reserved;
#endif
        uint8_t hand_db_before=(uint8_t)hand.button.state;bool active_before=hand.active;
        (void)hand_db_before;(void)active_before; /* Host SDK shims may discard log arguments. */
#else
        bool control_busy=false,control_hold=false,control_waiting=false,input_physical=false;
#endif
        if(!link || control_hold)icr_hand_input(&hand,high,false,false,0,now,now);
        else icr_hand_input(&hand,high,valid,sensor && s.transitioning,command,s.acquired_ms,now);
#if HAND_MODE_TRIPLE_CLICK
        /* The ordinary dead-man above sees first HIGH before this observer. */
        uint8_t hand_db_after=(uint8_t)hand.button.state;bool active_after=hand.active;
        uint8_t click_db_before=(uint8_t)clicks.button.state;
        (void)hand_db_after;(void)active_after;(void)click_db_before;
        bool neutral=link && valid && !s.transitioning && !command;
        (void)neutral;
        bool mode_safe=link && available && s.have_sample && s.raw_valid && s.reference_valid &&
            (uint32_t)(now-s.acquired_ms)<=ICR_SAMPLE_MS && !hand.moved && hand.context.state==HR_OUTPUT_OFF;
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
        bool physical=raw_physical && !hand.moved;
        bool cal_safe=cal_hold && cal_admitted && !cal_cancelled;
        /* Reserve the third press even on an old/non-idle Bridge. It must not
         * fall through to ordinary motion just because calibration is denied. */
        bool mode_gesture;
        /* Preview begins on press3, before short-click vs long-hold is known.
         * Its stricter stability failure may cancel CALIBRATION only; it is not
         * evidence that a fresh/raw-valid short mode gesture became unsafe.
         * cal_safe still independently gates every PREPARE/FINISH/NVS action. */
        mode_gesture=tc_manual_step(&clicks,high,mode_safe,physical,now);
        if(!cal_hold && !cal_denied && clicks.clicks==2 && clicks.button.state==MB_HELD &&
           (uint32_t)(now-clicks.press_low)>clicks.config.press_max_ms){
            cal_denied=true;
            ESP_LOGW("manual_cal","REJECT REPLACEMENT_REQUIRES_CONFIRMED_STATIONARY_VOICE; old reference retained");
        }
        if(high && !clicks.clicks && !clicks.pending_release && !clicks.cooldown)cal_denied=false;
        if(clicks.manual_prepare){
            if(!cal_safe)cal_action=HC_CAL_CANCEL;
            else if(cal_generation!=UINT32_MAX){++cal_generation;cal_started=now;cal_action=HC_CAL_PREPARE;cal_candidate_started=true;}
            else {cal_action=HC_CAL_CANCEL;cal_cancelled=true;
                ESP_LOGW("manual_cal","REJECT GENERATION_EXHAUSTED; reference retained");}
        }
        if(clicks.manual_commit){cal_action=cal_safe?HC_CAL_FINISH:HC_CAL_CANCEL;icr_hand_input(&hand,high,false,false,0,now,now);}
        if(clicks.manual_cancel || !physical)cal_action=HC_CAL_CANCEL;
        if(mode_gesture){cal_action=HC_CAL_CANCEL;cal_cancelled=true;}
        mpu6050_calibration_control(cal_generation,cal_action,cal_safe,cal_started,now);
#else
        bool mode_gesture=tc_step(&clicks,high,neutral,now);
#endif
        if(mode_gesture){
            hm_hand_gesture(&mode_control,rf.challenge.bridge,now);
        }
        if(mode_control.assembling && (!mode_safe || !high)){
            mode_control.assembling=false;mode_control.uncertain=true;mode_control.outcome=HM_UNKNOWN;
        }
#endif
        /* STOP may preempt a fixed slot once; all repeated/current reports use
         *20ms slots. Do not consume a press-in-Neutral publication before a
         * genuinely post-challenge sample is available. */
        bool sent_stop=hand.stop_pending;
        if(rl_healthy() && rf.have && (hand.stop_pending ||
#if ICR_HAND_INTERACTIVE_V2
            hand.restrict_pending ||
#endif
            ((!control_busy || control_waiting) && (uint32_t)(now-publish_at)>=ICR_PERIOD_MS))){
            if(hand.stop_pending || ((sensor || input_physical) && hr_hand_sample(&rf,s.acquired_ms,now))){
                icr_packet_t p;hr_packet_t report;uint8_t raw[HR_BYTES];publish_at=now;
                bool publish_valid=valid;
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
                publish_valid=publish_valid && !cal_hold; /* No fabricated released/Neutral proof during calibration reservation. */
#endif
                if(icr_hand_take(&hand,now,s.acquired_ms,publish_valid,&p)){
                    p.hand=id;
                    if(control_busy && p.type==ICR_COMMAND){p.flags=0;p.intent=0;p.command=0;}
                    if(hr_hand_report(&rf,&p,s.acquired_ms,ms(),sensor || input_physical,&report)){
#if HAND_MODE_TRIPLE_CLICK
                        if(input_physical && report.type==HR_REPORT){report.flags|=HR_INPUT_VALID;
                            if(!high || input_button.state!=MB_RELEASED)report.flags|=HR_INPUT_HELD;}
#endif
                        if(hr_encode(&report,raw))(void)rl_send_latest(raw,sizeof raw,ms());
                    }
                }
            }
        }
#if HAND_MODE_TRIPLE_CLICK
        /* Share the unchanged latest-send API and20ms slots. STOP always wins
         * this loop; no new callback owner or publication retry is introduced. */
        if(!sent_stop && !hand.stop_pending && rl_idle() &&
           (uint32_t)(now-publish_at)>=ICR_PERIOD_MS){
            hr_packet_t request;uint8_t raw[HR_BYTES];
            if(hm_hand_packet(&mode_control,&rf,id,s.acquired_ms,now,mode_safe && high && input_button.state==MB_RELEASED,&request) && hr_encode(&request,raw)){
                bool submitted=rl_send_latest(raw,sizeof raw,now);publish_at=now;
                ESP_LOGI("hand_mode","SUBMIT gesture=%lu attempt=%lu accepted=%u epoch=%016llx",
                    (unsigned long)request.seq,(unsigned long)request.intent,submitted?1u:0u,
                    (unsigned long long)request.session);
                mode_control.assembling=false;mode_control.waiting=submitted;
                mode_control.sent_at=now;
                if(!submitted){mode_control.uncertain=true;mode_control.outcome=HM_UNKNOWN;}
            }
        }
#else
        (void)sent_stop;
#endif
#if HAND_MODE_TRIPLE_CLICK
        /* Edge-only diagnostics AFTER the ordinary priority STOP/report path.
         * No per-poll/held/idle logging, new task, queue or movement wait. */
        tc_diag_t click_diag;
        if(tc_diag_take(&clicks,&click_diag)){
            if(click_diag.reason==TC_ELIGIBILITY_LOST){
                unsigned eligibility=mode_eligibility_bits(radio_healthy,&rf,available,&s,command,now);(void)eligibility;
                ESP_LOGI("hand_mode","CLICK REJECT t=%lu p=%lu g=%lu total=%lu n=%u why=ELIGIBILITY_LOST e=%03x ra=%lu sa=%lu st=%u db=%u/%u/%u a=%u/%u hold=%u raw=%u mode=%u",
                    (unsigned long)click_diag.at_ms,(unsigned long)click_diag.press_ms,
                    (unsigned long)click_diag.gap_ms,(unsigned long)click_diag.total_ms,
                    (unsigned)click_diag.clicks,eligibility,
                    (unsigned long)(now-rf.received_at),(unsigned long)(now-s.acquired_ms),
                    (unsigned)s.state,(unsigned)click_db_before,(unsigned)hand_db_before,(unsigned)hand_db_after,
                    active_before?1u:0u,active_after?1u:0u,control_hold?1u:0u,
                    s.raw_valid?1u:0u,mode_safe?1u:0u);
            }else
                ESP_LOGI("hand_mode","CLICK %s t=%lu p=%lu g=%lu total=%lu n=%u why=%s",
                    tc_edge_name(click_diag.edge),(unsigned long)click_diag.at_ms,
                    (unsigned long)click_diag.press_ms,(unsigned long)click_diag.gap_ms,
                    (unsigned long)click_diag.total_ms,(unsigned)click_diag.clicks,
                    tc_reason_name(click_diag.reason));
        }
        if(mode_gesture)
            ESP_LOGI("hand_mode","REQUEST gesture=%lu attempt=%lu query=%u",
                (unsigned long)mode_control.serial,(unsigned long)mode_control.attempt,mode_control.query?1u:0u);
#endif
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

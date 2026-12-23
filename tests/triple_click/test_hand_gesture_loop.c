/* Actual Hand loop, publisher, button/V2 core, RF lease and central core.
 * Calibrated input mailbox/radio/clock are scripted peripherals. */
#include "../icr_bridge/idf_shim.h"
#define CONFIG_HAND_MPU6050_ENABLED 1
#define CONFIG_HAND_GESTURE_ENABLED 1
#define CONFIG_HAND_GESTURE_MAPPING_VERIFIED 1
#define GPIO_NUM_27 27
#define GPIO_MODE_INPUT 1
#define GPIO_PULLUP_ENABLE 1
#define GPIO_PULLDOWN_DISABLE 0
#define GPIO_INTR_DISABLE 0
typedef struct {uint64_t pin_bit_mask;int mode,pull_up_en,pull_down_en,intr_type;} gpio_config_t;
esp_err_t gpio_config(const gpio_config_t *);
int gpio_get_level(int);
#include <assert.h>
#include <setjmp.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
static void info_log(const char *,const char *,...) __attribute__((format(printf,2,3)));
#undef ESP_LOGI
#define ESP_LOGI(...) info_log(__VA_ARGS__)
#undef ESP_LOGW
#define ESP_LOGW(...) info_log(__VA_ARGS__)
#include "../../firmware/esp32_hand/main/app_icr.c"
#include "hand_mode_bridge.h"
static hmb_t coordinator;static vbl_t vm;
static unsigned control_requests,mode_requests;

static jmp_buf done;
static const char *which;
static uint32_t tick=1;
static unsigned checks,packets,stops,directions;
static unsigned press_logs,release_logs,reject_logs,complete_logs,request_logs;
static bool expect_release_stop;static unsigned verified_release_stops;
static uint32_t rejection_at,rejection_press,rejection_total;static unsigned rejection_clicks;
static unsigned rejection_mask;
static bool emitted,diag_present;
static hc_icr_diag_t diagnostic;
static hr_bridge_t gateway;
static hr_packet_t last_challenge;
static icr_runtime_t central;
static bool is(const char *s);
static bool recal_case(void){return !strncmp(which,"recal_",6);}
static bool recal_short_case(void){return !strncmp(which,"recal_short3",12);}
volatile rl_status_t g_rf_link_status;
#define C(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL Hand RF %s t=%u line%d %s\n",which,tick,__LINE__,#x);assert(x);}}while(0)
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
static unsigned cal_previews,cal_commits;static uint32_t observed_cal_generation;
void mpu6050_calibration_control(uint32_t generation,uint8_t action,bool permitted,uint32_t started,uint32_t now)
{
    (void)started;(void)now;
    if(action==HC_CAL_PREPARE && permitted && generation!=observed_cal_generation){++cal_previews;observed_cal_generation=generation;}
    if(action==HC_CAL_FINISH && permitted && cal_commits==0)++cal_commits;
    if(action==HC_CAL_FINISH)C(!g_icr_hand.active && !g_icr_hand.command);

}
#endif
static bool is(const char *s){return !strcmp(which,s);}
static bool eligibility_case(void){return !strncmp(which,"elig_",5);}
static bool eligibility_fault(void){return eligibility_case() && !strstr(which,"_clean");}
static bool initial_voice(void){return strstr(which,"elig_voice_")!=NULL || is("mode_voice_outside");}
static bool inject(const char *s){return eligibility_case() && tick==458 && strstr(which,s)!=NULL;}
static bool high(void)
{
    /* First LOW100, HIGH286, qualified release306; second LOW449.
     * At458 it is only a9ms candidate, not a completed short press.
     * Remaining synthetic presses complete a903ms eligible baseline. */
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
    if(recal_case())return !((tick>=100 && tick<250)||(tick>=400 && tick<550)||(tick>=700 && tick<850)||
        (tick>=2000 && tick<2150)||(tick>=2300 && tick<2450)||
        (tick>=2600 && tick<(recal_short_case()?2750u:is("recal_rearm")?6100u:5700u))||
        (is("recal_retry_failed") && ((tick>=7000 && tick<7150)||(tick>=7300 && tick<7450)||(tick>=7600 && tick<10700)))||
        (is("recal_rearm") && tick>=7100 && tick<7500));
    if(!strncmp(which,"manual_",7))return !((tick>=100 && tick<250)||(tick>=400 && tick<550)||(tick>=700 && tick<3800));
#endif
    if(eligibility_case())return !((tick>=100 && tick<286)||(tick>=449 && tick<636)||(tick>=816 && tick<983));
    if(is("natural"))return !((tick>=100 && tick<400)||(tick>=650 && tick<950)||(tick>=1200 && tick<1500));
    if(tick>=100 && tick<200)return false;
    if(tick>=300 && tick<400)return false;
    if(tick>=500 && tick<600)return false;
    if(!strncmp(which,"mode_",5))return true;
    if(tick>=1400 && tick<1500)return false;
    if(tick>=1600 && tick<1700)return false;
    if(tick>=1800 && tick<1900)return false;
    /* Direction-bearing held input must not restart after the mode ACK. */
    if(tick>=1942 && tick<2150)return false;
    return true;
}
static uint8_t gesture(void)
{
    if(is("mode_hand_mixed"))return (uint8_t)(tick>=300 && tick<500?0u:1u);
    if(!strncmp(which,"mode_",5))return 1;
    if(recal_case()){
        if(is("recal_short3"))return 0;
        if(is("recal_rearm") && tick>=6100)return tick>=7145 && tick<7500?1u:0u;
        return tick>=(is("recal_transition")?2045u:1600u)?1u:0u;
    }
    if(is("manual_recal_outside"))return tick>=60?1u:0u;
    if(is("manual_recal_prefix_motion"))return tick>=145?1u:0u;
    return !eligibility_case() && tick>=1942 && tick<2150?1u:0u;
}
bool rl_idle(void){return true;}
int64_t esp_timer_get_time(void){return (int64_t)tick*1000;}
void bootloader_random_enable(void){}
void bootloader_random_disable(void){}
void esp_fill_random(void *p,size_t n){uint64_t id=30;C(n==8);memcpy(p,&id,n);}
esp_err_t gpio_config(const gpio_config_t *p){C(p->pin_bit_mask==(UINT64_C(1)<<27));return ESP_OK;}
int gpio_get_level(int pin)
{
    C(pin==27);bool released=high();
    if(released && hand.active && hand.button.state==MB_HELD)expect_release_stop=true;
    return released;
}
void mpu6050_bringup_start(void){}
bool mpu6050_control_read(hc_snapshot_t *s)
{
    *s=(hc_snapshot_t){.state=(hg_state_t)(HG_NEUTRAL+gesture()),.ready=true,.have_sample=true,.acquired_ms=tick-1,.raw_valid=true,.reference_valid=true};
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
    s->raw_valid=true;
    s->reference_valid=strncmp(which,"manual_",7)!=0 || !strncmp(which,"manual_recal_",13);
    if(is("manual_noref")){s->ready=false;s->state=HG_INVALID;}
    if(is("recal_raw") && tick==3200)s->raw_valid=false;
    if(is("recal_stale") && tick==3200)s->acquired_ms=tick-ICR_SAMPLE_MS-1u;
    if(recal_case()){
        s->calibration_generation=observed_cal_generation;
        if(cal_commits)s->calibration_result=2;
        if((is("recal_candidate_failed") || is("recal_retry_failed")) && tick>=3200 && observed_cal_generation==1)s->calibration_result=3;
        /* Retained hardware pattern: cal preview fails on press3 at39ms,
         * while the raw sample remains acceptable for a SHORT mode gesture. */
        if(is("recal_short3_gyro") && tick>=2630 && observed_cal_generation==1)s->calibration_result=3;
        if(is("recal_short3_raw") && tick==2630){s->raw_valid=false;s->ready=false;s->state=HG_INVALID;}
    }
#endif
    if(is("mode_hand_unclassified")){s->ready=false;s->state=HG_AMBIGUOUS;}
    if(inject("_ready"))s->ready=false;
    if(inject("_sample"))s->have_sample=false;
    if(inject("_stale"))s->acquired_ms=tick-ICR_SAMPLE_MS-1;
    if(inject("_transition")){s->ready=false;s->transitioning=true;s->state=HG_AMBIGUOUS;}
    if(inject("_direction"))s->state=HG_FORWARD;
    if(inject("_state"))s->state=HG_INVALID;
    if(inject("_available"))return false;
    if(is("sample_before") && tick>=180 && tick<800)s->acquired_ms=tick-60;
    if(is("transition") && tick>=300 && tick<350){s->ready=false;s->state=HG_AMBIGUOUS;s->transitioning=true;}
    return true;
}
QueueHandle_t xQueueCreateStatic(unsigned n,unsigned size,uint8_t *p,StaticQueue_t *c)
{C(n==1 && size==sizeof diagnostic && p && c);return &diagnostic;}
int xQueueOverwrite(QueueHandle_t q,const void *p){C(q==&diagnostic);memcpy(&diagnostic,p,sizeof diagnostic);diag_present=true;return pdTRUE;}
int xQueuePeek(QueueHandle_t q,void *p,unsigned n){C(q==&diagnostic && !n);if(!diag_present)return 0;memcpy(p,&diagnostic,sizeof diagnostic);return pdTRUE;}
bool rl_use_latest(void){return true;}
bool rl_init(uint8_t p[6]){memset(p,2,6);return true;}
void rl_poll(uint32_t now){(void)now;}
bool rl_healthy(void){return !inject("_radio");}
bool rl_event(rl_event_t *e,uint32_t now)
{
    if(is("recal_rf") && tick>=3100 && tick<3400)return false;
    if(eligibility_case() && !rl_healthy())return false;
    if(!emitted && coordinator.ready && !is("lost_ack")){
        emitted=true;coordinator.ready=false;*e=(rl_event_t){.at_ms=now,.length=HR_BYTES};
        if(is("recal_query_only"))coordinator.reply.flags=HM_STATUS;
        if(is("recal_refused"))coordinator.reply.flags=HM_REFUSED;
        if(is("recal_ack_epoch"))--coordinator.reply.session;
        C(hr_encode(&coordinator.reply,e->raw));return true;
    }
    if(emitted || (tick!=1 && tick%40u && !(eligibility_case() && strstr(which,"_rf") && tick==338)))return false;
    if(eligibility_case() && strstr(which,"_rf") && tick>338 && tick<600)return false;
    emitted=true;if(is("challenge_loss") && tick>=180 && tick<800)return false;
    icr_packet_t s=icr_status(&central,now);hr_packet_t c;
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
    if(recal_case() || !strncmp(which,"manual_recal_",13))
        s.state=s.state==ICR_RUNNING?ICR_RUNNING:HR_OUTPUT_OFF; /* Real deployed Bridge projection. */
    else s.state=is("manual_old_bridge")?ICR_IDLE:(is("manual_running")||(is("manual_active_late")&&tick>=1800))?ICR_RUNNING:HR_OUTPUT_OFF;
#endif
    if(eligibility_case() || !strncmp(which,"mode_",5)){s.state=HR_OUTPUT_OFF;s.intent=0;} /* Actual Bridge binding projection. */
    if(is("fault_query_recovery")){s.state=ICR_IDLE;s.intent=0;}
    if(is("recal_running") && tick>=3200)s.state=ICR_RUNNING;
    C(hr_bridge_challenge(&gateway,&s,now,&c));
    if(is("duplicate") && tick>=180 && tick<800)c=last_challenge;
    else if(is("reorder") && tick%80u==0 && tick>40){c=last_challenge;}
    else last_challenge=c;
    *e=(rl_event_t){.at_ms=now,.length=HR_BYTES};C(hr_encode(&c,e->raw));return true;
}
bool rl_send_latest(const uint8_t *raw,size_t n,uint32_t now)
{
    ++packets;hr_packet_t p;C(hr_decode(raw,n,&p)==1);
    if(recal_case() && tick>=2000 && (!is("recal_rearm") || tick<6800) && p.type==HR_REPORT)
        C(!(p.flags&ICR_ENABLE) && !p.command); /* Entire admitted prefix, not just press3. */
    if(p.type==HR_STOP && expect_release_stop){expect_release_stop=false;++verified_release_stops;}
    if((is("loss") || is("lost_stop")) && tick>=180 && tick<800)return false;
    if(is("pressure") && ((tick>=150 && tick<175) || (tick>=700 && tick<725)))return false;
    if(p.type==HR_MODE_REQUEST){
        ++control_requests;
        C(high() && tick>=(eligibility_case()?1003u:is("natural")?1520u:control_requests==1?620u:1920u));
        icr_packet_t status=icr_status(&central,now);vbl_status(&vm,&status,now);
        hmb_receive(&coordinator,&gateway,&vm,&p,now);return true;
    }
    /* Fresh mode input is validated independently, never renews the RF motion lease. */
    icr_packet_t input;
    if(hr_bridge_input(&gateway,&p,now,&input)){
        input.beacon=now;(void)icr_receive(&central,&input,now);hmb_input_forwarded(&coordinator,&input,now);
    }
    /* Motion reports are still accepted only in HAND. */
    if(p.type!=HR_STOP && (central.selected!=ICR_HAND || hmb_busy(&coordinator)))return true;
    icr_packet_t out;unsigned accepted=hr_bridge_receive(&gateway,&p,now,&out);
    if(accepted==HR_STOP){++stops;if(!is("lost_stop"))icr_stop_local(&central);
        if(eligibility_case())C(!central.authorized && !central.intent && !central.command);}
    if(accepted==HR_REPORT){
        out.beacon=now;if(out.command)++directions;
        C(hr_bridge_pending(&gateway,&out,now));(void)icr_receive(&central,&out,now);
    }
    return true;
}
void vTaskDelay(unsigned n)
{
    C(n==1);C(!expect_release_stop); /* Same first-HIGH loop, no debounce/log wait. */
    if(hr_bridge_expire(&gateway,tick))icr_stop_local(&central);
    icr_packet_t wire;
    if(vbl_take(&vm,tick,&wire)){
        if(wire.type==ICR_MODE)++mode_requests;
        icr_packet_t result=icr_voice_receive(&central,&wire,true,tick);
        if(result.type){hmb_result(&coordinator,&vm,&result,tick);vbl_result(&vm,&result);}
    }
    icr_packet_t status=icr_status(&central,tick);vbl_status(&vm,&status,tick);hmb_tick(&coordinator,&vm,tick);
    icr_tick(&central,tick);
    if(!is("manual_recal_prefix_motion") && !(is("recal_rearm") && tick>=7145))C(!central.starts && !central.authorized);
    if(recal_case() && tick>=2000 && (!is("recal_rearm") || tick<6800))C(!hand.active && !hand.command);
    if(is("recal_epoch") && tick==3200)icr_mode(&central,ICR_HAND);
    if(is("recal_bridge") && tick==3200){hr_bridge_init(&gateway,21);hr_bridge_context(&gateway,central.session);}
    if(is("recal_rearm") && tick==5800)icr_mode(&central,ICR_HAND); /* Held through epoch/mode change cannot restart. */
    if(is("fault_query_recovery") && tick==800){
        icr_packet_t mode={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=20,.session=central.session,.beacon=tick,.seq=1,.command=ICR_HAND};
        icr_packet_t result=icr_recovery_mode_hand(&central,&mode,true,tick);C(result.flags==ICR_R_MODE && central.fault==ICR_MOTION);
    }
    if(is("fault_query_recovery") && tick==1000){
        C(central.source_released);C(icr_recover(&central,true,true,tick));C(!central.authorized);
    }
    if(tick==1100 && strncmp(which,"mode_",5) && strncmp(which,"manual_",7) && !is("fault_query_recovery") && !is("natural") && !eligibility_case())C(central.selected==ICR_VOICE && mode_requests==1);
    if(tick==2190 && strncmp(which,"mode_",5) && strncmp(which,"manual_",7) && !recal_case() && !eligibility_case())C(central.selected==(is("lost_ack")||is("natural")?ICR_VOICE:ICR_HAND));
    ++tick;emitted=false;if(tick>=(recal_case()?(is("recal_retry_failed")?11500u:is("recal_rearm")?8200u:6500u):!strncmp(which,"manual_",7)?4200u:eligibility_case()?1200u:2200u))longjmp(done,1);
}
void mock_log(const char *tag,const char *fmt,...){(void)tag;(void)fmt;C(false);}
static void info_log(const char *tag,const char *fmt,...)
{
    if(!strcmp(tag,"manual_cal") && recal_case()){
        va_list ap;va_start(ap,fmt);printf("t=%u ",tick);vprintf(fmt,ap);putchar('\n');va_end(ap);return;
    }
    if(strcmp(tag,"hand_mode"))return;
    if(!strncmp(fmt,"REQUEST ",8)){++request_logs;C(complete_logs==request_logs && release_logs==3*request_logs);return;}
    if(strncmp(fmt,"CLICK ",6))return;
    char line[192];va_list ap;va_start(ap,fmt);int n=vsnprintf(line,sizeof line,fmt,ap);va_end(ap);
    C(n>0 && (unsigned)n<sizeof line);
    if(strstr(line,"CLICK PRESS "))++press_logs;
    if(strstr(line,"CLICK RELEASE ")){
        ++release_logs;
        C(!expect_release_stop); /* Already inhibited UNKNOWN/FAULT need no new accepted STOP. */
    }
    if(strstr(line,"CLICK REJECT ")){
        ++reject_logs;
        if(strstr(line,"why=ELIGIBILITY_LOST")){
            unsigned long at,p,g,total;unsigned count;
            C(sscanf(line,"CLICK REJECT t=%lu p=%lu g=%lu total=%lu n=%u",&at,&p,&g,&total,&count)==5);
            rejection_at=(uint32_t)at;rejection_press=(uint32_t)p;rejection_total=(uint32_t)total;rejection_clicks=count;
            if(eligibility_case()){
                const char *extra=strstr(line," e=");unsigned long rf_age,sample_age;unsigned state,tc_db,db0,db1,a0,a1,hold;
                C(extra && sscanf(extra," e=%x ra=%lu sa=%lu st=%u db=%u/%u/%u a=%u/%u hold=%u",
                    &rejection_mask,&rf_age,&sample_age,&state,&tc_db,&db0,&db1,&a0,&a1,&hold)==10);
                C(tc_db==MB_RELEASED && db0==MB_RELEASED && !a0 && !a1 && !hold);
                if(strstr(which,"_rf"))C(rf_age==HR_TTL_MS);
                if(strstr(which,"_stale"))C(sample_age==ICR_SAMPLE_MS+1u);
                printf("REPRO %s %s\n",which,line);
            }
        }
    }
    if(strstr(line,"why=COMPLETE"))++complete_logs;
}
int main(int argc,char **argv)
{
    assert(argc==2);which=argv[1];hr_bridge_init(&gateway,20);icr_init(&central,10);vbl_init(&vm,20);
    if(initial_voice()){icr_mode(&central,ICR_VOICE);vm.mode=ICR_VOICE;}
    if(is("fault_query_recovery")){icr_mode(&central,ICR_VOICE);icr_fault(&central,ICR_MOTION);}
    if(setjmp(done)==0)app_main();
    if(!strncmp(which,"mode_",5)){
        C(mode_requests==1 && !central.starts && !central.authorized);
        C(central.selected==(is("mode_voice_outside")?ICR_HAND:ICR_VOICE));
        puts("PASS actual Hand outside-Neutral Triple Click; zero START, correlated central ACK");return 0;
    }
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
    if(recal_case()){
        bool good=is("recal_outside") || is("recal_transition") || is("recal_rearm") || is("recal_retry_failed");
        printf("RESULT %s preview=%u commit=%u START=%u MODE=%u\n",which,cal_previews,cal_commits,central.starts,mode_requests);
        C(cal_previews==((is("recal_query_only")||is("recal_refused")||is("recal_ack_epoch"))?0u:is("recal_retry_failed")?2u:1u) && cal_commits==(good?1u:0u));
        C(mode_requests==((recal_short_case() && !is("recal_short3_raw"))?2u:1u));
        C(central.starts==(is("recal_rearm")?1u:0u) && !central.authorized);
        if(is("recal_rearm"))C(verified_release_stops>=1);
        printf("PASS actual Hand %s preview=%u commit=%u START=%u; admitted prefix has no ENABLE/authority\n",which,cal_previews,cal_commits,central.starts);return 0;
    }
    if(!strncmp(which,"manual_",7)){
        if(is("manual_recal_outside")){
            C(!cal_previews && !cal_commits && !central.starts && !mode_requests);
            puts("PASS replacement denied in HAND; existing reference not treated as missing");return 0;
        }
        if(is("manual_recal_prefix_motion")){
            /* Outside approved replacement workflow: ordinary HAND remains
             * responsive. A press/tilt is movement, not admitted calibration. */
            C(central.starts>0 && directions>0 && !cal_previews && !cal_commits);
            C(!central.authorized && !mode_requests && !control_requests);
            C(verified_release_stops>=1); /* Ordinary first-HIGH STOP still wins. */
            printf("PASS ordinary HAND responsiveness START=%u/release STOP; replacement denied outside VOICE workflow\n",central.starts);
            return 0;
        }
        C(cal_previews==((is("manual_old_bridge")||is("manual_running"))?0u:1u) && cal_commits==((is("manual_old_bridge")||is("manual_running")||is("manual_active_late"))?0u:1u) && !control_requests && !mode_requests && !directions && !central.starts);
        printf("PASS actual Hand manual prefix %s no movement; previews=%u commits=%u mode_requests=0\n",which,cal_previews,cal_commits);return 0;
    }
#endif
    if(eligibility_case()){
        C(!central.starts && !central.authorized && !central.fault);
        if(eligibility_fault()){
            C(reject_logs==1 && rejection_at==458 && rejection_press==9 && rejection_total==358 && rejection_clicks==1);
            C(!control_requests && !mode_requests && !complete_logs && !request_logs);
            C(central.selected==(initial_voice()?ICR_VOICE:ICR_HAND));
            unsigned missing=strstr(which,"_rf")?4u:strstr(which,"_radio")?1u:
                strstr(which,"_available")?8u:strstr(which,"_ready")?16u:
                strstr(which,"_sample")?32u:strstr(which,"_stale")?64u:
                strstr(which,"_transition")?(16u|128u|256u):strstr(which,"_direction")?512u:128u;
            C(rejection_mask==(0x3ffu&~missing));
        }else{
            C(!reject_logs && complete_logs==1 && control_requests==1 && request_logs==1 && mode_requests==1);
            C(press_logs==3 && release_logs==3 && central.selected==(initial_voice()?ICR_HAND:ICR_VOICE));
        }
        C(verified_release_stops>=1);
        printf("PASS actual Hand eligibility %s checks=%u first_HIGH_STOP=%u modes=%u START=0\n",which,checks,verified_release_stops,mode_requests);return 0;
    }
    C(!central.authorized && !central.starts && !central.fault && control_requests==(is("natural")?1u:2u));
    C(mode_requests==(is("fault_query_recovery")?0u:is("lost_ack")||is("natural")?1u:2u));
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
    C(stops>=(is("natural")?2u:3u));
#else
    C(stops>=3);
#endif
    C(press_logs==(is("natural")?3u:6u) && release_logs==press_logs && complete_logs==(is("natural")?1u:2u) && !reject_logs);
    C(request_logs==control_requests);
    printf("PASS actual Hand Triple Click %s checks=%u requests=%u modes=%u STOP=%u START=0 edge_logs=%u immediate_release_submissions=%u\n",which,checks,control_requests,mode_requests,stops,press_logs+release_logs,verified_release_stops);return 0;
}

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
#include "../../firmware/esp32_hand/main/app_icr.c"
static jmp_buf done;
static const char *which;
static uint32_t tick=1,off_at;
static unsigned checks,packets,stops,directions,starts_before_rearm;
static bool emitted,diag_present;
static hc_icr_diag_t diagnostic;
static hr_bridge_t gateway;
static hr_packet_t last_challenge;
static icr_runtime_t central;
volatile rl_status_t g_rf_link_status;
#define C(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL Hand RF %s t=%u line%d %s\n",which,tick,__LINE__,#x);assert(x);}}while(0)
static bool is(const char *s){return !strcmp(which,s);}
static bool disrupted(void){return is("loss") || is("lost_stop") || is("challenge_loss") || is("duplicate") || is("sample_before") || is("reset");}
static bool high(void){if(is("long"))return tick<80 || tick>=30200;return tick<80 || (tick>=1100 && tick<1200) || tick>=1400;}
static uint8_t gesture(void)
{
    if(is("long"))return tick>=140 && tick<30200?1u:0u;
    if(tick<140 || (tick>=350 && tick<420) || (tick>=600 && tick<670) ||
       (tick>=850 && tick<920) || (tick>=1100 && tick<1250) || tick>=1400)return 0;
    return tick<300?1u:tick<600?2u:tick<850?3u:tick<1100?4u:1u;
}
int64_t esp_timer_get_time(void){return (int64_t)tick*1000;}
void bootloader_random_enable(void){}
void bootloader_random_disable(void){}
void esp_fill_random(void *p,size_t n){uint64_t id=30;C(n==8);memcpy(p,&id,n);}
esp_err_t gpio_config(const gpio_config_t *p){C(p->pin_bit_mask==(UINT64_C(1)<<27));return ESP_OK;}
int gpio_get_level(int pin){C(pin==27);return high();}
void mpu6050_bringup_start(void){}
bool mpu6050_control_read(hc_snapshot_t *s)
{
    *s=(hc_snapshot_t){.state=(hg_state_t)(HG_NEUTRAL+gesture()),.ready=true,.have_sample=true,
        .reference_valid=true,.raw_valid=true,.acquired_ms=tick-1};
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
bool rl_healthy(void){return true;}
bool rl_event(rl_event_t *e,uint32_t now)
{
    if(emitted || (tick!=1 && tick%40u))return false;
    emitted=true;if(is("challenge_loss") && tick>=180 && tick<800)return false;
    icr_packet_t s=icr_status(&central,now);hr_packet_t c;
    C(hr_bridge_challenge(&gateway,&s,now,&c));
    if(is("duplicate") && tick>=180 && tick<800)c=last_challenge;
    else if(is("reorder") && tick%80u==0 && tick>40){c=last_challenge;}
    else last_challenge=c;
    *e=(rl_event_t){.at_ms=now,.length=HR_BYTES};C(hr_encode(&c,e->raw));return true;
}
bool rl_send_latest(const uint8_t *raw,size_t n,uint32_t now)
{
    ++packets;hr_packet_t p;C(hr_decode(raw,n,&p)==1);
    if((is("loss") || is("lost_stop")) && tick>=180 && tick<800)return false;
    if(is("pressure") && ((tick>=150 && tick<175) || (tick>=700 && tick<725)))return false;
    icr_packet_t out;unsigned accepted=hr_bridge_receive(&gateway,&p,now,&out);
    if(accepted==HR_STOP){++stops;if(!is("lost_stop"))icr_stop_local(&central);}
    if(accepted==HR_REPORT){
        out.beacon=now;if(out.command)++directions;
        C(hr_bridge_pending(&gateway,&out,now));(void)icr_receive(&central,&out,now);
    }
    return true;
}
void vTaskDelay(unsigned n)
{
    C(n==1);if(hr_bridge_expire(&gateway,tick) && !is("lost_stop"))icr_stop_local(&central);
    icr_tick(&central,tick);
    if(tick==179)C(central.authorized && central.starts==1);
    if(tick>=180 && central.starts==1 && !central.authorized && !off_at)off_at=tick;
    if(disrupted() && tick==1000){C(central.starts==1 && !central.authorized);starts_before_rearm=central.starts;}
    if(tick==300 && is("reset")){hr_bridge_init(&gateway,21);}
    if(is("callbacks") && tick==180){g_rf_link_status.tx_suspended=true;g_rf_link_status.suspensions=100;}
    ++tick;emitted=false;if(tick>=(is("long")?30400u:1500u))longjmp(done,1);
}
void mock_log(const char *tag,const char *fmt,...){(void)tag;(void)fmt;C(false);}
int main(int argc,char **argv)
{
    assert(argc==2);which=argv[1];hr_bridge_init(&gateway,20);icr_init(&central,10);
    if(setjmp(done)==0)app_main();
    C(!central.authorized && !central.command && !central.fault && !hand.active);
    C(packets>20 && packets<(is("long")?1600u:130u) && stops && directions);
    if(disrupted()){C(starts_before_rearm==1 && central.starts==2);if(!is("reset"))C(off_at<=180+308);}
    else C(central.starts==(is("long")?1u:5u));
    printf("PASS actual Hand RF4 %s checks=%u packets=%u starts=%u off=%u\n",which,checks,packets,central.starts,off_at);return 0;
}

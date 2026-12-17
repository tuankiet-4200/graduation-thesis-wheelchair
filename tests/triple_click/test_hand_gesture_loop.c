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
#include "hand_mode_bridge.h"
static hmb_t coordinator;static vbl_t vm;
static unsigned control_requests,mode_requests;
static jmp_buf done;
static const char *which;
static uint32_t tick=1;
static unsigned checks,packets,stops,directions;
static bool emitted,diag_present;
static hc_icr_diag_t diagnostic;
static hr_bridge_t gateway;
static hr_packet_t last_challenge;
static icr_runtime_t central;
volatile rl_status_t g_rf_link_status;
#define C(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL Hand RF %s t=%u line%d %s\n",which,tick,__LINE__,#x);assert(x);}}while(0)
static bool is(const char *s){return !strcmp(which,s);}
static bool high(void)
{
    if(tick>=100 && tick<200)return false;
    if(tick>=300 && tick<400)return false;
    if(tick>=500 && tick<600)return false;
    if(tick>=1200 && tick<1300)return false;
    if(tick>=1400 && tick<1500)return false;
    if(tick>=1600 && tick<1700)return false;
    /* Direction-bearing held input must not restart after the mode ACK. */
    if(tick>=1742 && tick<1950)return false;
    return true;
}
static uint8_t gesture(void){return tick>=1742 && tick<1950?1u:0u;}
bool rl_idle(void){return true;}
int64_t esp_timer_get_time(void){return (int64_t)tick*1000;}
void bootloader_random_enable(void){}
void bootloader_random_disable(void){}
void esp_fill_random(void *p,size_t n){uint64_t id=30;C(n==8);memcpy(p,&id,n);}
esp_err_t gpio_config(const gpio_config_t *p){C(p->pin_bit_mask==(UINT64_C(1)<<27));return ESP_OK;}
int gpio_get_level(int pin){C(pin==27);return high();}
void mpu6050_bringup_start(void){}
bool mpu6050_control_read(hc_snapshot_t *s)
{
    *s=(hc_snapshot_t){.state=(hg_state_t)(HG_NEUTRAL+gesture()),.ready=true,.have_sample=true,.acquired_ms=tick-1};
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
    if(!emitted && coordinator.ready && !is("lost_ack")){
        emitted=true;coordinator.ready=false;*e=(rl_event_t){.at_ms=now,.length=HR_BYTES};
        C(hr_encode(&coordinator.reply,e->raw));return true;
    }
    if(emitted || (tick!=1 && tick%40u))return false;
    emitted=true;if(is("challenge_loss") && tick>=180 && tick<800)return false;
    icr_packet_t s=icr_status(&central,now);hr_packet_t c;
    if(is("fault_query_recovery")){s.state=ICR_IDLE;s.intent=0;}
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
    if(p.type==HR_MODE_REQUEST){
        ++control_requests;icr_packet_t status=icr_status(&central,now);vbl_status(&vm,&status,now);
        hmb_receive(&coordinator,&gateway,&vm,&p,now);return true;
    }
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
    C(n==1);
    if(hr_bridge_expire(&gateway,tick))icr_stop_local(&central);
    icr_packet_t wire;
    if(vbl_take(&vm,tick,&wire)){
        if(wire.type==ICR_MODE)++mode_requests;
        icr_packet_t result=icr_voice_receive(&central,&wire,true,tick);
        if(result.type){hmb_result(&coordinator,&vm,&result,tick);vbl_result(&vm,&result);}
    }
    icr_packet_t status=icr_status(&central,tick);vbl_status(&vm,&status,tick);hmb_tick(&coordinator,&vm,tick);
    icr_tick(&central,tick);C(!central.starts && !central.authorized);
    if(is("fault_query_recovery") && tick==800){
        icr_packet_t mode={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=20,.session=central.session,.beacon=tick,.seq=1,.command=ICR_HAND};
        icr_packet_t result=icr_recovery_mode_hand(&central,&mode,true,tick);C(result.flags==ICR_R_MODE && central.fault==ICR_MOTION);
    }
    if(is("fault_query_recovery") && tick==1000){
        C(central.source_released);C(icr_recover(&central,true,true,tick));C(!central.authorized);
    }
    if(tick==1100 && !is("fault_query_recovery"))C(central.selected==ICR_VOICE && mode_requests==1);
    if(tick==1990)C(central.selected==(is("lost_ack")?ICR_VOICE:ICR_HAND));
    ++tick;emitted=false;if(tick>=2000)longjmp(done,1);
}
void mock_log(const char *tag,const char *fmt,...){(void)tag;(void)fmt;C(false);}
int main(int argc,char **argv)
{
    assert(argc==2);which=argv[1];hr_bridge_init(&gateway,20);icr_init(&central,10);vbl_init(&vm,20);
    if(is("fault_query_recovery")){icr_mode(&central,ICR_VOICE);icr_fault(&central,ICR_MOTION);}
    if(setjmp(done)==0)app_main();
    C(!central.authorized && !central.starts && !central.fault && control_requests==2);
    C(mode_requests==(is("fault_query_recovery")?0u:is("lost_ack")?1u:2u));C(stops>=3);
    printf("PASS actual Hand Triple Click %s checks=%u requests=%u modes=%u STOP=%u START=0\n",which,checks,control_requests,mode_requests,stops);return 0;
}
